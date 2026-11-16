#!/usr/bin/env python3
"""向明确指定的 run 请求计划交接；不调用 daemon start/stop/restart。"""
import argparse
import fcntl
import json
from pathlib import Path
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.common import atomic_json
from scheduler.native.handover import PROTOCOL, alive, read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True, help='新 scheduler 源目录')
    parser.add_argument('--timeout', type=float, default=30, help='包括准备与认领的总秒数')
    args = parser.parse_args()
    if not 2 <= args.timeout <= 120:
        parser.error('timeout 须在 2 到 120 秒之间')
    run = args.run.resolve(strict=True)
    source = args.source.resolve(strict=True)
    identity = read(run / 'run-identity.json', {})
    if identity.get('protocol') != PROTOCOL or not alive(read(run / 'driver.json')):
        raise ValueError('该 run 没有部署兼容交接能力，或原 driver 已退出')
    if (run / 'stop').exists() or (run / 'ended.json').exists():
        raise ValueError('该 run 已停止或正在停止')
    with (run / 'handover-request.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = read(run / 'handover-request.json')
        state = read(run / 'handover.json', {})
        if previous or state.get('state') in ('PREPARING', 'PREPARED', 'RELEASED'):
            raise ValueError('已有交接正在进行')
        token = uuid.uuid4().hex
        request = dict(token=token, protocol=PROTOCOL, source=str(source), deadline=time.monotonic()+args.timeout)
        atomic_json(run / 'handover-request.json', request)
        while time.monotonic() < request['deadline'] + 2:
            reply = read(run / 'handover-results' / (token + '.json'))
            if reply:
                print(json.dumps(reply, ensure_ascii=False))
                return 0 if reply['state'] == 'COMMITTED' else 1
            if not alive(read(run / 'driver.json')):
                raise RuntimeError('driver 已退出，交接失败')
            time.sleep(.05)
        raise RuntimeError('交接未确认；须查看 handover.json，不能据此强制重启')


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('scheduler handover: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
