"""通用 isarch 入口：真实进程、只回传摘要、缓存目录与持续快照。"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scheduler.native.common import ROOT, SCHEDULER
from scheduler.native.inputs import sniff
from scheduler.native.worker import LogSummary, output_summary, direct_result


class DirectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.base = Path(self.tmp.name)
        self.cwd = self.base / 'run space'
        self.cwd.mkdir()
        (self.cwd / 'model.ir').write_text('IR')
        (self.cwd / 'isa.toml').write_text('')
        self.program = self.base / 'isarch'
        self.program.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys, time
print('[MERGE_STATS_SNAPSHOT] {"attempts": 1}', flush=True)
print('[FORK_STATS_SNAPSHOT] {"forks": 3}', flush=True)
print('[ARM_UNSUPPORTED_SNAPSHOT] {}', flush=True)
cache = pathlib.Path(sys.argv[sys.argv.index('--path-cache-write') + 1])
assert not cache.exists(), '缓存输出目录必须由 isarch 新建'
cache.mkdir(parents=True)
pathlib.Path('output').mkdir(exist_ok=True)
pathlib.Path('output/rv64_zC_ADD.json').write_text(json.dumps({'summary': {'status': 'finished', 'errors': 0, 'unfinished-paths': 0}, 'gen': [{}, {}]}))
print('plain line', flush=True)
if os.environ.get('DIRECT_SLEEP'):
    time.sleep(30)
sys.exit(int(os.environ.get('DIRECT_EXIT', '0')))
''')
        self.program.chmod(0o755)
        self.argv = ['python3', str(ROOT / 'isla/scripts/solve_process.py'), 'run', '--clause', 'C_ADD',
                     '--', 'timeout', '10s', str(self.program), '-A', 'model.ir', '-C', 'isa.toml',
                     '-T', '32', '--path-cache-write', 'cache/C_ADD', '--path-cache-format', 'both',
                     'solve-state', '--clause=C_ADD']
        self.config = self.base / 'nodes.conf'
        # 原入口兼容测试沿用旧时序；默认派发时序由独立测试覆盖。
        self.config.write_text(f'''[native]
dispatch_cooldown_seconds=0
poll_interval_seconds=0.05
backend="ssh"
[[nodes]]
name="test"
local=true
address="localhost"
ssh_user="baiyifan"
cpus=128
priority=100
weight=1
work_dir="{self.base / 'node'}"
''')

    def tearDown(self):
        self.tmp.cleanup()

    def test_direct_supervisor_and_path_cache_roles(self):
        manifest = sniff(self.argv, self.cwd, self.base, direct=True)
        self.assertIn('cache/C_ADD', manifest['outputs'])
        self.assertNotIn('cache/C_ADD', manifest['output_directories'])
        self.assertFalse(any('cache/C_ADD' in f for f in manifest['files']))
        self.assertEqual(manifest['cores'], 32)
        with self.assertRaises((ValueError, FileNotFoundError)):
            sniff(self.argv, self.cwd, self.base)
        with self.assertRaises(ValueError):
            sniff(self.argv + ['--path-cache-write=/unsafe'], self.cwd, self.base, direct=True)

    def test_incremental_summary_retains_latest_snapshot_and_earlier_errors(self):
        log = self.base / 'log'
        log.write_text('[MERGE_STATS_SNAPSHOT] {"attempts": 1}\npanicked early\n' + 'line\n' * 20000)
        summary = LogSummary(log)
        summary.update()
        with log.open('a') as stream:
            stream.write('[MERGE_STATS_SNAPSHOT] {"attempts": 2}\n[FORK_STATS_SNAPSHOT] {"forks": 4}\n')
        summary.update()
        self.assertEqual(summary.result()['snapshots']['MERGE_STATS_SNAPSHOT']['attempts'], 2)
        self.assertEqual(summary.result()['errors'], ['panicked early'])
        self.assertEqual(summary.result()['error_count'], 1)

    def test_panic_message_is_in_result_json(self):
        log = self.base / 'panic.log'
        payload = '[PATH_LIMIT_PANIC] reason=unknown function=example pc=1 purpose=branch_feasibility'
        log.write_text("thread 'worker' panicked at executor.rs:200:1:\n" + payload + '\n')
        row = json.loads(json.dumps(direct_result(self.cwd, 'C_ADD', LogSummary(log))))
        self.assertIn(payload, row['errors'])

    def test_summary_reads_only_header_of_large_output(self):
        output = self.cwd / 'output'; output.mkdir()
        path = output / 'rv64_zC_ADD.json'
        with path.open('w') as stream:
            stream.write('{"summary": {"status":"finished","unfinished-paths":0}, "gen": [')
            stream.write(' ' * 2000000)
        self.assertEqual(output_summary(self.cwd, 'C_ADD')['status'], 'finished')

    def test_sample_report_is_returned_and_failure_cannot_be_finished(self):
        from scheduler.scripts.run_remote import outcome
        output = self.cwd/'output'; output.mkdir()
        (output/'check.json').write_text(json.dumps(dict(completed=True, sample_total=2,
            unaccepted_sample_ids=[1], inconsistent=[])))
        log=self.base/'log';log.write_text('')
        result=direct_result(self.cwd, 'C_ADD', LogSummary(log), ['--check-samples-report', 'output/check.json'])
        self.assertEqual(result['sample_report']['unaccepted_sample_ids'], [1])
        result.update(return_code=0,execution_confirmed=True,summary={'status':'finished'})
        self.assertEqual(outcome(result),'sample-error')

    def invoke(self, extra=(), timeout='10s'):
        argv = [sys.executable, str(SCHEDULER / 'scripts/run_remote.py'), '--config', str(self.config),
                '--workspace', str(self.base), '--cwd', str(self.cwd), '--timeout', timeout,
                '--run-dir', str(self.base / 'control'), *extra, '--', *self.argv[8:]]
        return subprocess.run(argv, capture_output=True, text=True, timeout=35)

    def test_cli_local_returns_exit_summary_and_does_not_fetch(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        rows = [json.loads(line) for line in (self.base / 'control/results.jsonl').read_text().splitlines()]
        self.assertEqual(rows[0]['summary']['status'], 'finished')
        self.assertEqual(rows[0]['snapshots']['FORK_STATS_SNAPSHOT']['forks'], 3)
        self.assertTrue(rows[0]['execution_confirmed'])
        self.assertFalse(rows[0]['timed_out'])
        self.assertFalse((self.base / 'control/retrieved').exists())
        self.assertTrue((self.cwd / 'output/rv64_zC_ADD.json').exists())
        self.assertEqual(list((self.base / 'node').glob('**/objects')), [])

    def test_cli_timeout_is_124_and_not_finished(self):
        self.program.write_text(self.program.read_text().replace("if os.environ.get('DIRECT_SLEEP'):", 'if True:'))
        result = self.invoke(timeout='0.3s')
        self.assertEqual(result.returncode, 124, result.stdout + result.stderr)
        rows = [json.loads(line) for line in (self.base / 'control/results.jsonl').read_text().splitlines()]
        self.assertTrue(rows[0]['timed_out'])
        self.assertEqual(rows[0]['outcome'], 'timeout')

    def test_entry_timeout_overrides_cli_default_and_is_reported_in_snapshot(self):
        self.program.write_text(self.program.read_text().replace("if os.environ.get('DIRECT_SLEEP'):", 'if True:'))
        batch=self.base/'batch.json'
        batch.write_text(json.dumps([dict(id='short',cwd=str(self.cwd),argv=self.argv[8:],timeout='0.3s')]))
        result=subprocess.run([sys.executable,str(SCHEDULER/'scripts/run_remote.py'),
            '--config',str(self.config),'--workspace',str(self.base),'--cwd',str(self.cwd),
            '--run-dir',str(self.base/'control'),'--batch',str(batch),'--timeout','60s'],
            capture_output=True,text=True,timeout=35)
        self.assertEqual(result.returncode,124,result.stdout+result.stderr)
        request=json.loads(next((self.base/'control/requests').glob('*.json')).read_text())
        command=request['argv']
        self.assertEqual(command[command.index('--kill-after=30s')+1],'0.3s')
        row=json.loads((self.base/'control/queue-status.json').read_text())[0]
        self.assertEqual((row['id'],row['state'],row['result']['return_code']),('short','finished',124))
        self.assertEqual((row['outcome'],row['return_code']),('timeout',124))
        self.assertTrue(row['result']['execution_confirmed'])

    def test_batch_timeout_and_major_rejections_do_not_prevent_the_next_job(self):
        program = self.program.read_text().replace(
            "print('[MERGE_STATS_SNAPSHOT] {\"attempts\": 1}', flush=True)",
            "print('[MERGE_STATS_SNAPSHOT] {\"failures\": 100, \"failure_reasons\": {\"SpeculativeRejectReason::IncompatibleState\": 80}}', flush=True)")
        program = program.replace("if os.environ.get('DIRECT_SLEEP'):", "if pathlib.Path.cwd().name == 'slow':")
        self.program.write_text(program)
        entries = []
        for name in ['slow', 'fast']:
            cwd = self.base / name
            cwd.mkdir()
            (cwd / 'model.ir').write_text('IR')
            (cwd / 'isa.toml').write_text('')
            entries.append(dict(id=name, cwd=str(cwd), argv=self.argv[8:]))
        batch = self.base / 'batch.json'
        batch.write_text(json.dumps(entries))
        result = subprocess.run([sys.executable, str(SCHEDULER / 'scripts/run_remote.py'),
            '--config', str(self.config), '--workspace', str(self.base), '--cwd', str(self.cwd),
            '--run-dir', str(self.base / 'control'), '--batch', str(batch), '--queue-depth', '1',
            '--timeout', '0.8s', '--continue-on-timeout'], capture_output=True, text=True, timeout=35)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        rows = [json.loads(line) for line in (self.base / 'control/results.jsonl').read_text().splitlines()]
        self.assertEqual([(row['id'], row['outcome']) for row in rows], [('slow', 'timeout'), ('fast', 'finished')])
        self.assertFalse((self.base / 'control/problem.json').exists())

    def test_real_worker_direct_cache_and_no_artifact_fetch(self):
        from scheduler.native.controller import Controller
        from scheduler.native import transport
        import uuid
        run = self.base / 'controller'; run.mkdir()
        controller = Controller(run, {'nodes': []}, self.base)
        try:
            description = controller.prepare(dict(argv=self.argv, cwd=str(self.cwd), direct=True,
                                                  environment={'ISLA_STATS': '1'}))
            manifest = controller.prepare_remote(description)
            node = dict(local=True, work_dir=str(self.base / 'worker'), name='worker')
            transport.stage(node, controller.workspace_id, manifest['generation'], manifest['entries'])
            result = transport.execute(node, dict(job_id=uuid.uuid4().hex, attempt_id=uuid.uuid4().hex,
                workspace=controller.workspace_id, generation=manifest['generation'], manifest=manifest,
                node='worker', lease_seconds=10), lambda: False, lambda event: None)
            self.assertEqual(result['return_code'], 0, result)
            self.assertEqual(result['summary']['status'], 'finished')
            self.assertEqual(result['snapshots']['FORK_STATS_SNAPSHOT']['forks'], 3)
            self.assertTrue(result['execution_confirmed'])
            self.assertFalse((self.cwd / 'output').exists())
        finally:
            controller.db.close()

    def test_remote_manifest_does_not_package_configured_toolchain(self):
        from scheduler.native.controller import Controller
        (self.cwd/'isa.toml').write_text('[[toolchain]]\nname="default"\nassembler="missing-as"\n')
        run=self.base/'controller';run.mkdir()
        controller=Controller(run,{'nodes':[]},self.base)
        try:
            manifest=controller.prepare_remote(controller.prepare(dict(argv=self.argv,cwd=str(self.cwd),
                direct=True,environment={})))
            self.assertNotIn('tools',manifest)
            self.assertFalse(any(key.startswith('_tools/') for key in manifest['entries']))
        finally:
            controller.db.close()

    def test_declared_thread_mismatch_rejected_before_dispatch(self):
        result = self.invoke(['--threads', '64'])
        self.assertEqual(result.returncode, 125)
        self.assertFalse((self.base / 'control/results.jsonl').exists())

class ResourceTests(unittest.TestCase):
    def test_cancelled_waiting_job_has_confirmed_no_execution(self):
        from scheduler.native.controller import Controller
        from scheduler.scripts.run_remote import outcome
        import uuid
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as directory:
            base=Path(directory)
            controller=Controller(base,{'nodes':[]},base)
            try:
                job={'job_id':uuid.uuid4().hex}
                controller.finish(job,dict(return_code=130,cancelled=True))
                result=json.loads((base/'jobs'/job['job_id']/'result.json').read_text())
                self.assertTrue(result['execution_confirmed'])
                self.assertEqual(outcome(result),'interrupted')
            finally:
                controller.db.close()

    def test_cluster_cache_limit_and_per_node_disk_floor(self):
        from scheduler.native.controller import resource_problem
        gib = 1024**3
        self.assertIsNone(resource_problem({'a': {'free_bytes': 10*gib, 'cache_bytes': 75*gib},
                                            'b': {'free_bytes': 90*gib, 'cache_bytes': 75*gib}}))
        self.assertIn('150', resource_problem({'a': {'free_bytes': 90*gib, 'cache_bytes': 151*gib}}))
        self.assertIn('10', resource_problem({'a': {'free_bytes': 9*gib, 'cache_bytes': 0}}))

    def test_prune_cache_preserves_referenced_inputs_and_rejects_active_owner(self):
        from scheduler.native import transport
        from scheduler.native.cache import Cache
        import uuid
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            base = Path(directory)
            node = dict(local=True, work_dir=str(base/'node'))
            source = base/'source'; source.write_text('keep')
            cache = Cache(base/'frozen'); keep = cache.freeze(source)
            source.write_text('unused'); unused = cache.freeze(source)
            transport.stage(node, 'ws', 'used', {'keep': keep})
            transport.stage(node, 'ws', 'unused', {'unused': unused})
            native = base/'node/native'
            attempt = native/'jobs'/uuid.uuid4().hex/'attempt-test'; attempt.mkdir(parents=True)
            (attempt/'task.json').write_text(json.dumps(dict(workspace='ws',generation='used',
                                                            manifest={'entries': {'keep': keep}})))
            (attempt/'result.json').write_text('{"execution_confirmed":true}')
            child = transport.start(node, {'action': 'prune-cache'})
            try:
                result = transport.response(child); child.stdin.close(); child.wait()
            finally:
                transport.close(child)
            self.assertGreater(result['freed_bytes'], 0)
            self.assertTrue((native/'cache/ws/objects'/keep['digest']).exists())
            self.assertFalse((native/'cache/ws/objects'/unused['digest']).exists())
            owner = transport.start(node, {'action': 'owner'})
            try:
                transport.response(owner)
                child = transport.start(node, {'action': 'prune-cache'})
                try:
                    with self.assertRaises(RuntimeError):
                        transport.response(child)
                finally:
                    transport.close(child)
            finally:
                owner.stdin.close(); owner.wait(timeout=5); transport.close(owner)
