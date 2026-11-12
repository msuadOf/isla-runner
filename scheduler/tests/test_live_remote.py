"""远端通道用独立本机节点模拟，热阈值经 observe 送达运行中的 worker。"""
import time
import unittest
from scheduler.native import transport
import test_resilience_process as resilience

class RemotePolicyTests(unittest.TestCase):
    setUp=resilience.ResilientProcessTests.setUp
    tearDown=resilience.ResilientProcessTests.tearDown
    request=resilience.ResilientProcessTests.request

    def test_running_detached_worker_applies_rss_policy_and_keeps_resource_reason(self):
        self.program.write_text('#!/usr/bin/env python3\nimport time\nprint("started",flush=True)\ntime.sleep(15)\n')
        request=self.request();request.update(session='session',lease_seconds=10)
        request['manifest'].update(direct=True,clause='TEST')
        transport.owner(self.node,'session',15,timeout=3)
        transport.rpc(self.node,dict(request,action='launch'),timeout=3)
        deadline=time.monotonic()+12;observed=False
        while time.monotonic()<deadline:
            reply=transport.observe(self.node,request['job_id'],request['attempt_id'],timeout=3,
                resource_policy=dict(revision=5,resource_limits=dict(rss_limit_bytes=1)))
            if reply.get('progress',{}).get('resource_policy_revision')==5:observed=True
            if 'result' in reply:
                self.assertTrue(observed or 'RSS' in reply['result'].get('problem',''))
                self.assertIn('RSS',reply['result']['problem']);self.assertTrue(reply['result']['execution_confirmed'])
                return
            time.sleep(.1)
        self.fail('资源热更后任务没有按新阈值结束')
