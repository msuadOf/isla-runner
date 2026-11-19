"""Controller 的热配置事务与只影响新派发的 CPU 准入。"""
import copy
import json
from pathlib import Path
import threading
import time
import sys
import tomllib

from scheduler.native import transport
from scheduler.native.common import atomic_json, load_config, dispatch_settings
from scheduler.native.cpu import CPUWindow
from scheduler.native.hotreload import EventLog, FilePoller, limits_for, validate_policy, fields_changed
from scheduler.native.resilience import settings
from scheduler.native.queue import QueueState
from scheduler.native.sessions import session_config_path, validate_sessions
from scheduler.native.worker import DEFAULT_STORAGE_THRESHOLD_ACTION
from scheduler.native.handover import read as read_handover

HOT_NODE={'priority','weight','external_cores','reserved_cores','enable_gpus','max_jobs','dispatch_cooldown_seconds','memory_guard','rss_limit_bytes'}
HOT_NATIVE={'resilience','direct_resource_limits','task_resource_limits','dispatch_paused','dispatch_cooldown_seconds','poll_interval_seconds','skip_blocked_head'}
RUNTIME_NATIVE={'direct_storage_guard','direct_continue_on_timeout','direct_continue_on_error'}


class LiveController:
    def init_live(self,config_path=None,node_filter=None,sessions_path=None):
        self.config_path=Path(config_path).resolve() if config_path else None
        self.node_filter=set(node_filter) if node_filter else None
        # 名称校验使用完整配置；全局 --node 只缩小实际派发候选。
        full_config=load_config(self.config_path,allow_empty=True) if self.config_path else self.config
        self.queue_node_names={n['name'] for n in full_config['nodes']}
        self.sessions_path = session_config_path(config_path, sessions_path) if config_path or sessions_path else None
        self.queue_sessions = {}
        self.reload_events=EventLog(self.run,'controller')
        self.watcher=FilePoller(self.reload_events)
        self.resource_overrides={}
        self.policy_revision=0
        self.wall_timeout_seconds=None
        self.control_override=None
        self.dispatch_paused=self.config.get('native',{}).get('dispatch_paused',False)
        self.runtime_started=False
        self.monitored=set();self.resource_workers={};self.cpu_workers={};self.drain_threads=[]
        self.last_policy_acks={}
        self.queue_policy=None
        self.queue_history={}
        self.last_reload_token=None
        self.reload_requested=False
        for node in self.qos.nodes.values():self.legacy_cpu_notice(node)

    def legacy_cpu_notice(self,node):
        if 'external_cores' in node:
            print(f"scheduler: {node['name']} external_cores 现为他人占用下限／回退；静态预留请用 reserved_cores",file=sys.stderr,flush=True)
            self.reload_events.write('notice',self.config_path or self.run/'invocation.json',
                {'external_cores':dict(value=node['external_cores'],meaning='他人占用下限／采样回退；静态预留请用 reserved_cores')},node=node['name'])

    def config_policy(self,config=None):
        native=(config or self.config).get('native',{})
        return dict(default=native.get('direct_resource_limits',{}),clauses=native.get('task_resource_limits',{}))

    def effective_limits(self,job,config=None,overrides=None):
        manifest=job['manifest']
        current=config or self.config
        node=next((n for n in current['nodes'] if n['name']==job.get('node')),self.qos.nodes.get(job.get('node'),{}))
        configured=self.config_policy(current)
        configured['default']=dict(configured['default'])
        if 'rss_limit_bytes' in node:configured['default']['rss_limit_bytes']=node['rss_limit_bytes']
        base=limits_for(configured,manifest['clause'],job['job_id'])
        policy=self.resource_overrides if overrides is None else overrides
        entry_id=manifest.get('entry_id') or job['job_id']
        value=limits_for(policy,manifest['clause'],entry_id,base)
        if entry_id!=job['job_id'] and job['job_id'] in policy.get('jobs',{}):
            from scheduler.native.hotreload import validate_limits
            value=validate_limits(dict(value,**policy['jobs'][job['job_id']]))
        if (manifest.get('memory_guard',node.get('memory_guard'))=='systemd-run'
            and value.get('rss_limit_bytes',32*1024**3)<=0):
            raise ValueError('systemd-run 需要正的单任务 RSS 上限')
        return value

    def publish_policy(self,job):
        self.assert_current()
        if not (job.get('manifest',{}).get('direct') or job.get('manifest',{}).get('memory_guard')=='systemd-run'):return
        policy=dict(revision=self.policy_revision,resource_limits=self.effective_limits(job))
        atomic_json(self.run/'jobs'/job['job_id']/'control-policy.json',policy)

    def policy_for(self,job):
        if not (job.get('manifest',{}).get('direct') or job.get('manifest',{}).get('memory_guard')=='systemd-run'):return None
        with self.lock:return dict(revision=self.policy_revision,resource_limits=self.effective_limits(job))

    def ack_policy(self,job,report):
        revision=report.get('resource_policy_revision')
        if revision is not None and self.last_policy_acks.get(job['job_id'])!=revision:
            self.last_policy_acks[job['job_id']]=revision
            self.reload_events.write('worker_applied',self.run/'jobs'/job['job_id']/'control-policy.json',
                {'revision':revision,'resource_limits':report.get('resource_limits')},job_id=job['job_id'],attempt_id=job['attempt_id'])

    def validate_policy_combination(self,config,overrides):
        base=self.config_policy(config)
        clauses={'__default__',*base.get('clauses',{}),*overrides.get('clauses',{})}
        jobs={'__default__',*overrides.get('jobs',{})}
        for node in [None,*[n['name'] for n in config['nodes']]]:
            for clause in clauses:
                for job_id in jobs:
                    self.effective_limits(dict(job_id=job_id,node=node,manifest=dict(clause=clause)),config=config,overrides=overrides)

    def apply_resource_policy(self,value):
        value=validate_policy(value)
        with self.lock:
            self.validate_policy_combination(self.config,value)
            for job in self.jobs.values():
                if job.get('manifest',{}).get('direct') or job.get('manifest',{}).get('memory_guard')=='systemd-run':self.effective_limits(job,overrides=value)
            self.resource_overrides=value;self.policy_revision+=1
            for job in self.jobs.values():self.publish_policy(job)

    def apply_control(self,value):
        self.assert_current()
        if not isinstance(value,dict) or set(value)-{'paused','cancel','updated_by','reload'}:raise ValueError('control.json 字段非法')
        if 'paused' in value and type(value['paused']) is not bool:raise ValueError('paused 必须为布尔值')
        cancel=value.get('cancel',[])
        if not isinstance(cancel,list) or any(not isinstance(x,str) or '/' in x or x in ('.','..') for x in cancel):
            raise ValueError('cancel 必须为 job id 数组')
        with self.lock:
            if value.get('reload')!=self.last_reload_token:
                self.last_reload_token=value.get('reload');self.reload_requested=True
            self.control_override=value.get('paused')
            self.dispatch_paused=value.get('paused',self.config.get('native',{}).get('dispatch_paused',False))
            if cancel:self.current_queue_entries()
            for name in cancel:(self.run/'cancel'/name).touch()
            self.changed.set()

    def apply_wall(self,value):
        seconds=value.get('wall_timeout_seconds')
        cap=value.get('cap_seconds',float('inf'))
        if type(seconds) not in (int,float) or not 0<seconds<=cap or not __import__('math').isfinite(seconds):
            raise ValueError('wall_timeout_seconds 必须为正数且不超过 cap_seconds')
        with self.lock:self.wall_timeout_seconds=seconds

    def freeze_job_policy(self,job,remote_manifest=None):
        with self.lock:
            if job.get('policy_frozen') or job.get('state')=='RUNNING':return
            manifest=job['manifest']
            manifest['memory_guard']=self.qos.nodes.get(job.get('node'),{}).get('memory_guard','none')
            manifest['storage_threshold_action'] = self.config.get('native', {}).get('storage_threshold_action', DEFAULT_STORAGE_THRESHOLD_ACTION)
            if remote_manifest is not None:
                remote_manifest['memory_guard'] = manifest['memory_guard']
                remote_manifest['storage_threshold_action'] = manifest['storage_threshold_action']
            if manifest.get('direct') or manifest['memory_guard']=='systemd-run':
                limits=self.effective_limits(job)
                manifest['resource_limits']=limits
                self.publish_policy(job)
                if remote_manifest is not None:remote_manifest['resource_limits']=dict(limits)
                if manifest.get('direct') and self.wall_timeout_seconds is not None:
                    duration=f'{self.wall_timeout_seconds:g}s'
                    manifest['original_argv'][manifest['binary_index']-1]=duration
                    if remote_manifest is not None:
                        remote_manifest['effective_argv'][remote_manifest['binary_index']-1]=duration
                        remote_manifest['original_argv'][remote_manifest['binary_index']-1]=duration
                    job['wall_timeout_seconds']=self.wall_timeout_seconds
            job['policy_frozen']=True

    def reload_config(self,value):
        value=copy.deepcopy(value)
        dispatch_policy=dispatch_settings(value)
        with self.lock:
            old_nodes={n['name']:n for n in self.config['nodes']}
            new_nodes={n['name']:n for n in value['nodes'] if self.node_filter is None or n['name'] in self.node_filter}
            for name,node in new_nodes.items():
                previous=old_nodes.get(name) or self.qos.nodes.get(name)
                if previous:
                    for key in set(node)|set(old_nodes.get(name,{})):
                        if key not in HOT_NODE and key not in {'reserved','external','credit','online','draining'} and previous.get(key)!=node.get(key):
                            raise ValueError(f'{name}.{key} 不可热更；先 drain，批间改变执行身份')
            old_native=self.config.get('native',{});new_native=value.get('native',{})
            for key in old_native.keys()|new_native.keys():
                if key not in HOT_NATIVE|RUNTIME_NATIVE and old_native.get(key)!=new_native.get(key):raise ValueError(f'native.{key} 不可热更')
            new_resilience=settings(new_native)
            if new_resilience['enabled']!=self.resilience['enabled']:raise ValueError('resilience.enabled 不可热更')
            self.validate_policy_combination(value,self.resource_overrides)
            for job in self.jobs.values():
                if job.get('manifest',{}).get('direct') or job.get('manifest',{}).get('memory_guard')=='systemd-run':self.effective_limits(job,config=value)
            # 与 reserve 共用 lock；验证结束前不修改任何节点／预约。
            for name,current in self.qos.nodes.items():current['draining']=name not in new_nodes
            added=[]
            for name,node in new_nodes.items():
                if name not in self.qos.nodes:
                    self.qos.nodes[name]=dict(node,reserved=0,credit=0,online=False,
                        external=node.get('external_cores',0),resource_paused=bool(old_native.get('direct_storage_guard')))
                    added.append(node)
                else:
                    current=self.qos.nodes[name]
                    for key in HOT_NODE:
                        if key in node:current[key]=node[key]
                        else:current.pop(key,None)
                    current['external']=max(current.get('external',0),node.get('external_cores',0))
                    current['credit']=0;current['draining']=False;current['drained']=False
                self.legacy_cpu_notice(node)
            self.queue_node_names={n['name'] for n in value['nodes']}
            value['nodes']=list(new_nodes.values())
            value.setdefault('native',{}).update({k:v for k,v in old_native.items() if k in RUNTIME_NATIVE})
            self.config=value;self.resilience=new_resilience
            self.dispatch_policy=dispatch_policy
            self.qos.dispatch_cooldown_seconds=dispatch_policy['dispatch_cooldown_seconds']
            self.dispatch_paused=self.control_override if self.control_override is not None else new_native.get('dispatch_paused',False)
            self.policy_revision+=1
            for job in self.jobs.values():self.publish_policy(job)
            for node in added:self.start_node_monitor(node)
            self.changed.set()

    def poll_reload(self,force=False):
        force=force or self.reload_requested
        self.reload_requested=False
        previous_names = self.queue_node_names
        if self.config_path:
            self.watcher.poll(self.config_path,lambda text:load_config(self.config_path,allow_empty=True,text=text),self.reload_config,force)
        if self.sessions_path:
            self.watcher.poll(self.sessions_path, tomllib.loads, self.apply_sessions,
                              force or previous_names != self.queue_node_names)
        self.watcher.poll(self.run/'resource-limits.json',json.loads,self.apply_resource_policy,force)
        self.watcher.poll(self.run/'wall-timeout.json',json.loads,self.apply_wall,force)
        self.watcher.poll(self.run/'control.json',json.loads,self.apply_control,force)
        self.poll_queue_policy(force)
        self.retire_drained()

    def apply_sessions(self, value):
        with self.lock:
            sessions = validate_sessions(value, self.queue_node_names)
            if sessions != self.queue_sessions:
                self.queue_sessions = sessions
                self.dispatch_blocked_since = None
                self.changed.set()

    def poll_queue_policy(self,force=False):
        self.watcher.poll(self.run/'queue-policy.json',json.loads,self.apply_queue_policy,force)

    def current_queue_entries(self):
        """预约、完成和取消前重读实际队列；非法修订沿用已有拒绝规则。"""
        policy=self.queue_policy or {}
        if 'queue_file' not in policy:return policy.get('entries',{})
        path=Path(policy['queue_file'])
        normalizer=QueueState(policy.get('templates',[]),lambda entry:None)
        normalizer.node_names=self.queue_node_names
        self.watcher.poll(path,json.loads,normalizer.normalize)
        value=self.watcher.accepted.get(str(path))
        # 旧修订已验证；节点被 drain 后仍保留队列，不重新拒绝旧值。
        normalizer.node_names=None
        entries=normalizer.normalize(value) if value is not None else policy.get('entries',{})
        self.queue_history.update(copy.deepcopy(entries))
        return entries

    @staticmethod
    def command_task_fields(entry):
        if not entry.get('command_task'):return {}
        path=Path(entry['command_task']).resolve(strict=True)
        return dict(command_task=dict(json.loads(path.read_text()),spec_path=str(path)))

    def apply_queue_policy(self,value):
        if not isinstance(value,dict) or not isinstance(value.get('entries'),dict):raise ValueError('队列策略格式非法')
        with self.lock:
            # 验证所有等待项的新 argv，避免半次修订修改任务。
            for job in self.jobs.values():
                entry=value['entries'].get(job.get('manifest',{}).get('entry_id'))
                if entry and job['state']=='WAITING' and not entry.get('cancel'):
                    request=dict(argv=entry['command'],cwd=entry['cwd'],direct=True,**self.command_task_fields(entry))
                    self.prepare(request)
            self.queue_policy=value
            self.queue_history.update(copy.deepcopy(value['entries']))
            for job in self.jobs.values():self.sync_queue_job(job)

    def sync_queue_job(self,job):
        manifest=job.get('manifest',{});entry_id=manifest.get('entry_id')
        if self.queue_policy is None or entry_id is None:return
        entry=self.queue_policy['entries'].get(entry_id)
        if job['state']=='WAITING':
            if entry is None or entry.get('cancel'):
                self.finish(job,dict(return_code=130,cancelled=True,queue_cancelled=True,job_id=job['job_id']))
                return
            request=dict(argv=entry['command'],cwd=entry['cwd'],environment=entry.get('environment',{}),direct=True,**self.command_task_fields(entry))
            request.update({key:manifest[key] for key in ('proxy_pid','proxy_start','log_path','entry_id') if key in manifest})
            if 'nodes' in entry:request['nodes']=entry['nodes']
            if 'session' in entry:request['session']=entry['session']
            job['manifest']=self.prepare(request);job['priority']=entry.get('priority',0)
        elif job['state'] in ('RESERVED','STAGING','STARTING','RUNNING','DISCONNECTED'):
            if entry and entry.get('cancel'):(self.run/'cancel'/job['job_id']).touch()
            if entry and (entry['command']!=manifest['original_argv'] or entry['cwd']!=manifest['cwd']):
                self.reload_events.write('ignored_running_fields',self.run/'queue-policy.json',
                    {'argv':'在途 argv／T／外限不修改；仅显式 cancel 可停止'},job_id=job['job_id'])

    def retire_drained(self):
        with self.lock:
            for name,node in self.qos.nodes.items():
                if (not node.get('draining') or node.get('drained') or node.get('drain_releasing')
                    or node['reserved'] or node.get('execution_unknown') or any(j['node']==name for j in self.retired)):
                    continue
                node['drain_releasing']=True;node['online']=False
                thread=threading.Thread(target=self.release_drained,args=(name,),daemon=True)
                self.drain_threads.append(thread);thread.start()

    def release_drained(self,name):
        node=self.qos.nodes[name]
        try:
            if node.get('local') and (self.run/'driver.json').exists():
                atomic_json(self.run/'owner-requests'/(name+'.json'),dict(action='release',node=node))
                deadline=time.monotonic()+5
                while name in read_handover(self.run/'driver-owners.json',{}):
                    if self.node_stop.wait(.05) or time.monotonic()>=deadline:
                        raise RuntimeError('等待 driver 释放本机 owner 超时')
            owners=[(n,child) for n,child in self.owners if n==name]
            for _,child in owners:
                try:
                    child.stdin.write(b'{"close":true}\n');child.stdin.close();child.wait(timeout=3)
                finally:transport.close(child)
                with self.lock:self.owners.remove((name,child))
            if name in self.owned_nodes:
                transport.rpc(node,dict(action='release-owner',session=self.session,controller_generation=self.generation),timeout=self.resilience['rpc_timeout'])
                with self.lock:self.owned_nodes.discard(name)
            with self.lock:
                node['drained']=node.get('draining',False)
                node['online']=False
                node['resource_paused']=bool(self.config.get('native',{}).get('direct_storage_guard'))
            self.reload_events.write('drained',self.config_path or self.run/'invocation.json',{'node':name,'reserved':0})
        except Exception as error:
            self.infrastructure_event('drain_release_pending',node=name,error=str(error))
        finally:
            with self.lock:node['drain_releasing']=False

    def start_node_monitor(self,node):
        if not self.runtime_started or node['name'] in self.monitored:return
        self.monitored.add(node['name'])
        target=self.monitor_node if self.resilience['enabled'] else self.preflight
        thread=threading.Thread(target=target,args=(node,),name='node:'+node['name'],daemon=True)
        self.node_threads.append(thread);thread.start()
        self.start_aux_monitors(node)

    def start_aux_monitors(self,node):
        if node['name'] in self.cpu_workers:return
        cpu=threading.Thread(target=self.monitor_cpu,args=(node['name'],),daemon=True)
        self.cpu_workers[node['name']]=cpu;cpu.start()
        if self.config.get('native',{}).get('direct_storage_guard'):
            thread=threading.Thread(target=self.check_node_resources,args=(node['name'],),daemon=True)
            self.resource_workers[node['name']]=thread;thread.start()

    def sample_cpu(self,name,window):
        node=self.qos.nodes[name];roots=[]
        if node.get('local'):
            with self.lock:
                jobs=[j for j in self.jobs.values() if j.get('node')==name]
            for job in jobs:
                path=self.run/'jobs'/job['job_id']/'local-running.json'
                if path.exists():
                    record=json.loads(path.read_text());roots.append(dict(pid=record['supervisor_pid'],start=record['supervisor_start']))
        try:
            report=transport.rpc(node,dict(action='cpu',session=self.session,roots=roots),timeout=5)
            value=window.update(report)
            if value is None:raise ValueError('CPU 差分数据不足')
        except Exception as error:
            with self.lock:CPUWindow.fallback(node)
            self.infrastructure_event('cpu_fallback',node=name,error=str(error))
            return
        with self.lock:
            node.update(value,external=max(node.get('external_cores',0),min(node['cpus'],value['other_cores'])),cpu_fallback=False)
            self.changed.set()

    def monitor_cpu(self,name):
        window=CPUWindow()
        while not self.stopping and not self.node_stop.is_set() and not (self.run/'stop').exists():
            if self.qos.nodes[name]['online']:self.sample_cpu(name,window)
            if self.node_stop.wait(5):break
