"""稳定生命周期管理进程的客户端；driver 可以按持久记录重新连接。"""
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

from scheduler.native.common import SCHEDULER, atomic_json, process_identity
from scheduler.native.handover import alive, read
from scheduler.native.snapshot import snapshot_environment


class StaleController(BaseException):
    """旧代次不能借普通异常收尾修改新 controller 的状态。"""


def signal_identity(record, number, group=False):
    if not alive(record):return False
    if not callable(getattr(os,'pidfd_open',None)) or not callable(getattr(signal,'pidfd_send_signal',None)):
        if Path(sys.executable).resolve()==Path('/usr/bin/python3').resolve():
            raise RuntimeError('系统 Python 不支持 pidfd，拒绝按裸 PID 发送信号')
        # 与本机监督器恢复助手一致；身份校验和发送信号仍在同一个 pidfd 下完成。
        helper="""import json,sys
sys.path.insert(0,sys.argv[1])
from scheduler.native.durable import signal_identity
print(json.dumps(signal_identity(json.loads(sys.argv[2]),int(sys.argv[3]),sys.argv[4]=='1')))
"""
        result=subprocess.run(['/usr/bin/python3','-c',helper,str(Path(__file__).resolve().parents[2]),
            json.dumps(dict(pid=record['pid'],start=record['start'])),str(number),'1' if group else '0'],capture_output=True,text=True,timeout=5)
        if result.returncode:raise RuntimeError('系统 pidfd 助手失败：'+result.stderr[-2000:])
        return json.loads(result.stdout)
    try:fd=os.pidfd_open(record['pid'])
    except ProcessLookupError:return False
    try:
        if not alive(record):return False
        if group:
            # 只有本管理进程建立的独立进程组才允许连同 RPC 子进程清理。
            if os.getpgid(record['pid'])!=record['pid']:raise RuntimeError('进程组身份不符')
            os.killpg(record['pid'],number)
        else:signal.pidfd_send_signal(fd,number)
    except ProcessLookupError:return False
    finally:os.close(fd)
    return True


def restore_queue(queue, clients, done):
    queue.active.clear();queue.done=set(done)
    for name,record in clients.items():
        entry=record['entry']
        queue.identities[name]=entry['clause']
        if name not in queue.done:queue.active[name]=entry


class DriverLock:
    def __init__(self,run):
        self.stream=(Path(run)/'driver.lock').open('a')
        try:fcntl.flock(self.stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:self.stream.close();raise

    def close(self):self.stream.close()


class GuardianProcess:
    def __init__(self,client,key,record):
        self.client=client;self.key=key;self.pid=record['pid'];self.start=record['start']
        self.returncode=record.get('return_code')

    def poll(self):
        record=self.client.call('status',key=self.key)
        self.returncode=record.get('return_code')
        # 子进程刚退出时，管理进程可能还没 wait；不能抢先把真实退出码判为 125。
        if not record:self.returncode=125
        return self.returncode

    def wait(self,timeout=None):
        deadline=time.monotonic()+(timeout if timeout is not None else 300)
        while self.poll() is None:
            if time.monotonic()>=deadline:raise subprocess.TimeoutExpired(self.key,timeout)
            time.sleep(.05)
        return self.returncode

    def terminate(self):self.client.call('signal',key=self.key,number=signal.SIGTERM)
    def kill(self):self.client.call('signal',key=self.key,number=signal.SIGKILL)


class GuardianClient:
    def __init__(self,run):
        self.run=Path(run);self.generation=None;self.guardian_child=None

    @classmethod
    def ensure(cls,run,grace=180):
        client=cls(run)
        if not alive(read(client.run/'guardian.json')):
            if (client.run/'guardian.json').exists():
                raise RuntimeError('生命周期管理进程已退出；先清理原任务，不能无损重建该进程')
            code=Path(read(client.run/'code-snapshot.json',{}).get('code',SCHEDULER))
            command=[sys.executable,str(code/'native/guardian.py'),'--run',str(client.run),'--grace',str(grace)]
            if os.environ.get('ISLA_SCHEDULER_GUARDIAN_SYSTEMD')=='1':
                import uuid
                unit='isla-execution-'+uuid.uuid4().hex
                result=subprocess.run(['systemd-run','--user','--collect','--unit='+unit,
                    '--property=KillMode=control-group','--property=TimeoutStopSec=90',
                    '--setenv=ISLA_SCHEDULER_SOURCE_ROOT='+snapshot_environment()['ISLA_SCHEDULER_SOURCE_ROOT'],*command],
                    capture_output=True,text=True,timeout=15)
                if result.returncode:raise RuntimeError('独立执行 unit 启动失败：'+result.stderr)
                atomic_json(client.run/'guardian-unit.json',dict(unit=unit))
            else:
                with (client.run/'guardian.log').open('ab') as log:
                    client.guardian_child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                                     start_new_session=True,env=snapshot_environment())
            deadline=time.monotonic()+15
            while not alive(read(client.run/'guardian.json')):
                if time.monotonic()>deadline:raise RuntimeError('生命周期管理进程启动超时')
                time.sleep(.05)
        return client

    def call(self,action,**fields):
        record=read(self.run/'guardian.json',{})
        if not alive(record):raise RuntimeError('生命周期管理进程不再存活')
        request=dict(action=action,secret=record['secret'],generation=self.generation,**fields)
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as stream:
            stream.settimeout(10)
            stream.connect('\0'+record['address'])
            stream.sendall((json.dumps(request)+'\n').encode())
            data=b''
            while b'\n' not in data:
                block=stream.recv(65536)
                if not block:raise RuntimeError('生命周期管理连接中断')
                data+=block
                if len(data)>8*1024**2:raise RuntimeError('生命周期响应过大')
        reply=json.loads(data)
        if 'error' in reply:raise RuntimeError(reply['error'])
        return reply['value']

    def claim(self):
        record=self.call('claim',pid=os.getpid(),start=process_identity(os.getpid()))
        self.generation=record['generation']
        return record

    def service(self):self.call('heartbeat')

    def spawn(self,key,argv,cwd,env,log,entry=None):
        record=self.call('spawn',key=key,argv=argv,cwd=str(cwd),env=env,log=str(log),entry=entry)
        return GuardianProcess(self,key,record)

    def process(self,key):return GuardianProcess(self,key,self.call('status',key=key))
    def clients(self):return self.call('clients')

    def close(self):
        if not alive(read(self.run/'guardian.json')):
            if self.guardian_child:self.guardian_child.wait(timeout=2)
            return
        self.call('shutdown')
        deadline=time.monotonic()+50
        record=read(self.run/'guardian.json')
        while alive(record):
            if time.monotonic()>deadline:raise RuntimeError('生命周期管理进程未完成清理')
            time.sleep(.05)
        if self.guardian_child:self.guardian_child.wait(timeout=2)


class IdentityProcess:
    """包装进程不是本进程的子进程时，按保存的启动身份等待。"""
    def __init__(self,record,exit_path=None):
        self.record=record;self.pid=record['pid'];self.returncode=None;self.exit_path=exit_path

    def poll(self):
        if alive(self.record):return None
        result=read(self.exit_path,{}) if self.exit_path else {}
        self.returncode=result.get('return_code',0)
        return self.returncode

    def wait(self,timeout=60):
        deadline=time.monotonic()+timeout
        while self.poll() is None:
            if time.monotonic()>=deadline:raise subprocess.TimeoutExpired(str(self.pid),timeout)
            time.sleep(.05)
        return self.returncode

    def terminate(self):signal_identity(self.record,signal.SIGTERM)
    def kill(self):signal_identity(self.record,signal.SIGKILL)
