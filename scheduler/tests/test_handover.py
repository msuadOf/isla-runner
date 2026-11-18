"""交接只使用 output 下的隔离目录，不访问共享 runtime。"""
from contextlib import closing
import json
import os
from pathlib import Path
import tempfile
import unittest

from scheduler.native.common import SCHEDULER, atomic_json


class HandoverRecordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER.parent / 'output')
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_identity_and_exclusive_writer(self):
        from scheduler.native.handover import RunIdentity
        first = RunIdentity(self.base)
        try:
            with self.assertRaises(BlockingIOError):
                RunIdentity(self.base)
            record = first.record.copy()
        finally:
            first.close()
        second = RunIdentity(self.base)
        try:
            self.assertEqual(second.record, record)
        finally:
            second.close()

    def test_proxy_only_tolerates_explicit_unexpired_window(self):
        from scheduler.native.handover import controller_alive
        from scheduler.native.common import process_identity
        ready = dict(pid=os.getpid(), start=process_identity(os.getpid()), generation=0, run_id='run')
        atomic_json(self.base / 'ready.json', ready)
        self.assertTrue(controller_alive(self.base, 'run', 'job'))
        ready['start'] = 'wrong'
        atomic_json(self.base / 'ready.json', ready)
        self.assertFalse(controller_alive(self.base, 'run', 'job'))
        atomic_json(self.base / 'handover.json', dict(state='PREPARED', run_id='run', token='token',
                    generation=1, deadline=__import__('time').monotonic()+3))
        self.assertTrue(controller_alive(self.base, 'run', 'job'))
        self.assertTrue((self.base / 'handover-acks/job.json').exists())
        (self.base / 'stop').touch()
        self.assertFalse(controller_alive(self.base, 'run', 'job'))

    def test_stopping_proxy_waits_for_live_controller_to_export_result(self):
        from scheduler.native.common import process_identity
        from scheduler.native.handover import controller_alive

        ready = dict(pid=os.getpid(), start=process_identity(os.getpid()), generation=0, run_id='run')
        atomic_json(self.base / 'ready.json', ready)
        (self.base / 'stop').touch()
        self.assertTrue(controller_alive(self.base, 'run', 'job'))
        (self.base / 'ended.json').touch()
        self.assertFalse(controller_alive(self.base, 'run', 'job'))

    def test_probe_does_not_renew_or_cancel(self):
        from scheduler.native.worker import probe
        base = self.base / 'native'
        attempt = base / 'jobs/job/attempt-attempt'
        attempt.mkdir(parents=True)
        atomic_json(attempt / 'control.json', dict(last=1, cancel=False))
        before = (attempt / 'control.json').read_bytes()
        reply = probe(base, dict(job_id='job', attempt_id='attempt', cancel=True))
        self.assertTrue(reply['pending'])
        self.assertEqual((attempt / 'control.json').read_bytes(), before)


