#!/usr/bin/env python3
"""启动、停止和查看共享队列 daemon；任务调度完全交给 run_remote。"""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.common import SCHEDULER, atomic_json, process_identity
from scheduler.native.handover import alive
from scheduler.native.replacement import prepare_replacement,operation_lock
from scheduler.native.snapshot import snapshot_environment
from scheduler.native.queue import append_queue, initialize_queue, queue_lock
from scheduler.native.sessions import DEFAULT_SESSION, session_name

DEFAULT_HOME = SCHEDULER / 'runtime/daemon'


def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def unit_name(home):
    # 摘要仅用于命名本机服务，不作为任务或数据的有效性条件。
    return 'sched-daemon-' + hashlib.sha256(os.fsencode(Path(home).resolve())).hexdigest()[:16]


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return default


@contextmanager
def control_lock(home):
    home.mkdir(parents=True, exist_ok=True)
    with (home / 'control.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def unit_status(unit):
    try:
        reply = subprocess.run(['systemctl', '--user', 'show', unit + '.service',
                                '--property=ActiveState,MainPID,Result,ExecMainStatus'],
                               capture_output=True, text=True, timeout=5)
        status = dict(line.split('=', 1) for line in reply.stdout.splitlines() if '=' in line)
        if reply.returncode and 'ActiveState' not in status:
            status['query_error'] = reply.stderr.strip() or f'systemctl 退出 {reply.returncode}'
        return status
    except (OSError, subprocess.TimeoutExpired) as error:
        return dict(query_error=str(error))


def identity_state(record):
    pid = record.get('pid')
    if pid is None:
        return 'absent'
    if type(pid) is not int or pid <= 1:
        raise ValueError('pid 文件中的进程身份无效')
    current = process_identity(pid)
    if current is None:
        return 'absent'
    if current != record.get('start') or record.get('boot') != boot_id():
        return 'mismatch'
    return 'running'


def inspect(home, *, session=None):
    home = Path(home).resolve()
    record = read_json(home / 'daemon.pid', {})
    state = identity_state(record)
    runner = record.get('runner', {})
    runner_state = identity_state(runner)
    unit = unit_status(record['unit']) if record.get('backend') == 'systemd' else {}
    service_active = unit.get('ActiveState') in ('active', 'activating', 'deactivating', 'reloading')
    status = read_json(home / 'run/status.json', {})
    rows = read_json(home / 'run/queue-status.json', [])
    nodes = []
    jobs = [read_json(path, {}) for path in (home / 'run/jobs').glob('*/state.json')]
    jobs_available = bool(jobs)
    counts = status.get('counts', {})
    if session is not None:
        queued_sessions = {row['id']: row.get('session', DEFAULT_SESSION) for row in rows}
        rows = [row for row in rows if row.get('session', DEFAULT_SESSION) == session]
        def job_session(job):
            manifest = job.get('manifest', {})
            if job.get('state') in ('PREPARING', 'WAITING'):
                entry_id = job.get('entry_id') or manifest.get('entry_id')
                return queued_sessions.get(entry_id, manifest.get('session', DEFAULT_SESSION))
            return job.get('session', DEFAULT_SESSION)
        jobs = [job for job in jobs if job_session(job) == session]
        counts = dict(Counter(job['state'] for job in jobs if 'state' in job))
    for node in status.get('nodes', []):
        running = (sum(job.get('node') == node['name'] and job.get('state') == 'RUNNING' for job in jobs)
                   if jobs_available else sum(row.get('node') == node['name'] and row.get('state') == 'running' for row in rows))
        nodes.append(dict(node, running=running))
    exit_record = read_json(home / 'exit.json', {})
    code = exit_record.get('return_code') if exit_record.get('token') == record.get('token') else None
    error = read_json(home / 'run/problem.json')
    if not error:
        ready = read_json(home / 'run/ready.json', {})
        error = ready.get('error')
    if not error:
        error = exit_record.get('error') if exit_record.get('token') == record.get('token') else None
    if not error and code:
        error = f'run_remote 退出 {code}，详见 daemon.log 和 run/controller.log'
    return dict(home=str(home), running=state == 'running' or runner_state == 'running' or service_active or alive(read_json(home/'run/guardian.json')),
                identity=state, pid=record.get('pid'), backend=record.get('backend'),
                runner_identity=runner_state, runner_pid=runner.get('pid'),
                unit=record.get('unit'), systemd=unit, nodes=nodes,
                counts=counts, queue_counts=dict(Counter(row['state'] for row in rows)),
                **(dict(session=session, queue=rows) if session is not None else {}),
                last_error=error, return_code=code)


def assert_safe(home, *, starting=False, own_service=False):
    status = inspect(home)
    if 'mismatch' in (status['identity'], status['runner_identity']):
        raise ValueError(f"PID {status['pid']} 的启动身份不匹配，拒绝操作")
    if (own_service and status['systemd'].get('MainPID') == str(os.getpid())
            and status['identity'] == status['runner_identity'] == 'absent'):
        status['running'] = False
    if status['running'] and status['identity'] != 'running' and status['runner_identity'] != 'running' and not alive(read_json(Path(home)/'run/guardian.json')):
        raise ValueError('systemd unit 仍活动但缺少匹配的进程身份，拒绝操作')
    if status['systemd'].get('query_error'):
        raise ValueError('无法确认 systemd unit 状态：' + status['systemd']['query_error'])
    if starting and status['running']:
        raise ValueError(f"daemon 已在运行，PID {status['pid'] or status['runner_pid']}，unit={status['unit']}")
    return status


def runner_command(args, runner=None, *, backend=None):
    home = args.home.resolve()
    durable = ['--durable'] if args.durable else []
    if durable and (backend or args.backend) == 'systemd':
        durable.append('--execution-backend=systemd')
    return [*(runner or [sys.executable, str(SCHEDULER / 'scripts/run_remote.py')]), *durable,
            '--queue-file', str(home / 'queue.json'), '--watch-queue', '--queue-depth', '-1',
            '--run-dir', str(home / 'run'), '--config', str(Path(args.config).resolve()),
            *(['--sessions-config', str(args.sessions_config.absolute())] if args.sessions_config else []),
            '--timeout', args.timeout,
            *[word for name in args.node or [] for word in ('--node', name)],
            *(['--continue-on-timeout'] if args.continue_on_timeout else []),
            *(['--continue-on-error'] if args.continue_on_error else [])]


def prepare_home(home):
    """保留旧运行证据；只移除旧轮次已经返回最终结果的队列 ID。"""
    queue = home / 'queue.json'
    initialize_queue(queue, dict(clauses=[], closed=False))
    run = home / 'run'
    if not run.exists():
        return
    # run_remote 不支持跨进程接管；不能在身份不明时移走仍活动的 run。
    ready = read_json(run / 'ready.json', {})
    if ready.get('pid') and process_identity(ready['pid']) is not None and not (run / 'ended.json').exists():
        raise ValueError('旧 controller 可能仍活动，拒绝重用 run；请先核对旧运行')
    done = set()
    path = run / 'results.jsonl'
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip(): done.add(json.loads(line)['id'])
    with queue_lock(queue):
        value = read_json(queue)
        rows = value.get('clauses') if isinstance(value, dict) else value
        if not isinstance(rows, list): raise ValueError('队列必须为数组或 {clauses:[...]}')
        remaining = [row for row in rows if row.get('id') not in done]
        # 重启仅重新开放旧队列，新增和未返回结果的条目保持原内容和顺序。
        updated = dict(value, clauses=remaining, closed=False) if isinstance(value, dict) else remaining
        atomic_json(queue, updated)
    history = home / 'history'
    history.mkdir(exist_ok=True)
    run.rename(history / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8]))


