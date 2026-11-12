#!/usr/bin/env python3
"""emu 分发入口：共享 flock 槽位、独立远端目录、回收观察器输出，原样返回 emu 状态。"""
import fcntl,json,os,shlex,signal,subprocess,sys,time,uuid,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUNDLE=ROOT/'difftest-xiangshan/emu-baseline-bundle-3f20ac89e-20261112'
# 任务上限为 16/6/4；共享节点负载高，本轮主动收紧到 4/4/4。
NODES=[('public-4090server',4),('baiyifan@192.168.103.89',4),('local',4)]
SSH=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2']

def acquire():
 locks=Path(__file__).parent/'slots';locks.mkdir(exist_ok=True)
 forced=os.environ.get('REMOTE_EMU_NODE')
 nodes=[n for n in NODES if not forced or n[0]==forced]
 assert nodes,'未知节点'
 started=time.monotonic()
 while time.monotonic()-started<100:
  for host,cap in nodes:
   for i in range(cap):
    f=(locks/(host.replace('@','_')+f'-{i}.lock')).open('w')
    try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);return host,i,f
    except BlockingIOError:f.close()
  time.sleep(.1)
 raise TimeoutError('100 秒内没有可用 emu 槽位')

def main():
 args=sys.argv[1:];host,slot,lock=acquire();start=time.monotonic()
 meta=dict(node=host,slot=slot,start=time.time(),arguments=args)
 work=None
 try:
  if host=='local':
   rc=subprocess.run([str(ROOT/'difftest-xiangshan/xiangshan/build/emu')]+args).returncode
  else:
   token=uuid.uuid4().hex;work=f'isla-runner/campaign-20261112/{token}'
   def ssh(command,**kw):return subprocess.run(SSH+[host,command],**kw)
   ssh('mkdir -p '+shlex.quote(work)+' && ln -s ../../emu-bundle-3f20ac89e/riscv64-nemu-interpreter-so '+shlex.quote(work+'/riscv64-nemu-interpreter-so'),check=True)
   mapping={};inputs=[]
   for flag in ['-i','--diff']:
    index=args.index(flag)+1;path=Path(args[index]).resolve();remote=f'{work}/{path.name}'
    mapping[flag]=path.name;inputs.append(path);args[index]=f'./{path.name}'
   # tar 输入经 SSH 标准输入发送，路径和参数均独立引用。
   pack=subprocess.Popen(['tar','-c','-f','-']+sum([['-C',str(p.parent),p.name] for p in inputs],[]),stdout=subprocess.PIPE)
   transfer=ssh('tar -xf - -C '+shlex.quote(work),stdin=pack.stdout);pack.stdout.close();assert pack.wait()==0 and transfer.returncode==0
   env={k:os.environ[k] for k in ('PAYLOAD_PC','EXIT_LOW','EXIT_HIGH') if k in os.environ}
   env['XIANGSHAN_DIFF_SO']='../../emu-bundle-3f20ac89e/riscv64-nemu-interpreter-so'
   # timeout 即使 SSH 中断也会结束本次远端会话；125+ 为基础设施错误，保留日志。
   runner = """import subprocess,os,signal,json,sys
p=subprocess.Popen(sys.argv[1:],start_new_session=True)
try:r=p.wait(timeout=100)
except subprocess.TimeoutExpired:
 os.killpg(p.pid,signal.SIGKILL);p.wait();r=124
open('remote-returncode.json','w').write(json.dumps(r))
"""
   command='cd '+shlex.quote(work)+' && env '+shlex.join([k+'='+v for k,v in env.items()])+' python3 -c '+shlex.quote(runner)+' ../../emu-bundle-3f20ac89e/run-emu.sh '+shlex.join(args)
   transport_rc=ssh(command).returncode
   # 当前目录中除上传的两个输入外，其余均为本次 emu 创建的文件。
   tarcmd='cd '+shlex.quote(work)+' && tar -cf - '+shlex.join(['--exclude='+p.name for p in inputs]+['--exclude=riscv64-nemu-interpreter-so'])+ ' .'
   fetch=subprocess.Popen(SSH+[host,tarcmd],stdout=subprocess.PIPE)
   unpack=subprocess.run(['tar','-xf','-','-C',str(Path.cwd())],stdin=fetch.stdout);fetch.stdout.close()
   assert fetch.wait()==0 and unpack.returncode==0,'远端产物取回失败'
   if transport_rc:raise RuntimeError(f'SSH 执行失败 {transport_rc}')
   rc=json.loads((Path.cwd()/'remote-returncode.json').read_text())
   ssh('rm -rf -- '+shlex.quote(work),check=True)
  meta.update(returncode=rc,seconds=time.monotonic()-start)
  return rc
 finally:
  (Path.cwd()/'remote-emu.json').write_text(json.dumps(meta,indent=2)+'\n');lock.close()
if __name__=='__main__':
 try:
  rc=main()
  if rc<0:
   resource.setrlimit(resource.RLIMIT_CORE,(0,0));signal.signal(-rc,signal.SIG_DFL);os.kill(os.getpid(),-rc)
  sys.exit(rc)
 except Exception as e:print('remote-emu infrastructure:',repr(e),file=sys.stderr);sys.exit(125)
