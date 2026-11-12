"""热重载的事务、节点 drain、坏配置回退和派发边界。"""
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, atomic_json, load_config
from scheduler.native.controller import Controller
from scheduler.native.hotreload import FilePoller, EventLog, limits_for


class HotReloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime');self.run=Path(self.tmp.name)
        self.node=dict(name='one',cpus=32,priority=1,weight=1,local=True,
                       work_dir=str(self.run/'node'),address='localhost',ssh_user='test')
        self.config=dict(nodes=[self.node],native={})
        self.c=Controller(self.run,copy.deepcopy(self.config),self.run)
    def tearDown(self):self.c.close();self.tmp.cleanup()

    def test_reload_node_changes_keeps_running_lease_and_drains_removed_node(self):
        c=self.c;c.qos.reserve('active',16)
        revised=copy.deepcopy(self.config);revised['nodes']=[dict(self.node,name='two',work_dir=str(self.run/'two'))]
        with patch.object(c,'start_node_monitor') as start:
            c.reload_config(revised)
        self.assertTrue(c.qos.nodes['one']['draining'])
        self.assertEqual(c.qos.nodes['one']['reserved'],16)
        self.assertFalse(c.qos.nodes['two']['online'])
        start.assert_called_once()
        self.assertIsNone(c.qos.reserve('new',1))
        self.assertFalse((self.run/'stop').exists())

    def test_immutable_endpoint_rejects_entire_revision_including_priority(self):
        revised=copy.deepcopy(self.config);revised['nodes'][0].update(priority=200,address='elsewhere')
        with self.assertRaisesRegex(ValueError,'address'):self.c.reload_config(revised)
        self.assertEqual(self.c.qos.nodes['one']['priority'],1)
        self.assertEqual(self.c.config,self.config)

    def test_reload_and_reservation_share_lock_no_lease_lost(self):
        c=self.c
        revised=copy.deepcopy(self.config);revised['nodes'][0].update(priority=7,reserved_cores=4)
        done=threading.Event()
        with c.lock:
            worker=threading.Thread(target=lambda:(c.reload_config(revised),done.set()));worker.start()
            self.assertFalse(done.wait(.02))
            self.assertEqual(c.qos.reserve('active',16),'one')
        worker.join(2)
        self.assertTrue(done.is_set());self.assertIn('active',c.qos.leases)
        self.assertEqual(c.qos.nodes['one']['reserved'],16)

    def test_bad_file_is_logged_once_and_last_valid_value_is_kept(self):
        events=EventLog(self.run,'test');watch=FilePoller(events);path=self.run/'control.json';accepted=[]
        atomic_json(path,dict(paused=True,updated_by='operator'))
        watch.poll(path,json.loads,accepted.append)
        path.write_text('{bad');watch.poll(path,json.loads,accepted.append);watch.poll(path,json.loads,accepted.append)
        self.assertEqual(len(accepted),1)
        atomic_json(path,dict(paused=False));watch.poll(path,json.loads,accepted.append)
        self.assertFalse(accepted[-1]['paused'])
        records=[json.loads(s) for s in (self.run/'reload-events.jsonl').read_text().splitlines()]
        self.assertEqual([r['status'] for r in records],['applied','rejected','applied'])
        self.assertIn('file_uid',records[0]);self.assertIn('changes',records[2])

    def test_rss_default_clause_and_job_override_without_changing_global_config(self):
        policy=dict(default=dict(rss_limit_bytes=32),clauses={'VVMTYPE':dict(rss_limit_bytes=96)},
                    jobs={'special':dict(rss_limit_bytes=128)})
        self.assertEqual(limits_for(policy,'VVMTYPE','x')['rss_limit_bytes'],96)
        self.assertEqual(limits_for(policy,'VVMTYPE','special')['rss_limit_bytes'],128)
        self.assertEqual(limits_for(policy,'OTHER','x')['rss_limit_bytes'],32)
        self.assertEqual(policy['default']['rss_limit_bytes'],32)

    def test_pause_only_blocks_new_dispatch_and_cancel_is_explicit(self):
        c=self.c
        c.jobs['waiting']=dict(job_id='waiting',attempt_id='a',manifest={'cores':1},state='WAITING')
        c.apply_control(dict(paused=True));c.schedule()
        self.assertEqual(c.jobs['waiting']['state'],'WAITING')
        c.apply_control(dict(paused=False,cancel=['waiting']));c.schedule()
        self.assertEqual(c.jobs['waiting']['state'],'CANCELLED')

    def test_wall_time_is_frozen_for_running_job_but_waiting_job_uses_new_value(self):
        c=self.c
        manifest=dict(direct=True,original_argv=['python3','supervisor','run','--clause','X','--','timeout','10s','isarch'],
                      binary_index=8,clause='X',cores=1)
        waiting=dict(job_id='wait',attempt_id='a',manifest=copy.deepcopy(manifest),state='WAITING')
        running=dict(job_id='run',attempt_id='b',manifest=copy.deepcopy(manifest),state='RUNNING')
        c.jobs.update(wait=waiting,run=running);c.wall_timeout_seconds=30
        c.freeze_job_policy(waiting)
        self.assertEqual(waiting['manifest']['original_argv'][7],'30s')
        self.assertEqual(running['manifest']['original_argv'][7],'10s')

    def test_drained_node_releases_owner_only_after_lease_finishes(self):
        c=self.c;c.qos.reserve('job',16);c.qos.nodes['one']['draining']=True
        c.owned_nodes.add('one')
        with patch('scheduler.native.live.transport.rpc') as rpc:
            c.retire_drained();rpc.assert_not_called()
            c.qos.release('job');c.retire_drained()
            for thread in c.drain_threads:thread.join(2)
            self.assertTrue(c.qos.nodes['one']['drained'])
            self.assertFalse(c.qos.nodes['one']['online'])
            rpc.assert_called_once()

    def test_pause_file_override_survives_nodes_config_reload(self):
        self.c.apply_control(dict(paused=True))
        self.c.reload_config(copy.deepcopy(self.config))
        self.assertTrue(self.c.dispatch_paused)

    def test_resource_job_override_accepts_stable_queue_id(self):
        self.c.resource_overrides=dict(jobs={'entry-A':dict(rss_limit_bytes=96)})
        job=dict(job_id='uuid-A',manifest=dict(clause='A',direct=True,entry_id='entry-A'))
        self.assertEqual(self.c.effective_limits(job)['rss_limit_bytes'],96)

    def test_bad_policy_is_rejected_even_before_first_job(self):
        self.c.config['native']['direct_resource_limits']=dict(rss_limit_bytes=0,min_available_memory_bytes=20)
        previous=dict(self.c.resource_overrides)
        with self.assertRaises(ValueError):self.c.apply_resource_policy(dict(default=dict(min_available_memory_bytes=0)))
        self.assertEqual(self.c.resource_overrides,previous)
