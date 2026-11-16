"""原 driver 暂停入队、预检新快照并替换唯一 controller 子进程。"""
import json
from pathlib import Path
import subprocess
import sys
import time

from scheduler.native.common import atomic_json
from scheduler.native.handover import PROTOCOL, EXIT_HANDOVER, read
from scheduler.native.snapshot import freeze_code, snapshot_environment


class DriverHandover:
    def __init__(self, run, owners, launch):
        self.run = Path(run)
        self.owners = owners
        self.launch = launch

    def reply(self, request, state, **fields):
        value = dict(token=request['token'], state=state, **fields)
        atomic_json(self.run / 'handover-results' / (request['token'] + '.json'), value)
        return value

    def tick(self):
        self.owners.service()
        time.sleep(.05)

    def replace(self, controller, code_root):
        path = self.run / 'handover-request.json'
        request = read(path)
        if request is None:
            return controller, code_root
        path.unlink()
        try:
            if request['protocol'] != PROTOCOL or time.monotonic() + 2 >= request['deadline']:
                raise ValueError('交接协议不兼容或窗口不足')
            # 每个目标代码代次独立保存，原 proxy 与 worker 的快照路径不会改变。
            candidate = freeze_code(self.run, source=Path(request['source']), generation=request['token'])
            result = subprocess.run([sys.executable, str(candidate / 'native/controller.py'), '--check-handover'],
                capture_output=True, text=True, timeout=min(10, request['deadline'] - time.monotonic()),
                env=snapshot_environment())
            if result.returncode or json.loads(result.stdout).get('protocol') != PROTOCOL:
                raise ValueError('新代码加载或协议预检失败：' + result.stderr[-2000:])
            if (self.run / 'stop').exists() or controller.poll() is not None:
                raise ValueError('原 controller 正在停止或已退出')
            atomic_json(self.run / 'handover-controller.json', request)
            while controller.poll() is None:
                state = read(self.run / 'handover.json', {})
                if state.get('token') == request['token'] and state.get('state') == 'REJECTED':
                    raise ValueError(state['error'])
                if time.monotonic() >= request['deadline']:
                    # 原进程仍活着时，不允许强制抢锁或启动第二个 controller。
                    self.reply(request, 'REJECTED', error='原 controller 未在交接期限内退场')
                    return controller, code_root
                self.tick()
            state = read(self.run / 'handover.json', {})
            if controller.returncode != EXIT_HANDOVER or state.get('state') != 'RELEASED' or state.get('token') != request['token']:
                raise RuntimeError('原 controller 未按交接协议退出')
            # wait 回收旧进程后才启动新 controller；不复用旧 ready。
            for root in (candidate, code_root):
                if (self.run / 'stop').exists() or time.monotonic() + 1 >= request['deadline']:
                    break
                controller = self.launch(root, request['token'])
                while controller.poll() is None and time.monotonic() < request['deadline']:
                    ready = read(self.run / 'ready.json', {})
                    state = read(self.run / 'handover.json', {})
                    if (ready.get('pid') == controller.pid and ready.get('token') == request['token'] and
                        ready.get('generation') == state.get('generation') and state.get('state') == 'COMMITTED'):
                        label = 'COMMITTED' if root == candidate else 'ROLLED_BACK'
                        self.reply(request, label, controller=ready, code=str(root))
                        return controller, root
                    self.tick()
                if controller.poll() is None:
                    # 超时的新进程可能已取得锁；只能按普通停止收尾，禁止另起竞争者。
                    (self.run / 'stop').touch()
                    controller.terminate()
                    controller.wait(timeout=40)
                    break
            self.reply(request, 'FAILED', error='新 controller 及兼容旧代码未能在期限内恢复')
            (self.run / 'stop').touch()
            return controller, code_root
        except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as error:
            self.reply(request, 'REJECTED', error=str(error))
            return controller, code_root
