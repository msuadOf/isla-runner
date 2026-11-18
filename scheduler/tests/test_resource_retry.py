"""资源查询慢只暂停该节点；已有任务、健康节点及真实磁盘保护独立运行。"""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, load_config
from scheduler.native.controller import Controller
from scheduler.native import transport

GIB = 1024**3
REPORT = dict(free_bytes=100*GIB, cache_bytes=GIB)


class ResourceRetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.run = Path(self.tmp.name)
        self.nodes = [dict(name='preston', cpus=32, weight=1, priority=100),
                      dict(name='healthy', cpus=48, weight=1, priority=50)]
        self.controller = Controller(self.run, dict(nodes=self.nodes,
            native=dict(direct_storage_guard=True)), self.run)

    def tearDown(self):
        self.controller.close()
        self.tmp.cleanup()

    def probe(self, name, value=REPORT):
        with patch.object(transport, 'usage', return_value=value):
            return self.controller.probe_resources(name)

    def test_first_report_is_required_and_timeout_pauses_only_new_reservations(self):
        c = self.controller
        self.assertIsNone(c.qos.reserve('before-report', 32))
        self.probe('preston'); self.probe('healthy')
        self.assertEqual(c.qos.reserve('active', 32), 'preston')
        with patch.object(transport, 'usage', side_effect=TimeoutError('du慢')):
            self.assertEqual(c.probe_resources('preston'), 5)
        self.assertTrue(c.qos.nodes['preston']['resource_paused'])
        self.assertTrue(c.qos.nodes['preston']['online'])
        self.assertEqual(c.qos.nodes['preston']['reserved'], 32)
        self.assertIn('active', c.qos.leases)
        self.assertEqual(c.qos.reserve('spill', 32), 'healthy')
        self.assertFalse((self.run/'stop').exists())
        self.assertFalse((self.run/'problem.json').exists())
        self.probe('preston')
        self.assertFalse(c.qos.nodes['preston']['resource_paused'])
        self.assertEqual(c.resource_checks['preston']['failures'], 0)

    def test_bounded_backoff_warns_after_five_failures_without_cancelling(self):
        c = self.controller
        with patch.object(transport, 'usage', side_effect=OSError('ssh慢')):
            for index, delay in enumerate([5, 10, 20, 40, 60, 60], 1):
                self.assertEqual(c.probe_resources('preston'), delay)
                self.assertEqual(c.resource_checks['preston']['failures'], index)
                if index < 5:
                    self.assertFalse((self.run/'resource-warnings.json').exists())
        self.assertIn('preston', json.loads((self.run/'resource-warnings.json').read_text())['nodes'])
        self.assertFalse((self.run/'stop').exists())
        self.probe('preston')
        self.assertNotIn('preston', json.loads((self.run/'resource-warnings.json').read_text())['nodes'])
        # 资源恢复不能解除执行身份不明造成的隔离。
        c.qos.nodes['preston']['online'] = False
        self.probe('preston')
        self.assertFalse(c.qos.nodes['preston']['online'])

    def test_a_slow_node_does_not_delay_healthy_nodes_first_report(self):
        c = self.controller
        entered = threading.Event(); release = threading.Event(); healthy = threading.Event()
        def usage(node, paths):
            if node['name'] == 'preston':
                entered.set(); release.wait(3)
            else:
                healthy.set()
            return dict(REPORT)
        thread = threading.Thread(target=c.check_resources)
        with patch.object(transport, 'usage', side_effect=usage):
            thread.start()
            try:
                self.assertTrue(entered.wait(2))
                self.assertTrue(healthy.wait(2), '健康节点不应等待慢节点')
            finally:
                c.stopping = True; c.resource_stop.set(); release.set(); thread.join(3)
        self.assertFalse(thread.is_alive())

    def test_a_complete_report_below_the_floor_still_stops_everything(self):
        self.probe('preston', dict(free_bytes=9*GIB, cache_bytes=0))
        self.assertTrue((self.run/'stop').exists())
        self.assertIn('10', json.loads((self.run/'problem.json').read_text())['problem'])

    def test_warning_mode_keeps_both_thresholds_and_resource_query_failures(self):
        c = self.controller
        c.config['native']['storage_threshold_action'] = 'warn'
        for report, threshold in [(dict(free_bytes=9*GIB, cache_bytes=0), '10GiB'),
                                  (dict(free_bytes=100*GIB, cache_bytes=151*GIB), '150GiB')]:
            self.probe('preston', report)
            status = json.loads((self.run/'storage.json').read_text())
            self.assertIn(threshold, status['warning'])
            self.assertIsNone(status['problem'])
            self.assertFalse(c.qos.nodes['preston']['resource_paused'])
            self.assertFalse((self.run/'stop').exists())
            self.assertFalse((self.run/'problem.json').exists())
        with patch.object(transport, 'usage', side_effect=OSError('Input/output error')):
            self.assertEqual(c.probe_resources('preston'), 5)
        self.assertTrue(c.qos.nodes['preston']['resource_paused'])
        self.assertIn('Input/output error', c.resource_checks['preston']['last_error'])
        self.probe('preston')
        self.assertIsNone(json.loads((self.run/'storage.json').read_text())['warning'])

    def test_storage_mode_is_frozen_for_local_and_remote_workers(self):
        c = self.controller
        c.config['native']['storage_threshold_action'] = 'warn'
        job = dict(manifest={}, node='preston')
        remote = {}
        c.freeze_job_policy(job, remote)
        self.assertEqual(job['manifest']['storage_threshold_action'], 'warn')
        self.assertEqual(remote['storage_threshold_action'], 'warn')

    def test_invalid_storage_action_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'storage_threshold_action'):
            load_config(text='nodes=[]\n[native]\nstorage_threshold_action="ignore"\n', allow_empty=True)