class HandoverProcessTests(unittest.TestCase):
    LEASE_SECONDS=8
    HOLD_TASK=False
    STARTUP_SECONDS=90
    STAGE_SECONDS=30
    def setUp(self):
        import shutil
        import subprocess
        import sys
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER.parent / 'output')
        self.base = Path(self.tmp.name)
        self.run = self.base / 'run'
        self.cwd = self.base / 'task'
        self.cwd.mkdir()
        self.supervisor = self.base / 'solve_process.py'
        # 独立 checkout 不初始化 Isla 子模块；只读取主工作区的原监督器。
        source = SCHEDULER.parent / 'isla/scripts/solve_process.py'
        if not source.exists():
            source = SCHEDULER.parent.parent.parent / 'isla/scripts/solve_process.py'
        shutil.copy2(source, self.supervisor)
        self.config = self.base / 'nodes.conf'
        self.config.write_text(f'''[native]
dispatch_cooldown_seconds=0
poll_interval_seconds=0.1
[native.resilience]
enabled=true
grace_seconds={self.LEASE_SECONDS}
rpc_timeout=0.5
probe_interval=0.2
preflight_timeout=0.5
preflight_attempts=1
retry_backoff=0.1
[[nodes]]
name="lab_local"
local=true
address="unused"
ssh_user="unused"
cpus={len(os.sched_getaffinity(0))}
priority=100
weight=1
max_jobs=1
work_dir={json.dumps(str(self.base/'node'))}
''')
        self.task = self.cwd / 'task.json'
        payload='echo $$ >> starts.txt; sleep 5; echo done > done.txt'
        if self.HOLD_TASK:
            import shlex
            gate=shlex.quote(str(self.base/'complete-tasks'))
            payload=f'echo $$ >> starts.txt; while [ ! -f {gate} ]; do sleep .05; done; echo done > done.txt'
        self.task.write_text(json.dumps(dict(id='SLEEP',argv=['/bin/sh','-c',payload],
            cores=1,inputs={},outputs=['starts.txt','done.txt'])))
        self.queue = self.base / 'queue.json'
        atomic_json(self.queue, dict(closed=False, clauses=[dict(id='first', command_task=str(self.task), cwd=str(self.cwd))]))
        self.log = (self.base / 'driver.log').open('wb')
        self.startup_started=__import__('time').monotonic()
        self.driver = subprocess.Popen([sys.executable,str(SCHEDULER/'scripts/run_remote.py'),
            '--config',str(self.config),'--workspace',str(self.base),'--cwd',str(self.cwd),
            '--supervisor',str(self.supervisor),'--run-dir',str(self.run),'--queue-file',str(self.queue),
            '--watch-queue','--timeout','90s' if self.HOLD_TASK else '20s'],stdout=self.log,stderr=self.log)

    def wait_for(self, predicate, seconds=30):
        import time
        deadline = time.monotonic()+seconds
        while time.monotonic() < deadline:
            value = predicate()
            if value:
                return value
            if self.driver.poll() is not None:
                self.fail('driver 提前退出：'+(self.base/'driver.log').read_text()+
                    '\ncontroller:'+((self.run/'controller.log').read_text() if (self.run/'controller.log').exists() else ''))
            time.sleep(.03)
        import shutil
        evidence=SCHEDULER.parent/'output'/('failed-'+self.id().split('.')[-1])
        shutil.copytree(self.base,evidence,dirs_exist_ok=True)
        self.fail('隔离测试等待超时：'+(self.run/'controller.log').read_text()+'\n'+str(self.state())+'\n'+(self.run/'status.json').read_text())

    def state(self):
        from scheduler.native.handover import read
        return [read(p) for p in (self.run/'jobs').glob('*/state.json')]

    def running(self):
        import time
        stages=[];seen=set();last_progress=time.monotonic()
        def record(completed):
            value=dict(case=self.id(),completed=completed,elapsed=time.monotonic()-self.startup_started,
                       stage_seconds=self.STAGE_SECONDS,hard_seconds=self.STARTUP_SECONDS,stages=stages)
            with (SCHEDULER.parent/'output/handover-followup-startup.jsonl').open('a') as stream:
                stream.write(json.dumps(value)+'\n')
        def ready():
            nonlocal last_progress
            states=self.state()
            signature=tuple(sorted((job['job_id'],job['attempt_id'],job['state']) for job in states))
            if signature not in seen:
                seen.add(signature);last_progress=time.monotonic()
                stages.append(dict(elapsed=last_progress-self.startup_started,
                                   states=[(job['state'],job.get('node')) for job in states]))
            job=next((job for job in states if job['state']=='RUNNING'),None)
            if job:
                record(True);return job
            if any(job['state'] in ('SUCCEEDED','FAILED','CANCELLED','UNKNOWN') for job in states):
                record(False);self.fail('业务在观察 RUNNING 前已结束：'+str(states))
            if time.monotonic()-last_progress>=self.STAGE_SECONDS:
                record(False);self.fail('启动状态连续30秒无进展：'+str(stages))
        try:return self.wait_for(ready,seconds=self.STARTUP_SECONDS)
        except Exception:
            if not stages or time.monotonic()-last_progress<self.STAGE_SECONDS:record(False)
            raise

    def handover(self, source=None):
        import subprocess
        import sys
        return subprocess.run([sys.executable,str(SCHEDULER/'scripts/handover.py'),
            '--run',str(self.run),'--source',str(source or SCHEDULER),'--timeout','20'],
            capture_output=True,text=True,timeout=25)

    def finish(self):
        value=json.loads(self.queue.read_text());value['closed']=True;atomic_json(self.queue,value)
        self.assertEqual(self.driver.wait(timeout=25),0,(self.run/'controller.log').read_text())
        rows=[json.loads(line) for line in (self.run/'results.jsonl').read_text().splitlines()]
        self.assertTrue(all(row['execution_confirmed'] for row in rows),rows)
        return rows

    def tearDown(self):
        import time
        if self.driver.poll() is None:
            if self.run.exists():(self.run/'stop').touch()
            self.driver.terminate()
            try:
                self.driver.wait(timeout=45)
            except __import__('subprocess').TimeoutExpired:
                self.driver.kill();self.driver.wait()
        self.log.close()
        from scheduler.native.common import process_identity
        # 本例明确记录的进程须全部退出；不扫描或清理任何生产进程。
        records=[]
        for p in (self.run/'jobs').glob('*/local-running.json'):
            info=json.loads(p.read_text());records.append((info['supervisor_pid'],info['supervisor_start']))
        for p in (self.run/'requests').glob('*.json'):
            info=json.loads(p.read_text());records.append((info['proxy_pid'],info['proxy_start']))
        for pid,start in records:
            self.assertNotEqual(process_identity(pid),start,f'隔离测试留下进程 {pid}')
        self.tmp.cleanup()

    def candidate(self, startup_failure=False):
        import shutil
        candidate=self.base/'candidate'
        for directory in ('native','scripts','integration'):
            shutil.copytree(SCHEDULER/directory,candidate/directory,ignore=shutil.ignore_patterns('__pycache__'))
        if startup_failure:
            path=candidate/'native/controller.py'
            source=path.read_text().replace("    if not all((args.run,args.config,args.workspace)):",
                "    if args.handover_token:raise RuntimeError('模拟新 controller 启动失败')\n    if not all((args.run,args.config,args.workspace)):")
            path.write_text(source)
        else:
            path=candidate/'native/controller_handover.py'
            source=path.read_text().replace('protocol=PROTOCOL, token=self.resume_token)',
                "protocol=PROTOCOL, token=self.resume_token, code_marker='candidate-v2')")
            path.write_text(source)
        return candidate

    def test_local_handover_keeps_proxy_supervisor_and_owner_and_accepts_next(self):
        import fcntl
        from scheduler.native.handover import read
        job=self.running()
        before=read(self.run/'ready.json')
        running=read(self.run/'jobs'/job['job_id']/'local-running.json')
        owner=read(self.run/'driver-owners.json')['lab_local']
        lock=(self.base/'node/native/owner.lock').open('a')
        try:
            with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            import threading
            stop=threading.Event();gaps=[]
            def compete():
                import time
                with (self.base/'node/native/owner.lock').open('a') as contender:
                    while not stop.wait(.005):
                        try:
                            fcntl.flock(contender,fcntl.LOCK_EX|fcntl.LOCK_NB)
                            gaps.append(time.monotonic())
                            fcntl.flock(contender,fcntl.LOCK_UN)
                        except BlockingIOError:pass
            competitor=threading.Thread(target=compete);competitor.start()
            try:reply=self.handover(self.candidate())
            finally:stop.set();competitor.join()
            self.assertFalse(gaps,'交接期间 owner 锁出现空隙')
            self.assertEqual(reply.returncode,0,reply.stdout+reply.stderr+'\n'+(self.run/'controller.log').read_text())
            with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        finally:lock.close()
        after=read(self.run/'ready.json')
        self.assertNotEqual(before['pid'],after['pid'])
        self.assertEqual(after['generation'],1)
        self.assertEqual(after['code_marker'],'candidate-v2')
        self.assertEqual(read(self.run/'driver-owners.json')['lab_local'],owner)
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'local-running.json'),running)
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'state.json')['attempt_id'],job['attempt_id'])
        value=read(self.queue);value['clauses'].append(dict(id='second',command_task=str(self.task),cwd=str(self.cwd)))
        atomic_json(self.queue,value)
        rows=self.finish()
        self.assertEqual(len(rows),2)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),2)

    def test_bad_candidate_is_rejected_without_stopping_old_controller(self):
        from scheduler.native.handover import read
        import shutil
        self.running();before=read(self.run/'ready.json')
        candidate=self.base/'candidate';shutil.copytree(SCHEDULER/'native',candidate/'native',ignore=shutil.ignore_patterns('__pycache__'))
        (candidate/'native/controller.py').write_text('invalid python !')
        reply=self.handover(candidate)
        self.assertNotEqual(reply.returncode,0)
        self.assertEqual(read(self.run/'ready.json'),before)
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)


