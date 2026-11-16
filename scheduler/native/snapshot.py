"""每轮只复制调度器代码；不复制模型、任务输入或运行数据。"""
import os
from pathlib import Path
import shutil
import sys
from scheduler.native.common import SCHEDULER, ROOT, atomic_json


def freeze_code(run,source=SCHEDULER,activate=False,generation=None):
    run=Path(run);source=Path(source)
    destination=run/'code-generations'/generation/'scheduler' if generation else run/'code/scheduler'
    if generation and destination.exists():raise ValueError('交接代码代次已存在')
    for directory in ('native','scripts','integration'):
        for path in (source/directory).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix in ('.py','.mk'):
                target=destination/path.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
    atomic_json((destination.parent/'code-snapshot.json') if generation else run/'code-snapshot.json',dict(source=str(source),code=str(destination),source_root=os.environ.get('ISLA_SCHEDULER_SOURCE_ROOT',str(ROOT))))
    # 已导入的模块留在内存；后续惰性 import 也从同一快照读取。
    if activate:
        for name in ('scheduler','scheduler.native','scheduler.scripts','scheduler.integration'):
            if name in sys.modules:
                package=destination.joinpath(*name.split('.')[1:])
                sys.modules[name].__path__=[str(package)]
    return destination


def snapshot_environment():
    return dict(os.environ,ISLA_SCHEDULER_SOURCE_ROOT=os.environ.get('ISLA_SCHEDULER_SOURCE_ROOT',str(ROOT)))
