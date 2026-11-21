"""可热更新的队列；完成 ID 为本轮不可重用的结果身份。"""
import copy
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re

def queue_outcome(result):
    """仅供状态视图：错误优先于执行器因保护而设置的 cancelled。"""
    from scheduler.native.stop_policy import INCOMPLETE_COUNTS, PATH_FAILURE_EXIT_CODES
    summary = result.get('summary') or {}
    report = result.get('sample_report')
    if (result.get('execution_confirmed') is False or result.get('infrastructure_error') or result.get('config_error')
            or result.get('infrastructure_lost') or result.get('remote_state') == 'unknown'
            or result.get('return_code') in PATH_FAILURE_EXIT_CODES
            or result.get('problem') or result.get('error_count') or result.get('errors')
            or result.get('rss_resource_terminated')
            or any(summary.get(k, 0) for k in INCOMPLETE_COUNTS)
            or summary.get('status') == 'partial'
            or report is not None and (not report.get('completed')
                or report.get('unaccepted_sample_ids') or report.get('inconsistent'))):
        return 'error'
    if result.get('timed_out') or result.get('return_code') == 124:
        return 'timeout'
    if result.get('cancelled'):
        return 'cancelled'
    return 'success' if result.get('return_code') == 0 else 'error'


@contextmanager
def queue_lock(path):
    """锁独立文件；队列本体经 rename 替换后锁仍有效。"""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield path


def initialize_queue(path, entries):
    from scheduler.native.common import atomic_json
    with queue_lock(path) as target:
        if not target.exists():
            atomic_json(target, entries)


def append_queue(path, entries, *, close=False, session=None, config_path=None, sessions_path=None):
    """多个提交方共用读改写锁和原子发布；相同 ID 的同一内容可重试。"""
    from scheduler.native.common import atomic_json
    from scheduler.native.sessions import DEFAULT_SESSION, session_name, submission_sessions
    if not isinstance(entries, list) or type(close) is not bool:
        raise ValueError('追加内容必须为数组，close 必须为布尔值')
    known_sessions = submission_sessions(config_path, sessions_path) if entries or session is not None else set()
    if session is not None and session_name(session) not in known_sessions:
        raise ValueError(f'未知会话 {session!r}，请核对 sessions.toml')
    with queue_lock(path) as target:
        value = json.loads(target.read_text()) if target.exists() else []
        rows = value.get('clauses') if isinstance(value, dict) else value
        if not isinstance(rows, list):
            raise ValueError('队列必须为数组或 {clauses:[...]}')
        if isinstance(value, dict) and value.get('closed', False) and entries:
            raise ValueError('队列已关闭，不能追加')
        by_id = {}
        for index, entry in enumerate([*rows, *entries]):
            if not isinstance(entry, dict) or not isinstance(entry.get('id'), str) or not re.fullmatch(r'[A-Za-z0-9_.-]+', entry['id']):
                raise ValueError('共享队列的每项必须有明确、合法的字符串 id')
            if index >= len(rows):
                if session is not None and 'session' not in entry:
                    entry = dict(entry, session=session)
                entry_session = session_name(entry.get('session', DEFAULT_SESSION))
                if entry_session not in known_sessions:
                    raise ValueError(f'未知会话 {entry_session!r}，请核对 sessions.toml')
            name = entry['id']
            if name in by_id:
                if index < len(rows) or by_id[name] != entry:
                    raise ValueError(f'队列 ID 重复或内容冲突：{name}')
            else:
                by_id[name] = entry
        merged = list(by_id.values())
        if isinstance(value, dict):
            updated = dict(value, clauses=merged)
            if close: updated['closed'] = True
        else:
            updated = dict(clauses=merged, closed=True) if close else merged
        atomic_json(target, updated)
        return updated


def clause_of(entry):
    if entry.get('clause'):return entry['clause']
    if entry.get('command_task'):return json.loads(Path(entry['command_task']).read_text())['id']
    argv=entry.get('argv',[])
    for i,arg in enumerate(argv):
        if arg.startswith('--clause='):return arg.split('=',1)[1]
        if arg=='--clause' and i+1<len(argv):return argv[i+1]
    raise ValueError('队列项缺少 clause')