class CompletionTests(unittest.TestCase):
    setUp = HandoverRecordTests.setUp
    tearDown = HandoverRecordTests.tearDown
    def test_completion_is_unique_and_export_recovers_interruption(self):
        from unittest.mock import patch
        from scheduler.native.controller import Controller
        from scheduler.native.handover import export_finals, export_driver_result
        run=self.base/'run';run.mkdir()
        controller=Controller(run,dict(nodes=[dict(name='lab_local',local=True,cpus=2,priority=1,weight=1)]),self.base)
        try:
            job=dict(job_id='job',attempt_id='attempt',entry_id='entry',state='RUNNING',node='lab_local',manifest={})
            controller.jobs['job']=job;controller.state(job,'RUNNING')
            with patch('scheduler.native.controller.export_finals',side_effect=OSError('模拟 DB 提交后导出中断')):
                with self.assertRaises(OSError):controller.finish(job,dict(return_code=0))
            self.assertEqual(controller.db.execute('SELECT count(*) FROM completions').fetchone()[0],1)
            export_finals(run,controller.db)
            controller.finish(job,dict(return_code=99))
            self.assertEqual(json.loads((run/'jobs/job/result.json').read_text())['return_code'],0)
            self.assertEqual(controller.db.execute('SELECT count(*) FROM completions').fetchone()[0],1)
            export_driver_result(run,'job',dict(id='entry',return_code=0))
            export_driver_result(run,'job',dict(id='entry',return_code=99))
            self.assertEqual(len((run/'results.jsonl').read_text().splitlines()),1)
        finally:controller.close()


