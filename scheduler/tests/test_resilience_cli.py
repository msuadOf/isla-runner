"""入口摘要：基础设施计数独立于 clause 错误，异常退出码可核实。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import test_direct as direct
from scheduler.native.common import SCHEDULER


class ResilienceCLITests(unittest.TestCase):
    setUp=direct.DirectTests.setUp
    tearDown=direct.DirectTests.tearDown
    invoke=direct.DirectTests.invoke

    def test_all_nodes_offline_fails_after_grace_with_infrastructure_summary(self):
        self.config.write_text(self.config.read_text().replace('local=true','local=false').replace(
            'backend="ssh"', 'backend="ssh"\n[native.resilience]\ngrace_seconds=0.3\npreflight_attempts=1\npreflight_timeout=0.1\nprobe_interval=0.05\nrpc_timeout=0.1'))
        bindir=self.base/'bin';bindir.mkdir()
        ssh=bindir/'ssh';ssh.write_text('#!/bin/sh\nexit 255\n');ssh.chmod(0o755)
        env=dict(os.environ,PATH=str(bindir)+':'+os.environ['PATH'])
        argv=[sys.executable,str(SCHEDULER/'scripts/run_remote.py'),'--config',str(self.config),
              '--workspace',str(self.base),'--cwd',str(self.cwd),'--run-dir',str(self.base/'control'),
              '--','/bin/isarch','-A','model.ir','-C','isa.toml','-T','1','solve-state','--clause=TEST']
        result=subprocess.run(argv,env=env,capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,125,result.stderr)
        run=self.base/'control'
        self.assertEqual(json.loads((run/'ended.json').read_text())['return_code'],125)
        summary=json.loads((run/'summary.json').read_text())
        self.assertEqual(summary['solver_errors'],0)
        self.assertEqual(summary['infrastructure']['counts']['all_nodes_unavailable'],1)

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
