"""节点任务数上限与已有核数准入并用，热更不取消在途预约。"""
import json
from pathlib import Path
import tempfile
import unittest

from scheduler.native.common import SCHEDULER, load_config
from scheduler.native.controller import Controller
from scheduler.native.qos import QoS


class MaxJobsTests(unittest.TestCase):
    def test_reserved_job_counts_toward_limit_and_release_restores_admission(self):
        qos = QoS([dict(name='node', cpus=128, priority=1, weight=1, max_jobs=1)])
        self.assertEqual(qos.reserve('reserved-not-started', 16), 'node')
        self.assertIsNone(qos.reserve('another', 1))
        self.assertEqual(len(qos.leases), 1)
        qos.release('reserved-not-started')
        self.assertEqual(qos.reserve('after-release', 1), 'node')

    def test_missing_or_zero_is_unlimited_and_invalid_values_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            config = Path(directory) / 'nodes.conf'
            text = ('[[nodes]]\nname="node"\nlocal=true\naddress="localhost"\n'
                    'ssh_user="test"\ncpus=128\npriority=1\nweight=1\n'
                    f'work_dir="{directory}/node"\n')
            for field in ('', 'max_jobs=0\n'):
                config.write_text(text + field)
                qos = QoS(load_config(config)['nodes'])
                for index in range(8):
                    self.assertEqual(qos.reserve(str(index), 1), 'node')
            for value in ('-1', '1.5', 'true', '"2"'):
                with self.subTest(value=value):
                    config.write_text(text + 'max_jobs=' + value + '\n')
                    with self.assertRaisesRegex(ValueError, 'max_jobs'):
                        load_config(config)

    def test_hot_reload_raises_lowers_and_rejects_invalid_revision_atomically(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            run = Path(directory)
            config = run / 'nodes.conf'
            def write(limit, priority=1):
                config.write_text('[native]\ndispatch_cooldown_seconds=0\n[[nodes]]\nname="node"\nlocal=true\naddress="localhost"\n'
                                  'ssh_user="test"\ncpus=128\nweight=1\n'
                                  f'work_dir="{run}/node"\npriority={priority}\nmax_jobs={limit}\n')
            write(1)
            controller = Controller(run, load_config(config), run, config_path=config)
            try:
                qos = controller.qos
                self.assertEqual(qos.reserve('running', 16), 'node')
                self.assertIsNone(qos.reserve('blocked', 1))
                write(2); controller.poll_reload()
                self.assertEqual(qos.reserve('newly-allowed', 16), 'node')
                write(1); controller.poll_reload()
                self.assertEqual(len(qos.leases), 2)
                self.assertIsNone(qos.reserve('over-lowered-limit', 1))
                qos.release('running')
                self.assertIsNone(qos.reserve('at-lowered-limit', 1))
                for bad in ('-1', '1.5'):
                    write(bad, priority=99); controller.poll_reload()
                    self.assertEqual(qos.nodes['node']['max_jobs'], 1)
                    self.assertEqual(qos.nodes['node']['priority'], 1)
                self.assertIn('newly-allowed', qos.leases)
                self.assertFalse((run / 'stop').exists())
                events = [json.loads(line) for line in (run / 'reload-events.jsonl').read_text().splitlines()]
                self.assertEqual(sum(e['status'] == 'rejected' for e in events), 2)
                qos.release('newly-allowed')
                self.assertEqual(qos.reserve('after-natural-completion', 16), 'node')
            finally:
                controller.close()
