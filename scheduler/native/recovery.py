"""稳定执行管理进程下的 controller 崩溃恢复与代次保护。"""
import json
import os
import time

from scheduler.native.common import atomic_json, process_identity
from scheduler.native.handover import read, alive, FINAL_STATES
from scheduler.native.durable import StaleController
from scheduler.native.controller_handover import RUNTIME_FIELDS
from scheduler.native import transport
from scheduler.native.resilience import cleanup_confirmed


class ControllerRecovery:
    def claim_generation(self):
        atomic_json(self.run/'controller-generation.json',dict(generation=self.generation,pid=os.getpid(),start=process_identity(os.getpid())))

    def assert_current(self):
        record=read(self.run/'controller-generation.json')
        if record and (record['generation']!=self.generation or record['pid']!=os.getpid()):
            raise StaleController('controller 代次已失效')

    def save_recovery(self):
        if not (self.run/'guardian.json').exists():return
        if time.monotonic()-getattr(self,'last_checkpoint',0)<.5:return
        self.assert_current()
        with self.lock:
            atomic_json(self.run/'recovery-checkpoint.json',dict(config=self.config,resilience=self.resilience,
                owner_grace=self.owner_grace,nodes=self.qos.nodes,dispatch_policy=self.dispatch_policy,
                runtime={key:list(getattr(self,key)) if key=='owned_nodes' else getattr(self,key) for key in RUNTIME_FIELDS}))
        self.last_checkpoint=time.monotonic()

    def restore_crash(self):
        guardian=read(self.run/'guardian.json')
        if not alive(guardian) or (self.run/'stop').exists() or (self.run/'ended.json').exists():
            raise ValueError('没有存活的执行管理进程，或本轮已经停止')
        old=read(self.run/'ready.json')
        if alive(old):raise ValueError('旧 controller 尚未退出，不能恢复')
        checkpoint=read(self.run/'recovery-checkpoint.json')
        if not checkpoint:raise ValueError('缺少恢复检查点')
        self.generation=read(self.run/'controller-generation.json',dict(generation=0))['generation']+1
        self.claim_generation()
        self.config=checkpoint['config'];self.resilience=checkpoint['resilience'];self.owner_grace=checkpoint['owner_grace']
        self.qos.nodes=checkpoint['nodes'];self.dispatch_policy=checkpoint['dispatch_policy']
        self.qos.dispatch_cooldown_seconds=self.dispatch_policy['dispatch_cooldown_seconds']
        for key,value in checkpoint['runtime'].items():setattr(self,key,set(value) if key=='owned_nodes' else value)
        self.jobs={name:json.loads(value) for name,value in self.state_rows('SELECT id,record FROM jobs')}
        self.qos.leases.clear()
        for node in self.qos.nodes.values():node['reserved']=0
        # 先使旧代次的 launch／续租／cancel／释放全部失效，再查询原 attempt。
        active_nodes = {job['node'] for job in self.jobs.values()
                        if job['state'] in ('STAGING', 'STARTING', 'RUNNING', 'DISCONNECTED', 'COLLECTING')}
        for name,node in self.qos.nodes.items():
            if not node.get('local'):
                if not self.resilience['enabled']:raise ValueError('legacy 远端不能崩溃恢复')
                transport.owner(node,self.session,self.owner_grace.setdefault(name,self.resilience['grace_seconds']+60),
                    timeout=self.resilience['rpc_timeout'], generation=self.generation,
                    require_existing=name in active_nodes)
                self.owned_nodes.add(name)
        for job in list(self.jobs.values()):
            state=job['state'];directory=self.run/'jobs'/job['job_id']
            if state=='UNKNOWN':
                name=job['node'];cores=job['manifest']['cores']
                self.qos.leases[job['job_id']]=(name,cores);self.qos.nodes[name]['reserved']+=cores
                self.qos.nodes[name].update(execution_unknown=True,online=False)
                continue
            if state in FINAL_STATES:continue
            if state=='PREPARING':
                request=read(self.run/'requests'/(job['job_id']+'.json'))
                job['manifest']=self.prepare(request);job['entry_id']=request.get('entry_id')
                if not self.state(job, 'WAITING'):
                    self.finish(job, None)
                continue
            if state=='WAITING':continue
            if state=='LOST':
                name=job['node'];cores=job['manifest']['cores']
                self.qos.leases[job['job_id']]=(name,cores)
                self.qos.nodes[name]['reserved']+=cores
                self.qos.nodes[name]['online']=False
                self.finish(job,dict(return_code=125,infrastructure_error='LOST 转换中断，须先核对原 attempt'),release=False)
                continue
            name=job['node'];node=self.qos.nodes[name];cores=job['manifest']['cores']
            self.qos.leases[job['job_id']]=(name,cores);node['reserved']+=cores
            if node.get('local'):
                if not (directory/'local.json').exists():
                    self.qos.release(job['job_id'])
                    if not self.state(job, 'WAITING'):
                        self.finish(job, None)
                elif (directory/'local-result.json').exists():
                    result=read(directory/'local-result.json');self.finish(job,result,release=result.get('execution_confirmed',False))
                else:
                    self.state(job,'STARTING' if not (directory/'local-running.json').exists() else 'RUNNING')
            else:
                renewal_started = time.monotonic()
                reply = transport.observe(node, job['job_id'], job['attempt_id'], self.cancelled(job),
                                          timeout=self.resilience['rpc_timeout'], resource_policy=self.policy_for(job),
                                          session=self.session, generation=self.generation)
                if reply.get('lease_expired'):
                    raise ValueError('原 attempt 已开始租约清理')
                if 'result' in reply:
                    result=reply['result']
                    if result.get('infrastructure_lost') or not result.get('execution_confirmed'):
                        raise ValueError('原 attempt 已失去租约或缺少退出证据，拒绝无损恢复')
                    self.collect_result(job,result)
                elif reply.get('unknown'):
                    if state not in ('RESERVED', 'STAGING'):
                        raise ValueError('原 attempt 缺失，无法确认从未接纳，拒绝重新派发')
                    self.qos.release(job['job_id'])
                    if not self.state(job, 'WAITING'):
                        self.finish(job, None)
                elif reply.get('worker-error'):
                    raise ValueError('原 attempt 的执行身份无法确认')
                else:
                    self.state(job, 'RUNNING', last_renewal=renewal_started)
        # LOST 迟到结果仍进入历史；未确认清理的节点保留隔离。
        self.retired=[]
        for record, in self.state_rows("SELECT record FROM attempts WHERE state='LOST'"):
            old=json.loads(record)
            directory=self.run/'jobs'/old['job_id']/'attempts'/old['attempt_id']
            result=read(directory/'result.json',{})
            cleanup=read(directory/'cleanup.json',{})
            if not result.get('execution_confirmed') and not cleanup_confirmed(cleanup, old):
                self.retired.append(old);self.qos.nodes[old['node']].update(execution_paused=True,online=False)
        self.recovery_mode=True
