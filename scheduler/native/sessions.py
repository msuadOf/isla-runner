"""共享队列的会话只引用节点名；节点属性由 nodes.conf 管理。"""
from pathlib import Path
import re
import tomllib

from scheduler.native.common import SCHEDULER, load_config


DEFAULT_SESSION = 'default'


def session_name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+', value):
        raise ValueError('session 必须为非空的会话名，仅允许字母、数字、点、下划线和连字符')
    return value


def session_config_path(config_path=None, sessions_path=None):
    if sessions_path is not None:
        return Path(sessions_path).absolute()
    return Path(config_path or SCHEDULER / 'nodes.conf').resolve().with_name('sessions.toml')


def validate_sessions(value, node_names):
    tables = value.get('sessions', {})
    if set(value) - {'sessions'} or not isinstance(tables, dict):
        raise ValueError('sessions.toml 只允许 [sessions.NAME] 表')
    sessions = {}
    for name, table in tables.items():
        session_name(name)
        nodes = table.get('nodes') if isinstance(table, dict) and set(table) == {'nodes'} else None
        if not isinstance(nodes, list) or not nodes or any(not isinstance(node, str) or not node for node in nodes):
            raise ValueError(f'sessions.{name}.nodes 必须为非空的节点名数组')
        unknown = set(nodes) - node_names
        if unknown:
            raise ValueError(f'sessions.{name}.nodes 引用了 nodes.conf 中不存在的节点：' + ', '.join(sorted(unknown)))
        sessions[name] = nodes
    return sessions


def submission_sessions(config_path=None, sessions_path=None):
    path = session_config_path(config_path, sessions_path)
    try:
        value = tomllib.loads(path.read_text())
    except FileNotFoundError:
        if sessions_path is not None:
            raise
        return {DEFAULT_SESSION}
    node_names = {node['name'] for node in load_config(config_path, allow_empty=True)['nodes']}
    return {DEFAULT_SESSION, *validate_sessions(value, node_names)}
