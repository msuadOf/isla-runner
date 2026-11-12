"""完整 controller 故障注入：真实短任务、两节点、一次最终 clause 结果。"""
import json
import sys
import threading
import time
import unittest
from unittest.mock import patch

import test_direct as direct
from scheduler.native import transport
from scheduler.native.common import atomic_json
from scheduler.native.controller import Controller


class ResilientDispatchTests(unittest.TestCase):
    setUp=direct.DirectTests.setUp
    tearDown=direct.DirectTests.tearDown

    def dispatch(self, fail_observe=False, fail_first_owner=False):
        nodes=[dict(name=n,local=False,work_dir=str(self.base/n),cpus=32,weight=1,priority=p)
               for n,p in [('first',100),('second',50)]]
        run=self.base/'control';run.mkdir()
        c=Controller(run,dict(nodes=nodes,native=dict(resilience=dict(grace_seconds=3,
            preflight_attempts=2,preflight_timeout=2,retry_backoff=.02,probe_interval=.2,rpc_timeout=2))),self.base)
        self.program.write_text(self.program.read_text().replace("print('plain line', flush=True)",
                "import time; time.sleep(.8); print('plain line', flush=True)"))
        owner=transport.owner;observe=transport.observe
        failures=[];replies=[];codes=[];owner_reports={}
        def injected_owner(node,*args,**kwargs):
            if fail_first_owner and node['name']=='first' and not failures:
                failures.append('owner')
                raise TimeoutError('injected handshake timeout')
            return owner_reports[node['name']]
        def injected_observe(node,*args,**kwargs):
            if fail_observe and node['name']=='first':
                if not (run/'jobs/job/result.json').exists():
                    failures.append('observe')
                    raise OSError('injected disconnect')
            reply=observe(node,*args,**kwargs)
            replies.append(reply)
            return reply
        def serve():
            codes.append(c.serve())
        with patch.object(transport,'command',return_value=[sys.executable,'-u','-c',transport.SOURCE]):
            # 真实 owner 先顺序取得；恢复阶段注入握手结果，避免把子秒进程启动速度当网络故障。
            for node in nodes:
                owner_reports[node['name']]=owner(node,c.session,63,timeout=3)
            with patch.object(transport,'owner',side_effect=injected_owner), \
                    patch.object(transport,'observe',side_effect=injected_observe):
                thread=threading.Thread(target=serve);thread.start()
                try:
                    deadline=time.monotonic()+25
                    while not all(n['online'] for n in c.qos.nodes.values()) and time.monotonic()<deadline:
                        time.sleep(.03)
                    atomic_json(run/'requests/job.json',dict(argv=self.argv,cwd=str(self.cwd),direct=True))
                    result_path=run/'jobs/job/result.json'
                    while not result_path.exists() and time.monotonic()<deadline:
                        time.sleep(.03)
                    diagnostics = {p.name:p.read_text() for p in [*run.glob('*.json'), run/'infrastructure-events.jsonl'] if p.name != 'state.sqlite'}
                    self.assertTrue(result_path.exists(),diagnostics)
                    result=json.loads(result_path.read_text())
                    self.assertEqual(result['return_code'],0,dict(result=result, diagnostics=diagnostics))
                    self.assertEqual(result['summary']['status'],'finished')
                    if fail_observe:
                        self.assertEqual(result['node'],'second')
                        old=list((run/'jobs/job/attempts').glob('*/state.json'))
                        self.assertEqual(sum(json.loads(p.read_text())['state']=='LOST' for p in old),1)
                        # 让隔离节点恢复取回清理证据；它不能覆盖 job 最终结果。
                        deadline=time.monotonic()+3
                        while c.retired and time.monotonic()<deadline:
                            time.sleep(.05)
                        self.assertFalse(c.retired)
                        self.assertEqual(json.loads(result_path.read_text()),result)
                    self.assertFalse((run/'problem.json').exists())
                    self.assertEqual(c.qos.nodes['first']['reserved'],0)
                    self.assertEqual(c.qos.nodes['second']['reserved'],0)
                finally:
                    (run/'stop').touch();thread.join(timeout=8);c.close()
                self.assertFalse(thread.is_alive())
            return run,failures

    def test_attempt_lost_requeues_to_healthy_node_and_late_result_is_not_recounted(self):
        run,failures=self.dispatch(fail_observe=True)
        self.assertIn('observe',failures)
        self.assertEqual(len(list((run/'jobs').glob('*/result.json'))),1)

    def test_handshake_timeout_retries_while_other_node_finishes(self):
        run,failures=self.dispatch(fail_first_owner=True)
        self.assertEqual(failures,['owner'])
        events=[json.loads(line)['event'] for line in (run/'infrastructure-events.jsonl').read_text().splitlines()]
        self.assertIn('preflight_retry',events)
        self.assertIn('node_recovered',events)
