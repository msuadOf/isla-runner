"""队列状态区分任务结束原因；执行器的终止标记不等于用户取消。"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import uuid

from scheduler.native.controller import Controller


class QueueStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        self.c = Controller(self.run, dict(nodes=[]), self.run)
        self.entry = dict(id='A', clause='A')
        self.c.queue_history = dict(A=self.entry)

    def tearDown(self):
        self.c.close()
        self.tmp.cleanup()

    def snapshot(self, result, *, release=True):
        # 每个输入代表独立任务，使用唯一的队列和任务身份。
        self.job_id = uuid.uuid4().hex
        entry_id = 'entry-' + self.job_id
        self.c.queue_history = {entry_id: dict(self.entry, id=entry_id)}
        job = dict(job_id=self.job_id, state='RUNNING', manifest=dict(entry_id=entry_id))
        if not release:
            self.c.qos.nodes['one'] = {}
            job['node'] = 'one'
        self.c.jobs = {self.job_id: job}
        self.c.finish(job, result, release=release)
        return json.loads((self.run/'queue-status.json').read_text())[0]

    def test_solver_error_terminated_by_guard_is_finished_error(self):
        row = self.snapshot(dict(return_code=143, cancelled=True, error_count=1,
                                 problem='执行错误: SMT timeout'))
        self.assertEqual(row['state'], 'finished')
        self.assertEqual((row['outcome'], row['return_code']), ('error', 143))
        # 只改观察视图，保留执行器结果和内部状态以维持原停止策略。
        self.assertTrue(row['result']['cancelled'])
        self.assertEqual(self.c.jobs[self.job_id]['state'], 'CANCELLED')

    def test_success_and_nonzero_exit_are_finished(self):
        for code, outcome in [(0, 'success'), (1, 'error'), (127, 'error'), (143, 'error')]:
            with self.subTest(code=code):
                row = self.snapshot(dict(return_code=code))
                self.assertEqual((row['state'], row['outcome'], row['return_code']),
                                 ('finished', outcome, code))

    def test_wall_timeout_requires_evidence_for_143(self):
        for result in [dict(return_code=124), dict(return_code=143, timed_out=True, cancelled=True)]:
            with self.subTest(result=result):
                row = self.snapshot(result)
                self.assertEqual((row['state'], row['outcome'], row['return_code']),
                                 ('finished', 'timeout', result['return_code']))

    def test_partial_resource_and_sample_errors_override_cancelled_flag(self):
        for fields in [dict(summary={'smt-timeouts': 1}), dict(summary={'unfinished-paths': 1}),
                       dict(summary={'status': 'partial'}), dict(errors=['panicked at failure']),
                       dict(rss_resource_terminated=True, problem='本任务 RSS 上限触发'),
                       dict(infrastructure_error='退出证据缺失'),
                       dict(sample_report=dict(completed=True, unaccepted_sample_ids=[1]))]:
            with self.subTest(fields=fields):
                row = self.snapshot(dict(return_code=143, cancelled=True, **fields))
                self.assertEqual((row['state'], row['outcome']), ('finished', 'error'))

    def test_panic_and_explicit_solver_drop_override_cancelled_flag(self):
        for code in (66, 101, 134, -6):
            with self.subTest(code=code):
                row = self.snapshot(dict(return_code=code, cancelled=True))
                self.assertEqual((row['state'], row['outcome']), ('finished', 'error'))

    def test_actual_cancellation_retains_code(self):
        for code in (130, 143):
            with self.subTest(code=code):
                row = self.snapshot(dict(return_code=code, cancelled=True))
                self.assertEqual((row['state'], row['outcome'], row['return_code']),
                                 ('cancelled', 'cancelled', code))

    def test_unknown_exit_is_error_and_keeps_internal_unknown(self):
        row = self.snapshot(dict(return_code=125, cancelled=True), release=False)
        self.assertEqual((row['state'], row['outcome']), ('finished', 'error'))
        self.assertFalse(row['result']['execution_confirmed'])
        self.assertEqual(self.c.jobs[self.job_id]['state'], 'UNKNOWN')

    def test_pending_running_and_unsubmitted_cancellation(self):
        self.c.queue_history.update(B=dict(id='B', cancel=True), C=dict(id='C'))
        self.c.jobs['job'] = dict(job_id='job', state='RUNNING', manifest=dict(entry_id='A'))
        self.c.write_queue_status(dict(A=self.entry, B=dict(id='B', cancel=True)))
        rows = {r['id']: r for r in json.loads((self.run/'queue-status.json').read_text())}
        self.assertEqual((rows['A']['state'], rows['A']['outcome'], rows['A']['return_code']),
                         ('running', None, None))
        for name in ('B', 'C'):
            self.assertEqual((rows[name]['state'], rows[name]['outcome'], rows[name]['return_code']),
                             ('cancelled', 'cancelled', None))
        self.c.jobs.clear()
        self.c.write_queue_status(dict(A=self.entry))
        row = json.loads((self.run/'queue-status.json').read_text())[0]
        self.assertEqual((row['state'], row['outcome'], row['return_code']), ('queued', None, None))

    def test_later_stop_does_not_change_completed_outcome_or_result(self):
        self.snapshot(dict(return_code=1, cancelled=False))
        before = copy.deepcopy(self.c.jobs[self.job_id])
        self.c.stopping = True
        self.c.write_queue_status({})
        row = json.loads((self.run/'queue-status.json').read_text())[0]
        self.assertEqual((row['state'], row['outcome']), ('finished', 'error'))
        self.assertEqual(self.c.jobs[self.job_id], before)
