"""使用临时目录和假节点验证会话派发；不会连接真实服务器。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, atomic_json
from scheduler.native.controller import Controller
from scheduler.native.queue import append_queue
from scheduler.scripts import sched_ctl
import test_live_process as live

SESSION_CONFIG = """\
[sessions.t1]
nodes = ["local"]
[sessions.t2]
nodes = ["server", "preston"]
"""
ENTRY = dict(id='A', clause='A', argv=['isarch', '-T', '16', '--clause=A'])


class SessionDispatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        self.sessions = self.run / 'sessions.toml'
        nodes = [dict(name=name, cpus=32, priority=priority, weight=1, local=True,
                      work_dir=str(self.run / name), address='localhost', ssh_user='test')
                 for name, priority in [('preston', 10), ('server', 100), ('local', 50)]]
        self.c = Controller(self.run, dict(nodes=nodes, native=dict(dispatch_cooldown_seconds=0)),
                            self.run, sessions_path=self.sessions)
        self.addCleanup(self.c.close)
        self.sessions.write_text(SESSION_CONFIG)
        self.path = self.run / 'queue.json'
        self.c.queue_policy = dict(queue_file=str(self.path), templates=[ENTRY], entries={})

    def queue(self, *rows):
        atomic_json(self.path, rows)
        for row in rows:
            name = row['id']
            if name not in self.c.jobs:
                self.c.jobs[name] = dict(job_id=name, attempt_id=name, state='WAITING',
                                         manifest=dict(entry_id=name, clause=row['clause'], cores=16))

    def dispatch(self):
        with patch('scheduler.native.controller.threading.Thread'):
            self.c.schedule()

    def status(self):
        return {row['id']: row for row in json.loads((self.run / 'queue-status.json').read_text())}

    def test_t1_runs_on_local_and_status_records_identity(self):
        self.queue(dict(ENTRY, session='t1'))
        self.dispatch()
        job = self.c.jobs['A']
        self.assertEqual(job['node'], 'local')
        self.assertEqual(self.status()['A']['session'], 't1')
        self.queue(dict(ENTRY, session='t2'))
        self.c.finish(job, dict(return_code=0))
        self.assertEqual(self.status()['A']['result']['session'], 't1')
        self.assertEqual(self.status()['A']['result']['node'], 'local')

    def test_t2_prefers_server_and_falls_back_to_preston(self):
        self.queue(dict(ENTRY, session='t2'))
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'server')
        self.c.qos.nodes['server']['external'] = 32
        self.queue(dict(ENTRY, session='t2'), dict(ENTRY, id='B', session='t2'))
        self.dispatch()
        self.assertEqual(self.c.jobs['B']['node'], 'preston')

    def test_disjoint_whitelists_finish_with_config_error(self):
        self.queue(dict(ENTRY, session='t1', nodes=['server']))
        self.dispatch()
        row = self.status()['A']
        self.assertEqual((row['state'], row['outcome'], row['node']), ('finished', 'error', None))
        self.assertIn('交集', row['result']['config_error'])
        self.assertNotIn('A', self.c.qos.leases)

    def test_blocked_head_and_retry_delay_are_session_local(self):
        self.c.qos.nodes['server']['external'] = 32
        a = dict(ENTRY, session='t2', nodes=['server'])
        b = dict(ENTRY, id='B', session='t2', nodes=['preston'])
        self.queue(a, b, dict(ENTRY, id='C', session='t1'))
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'WAITING')
        self.assertEqual(self.c.jobs['B']['state'], 'WAITING')
        self.assertEqual(self.c.jobs['C']['node'], 'local')
        self.queue(a, b, dict(ENTRY, id='C', session='t1'), dict(ENTRY, id='D', session='t1'))
        self.dispatch()
        self.assertEqual(self.c.jobs['D']['node'], 'local')

    def test_hot_reload_keeps_last_accepted_nodes_on_parse_and_validation_error(self):
        self.queue()
        self.dispatch()
        for invalid in ('[sessions.t1', '[sessions.t1]\nnodes = ["missing"]\n'):
            self.sessions.write_text(invalid)
            self.dispatch()
        events = [json.loads(line) for line in (self.run / 'reload-events.jsonl').read_text().splitlines()]
        rejected = [e['error'] for e in events if e['status'] == 'rejected']
        self.assertEqual(len(rejected), 2)
        self.assertIn('missing', rejected[-1])
        self.queue(dict(ENTRY, session='t1'))
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'local')
        self.sessions.write_text(SESSION_CONFIG.replace('["local"]', '["preston"]'))
        self.queue(dict(ENTRY, session='t1'), dict(ENTRY, id='B', session='t1'))
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'local')
        self.assertEqual(self.c.jobs['B']['node'], 'preston')

    def test_old_entry_uses_default(self):
        self.queue(ENTRY)
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'server')
        self.assertEqual(self.status()['A']['session'], 'default')

    def test_global_node_filter_does_not_make_a_valid_session_a_config_error(self):
        del self.c.qos.nodes['server']
        del self.c.qos.nodes['preston']
        self.queue(dict(ENTRY, session='t2'))
        self.dispatch()
        self.assertEqual(self.status()['A']['state'], 'queued')

    def test_reject_unknown_node_without_a_previous_accepted_config(self):
        self.sessions.write_text('[sessions.t1]\nnodes = ["missing"]\n')
        self.queue(dict(ENTRY, session='t1'))
        self.dispatch()
        self.assertIsNone(self.status()['A']['node'])
        self.assertIn('missing', (self.run / 'reload-events.jsonl').read_text())


class SessionSubmissionTests(unittest.TestCase):
    def test_append_api_and_status_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            queue = home / 'queue.json'
            append_queue(queue, [ENTRY], session='t1')
            self.assertEqual(json.loads(queue.read_text())[0]['session'], 't1')
            with self.assertRaisesRegex(ValueError, 'missing'):
                append_queue(queue, [dict(ENTRY, id='B', session='missing')])
            self.assertEqual(len(json.loads(queue.read_text())), 1)
            run = home / 'run'
            run.mkdir()
            atomic_json(run / 'queue-status.json', [
                dict(ENTRY, state='queued', session='t1'),
                dict(ENTRY, id='B', state='running', session='t2'),
                dict(ENTRY, id='C', state='finished'),
            ])
            self.assertEqual(sched_ctl.inspect(home, session='t1')['queue_counts'], {'queued': 1})
            self.assertEqual(sched_ctl.inspect(home, session='default')['queue_counts'], {'finished': 1})


class SessionProcessTests(unittest.TestCase):
    setUp = live.LiveProcessTests.setUp
    tearDown = live.LiveProcessTests.tearDown
    configure = live.LiveProcessTests.configure
    command = live.LiveProcessTests.command
    launch = live.LiveProcessTests.launch
    wait_for = live.LiveProcessTests.wait_for
    states = live.LiveProcessTests.states
    events = live.LiveProcessTests.events
    finish = live.LiveProcessTests.finish

    def test_cli_submission_result_and_config_error_with_one_controller(self):
        sessions = self.config.with_name('sessions.toml')
        sessions.write_text('[sessions.t1]\nnodes = ["one"]\n')
        process, log = self.launch([], watch_queue=True)
        queue = self.base / 'batch.json'
        additions = self.base / 'new.json'
        valid = dict(id='B', argv=self.command('B'), cwd=str(self.cwd))
        atomic_json(additions, [valid])
        submit = [sys.executable, str(SCHEDULER / 'scripts/append_queue.py'), '--queue-file', str(queue),
                  '--config', str(self.config), '--batch', str(additions), '--session']
        try:
            self.wait_for(lambda: (self.run / 'ready.json').exists())
            rejected = subprocess.run([*submit, 'missing'], capture_output=True, text=True, timeout=10)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn('missing', rejected.stderr)
            accepted = subprocess.run([*submit, 't1'], capture_output=True, text=True, timeout=10)
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            # 模拟绕过提交助手手工写入队列；controller 仍应结束非法项。
            atomic_json(queue, dict(clauses=[dict(valid, session='t1'),
                                             dict(valid, id='C', session='missing')], closed=True))
            process.wait(timeout=20)
            self.assertEqual(process.returncode, 0, (self.base / 'cli.log').read_text())
            rows = [json.loads(line) for line in (self.run / 'results.jsonl').read_text().splitlines()]
            results = {row['id']: row for row in rows}
            self.assertEqual((results['B']['session'], results['B']['node'], results['B']['outcome']),
                             ('t1', 'one', 'finished'))
            self.assertEqual((results['C']['session'], results['C']['node'], results['C']['outcome']),
                             ('missing', None, 'config-error'))
            self.assertEqual(json.loads((self.run / 'summary.json').read_text())['solver_errors'], 0)
        finally:
            self.finish(process, log)