def service_command(args):
    return [sys.executable, str(Path(__file__).resolve()), '_service', '--home', str(args.home.resolve()),
            '--config', str(Path(args.config).resolve()), '--timeout', args.timeout,
            *(['--sessions-config', str(args.sessions_config.absolute())] if args.sessions_config else []),
            *(['--durable'] if args.durable else []),
            *[word for name in args.node or [] for word in ('--node', name)],
            *(['--continue-on-timeout'] if args.continue_on_timeout else []),
            *(['--continue-on-error'] if args.continue_on_error else [])]


def systemd_quote(word):
    # systemd 的字符串转义规则不同于 shell，且 % 是 unit 说明符。
    return '"' + str(word).replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%').replace('$', '$$').replace('\n', '\\n') + '"'


def print_unit(args):
    command = ' '.join(systemd_quote(word) for word in service_command(args))
    print(f'''# 建议文件名：{unit_name(args.home)}.service
[Unit]
Description=共享队列 scheduler daemon

[Service]
Type=simple
ExecStart={command}
Restart=no
KillMode={'process' if args.durable else 'mixed'}
TimeoutStopSec=300

[Install]
WantedBy=default.target''')
    return 0


def serve(home, token):
    """仅监督 run_remote 及记录退出码；不参与派发和 owner 锁。"""
    # 生命周期锁也防止启动端在 pid 尚未发布时重复启动。
    with (home / 'service.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with control_lock(home):
            record = read_json(home / 'daemon.pid')
            if record['token'] != token: raise ValueError('启动记录已被替换，拒绝启动')
            record.update(pid=os.getpid(), start=process_identity(os.getpid()), boot=boot_id())
            atomic_json(home / 'daemon.pid', record)
        stopping = []
        def cancel(number, frame):
            stopping.append(number)
        previous = {number: signal.signal(number, cancel) for number in (signal.SIGTERM, signal.SIGINT)}
        code, error = 125, None
        try:
            with (home / 'daemon.log').open('ab', buffering=0) as log:
                environment=snapshot_environment()
                source_root=read_json(home/'run/code-snapshot.json',{}).get('source_root')
                if source_root:environment['ISLA_SCHEDULER_SOURCE_ROOT']=source_root
                child = subprocess.Popen(record['command'],env=environment, stdin=subprocess.DEVNULL, stdout=log,
                                         stderr=subprocess.STDOUT, cwd=SCHEDULER.parent)
                record['runner'] = dict(pid=child.pid, start=process_identity(child.pid), boot=boot_id())
                atomic_json(home / 'daemon.pid', record)
                while child.poll() is None:
                    if stopping and (home / 'run').is_dir():
                        if alive(read_json(home/'run/guardian.json')):
                            code=75;break
                        (home / 'run/stop').touch()
                    time.sleep(.05)
                if code!=75:code = child.wait()
                if code < 0: code = 128 - code
        except OSError as failure:
            error = str(failure)
        finally:
            atomic_json(home / 'exit.json', dict(token=token, return_code=code, error=error))
            for number, handler in previous.items(): signal.signal(number, handler)
        return code


def wait_ready(home, token, seconds):
    deadline = time.monotonic() + seconds
    while True:
        ended = read_json(home / 'exit.json', {})
        if ended.get('token') == token:
            code = ended['return_code']
            print(f'daemon 已退出，退出码 {code}；查看 {home / "daemon.log"}', file=sys.stderr)
            return code or 1
        record = read_json(home / 'daemon.pid', {})
        ready = read_json(home / 'run/ready.json', {})
        status = read_json(home / 'run/status.json')
        driver_ready=read_json(home/'run/driver-ready.json',{})
        durable_ready=(not (home/'run/guardian.json').exists() or
                       driver_ready.get('pid')==record.get('runner',{}).get('pid') and alive(driver_ready))
        if (record.get('token') == token and identity_state(record) == 'running'
                and durable_ready and (ready or status is not None) and not ready.get('error')):
            print(f'daemon 已就绪，PID {record["pid"]}，后端 {record["backend"]}')
            return 0
        if time.monotonic() >= deadline:
            print(f'等待就绪超时；进程可能仍在启动，请查看 status 与 {home / "daemon.log"}', file=sys.stderr)
            return 1
        time.sleep(.05)


def start(args, runner=None, *, foreground=False):
    if args.print_unit:
        return print_unit(args)
    home = args.home.resolve()
    with control_lock(home):
        assert_safe(home, starting=True, own_service=foreground)
        # 非阻塞探测，避免服务启动尚未发布 pid 时被另一入口接管。
        with (home / 'service.lock').open('a') as probe:
            try: fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: raise ValueError('daemon 正在启动或收尾，拒绝重复启动')
        prepare_home(home)
        token = uuid.uuid4().hex
        backend = 'systemd' if foreground else args.backend
        record = dict(token=token, pid=None, backend=backend, unit=unit_name(home) if backend == 'systemd' else None,
                      command=runner_command(args, runner, backend=backend))
        atomic_json(home / 'daemon.pid', record)
        if not foreground:
            command = [sys.executable, str(Path(__file__).resolve()), '_serve', '--home', str(home), '--token', token]
            if backend == 'systemd':
                reply = subprocess.run(['systemd-run', '--user', '--unit=' + record['unit'],
                    '--collect', '--property=Restart=no',
                    '--property=KillMode=' + ('process' if args.durable else 'mixed'),
                    '--property=TimeoutStopSec=300', '--setenv=ISLA_SCHEDULER_SOURCE_ROOT='+snapshot_environment()['ISLA_SCHEDULER_SOURCE_ROOT'], *command], capture_output=True, text=True, timeout=15)
                if reply.returncode:
                    atomic_json(home / 'exit.json', dict(token=token, return_code=reply.returncode, error=reply.stderr.strip()))
                    raise ValueError('systemd-run 启动失败：' + reply.stderr.strip())
            else:
                with (home / 'daemon.log').open('ab') as log:
                    child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                             stderr=subprocess.STDOUT, start_new_session=True, cwd=SCHEDULER.parent)
                    # 在释放控制锁前发布身份，堵住 helper 尚未运行时的重复 start。
                    record.update(pid=child.pid, start=process_identity(child.pid), boot=boot_id())
                    atomic_json(home / 'daemon.pid', record)
    if foreground:
        return serve(home, token)
    return wait_ready(home, token, args.startup_wait)


