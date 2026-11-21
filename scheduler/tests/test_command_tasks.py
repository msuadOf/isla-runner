"""显式通用命令复用原生调度、冻结输入、退出证据与按需取数。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import uuid
from unittest.mock import patch

from scheduler.native.common import ROOT, SCHEDULER
from scheduler.native.controller import Controller
from scheduler.native import transport
from scheduler.native.commands import describe_task, prepare_task
from scheduler.scripts.run_remote import outcome, stops_batch


def test_panic_exit_is_error_even_with_partial_summary():
    for code in (101, 134, -6):
        assert outcome(dict(return_code=code, execution_confirmed=True,
                            summary={'status': 'partial', 'unfinished-paths': 1})) == 'error'


def test_solver_timeout_drop_exit_is_error_even_with_partial_summary():
    assert outcome(dict(return_code=66, execution_confirmed=True,
                        summary={'status': 'partial', 'unfinished-paths': 1})) == 'error'


class CommandTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.base = Path(self.tmp.name)
        self.cwd = self.base / '工作目录 space'
        self.cwd.mkdir()
        self.source = self.cwd / 'input.txt'
        self.source.write_text('完整输入\n')
        self.spec = self.cwd / 'task.json'
        self.task = dict(id='COMMAND', cores=4,
                        argv=['/bin/sh', '-c', 'cat input.txt; printf "%s" "$VALUE" > result.txt'],
                        inputs={'input.txt': str(self.source)}, environment={'VALUE': '正常结果'},
                        links={}, outputs=['result.txt'])
        self.spec.write_text(json.dumps(self.task))
        self.config = self.base / 'nodes.conf'
        self.config.write_text(f'''[native]
backend="ssh"
[[nodes]]
name="test"
local=true
address="localhost"
ssh_user="test"
cpus=8
external_cores=2
priority=100
weight=1
work_dir={json.dumps(str(self.base/'node'))}
''')

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self, timeout='5s'):
        return subprocess.run([sys.executable, str(SCHEDULER/'scripts/run_remote.py'),
            '--config', str(self.config), '--workspace', str(self.base), '--cwd', str(self.cwd),
            '--supervisor', str(ROOT/'isla/scripts/solve_process.py'), '--run-dir', str(self.base/'control'),
            '--timeout', timeout, '--threads', '4', '--command-task', str(self.spec)],
            capture_output=True, text=True, timeout=35)

    def test_local_arbitrary_command_has_confirmed_exit_environment_and_artifacts(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr+result.stdout)
        row = json.loads((self.base/'control/results.jsonl').read_text())
        self.assertEqual(row['outcome'], 'finished')
        self.assertTrue(row['execution_confirmed'])
        self.assertNotIn('systemd-run',row['effective_argv'])
        self.assertEqual((self.cwd/'result.txt').read_text(), '正常结果')
        self.assertIn('完整输入', Path(row['client_log']).read_text())
        self.assertFalse((self.base/'node/native/cache').exists())
        nodes = json.loads((self.base/'control/status.json').read_text())['nodes']
        self.assertEqual(nodes[0]['reserved'], 0)
        self.assertEqual(nodes[0]['external'], 2)

    def test_explicit_input_roles_reject_escape_and_collisions(self):
        bad = dict(self.task, inputs={'../escape': str(self.source)})
        self.spec.write_text(json.dumps(bad))
        with self.assertRaises(ValueError):
            prepare_task(self.spec, self.cwd, '5s', ROOT/'isla/scripts/solve_process.py', 4)
        self.spec.write_text(json.dumps(dict(self.task, outputs=['input.txt'])))
        with self.assertRaises(ValueError):
            prepare_task(self.spec, self.cwd, '5s', ROOT/'isla/scripts/solve_process.py', 4)
        self.spec.write_text(json.dumps(self.task))
        with self.assertRaises(ValueError):
            prepare_task(self.spec, self.cwd, '5s', ROOT/'isla/scripts/solve_process.py', 8)
        command,task=prepare_task(self.spec,self.cwd,'5s',ROOT/'isla/scripts/solve_process.py',4)
        command[6]='custom-timeout'
        with self.assertRaisesRegex(ValueError,'command_task'):
            describe_task(command,self.cwd,task)

    def test_generic_timeout_preserves_supervisor_evidence(self):
        self.task['argv']=['/bin/sleep','30']
        self.spec.write_text(json.dumps(self.task))
        result=self.invoke('0.3s')
        self.assertEqual(result.returncode,124,result.stderr+result.stdout)
        row=json.loads((self.base/'control/results.jsonl').read_text())
        self.assertTrue(row['execution_confirmed'])
        self.assertTrue(row['timed_out'])
        self.assertEqual(row['outcome'],'timeout')

    def test_fast_generic_error_is_scanned_before_finished(self):
        self.task['argv']=['/bin/sh','-c','echo "error: late failure"']
        self.spec.write_text(json.dumps(self.task))
        result=self.invoke()
        self.assertEqual(result.returncode,1,result.stderr+result.stdout)
        row=json.loads((self.base/'control/results.jsonl').read_text())
        self.assertGreater(row['error_count'],0)
        self.assertEqual(row['outcome'],'error')

    def scope_double(self, mode='success'):
        """只替代 systemd 命令，监督器和 command_task 仍在本机真实执行。"""
        bindir=self.base/'bin';bindir.mkdir(exist_ok=True)
        marker=self.base/'scope-argv.json'
        scope=bindir/'systemd-run'
        scope.write_text(f'''#!{sys.executable}
import json, os, sys
from pathlib import Path
Path({str(marker)!r}).write_text(json.dumps(sys.argv[1:]))
unit=next(arg.split('=',1)[1] for arg in sys.argv if arg.startswith('--unit='))
if {mode!r} == 'oom' and json.loads(Path(sys.argv[-1]).read_text())['id'] == 'COMMAND':
    Path({str(self.base)!r},unit+'.result').write_text('oom-kill')
    sys.exit(137)
if {mode!r} == 'failure':
    print('scope startup failed', file=sys.stderr)
    sys.exit(125)
argv=sys.argv[sys.argv.index('--')+1:]
os.execvp(argv[0],argv)
''')
        ctl=bindir/'systemctl'
        ctl.write_text(f'''#!{sys.executable}
import sys
from pathlib import Path
unit=next(arg for arg in sys.argv if arg.endswith('.scope'))
result=Path({str(self.base)!r},unit+'.result')
print('Result=' + (result.read_text() if result.exists() else 'success'))
''')
        scope.chmod(0o755);ctl.chmod(0o755)
        return marker,dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ['PATH'])

    def test_local_command_scope_preserves_environment_and_supervisor_evidence(self):
        marker,environment=self.scope_double()
        with self.config.open('a') as stream:
            stream.write('memory_guard="systemd-run"\nrss_limit_bytes=34359738368\n')
        with patch.dict(os.environ,environment,clear=True):result=self.invoke()
        self.assertEqual(result.returncode,0,result.stderr+result.stdout)
        row=json.loads((self.base/'control/results.jsonl').read_text())
        self.assertEqual(row['outcome'],'finished')
        self.assertTrue(row['execution_confirmed'])
        self.assertEqual((self.cwd/'result.txt').read_text(),'正常结果')
        args=json.loads(marker.read_text())
        self.assertIn('MemoryMax=34359738368',args)
        self.assertIn('MemorySwapMax=0',args)
        self.assertEqual(Path(args[-2]).name,'commands.py')
        self.assertEqual(row['effective_argv'].index('systemd-run'),10)

    def test_scope_start_failure_never_runs_unprotected_payload(self):
        marker,environment=self.scope_double('failure')
        with self.config.open('a') as stream:
            stream.write('memory_guard="systemd-run"\nrss_limit_bytes=34359738368\n')
        with patch.dict(os.environ,environment,clear=True):result=self.invoke()
        self.assertEqual(result.returncode,125,result.stderr+result.stdout)
        self.assertTrue(marker.exists())
        self.assertFalse((self.cwd/'result.txt').exists())
        row=json.loads((self.base/'control/results.jsonl').read_text())
        self.assertTrue(row['execution_confirmed'])
        self.assertEqual(row['outcome'],'error')

    def test_scope_oom_isolated_and_next_queued_command_finishes(self):
        marker,environment=self.scope_double('oom')
        with self.config.open('a') as stream:
            stream.write('memory_guard="systemd-run"\nrss_limit_bytes=34359738368\n')
        # 首项模拟 scope OOM，次项由同一替身正常 exec，验证真实队列接续。
        next_spec=self.cwd/'next.json'
        next_spec.write_text(json.dumps(dict(self.task,id='NEXT')))
        batch=self.base/'batch.json'
        batch.write_text(json.dumps([dict(id='oom',command_task=str(self.spec),cwd=str(self.cwd)),
                                     dict(id='next',command_task=str(next_spec),cwd=str(self.cwd))]))
        with patch.dict(os.environ,environment,clear=True):
            result=subprocess.run([sys.executable,str(SCHEDULER/'scripts/run_remote.py'),
                '--config',str(self.config),'--workspace',str(self.base),'--cwd',str(self.cwd),
                '--supervisor',str(ROOT/'isla/scripts/solve_process.py'),'--run-dir',str(self.base/'control'),
                '--batch',str(batch),'--queue-depth','1','--timeout','5s'],
                capture_output=True,text=True,timeout=35)
        self.assertEqual(result.returncode,0,result.stderr+result.stdout)
        rows=[json.loads(line) for line in (self.base/'control/results.jsonl').read_text().splitlines()]
        self.assertEqual([r['outcome'] for r in rows],['rss_resource_terminated','finished'])
        self.assertTrue(all(r['execution_confirmed'] for r in rows))
        self.assertTrue(rows[0]['memory_guard']['oom_killed'])
        self.assertFalse((self.base/'control/problem.json').exists())
        nodes=json.loads((self.base/'control/status.json').read_text())['nodes']
        self.assertEqual(nodes[0]['reserved'],0)
        self.assertTrue(nodes[0]['online'])

    def test_remote_worker_command_scope_and_oom_use_same_guard(self):
        for mode in ('success','oom'):
            with self.subTest(mode=mode):
                marker,environment=self.scope_double(mode)
                command,task=prepare_task(self.spec,self.cwd,'5s',ROOT/'isla/scripts/solve_process.py',4)
                control=self.base/('control-'+mode);control.mkdir()
                c=Controller(control,{'nodes':[]},self.base)
                try:
                    manifest=c.prepare_remote(c.prepare(dict(argv=command,cwd=str(self.cwd),command_task=task)))
                    manifest.update(memory_guard='systemd-run',resource_limits={'rss_limit_bytes':34359738368})
                    node=dict(local=True,work_dir=str(self.base/'node'),name='test')
                    transport.stage(node,c.workspace_id,manifest['generation'],manifest['entries'])
                    with patch.dict(os.environ,environment,clear=True):
                        result=transport.execute(node,dict(job_id=uuid.uuid4().hex,attempt_id=uuid.uuid4().hex,
                            workspace=c.workspace_id,generation=manifest['generation'],manifest=manifest,
                            node='test',lease_seconds=20),lambda:False,lambda event:None)
                    self.assertTrue(result['execution_confirmed'],result)
                    self.assertTrue(marker.exists())
                    self.assertEqual(result['effective_argv'].index('systemd-run'),10)
                    self.assertEqual(result['memory_guard']['oom_killed'],mode=='oom')
                    if mode=='oom':
                        self.assertEqual(outcome(result),'rss_resource_terminated')
                        self.assertFalse(stops_batch(result))
                    else:
                        self.assertEqual(result['return_code'],0,result)
                        args=json.loads(marker.read_text())
                        self.assertIn('MemoryMax=34359738368',args)
                finally:c.close()

    def test_remote_worker_stages_inputs_and_fetches_complete_retained_output(self):
        command, task = prepare_task(self.spec,self.cwd,'5s',ROOT/'isla/scripts/solve_process.py',4)
        control=self.base/'control';control.mkdir()
        controller=Controller(control,{'nodes':[]},self.base)
        try:
            description=controller.prepare(dict(argv=command,cwd=str(self.cwd),direct=True,command_task=task))
            manifest=controller.prepare_remote(description)
            self.assertEqual(manifest['cores'],4)
            self.assertIsNone(manifest['loader'])
            node=dict(local=True,work_dir=str(self.base/'node'),name='test')
            transport.stage(node,controller.workspace_id,manifest['generation'],manifest['entries'])
            job_id=uuid.uuid4().hex
            result=transport.execute(node,dict(job_id=job_id,attempt_id=uuid.uuid4().hex,
                workspace=controller.workspace_id,generation=manifest['generation'],manifest=manifest,
                node='test',lease_seconds=20),lambda:False,lambda event:None)
            self.assertEqual(result['return_code'],0,result)
            self.assertTrue(result['execution_confirmed'])
            self.assertFalse((self.cwd/'result.txt').exists())
            archive=self.base/'retrieved.tar.gz'
            subprocess.run([sys.executable,str(SCHEDULER/'scripts/manage_data.py'),'--config',str(self.config),
                '--node','test','--job-id',job_id,'--destination',str(archive),'fetch'],check=True,capture_output=True)
            with tarfile.open(archive) as saved:
                artifact=next(name for name in saved.getnames() if name.endswith('/result.txt'))
                self.assertEqual(saved.extractfile(artifact).read().decode(),'正常结果')
                log=next(name for name in saved.getnames() if name.endswith('/work/stdout.log'))
                self.assertIn('完整输入',saved.extractfile(log).read().decode())
            self.assertTrue((self.base/'node/native/jobs'/job_id).is_dir(),'取数后保留节点产物')
        finally:
            controller.db.close()
