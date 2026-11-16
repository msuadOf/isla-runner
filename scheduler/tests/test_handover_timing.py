"""用受控时钟复现认领后仍被旧租约截止拒绝的问题，不延长任务租约。"""
from contextlib import closing
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER,atomic_json,process_identity
from scheduler.native.controller import Controller
from scheduler.native.controller_handover import RUNTIME_FIELDS
from scheduler.native.handover import PROTOCOL,read


class ClaimDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=SCHEDULER.parent/'output')
        self.run=Path(self.tmp.name)
        node=dict(name='lab_remote',local=False,cpus=2,weight=1,priority=1)
        self.controller=Controller(self.run,dict(nodes=[node]),self.run)
        c=self.controller
        c.owned_nodes={'lab_remote'};c.owner_grace={'lab_remote':68}
        self.job=dict(job_id='job',attempt_id='attempt',node='lab_remote',manifest=dict(cores=1),
                      remote_manifest={},lease_seconds=8,last_renewal=101)
        c.jobs={'job':self.job};c.qos.reserve('job',1);c.state(self.job,'RUNNING')
        atomic_json(self.run/'driver.json',dict(pid=os.getpid(),start=process_identity(os.getpid())))
        atomic_json(self.run/'handover.json',dict(state='RELEASED',token='token',generation=1,
            run_id=c.identity.record['run_id'],old=dict(pid=99999999,start='gone'),
            deadline=108,request_deadline=120))
        atomic_json(self.run/'handover-checkpoint.json',dict(protocol=PROTOCOL,token='token',generation=1,
            config=c.config,resilience=c.resilience,owner_grace=c.owner_grace,nodes=c.qos.nodes,
            leases=c.qos.leases,last_dispatch=c.qos.last_dispatch,dispatch_policy=c.dispatch_policy,
            runtime={key:list(getattr(c,key)) if key=='owned_nodes' else getattr(c,key) for key in RUNTIME_FIELDS}))
        self.now=105

    def tearDown(self):
        self.controller.owned_nodes.clear();self.controller.close();self.tmp.cleanup()

    def restore(self,export_time=110):
        def observe(*args,**kwargs):
            self.assertLess(self.now,108,'首次认领必须在旧租约内')
            self.now=107
            return dict(attempt='same-attempt')
        def export(*args):self.now=export_time
        with patch('scheduler.native.controller_handover.time.monotonic',side_effect=lambda:self.now), \
             patch('scheduler.native.controller_handover.transport.owner',return_value={}), \
             patch('scheduler.native.controller_handover.transport.observe',side_effect=observe), \
             patch('scheduler.native.controller_handover.export_finals',side_effect=export):
            self.controller.restore_handover('token')

    def test_renewed_attempt_can_finish_claim_after_old_deadline(self):
        self.restore()
        self.assertEqual(self.job['lease_seconds'],8)
        self.assertEqual(read(self.run/'handover.json')['deadline'],120)

    def test_original_claim_deadline_is_not_extended_before_renewal(self):
        self.now=109
        with self.assertRaises(ValueError):self.restore()

    def test_export_cannot_outlive_the_renewed_attempt_lease(self):
        with self.assertRaisesRegex(RuntimeError,'导出期间超过租约'):self.restore(export_time=119)

    def test_request_deadline_still_limits_post_claim_export(self):
        with self.assertRaisesRegex(RuntimeError,'认领超出交接期限'):self.restore(export_time=121)


class StartupProgressTests(unittest.TestCase):
    def run_fixture(self,sequence):
        import test_handover as cases
        fixture=cases.HandoverProcessTests('runTest')
        fixture.startup_started=0
        now=[0];states=[[]]
        job=dict(job_id='job',attempt_id='attempt',node='lab_remote')
        fixture.state=lambda:states[0]
        def wait(predicate,seconds):
            self.assertEqual(seconds,90)
            for elapsed,state in sequence:
                now[0]=elapsed
                states[0]=[dict(job,state=state)] if state else []
                value=predicate()
                if value:return value
            self.fail('没有观察到期望结果')
        fixture.wait_for=wait
        from unittest.mock import mock_open
        with patch('time.monotonic',side_effect=lambda:now[0]),patch('pathlib.Path.open',mock_open()):
            return fixture.running()

    def test_real_stage_progress_can_exceed_old_total_startup_wait(self):
        result=self.run_fixture([(0,None),(20,'PREPARING'),(40,'WAITING'),(60,'RESERVED'),(80,'RUNNING')])
        self.assertEqual(result['state'],'RUNNING')

    def test_repeated_state_cannot_keep_startup_alive(self):
        with self.assertRaisesRegex(AssertionError,'连续30秒无进展'):
            self.run_fixture([(0,'RESERVED'),(31,'RESERVED')])


class SignalCompatibilityTests(unittest.TestCase):
    def test_missing_pidfd_uses_system_python_without_weakening_identity(self):
        import signal
        import subprocess
        from scheduler.native.durable import signal_identity
        child=subprocess.Popen(['/bin/sleep','20'])
        try:
            record=dict(pid=child.pid,start=process_identity(child.pid))
            with patch('scheduler.native.durable.os.pidfd_open',None,create=True):
                self.assertFalse(signal_identity(dict(record,start='wrong'),signal.SIGTERM))
                self.assertTrue(signal_identity(record,signal.SIGTERM))
            self.assertEqual(child.wait(timeout=5),-signal.SIGTERM)
        finally:
            if child.poll() is None:child.kill();child.wait()
