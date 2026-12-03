#!/usr/bin/env python3
"""每次 Make 一个主控；文件队列供 proxy 通信，SQLite 保存任务状态。"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import selectors
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.cache import Cache
from scheduler.native.common import ENVIRONMENT, atomic_json, load_config, process_identity, dispatch_settings
from scheduler.native.inputs import describe, runtime_files, sniff
from scheduler.native.qos import QoS
from scheduler.native import transport
from scheduler.native.handover import (RunIdentity, export_finals, managed_owner, missing_state_evidence,
                                       read, PROTOCOL, EXIT_HANDOVER, FINAL_STATES)
from scheduler.native.state import open_state, retry_locked, state_transaction
from scheduler.native.controller_handover import ControllerHandover
from scheduler.native.recovery import ControllerRecovery
from scheduler.native.durable import StaleController
from scheduler.native.local import recover
from scheduler.native.live import LiveController
from scheduler.native.worker import DEFAULT_STORAGE_THRESHOLD_ACTION, MIN_FREE_DISK_BYTES, rss_termination
from scheduler.native.stop_policy import task_error, stop_on_progress
from scheduler.native.queue import queue_outcome
from scheduler.native.resilience import (append_infrastructure_event, cleanup_confirmed, settings,
                                         resource_problem as infrastructure_resource_problem)
from scheduler.native.sessions import DEFAULT_SESSION


def resource_problem(reports):
    for name, report in reports.items():
        if report.get('free_bytes', float('inf')) < MIN_FREE_DISK_BYTES:
            return f'{name} 可用空间低于 10GiB'
    if sum(report.get('cache_bytes', 0) for report in reports.values()) > 150 * 1024**3:
        return '本实测三节点缓存与输出合计超过 150GiB'
    return None


class Controller(ControllerRecovery, ControllerHandover, LiveController):
    def __init__(self, run, config, workspace, config_path=None, node_filter=None, handover_token=None,
                 recover_run=False, *, sessions_path=None):
        self.run = Path(run)
        self.identity = RunIdentity(self.run)
        self.config = config
        self.workspace = Path(workspace).resolve()
        self.workspace_id = hashlib.sha256(str(self.workspace).encode()).hexdigest()[:24]
        self.resilience = settings(config.get('native', {}))
        self.session = self.identity.record['session']
        self.owner_grace = {}
        self.retired = []
        self.owned_nodes = set()
        self.node_stop = threading.Event()
        self.node_threads = []
        self.all_unavailable_since = None
        self.dispatch_waiting = False
        self.infrastructure_counts = {}
        self.cache = None
        self.dispatch_policy = dispatch_settings(config)
        self.dispatch_blocked_since = None
        self.qos = QoS(config['nodes'], self.dispatch_policy['dispatch_cooldown_seconds'])
        self.lock = threading.RLock()
        self.freeze_lock = threading.Lock()
        self.changed = threading.Event()
        self.jobs = {}
        self.owners = []
        self.threads = []
        self.frozen = {}
        self.stopping = False
        self.storage_reports = {}
        self.resource_thread = None
        self.resource_stop = threading.Event()
        self.resource_checks = {}
        if config.get('native', {}).get('direct_storage_guard'):
            for node in self.qos.nodes.values():
                node['resource_paused'] = True
        self.extra_cache_paths = []
        self.db = None
        try:
            with self.lock:
                self.db = open_state(self.run / 'state.sqlite', check_same_thread=False)
                self.write_db(self.init_state_db)
            for name in ('requests', 'jobs', 'cancel'):
                (self.run / name).mkdir(exist_ok=True)
            self.init_live(config_path,node_filter,sessions_path)
            self.recover_run=recover_run
            self.recovery_mode=False
            self.init_handover(handover_token)
            self.claim_generation()
        except BaseException:
            with self.lock:
                if self.db is not None:
                    self.db.close()
            self.identity.close()
            raise

    def init_state_db(self):
        self.db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, state TEXT, record TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS events(id TEXT, state TEXT, timestamp REAL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS attempts(attempt_id TEXT PRIMARY KEY, job_id TEXT, state TEXT, record TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS completions(job_id TEXT PRIMARY KEY,attempt_id TEXT,entry_id TEXT,record TEXT)')
        self.db.execute('CREATE UNIQUE INDEX IF NOT EXISTS completion_entry ON completions(entry_id) WHERE entry_id IS NOT NULL')

    def write_db(self, fn, *, deadline=None):
        with self.lock:
            return state_transaction(self.db, fn, deadline=deadline)

    def state_rows(self, query, params=()):
        with self.lock:
            return retry_locked(lambda: self.db.execute(query, params).fetchall(), db=self.db)

    def export_completions(self):
        rows = self.state_rows('SELECT job_id,attempt_id,record FROM completions')
        export_finals(self.run, rows)

    def write_state(self, job):
        """调用方须持锁，且负责整个事务的提交或回滚。"""
        record = json.dumps(job)
        self.db.execute('INSERT OR REPLACE INTO jobs VALUES(?,?,?)', (job['job_id'], job['state'], record))
        if job.get('attempt_id'):
            self.db.execute('INSERT OR REPLACE INTO attempts VALUES(?,?,?,?)',
                            (job['attempt_id'], job['job_id'], job['state'], record))
        self.db.execute('INSERT INTO events VALUES(?,?,?)', (job['job_id'], job['state'], time.time()))

    def state(self, job, state, **fields):
        with self.lock:
            self.assert_current()
            job.update(fields, state=state)

            try:
                self.write_db(lambda: self.write_state(job))
            except sqlite3.Error as error:
                job['state_db_error'] = str(error)
                self.state_write_failed(job, state, error)
                return False
            self.export_state(job)
            return True

    def state_write_failed(self, job, state, error):
        self.infrastructure_event('state_db_write_failed', job_id=job['job_id'],
                                  attempt_id=job.get('attempt_id'), state=state, error=str(error))

    def write_completion(self, job):
        """在调用方的事务内同时登记终态与唯一的结果。"""
        self.write_state(job)
        row = (job['job_id'], job.get('attempt_id'), json.dumps(job['result']))
        self.db.execute('INSERT INTO completions VALUES(?,?,?,?)',
                        (row[0], row[1], job.get('entry_id') or job.get('manifest', {}).get('entry_id'), row[2]))
        return row

    def restore_failed_completions(self):
        for path in (self.run / 'jobs').glob('*/state-db-failure.json'):
            job = read(path)
            def persist():
                if not self.db.execute('SELECT 1 FROM completions WHERE job_id=?', (job['job_id'],)).fetchone():
                    self.write_completion(job)

            self.write_db(persist)
            path.unlink()

    def export_state(self, job):
        atomic_json(self.run / 'jobs' / job['job_id'] / 'state.json', job)
        if job.get('attempt_id'):
            atomic_json(self.run / 'jobs' / job['job_id'] / 'attempts' / job['attempt_id'] / 'state.json', job)

    def infrastructure_event(self, event, **fields):
        self.assert_current()
        with self.lock:
            record = dict(event=event, timestamp=time.time(), **fields)
            append_infrastructure_event(self.run, record)
            self.infrastructure_counts[event] = self.infrastructure_counts.get(event, 0) + 1
            atomic_json(self.run / 'infrastructure-summary.json', dict(counts=self.infrastructure_counts,
                        total=sum(self.infrastructure_counts.values()), updated=time.time()))

    def unavailable(self, name, error):
        with self.lock:
            node = self.qos.nodes[name]
            was_online = node['online']
            node.update(online=False, infrastructure_error=str(error))
            if was_online:
                self.infrastructure_event('node_unavailable', node=name, error=str(error))
            self.changed.set()

    def skip_unreachable(self, name, error):
        """仅停止该节点的新派发；已启动 attempt 仍由原恢复流程取证。"""
        with self.lock:
            self.unavailable(name, error)
            node = self.qos.nodes[name]
            if not node.get('dispatch_unreachable'):
                self.infrastructure_event('node_unreachable_skipped', node=name, error=str(error))
            node['dispatch_unreachable'] = True

    @staticmethod
    def execution_problem(result):
        counts = ('errors', 'unfinished-paths', 'execution-timeouts', 'smt-timeouts',
                  'omitted-cases', 'model-query-timeouts', 'pending-batches')
        if rss_termination(result):return False
        return bool(result.get('problem') or result.get('error_count') or
                    any((result.get('summary') or {}).get(k, 0) for k in counts))

    def isolate_task_error(self, result):
        return bool(self.config.get('native', {}).get('direct_continue_on_error') and task_error(result))

    def progress_stops_batch(self, report):
        return stop_on_progress(report, self.config.get('native', {}).get('direct_continue_on_error', False))

    def remote_event(self, job, message):
        self.assert_current()
        directory = self.run / 'jobs' / job['job_id']
        if 'progress' in message:
            self.ack_policy(job,message['progress'])
            atomic_json(directory / 'progress.json', message['progress'])
            if self.progress_stops_batch(message['progress']):
                atomic_json(self.run / 'problem.json', dict(job_id=job['job_id'], **message['progress']))
                (self.run / 'stop').touch()

    def requeue_lost(self, job, error):
        with self.lock:
            old = dict(job, retired_generation=self.generation)
            if old.get('state_db_error') or not self.state(old, 'LOST', infrastructure_error=str(error)):
                job['state_db_error'] = old['state_db_error']
                self.finish(job, None, release=False)
                return
            self.retired.append(old)
            progress = self.run / 'jobs' / job['job_id'] / 'progress.json'
            if progress.exists():
                atomic_json(progress.parent / 'attempts' / old['attempt_id'] / 'progress.json',
                            json.loads(progress.read_text()))
                progress.unlink(missing_ok=True)
            self.qos.release(job['job_id'])
            self.unavailable(job['node'], error)
            self.infrastructure_event('attempt_requeued', job_id=job['job_id'], node=job['node'],
                                      attempt_id=job['attempt_id'], error=str(error))
            job['attempt_id'] = uuid.uuid4().hex
            job.pop('policy_frozen',None)
            for key in ('attempt', 'return_code', 'remote_manifest'):
                job.pop(key, None)
            self.qos.nodes[old['node']]['execution_paused'] = True
            if not self.state(job, 'WAITING'):
                self.finish(job, None)
            self.changed.set()

    def recover_remote(self, job, error):
        self.unavailable(job['node'], error)
        node = self.qos.nodes[job['node']]
        node['execution_paused'] = True
        self.state(job, 'DISCONNECTED', infrastructure_error=str(error))
        self.infrastructure_event('attempt_disconnected', node=job['node'], job_id=job['job_id'],
                                  attempt_id=job['attempt_id'], error=str(error))
        deadline = time.monotonic() + self.resilience['grace_seconds']
        failures = 0
        while time.monotonic() < deadline:
            if self.detach_event.is_set():
                raise transport.HandoverDetached()
            try:
                reply = transport.observe(node, job['job_id'], job['attempt_id'], self.cancelled(job),
                                          timeout=self.resilience['rpc_timeout'],resource_policy=self.policy_for(job),session=self.session,generation=self.generation)
                self.remote_event(job, reply)
                result = reply.get('result')
                if result is not None:
                    if not result.get('execution_confirmed') and not self.execution_problem(result):
                        # 远端退出证据缺失仍属于节点基础设施问题；宽限内继续取证。
                        if self.node_stop.wait(self.resilience['probe_interval']):
                            break
                        continue
                    self.infrastructure_event('attempt_recovered', node=job['node'], job_id=job['job_id'],
                                              attempt_id=job['attempt_id'])
                    if result.get('infrastructure_lost') and not rss_termination(result) and not self.execution_problem(result) and not self.cancelled(job):
                        self.requeue_lost(job, 'worker lease expired')
                    else:
                        self.collect_result(job, result)
                    return
                if reply.get('worker-error'):
                    raise RuntimeError(reply['worker-error']['error'])
                if reply.get('attempt'):
                    if job['state'] == 'DISCONNECTED':
                        self.infrastructure_event('attempt_reconnected', node=job['node'], job_id=job['job_id'],
                                                  attempt_id=job['attempt_id'])
                    failures = 0
                    node['execution_paused'] = False
                    # 已重连仍沿用原 attempt；恢复后继续有界轮询，不另起求解。
                    deadline = time.monotonic() + self.resilience['grace_seconds']
                    if job['state'] != 'RUNNING':
                        self.state(job, 'RUNNING', attempt=reply['attempt'], last_renewal=time.monotonic())
            except Exception as retry_error:
                failures += 1
                self.unavailable(job['node'], retry_error)
                node['execution_paused'] = True
                if job['state'] != 'DISCONNECTED':
                    self.state(job, 'DISCONNECTED')
                self.infrastructure_event('attempt_retry', node=job['node'], job_id=job['job_id'],
                                          attempt_id=job['attempt_id'], error=str(retry_error))
            delay = min(self.resilience['probe_interval'],
                        self.resilience['retry_backoff'] * 2**min(failures, 8))
            if self.node_stop.wait(delay):
                break
        if self.cancelled(job) or (self.run / 'stop').exists():
            self.finish(job, dict(return_code=125, infrastructure_error=str(error),
                        node=job['node'], attempt_id=job['attempt_id']), release=False)
        else:
            self.requeue_lost(job, error)

    def reconcile_node(self, name):
        """旧 LOST attempt 清理证据未确认前，该节点保持隔离；迟到错误仍停止。"""
        if self.qos.nodes[name].get('execution_unknown'):
            return False
        with self.lock:
            retired = list(self.retired)
        for old in retired:
            if old['node'] != name:
                continue
            # 旧版检查点里的 LOST 记录最迟由交接或崩溃前一代写入。
            retirement = dict(generation=old.get('retired_generation', max(0, self.generation - 1)),
                              lease_seconds=old.get('lease_seconds'))
            reply = transport.observe(self.qos.nodes[name], old['job_id'], old['attempt_id'], True,
                                      timeout=self.resilience['rpc_timeout'], session=self.session,
                                      generation=self.generation, retired=retirement)
            result = reply.get('result')
            directory = self.run / 'jobs' / old['job_id'] / 'attempts' / old['attempt_id']
            if reply.get('progress'):
                atomic_json(directory / 'progress.json', reply['progress'])
                if self.progress_stops_batch(reply['progress']):
                    atomic_json(self.run / 'problem.json', dict(job_id=old['job_id'],
                        attempt_id=old['attempt_id'], **reply['progress']))
                    (self.run / 'stop').touch()
            if result is None:
                cleanup = reply.get('cleanup')
                if not cleanup_confirmed(cleanup, old):
                    return False
                atomic_json(directory / 'cleanup.json', cleanup)
                self.infrastructure_event('late_attempt_cleanup_confirmed', node=name, job_id=old['job_id'],
                                          attempt_id=old['attempt_id'])
            else:
                result.setdefault('session', old.get('session', DEFAULT_SESSION))
                result.setdefault('node', name)
                if self.isolate_task_error(result):
                    result['task_error'] = True
                atomic_json(directory / 'result.json', result)
                self.infrastructure_event('late_attempt_result', node=name, job_id=old['job_id'],
                                          attempt_id=old['attempt_id'], return_code=result['return_code'])
                code = result['return_code']
                uncertain_infrastructure = not result.get('execution_confirmed') and result.get('remote_state') == 'unknown'
                late_error = self.execution_problem(result) or (not uncertain_infrastructure and code != 0 and not (
                    code == 143 and result.get('cancelled') or
                    code == 124 and self.config.get('native', {}).get('direct_continue_on_timeout')))
                if late_error and not self.isolate_task_error(result) and not rss_termination(result) and not (result.get('infrastructure_lost') and not self.execution_problem(result)):
                    atomic_json(self.run / 'problem.json', dict(job_id=old['job_id'],
                                attempt_id=old['attempt_id'], problem='迟到 attempt 存在执行错误', result=result))
                    (self.run / 'stop').touch()
                if not result.get('execution_confirmed'):
                    return False
            with self.lock:
                self.retired.remove(old)
        with self.lock:
            if not any(j.get('node') == name and j.get('state') == 'DISCONNECTED' for j in self.jobs.values()):
                self.qos.nodes[name]['execution_paused'] = False
        return True

    def check_availability(self):
        # 资源查询暂停仍沿用已有无限退避规则，不把它等同于执行节点失联。
        with self.lock:
            configured=[n for n in self.qos.nodes.values() if not n.get('draining')]
            if self.dispatch_paused or not configured or any(n['online'] for n in configured):
                self.all_unavailable_since = None
                self.dispatch_waiting = False
                return
            # 单纯预检／staging 失败尚未启动任务，可以持续等待节点恢复。
            # 有在途或旧 LOST／UNKNOWN 证据时，保留原来的全节点失联保护。
            uncertain = (self.retired or any(n.get('execution_unknown') or n.get('execution_paused')
                         for n in self.qos.nodes.values()) or any(
                         j['state'] in ('STARTING', 'RUNNING', 'DISCONNECTED', 'COLLECTING', 'UNKNOWN')
                         for j in self.jobs.values()))
            if not uncertain:
                self.all_unavailable_since = None
                if not self.dispatch_waiting:
                    self.infrastructure_event('dispatch_waiting', nodes=[n['name'] for n in configured],
                        reason='所有节点不可达，队列保持等待，继续定期预检')
                self.dispatch_waiting = True
                return
            self.dispatch_waiting = False
            now = time.monotonic()
            if self.all_unavailable_since is None:
                self.all_unavailable_since = now
            if now - self.all_unavailable_since >= self.resilience['grace_seconds'] and not (self.run / 'stop').exists():
                self.infrastructure_event('all_nodes_unavailable', grace_seconds=self.resilience['grace_seconds'])
                atomic_json(self.run / 'problem.json', dict(infrastructure_error='所有节点不可用且已超过宽限期'))
                (self.run / 'stop').touch()

    def monitor_node(self, node):
        while not self.stopping and not self.node_stop.is_set() and not (self.run / 'stop').exists():
            current=self.qos.nodes[node['name']]
            if current.get('drained') or current.get('drain_releasing'):
                if self.node_stop.wait(.2):break
                continue
            name, report = self.preflight(node)
            with self.lock:
                path = self.run / 'preflight.json'
                reports = json.loads(path.read_text()) if path.exists() else {}
                reports[name] = report
                atomic_json(path, reports)
            if self.node_stop.wait(self.resilience['probe_interval']):
                break

    def finish(self, job, result, release=True):
        # 能释放预约的前置失败／取消已确认没有执行；未知后代的分支显式传 release=False。
        # None 表示状态写入已失败，且没有可用于批次停止判断的执行结果。
        execution_result = result
        if result is None:
            result = dict(return_code=125)
        result.setdefault('execution_confirmed', release)
        if self.isolate_task_error(result):
            result['task_error'] = True
        if (result.get('cancelled') and result.get('return_code')==130 and
            job.get('manifest',{}).get('entry_id') and not self.stopping and not (self.run/'stop').exists()):
            result['queue_cancelled']=True
        if job.get('manifest', {}).get('command_task'):
            result['command_task'] = True
        if result.get('infrastructure_error'):
            self.infrastructure_event('infrastructure_result', job_id=job['job_id'],
                attempt_id=job.get('attempt_id'), node=job.get('node'), error=result['infrastructure_error'])
        if infrastructure_resource_problem(result.get('problem')):
            self.infrastructure_event('resource_stop', job_id=job['job_id'], node=job.get('node'),
                                      problem=result['problem'])
        with self.lock:
            self.assert_current()
            current=self.current_queue_entries()
            manifest = job.get('manifest', {})
            entry_id = job.get('entry_id') or manifest.get('entry_id')
            entry = current.get(entry_id, self.queue_history.get(entry_id, {}))
            session = job.get('session', DEFAULT_SESSION)
            if job.get('state') in (None, 'PREPARING', 'WAITING'):
                session = entry.get('session', manifest.get('session', session))
            result.setdefault('session', session)
            result.setdefault('node', job.get('node'))
            job_id, attempt_id = job['job_id'], job.get('attempt_id')
            directory = self.run / 'jobs' / job_id
            current_job = self.jobs.get(job_id)
            if current_job is not None and current_job.get('attempt_id') != attempt_id:
                atomic_json(directory / 'attempts' / attempt_id / 'result.json', result)
                return
            known = current_job if current_job is not None else job
            if known.get('state') in FINAL_STATES and known.get('result') is not None:
                export_finals(self.run, [(job_id, attempt_id, json.dumps(known['result']))])
                return

            state_error = job.get('state_db_error')
            if state_error:
                result = missing_state_evidence(result, state_error, execution_result=execution_result)
            state = 'UNKNOWN' if not release else 'CANCELLED' if result.get('cancelled') and not state_error else (
                'SUCCEEDED' if result['return_code'] == 0 else 'FAILED')
            completed = dict(job, state=state, result=dict(result), session=result['session'], return_code=result['return_code'])

            def persist():
                previous = self.db.execute('SELECT job_id,attempt_id,record FROM completions WHERE job_id=?',
                                           (job_id,)).fetchone()
                stored = self.db.execute('SELECT record FROM jobs WHERE id=?', (job_id,)).fetchone()
                if (stored and json.loads(stored[0]).get('attempt_id') != attempt_id
                        and not (state_error and current_job is job)):
                    return 'stale', None
                if previous:
                    return 'previous', previous
                return 'completed', self.write_completion(completed)

            status, row = 'unwritten', None
            if execution_result is not None:
                try:
                    status, row = self.write_db(persist)
                except sqlite3.Error as error:
                    self.state_write_failed(job, state, error)
                    result = missing_state_evidence(result, error, execution_result=execution_result)
                    completed.update(state='FAILED' if release else 'UNKNOWN', result=result, return_code=125)
            if status == 'unwritten':
                # 崩溃恢复时先补回 SQLite，避免按旧状态重新派发。
                atomic_json(directory / 'state-db-failure.json', completed)
                row = (job_id, attempt_id, json.dumps(result))
            if status == 'stale':
                atomic_json(directory / 'attempts' / attempt_id / 'result.json', result)
                return
            if status == 'previous':
                export_finals(self.run, [row])
                return
            job.update(completed)
            if release:
                self.qos.release(job_id)
            else:
                node = self.qos.nodes[job['node']]
                node['execution_unknown'] = True
                if result.get('local') and node.get('work_dir'):
                    atomic_json(Path(node['work_dir']) / 'native/local-unknown' / (job_id + '.json'), result)
            self.export_state(job)
            export_finals(self.run, [row])
            self.write_queue_status(current)
            self.changed.set()

    def probe_resources(self, name):
        """失败只暂停该节点的新预约，成功完整采样后恢复；不释放运行任务。"""
        node = self.qos.nodes[name]
        try:
            report = transport.usage(node, self.extra_cache_paths if node.get('local') else [])
        except Exception as error:
            with self.lock:
                check = self.resource_checks.setdefault(name, {})
                failures = check.get('failures', 0) + 1
                delay = min(60, 5 * 2**min(failures - 1, 4))
                check.update(failures=failures, paused=True, last_error=str(error),
                             next_check=time.time() + delay, warning=failures >= 5)
                node['resource_paused'] = True
                self.infrastructure_event('resource_retry', node=name, attempt=failures, delay=delay, error=str(error))
                self.save_storage_status()
                self.changed.set()
            return delay
        with self.lock:
            self.storage_reports[name] = report
            if self.resource_checks.get(name, {}).get('paused'):
                self.infrastructure_event('resource_recovered', node=name)
            self.resource_checks[name] = dict(failures=0, paused=False, warning=False,
                                              last_success=time.time(), next_check=time.time() + 10)
            node['resource_paused'] = False
            reason = self.save_storage_status()
            if reason:
                atomic_json(self.run / 'problem.json', dict(problem=reason))
                (self.run / 'stop').touch()
            self.changed.set()
        return 10

    def save_storage_status(self):
        # 旧值只留作诊断；暂停节点不能凭上次磁盘值承接新任务。
        threshold = resource_problem(self.storage_reports)
        warn = self.config.get('native', {}).get('storage_threshold_action', DEFAULT_STORAGE_THRESHOLD_ACTION) == 'warn'
        reason = None if warn else threshold
        atomic_json(self.run / 'storage.json', dict(nodes=self.storage_reports,
                   checks=self.resource_checks, problem=reason, warning=threshold if warn else None,
                   updated=time.time()))
        warnings = {name: check for name, check in self.resource_checks.items() if check['warning']}
        path = self.run / 'resource-warnings.json'
        if warnings or path.exists():
            atomic_json(path, dict(nodes=warnings, updated=time.time()))
        return reason

    def check_node_resources(self, name):
        while not self.stopping and not self.node_stop.is_set() and not (self.run / 'stop').exists():
            node = self.qos.nodes[name]
            delay = self.probe_resources(name) if node['online'] else .2
            if self.resource_stop.wait(delay):
                return

    def check_resources(self):
        # 各节点独立查询：满载节点的SSH／du不能阻塞健康节点采样及派发。
        with ThreadPoolExecutor(max_workers=len(self.qos.nodes)) as pool:
            list(pool.map(self.check_node_resources, self.qos.nodes))

    def preflight(self, node):
        if not self.resilience['enabled']:
            return self.preflight_legacy(node)
        name = node['name']
        if node.get('local'):
            if (self.run/'driver.json').exists():
                try:
                    report=managed_owner(self.run,node)
                    self.qos.nodes[name]['cpus']=min(node['cpus'],report['cpus'])
                    self.qos.nodes[name]['online']=not self.qos.nodes[name].get('execution_unknown',False)
                    return name,report
                except Exception as error:
                    self.qos.nodes[name]['online']=False
                    return name,dict(error=str(error))
            if self.qos.nodes[name].get('execution_unknown'):
                return name, dict(error='本地执行身份未确认')
            if any(n == name and child.poll() is None for n, child in self.owners):
                self.qos.nodes[name]['online'] = True
                return name, dict(cpus=self.qos.nodes[name]['cpus'], machine=os.uname().machine)
            name, report = self.preflight_legacy(node)
            if 'error' in report:
                self.skip_unreachable(name, report['error'])
            else:
                self.qos.nodes[name].pop('dispatch_unreachable', None)
            return name, report
        error = None
        for retry in range(self.resilience['preflight_attempts']):
            if self.stopping or (self.run / 'stop').exists():
                break
            try:
                if not self.reconcile_node(name):
                    raise RuntimeError('旧 attempt 仍未确认清理完成')
                with self.lock:
                    self.owned_nodes.add(name)
                with self.lock:self.owner_grace.setdefault(name,self.resilience['grace_seconds']+60)
                report = transport.owner(node, self.session, self.owner_grace[name],
                                         timeout=self.resilience['preflight_timeout'] * (retry + 1),generation=self.generation)
                if report['machine'] != os.uname().machine:
                    raise RuntimeError('节点 CPU 架构与主控不同')
                with self.lock:
                    current = self.qos.nodes[name]
                    was_online = current['online']
                    self.owned_nodes.add(name)
                    current.update(cpus=min(node['cpus'], report['cpus']),
                                   online=not current.get('execution_paused', False)
                                   and not current.get('execution_unknown', False)
                                   and not any(old['node'] == name for old in self.retired))
                    current.pop('infrastructure_error', None)
                    current.pop('dispatch_unreachable', None)
                    if not was_online and current['online']:
                        self.infrastructure_event('node_recovered', node=name)
                    self.changed.set()
                return name, report
            except Exception as failure:
                error = str(failure)
                self.skip_unreachable(name, error)
                self.infrastructure_event('preflight_retry', node=name, attempt=retry + 1,
                    timeout=self.resilience['preflight_timeout'] * (retry + 1), error=error)
                if retry + 1 < self.resilience['preflight_attempts']:
                    if self.node_stop.wait(self.resilience['retry_backoff'] * 2**retry):
                        break
        return name, dict(error=error or '主控停止')

    def preflight_legacy(self, node):
        if node.get('local') and (self.run/'driver.json').exists():
            try:
                deadline=time.monotonic()+3
                while True:
                    try:
                        report=managed_owner(self.run,node)
                        break
                    except RuntimeError:
                        if self.node_stop.wait(.05) or time.monotonic()>=deadline:raise
                self.qos.nodes[node['name']]['cpus']=min(node['cpus'],report['cpus'])
                self.qos.nodes[node['name']]['online']=True
                return node['name'],report
            except Exception as error:
                self.qos.nodes[node['name']]['online']=False
                return node['name'],dict(error=str(error))
        child = None
        try:
            child = transport.start(node, {'action': 'owner'})
            with selectors.DefaultSelector() as ready:
                ready.register(child.stdout, selectors.EVENT_READ)
                if not ready.select(20):
                    raise TimeoutError('节点预检超时')
            report = transport.response(child)
            if report['machine'] != os.uname().machine:
                raise RuntimeError('节点 CPU 架构与主控不同')
            with self.lock:
                self.qos.nodes[node['name']]['cpus'] = min(node['cpus'], report['cpus'])
                self.qos.nodes[node['name']]['online'] = True
                self.owners.append((node['name'], child))
            return node['name'], report
        except Exception as error:
            if child is not None:
                transport.close(child)
            self.qos.nodes[node['name']]['online'] = False
            return node['name'], {'error': str(error)}

    def cancelled(self, job):
        return (self.stopping or (self.run / 'stop').exists() or (self.run / 'cancel' / job['job_id']).exists()
                or bool(job.get('manifest',{}).get('entry_id') and
                        (self.run/'cancel'/job['manifest']['entry_id']).exists()))

    def prepare(self, request):
        if request.get('command_task'):
            from scheduler.native.commands import describe_task
            manifest = describe_task(request['argv'], request['cwd'], request['command_task'])
        else:
            manifest = describe(request['argv'], request['cwd'], direct=request.get('direct', False))
        Path(manifest['cwd']).relative_to(self.workspace)
        manifest['environment'] = {k: v for k, v in request.get('environment', {}).items() if k in ENVIRONMENT}
        if manifest.get('direct') and 'direct_resource_limits' in self.config.get('native', {}):
            manifest['resource_limits'] = dict(self.config['native']['direct_resource_limits'])
        for key in ('log_path', 'proxy_pid', 'proxy_start', 'entry_id', 'nodes', 'session'):
            if key in request:
                manifest[key] = request[key]
        return manifest

    def write_queue_status(self,current=None):
        """随队列操作原子发布状态；已完成和已取消项保留结果。"""
        if current is None:current=self.current_queue_entries()
        entries=dict(self.queue_history);entries.update(current)
        jobs={j.get('manifest',{}).get('entry_id') or j.get('entry_id'):j for j in self.jobs.values()}
        entries.update({name:entries.get(name,{}) for name in jobs if name is not None})
        rows=[]
        for name,entry in entries.items():
            job=jobs.get(name,{})
            raw=job.get('state')
            result=job.get('result')
            outcome=None
            if raw in ('SUCCEEDED','FAILED','UNKNOWN','CANCELLED'):
                outcome='error' if raw=='UNKNOWN' else queue_outcome(result or {})
            state=('cancelled' if outcome=='cancelled' or not job and
                   (entry.get('cancel') or name not in current or self.stopping) else
                   'finished' if outcome is not None else
                   'running' if raw and raw not in ('PREPARING','WAITING') else 'queued')
            if state=='cancelled':outcome='cancelled'
            session = (entry.get('session', DEFAULT_SESSION) if not raw or raw in ('PREPARING', 'WAITING')
                       else job.get('session', DEFAULT_SESSION))
            node = (result or {}).get('node', job.get('node')) if state != 'queued' else None
            rows.append(dict(id=name,state=state,session=session,node=node,result=result,
                             outcome=outcome,return_code=(result or {}).get('return_code')))
        atomic_json(self.run/'queue-status.json',rows)

    def prepare_remote(self, description):
        request = dict(argv=description['original_argv'], cwd=description['cwd'],
                       environment=description['environment'], log_path=description.get('log_path'))
        if description.get('command_task'):
            from scheduler.native.commands import sniff_task
            manifest = sniff_task(description, self.workspace)
        else:
            manifest = sniff(request['argv'], request['cwd'], self.workspace, request.get('log_path'),
                             direct=description.get('direct', False))
        environment = {k: v for k, v in request.get('environment', {}).items()
                       if k in ENVIRONMENT}
        manifest['environment'] = environment
        if 'resource_limits' in description:
            manifest['resource_limits'] = dict(description['resource_limits'])
        binary = (Path(request['cwd']) / request['argv'][manifest['binary_index']]).resolve()
        with self.freeze_lock:
            if self.cache is None:
                self.cache = Cache(self.run.parent.parent / 'cache' / self.workspace_id)
            runtime_key = str(binary)
            if not hasattr(self, 'runtimes'):
                self.runtimes = {}
            if manifest.get('command_task'):
                libraries, loader = {}, None
            else:
                if runtime_key not in self.runtimes:
                    self.runtimes[runtime_key] = runtime_files(binary)
                libraries, loader = self.runtimes[runtime_key]
            files = dict(manifest.pop('files'))
            files.update({'_runtime/' + name: source for name, source in libraries.items()})
            entries = {}
            for logical, source in files.items():
                # 本轮第一次发现时冻结；已经排队的任务不受源文件后续编辑影响。
                if source not in self.frozen:
                    self.frozen[source] = self.cache.freeze(source)
                entries[logical] = self.frozen[source]
        manifest['entries'] = entries
        manifest['loader'] = loader
        manifest['generation'] = hashlib.sha256(json.dumps(
            {k: v['digest'] for k, v in sorted(entries.items())}, sort_keys=True).encode()).hexdigest()
        return manifest

    def perform_local(self, job):
        directory = self.run / 'jobs' / job['job_id']
        self.freeze_job_policy(job)
        if not self.state(job, 'STARTING', local=True, transferred_bytes=0):
            return self.finish(job, None)
        # proxy 持有原 recipe 的 stdout/stderr 与完整环境；让它直接启动原命令。
        atomic_json(directory / 'local.json', dict(manifest=job['manifest'], node=job['node'],
                                                  job_id=job['job_id'], attempt_id=job['attempt_id'],
                                                  continue_on_error=self.config.get('native', {}).get('direct_continue_on_error', False)))
        return self.observe_local(job)

    def observe_local(self, job):
        directory = self.run / 'jobs' / job['job_id']
        running = job['state']=='RUNNING'
        while not (directory / 'local-result.json').exists():
            if self.detach_event.is_set():
                raise transport.HandoverDetached()
            if self.cancelled(job):
                (self.run / 'cancel' / job['job_id']).touch()
            if not running and (directory / 'local-running.json').exists():
                self.state(job, 'RUNNING', **json.loads((directory / 'local-running.json').read_text()))
                running = True
            manifest = job['manifest']
            try:
                pid = manifest['proxy_pid']
                alive = process_identity(pid) == manifest['proxy_start']
            except (KeyError, FileNotFoundError, ProcessLookupError):
                alive = False
            if not alive:
                self.qos.nodes[job['node']]['online'] = False
                result = recover(dict(job_id=job['job_id'], node=job['node'], manifest=manifest), directory)
                self.finish(job, result, release=result.get('execution_confirmed', False))
                if self.resilience['enabled'] and result.get('execution_confirmed'):
                    self.qos.nodes[job['node']]['online'] = True
                return
            time.sleep(.05)
        result = json.loads((directory / 'local-result.json').read_text())
        self.state(job, 'COLLECTING')
        confirmed = result.get('execution_confirmed', False)
        if not confirmed:
            self.qos.nodes[job['node']]['online'] = False
        self.finish(job, result, release=confirmed)

    def perform_guarded(self, job):
        try:
            self.perform(job)
        except transport.HandoverDetached:
            pass

    def perform(self, job):
        node = self.qos.nodes[job['node']]
        if node.get('local'):
            try:
                self.perform_local(job)
            except Exception as error:
                directory = self.run / 'jobs' / job['job_id']
                node['online'] = False
                self.finish(job, dict(return_code=125, local=True, infrastructure_error=str(error)),
                            release=not (directory / 'local.json').exists())
            return
        try:
            manifest = self.prepare_remote(job['manifest'])
            if not self.state(job, 'RESERVED', remote_manifest=manifest):
                return self.finish(job, None)
        except Exception as error:
            self.finish(job, dict(return_code=125, job_id=job['job_id'], infrastructure_error=str(error)))
            return
        started = False
        try:
            if not self.state(job, 'STAGING'):
                return self.finish(job, None)
            sync = transport.stage(node, self.workspace_id, manifest['generation'], manifest['entries'],
                                   cancelled=lambda: self.cancelled(job))
            if not self.state(job, 'STARTING', transferred_bytes=sync['transferred_bytes']):
                return self.finish(job, None)
            if self.cancelled(job):
                self.finish(job, {'return_code': 130, 'cancelled': True, 'job_id': job['job_id']})
                return
            directory = self.run / 'jobs' / job['job_id']
            # STARTING 起的传输失败不能证明远端未运行；保留预约并标 UNKNOWN。
            self.freeze_job_policy(job,manifest)
            started = True
            def event(message):
                job['last_renewal']=time.monotonic()
                if message.get('state') == 'RUNNING' and job['state'] != 'RUNNING':
                    self.state(job, 'RUNNING', attempt=message['attempt'])
                if 'progress' in message:
                    self.ack_policy(job,message['progress'])
                    atomic_json(directory / 'progress.json', message['progress'])
                    if self.progress_stops_batch(message['progress']):
                        atomic_json(self.run / 'problem.json', dict(job_id=job['job_id'], **message['progress']))
                        (self.run / 'stop').touch()
                if 'log' in message:
                    with (directory / 'stream.log').open('ab') as stream:
                        stream.write(base64.b64decode(message['log']))
            request = dict(job_id=job['job_id'], attempt_id=job['attempt_id'],
                           workspace=self.workspace_id, generation=manifest['generation'], manifest=manifest,
                           node=node['name'], lease_seconds=self.config.get('native', {}).get('lease_seconds', 60))
            if self.resilience['enabled']:
                job['lease_seconds']=self.resilience['grace_seconds']
                request.update(session=self.session,controller_generation=self.generation, lease_seconds=job['lease_seconds'],
                    cursor=job.setdefault('log_cursor',{}),detach=self.detach_event.is_set,detach_event=self.detach_event)
                result = transport.execute_resilient(node, request, lambda: self.cancelled(job), event,
                    timeout=self.resilience['rpc_timeout'], interval=min(2, self.resilience['probe_interval']),
                    policy=lambda:self.policy_for(job))
                if not result.get('execution_confirmed') and not self.execution_problem(result):
                    self.recover_remote(job, result.get('infrastructure_error', '远端退出证据未确认'))
                    return
                if result.get('infrastructure_lost') and not rss_termination(result) and not self.execution_problem(result) and not self.cancelled(job):
                    self.requeue_lost(job, 'worker lease expired')
                    return
            else:
                result = transport.execute(node, request, lambda: self.cancelled(job), event,policy=lambda:self.policy_for(job))
            self.state(job, 'COLLECTING')
            self.collect_result(job, result)
            return
        except Exception as error:
            if not started and self.cancelled(job):
                self.finish(job, dict(return_code=130, cancelled=True, job_id=job['job_id']))
                return
            if self.resilience['enabled']:
                if started:
                    self.unavailable(node['name'], error)
                else:
                    self.skip_unreachable(node['name'], error)
            else:
                node['online'] = False
            if not started:
                # staging 尚未启动监督器，可安全溢出到其他健康节点。
                with self.lock:
                    self.qos.release(job['job_id'])
                    if self.resilience['enabled']:
                        old = dict(job)
                        if not self.state(old, 'NOT_STARTED', staging_error=str(error)):
                            job['state_db_error'] = old['state_db_error']
                            return self.finish(job, None)
                        self.infrastructure_event('staging_retry', node=node['name'], job_id=job['job_id'],
                                                  attempt_id=job['attempt_id'], error=str(error))
                        job['attempt_id'] = uuid.uuid4().hex
                    if not self.state(job, 'WAITING', staging_error=str(error)):
                        return self.finish(job, None)
                    self.changed.set()
                return
            if self.resilience['enabled']:
                self.recover_remote(job, error)
                return
            if started:
                for retry in range(3):
                    try:
                        result = transport.inspect(node, job['job_id'], job['attempt_id'])
                        if result is not None:
                            self.collect_result(job, result)
                            return
                    except Exception:
                        break
                    time.sleep(1)
            self.finish(job, {'return_code': 125, 'job_id': job['job_id'],
                              'infrastructure_error': str(error), 'remote_state': 'unknown' if started else 'not_started',
                              'node': node['name'], 'attempt_id': job['attempt_id']}, release=not started)

    def collect_result(self, job, result):
        confirmed = result.get('execution_confirmed', False)
        with self.lock:
            if confirmed:
                self.qos.release(job['job_id'])
            else:
                self.qos.nodes[job['node']]['online'] = False
        directory = self.run / 'jobs' / job['job_id']
        try:
            (directory / 'tail.log').write_bytes(base64.b64decode(result.pop('tail', '')))
        except (OSError, ValueError) as error:
            result.update(retrieval='pending', retrieval_error=str(error))
        self.finish(job, result, release=confirmed)

    def ingest(self):
        for path in sorted((self.run / 'requests').glob('*.json')):
            job_id = path.stem
            if job_id in self.jobs:
                continue
            job = {'job_id': job_id, 'attempt_id': uuid.uuid4().hex, 'submitted': time.time()}
            self.jobs[job_id] = job
            if not self.state(job, 'PREPARING'):
                self.finish(job, None)
                continue
            try:
                request = json.loads(path.read_text())
                job['entry_id']=request.get('entry_id')
                manifest = self.prepare(request)
                job['manifest'] = manifest
                if not self.qos.possible(manifest['cores']):
                    with self.lock:
                        entry = self.current_queue_entries().get(job['entry_id'], manifest)
                        session, _, error = self.queue_route(entry)
                    if error:
                        self.finish(job, dict(return_code=125, config_error=error, session=session, node=None))
                        continue
                    raise ValueError(f"UNSCHEDULABLE：{manifest['cores']} 核超过所有节点容量")
                if not self.state(job, 'WAITING'):
                    self.finish(job, None)
                    continue
                self.poll_queue_policy()
                self.sync_queue_job(job)
            except Exception as error:
                self.finish(job, {'return_code': 125, 'job_id': job_id, 'infrastructure_error': str(error)})

    def queue_route(self, entry):
        session = entry.get('session', DEFAULT_SESSION)
        nodes = entry.get('nodes')
        session_nodes = self.queue_sessions.get(session)
        if session_nodes is None:
            error = None if session == DEFAULT_SESSION else f'未知会话 {session!r}，请核对 sessions.toml'
            return session, nodes, error
        if nodes is None:
            return session, session_nodes, None
        candidates = set(nodes).intersection(session_nodes)
        error = None if candidates else f'队列项 nodes 与会话 {session!r} 的 nodes 无交集'
        return session, candidates, error

    def schedule(self):
        with self.lock:
            self.poll_reload()
            for name, owner in self.owners:
                if owner.poll() is not None:
                    self.qos.nodes[name]['online'] = False
            now = time.monotonic()
            previous = self.dispatch_blocked_since
            # 旧交接检查点中的计时只属于 default。
            if not isinstance(previous, dict):
                previous = {} if previous is None else {DEFAULT_SESSION: previous}
            throttled = {session: since for session, since in previous.items()
                         if now - since < self.dispatch_policy['poll_interval_seconds']}
            blocked = dict(throttled)
            head_blocked = set()
            considered=set()
            while True:
                entries=self.current_queue_entries()
                positions={name:index for index,name in enumerate(entries)}
                waiting=[]
                for job in list(self.jobs.values()):
                    if job['state']!='WAITING' or job['job_id'] in considered:continue
                    manifest = job['manifest']
                    entry_id=manifest.get('entry_id')
                    entry=entries.get(entry_id)
                    removed=self.queue_policy is not None and entry_id is not None and entry is None
                    if removed or entry and entry.get('cancel') or self.cancelled(job):
                        self.finish(job,dict(return_code=130,cancelled=True,job_id=job['job_id']))
                        continue
                    if entry:job['priority']=entry.get('priority',0)
                    session, nodes, error = self.queue_route(entry if entry is not None else manifest)
                    if error:
                        self.finish(job, dict(return_code=125, config_error=error, session=session, node=None))
                    elif session not in throttled and session not in head_blocked:
                        waiting.append((job, session, nodes))
                if not waiting or self.dispatch_paused:break
                job, session, nodes = min(waiting, key=lambda item: (-item[0].get('priority', 0),
                    positions.get(item[0]['manifest'].get('entry_id'), len(entries))))
                considered.add(job['job_id'])
                name = self.qos.reserve(job['job_id'], job['manifest']['cores'], **({'nodes':nodes} if nodes is not None else {}))
                if name is not None:
                    if not self.state(job, 'RESERVED', node=name, session=session):
                        self.finish(job, None)
                        continue
                    thread = threading.Thread(target=self.perform_guarded, args=(job,), name=job['job_id'], daemon=True)
                    self.threads.append(thread)
                    thread.start()
                elif nodes is None and not self.resilience['enabled'] and not any(n['online'] and n['cpus'] >= job['manifest']['cores'] for n in self.qos.nodes.values()):
                    self.finish(job, {'return_code': 125, 'infrastructure_error': '能承接该任务的节点均离线或状态未知'})
                else:
                    blocked[session] = now
                    if not self.dispatch_policy['skip_blocked_head']:
                        head_blocked.add(session)
            self.dispatch_blocked_since = blocked
            atomic_json(self.run / 'status.json', {
                'counts': {state: sum(j['state'] == state for j in self.jobs.values())
                           for state in sorted({j['state'] for j in self.jobs.values()})},
                'nodes': list(self.qos.nodes.values())})
            self.write_queue_status()

    def serve(self):
        if self.resume_token or self.recovery_mode:
            reports=read(self.run/'preflight.json',{})
            self.runtime_started=True
            for job in self.jobs.values():
                if job['state'] in ('RUNNING','STARTING','DISCONNECTED'):self.start_restored_observer(job)
            for node in list(self.qos.nodes.values()):self.start_node_monitor(node)
        elif self.resilience['enabled']:
            reports = {n['name']: dict(pending=True) for n in self.config['nodes']}
            for node in self.qos.nodes.values():
                node['online'] = False
            atomic_json(self.run / 'preflight.json', reports)
            self.runtime_started=True
            for node in list(self.config['nodes']):self.start_node_monitor(node)
        else:
            with ThreadPoolExecutor(max_workers=len(self.config['nodes'])) as pool:
                reports = dict(pool.map(self.preflight, self.config['nodes']))
            atomic_json(self.run / 'preflight.json', reports)
            if not any(n['online'] for n in self.qos.nodes.values()):
                atomic_json(self.run / 'ready.json', {'error': '所有节点预检失败', 'reports': reports})
                return 125
            self.runtime_started=True
            for node in self.config['nodes']:
                self.monitored.add(node['name']);self.start_aux_monitors(node)
        if self.config.get('native', {}).get('direct_storage_guard') and not self.runtime_started:
            self.resource_thread = threading.Thread(target=self.check_resources, daemon=True)
            self.resource_thread.start()
            # 各节点在首次完整报告前保持resource_paused；无需让健康节点等待慢节点。
        if self.resume_token:self.check_claim_deadlines()
        atomic_json(self.run / 'ready.json', self.controller_record())
        if self.resume_token:
            self.handover_status('COMMITTED', controller=self.controller_record())
            self.handover_pending=None
        while True:
            self.assert_current()
            if (self.run/'guardian.json').exists() and not __import__('scheduler.native.handover',fromlist=['alive']).alive(read(self.run/'guardian.json')):
                (self.run/'stop').touch()
            self.save_recovery()
            self.poll_reload()
            self.ingest()
            if (self.run / 'stop').exists():
                self.stopping = True
            if self.resilience['enabled'] and not self.stopping:
                self.check_availability()
            if self.poll_handover():return EXIT_HANDOVER
            if self.handover_pending is None:self.schedule()
            active = any(t.is_alive() for t in self.threads)
            waiting = any(j['state'] in ('PREPARING', 'WAITING', 'RESERVED') for j in self.jobs.values())
            if self.stopping and not active and not waiting:
                break
            self.changed.wait(.05)
            self.changed.clear()
        problem = self.run / 'problem.json'
        return 125 if problem.exists() and json.loads(problem.read_text()).get('infrastructure_error') else 0

    def close(self):
        if self.handover_released:return
        try:self.assert_current()
        except StaleController:
            with self.lock:
                self.db.close()
            self.identity.close()
            return
        self.stopping = True
        self.resource_stop.set()
        self.node_stop.set()
        self.changed.set()
        (self.run / 'stop').touch()
        for thread in self.threads:
            thread.join(timeout=40)
        if self.resource_thread:
            self.resource_thread.join(timeout=20)
        for thread in self.drain_threads:thread.join(timeout=self.resilience['rpc_timeout']+4)
        for name, child in self.owners:
            try:
                child.stdin.write(b'{"close":true}\n')
                child.stdin.flush()
                child.stdin.close()
                child.wait(timeout=80)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                child.kill()
                child.wait()
            finally:
                transport.close(child)
        for thread in self.node_threads:
            thread.join(timeout=self.resilience['preflight_timeout'] * self.resilience['preflight_attempts'] + self.resilience['rpc_timeout'] + 2)
        for name in self.owned_nodes:
            try:
                transport.rpc(self.qos.nodes[name], dict(action='release-owner', session=self.session,controller_generation=self.generation),
                              timeout=self.resilience['rpc_timeout'])
            except Exception as error:
                self.infrastructure_event('owner_release_pending', node=name, error=str(error))
        for thread in [*self.cpu_workers.values(),*self.resource_workers.values()]:thread.join(timeout=6)
        with self.lock:
            self.db.close()
        self.identity.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run')
    parser.add_argument('--check-handover',action='store_true')
    parser.add_argument('--handover-token')
    parser.add_argument('--recover-run',action='store_true')
    parser.add_argument('--config')
    parser.add_argument('--sessions-config', type=Path)
    parser.add_argument('--workspace')
    parser.add_argument('--node', action='append')
    parser.add_argument('--direct-storage-guard', action='store_true')
    parser.add_argument('--continue-on-timeout', action='store_true')
    parser.add_argument('--continue-on-error', action='store_true')
    parser.add_argument('--cache-root', action='append', default=[])
    args = parser.parse_args()
    if args.check_handover:
        import scheduler.native.proxy, scheduler.native.local, scheduler.native.commands
        import scheduler.scripts.common
        print(json.dumps(dict(protocol=PROTOCOL)))
        return 0
    if not all((args.run,args.config,args.workspace)):parser.error('缺少 run/config/workspace')
    config = load_config(args.config)
    if args.node:
        config['nodes'] = [n for n in config['nodes'] if n['name'] in args.node]
        if {n['name'] for n in config['nodes']} != set(args.node):
            raise ValueError('选择了配置以外的节点')
    config.setdefault('native', {})['direct_storage_guard'] = args.direct_storage_guard
    config['native']['direct_continue_on_timeout'] = args.continue_on_timeout
    config['native']['direct_continue_on_error'] = args.continue_on_error
    controller = Controller(args.run, config, args.workspace, config_path=args.config, node_filter=args.node,
                            handover_token=args.handover_token, recover_run=args.recover_run,
                            sessions_path=args.sessions_config)
    controller.extra_cache_paths = args.cache_root
    def stop(number, frame):
        controller.stopping = True
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        return controller.serve()
    finally:
        controller.close()


if __name__ == '__main__':
    raise SystemExit(main())
