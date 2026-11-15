"""分派失败只影响节点；在途失联仍由原恢复路径处理。"""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native import transport
from scheduler.native.controller import Controller


class SkipUnreachableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        self.nodes = [dict(name=name, cpus=32, weight=1, priority=priority,
                           local=False, work_dir=str(self.run / name))
                      for name, priority in [('first', 100), ('second', 50)]]
        self.c = Controller(self.run, dict(nodes=self.nodes, native=dict(
            dispatch_cooldown_seconds=0, poll_interval_seconds=.01,
            resilience=dict(preflight_attempts=1, probe_interval=.01,
                            grace_seconds=.1))), self.run)

    def tearDown(self):
        with patch.object(transport, 'rpc'):
            self.c.close()
        self.tmp.cleanup()

    def job(self):
        job = dict(job_id='job', attempt_id='attempt', manifest=dict(cores=32))
        self.c.jobs['job'] = job
        self.c.state(job, 'WAITING')
        return job

    def events(self):
        return [json.loads(line) for line in
                (self.run / 'infrastructure-events.jsonl').read_text().splitlines()]

    def test_failed_preflight_skips_node_and_dispatches_to_other(self):
        job = self.job()
        with patch.object(transport, 'owner', side_effect=OSError('connection refused')):
            self.c.preflight(self.nodes[0])
        with patch.object(self.c, 'perform') as perform:
            self.c.schedule()
            for thread in self.c.threads:
                thread.join()
        self.assertEqual(job['node'], 'second')
        perform.assert_called_once_with(job)
        skipped = [e for e in self.events() if e['event'] == 'node_unreachable_skipped']
        self.assertEqual(skipped[0]['node'], 'first')
        self.assertIn('connection refused', skipped[0]['error'])
        self.assertIn('timestamp', skipped[0])
        with patch.object(transport, 'owner', return_value=dict(cpus=32, machine=os.uname().machine)):
            self.c.preflight(self.nodes[0])
        self.assertTrue(self.c.qos.nodes['first']['online'])

    def test_all_unreachable_waits_beyond_grace_without_finishing_job(self):
        job = self.job()
        with patch.object(transport, 'owner', side_effect=OSError('offline')):
            for node in self.nodes:
                self.c.preflight(node)
        with patch('scheduler.native.controller.time.monotonic', return_value=10):
            self.c.check_availability()
        with patch('scheduler.native.controller.time.monotonic', return_value=100):
            self.c.check_availability()
            self.c.schedule()
        self.assertEqual(job['state'], 'WAITING')
        self.assertFalse((self.run / 'stop').exists())
        self.assertFalse((self.run / 'problem.json').exists())
        self.assertFalse((self.run / 'jobs/job/result.json').exists())
        waiting = [e for e in self.events() if e['event'] == 'dispatch_waiting']
        self.assertEqual(len(waiting), 1)
        self.assertIn('等待', waiting[0]['reason'])

    def test_staging_failure_requeues_and_uses_healthy_node(self):
        job = self.job()
        self.assertEqual(self.c.qos.reserve('job', 32), 'first')
        self.c.state(job, 'RESERVED', node='first')
        with patch.object(self.c, 'prepare_remote', return_value=dict(generation='gen', entries={})), \
                patch.object(transport, 'stage', side_effect=OSError('ssh closed')):
            self.c.perform(job)
        self.assertEqual(job['state'], 'WAITING')
        self.assertEqual(self.c.qos.nodes['first']['reserved'], 0)
        self.assertIn('node_unreachable_skipped', [e['event'] for e in self.events()])
        with patch.object(self.c, 'perform'):
            self.c.schedule()
            for thread in self.c.threads:
                thread.join()
        self.assertEqual(job['node'], 'second')

    def test_lost_launch_reply_recovers_original_attempt(self):
        job = self.job()
        self.c.qos.reserve('job', 32)
        self.c.state(job, 'RESERVED', node='first')
        original = job['attempt_id']
        with patch.object(self.c, 'prepare_remote', return_value=dict(generation='gen', entries={})), \
                patch.object(self.c, 'freeze_job_policy'), \
                patch.object(transport, 'stage', return_value=dict(transferred_bytes=0)), \
                patch.object(transport, 'execute_resilient', side_effect=OSError('launch reply lost')), \
                patch.object(transport, 'observe', return_value=dict(result=dict(
                    return_code=0, execution_confirmed=True))) as observe:
            self.c.perform(job)
        self.assertEqual(job['state'], 'SUCCEEDED')
        self.assertEqual(job['attempt_id'], original)
        self.assertEqual(observe.call_args.args[2], original)
        self.assertNotIn('node_unreachable_skipped', [e['event'] for e in self.events()])
