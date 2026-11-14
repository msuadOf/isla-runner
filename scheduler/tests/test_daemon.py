"""常驻入口只用本机替身；systemd 调用全部模拟。"""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, atomic_json, process_identity
from scheduler.scripts import append_queue as submit
from scheduler.scripts import sched_ctl as ctl


class DaemonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.base = Path(self.tmp.name)
        self.home = self.base / 'home with spaces'
        self.fake = self.base / 'fake_runner.py'
        self.fake.write_text('''import argparse,json,os,pathlib,time
p=argparse.ArgumentParser()
p.add_argument('--run-dir');p.add_argument('--queue-file')
a,rest=p.parse_known_args()
r=pathlib.Path(a.run_dir);r.mkdir()
q=pathlib.Path(a.queue_file)
def put(name,value):
 t=r/(name+'.tmp');t.write_text(json.dumps(value));t.replace(r/name)
if (q.parent/'fail').exists():
 put('ended.json',{'return_code':125});raise SystemExit(125)
put('ready.json',{'pid':os.getpid()})
put('status.json',{'nodes':[{'name':'fake','reserved':4}], 'counts':{'RUNNING':1}})
put('queue-status.json',[{'id':'x','state':'running','node':'fake'}])
while not (r/'stop').exists():
 if json.loads(q.read_text()).get('closed') and not (q.parent/'hold').exists():break
 time.sleep(.02)
put('ended.json',{'return_code':0})
''')
        self.args = ctl.parser().parse_args(['start', '--home', str(self.home), '--startup-wait', '4'])
        self.children = []

    def tearDown(self):
        # 只回收本测试记录且启动身份相符的进程。
        (self.home / 'hold').unlink(missing_ok=True)
        if (self.home / 'run').exists(): (self.home / 'run/stop').touch()
        for child in self.children:
            try: child.wait(timeout=6)
            except subprocess.TimeoutExpired:
                child.terminate(); child.wait(timeout=6)
        self.tmp.cleanup()

    def start(self, args=None):
        real = subprocess.Popen
        def track(*pos, **kw):
            child = real(*pos, **kw); self.children.append(child); return child
        with patch.object(ctl.subprocess, 'Popen', side_effect=track), redirect_stdout(io.StringIO()):
            return ctl.start(args or self.args, runner=[sys.executable, str(self.fake)])

    def stop(self, *extra):
        args = ctl.parser().parse_args(['stop', '--home', str(self.home), *extra])
        with redirect_stdout(io.StringIO()): return ctl.stop(args)

    def test_start_identity_session_duplicate_and_status(self):
        self.assertEqual(self.start(), 0)
        record = json.loads((self.home / 'daemon.pid').read_text())
        self.assertEqual(record['start'], process_identity(record['pid']))
        self.assertEqual(os.getsid(record['pid']), record['pid'])
        self.assertEqual(json.loads((self.home / 'queue.json').read_text()), {'clauses': [], 'closed': False})
        with self.assertRaisesRegex(ValueError, str(record['pid'])): self.start()
        out = io.StringIO()
        with redirect_stdout(out):
            ctl.main(['status', '--home', str(self.home), '--json'])
        status = json.loads(out.getvalue())
        self.assertTrue(status['running'])
        self.assertEqual(status['nodes'][0]['reserved'], 4)
        self.assertEqual(status['nodes'][0]['running'], 1)
        self.assertEqual(status['queue_counts'], {'running': 1})
        self.assertEqual(self.stop('--wait', '3'), 0)

    def test_graceful_reports_draining_then_exits(self):
        self.start(); (self.home / 'hold').touch()
        self.assertEqual(self.stop(), 0)
        self.assertTrue(json.loads((self.home / 'queue.json').read_text())['closed'])
        self.assertFalse((self.home / 'run/stop').exists())
        self.assertTrue(ctl.inspect(self.home)['running'])
        (self.home / 'hold').unlink()
        self.assertEqual(self.stop('--wait', '3'), 0)
        self.assertFalse(ctl.inspect(self.home)['running'])

    def test_now_does_not_close_queue(self):
        self.start(); (self.home / 'hold').touch()
        self.assertEqual(self.stop('--now', '--wait', '3'), 0)
        self.assertTrue((self.home / 'run/stop').exists())
        self.assertFalse(json.loads((self.home / 'queue.json').read_text())['closed'])
        self.assertFalse(ctl.inspect(self.home)['running'])

    def test_identity_mismatch_refuses_before_queue_or_stop_writes(self):
        self.home.mkdir()
        atomic_json(self.home / 'daemon.pid', dict(pid=os.getpid(), start='wrong', boot=ctl.boot_id(), backend='daemon'))
        with self.assertRaisesRegex(ValueError, '身份'): self.stop('--now')
        with self.assertRaisesRegex(ValueError, '身份'): self.stop()
        with self.assertRaisesRegex(ValueError, '身份'): self.start()
        self.assertFalse((self.home / 'queue.json').exists())
        self.assertFalse((self.home / 'run/stop').exists())

    def test_boot_mismatch_refused(self):
        self.home.mkdir()
        atomic_json(self.home / 'daemon.pid', dict(pid=os.getpid(), start=process_identity(os.getpid()), boot='old', backend='daemon'))
        with self.assertRaisesRegex(ValueError, '身份'): self.stop('--now')

    def test_exit_125_propagated_and_no_retry(self):
        self.home.mkdir(); (self.home / 'fail').touch()
        self.assertEqual(self.start(), 125)
        self.assertEqual(len(self.children), 1)
        self.assertEqual(ctl.inspect(self.home)['return_code'], 125)

    def test_existing_queue_preserved_and_append_home(self):
        self.home.mkdir()
        queue = dict(clauses=[dict(id='pending', argv=['unused'])], closed=False, owner='kept')
        atomic_json(self.home / 'queue.json', queue)
        self.start()
        self.assertEqual(json.loads((self.home / 'queue.json').read_text()), queue)
        batch = self.base / 'batch.json'; atomic_json(batch, [dict(id='new', argv=['unused'])])
        self.assertEqual(submit.main(['--home', str(self.home), '--batch', str(batch)]), 0)
        self.assertEqual(len(json.loads((self.home / 'queue.json').read_text())['clauses']), 2)
        self.stop('--now', '--wait', '3')

    def test_restart_waits_and_preserves_pending_archives_finished(self):
        self.start(); (self.home / 'hold').touch()
        args = ctl.parser().parse_args(['restart', '--home', str(self.home), '--wait', '.05'])
        with patch.object(ctl, 'start') as launch, redirect_stdout(io.StringIO()):
            self.assertEqual(ctl.restart(args), 1); launch.assert_not_called()
        (self.home / 'hold').unlink(); self.stop('--wait', '3')
        atomic_json(self.home / 'queue.json', dict(clauses=[dict(id='done'), dict(id='pending')], closed=True))
        (self.home / 'run/results.jsonl').write_text(json.dumps(dict(id='done', return_code=0))+'\n')
        self.assertEqual(self.start(), 0)
        self.assertEqual(json.loads((self.home / 'queue.json').read_text()), dict(clauses=[dict(id='pending')], closed=False))
        self.assertEqual(len(list((self.home / 'history').iterdir())), 1)
        self.stop('--now', '--wait', '3')

    def test_status_recent_error_and_absent_home(self):
        self.assertFalse(ctl.inspect(self.home)['running'])
        (self.home / 'run').mkdir(parents=True)
        atomic_json(self.home / 'run/problem.json', {'infrastructure_error': '测试错误'})
        out = io.StringIO()
        with redirect_stdout(out): ctl.main(['status', '--home', str(self.home)])
        self.assertIn('测试错误', out.getvalue())
        self.assertFalse((self.home / 'daemon.pid').exists())

    def test_systemd_command_and_print_unit_no_real_service(self):
        args = ctl.parser().parse_args(['start', '--home', str(self.home), '--backend', 'systemd',
            '--node', 'one', '--node', 'two', '--continue-on-timeout', '--timeout', '80m'])
        with patch.object(ctl.subprocess, 'run') as run, patch.object(ctl, 'wait_ready', return_value=0):
            run.return_value = subprocess.CompletedProcess([], 0, '', '')
            with redirect_stdout(io.StringIO()): self.assertEqual(ctl.start(args), 0)
        command = run.call_args.args[0]
        self.assertEqual(command[:2], ['systemd-run', '--user'])
        self.assertIn('--property=Restart=no', command)
        self.assertIn('--unit=' + ctl.unit_name(self.home), command)
        launch = json.loads((self.home / 'daemon.pid').read_text())['command']
        self.assertIn('--queue-depth', launch); self.assertEqual(launch[launch.index('--queue-depth')+1], '-1')
        self.assertEqual(launch.count('--node'), 2)
        self.assertIn('--continue-on-timeout', launch)
        out = io.StringIO()
        with patch.object(ctl.subprocess, 'run') as run, redirect_stdout(out):
            ctl.main(['start', '--home', str(self.base / 'unit home'), '--print-unit'])
            run.assert_not_called()
        text = out.getvalue()
        self.assertIn('Restart=no', text); self.assertIn('WantedBy=default.target', text)
        self.assertIn('_service', text); self.assertIn('unit home', text)
        self.assertFalse((self.base / 'unit home').exists())

    def test_systemd_failure_propagates(self):
        self.args.backend = 'systemd'
        with patch.object(ctl.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', '无用户服务')):
            with self.assertRaisesRegex(ValueError, '无用户服务'): self.start()

    def test_unit_active_without_matching_pid_refuses(self):
        self.home.mkdir()
        atomic_json(self.home / 'daemon.pid', dict(backend='systemd', unit=ctl.unit_name(self.home), pid=None))
        with patch.object(ctl, 'unit_status', return_value=dict(ActiveState='active', MainPID=str(os.getpid()))):
            with self.assertRaisesRegex(ValueError, '身份'): self.stop('--now')
            with self.assertRaises(ValueError): self.start()

    def test_persistent_unit_can_start_when_mainpid_is_itself(self):
        self.home.mkdir()
        atomic_json(self.home / 'daemon.pid', dict(backend='systemd', unit=ctl.unit_name(self.home), pid=None))
        with patch.object(ctl, 'unit_status', return_value=dict(ActiveState='active', MainPID=str(os.getpid()))), \
                patch.object(ctl, 'serve', return_value=0) as serve:
            self.assertEqual(ctl.start(self.args, foreground=True), 0)
            serve.assert_called_once()

    def test_unavailable_user_manager_refuses_without_writes(self):
        self.home.mkdir()
        atomic_json(self.home / 'daemon.pid', dict(backend='systemd', unit=ctl.unit_name(self.home), pid=None))
        reply = subprocess.CompletedProcess([], 1, '', '用户总线不可用')
        with patch.object(ctl.subprocess, 'run', return_value=reply):
            with self.assertRaisesRegex(ValueError, 'systemd'): self.stop('--now')
            with self.assertRaisesRegex(ValueError, 'systemd'): self.start()
        self.assertFalse((self.home / 'queue.json').exists())

    def test_orphan_runner_blocks_start_but_can_be_drained_by_identity(self):
        self.home.mkdir()
        (self.home / 'run').mkdir()
        atomic_json(self.home / 'daemon.pid', dict(pid=None, backend='daemon',
            runner=dict(pid=os.getpid(), start=process_identity(os.getpid()), boot=ctl.boot_id())))
        with self.assertRaisesRegex(ValueError, str(os.getpid())): self.start()
        self.assertEqual(self.stop('--now'), 0)
        self.assertTrue((self.home / 'run/stop').exists())

    def test_boot_and_runner_start_recorded_with_matching_identity(self):
        self.start()
        record = json.loads((self.home / 'daemon.pid').read_text())
        self.assertEqual(record['boot'], ctl.boot_id())
        self.assertEqual(record['runner']['start'], process_identity(record['runner']['pid']))
        self.stop('--now', '--wait', '3')


if __name__ == '__main__': unittest.main()