class QueueState:
    def __init__(self,templates,prepare,node_names=None):
        # 可传名称集合或读取当前配置的回调；旧调用者无需提供。
        self.templates=copy.deepcopy(templates);self.prepare=prepare;self.node_names=node_names
        self.entries={};self.active={};self.done=set();self.identities={}
        self.apply(templates)

    def normalize(self,value):
        from scheduler.native.sessions import DEFAULT_SESSION, session_name
        rows=value.get('clauses') if isinstance(value,dict) else value
        if not isinstance(rows,list):raise ValueError('队列必须为数组或 {clauses:[...]}')
        result={};known=None
        for index,row in enumerate(rows):
            if isinstance(row,str):row=dict(clause=row)
            if not isinstance(row,dict):raise ValueError('队列条目必须为对象')
            entry=copy.deepcopy(row)
            if 'argv' not in entry and not entry.get('command_task'):
                clause=clause_of(entry)
                base=next((e for e in self.templates if clause_of(e)==clause),self.templates[0] if self.templates else None)
                if base is None or 'argv' not in base:raise ValueError('新增 clause 需要完整 argv 或初始命令模板')
                original=clause_of(base);entry=dict(copy.deepcopy(base),**entry)
                if 'timeout' not in row:entry.pop('timeout',None)
                if 'nodes' not in row:entry.pop('nodes',None)
                if 'session' not in row:entry.pop('session',None)
                entry['id']=row.get('id',clause)
                argv=entry['argv']
                if original!=clause and any(a.startswith('--check-samples') for a in argv):
                    raise ValueError('新 clause 不能继承其他 clause 的 check-samples；请提供完整 argv')
                for i,arg in enumerate(argv):
                    if arg.startswith('--clause='):argv[i]='--clause='+clause
                    elif arg=='--clause':argv[i+1]=clause
                    elif arg.startswith('--path-cache-write=') and original!=clause:
                        if not arg.endswith(original):raise ValueError('缓存目录模板无法区分 clause；请提供完整 argv')
                        argv[i]=arg[:-len(original)]+clause
                    elif arg=='--path-cache-write' and original!=clause:
                        if not argv[i+1].endswith(original):raise ValueError('缓存目录模板无法区分 clause；请提供完整 argv')
                        argv[i+1]=argv[i+1][:-len(original)]+clause
            if not entry.get('command_task') and (not isinstance(entry.get('argv'),list) or any(not isinstance(x,str) for x in entry['argv'])):
                raise ValueError('argv 必须为字符串数组')
            name=str(entry.get('id',index));clause=clause_of(entry)
            if not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or name in result:raise ValueError('队列 ID 非法或重复')
            if not re.fullmatch(r'[A-Za-z0-9_]+',clause):raise ValueError('clause 非法')
            if type(entry.get('priority',0)) is not int or type(entry.get('cancel',False)) is not bool:raise ValueError('priority／cancel 类型非法')
            entry['session'] = session_name(entry.get('session', DEFAULT_SESSION))
            if 'nodes' in entry:
                nodes=entry['nodes']
                if not isinstance(nodes,list) or not nodes or any(not isinstance(n,str) or not n for n in nodes):
                    raise ValueError('nodes 必须为非空字符串数组')
                if known is None and self.node_names is not None:
                    known=set(self.node_names() if callable(self.node_names) else self.node_names)
                if known is not None and not set(nodes)<=known:
                    raise ValueError('nodes 包含 nodes.conf 中不存在的节点：'+', '.join(sorted(set(nodes)-known)))
            if name in self.identities and self.identities[name]!=clause:raise ValueError('已提交 ID 不可换 clause；重排需显式稳定 id')
            entry.update(id=name,clause=clause,priority=entry.get('priority',0),cancel=entry.get('cancel',False))
            result[name]=entry
        return result

    def apply(self,value):
        candidate=self.normalize(value)
        # 先验证整个修订；prepare 不能启动任务或写请求。
        for name,entry in candidate.items():
            if name not in self.active and name not in self.done:self.prepare(copy.deepcopy(entry))
        self.entries=candidate

    def pending(self):
        return sorted([e for name,e in self.entries.items() if name not in self.active and name not in self.done and not e['cancel']],key=lambda e:-e['priority'])

    def started(self,name):
        self.active[name]=copy.deepcopy(self.entries[name]);self.identities[name]=clause_of(self.entries[name])

    def finished(self,name):
        self.done.add(name);self.active.pop(name,None)

    def explicit_cancels(self):return [name for name,e in self.entries.items() if e.get('cancel')]
