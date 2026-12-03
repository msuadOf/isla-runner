"""本轮网络故障恢复：有界预检、预约、attempt 重排和独立审计。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, load_config
from scheduler.native.controller import Controller
from scheduler.native import transport
from scheduler.native import worker


class ResilienceTests(unittest.TestCase):
    def setUp(self):
        output = SCHEDULER.parent / 'output'
        output.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=output)
        self.run = Path(self.tmp.name)
        self.nodes = [dict(name=n, cpus=32, weight=1, priority=p, local=False,
                           work_dir=str(self.run / n)) for n, p in [('bad',100), ('good',50)]]
        self.c = Controller(self.run, dict(nodes=self.nodes, native=dict(resilience=dict(
            preflight_attempts=3, preflight_timeout=.1, retry_backoff=.01,
            probe_interval=.02, grace_seconds=.1, rpc_timeout=.1))), self.run)

    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()

    def job(self):
        c = self.c
        # 预检测试以外，直接建立已通过预检的资源状态。
        for n in c.qos.nodes.values():
            n['online'] = True
        job = dict(job_id='a'*32, attempt_id='b'*32, manifest=dict(cores=32))
        c.jobs[job['job_id']] = job
        self.assertEqual(c.qos.reserve(job['job_id'],32), 'bad')
        c.state(job, 'RUNNING', node='bad')
        return job

    def events(self):
        return [json.loads(s) for s in (self.run/'infrastructure-events.jsonl').read_text().splitlines()]

    def test_preflight_retries_increasing_timeout_then_recovers_only_node(self):
        with patch.object(transport, 'owner', side_effect=[TimeoutError('slow'),
                dict(cpus=32, machine=__import__('os').uname().machine)]) as owner:
            _, result = self.c.preflight(self.nodes[0])
        self.assertNotIn('error', result)
        self.assertTrue(self.c.qos.nodes['bad']['online'])
        self.assertEqual(owner.call_count, 2)
        self.assertGreater(owner.call_args_list[1].kwargs['timeout'], owner.call_args_list[0].kwargs['timeout'])
        self.assertIn('preflight_retry', [e['event'] for e in self.events()])

    def test_failed_preflight_does_not_stop_healthy_node_and_recovers(self):
        self.c.qos.nodes['good']['online'] = True
        with patch.object(transport, 'owner', side_effect=TimeoutError('ssh')):
            _, report = self.c.preflight(self.nodes[0])
        self.assertIn('error', report)
        self.assertFalse(self.c.qos.nodes['bad']['online'])
        self.assertEqual(self.c.qos.reserve('other',32), 'good')
        self.assertFalse((self.run/'stop').exists())
        with patch.object(transport, 'owner', return_value=dict(cpus=32, machine=__import__('os').uname().machine)):
            self.c.preflight(self.nodes[0])
        self.assertTrue(self.c.qos.nodes['bad']['online'])

    def test_recovery_keeps_same_attempt_and_returns_one_result(self):
        job = self.job(); original = job['attempt_id']
        result = dict(return_code=0, execution_confirmed=True, attempt_id=original)
        with patch.object(transport, 'observe', side_effect=[OSError('disconnect'), dict(result=result)]):
            self.c.recover_remote(job, OSError('ssh'))
        self.assertEqual(job['attempt_id'], original)
        self.assertEqual(job['state'], 'SUCCEEDED')
        self.assertEqual(self.c.qos.nodes['bad']['reserved'], 0)
        self.assertEqual(len(list((self.run/'jobs'/job['job_id']).glob('result.json'))), 1)

    def test_grace_expiry_requeues_with_new_attempt_and_fences_late_result(self):
        job = self.job(); original = job['attempt_id']
        with patch.object(transport, 'observe', side_effect=OSError('offline')):
            self.c.recover_remote(job, OSError('ssh'))
        self.assertEqual(job['state'],'WAITING')
        self.assertNotEqual(job['attempt_id'],original)
        self.assertEqual(self.c.qos.nodes['bad']['reserved'],0)
        self.assertFalse(self.c.qos.nodes['bad']['online'])
        self.assertFalse((self.run/'jobs'/job['job_id']/'result.json').exists())
        lost = json.loads((self.run/'jobs'/job['job_id']/'attempts'/original/'state.json').read_text())
        self.assertEqual(lost['state'],'LOST')
        with patch.object(transport, 'observe', return_value=dict(result=dict(return_code=0, execution_confirmed=True))):
            self.assertTrue(self.c.reconcile_node('bad'))
        self.assertEqual(job['state'],'WAITING')
        self.assertFalse((self.run/'jobs'/job['job_id']/'result.json').exists())
        self.assertIn('attempt_requeued', [e['event'] for e in self.events()])
        self.assertEqual(self.c.db.execute('SELECT state FROM attempts WHERE attempt_id=?',(original,)).fetchone()[0], 'LOST')

    def test_late_solver_error_still_stops_batch(self):
        job = self.job()
        self.c.requeue_lost(job, 'offline')
        with patch.object(transport, 'observe', return_value=dict(result=dict(
                return_code=1,execution_confirmed=True,error_count=1,errors=['Poison']))):
            self.c.reconcile_node('bad')
        self.assertTrue((self.run/'stop').exists())
        self.assertTrue((self.run/'problem.json').exists())
        from scheduler.native.resilience import write_summary
        write_summary(self.run,1)
        self.assertEqual(json.loads((self.run/'summary.json').read_text())['solver_errors'],1)

    def test_running_attempt_all_nodes_unavailable_only_stops_after_grace(self):
        self.job()
        for node in self.c.qos.nodes.values():
            node['online'] = False
        self.c.check_availability()
        self.assertFalse((self.run/'stop').exists())
        time.sleep(.12)
        self.c.check_availability()
        self.assertTrue((self.run/'stop').exists())
        summary = json.loads((self.run/'infrastructure-summary.json').read_text())
        self.assertEqual(summary['counts']['all_nodes_unavailable'],1)

    def test_unknown_attempt_cannot_be_cleared_by_preflight(self):
        job=self.job()
        self.c.requeue_lost(job,'offline')
        with patch.object(transport,'observe',return_value=dict(unknown=True)):
            self.assertFalse(self.c.reconcile_node('bad'))
        self.assertFalse(self.c.qos.nodes['bad']['online'])

    def missing_retired(self):
        self.c.resilience['rpc_timeout'] = 3
        self.c.resilience['preflight_timeout'] = 3
        job = self.job()
        job['lease_seconds'] = self.c.resilience['grace_seconds']
        self.c.requeue_lost(job, 'launch reply lost')
        old = self.c.retired[0]
        node = self.c.qos.nodes['bad']
        base = Path(node['work_dir']) / 'native'
        base.mkdir(parents=True)
        owner = dict(session=self.c.session, generation=self.c.generation,
                     grace_seconds=1, last=time.monotonic() - 2)
        worker.save(base / 'owner-session.json', owner)
        return job, old, node, base, owner

    def test_missing_retired_attempt_allows_node_to_recover(self):
        job, old, node, base, owner = self.missing_retired()
        # 旧版留下的记录随热替换继承。新代次 owner 有效，旧代次已失效。
        old.pop('retired_generation')
        self.c.generation += 1
        self.c.claim_generation()
        worker.save(base / 'owner-session.json', dict(owner, generation=self.c.generation, last=time.monotonic()))
        with patch.object(transport, 'command', return_value=[sys.executable, '-u', '-c', transport.SOURCE]):
            self.assertFalse(self.c.reconcile_node('bad'))
            time.sleep(old['lease_seconds'])
            try:
                _, report = self.c.preflight(node)
                self.assertNotIn('error', report)
                with self.assertRaisesRegex(RuntimeError, '已退役'):
                    transport.rpc(node, dict(action='launch', session=self.c.session, job_id=old['job_id'],
                                             attempt_id=old['attempt_id'],
                                             controller_generation=self.c.generation), timeout=3)
            finally:
                transport.rpc(node, dict(action='release-owner', session=self.c.session,
                                         controller_generation=self.c.generation), timeout=3)
        self.assertTrue(node['online'])
        self.assertFalse(node['execution_paused'])
        self.assertFalse(node.get('dispatch_unreachable'))
        self.assertEqual(self.c.retired, [])
        self.assertEqual(job['state'], 'WAITING')
        directory = self.run / 'jobs' / job['job_id'] / 'attempts' / old['attempt_id']
        self.assertTrue((directory / 'cleanup.json').is_file())
        self.assertFalse((directory / 'result.json').exists())
        from scheduler.native.resilience import write_summary
        write_summary(self.run, 0)
        summary = json.loads((self.run / 'summary.json').read_text())
        self.assertEqual(summary['infrastructure']['unresolved_attempts'], [])

    def test_missing_retired_attempt_stays_isolated_with_live_lease_or_process(self):
        job, old, node, base, owner = self.missing_retired()
        with patch.object(transport, 'command', return_value=[sys.executable, '-u', '-c', transport.SOURCE]):
            worker.save(base / 'owner-session.json', dict(owner, last=time.monotonic()))
            self.assertFalse(self.c.reconcile_node('bad'))
            self.assertEqual(self.c.retired, [old])
            worker.save(base / 'owner-session.json', owner)
            tmpdir = base / 'jobs' / job['job_id'] / ('attempt-' + old['attempt_id']) / 'work' / 'tmp'
            with subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(10)'],
                                  env={'TMPDIR': str(tmpdir)}) as process:
                try:
                    self.assertFalse(self.c.reconcile_node('bad'))
                    time.sleep(old['lease_seconds'])
                    self.assertFalse(self.c.reconcile_node('bad'))
                    self.assertEqual(self.c.retired, [old])
                finally:
                    process.terminate()
            self.assertTrue(node['execution_paused'])
            self.assertTrue(self.c.reconcile_node('bad'))
            self.assertEqual(self.c.retired, [])

    def test_resource_and_solver_error_not_retried_as_infrastructure(self):
        for field in [dict(problem='RSS limit'), dict(error_count=1),
                      dict(summary={'unfinished-paths':1}), dict(summary={'smt-timeouts':1})]:
            self.assertTrue(self.c.execution_problem(dict(return_code=143,execution_confirmed=True,
                infrastructure_lost=True, **field)))

    def test_invalid_resilience_settings_rejected(self):
        config=SCHEDULER/'nodes.conf'
        for key, value in [('grace_seconds',0),('preflight_attempts',True),('rpc_timeout',float('inf'))]:
            with self.subTest(key=key), patch('scheduler.native.common.tomllib.load',return_value=dict(
                    nodes=[dict(self.nodes[0],address='localhost',ssh_user='test')],
                    native=dict(resilience={key:value}))):
                with self.assertRaises(ValueError): load_config(config)

    def test_owner_recovery_does_not_readmit_unknown_local_execution(self):
        job=self.job()
        self.c.finish(job,dict(return_code=125,local=True),release=False)
        with patch.object(transport,'owner',return_value=dict(cpus=32,machine=__import__('os').uname().machine)):
            self.c.preflight(self.nodes[0])
        self.assertFalse(self.c.qos.nodes['bad']['online'])

    def test_cancel_during_disconnect_finishes_without_requeue(self):
        job=self.job()
        (self.run/'cancel'/job['job_id']).touch()
        with patch.object(transport,'observe',side_effect=OSError('offline')):
            self.c.recover_remote(job,OSError('offline'))
        self.assertEqual(job['state'],'UNKNOWN')
        self.assertTrue((self.run/'jobs'/job['job_id']/'result.json').exists())
        self.assertFalse(any(e['event']=='attempt_requeued' for e in self.events()))

    def test_missing_remote_exit_proof_gets_grace_then_requeue_not_clause_error(self):
        job=self.job()
        with patch.object(transport,'observe',return_value=dict(result=dict(return_code=125,
                execution_confirmed=False,remote_state='unknown',infrastructure_error='missing evidence'))):
            self.c.recover_remote(job,OSError('lost evidence'))
        self.assertEqual(job['state'],'WAITING')
        self.assertFalse((self.run/'jobs'/job['job_id']/'result.json').exists())
        self.assertFalse((self.run/'stop').exists())

    def test_resource_summary_does_not_count_rss_as_solver_error(self):
        from scheduler.native.resilience import write_summary
        from scheduler.native.common import atomic_json
        atomic_json(self.run/'jobs/resource/result.json',dict(return_code=143,execution_confirmed=True,
                    cancelled=True,problem='本任务 RSS 超过 32GiB'))
        write_summary(self.run,1)
        summary=json.loads((self.run/'summary.json').read_text())
        self.assertEqual(summary['solver_errors'],0)
        self.assertEqual(summary['resource_problems'],1)
