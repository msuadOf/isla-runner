#!/usr/bin/env python3
"""向一个共享队列追加任务；本入口只写队列，不启动 controller。"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.queue import append_queue
from scheduler.scripts.sched_ctl import DEFAULT_HOME, read_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group()
    location.add_argument('--queue-file', type=Path)
    location.add_argument('--home', type=Path, default=DEFAULT_HOME, help='daemon 目录；默认 scheduler/runtime/daemon')
    parser.add_argument('--batch', type=Path, help='新增条目的 JSON 数组，每项须有全队列唯一的明确 id')
    parser.add_argument('--session', help='为批次中省略 session 的新增条目指定会话')
    parser.add_argument('--config', type=Path, help='共享 daemon 使用的 nodes.conf')
    parser.add_argument('--sessions-config', type=Path, help='共享 daemon 使用的会话配置')
    parser.add_argument('--close', action='store_true', help='队列所有者停止接收新任务，等在途完成后退出')
    args = parser.parse_args(argv)
    if not args.batch and not args.close:
        parser.error('指定 --batch 或 --close')
    if args.session is not None and not args.batch:
        parser.error('--session 需要 --batch')
    entries = json.loads(args.batch.read_text()) if args.batch else []
    saved = (read_json(args.home / 'run/driver-invocation.json', {}).get('arguments', {})
             if entries and args.queue_file is None else {})
    append_queue(args.queue_file or args.home / 'queue.json', entries, close=args.close,
                 session=args.session, config_path=args.config or saved.get('config'),
                 sessions_path=args.sessions_config or saved.get('sessions_config'))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print(f'追加队列失败：{error}', file=sys.stderr)
        raise SystemExit(2)
