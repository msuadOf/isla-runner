"""阶段 4 只使用独立 output 目录；生命周期管理进程由测试负责关闭。"""
from contextlib import closing
import json
import os
from pathlib import Path
import tempfile
import unittest

from scheduler.native.common import SCHEDULER, atomic_json


class DurableRecordTests(unittest.TestCase):
    def setUp(self):
        (SCHEDULER.parent/'output').mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=SCHEDULER.parent/'output')
        self.base=Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_stale_generation_cannot_renew_cancel_or_release(self):
        from scheduler.native.worker import observe, release_owner
        base=self.base/'native';attempt=base/'jobs/job/attempt-attempt'
        attempt.mkdir(parents=True)
        atomic_json(base/'owner-session.json',dict(session='session',generation=2,last=1,grace_seconds=30))
        atomic_json(attempt/'accepted.json',dict(session='session'))
        atomic_json(attempt/'control.json',dict(last=1,cancel=False))
        before=(attempt/'control.json').read_bytes()
        with self.assertRaisesRegex(RuntimeError,'代次'):
            observe(base,dict(job_id='job',attempt_id='attempt',session='session',controller_generation=1,cancel=True))
        self.assertEqual((attempt/'control.json').read_bytes(),before)
        with self.assertRaisesRegex(RuntimeError,'代次'):
            release_owner(base,dict(session='session',controller_generation=1))
        self.assertEqual(json.loads((base/'owner-session.json').read_text())['last'],1)

    def test_handover_observation_cannot_renew_an_expired_attempt(self):
        from unittest.mock import patch
        from scheduler.native.worker import observe

        base = self.base / 'native'
        attempt = base / 'jobs/job/attempt-attempt'
        attempt.mkdir(parents=True)
        atomic_json(attempt / 'accepted.json', dict(session='session', lease_seconds=8))
        control = dict(last=90, cancel=False)
        for generation, require_lease in ((2, False), (0, True)):
            with self.subTest(generation=generation):
                atomic_json(base / 'owner-session.json',
                            dict(session='session', generation=generation, last=100, grace_seconds=30))
                atomic_json(attempt / 'control.json', control)
                with patch('scheduler.native.worker.time.monotonic', return_value=100):
                    reply = observe(base, dict(job_id='job', attempt_id='attempt', session='session',
                                              controller_generation=generation, require_lease=require_lease, cancel=True))
                self.assertTrue(reply['lease_expired'])
                self.assertEqual(json.loads((attempt / 'control.json').read_text()), control)

    def test_handover_does_not_revive_an_expired_owner(self):
        import fcntl
        from unittest.mock import patch
        from scheduler.native.worker import resilient_owner

        base = self.base / 'native'
        base.mkdir()
        session = dict(session='session', generation=0, last=70, grace_seconds=10)
        atomic_json(base / 'owner-session.json', session)
        with (base / 'owner.lock').open('a') as lock, \
             patch('scheduler.native.worker.time.monotonic', return_value=100), \
             patch('scheduler.native.worker.emit'):
            fcntl.flock(lock, fcntl.LOCK_EX)
            with self.assertRaisesRegex(RuntimeError, 'owner 租约'):
                resilient_owner(base, dict(session='session', controller_generation=1,
                                           grace_seconds=10, require_existing=True))
        self.assertEqual(json.loads((base / 'owner-session.json').read_text()), session)

    def test_check_can_require_durable_readiness_and_reject_stale_controller(self):
        from contextlib import redirect_stdout
        import io
        import sqlite3
        from scheduler.native.common import process_identity
        from scheduler.native.handover import PROTOCOL
        from scheduler.scripts.check_handover import main

        process = dict(pid=os.getpid(), start=process_identity(os.getpid()))
        atomic_json(self.base / 'run-identity.json', dict(protocol=PROTOCOL, run_id='run'))
        atomic_json(self.base / 'ready.json', dict(process, generation=1, run_id='run', protocol=PROTOCOL))
        atomic_json(self.base / 'driver.json', dict(process, generation=2))
        atomic_json(self.base / 'driver-ready.json', dict(process, generation=2))
        atomic_json(self.base / 'guardian.json', process)
        with closing(sqlite3.connect(self.base / 'state.sqlite')) as db:
            db.execute('CREATE TABLE jobs(record TEXT)')
        arguments = ['--run', str(self.base), '--require-durable']
        atomic_json(self.base / 'controller-generation.json', dict(process, generation=2))
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(arguments), 1)
        self.assertFalse(json.loads(output.getvalue())['durable_ready'])
        atomic_json(self.base / 'controller-generation.json', dict(process, generation=1))
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(arguments), 0)
        self.assertTrue(json.loads(output.getvalue())['durable_ready'])

    def test_child_exit_is_not_inferred_before_guardian_reaps(self):
        from unittest.mock import Mock
        from scheduler.native.durable import GuardianProcess
        record=dict(pid=99999999,start='old',return_code=None)
        client=Mock();client.call.side_effect=[record,dict(record,return_code=75)]
        process=GuardianProcess(client,'controller',record)
        self.assertIsNone(process.poll())
        self.assertEqual(process.poll(),75)

    def test_driver_journal_recovers_client_before_queue_ack(self):
        from scheduler.native.durable import restore_queue
        from scheduler.native.queue import QueueState
        queue=QueueState([dict(id='entry',argv=['isarch','--clause','TEST'])],lambda entry:None)
        clients={'entry':dict(entry=dict(id='entry',clause='TEST'),pid=123,start='identity')}
        restore_queue(queue,clients,set())
        self.assertFalse(queue.pending())
        self.assertEqual(queue.active['entry']['clause'],'TEST')
        restore_queue(queue,clients,{'entry'})
        self.assertIn('entry',queue.done)
        self.assertFalse(queue.active)

    def test_export_can_rebuild_after_driver_database_commit(self):
        from scheduler.native.handover import export_driver_result,rebuild_driver_results
        import sqlite3
        export_driver_result(self.base,'job',dict(id='entry',return_code=0))
        (self.base/'results.jsonl').unlink()
        rebuild_driver_results(self.base)
        self.assertEqual(len((self.base/'results.jsonl').read_text().splitlines()),1)
        export_driver_result(self.base,'job',dict(id='entry',return_code=99))
        self.assertEqual(json.loads((self.base/'results.jsonl').read_text())['return_code'],0)


    def test_database_export_can_be_rebuilt_without_reappending(self):
        import sqlite3
        from scheduler.native.handover import rebuild_driver_results
        with closing(sqlite3.connect(self.base/'state.sqlite')) as db, db:
            db.execute('CREATE TABLE driver_results(job_id TEXT PRIMARY KEY,record TEXT)')
            db.execute('INSERT INTO driver_results VALUES(?,?)',('job',json.dumps(dict(id='entry',return_code=0))))
        rebuild_driver_results(self.base);rebuild_driver_results(self.base)
        self.assertEqual(len((self.base/'results.jsonl').read_text().splitlines()),1)

    def test_abandoned_driver_lease_cleans_guardian_owned_sleep(self):
        import subprocess
        import time
        from scheduler.native.durable import GuardianClient
        from scheduler.native.common import process_identity
        from scheduler.native.handover import read,alive
        client=GuardianClient.ensure(self.base,grace=1)
        driver=subprocess.Popen(['/bin/sleep','.3'])
        try:
            client.generation=client.call('claim',pid=driver.pid,start=process_identity(driver.pid))['generation']
            child=client.spawn('client:lease',['/bin/sleep','12'],self.base,dict(os.environ),self.base/'sleep.log',
                entry=dict(id='lease',clause='SLEEP'))
            driver.wait(timeout=3)
            guardian=read(self.base/'guardian.json')
            deadline=time.monotonic()+8
            while alive(guardian) and time.monotonic()<deadline:time.sleep(.05)
            self.assertFalse(alive(guardian))
            self.assertIsNone(process_identity(child.pid))
        finally:
            if driver.poll() is None:driver.kill();driver.wait()
            if alive(read(self.base/'guardian.json')):client.close()
            if client.guardian_child:client.guardian_child.wait(timeout=2)