class RemoteHandoverProcessTests(HandoverProcessTests):
    # 正常切换的租约覆盖多项同步落盘与 RPC；8 秒边界另有实际超期 case。
    LEASE_SECONDS=30
    HOLD_TASK=True
    def setUp(self):
        # 从父夹具复用建档步骤，在 Popen 前将 transport 的 SSH 换成本机执行器。
        from unittest.mock import patch
        import subprocess
        import shlex
        original=subprocess.Popen
        def launch(argv,*args,**kwargs):
            if isinstance(argv,list) and any('run_remote.py' in str(x) for x in argv):
                self.config.write_text(self.config.read_text().replace('local=true','local=false').replace('lab_local','lab_remote'))
                bin_dir=self.base/'bin';bin_dir.mkdir()
                ssh=bin_dir/'ssh'
                ssh.write_text('#!/usr/bin/python3\nimport os,shlex,sys\nargv=shlex.split(sys.argv[-1])\nos.execvp(argv[0],argv)\n')
                ssh.chmod(0o755)
                kwargs['env']=dict(os.environ,PATH=str(bin_dir)+os.pathsep+os.environ['PATH'])
            return original(argv,*args,**kwargs)
        with patch.object(subprocess,'Popen',side_effect=launch):super().setUp()

    # 本机专属证明由父类执行；远端另核对 detached worker 身份。
    test_local_handover_keeps_proxy_supervisor_and_owner_and_accepts_next = None
    test_bad_candidate_is_rejected_without_stopping_old_controller = None

    def test_remote_handover_reuses_session_attempt_worker_and_completion(self):
        from scheduler.native.handover import read
        import sqlite3
        job=self.running();before=read(self.run/'ready.json')
        session=read(self.run/'run-identity.json')['session']
        attempt=self.base/'node/native/jobs'/job['job_id']/('attempt-'+job['attempt_id'])
        running=read(attempt/'running.json')
        reply=self.handover()
        self.assertEqual(reply.returncode,0,reply.stdout+reply.stderr+'\n'+(self.run/'controller.log').read_text())
        self.assertEqual(read(attempt/'running.json'),running)
        self.assertEqual(read(self.base/'node/native/owner-session.json')['session'],session)
        after=read(self.run/'ready.json');self.assertNotEqual(before['pid'],after['pid'])
        (self.base/'complete-tasks').touch()
        rows=self.finish()
        self.assertEqual(len(rows),1)
        self.assertEqual(len(list((self.base/'node/native/jobs'/job['job_id']).glob('attempt-*'))),1)
        self.assertEqual((attempt/'work/root/task/starts.txt').read_text().count('\n'),1)
        with closing(sqlite3.connect(self.run/'state.sqlite')) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM completions').fetchone()[0],1)
        from scheduler.native.common import process_identity
        self.assertIsNone(process_identity(running['worker_pid']))


