"""在独立执行管理进程仍存活时准备替换 driver；不重建任务。"""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

from scheduler.native.common import atomic_json
from scheduler.native.handover import read, alive
from scheduler.native.durable import GuardianClient
from scheduler.native.snapshot import freeze_code, snapshot_environment



@contextmanager
def operation_lock(run):
    with (Path(run)/'lifecycle-operation.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def prepare_replacement(run,source,timeout=60,recover=False):
    run=Path(run);source=Path(source).resolve(strict=True)
    with (run/'driver-replacement.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        guardian=read(run/'guardian.json')
        if not alive(guardian) or (run/'stop').exists() or (run/'ended.json').exists():
            raise ValueError('本轮没有可恢复的独立执行管理进程')
        token=uuid.uuid4().hex;deadline=time.monotonic()+timeout
        code=freeze_code(run,source=source,generation='driver-'+token)
        env=snapshot_environment()
        for script,flag in [('scripts/run_remote.py','--check-resume'),('native/controller.py','--check-handover')]:
            checked=subprocess.run([sys.executable,str(code/script),flag],capture_output=True,text=True,timeout=10,env=env)
            if checked.returncode:raise ValueError('替换代码预检失败：'+checked.stderr[-2000:])
        old=read(run/'driver.json',{})
        client=GuardianClient(run);client.generation=old.get('generation')
        if recover:
            client.call('fence-driver')
            # 强制恢复同时撤销旧 controller；包括只是暂停、可能重新醒来的进程。
            client.call('fence-controller')
        else:
            # 先升级 controller，再让旧 driver 释放；运行期任务始终由原执行进程持有。
            handover=subprocess.run([sys.executable,str(code/'scripts/handover.py'),'--run',str(run),
                '--source',str(code),'--timeout',str(min(120,max(2,deadline-time.monotonic())))],
                capture_output=True,text=True,timeout=timeout+2,env=env)
            if handover.returncode:raise RuntimeError('controller 交接失败，未替换 driver：'+handover.stdout+handover.stderr)
            atomic_json(run/'driver-replace.json',dict(token=token,code=str(code),old=old))
        while alive(old):
            if time.monotonic()>=deadline:raise RuntimeError('旧 driver 未能在期限内退出')
            time.sleep(.05)
        state=read(run/'driver-state.json',{})
        state['code']=str(code);atomic_json(run/'driver-state.json',state)
        atomic_json(run/'driver-replace-status.json',dict(state='PREPARED',token=token,code=str(code)))
        return code


def launch_driver(run,code):
    run=Path(run);client=GuardianClient(run)
    client.generation=read(run/'driver.json')['generation']
    child=client.spawn('driver',[sys.executable,str(code/'scripts/run_remote.py'),'--resume-run',str(run)],
        read(run/'driver-invocation.json')['arguments']['workspace'],snapshot_environment(),run/'driver-resume.log')
    deadline=time.monotonic()+30
    while read(run/'driver-ready.json',{}).get('pid')!=child.pid:
        if child.poll() is not None or time.monotonic()>=deadline:raise RuntimeError('新 driver 未完成认领')
        time.sleep(.05)
    return child