# 只复用隔离建档与清理，不重复阶段 1–3 的 case。
import sys
sys.path.insert(0,str(SCHEDULER/'tests'))
import test_handover as handover_tests


class DurableProcessTests(handover_tests.HandoverProcessTests):
    test_local_handover_keeps_proxy_supervisor_and_owner_and_accepts_next=None
    test_bad_candidate_is_rejected_without_stopping_old_controller=None

    def setUp(self):
        import subprocess
        import shlex
        from unittest.mock import patch
        original=subprocess.Popen
        def launch(argv,*args,**kwargs):
            if isinstance(argv,list) and any('run_remote.py' in str(word) for word in argv):
                argv=[*argv,'--durable']
                argv[argv.index('--timeout')+1]='120s'
                task=json.loads(self.task.read_text())
                task['argv'][2]=task['argv'][2].replace('sleep 5',
                    'while [ ! -f '+shlex.quote(str(self.base/'release'))+' ]; do sleep .05; done')
                self.task.write_text(json.dumps(task))
                self.config.write_text(self.config.read_text().replace('grace_seconds=8','grace_seconds=30').replace('rpc_timeout=0.5','rpc_timeout=2'))
            return original(argv,*args,**kwargs)
        with patch.object(subprocess,'Popen',side_effect=launch):super().setUp()

    def tearDown(self):
        from scheduler.native.handover import read,alive
        from scheduler.native.durable import GuardianClient
        if alive(read(self.run/'guardian.json')):
            (self.run/'stop').touch()
            try:
                client=GuardianClient(self.run);client.generation=read(self.run/'driver.json')['generation']
                client.close()
            finally:
                if self.driver.poll() is None:self.driver.wait(timeout=45)
        super().tearDown()

    def resume(self):
        import subprocess
        self.driver=subprocess.Popen([sys.executable,str(SCHEDULER/'scripts/run_remote.py'),'--resume-run',str(self.run)],
            stdout=self.log,stderr=self.log)
        from scheduler.native.handover import read
        return self.wait_for(lambda:read(self.run/'driver.json',{}).get('pid')==self.driver.pid)

    def test_driver_crash_keeps_local_execution_and_owner_then_recovers(self):
        import signal
        from scheduler.native.handover import read
        job=self.running();owner=read(self.run/'driver-owners.json')['lab_local']
        running=read(self.run/'jobs'/job['job_id']/'local-running.json')
        os.kill(self.driver.pid,signal.SIGKILL);self.driver.wait()
        self.resume()
        self.assertEqual(read(self.run/'driver-owners.json')['lab_local'],owner)
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'local-running.json'),running)
        (self.base/'release').touch()
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)

    def test_controller_crash_recovers_original_local_proxy(self):
        from scheduler.native.handover import read
        from scheduler.native.durable import GuardianClient
        job=self.running();before=read(self.run/'ready.json')
        running=read(self.run/'jobs'/job['job_id']/'local-running.json')
        client=GuardianClient(self.run);client.generation=read(self.run/'driver.json')['generation']
        client.call('fence-controller')
        after=self.wait_for(lambda:read(self.run/'ready.json') if read(self.run/'ready.json',{}).get('pid')!=before['pid'] else None)
        self.assertGreater(after['generation'],before['generation'])
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'local-running.json'),running)
        (self.base/'release').touch()
        self.assertEqual(len(self.finish()),1)


    def test_driver_crash_after_completion_rebuilds_export_once(self):
        import signal
        from scheduler.native.handover import read
        job=self.running()
        os.kill(self.driver.pid,signal.SIGSTOP)
        (self.base/'release').touch()
        self.wait_for(lambda:read(self.run/'jobs'/job['job_id']/'result.json'))
        self.assertFalse((self.run/'results.jsonl').exists())
        os.kill(self.driver.pid,signal.SIGKILL);self.driver.wait()
        self.resume()
        rows=self.finish()
        self.assertEqual(len(rows),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)


