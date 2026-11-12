"""保留普通32GiB门槛；节点可用内存和全机OOM仅作诊断。"""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, ROOT, load_config
from scheduler.native.controller import Controller
from scheduler.native.worker import LogSummary, progress


class ResourcePolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.cwd = Path(self.tmp.name)
        self.log = self.cwd / 'log'
        self.log.touch()

    def tearDown(self):
        self.tmp.cleanup()

    def report(self, summary, policy=None, rss=52, available=40, oom=0):
        with patch('scheduler.native.worker.process_rss', return_value=rss*1024**3), \
             patch('scheduler.native.worker.shutil.disk_usage', return_value=SimpleNamespace(free=100*1024**3)), \
             patch('scheduler.native.worker.memory_state', return_value=(available*1024**3, oom), create=True):
            return progress(self.cwd, 123, summary, resource_limits=policy)

    def test_default_rss_limit_is_unchanged(self):
        self.assertIn('32GiB', self.report(LogSummary(self.log))['problem'])

    def test_explicit_probe_can_exceed_32gib_with_memory_headroom(self):
        policy=dict(rss_limit_bytes=0, min_available_memory_bytes=20*1024**3, stop_on_oom=True)
        self.assertIsNone(self.report(LogSummary(self.log), policy)['problem'])

    def test_low_available_memory_and_host_oom_remain_diagnostic(self):
        policy=dict(rss_limit_bytes=0, min_available_memory_bytes=20*1024**3, stop_on_oom=True)
        self.assertIsNone(self.report(LogSummary(self.log), policy, available=19)['problem'])
        summary=LogSummary(self.log)
        self.assertIsNone(self.report(summary, policy, oom=8)['problem'])
        self.assertIsNone(self.report(summary, policy, oom=9)['problem'])

    def test_policy_is_attached_to_the_manifest_without_mutating_config(self):
        policy=dict(rss_limit_bytes=0, min_available_memory_bytes=20*1024**3, stop_on_oom=True)
        controller=Controller.__new__(Controller)
        controller.workspace=ROOT
        controller.config={'native':{'direct_resource_limits':policy}}
        argv=['python3',str(ROOT/'isla/scripts/solve_process.py'),'run','--clause','C_ADD','--',
              'timeout','10s',str(self.cwd/'isarch'),'-T','32','solve-state','--clause=C_ADD']
        manifest=controller.prepare(dict(argv=argv,cwd=str(self.cwd),direct=True))
        self.assertEqual(manifest['resource_limits'],policy)
        manifest['resource_limits']['rss_limit_bytes']=1
        self.assertEqual(policy['rss_limit_bytes'],0)

    def test_unbounded_rss_is_explicit_and_does_not_require_a_global_floor(self):
        config=self.cwd/'nodes.conf'
        config.write_text('[native]\ndirect_resource_limits={rss_limit_bytes=0}\n[[nodes]]\nname="test"\nlocal=true\naddress="localhost"\nssh_user="baiyifan"\ncpus=32\npriority=1\nweight=1\nwork_dir="'+str(self.cwd/'node')+'"\n')
        self.assertEqual(load_config(config)['native']['direct_resource_limits']['rss_limit_bytes'],0)


if __name__ == '__main__':
    unittest.main()
