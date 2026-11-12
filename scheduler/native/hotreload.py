"""配置发布、审计与文件轮询；失败修订不会替换已接受的值。"""
import copy
import fcntl
import json
import os
from pathlib import Path
import re
import time

from scheduler.native.common import atomic_json

LIMIT_FIELDS={'rss_limit_bytes','min_available_memory_bytes','log_stall_seconds','stop_on_oom'}


def validate_limits(limits):
    if not isinstance(limits,dict) or set(limits)-LIMIT_FIELDS:raise ValueError('资源阈值字段非法')
    for key,value in limits.items():
        if key=='stop_on_oom':
            if type(value) is not bool:raise ValueError('stop_on_oom 必须为布尔值')
        elif type(value) is not int or value<0:raise ValueError(f'{key} 必须为非负整数')
    if limits.get('rss_limit_bytes')==0 and limits.get('min_available_memory_bytes',0)<=0:
        raise ValueError('取消RSS限额必须设置正的可用内存底线')
    return copy.deepcopy(limits)


def validate_policy(policy):
    if not isinstance(policy,dict) or set(policy)-{'default','clauses','jobs','updated_by'}:
        raise ValueError('resource-limits.json 字段非法')
    default=validate_limits(policy.get('default',{}))
    for group in ('clauses','jobs'):
        if not isinstance(policy.get(group,{}),dict):raise ValueError(f'{group} 必须为对象')
        for name,limits in policy.get(group,{}).items():
            if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+',name):raise ValueError('资源覆盖名称非法')
            if not isinstance(limits,dict):raise ValueError('资源覆盖必须为对象')
            validate_limits(dict(default,**limits))
    return copy.deepcopy(policy)


def limits_for(policy,clause,job_id,base=None):
    value=dict(base or {})
    value.update(policy.get('default',{}))
    value.update(policy.get('clauses',{}).get(clause,{}))
    value.update(policy.get('jobs',{}).get(job_id,{}))
    return validate_limits(value)


def fields_changed(before,after,prefix=''):
    if isinstance(before,dict) and isinstance(after,dict):
        output={}
        for key in sorted(before.keys()|after.keys()):
            output.update(fields_changed(before.get(key),after.get(key),prefix+'.'+key if prefix else key))
        return output
    return {} if before==after else {prefix:dict(before=before,after=after)}


class EventLog:
    def __init__(self,run,component):self.run=Path(run);self.component=component
    def write(self,status,path,changes=None,error=None,claimed_by=None,**extra):
        path=Path(path)
        with (self.run/'reload-events.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            try:file_uid=path.stat().st_uid
            except OSError:file_uid=None
            record=dict(timestamp=time.time(),component=self.component,status=status,file=str(path),
                        actor_uid=os.getuid(),file_uid=file_uid,
                        claimed_by=claimed_by,changes=changes or {},**extra)
            if error:record['error']=str(error)
            with (self.run/'reload-events.jsonl').open('a') as stream:stream.write(json.dumps(record,ensure_ascii=False)+'\n')
            target=self.run/'reload-summary.json'
            summary=json.loads(target.read_text()) if target.exists() else dict(counts={},total=0)
            summary['counts'][status]=summary['counts'].get(status,0)+1;summary['total']+=1
            atomic_json(target,summary)


class FilePoller:
    def __init__(self,events):self.events=events;self.seen={};self.accepted={}
    def poll(self,path,parse,apply,force=False):
        path=Path(path)
        try:raw=path.read_bytes()
        except FileNotFoundError:
            if str(path) not in self.seen:return False
            raw=None
        except OSError as error:
            self.events.write('rejected',path,error=error);return False
        key=str(path)
        if not force and self.seen.get(key,object())==raw:return False
        self.seen[key]=raw
        try:
            if raw is None:raise ValueError('文件被删除，保留最后配置；恢复默认请写空对象')
            value=parse(raw.decode())
            changes=fields_changed(self.accepted.get(key),value)
            apply(value)
        except Exception as error:
            self.events.write('rejected',path,error=error);return False
        self.accepted[key]=copy.deepcopy(value)
        self.events.write('applied',path,changes,claimed_by=value.get('updated_by') if isinstance(value,dict) else None)
        return True
