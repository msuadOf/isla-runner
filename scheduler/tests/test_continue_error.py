"""只用本机替身与模拟传输验证逐项错误隔离；不启动真实 isarch。"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_direct as direct
from scheduler.native.common import SCHEDULER
from scheduler.native.controller import Controller
from scheduler.native.resilience import write_summary
from scheduler.scripts import run_remote, sched_ctl


class ContinueErrorPolicyTests(unittest.TestCase):
    def test_confirmed_task_errors_continue_only_with_flag(self):
        for fields in [dict(problem='[SYM_EXEC]: 执行错误: SMT timeout', error_count=1),
                       dict(problem='panicked at failure', error_count=1),
                       dict(problem='合并遇到 SpeculativeRejectReason::UnknownExtern'),
                       dict(summary={'unfinished-paths': 1}),
                       dict(summary={'smt-timeouts': 1}), dict(return_code=2)]:
            with self.subTest(fields=fields):
                result = dict(return_code=143, execution_confirmed=True)
                result.update(fields)
                result['outcome'] = run_remote.outcome(result)
                self.assertTrue(run_remote.stops_batch(result))
                self.assertFalse(run_remote.stops_batch(result, continue_on_error=True))

    def test_unknown_infrastructure_and_global_guards_still_stop(self):
        base = dict(return_code=143, execution_confirmed=True, error_count=1,
                    errors=['执行错误: SMT timeout'], outcome='error')
        for fields in [dict(execution_confirmed=False), dict(infrastructure_error='退出证据丢失'),
                       dict(infrastructure_lost=True), dict(remote_state='unknown'),
                       dict(problem='节点可用空间低于 10GiB'),
                       dict(problem='本实测三节点缓存与输出合计超过 150GiB'),
                       dict(problem='日志超过 30 分钟未更新'), dict(problem='未知保护'),
                       dict(return_code=130, error_count=0, errors=[], cancelled=True, outcome='interrupted')]:
            with self.subTest(fields=fields):
                self.assertTrue(run_remote.stops_batch(dict(base, **fields),
                                continue_on_error=True, continue_on_timeout=True))

    def test_wall_timeout_remains_independent(self):
        result = dict(return_code=124, execution_confirmed=True, timed_out=True, outcome='timeout')
        self.assertTrue(run_remote.stops_batch(result, continue_on_error=True))
        self.assertFalse(run_remote.stops_batch(result, continue_on_timeout=True, continue_on_error=True))

    def test_progress_error_does_not_stop_but_disk_guard_does(self):
        for enabled, problem, stop in [(False, 'panicked at failure', True),
                                      (True, 'panicked at failure', False),
                                      (True, '合并遇到 SpeculativeRejectReason::UnknownExtern', False),
                                      (True, '节点可用空间低于 10GiB', True)]:
            with self.subTest(enabled=enabled, problem=problem), tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
                c = Controller(Path(tmp), dict(nodes=[], native=dict(direct_continue_on_error=enabled)), tmp)
                try:
                    c.remote_event(dict(job_id='test'), dict(progress=dict(problem=problem)))
                    self.assertEqual((Path(tmp)/'stop').exists(), stop)
                    self.assertEqual((Path(tmp)/'problem.json').exists(), stop)
                    self.assertEqual(json.loads((Path(tmp)/'jobs/test/progress.json').read_text())['problem'], problem)
                finally:
                    c.close()

    def test_late_confirmed_error_preserves_details_and_accounting(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            run = Path(tmp)
            c = Controller(run, dict(nodes=[dict(name='node', cpus=1, weight=1, priority=1)],
                           native=dict(direct_continue_on_error=True)), run)
            try:
                old = dict(job_id='job', attempt_id='old', node='node', state='LOST')
                c.retired.append(old)
                c.state(old, 'LOST')
                result = dict(return_code=143, execution_confirmed=True, error_count=1,
                              problem='执行错误: SMT timeout', errors=['执行错误: SMT timeout'])
                with patch('scheduler.native.controller.transport.observe', return_value=dict(result=result)):
                    self.assertTrue(c.reconcile_node('node'))
                self.assertFalse((run/'stop').exists())
                saved = json.loads((run/'jobs/job/attempts/old/result.json').read_text())
                self.assertEqual(saved['errors'], result['errors'])
                write_summary(run, 0)
                self.assertEqual(json.loads((run/'summary.json').read_text())['solver_errors'], 1)
            finally:
                c.close()

    def test_hot_reload_preserves_cli_policy(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            c = Controller(Path(tmp), dict(nodes=[], native=dict(direct_continue_on_error=True)), tmp)
            try:
                c.reload_config(dict(nodes=[], native={}))
                self.assertTrue(c.config['native']['direct_continue_on_error'])
            finally:
                c.close()

    def test_start_restart_and_systemd_unit_forward_flag(self):
        for action in ('start', 'restart', '_service'):
            with self.subTest(action=action):
                args = sched_ctl.parser().parse_args([action, '--continue-on-error', '--continue-on-timeout'])
                self.assertIn('--continue-on-error', sched_ctl.runner_command(args))
                self.assertIn('--continue-on-error', sched_ctl.service_command(args))
                out = io.StringIO()
                with redirect_stdout(out): sched_ctl.print_unit(args)
                self.assertIn('--continue-on-error', out.getvalue())
        args = sched_ctl.parser().parse_args(['start'])
        self.assertNotIn('--continue-on-error', sched_ctl.runner_command(args))


class ContinueErrorQueueTests(unittest.TestCase):
    setUp = direct.DirectTests.setUp
    tearDown = direct.DirectTests.tearDown

    def batch(self, extra=(), mode='running-error'):
        program = self.program.read_text()
        if mode == 'running-error':
            # 等待运行中日志轮询发现错误，以覆盖 local.py 的提前全停分支。
            program = program.replace("if os.environ.get('DIRECT_SLEEP'):",
                "if pathlib.Path.cwd().name == 'bad':\n    print('[SYM_EXEC]: 执行错误: SMT timeout', flush=True)")
        elif mode == 'partial':
            program = program.replace("print('plain line', flush=True)",
                "if pathlib.Path.cwd().name == 'bad':\n    pathlib.Path('output/rv64_zC_ADD.json').write_text(json.dumps({'summary': {'status': 'partial', 'unfinished-paths': 1}}))")
        elif mode == 'unknown':
            program = program.replace("print('plain line', flush=True)",
                "if pathlib.Path.cwd().name == 'bad':\n    print('执行错误: SMT timeout', flush=True)\n    pathlib.Path('output/process').rmdir()")
            # 让监督器无法写退出凭据；测试替身只破坏自身目录。
            program = program.replace("pathlib.Path('output/process').rmdir()",
                "__import__('shutil').rmtree('output/process', ignore_errors=True)\n    pathlib.Path('output/process').write_text('blocked')")
        self.program.write_text(program)
        entries = []
        for name in ('bad', 'good'):
            cwd = self.base/name; cwd.mkdir()
            (cwd/'model.ir').write_text('IR'); (cwd/'isa.toml').write_text('')
            entries.append(dict(id=name, cwd=str(cwd), argv=self.argv[8:]))
        batch = self.base/'batch.json'; batch.write_text(json.dumps(entries))
        reply = subprocess.run([sys.executable, str(SCHEDULER/'scripts/run_remote.py'),
            '--config', str(self.config), '--workspace', str(self.base), '--cwd', str(self.cwd),
            '--run-dir', str(self.base/'control'), '--batch', str(batch), '--queue-depth', '1',
            '--timeout', '20s', *extra], capture_output=True, text=True, timeout=35)
        run = self.base/'control'
        rows = [json.loads(line) for line in (run/'results.jsonl').read_text().splitlines()]
        return reply, run, rows

    def test_running_solver_error_continues_queue_and_retains_details(self):
        reply, run, rows = self.batch(['--continue-on-error'])
        self.assertEqual(reply.returncode, 0, reply.stderr+reply.stdout)
        self.assertEqual([(r['id'], r['outcome']) for r in rows], [('bad', 'error'), ('good', 'finished')])
        self.assertEqual(rows[0]['error_count'], 1)
        self.assertIn('SMT timeout', rows[0]['errors'][0])
        self.assertTrue(rows[0]['execution_confirmed'])
        self.assertTrue(rows[0]['cancelled'])
        status = {r['id']: r for r in json.loads((run/'queue-status.json').read_text())}
        self.assertEqual((status['bad']['state'], status['bad']['outcome'], status['bad']['return_code']),
                         ('finished', 'error', rows[0]['return_code']))
        self.assertEqual((status['good']['state'], status['good']['outcome']), ('finished', 'success'))
        self.assertFalse((run/'problem.json').exists())
        summary = json.loads((run/'summary.json').read_text())
        self.assertEqual(summary['outcomes'], {'error': 1, 'finished': 1})
        self.assertEqual(summary['solver_errors'], 1)
        self.assertTrue(json.loads((run/'invocation.json').read_text())['continue_on_error'])

    def test_default_still_stops_queue_on_running_solver_error(self):
        reply, run, rows = self.batch()
        self.assertNotEqual(reply.returncode, 0)
        self.assertEqual([(r['id'], r['outcome']) for r in rows], [('bad', 'error')])
        status = {r['id']: r for r in json.loads((run/'queue-status.json').read_text())}
        self.assertEqual((status['bad']['state'], status['bad']['outcome']), ('finished', 'error'))
        self.assertTrue((run/'problem.json').exists())
        self.assertFalse((self.base/'good/output').exists())

    def test_unfinished_paths_are_error_and_next_job_runs(self):
        reply, run, rows = self.batch(['--continue-on-error'], mode='partial')
        self.assertEqual(reply.returncode, 0, reply.stderr+reply.stdout)
        self.assertEqual([(r['id'], r['outcome']) for r in rows], [('bad', 'error'), ('good', 'finished')])
        self.assertEqual(rows[0]['summary']['unfinished-paths'], 1)
        self.assertEqual(json.loads((run/'summary.json').read_text())['outcomes'], {'error': 1, 'finished': 1})

    def test_unconfirmed_exit_with_solver_error_still_stops_queue(self):
        reply, run, rows = self.batch(['--continue-on-error'], mode='unknown')
        self.assertNotEqual(reply.returncode, 0)
        self.assertEqual([(r['id'], r['outcome']) for r in rows], [('bad', 'unknown')])
        self.assertFalse(rows[0]['execution_confirmed'])
        state = json.loads(next((run/'jobs').glob('*/state.json')).read_text())
        self.assertEqual(state['state'], 'UNKNOWN')
        self.assertFalse((self.base/'good/output').exists())
