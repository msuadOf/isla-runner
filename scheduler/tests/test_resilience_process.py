"""真实短监督器＋独立临时节点；断开 RPC 不触碰生产 SSH／owner。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
import uuid
from unittest.mock import patch

from scheduler.native import transport
from scheduler.native.common import process_identity
import test_native_lifecycle as lifecycle


class ResilientProcessTests(unittest.TestCase):
    setUp = lifecycle.WorkerLifecycleTests.setUp
    request = lifecycle.WorkerLifecycleTests.request

    def tearDown(self):
        for path in (self.base/'node/native/jobs').glob('*/attempt-*/accepted.json'):
            request=json.loads(path.read_text())
            try:
                transport.observe(self.node,request['job_id'],request['attempt_id'],True,timeout=2)
            except Exception:
                pass
        try:
            transport.rpc(self.node,dict(action='release-owner',session='session'),timeout=2)
        finally:
            self.tmp.cleanup()

    def start(self, seconds=1, program=None):
        self.program.write_text(program or '#!/usr/bin/env python3\nimport time\nprint("started",flush=True)\ntime.sleep(.7)\n')
        request=self.request()
        request.update(session='session',lease_seconds=seconds)
        transport.owner(self.node,'session',5,timeout=2)
        transport.rpc(self.node,dict(request,action='launch'),timeout=2)
        return request

    def until_result(self,request,cancel=False):
        deadline=time.monotonic()+6
        while time.monotonic()<deadline:
            reply=transport.observe(self.node,request['job_id'],request['attempt_id'],cancel,timeout=2)
            if 'result' in reply:
                return reply['result']
            time.sleep(.05)
        self.fail('短监督器没有完成')

    def test_connection_loss_and_owner_reconnect_keep_single_execution(self):
        request=self.start(seconds=2)
        # launch RPC 已退出，没有持有任务控制流；稍后重新 owner／observe。
        time.sleep(.2)
        transport.owner(self.node,'session',5,timeout=2)
        transport.rpc(self.node,dict(request,action='launch'),timeout=2)
        result=self.until_result(request)
        self.assertEqual(result['return_code'],0,result)
        self.assertTrue(result['execution_confirmed'])
        self.assertEqual(len(list((self.base/'node/native/jobs'/request['job_id']).glob('attempt-*'))),1)
        self.assertEqual(__import__('base64').b64decode(result['tail']).count(b'started'),1)

    def test_launch_reply_lost_after_detach_still_finishes_once(self):
        self.program.write_text('#!/usr/bin/env python3\nimport time\nprint("started",flush=True)\ntime.sleep(.7)\n')
        request=self.request()
        request.update(session='session',lease_seconds=3)
        transport.owner(self.node,'session',5,timeout=2)
        # 只延迟 launch 父进程的确认；fork 出的 worker 仍执行原路径。
        source=transport.SOURCE.replace('        emit(dict(accepted=True, attempt=str(attempt)))',
            '        time.sleep(10)\n        emit(dict(accepted=True, attempt=str(attempt)))')
        self.assertNotEqual(source,transport.SOURCE)
        with patch.object(transport,'command',return_value=[sys.executable,'-u','-c',source]):
            with self.assertRaises(TimeoutError):
                transport.rpc(self.node,dict(request,action='launch'),timeout=1)
        result=self.until_result(request)
        self.assertEqual(result['return_code'],0,result)
        self.assertTrue(result['execution_confirmed'])
        self.assertEqual(__import__('base64').b64decode(result['tail']).count(b'started'),1)

    def test_expired_detached_lease_cleans_descendants_and_is_infrastructure(self):
        request=self.start(seconds=.2,program='#!/usr/bin/env python3\nimport time\nprint("started",flush=True)\ntime.sleep(15)\n')
        time.sleep(.7)
        result=self.until_result(request)
        self.assertEqual(result['return_code'],143,result)
        self.assertTrue(result['infrastructure_lost'])
        self.assertTrue(result['execution_confirmed'])
        self.assertIsNone(process_identity(next(iter(result['evidence'].values()))['timeout_pid']))

    def test_explicit_cancel_is_not_infrastructure_loss(self):
        request=self.start(seconds=3,program='#!/usr/bin/env python3\nimport time\nprint("started",flush=True)\ntime.sleep(15)\n')
        result=self.until_result(request,cancel=True)
        self.assertEqual(result['return_code'],143,result)
        self.assertFalse(result.get('infrastructure_lost'))
        self.assertTrue(result['execution_confirmed'])

    def test_another_controller_is_excluded_and_owner_released_for_next_run(self):
        transport.owner(self.node,'session',5,timeout=2)
        with self.assertRaises(RuntimeError):
            transport.owner(self.node,'other',5,timeout=2)
        transport.rpc(self.node,dict(action='release-owner',session='session'),timeout=2)
        transport.owner(self.node,'other',.3,timeout=2)

    def test_partial_json_response_obeys_deadline(self):
        source='import os,time; os.read(0,65536); os.write(1,b"{"); time.sleep(10)'
        with patch.object(transport,'command',return_value=[sys.executable,'-c',source]):
            started=time.monotonic()
            with self.assertRaises(TimeoutError):
                transport.rpc(self.node,dict(action='owner'),timeout=.1)
            self.assertLess(time.monotonic()-started,1)

    def test_request_write_also_obeys_rpc_deadline(self):
        source='import time; time.sleep(10)'
        with patch.object(transport,'command',return_value=[sys.executable,'-c',source]):
            started=time.monotonic()
            with self.assertRaises(TimeoutError):
                transport.rpc(self.node,dict(action='owner',payload='x'*1000000),timeout=.1)
            self.assertLess(time.monotonic()-started,1)

    def test_observe_includes_bounded_incremental_log(self):
        request=self.start(seconds=2,program='#!/usr/bin/env python3\nimport time\nprint("live-output",flush=True)\ntime.sleep(1)\n')
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            reply=transport.observe(self.node,request['job_id'],request['attempt_id'],timeout=2,log_offset=0)
            if reply.get('log'):
                self.assertIn(b'live-output',__import__('base64').b64decode(reply['log']))
                self.assertLessEqual(len(__import__('base64').b64decode(reply['log'])),4096)
                break
            time.sleep(.05)
        else:
            self.fail('缺少实时日志')
        self.until_result(request)