class FailureProcessTests(HandoverProcessTests):
    test_local_handover_keeps_proxy_supervisor_and_owner_and_accepts_next = None
    test_bad_candidate_is_rejected_without_stopping_old_controller = None

    def test_failed_new_controller_rolls_back_to_old_code_with_same_attempt(self):
        from scheduler.native.handover import read
        job=self.running()
        reply=self.handover(self.candidate(startup_failure=True))
        self.assertNotEqual(reply.returncode,0,reply.stdout+reply.stderr)
        self.assertEqual(json.loads(reply.stdout)['state'],'ROLLED_BACK',reply.stdout+reply.stderr)
        self.assertEqual(read(self.run/'jobs'/job['job_id']/'state.json')['attempt_id'],job['attempt_id'])
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)

    def test_explicit_stop_during_local_execution_cleans_original_process(self):
        job=self.running()
        (self.run/'stop').touch()
        self.driver.wait(timeout=30)
        from scheduler.native.handover import read
        result=read(self.run/'jobs'/job['job_id']/'result.json')
        self.assertTrue(result['execution_confirmed'],result)
        self.assertTrue(result['cancelled'],result)
        self.assertFalse((self.cwd/'done.txt').exists())

    def test_local_proxy_death_retains_existing_cleanup_semantics(self):
        import signal
        job=self.running()
        os.kill(job['manifest']['proxy_pid'],signal.SIGKILL)
        self.driver.wait(timeout=35)
        from scheduler.native.common import process_identity
        from scheduler.native.handover import read
        running=read(self.run/'jobs'/job['job_id']/'local-running.json')
        self.assertIsNone(process_identity(running['supervisor_pid']))
        self.assertFalse((self.cwd/'done.txt').exists())


class HandoverBoundaryTests(unittest.TestCase):
    setUp = HandoverRecordTests.setUp
    tearDown = HandoverRecordTests.tearDown
    def test_expired_window_does_not_mask_controller_loss(self):
        from scheduler.native.handover import controller_alive
        atomic_json(self.base/'handover.json',dict(state='PREPARED',run_id='run',token='token',deadline=0))
        self.assertFalse(controller_alive(self.base,'run','job'))

    def test_unknown_and_legacy_active_work_are_rejected(self):
        from scheduler.native.controller import Controller
        from scheduler.native.common import process_identity
        from unittest.mock import patch
        run=self.base/'run';run.mkdir()
        controller=Controller(run,dict(native=dict(resilience=dict(enabled=False)),
            nodes=[dict(name='lab_remote',local=False,cpus=2,priority=1,weight=1)]),self.base)
        atomic_json(run/'driver.json',dict(pid=os.getpid(),start=process_identity(os.getpid())))
        try:
            controller.jobs['job']=dict(job_id='job',state='UNKNOWN')
            with self.assertRaisesRegex(ValueError,'UNKNOWN'):controller.validate_handover()
            controller.jobs['job'].update(state='RUNNING',node='lab_remote')
            with self.assertRaisesRegex(ValueError,'legacy'):controller.validate_handover()
        finally:
            controller.jobs.clear();controller.close()

    def test_probe_missing_attempt_does_not_create_worker_directory(self):
        from scheduler.native import transport
        node=dict(local=True,work_dir=str(self.base/'never-created'))
        reply=transport.probe(node,'job','attempt',timeout=2)
        self.assertTrue(reply['unknown'])
        self.assertFalse(Path(node['work_dir']).exists())


class DefaultLeaseRemoteTests(RemoteHandoverProcessTests):
    LEASE_SECONDS=180