class DurableRemoteTests(DurableProcessTests):
    test_driver_crash_keeps_local_execution_and_owner_then_recovers=None
    test_controller_crash_recovers_original_local_proxy=None
    test_driver_crash_after_completion_rebuilds_export_once=None

    def setUp(self):
        import subprocess
        from unittest.mock import patch
        original=subprocess.Popen
        def launch(argv,*args,**kwargs):
            if isinstance(argv,list) and any('run_remote.py' in str(word) for word in argv):
                self.config.write_text(self.config.read_text().replace('local=true','local=false').replace('lab_local','lab_remote'))
                bindir=self.base/'bin';bindir.mkdir()
                ssh=bindir/'ssh';ssh.write_text('#!/usr/bin/python3\nimport os,shlex,sys\na=shlex.split(sys.argv[-1]);os.execvp(a[0],a)\n');ssh.chmod(0o755)
                kwargs['env']=dict(os.environ,PATH=str(bindir)+os.pathsep+os.environ['PATH'])
                # 在 driver 本轮首次读到 controller 仍存活后立即结束它，固定竞态时序。
                shim = """
from pathlib import Path
import runpy, sys, time
sys.argv = sys.argv[1:]
script = Path(sys.argv[0])
sys.path.insert(0, str(script.parents[2]))
from scheduler.native.durable import GuardianClient, GuardianProcess
heartbeat, poll = GuardianClient.service, GuardianProcess.poll

def service(client):
    heartbeat(client)
    client.first_controller_poll = True

def read_controller(process):
    code = poll(process)
    client = process.client
    if process.key == 'controller' and getattr(client, 'first_controller_poll', False):
        client.first_controller_poll = False
        trigger = client.run / 'test-controller-crash'
        if code is None and trigger.exists():
            trigger.unlink()
            client.call('fence-controller')
            deadline = time.monotonic() + 5
            while poll(process) is None:
                if time.monotonic() >= deadline:
                    raise RuntimeError('test controller still alive')
                time.sleep(.01)
    return code

GuardianClient.service, GuardianProcess.poll = service, read_controller
runpy.run_path(str(script), run_name='__main__')
"""
                argv = [argv[0], '-c', shim, *argv[1:]]
            return original(argv,*args,**kwargs)
        with patch.object(subprocess,'Popen',side_effect=launch):super().setUp()

    def test_paused_controller_is_fenced_and_remote_attempt_continues(self):
        import signal
        from scheduler.native.handover import read
        from scheduler.native import transport
        job=self.running();before=read(self.run/'ready.json')
        attempt=self.base/'node/native/jobs'/job['job_id']/('attempt-'+job['attempt_id'])
        worker=read(attempt/'running.json')
        os.kill(before['pid'],signal.SIGSTOP)
        (self.run/'test-controller-crash').touch()
        after=self.wait_for(lambda:read(self.run/'ready.json') if read(self.run/'ready.json',{}).get('pid')!=before['pid'] else None)
        self.assertGreater(after['generation'],before['generation'])
        self.assertEqual(read(attempt/'running.json'),worker)
        node=dict(local=True,work_dir=str(self.base/'node'))
        session=read(self.run/'run-identity.json')['session']
        with self.assertRaisesRegex(RuntimeError,'代次'):
            transport.observe(node,job['job_id'],job['attempt_id'],True,session=session,generation=before['generation'],timeout=3)
        (self.base/'release').touch()
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((attempt/'work/root/task/starts.txt').read_text().count('\n'),1)


