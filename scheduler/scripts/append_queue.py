#!/usr/bin/env python3
"""向一个共享队列追加任务；本入口只写队列，不启动 controller。"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.queue import append_queue
from scheduler.scripts.sched_ctl import DEFAULT_HOME


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group()
    location.add_argument('--queue-file', type=Path)
    location.add_argument('--home', type=Path, default=DEFAULT_HOME, help='daemon 目录；默认 scheduler/runtime/daemon')
    parser.add_argument('--batch', type=Path, help='新增条目的 JSON 数组，每项须有全队列唯一的明确 id')
    parser.add_argument('--close', action='store_true', help='队列所有者停止接收新任务，等在途完成后退出')
    args = parser.parse_args(argv)
    if not args.batch and not args.close:
        parser.error('指定 --batch 或 --close')
    entries = json.loads(args.batch.read_text()) if args.batch else []
    append_queue(args.queue_file or args.home / 'queue.json', entries, close=args.close)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print(f'追加队列失败：{error}', file=sys.stderr)
        raise SystemExit(2)
