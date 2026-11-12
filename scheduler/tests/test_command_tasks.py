"""显式通用命令复用原生调度、冻结输入、退出证据与按需取数。"""
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import uuid

from scheduler.native.common import ROOT, SCHEDULER
from scheduler.native.controller import Controller
from scheduler.native import transport
from scheduler.native.commands import prepare_task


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
