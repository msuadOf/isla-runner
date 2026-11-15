"""入口摘要：基础设施计数独立于 clause 错误，异常退出码可核实。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest

import test_direct as direct
from scheduler.native.common import SCHEDULER


class ResilienceCLITests(unittest.TestCase):
    setUp=direct.DirectTests.setUp
    tearDown=direct.DirectTests.tearDown
    invoke=direct.DirectTests.invoke

    def test_all_nodes_offline_waits_past_grace_until_explicit_stop(self):
        self.config.write_text(self.config.read_text().replace('local=true','local=false').replace(
            'backend="ssh"', 'backend="ssh"\n[native.resilience]\ngrace_seconds=0.3\npreflight_attempts=1\npreflight_timeout=0.1\nprobe_interval=0.05\nrpc_timeout=0.1'))
        bindir=self.base/'bin';bindir.mkdir()
        ssh=bindir/'ssh';ssh.write_text('#!/bin/sh\nexit 255\n');ssh.chmod(0o755)
        env=dict(os.environ,PATH=str(bindir)+':'+os.environ['PATH'])
        argv=[sys.executable,str(SCHEDULER/'scripts/run_remote.py'),'--config',str(self.config),
              '--workspace',str(self.base),'--cwd',str(self.cwd),'--run-dir',str(self.base/'control'),
              '--','/bin/isarch','-A','model.ir','-C','isa.toml','-T','1','solve-state','--clause=TEST']
        run=self.base/'control'
        child=subprocess.Popen(argv,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline=time.monotonic()+8
            events=run/'infrastructure-events.jsonl'
            while time.monotonic()<deadline:
                if events.exists() and 'dispatch_waiting' in events.read_text() and list((run/'requests').glob('*.json')):
                    break
                self.assertIsNone(child.poll())
                time.sleep(.03)
            else:
                self.fail('未观察到全节点不可达时的排队等待')
            time.sleep(.5)  # 超过配置的0.3秒宽限；没有在途 attempt，不应退出。
            self.assertIsNone(child.poll())
            self.assertFalse((run/'stop').exists())
            self.assertFalse((run/'problem.json').exists())
            states=[json.loads(p.read_text()) for p in (run/'jobs').glob('*/state.json')]
            self.assertTrue(states)
            self.assertTrue(all(job['state']=='WAITING' for job in states),states)
        finally:
            if child.poll() is None:
                child.terminate()
            stdout,stderr=child.communicate(timeout=10)
        self.assertEqual(child.returncode,143,stderr)
        self.assertEqual(json.loads((run/'ended.json').read_text())['return_code'],143)
        summary=json.loads((run/'summary.json').read_text())
        self.assertEqual(summary['solver_errors'],0)
        self.assertNotIn('all_nodes_unavailable',summary['infrastructure']['counts'])
        self.assertGreater(summary['infrastructure']['counts']['node_unreachable_skipped'],0)

    def test_success_summary_keeps_clause_outcome_and_zero_infrastructure_errors(self):
        result=self.invoke()
        self.assertEqual(result.returncode,0,result.stderr)
        run=self.base/'control'
        summary=json.loads((run/'summary.json').read_text())
        self.assertEqual(summary['outcomes']['finished'],1)
        self.assertEqual(summary['solver_errors'],0)
        self.assertIn('infrastructure',summary)

    def test_legacy_preflight_failure_ended_is_not_zero(self):
        self.config.write_text(self.config.read_text().replace('backend="ssh"',
            'backend="ssh"\n[native.resilience]\nenabled=false').replace('local=true','local=false'))
        bindir=self.base/'bin';bindir.mkdir()
        ssh=bindir/'ssh';ssh.write_text('#!/bin/sh\nexit 255\n');ssh.chmod(0o755)
        env=dict(os.environ,PATH=str(bindir)+':'+os.environ['PATH'])
        argv=[sys.executable,str(SCHEDULER/'scripts/run_remote.py'),'--config',str(self.config),
              '--workspace',str(self.base),'--cwd',str(self.cwd),'--run-dir',str(self.base/'control'),
              '--',*self.argv[8:]]
        result=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,125)
        self.assertEqual(json.loads((self.base/'control/ended.json').read_text())['return_code'],125)
