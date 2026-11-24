"""controller 的计划退场与原 attempt 恢复；不经过重新启动任务的路径。"""
import json
import os
import threading
import time

from scheduler.native.common import atomic_json, process_identity
from scheduler.native.handover import PROTOCOL, FINAL_STATES, alive, read, managed_owner
from scheduler.native import transport
from scheduler.native.worker import rss_termination

# 所有运行期状态在观察线程停止后保存；单调时钟值仅限同一次主机启动。
RUNTIME_FIELDS = ('retired', 'owned_nodes', 'frozen', 'storage_reports', 'resource_checks',
                  'infrastructure_counts', 'resource_overrides', 'policy_revision',
                  'wall_timeout_seconds', 'control_override', 'dispatch_paused', 'queue_policy',
                  'queue_history', 'last_policy_acks', 'all_unavailable_since', 'dispatch_waiting',
                  'dispatch_blocked_since', 'last_reload_token', 'queue_sessions')


class ControllerHandover:
    def init_handover(self, token=None):
        self.detach_event = threading.Event()
        self.handover_released = False
        self.handover_pending = None
        self.generation = 0
        self.resume_token = token
        self.restore_failed_completions()
        if self.recover_run:
            self.restore_crash()
        elif token:
            self.restore_handover(token)
        elif self.state_rows('SELECT 1 FROM jobs LIMIT 1'):
            raise ValueError('已有状态须使用交接或执行管理进程恢复入口')
        for record, in self.state_rows('SELECT record FROM jobs'):
            self.export_state(json.loads(record))
        self.export_completions()

    def controller_record(self):
        return dict(pid=os.getpid(), start=process_identity(os.getpid()), generation=self.generation,
                    run_id=self.identity.record['run_id'], protocol=PROTOCOL, token=self.resume_token)

    def handover_trace(self, phase, **fields):
        with (self.run/'handover-timing.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(phase=phase,monotonic=time.monotonic(),
                generation=self.generation,**fields))+'\n')

    def handover_status(self, state, **fields):
        value = dict(self.handover_pending, state=state, **fields)
        atomic_json(self.run / 'handover.json', value)
        return value

    def reject_handover(self, error):
        self.handover_status('REJECTED', error=str(error))
        self.handover_pending = None

    def validate_handover(self):
        if not alive(read(self.run / 'driver.json')):
            raise ValueError('交接要求原 driver 存活')
        if self.stopping or (self.run / 'stop').exists():
            raise ValueError('正在停止，拒绝交接')
        if any(n.get('execution_unknown') or n.get('drain_releasing') for n in self.qos.nodes.values()):
            raise ValueError('节点存在 UNKNOWN 或正在释放 owner')
        if any(j['state'] == 'UNKNOWN' for j in self.jobs.values()):
            raise ValueError('任务存在 UNKNOWN')
        if not self.resilience['enabled'] and any(not n.get('local') for n in self.qos.nodes.values()):
            raise ValueError('legacy 远端节点不支持代码交接')
        for job in self.jobs.values():
            if job['state'] != 'RUNNING':
                continue
            node = self.qos.nodes[job['node']]
            if not node.get('local') and not self.resilience['enabled']:
                raise ValueError('legacy 远端任务不支持在途交接')
            if node.get('local'):
                managed_owner(self.run, node)
                manifest = job['manifest']
                if process_identity(manifest['proxy_pid']) != manifest['proxy_start']:
                    raise ValueError('本机原 proxy 已退出')
                directory = self.run / 'jobs' / job['job_id']
                running = read(directory / 'local-running.json')
                if not (directory / 'local-result.json').exists() and (not running or
                        process_identity(running['supervisor_pid']) != running['supervisor_start']):
                    raise ValueError('本机监督器身份未确认')

    def poll_handover(self):
        request_path = self.run / 'handover-controller.json'
        request = read(request_path)
        if self.handover_pending is None:
            if not request:
                return False
            request_path.unlink()
            self.handover_pending = dict(request, run_id=self.identity.record['run_id'],
                generation=self.generation + 1, old=self.controller_record())
            try:
                if request['protocol'] != PROTOCOL or time.monotonic() >= request['deadline']:
                    raise ValueError('交接协议不兼容或请求已超时')
                self.validate_handover()
            except Exception as error:
                self.reject_handover(error)
                return False
            self.handover_pending['request_deadline']=request['deadline']
            self.handover_trace('preparing',deadline=request['deadline'])
            self.handover_status('PREPARING')
        try:
            self.validate_handover()
            pending = self.handover_pending
            if time.monotonic() >= pending['deadline']:
                raise ValueError('准备交接超时，旧 controller 继续工作')
            # STARTING 包括响应丢失的情况；等待原观察循环取证，绝不重新 launch。
            if any(j['state'] not in FINAL_STATES | {'WAITING', 'RUNNING'} for j in self.jobs.values()):
                return False
            for job in self.jobs.values():
                manifest = job.get('manifest', {})
                if 'proxy_pid' in manifest and process_identity(manifest['proxy_pid']) == manifest['proxy_start']:
                    ack = read(self.run / 'handover-acks' / (job['job_id'] + '.json'), {})
                    if ack.get('token') != pending['token']:
                        return False
            # 有限 RPC 的理论上限须放得进任务原租约与交接窗口。
            remote = [j for j in self.jobs.values() if j['state'] == 'RUNNING' and
                      not self.qos.nodes[j['node']].get('local')]
            rpc_budget = (len(remote) + len(self.owned_nodes) + 1) * self.resilience['rpc_timeout']
            grace = min([j.get('lease_seconds', self.resilience['grace_seconds']) for j in remote] or [float('inf')])
            if remote and (rpc_budget + 2 >= grace or time.monotonic() + rpc_budget + 2 >= pending['deadline']):
                raise ValueError('剩余交接预算不足以覆盖原租约和 RPC')
            self.node_stop.set()
            self.resource_stop.set()
            # 资源采样可能较慢；此时任务观察线程仍持续续租。
            auxiliary = [*self.node_threads, *self.drain_threads,
                         *self.cpu_workers.values(), *self.resource_workers.values()]
            if self.resource_thread:
                auxiliary.append(self.resource_thread)
            for thread in auxiliary:
                thread.join(timeout=max(.01, pending['deadline'] - time.monotonic() - 2))
                if thread.is_alive():
                    raise RuntimeError('资源或 owner 线程未能在交接窗口内停止')
            if time.monotonic() + rpc_budget + 2 >= pending['deadline']:
                raise RuntimeError('停止采样后剩余交接时间不足')
            self.detach_event.set()
            # 观察线程有有限 RPC；不能在它们仍能写状态时释放独占锁。
            for thread in self.threads:
                thread.join(timeout=max(.01, min(grace / 3, pending['deadline'] - time.monotonic() - 2)))
                if thread.is_alive():
                    raise RuntimeError('任务观察线程未能在交接窗口内停止')
            # 至此只有本线程能写状态；最后刷新原 attempt 与原 owner 租约。
            for job in remote:
                if job['state'] != 'RUNNING':
                    continue
                renewal_started=time.monotonic()
                reply = transport.observe(self.qos.nodes[job['node']], job['job_id'], job['attempt_id'],
                    self.cancelled(job), timeout=self.resilience['rpc_timeout'], resource_policy=self.policy_for(job),
                    session=self.session, generation=self.generation, require_lease=True)
                job['last_renewal'] = renewal_started
                if reply.get('lease_expired') or (reply.get('result') or {}).get('infrastructure_lost'):
                    raise RuntimeError('原 attempt 已进入租约超时清理，拒绝无损交接')
                if 'result' in reply:
                    self.collect_result(job, reply['result'])
                elif not reply.get('attempt') or reply.get('worker-error'):
                    raise RuntimeError('原远端 attempt 身份无法确认')
            active_nodes = {job['node'] for job in remote if job['state'] == 'RUNNING'}
            for name in self.owned_nodes:
                transport.owner(self.qos.nodes[name], self.session, self.owner_grace[name],
                                timeout=self.resilience['rpc_timeout'], generation=self.generation,
                                require_existing=name in active_nodes)
            self.validate_handover()
            # 新 controller 的认领截止不超过最早一次原租约的剩余时间。
            deadlines=[j['last_renewal']+j['lease_seconds']-1 for j in remote if j['state']=='RUNNING']
            if deadlines:pending['deadline']=min(pending['deadline'],*deadlines)
            if time.monotonic() + 1 >= pending['deadline']:
                raise RuntimeError('剩余认领窗口不足')
            with self.lock:
                # 所有观察者已停止；一次事务保存整组，避免每项额外一次同步提交。
                self.assert_current()

                def persist():
                    for job in self.jobs.values():
                        self.write_state(job)

                self.write_db(persist, deadline=pending['deadline'] - 1)
                for job in self.jobs.values():self.export_state(job)
                if time.monotonic()+1>=pending['deadline']:
                    raise RuntimeError('保存检查点后剩余认领窗口不足')
                snapshot = dict(protocol=PROTOCOL, token=pending['token'], generation=pending['generation'],
                    config=self.config, resilience=self.resilience, owner_grace=self.owner_grace,
                    nodes=self.qos.nodes, leases=self.qos.leases, last_dispatch=self.qos.last_dispatch,
                    dispatch_policy=self.dispatch_policy,
                    runtime={key:list(getattr(self, key)) if key == 'owned_nodes' else getattr(self, key)
                             for key in RUNTIME_FIELDS})
                atomic_json(self.run / 'handover-checkpoint.json', snapshot)
                self.handover_trace('checkpoint_saved',claim_deadline=pending['deadline'],
                    request_deadline=pending['request_deadline'])
                self.handover_status('PREPARED')
                # driver 仍须 wait 旧进程；独占锁释放后本进程不再写文件。
                self.handover_status('RELEASED')
                self.db.close()
                self.identity.close()
                self.handover_released = True
            return True
        except Exception as error:
            if self.node_stop.is_set():
                # 未释放独占锁；只重建已经退出的观察线程，避免双写。
                self.detach_event.clear()
                self.node_stop.clear()
                self.resource_stop.clear()
                self.node_threads = [t for t in self.node_threads if t.is_alive()]
                self.monitored = {t.name.removeprefix('node:') for t in self.node_threads}
                self.cpu_workers = {n:t for n,t in self.cpu_workers.items() if t.is_alive()}
                self.resource_workers = {n:t for n,t in self.resource_workers.items() if t.is_alive()}
                self.threads = [t for t in self.threads if t.is_alive()]
                for node in list(self.qos.nodes.values()):
                    self.start_node_monitor(node)
                    self.start_aux_monitors(node)
                for job in self.jobs.values():
                    if job['state'] in ('RUNNING', 'DISCONNECTED') and not any(t.name == job['job_id'] and t.is_alive() for t in self.threads):
                        self.start_restored_observer(job)
            self.reject_handover(error)
            return False

    def restore_handover(self, token):
        handover = read(self.run / 'handover.json', {})
        checkpoint = read(self.run / 'handover-checkpoint.json', {})
        if (handover.get('state') != 'RELEASED' or handover.get('token') != token or
            checkpoint.get('token') != token or checkpoint.get('protocol') != PROTOCOL or
            handover.get('run_id') != self.identity.record['run_id'] or
            time.monotonic() >= handover['deadline'] or alive(handover.get('old'))):
            raise ValueError('旧 controller 未退出、交接凭据不符或窗口已过期')
        if not alive(read(self.run / 'driver.json')):
            raise ValueError('原 driver 不再存活')
        self.handover_trace('restore_begin',claim_deadline=handover['deadline'],
            request_deadline=handover.get('request_deadline',handover['deadline']))
        self.generation = checkpoint['generation']
        self.claim_generation()
        self.handover_pending = {k:v for k,v in handover.items() if k != 'state'}
        self.config = checkpoint['config']
        self.resilience = checkpoint['resilience']
        self.owner_grace = checkpoint['owner_grace']
        self.dispatch_policy = checkpoint['dispatch_policy']
        self.qos.dispatch_cooldown_seconds=self.dispatch_policy['dispatch_cooldown_seconds']
        self.qos.nodes = checkpoint['nodes']
        self.qos.leases = {k:tuple(v) for k,v in checkpoint['leases'].items()}
        self.qos.last_dispatch = checkpoint['last_dispatch']
        for key, value in checkpoint['runtime'].items():
            setattr(self, key, set(value) if key == 'owned_nodes' else value)
        self.jobs = {job_id:json.loads(record) for job_id,record in self.state_rows('SELECT id,record FROM jobs')}
        self.validate_handover()
        for name,node in self.qos.nodes.items():
            if node.get('local') and node['reserved']:
                managed_owner(self.run, node)
            if node['reserved'] != sum(cores for n,cores in self.qos.leases.values() if n == name):
                raise ValueError('预约记录不一致')
        expected={j['job_id']:(j['node'],j['manifest']['cores']) for j in self.jobs.values() if j['state']=='RUNNING'}
        if self.qos.leases!=expected:
            raise ValueError('任务与预约记录不一致')
        active_nodes = {job['node'] for job in self.jobs.values() if job['state'] == 'RUNNING'}
        for name in self.owned_nodes:
            transport.owner(self.qos.nodes[name], self.session, self.owner_grace[name],
                            timeout=self.resilience['rpc_timeout'], generation=self.generation,
                            require_existing=name in active_nodes)
        # owner 先推进代次，再在每项原租约内续原 attempt；不 stage、不 launch。
        for job in self.jobs.values():
            if job['state'] == 'RUNNING' and not self.qos.nodes[job['node']].get('local'):
                renewal_started=time.monotonic()
                old_deadline=job.get('last_renewal',renewal_started)+job.get('lease_seconds',self.resilience['grace_seconds'])-1
                if renewal_started>=min(handover.get('request_deadline',handover['deadline']),old_deadline):
                    raise RuntimeError('原 attempt 认领期限已过期')
                reply = transport.observe(self.qos.nodes[job['node']], job['job_id'], job['attempt_id'],
                    self.cancelled(job), timeout=self.resilience['rpc_timeout'], resource_policy=self.policy_for(job),session=self.session,generation=self.generation)
                job['last_renewal'] = renewal_started
                self.handover_trace('attempt_claimed',job_id=job['job_id'],
                    lease_seconds=job.get('lease_seconds',self.resilience['grace_seconds']))
                if reply.get('lease_expired') or (reply.get('result') or {}).get('infrastructure_lost'):
                    raise RuntimeError('原 attempt 已进入租约超时清理，拒绝无损交接')
                if 'result' in reply:
                    self.collect_result(job, reply['result'])
                elif not reply.get('attempt') or reply.get('worker-error'):
                    raise RuntimeError('恢复时原 attempt 身份无法确认')
        # 首轮续租已完成，不能再拿旧续租截止约束导出；请求总时限仍然有效。
        self.handover_pending['deadline']=handover.get('request_deadline',handover['deadline'])
        self.handover_status('RELEASED',leases_claimed=True)
        self.export_completions()
        self.handover_trace('restore_finished',deadline=self.handover_pending['deadline'])
        self.check_claim_deadlines()

    def check_claim_deadlines(self):
        with self.lock:
            now=time.monotonic()
            if now >= self.handover_pending['deadline']:
                raise RuntimeError('认领超出交接期限')
            for job in self.jobs.values():
                if job['state']=='RUNNING' and not self.qos.nodes[job['node']].get('local'):
                    if now>=job['last_renewal']+job.get('lease_seconds',self.resilience['grace_seconds'])-1:
                        raise RuntimeError('已续租 attempt 在导出期间超过租约')

    def start_restored_observer(self, job):
        def observe():
            try:
                if self.qos.nodes[job['node']].get('local'):
                    self.observe_local(job)
                else:
                    self.follow_remote(job)
            except transport.HandoverDetached:
                pass
        thread = threading.Thread(target=observe, name=job['job_id'], daemon=True)
        self.threads.append(thread)
        thread.start()

    def follow_remote(self, job):
        node = self.qos.nodes[job['node']]
        request = dict(job_id=job['job_id'], attempt_id=job['attempt_id'], manifest=job['remote_manifest'],
                       session=self.session,controller_generation=self.generation,cursor=job.setdefault('log_cursor', {}), detach=self.detach_event.is_set,
                       detach_event=self.detach_event)
        def event(reply):
            job['last_renewal'] = time.monotonic()
            self.remote_event(job, reply)
            if 'log' in reply:
                import base64
                with (self.run / 'jobs' / job['job_id'] / 'stream.log').open('ab') as stream:
                    stream.write(base64.b64decode(reply['log']))
        try:
            result = transport.follow_resilient(node, request, lambda:self.cancelled(job), event,
                timeout=self.resilience['rpc_timeout'], interval=min(2,self.resilience['probe_interval']),
                policy=lambda:self.policy_for(job))
            if not result.get('execution_confirmed') and not self.execution_problem(result):
                self.recover_remote(job, result.get('infrastructure_error', '远端退出证据未确认'))
            elif result.get('infrastructure_lost') and not rss_termination(result) and not self.cancelled(job) and not self.execution_problem(result):
                self.requeue_lost(job, 'worker lease expired')
            else:
                self.collect_result(job, result)
        except Exception as error:
            self.recover_remote(job, error)