class DaemonReplacementTests(DurableProcessTests):
    test_driver_crash_keeps_local_execution_and_owner_then_recovers=None
    test_controller_crash_recovers_original_local_proxy=None
    test_driver_crash_after_completion_rebuilds_export_once=None

    def setUp(self):
        import subprocess
        import uuid
        from unittest.mock import patch
        from scheduler.scripts.sched_ctl import boot_id
        original=subprocess.Popen
        def launch(argv,*args,**kwargs):
            if isinstance(argv,list) and any('run_remote.py' in str(word) for word in argv):
                self.home=self.base;token=uuid.uuid4().hex
                atomic_json(self.home/'daemon.pid',dict(token=token,pid=None,backend='daemon',unit=None,command=argv))
                argv=[sys.executable,str(SCHEDULER/'scripts/sched_ctl.py'),'_serve','--home',str(self.home),'--token',token]
            return original(argv,*args,**kwargs)
        with patch.object(subprocess,'Popen',side_effect=launch):super().setUp()

    def replace(self,recover=False):
        import subprocess
        from scheduler.native.handover import read
        from scheduler.native.durable import IdentityProcess
        command=[sys.executable,str(SCHEDULER/'scripts/sched_ctl.py'),'recover' if recover else 'replace',
            '--home',str(self.home),'--source',str(self.candidate()),'--wait','60']
        result=subprocess.run(command,capture_output=True,text=True,timeout=75)
        if result.returncode:
            import shutil
            shutil.copytree(self.home,SCHEDULER.parent/'output'/'failed-daemon-replace',dirs_exist_ok=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr+'\n'+(self.home/'daemon.log').read_text()+'\n'+(self.run/'controller.log').read_text())
        self.driver.wait(timeout=10)
        self.driver=IdentityProcess(read(self.home/'daemon.pid'),self.home/'exit.json')

    def test_entire_daemon_and_driver_replace_keep_original_execution(self):
        from scheduler.native.handover import read
        job=self.running();before=read(self.home/'daemon.pid');driver_before=read(self.run/'driver.json')
        running=read(self.run/'jobs'/job['job_id']/'local-running.json')
        owner=read(self.run/'driver-owners.json')['lab_local']
        self.replace()
        self.assertNotEqual(read(self.home/'daemon.pid')['pid'],before['pid'])
        self.assertNotEqual(read(self.run/'driver.json')['pid'],driver_before['pid'])
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'local-running.json'),running)
        self.assertEqual(read(self.run/'driver-owners.json')['lab_local'],owner)
        (self.base/'release').touch()
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)

    def test_wrapper_crash_can_recover_without_restarting_task(self):
        import signal
        from scheduler.native.handover import read
        job=self.running();before=read(self.run/'jobs'/job['job_id']/'local-running.json')
        os.kill(self.driver.pid,signal.SIGKILL);self.driver.wait()
        self.replace(recover=True)
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'local-running.json'),before)
        (self.base/'release').touch()
        self.assertEqual(len(self.finish()),1)


