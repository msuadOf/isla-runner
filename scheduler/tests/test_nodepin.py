"""节点白名单只过滤候选；使用临时目录，不启动任务或访问真实节点。"""
import copy
import json
from pathlib import Path
import tempfile

from scheduler.scripts import run_remote
import unittest
from unittest.mock import patch

from scheduler.native.common import atomic_json
from scheduler.native.controller import Controller
from scheduler.native.queue import QueueState

ENTRY = dict(id='A', clause='A', argv=['isarch', '-T', '1', '--clause=A'])


class NodePinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        nodes = [dict(name=name, cpus=32, priority=priority, weight=1, local=True,
                      work_dir=str(self.run/name), address='localhost', ssh_user='test')
                 for name, priority in [('preston', 10), ('server', 100), ('local', 50)]]
        self.c = Controller(self.run, dict(nodes=nodes, native=dict(dispatch_cooldown_seconds=0)), self.run)
        self.path = self.run/'queue.json'
        self.c.queue_policy = dict(queue_file=str(self.path), templates=[ENTRY], entries={})

    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()

    def queue(self, rows):
        atomic_json(self.path, rows)
        for row in rows:
            name = row['id']
            if name not in self.c.jobs:
                self.c.jobs[name] = dict(job_id=name, attempt_id=name, state='WAITING',
                                        manifest=dict(entry_id=name, clause=name, cores=16))

    def dispatch(self):
        with patch('scheduler.native.controller.threading.Thread'):
            self.c.schedule()

    def test_invalid_nodes_reject_entire_revision(self):
        q = QueueState([ENTRY], lambda e:e, node_names={'preston', 'server', 'local'})
        for value in ([], 'preston', None, {}, [1], [True], [''], ['missing'], ['preston', 'missing']):
            with self.subTest(nodes=value), self.assertRaises(ValueError):
                q.apply([dict(ENTRY, nodes=value, priority=99, cancel=True, timeout='90m')])
            self.assertNotIn('nodes', q.pending()[0])
            self.assertEqual(q.pending()[0]['priority'], 0)
        q.apply([dict(ENTRY, nodes=['preston'], priority=9, cancel=True, timeout='90m')])
        self.assertEqual(q.entries['A']['nodes'], ['preston'])
        self.assertEqual(q.explicit_cancels(), ['A'])
        self.assertEqual(q.entries['A']['timeout'], '90m')

    def test_template_does_not_implicitly_pin_new_entry(self):
        q = QueueState([dict(ENTRY, nodes=['preston'])], lambda e:e)
        q.apply([dict(id='B', clause='B')])
        self.assertNotIn('nodes', q.pending()[0])

    def test_pin_overrides_other_node_priority_and_status_uses_actual_node(self):
        self.queue([dict(ENTRY, nodes=['preston'])])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'preston')
        rows = json.loads((self.run/'queue-status.json').read_text())
        self.assertEqual(rows[0]['node'], 'preston')
        self.c.finish(self.c.jobs['A'], dict(node='preston', return_code=0))
        rows = json.loads((self.run/'queue-status.json').read_text())
        self.assertEqual(rows[0]['result']['node'], 'preston')

    def test_whitelist_preserves_priority_and_weight_among_allowed_nodes(self):
        self.queue([dict(ENTRY, nodes=['preston', 'local'])])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'local')
        qos = self.c.qos
        qos.nodes['local']['priority'] = 10
        qos.nodes['local']['weight'] = 2
        qos.nodes['local']['cpus'] = qos.nodes['preston']['cpus'] = 128
        qos.nodes['local']['credit'] = qos.nodes['preston']['credit'] = 0
        names = [qos.reserve(str(i), 1, nodes=['local', 'preston']) for i in range(3)]
        self.assertEqual(names.count('local'), 2)
        self.assertEqual(names.count('preston'), 1)
        self.assertEqual(qos.nodes['server']['credit'], 0)

    def test_no_capacity_offline_or_resource_paused_never_spill(self):
        for blocked in (dict(external=32), dict(online=False), dict(resource_paused=True), dict(max_jobs=1)):
            with self.subTest(blocked=blocked):
                node = self.c.qos.nodes['preston']
                before = copy.deepcopy(node)
                node.update(blocked)
                if 'max_jobs' in blocked:self.c.qos.reserve('busy', 1, nodes=['preston'])
                self.queue([dict(ENTRY, nodes=['preston'])])
                self.c.dispatch_blocked_since = None
                self.dispatch()
                self.assertEqual(self.c.jobs['A']['state'], 'WAITING')
                self.assertNotIn('A', self.c.qos.leases)
                self.c.qos.release('busy')
                node.clear();node.update(before)
        self.c.dispatch_blocked_since = None
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'preston')

    def test_offline_pinned_job_waits_even_when_resilience_disabled(self):
        self.c.resilience['enabled'] = False
        self.c.qos.nodes['preston']['online'] = False
        self.queue([dict(ENTRY, nodes=['preston'])])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'WAITING')

    def test_legacy_entry_uses_original_priority(self):
        self.queue([ENTRY])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'server')

    def test_skip_blocked_head_preserves_other_jobs_and_cancellation(self):
        self.c.qos.nodes['preston']['external'] = 32
        self.queue([dict(ENTRY, nodes=['preston']), dict(ENTRY, id='B', clause='B')])
        self.dispatch()
        self.assertEqual(self.c.jobs['B']['state'], 'WAITING')
        self.c.dispatch_policy['skip_blocked_head'] = True
        self.c.dispatch_blocked_since = None
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'WAITING')
        self.assertEqual(self.c.jobs['B']['node'], 'server')
        atomic_json(self.path, [dict(ENTRY, nodes=['preston'], cancel=True)])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'CANCELLED')
        self.assertEqual(self.c.jobs['B']['state'], 'RESERVED')

    def test_reload_rejects_bad_nodes_keeps_old_queue_and_can_unpin(self):
        self.queue([dict(ENTRY, nodes=['preston'])])
        accepted = self.c.current_queue_entries()
        atomic_json(self.path, [dict(ENTRY, nodes=['absent'], priority=99)])
        self.assertEqual(self.c.current_queue_entries(), accepted)
        events = [json.loads(s) for s in (self.run/'reload-events.jsonl').read_text().splitlines()]
        self.assertEqual(events[-1]['status'], 'rejected')
        self.assertIn('nodes', events[-1]['error'])
        atomic_json(self.path, [ENTRY])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'server')

    def test_waiting_pin_changes_before_reservation_running_pin_stays(self):
        self.queue([dict(ENTRY, nodes=['preston'])])
        self.c.qos.nodes['preston']['external'] = 32
        self.dispatch()
        atomic_json(self.path, [dict(ENTRY, nodes=['local'])])
        self.c.dispatch_blocked_since = None
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'local')
        atomic_json(self.path, [dict(ENTRY, nodes=['server'])])
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['node'], 'local')

    def test_global_node_filter_intersects_pin_without_spilling(self):
        self.queue([dict(ENTRY, nodes=['preston'])])
        del self.c.qos.nodes['preston']
        self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'WAITING')

    def test_known_names_follow_config_reload_without_losing_accepted_queue(self):
        self.queue([dict(ENTRY, nodes=['preston'])])
        accepted = self.c.current_queue_entries()
        revised = copy.deepcopy(self.c.config)
        revised['nodes'] = [n for n in revised['nodes'] if n['name'] != 'preston']
        self.c.reload_config(revised)
        self.assertEqual(self.c.current_queue_entries(), accepted)
        atomic_json(self.path, [dict(ENTRY, nodes=['preston'], priority=9)])
        self.assertEqual(self.c.current_queue_entries(), accepted)
        with patch('scheduler.native.live.threading.Thread'):
            self.dispatch()
        self.assertEqual(self.c.jobs['A']['state'], 'WAITING')

    def test_driver_keeps_nodes_for_command_task_and_isarch_policy(self):
        config = self.run/'nodes.conf'
        config.write_text('[[nodes]]\nname="preston"\ncpus=32\npriority=1\nweight=1\n'
                          'local=true\naddress="localhost"\nssh_user="test"\nwork_dir="node"\n')
        supervisor = self.run/'solve_process.py'
        supervisor.touch()
        spec = self.run/'command.json'
        atomic_json(spec, dict(id='COMMAND', argv=['/bin/true'], cores=1, inputs={}, outputs=[]))
        rows = [dict(ENTRY, nodes=['preston']), dict(id='B', command_task=str(spec), nodes=['preston'])]
        batch = self.run/'batch.json'
        atomic_json(batch, rows)
        run = self.run/'driver'
        # 在启动 controller 前检查真实入口生成的策略，不产生子进程。
        with patch.object(run_remote, 'freeze_code', return_value=run/'code/scheduler'), \
             patch.object(run_remote.subprocess, 'Popen', side_effect=RuntimeError('测试停止启动')):
            with self.assertRaisesRegex(RuntimeError, '测试停止启动'):
                run_remote.main(['--config', str(config), '--workspace', str(self.run),
                                 '--cwd', str(self.run), '--run-dir', str(run), '--batch', str(batch),
                                 '--supervisor', str(supervisor)])
        policy = json.loads((run/'queue-policy.json').read_text())
        self.assertEqual({k:v['nodes'] for k,v in policy['entries'].items()},
                         dict(A=['preston'], B=['preston']))
        self.c.queue_policy = policy
        self.c.jobs['A'] = dict(job_id='A', attempt_id='A', state='WAITING', manifest=dict(entry_id='A'))
        self.c.sync_queue_job(self.c.jobs['A'])
        self.assertEqual(self.c.jobs['A']['manifest']['nodes'], ['preston'])
        self.c.jobs['B'] = dict(job_id='B', attempt_id='B', state='WAITING', manifest=dict(entry_id='B'))
        self.c.sync_queue_job(self.c.jobs['B'])
        self.assertEqual(self.c.jobs['B']['manifest']['nodes'], ['preston'])