def stop_locked(args):
    home = args.home.resolve()
    status = assert_safe(home)
    if not status['running']:
        print('daemon 未运行')
        return 0
    if args.now:
        if not (home / 'run').exists():
            raise ValueError('daemon 尚未建立 run 目录，请稍后重试停止')
        (home / 'run/stop').touch()
    else:
        append_queue(home / 'queue.json', [], close=True)
    deadline = time.monotonic() + args.wait
    while inspect(home)['running']:
        if time.monotonic() >= deadline:
            print('daemon 仍在收尾；可用 status 查看进度')
            return 0
        time.sleep(.05)
    print('daemon 已停止')
    return 0


def stop(args):
    if not args.home.exists():
        print('daemon 未运行')
        return 0
    with control_lock(args.home.resolve()):
        return stop_locked(args)


def restart(args):
    stop(args)
    if inspect(args.home)['running']:
        print('daemon 仍在收尾，本次未启动新进程；可增大 --wait 后重试', file=sys.stderr)
        return 1
    return start(args)


def replace_home(args):
    with operation_lock(args.home.resolve()/'run'):
        return replace_home_locked(args)


def replace_home_locked(args):
    home=args.home.resolve()
    with control_lock(home):
        record=read_json(home/'daemon.pid')
        if not record:raise ValueError('缺少 daemon 记录')
        code=prepare_replacement(home/'run',args.source,args.wait,args.action=='recover')
        # 恢复时只清理这个 home 精确记录的旧包装进程，执行管理进程在独立边界内。
        old=dict(pid=record.get('pid'),start=record.get('start'))
        if args.action=='recover' and alive(old):
            from scheduler.native.durable import signal_identity
            signal_identity(old,signal.SIGKILL)
        deadline=time.monotonic()+args.wait
        while alive(old):
            if time.monotonic()>deadline:raise RuntimeError('旧 daemon 包装进程未退出')
            time.sleep(.05)
        token=uuid.uuid4().hex
        record.update(token=token,pid=None,runner={},command=[sys.executable,str(code/'scripts/run_remote.py'),
                       '--resume-run',str(home/'run')])
        if record['backend']=='systemd':record['unit']=unit_name(home)+'-g'+token[:8]
        atomic_json(home/'daemon.pid',record)
        command=[sys.executable,str(code/'scripts/sched_ctl.py'),'_serve','--home',str(home),'--token',token]
        if record['backend']=='systemd':
            result=subprocess.run(['systemd-run','--user','--collect','--unit='+record['unit'],
                '--property=Restart=no','--property=KillMode=process','--property=TimeoutStopSec=300',
                '--setenv=ISLA_SCHEDULER_SOURCE_ROOT='+snapshot_environment()['ISLA_SCHEDULER_SOURCE_ROOT'],*command],
                capture_output=True,text=True,timeout=15,env=snapshot_environment())
            if result.returncode:raise RuntimeError(result.stderr)
        else:
            with (home/'daemon.log').open('ab') as log:
                child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                    start_new_session=True,env=snapshot_environment())
                record.update(pid=child.pid,start=process_identity(child.pid),boot=boot_id())
                atomic_json(home/'daemon.pid',record)
    return wait_ready(home,token,args.wait)


