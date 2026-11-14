"""文件重读、逐项外限与最小状态视图；只用本机夹具。"""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, atomic_json
from scheduler.native.controller import Controller
from scheduler.native.queue import QueueState
from scheduler.scripts.run_remote import prepare_command

ENTRY = dict(id='A', clause='A', argv=['isarch', '-T', '1', '--clause=A'])


class QueueExtensionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.run = Path(self.tmp.name)
        node = dict(name='one', cpus=32, priority=1, weight=1, local=True,
                    work_dir=str(self.run/'node'), address='localhost', ssh_user='test')
        self.c = Controller(self.run, dict(nodes=[node], native=dict(dispatch_cooldown_seconds=0)), self.run)
        self.path = self.run/'queue.json'
        self.rows = [dict(ENTRY,id=n,clause=n) for n in ('A','B','C')]
        atomic_json(self.path,self.rows)
        self.c.queue_policy = dict(queue_file=str(self.path),templates=self.rows,entries={})
        for row in reversed(self.rows):
            name=row['id']
            self.c.jobs[name]=dict(job_id=name,attempt_id=name,state='WAITING',
                                  manifest=dict(entry_id=name,clause=name,cores=1))

    def tearDown(self):
        self.c.close(); self.tmp.cleanup()

    def dispatch(self):
        with patch('scheduler.native.controller.threading.Thread'), \
             patch.object(self.c.qos,'reserve',wraps=self.c.qos.reserve) as reserve:
            self.c.schedule()
        return [call.args[0] for call in reserve.call_args_list]

    def test_file_reorder_controls_waiting_jobs_without_driver_policy_update(self):
        atomic_json(self.path,[self.rows[1],self.rows[0],self.rows[2]])
        self.assertEqual(self.dispatch(),['B','A','C'])

    def test_file_priority_overrides_arrival_order_and_stable_file_order(self):
        atomic_json(self.path,[self.rows[1],self.rows[0],dict(self.rows[2],priority=9)])
        self.assertEqual(self.dispatch(),['C','B','A'])

    def test_deleted_waiting_entry_is_cancelled_before_reservation(self):
        atomic_json(self.path,[self.rows[2],self.rows[0]])
        self.assertEqual(self.dispatch(),['C','A'])
        self.assertEqual(self.c.jobs['B']['state'],'CANCELLED')

    def test_file_is_reread_before_each_reservation_in_one_schedule_call(self):
        reserve=self.c.qos.reserve
        def edit_after_first(job_id,cores):
            node=reserve(job_id,cores)
            if job_id=='A':atomic_json(self.path,[self.rows[0],self.rows[2]])
            return node
        with patch('scheduler.native.controller.threading.Thread'), \
             patch.object(self.c.qos,'reserve',side_effect=edit_after_first) as mock:
            self.c.schedule()
        self.assertEqual([call.args[0] for call in mock.call_args_list],['A','C'])
        self.assertEqual(self.c.jobs['B']['state'],'CANCELLED')

    def test_entry_timeout_is_inserted_with_common_fallback(self):
        supervisor=self.run/'solve_process.py';supervisor.touch()
        for extra,expected in [({},'120m'),({'timeout':'90m'},'90m')]:
            with self.subTest(extra=extra):
                command=prepare_command(dict(ENTRY,**extra),self.run,'120m',supervisor)
                self.assertEqual(command[command.index('--kill-after=30s')+1],expected)

    def test_unknown_metadata_remains_accepted(self):
        q=QueueState([dict(ENTRY,priorty=9,owner='T1')],lambda e:e)
        self.assertEqual(q.pending()[0]['priorty'],9)

    def test_status_records_current_queue_and_final_result(self):
        self.c.dispatch_paused=True
        self.c.schedule()
        atomic_json(self.path,[self.rows[0],self.rows[2]])
        self.c.finish(self.c.jobs['A'],dict(return_code=0,summary=dict(status='finished')))
        self.c.schedule()
        rows={r['id']:r for r in json.loads((self.run/'queue-status.json').read_text())}
        self.assertEqual({n:r['state'] for n,r in rows.items()},dict(A='finished',B='cancelled',C='queued'))
        self.assertEqual(rows['A']['result']['return_code'],0)
        self.assertEqual(rows['C']['node'],None)