class MixedHandoverTests(RemoteHandoverProcessTests):
    test_remote_handover_reuses_session_attempt_worker_and_completion = None

    def setUp(self):
        from unittest.mock import patch
        import subprocess
        original=subprocess.Popen
        def launch(argv,*args,**kwargs):
            if isinstance(argv,list) and any('run_remote.py' in str(x) for x in argv):
                task=json.loads(self.task.read_text())
                # 测试专用同步点：真实远端测试替身与本机都能看见本例目录。
                import shlex
                gate=shlex.quote(str(self.base/'complete-tasks'))
                task['argv'][2]=task['argv'][2].replace('sleep 5',f'while [ ! -f {gate} ]; do sleep .05; done')
                self.task.write_text(json.dumps(task))
                current=self.config.read_text()
                local=current[current.index('[[nodes]]'):].replace('lab_remote','lab_local').replace('local=false','local=true')
                local=local.replace(str(self.base/'node'),str(self.base/'local-node'))
                self.config.write_text(current+'\n'+local)
                argv[argv.index('--timeout')+1]='90s'
                value=json.loads(self.queue.read_text())
                value['clauses'][0]['nodes']=['lab_local']
                value['clauses'].append(dict(id='remote',command_task=str(self.task),cwd=str(self.cwd),nodes=['lab_remote']))
                atomic_json(self.queue,value)
            return original(argv,*args,**kwargs)
        with patch.object(subprocess,'Popen',side_effect=launch):super().setUp()

    def test_mixed_handover_and_concurrent_request_rejection(self):
        from scheduler.native.handover import read
        import fcntl
        import subprocess
        import sys
        jobs=self.wait_for(lambda:[s for s in self.state() if s['state']=='RUNNING'] if
            len([s for s in self.state() if s['state']=='RUNNING'])==2 else None,seconds=60)
        with (self.run/'handover-request.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            refused=self.handover()
            self.assertNotEqual(refused.returncode,0)
        reply=self.handover(self.candidate())
        self.assertEqual(reply.returncode,0,reply.stdout+reply.stderr+'\n'+(self.run/'controller.log').read_text())
        (self.base/'complete-tasks').touch()
        self.assertEqual(len(self.finish()),2)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)
        remote=next(j for j in jobs if j['node']=='lab_remote')
        attempt=self.base/'node/native/jobs'/remote['job_id']/('attempt-'+remote['attempt_id'])
        self.assertEqual((attempt/'work/root/task/starts.txt').read_text().count('\n'),1)


class RemoteLeaseExpiryTests(RemoteHandoverProcessTests):
    LEASE_SECONDS=8
    test_remote_handover_reuses_session_attempt_worker_and_completion = None

    def test_lost_lease_still_cleans_execution_and_never_reports_handover(self):
        import signal
        import time
        from scheduler.native.handover import read
        from scheduler.native.common import process_identity
        # 业务在父夹具启动前就设置同步点，不依赖固定 sleep 结束时间。
        job=self.running()
        controller=read(self.run/'ready.json')
        attempt=self.base/'node/native/jobs'/job['job_id']/('attempt-'+job['attempt_id'])
        running=read(attempt/'running.json')
        os.kill(controller['pid'],signal.SIGSTOP)
        try:
            result=self.wait_for(lambda:read(attempt/'result.json'),seconds=14)
            self.assertTrue(result['infrastructure_lost'],result)
            self.assertTrue(result['execution_confirmed'],result)
            self.assertEqual(result['return_code'],143,result)
            self.assertTrue((attempt/'lease-expired.json').exists())
            (self.run/'stop').touch()
        finally:
            os.kill(controller['pid'],signal.SIGCONT)
        self.driver.wait(timeout=35)
        self.assertIsNone(process_identity(running['worker_pid']))
        self.assertEqual((attempt/'work/root/task/starts.txt').read_text().count('\n'),1)


class CompletionDuringHandoverTests(HandoverProcessTests):
    test_local_handover_keeps_proxy_supervisor_and_owner_and_accepts_next = None
    test_bad_candidate_is_rejected_without_stopping_old_controller = None

    def test_local_completion_inside_window_is_collected_once(self):
        self.running()
        candidate=self.candidate()
        path=candidate/'native/controller.py'
        path.write_text(path.read_text().replace('    config = load_config(args.config)',
            "    if args.handover_token:time.sleep(5)\n    config = load_config(args.config)"))
        reply=self.handover(candidate)
        self.assertEqual(reply.returncode,0,reply.stdout+reply.stderr+'\n'+(self.run/'controller.log').read_text())
        self.assertEqual(len(self.finish()),1)
        self.assertEqual((self.cwd/'starts.txt').read_text().count('\n'),1)