def duration(value):
    value = float(value)
    if not math.isfinite(value) or value < 0: raise argparse.ArgumentTypeError('等待时长必须为有限非负秒数')
    return value


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    sub = result.add_subparsers(dest='action', required=True)
    for action in ('start', 'stop', 'status', 'restart', 'replace', 'recover', '_serve', '_service'):
        part = sub.add_parser(action)
        part.add_argument('--home', type=Path, default=DEFAULT_HOME)
        if action in ('start', 'restart', '_service'):
            part.add_argument('--backend', choices=('daemon', 'systemd'), default='daemon')
            part.add_argument('--config', default=str(SCHEDULER / 'nodes.conf'))
            part.add_argument('--sessions-config', type=Path)
            part.add_argument('--node', action='append')
            part.add_argument('--timeout', default='120m')
            part.add_argument('--continue-on-timeout', action='store_true')
            part.add_argument('--continue-on-error', action='store_true',
                              help='已确认的单项执行错误后继续队列；全局保护与UNKNOWN仍全停')
            part.add_argument('--durable', action='store_true', help='启用独立执行管理进程与在途恢复')
            part.add_argument('--startup-wait', type=duration, default=40)
            part.add_argument('--print-unit', action='store_true')
        if action in ('stop', 'restart'):
            part.add_argument('--wait', type=duration, default=0)
            part.add_argument('--now', action='store_true')
        if action == 'status':
            part.add_argument('--json', action='store_true')
            part.add_argument('--session', help='按会话过滤队列和运行项')
        if action in ('replace','recover'):
            part.add_argument('--source',type=Path,default=SCHEDULER)
            part.add_argument('--wait',type=duration,default=60)
        if action == '_serve': part.add_argument('--token', required=True)
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    args.home = args.home.resolve()
    if args.action == 'start': return start(args)
    if args.action == 'stop': return stop(args)
    if args.action == 'restart': return restart(args)
    if args.action in ('replace','recover'):return replace_home(args)
    if args.action == '_serve': return serve(args.home, args.token)
    if args.action == '_service':
        if args.durable and alive(read_json(args.home/'run/guardian.json')):
            args.source=SCHEDULER;args.wait=args.startup_wait;args.action='recover'
            return replace_home(args)
        return start(args, foreground=True)
    session = session_name(args.session) if args.session is not None else None
    status = inspect(args.home, session=session)
    if args.json:
        print(json.dumps(status, ensure_ascii=False))
    else:
        print(f"daemon {'运行中' if status['running'] else '未运行'}；PID={status['pid']}；后端={status['backend']}；unit={status['unit']}；身份={status['identity']}")
        if session is not None:
            print(f'会话 {session}')
        for node in status['nodes']:
            print(f"  {node['name']}：总预约 {node.get('reserved', 0)} 核，运行 {node['running']} 项")
        print('队列计数：' + json.dumps(status['queue_counts'], ensure_ascii=False))
        print('最近错误：' + json.dumps(status['last_error'], ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f'scheduler daemon：{error}', file=sys.stderr)
        raise SystemExit(2)
