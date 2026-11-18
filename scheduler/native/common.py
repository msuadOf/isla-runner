"""原生后端的配置与原子文件。"""
import json
import os
import math
from pathlib import Path
import re
import tomllib
import uuid

SCHEDULER = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('ISLA_SCHEDULER_SOURCE_ROOT',SCHEDULER.parent)).resolve()
ENVIRONMENT = ('RUST_BACKTRACE', 'RUST_LOG', 'OMP_NUM_THREADS', 'LC_ALL', 'LANG', 'TZ',
               'ISLA_STATS', 'ISLA_EXPORT_SAMPLES', 'ISLA_RISCV_ALLOW_RESERVED_ENCODINGS', 'ISLA_RISCV_MODEL_TIMEOUT_MS')


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def process_identity(pid):
    """排除 zombie，并用启动时刻区分 PID 复用。"""
    try:
        fields = Path(f'/proc/{pid}/stat').read_text().rsplit(') ', 1)[1].split()
        return None if fields[0] in ('Z', 'X') else fields[19]
    except (FileNotFoundError, ProcessLookupError):
        return None


def dispatch_settings(config):
    """节点覆盖全局冷却；拒绝非有限时长，避免派发永久停住。"""
    native = config.get('native', {})
    policy = dict(dispatch_cooldown_seconds=native.get('dispatch_cooldown_seconds', 5),
                  poll_interval_seconds=native.get('poll_interval_seconds', 10),
                  skip_blocked_head=native.get('skip_blocked_head', False))
    for label, value, allow_zero in [
        ('dispatch_cooldown_seconds', policy['dispatch_cooldown_seconds'], True),
        ('poll_interval_seconds', policy['poll_interval_seconds'], False),
        *[(n['name'] + '.dispatch_cooldown_seconds', n['dispatch_cooldown_seconds'], True)
          for n in config['nodes'] if 'dispatch_cooldown_seconds' in n]
    ]:
        if (type(value) not in (int, float) or not math.isfinite(value)
                or value < 0 or not allow_zero and value == 0):
            raise ValueError(f'{label} 必须为有限的' + ('非负数' if allow_zero else '正数'))
    if type(policy['skip_blocked_head']) is not bool:
        raise ValueError('skip_blocked_head 必须为布尔值')
    return policy


def load_config(path=None, allow_empty=False, text=None):
    from scheduler.scripts.common import validate_work_dir
    if text is None:
        with Path(path or SCHEDULER / 'nodes.conf').open('rb') as stream:config=tomllib.load(stream)
    else:config=tomllib.loads(text)
    native = config.get('native', {})
    dispatch_settings(config)
    if 'storage_threshold_action' in native and native['storage_threshold_action'] not in ('stop', 'warn'):
        raise ValueError('native.storage_threshold_action 必须为 stop 或 warn')
    from scheduler.native.resilience import settings
    settings(native)
    lease = native.get('lease_seconds', 60)
    if (native.get('backend', 'ssh') != 'ssh' or type(lease) not in (int, float)
            or not math.isfinite(lease) or lease <= 0):
        raise ValueError('native 后端必须为 ssh，租约必须为正数')
    limits = native.get('direct_resource_limits', {})
    allowed = {'rss_limit_bytes', 'min_available_memory_bytes', 'log_stall_seconds', 'stop_on_oom'}
    if not isinstance(limits, dict) or set(limits) - allowed:
        raise ValueError('direct_resource_limits 字段非法')
    for key in allowed - {'stop_on_oom'}:
        if key in limits and (type(limits[key]) is not int or limits[key] < 0):
            raise ValueError(f'direct_resource_limits.{key} 必须为非负整数')
    if 'stop_on_oom' in limits and type(limits['stop_on_oom']) is not bool:
        raise ValueError('stop_on_oom 必须为布尔值')
    from scheduler.native.hotreload import validate_policy
    validate_policy(dict(default=limits,clauses=native.get('task_resource_limits',{})))
    if type(native.get('dispatch_paused',False)) is not bool:
        raise ValueError('dispatch_paused 必须为布尔值')
    nodes = config['nodes']
    names = set()
    for node in nodes:
        name = node['name']
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', name) or name in names:
            raise ValueError('节点名非法或重复')
        names.add(name)
        for key in ('cpus', 'weight'):
            if type(node.get(key)) is not int or node[key] <= 0:
                raise ValueError(f'{name}.{key} 必须为正整数')
        if type(node.get('priority')) is not int:
            raise ValueError('priority 必须为整数')
        guard = node.get('memory_guard', 'none')
        if guard not in ('none', 'systemd-run'):
            raise ValueError('memory_guard 必须为 none 或 systemd-run')
        rss_limit = node.get('rss_limit_bytes', limits.get('rss_limit_bytes', 32 * 1024**3))
        if type(rss_limit) is not int or rss_limit < 0 or guard == 'systemd-run' and rss_limit == 0:
            raise ValueError('节点 rss_limit_bytes 必须非负；systemd-run 需要正的单任务上限')
        if guard == 'systemd-run' and any(policy.get('rss_limit_bytes', rss_limit) <= 0
                                         for policy in native.get('task_resource_limits', {}).values()):
            raise ValueError('systemd-run 的每任务 RSS 覆盖必须为正数')
        max_jobs = node.get('max_jobs', 0)
        if type(max_jobs) is not int or max_jobs < 0:
            raise ValueError('max_jobs 必须为非负整数（0 表示不限）')
        reserved = node.get('reserved_cores',0)
        if type(reserved) is not int or not 0 <= reserved <= node['cpus']:
            raise ValueError('reserved_cores 必须是节点容量范围内的整数')
        if 'enable_gpus' in node and type(node['enable_gpus']) is not bool:
            raise ValueError('enable_gpus 必须为布尔值')
        external = node.get('external_cores', 0)
        if type(external) is not int or not 0 <= external <= node['cpus']:
            raise ValueError('external_cores 必须是节点容量范围内的整数')
        for key in ('address', 'ssh_user'):
            if not re.fullmatch(r'[A-Za-z0-9_.:-]+', node[key]) or node[key].startswith('-'):
                raise ValueError(f'非法 {key}')
        node['work_dir'] = node.get('work_dir', node.get('remote_runtime', 'scheduler/runtime'))
        validate_work_dir(node['work_dir'])
        if node.get('local'):
            resolved = (ROOT / Path(node['work_dir']).expanduser()).resolve()
            validate_work_dir(str(resolved))
            if resolved in (ROOT, SCHEDULER, Path.home().resolve()):
                raise ValueError('work_dir 必须使用独立的数据目录')
            node['work_dir'] = str(resolved)
    if not nodes and not allow_empty:
        raise ValueError('节点列表为空')
    return config
