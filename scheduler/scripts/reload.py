#!/usr/bin/env python3
"""原子更新本轮控制文件；不向 driver／任务发送重启信号。"""
import argparse
import fcntl
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scheduler.native.common import atomic_json
from scheduler.native.hotreload import EventLog


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--job',action='append',default=[])
    parser.add_argument('--by',default='reload CLI')
    parser.add_argument('action',choices=['reload','pause','resume','cancel','handover'])
    args=parser.parse_args(argv);run=args.run.resolve(strict=True)
    if args.action=='handover':
        reason='本入口不执行代码交接；新版 driver 计划交接请用 scripts/handover.py --run RUN --source SCHEDULER，旧 daemon 仍须批间更新'
        EventLog(run,'command').write('rejected',run/'control.json',error=reason,claimed_by=args.by)
        print(reason,file=sys.stderr);return 2
    if args.action=='cancel' and not args.job:parser.error('cancel 必须指定 --job')
    with (run/'control-edit.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        path=run/'control.json';value=json.loads(path.read_text()) if path.exists() else {}
        if args.action in ('pause','resume'):value['paused']=args.action=='pause'
        elif args.action=='cancel':value['cancel']=sorted(set(value.get('cancel',[])+args.job))
        else:value['reload']=str(time.time_ns())
        value['updated_by']=args.by;atomic_json(path,value)
    return 0

if __name__=='__main__':raise SystemExit(main())
