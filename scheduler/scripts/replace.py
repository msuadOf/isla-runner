#!/usr/bin/env python3
"""替换明确 run 的 driver；共享 daemon 使用 sched_ctl replace。"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scheduler.native.replacement import prepare_replacement,launch_driver,operation_lock


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True);parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--timeout',type=float,default=60);parser.add_argument('--recover',action='store_true')
    args=parser.parse_args()
    with operation_lock(args.run):
        code=prepare_replacement(args.run,args.source,args.timeout,args.recover)
        child=launch_driver(args.run,code)
    print(json.dumps(dict(driver_pid=child.pid,code=str(code)),ensure_ascii=False))
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,RuntimeError,OSError) as error:
        print(str(error),file=sys.stderr);raise SystemExit(1)