class ServiceBoundaryTests(unittest.TestCase):
    setUp=DurableRecordTests.setUp
    tearDown=DurableRecordTests.tearDown
    test_driver_journal_recovers_client_before_queue_ack=None
    test_stale_generation_cannot_renew_cancel_or_release=None

    def test_default_daemon_keeps_existing_execution_and_unit_cleanup(self):
        import io
        from contextlib import redirect_stdout
        from scheduler.scripts import sched_ctl as ctl

        args = ctl.parser().parse_args(['start', '--home', str(self.base / 'home'), '--print-unit'])
        self.assertNotIn('--durable', ctl.runner_command(args))
        output = io.StringIO()
        with redirect_stdout(output):
            ctl.print_unit(args)
        self.assertIn('KillMode=mixed', output.getvalue())
        self.assertNotIn('--durable', output.getvalue())

    def test_systemd_wrapper_and_execution_use_separate_kill_boundaries(self):
        import io
        import subprocess
        from contextlib import redirect_stdout
        from unittest.mock import patch
        from scheduler.scripts import sched_ctl as ctl
        from scheduler.native.durable import GuardianClient
        args=ctl.parser().parse_args(['start','--home',str(self.base/'home'),'--print-unit','--durable'])
        output=io.StringIO()
        with redirect_stdout(output):ctl.print_unit(args)
        self.assertIn('KillMode=process',output.getvalue())
        self.assertIn('--durable',output.getvalue())
        self.assertIn('--execution-backend=systemd', ctl.runner_command(args, backend='systemd'))
        with patch('scheduler.native.durable.alive',side_effect=[False,True]), \
             patch('scheduler.native.durable.subprocess.run',return_value=subprocess.CompletedProcess([],0,'','')) as launch:
            GuardianClient.ensure(self.base, backend='systemd')
        self.assertIn('--property=KillMode=control-group',launch.call_args.args[0])
        self.assertTrue((self.base/'guardian-unit.json').exists())


class RecoveryDeadlineTests(unittest.TestCase):
    setUp=DurableRecordTests.setUp
    tearDown=DurableRecordTests.tearDown

    def test_unclaimed_driver_loss_ends_execution_at_deadline(self):
        import subprocess
        import time
        from scheduler.native.common import process_identity
        from scheduler.native.handover import read,alive
        from scheduler.native.durable import GuardianClient
        client=GuardianClient.ensure(self.base,grace=1)
        dummy=subprocess.Popen(['/bin/sleep','.3'])
        child=None
        try:
            claim=client.call('claim',pid=dummy.pid,start=process_identity(dummy.pid))
            client.generation=claim['generation']
            child=client.spawn('client:lease',['/bin/sleep','12'],self.base,dict(os.environ),self.base/'sleep.log',
                entry=dict(id='lease',clause='SLEEP'))
            identity=read(self.base/'guardian.json')
            dummy.wait(timeout=2)
            deadline=time.monotonic()+7
            while alive(identity) and time.monotonic()<deadline:time.sleep(.03)
            self.assertFalse(alive(identity),'认领窗口超时后执行管理进程仍存活')
            self.assertIsNone(process_identity(child.pid))
            self.assertTrue((self.base/'stop').exists())
        finally:
            if dummy.poll() is None:dummy.terminate();dummy.wait()
            if alive(read(self.base/'guardian.json')):client.close()
            if client.guardian_child:client.guardian_child.wait(timeout=2)
