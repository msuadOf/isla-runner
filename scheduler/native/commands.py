"""显式通用命令：声明输入和资源，复用监督器，不猜测业务参数的文件角色。"""
import json
import os
from pathlib import Path
import re
import sys


def relative(value):
    if not isinstance(value, str) or not value:
        raise ValueError('相对路径必须为非空字符串')
    path = Path(value)
    if path.is_absolute() or '..' in path.parts or path == Path('.') or path.parts[0] == '_scheduler':
        raise ValueError('输入、输出和链接名称必须是 cwd 内的相对路径，且不能占用 _scheduler')
    return path


def validate(task):
    required = {'id', 'argv', 'cores', 'inputs', 'outputs'}
    if not isinstance(task, dict) or not required <= set(task) or set(task) - required - {'environment', 'links'}:
        raise ValueError('通用任务字段不符')
    if not isinstance(task['id'], str) or not re.fullmatch(r'[A-Za-z0-9_]+', task['id']):
        raise ValueError('通用任务 id 必须是安全名称')
    if type(task['cores']) is not int or task['cores'] <= 0:
        raise ValueError('通用任务必须声明正整数 cores')
    if (not isinstance(task['argv'], list) or not task['argv']
            or not all(isinstance(word, str) and '\0' not in word for word in task['argv'])):
        raise ValueError('argv 必须是非空字符串数组')
    if not (task['argv'][0].startswith('/') or task['argv'][0].startswith('~/')):
        raise ValueError('通用命令使用绝对路径或 ~/ 路径，不猜测可执行文件位置')
    if not isinstance(task['inputs'], dict) or not isinstance(task['outputs'], list):
        raise ValueError('必须显式声明 inputs 对象和 outputs 数组')
    for name, source in task['inputs'].items():
        relative(name)
        if not isinstance(source, str) or not Path(source).is_absolute():
            raise ValueError('输入来源必须是本机绝对路径')
    for name in task['outputs']:
        output = relative(name)
        for name in task['inputs']:
            source = relative(name)
            if source == output or output in source.parents:
                raise ValueError('输入与可写输出冲突')
    environment = task.get('environment', {})
    if not isinstance(environment, dict) or any(
            not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key) or not isinstance(value, str) or '\0' in value
            for key, value in environment.items()):
        raise ValueError('环境变量名称或值非法')
    links = task.get('links', {})
    if not isinstance(links, dict):
        raise ValueError('links 必须是名称到目标的映射')
    for name, target in links.items():
        relative(name)
        if (name in task['inputs'] or name in task['outputs'] or not isinstance(target, str)
                or not (target.startswith('/') or target.startswith('~/'))):
            raise ValueError('链接与输入输出冲突，或目标不是已部署的绝对/主目录路径')
    return task


def prepare_task(path, cwd, timeout, supervisor, threads=None):
    Path(cwd).resolve(strict=True)
    path = Path(path).resolve(strict=True)
    task = validate(json.loads(path.read_text()))
    if threads is not None and threads != task['cores']:
        raise ValueError('--threads 与任务 cores 不一致')
    command = ['python3', str(supervisor), 'run', '--clause', task['id'], '--',
               'timeout', '--signal=TERM', '--kill-after=30s', timeout,
               'python3', str(Path(__file__).resolve()), str(path)]
    return command, dict(task, spec_path=str(path))


def describe_task(argv, cwd, task):
    spec_path = task['spec_path']
    value = validate({key: value for key, value in task.items() if key != 'spec_path'})
    if (len(argv) != 13 or argv[2:9] != ['run', '--clause', value['id'], '--',
            'timeout', '--signal=TERM', '--kill-after=30s']
            or Path(argv[1]).name != 'solve_process.py' or argv[10] != 'python3'
            or Path(argv[11]).name != 'commands.py' or argv[12] != spec_path):
        raise ValueError('command_task 必须使用既有 solve_process/timeout/commands.py 启动方式')
    return dict(original_argv=list(argv), cwd=str(Path(cwd).resolve()), cores=value['cores'],
                clause=value['id'], binary_index=10, direct=True, command_task=dict(value, spec_path=spec_path))


def sniff_task(description, workspace):
    cwd = Path(description['cwd'])
    prefix = cwd.relative_to(workspace).as_posix()
    task = description['command_task']
    files = {f'{prefix}/{name}': str(Path(source).resolve(strict=True)) for name, source in task['inputs'].items()}
    for source in files.values():
        if not Path(source).is_file():
            raise ValueError('通用任务输入只接受文件')
    argv = list(description['original_argv'])
    for index, logical in [(1, '_scheduler/solve_process.py'), (11, '_scheduler/commands.py'),
                           (12, '_scheduler/task.json')]:
        files[logical] = str(Path(argv[index]).resolve(strict=True))
        argv[index] = os.path.relpath(logical, prefix)
    return dict(description, effective_argv=argv, cwd=prefix, files=files,
                outputs=task['outputs'], output_directories=[])


def execute(path):
    task = validate(json.loads(Path(path).read_text()))
    for name, target in task.get('links', {}).items():
        link = relative(name)
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(os.path.expanduser(target))
    environment = dict(os.environ, **{key: os.path.expanduser(value)
                                      for key, value in task.get('environment', {}).items()})
    argv = [os.path.expanduser(value) for value in task['argv']]
    os.execvpe(argv[0], argv, environment)


if __name__ == '__main__':
    execute(sys.argv[1])
