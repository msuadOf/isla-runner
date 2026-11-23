"""节点内存配置、scope命令与内存终止隔离；不分配大量真实内存。"""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scheduler.native.common import ROOT, SCHEDULER, load_config
from scheduler.native.commands import prepare_task
from scheduler.native.controller import Controller
from scheduler.native.worker import MemoryGuard, LogSummary, progress, rss_termination
from scheduler.scripts.run_remote import outcome, stops_batch


class MemoryGuardTests(unittest.TestCase):
    def test_command_scope_wraps_launcher_and_rejects_nonstandard_launch(self):
        command=['python3','solve_process.py','run','--clause','COMMAND','--',
                 'timeout','--signal=TERM','--kill-after=30s','30s',
                 'python3','commands.py','task.json']
        manifest=dict(memory_guard='systemd-run',binary_index=10,
                      command_task={'id':'COMMAND'},resource_limits={'rss_limit_bytes':4096})
        wrapped=MemoryGuard(manifest).wrap(command)
        self.assertEqual(wrapped[:10],command[:10])
        self.assertEqual(wrapped[10:13],['systemd-run','--user','--scope'])
        self.assertIn('MemoryMax=4096',wrapped)
        self.assertIn('MemorySwapMax=0',wrapped)
        self.assertEqual(wrapped[-3:],command[-3:])
        self.assertEqual(MemoryGuard(dict(manifest,memory_guard='none')).wrap(command),command)
        for change in ({'binary_index':0},{'resource_limits':{'rss_limit_bytes':0}}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                MemoryGuard(dict(manifest,**change)).wrap(command)
        for index,value in ((6,'custom-timeout'),(11,'custom-launcher.py')):
            invalid=list(command);invalid[index]=value
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,'command_task'):
                MemoryGuard(manifest).wrap(invalid)

    def test_command_scope_freezes_node_mode_and_existing_resource_priority(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            run=Path(tmp);spec=run/'task.json'
            spec.write_text(json.dumps(dict(id='COMMAND',argv=['/bin/true'],cores=1,inputs={},outputs=[])))
            command,task=prepare_task(spec,run,'30s',ROOT/'isla/scripts/solve_process.py')
            node=dict(name='node',local=False,cpus=8,weight=1,priority=1,
                      memory_guard='systemd-run',rss_limit_bytes=2048)
            c=Controller(run,dict(nodes=[node],native=dict(
                direct_resource_limits={'rss_limit_bytes':1024},
                task_resource_limits={'COMMAND':{'rss_limit_bytes':3072}})),run)
            try:
                manifest=c.prepare(dict(argv=command,cwd=str(run),command_task=task))
                job=dict(job_id='job',node='node',state='WAITING',manifest=manifest)
                manifest['entry_id']='queue-id'
                c.jobs['job']=job
                self.assertEqual(c.effective_limits(job)['rss_limit_bytes'],3072)
                c.apply_resource_policy(dict(default={'rss_limit_bytes':4096},
                    clauses={'COMMAND':{'rss_limit_bytes':5120}},
                    jobs={'queue-id':{'rss_limit_bytes':6144},'job':{'rss_limit_bytes':7168}}))
                remote=copy.deepcopy(manifest)
                c.freeze_job_policy(job,remote)
                for value in (manifest,remote):
                    self.assertEqual(value['memory_guard'],'systemd-run')
                    self.assertEqual(value['resource_limits']['rss_limit_bytes'],7168)
                    self.assertTrue(MemoryGuard(value).enabled)
                with self.assertRaisesRegex(ValueError,'正的'):
                    c.effective_limits(job,overrides=dict(jobs={'queue-id':{'rss_limit_bytes':0}}))
                c.apply_resource_policy(dict(jobs={'queue-id':{'rss_limit_bytes':8192}}))
                self.assertEqual(c.policy_for(job)['resource_limits']['rss_limit_bytes'],8192)
            finally:c.close()

    def test_node_config_and_hot_reload_change_only_future_guard_mode(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            run=Path(tmp);config=run/'nodes.conf'
            def text(guard='none',limit=1024):
                return ('[[nodes]]\nname="node"\nlocal=true\naddress="localhost"\nssh_user="test"\n'
                        f'cpus=8\npriority=1\nweight=1\nwork_dir="{run}/node"\nmemory_guard="{guard}"\nrss_limit_bytes={limit}\n')
            config.write_text(text());c=Controller(run,load_config(config),run,config_path=config)
            try:
                config.write_text(text('systemd-run',2048));c.poll_reload()
                self.assertEqual(c.qos.nodes['node']['memory_guard'],'systemd-run')
                self.assertEqual(c.qos.nodes['node']['rss_limit_bytes'],2048)
                make_job=dict(job_id='make-job',node='node',state='WAITING',manifest=dict(clause='X',direct=False))
                c.freeze_job_policy(make_job)
                self.assertEqual(make_job['manifest']['memory_guard'],'systemd-run')
                self.assertEqual(make_job['manifest']['resource_limits']['rss_limit_bytes'],2048)
                for bad in (text('unknown'),text('systemd-run',0),text(limit=-1)):
                    config.write_text(bad);c.poll_reload()
                    self.assertEqual(c.qos.nodes['node']['rss_limit_bytes'],2048)
                self.assertIn('rejected',(run/'reload-events.jsonl').read_text())
            finally:c.close()

    def test_scope_wraps_payload_inside_timeout_and_keeps_supervisor_outside(self):
        command=['python3','solve_process.py','run','--clause','X','--','timeout','30s','isarch','-T','1']
        guard=MemoryGuard(dict(memory_guard='systemd-run',binary_index=8,resource_limits={'rss_limit_bytes':4096}))
        wrapped=guard.wrap(command)
        self.assertEqual(wrapped[:8],command[:8])
        self.assertEqual(wrapped[8:11],['systemd-run','--user','--scope'])
        self.assertIn('MemoryMax=4096',wrapped);self.assertIn('MemorySwapMax=0',wrapped)
        self.assertEqual(wrapped[-3:],command[-3:])
        self.assertEqual(MemoryGuard({}).wrap(command),command)

    def test_scope_oom_evidence_and_live_property_update(self):
        guard=MemoryGuard(dict(memory_guard='systemd-run',binary_index=0,resource_limits={'rss_limit_bytes':4096}))
        with patch('scheduler.native.worker.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='Result=oom-kill\nControlGroup=\n',stderr='')) as call:
            self.assertTrue(guard.poll(final=True))
            guard.update_limit({'rss_limit_bytes':8192})
            self.assertTrue(any('MemoryMax=8192' in args.args[0] for args in call.call_args_list))
        clean=MemoryGuard(dict(memory_guard='systemd-run',binary_index=0,resource_limits={'rss_limit_bytes':4096}))
        with patch('scheduler.native.worker.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='Result=success\nControlGroup=\n',stderr='')):
            self.assertFalse(clean.poll(final=True))
            with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
                clean.path=Path(tmp)
                (clean.path/'memory.events').write_text('max 1\noom 1\noom_kill 1\n')
                self.assertTrue(clean.poll(final=True))

    def test_low_available_memory_and_host_oom_are_diagnostic_not_global_stop(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            log=Path(tmp)/'log';log.touch();summary=LogSummary(log)
            with patch('scheduler.native.worker.process_rss',return_value=1),patch('scheduler.native.worker.shutil.disk_usage',return_value=SimpleNamespace(free=100*1024**3)),patch('scheduler.native.worker.memory_state',return_value=(1024,99)):
                report=progress(Path(tmp),1,summary,dict(min_available_memory_bytes=20*1024**3,stop_on_oom=True))
                self.assertIsNone(report['problem'])
                self.assertEqual(report['memory_available_bytes'],1024)

    def test_rss_only_continues_but_solver_errors_still_stop(self):
        result=dict(return_code=137,execution_confirmed=True,rss_resource_terminated=True,
                    problem='本任务 RSS scope OOM',cancelled=True)
        self.assertTrue(rss_termination(result))
        self.assertEqual(outcome(result),'rss_resource_terminated')
        self.assertFalse(stops_batch(dict(result,outcome=outcome(result))))
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            c=Controller(Path(tmp),{'nodes':[]},Path(tmp))
            try:
                c.remote_event(dict(job_id='rss-job',attempt_id='attempt'),dict(progress=result))
                self.assertFalse((Path(tmp)/'stop').exists())
                self.assertFalse((Path(tmp)/'problem.json').exists())
            finally:c.close()
        for change in (dict(error_count=1),dict(problem='Poison'),dict(problem='合并遇到 SpeculativeRejectReason::UnknownExtern'),dict(summary={'unfinished-paths':1}),dict(execution_confirmed=False)):
            self.assertTrue(stops_batch(dict(result,**change)))
