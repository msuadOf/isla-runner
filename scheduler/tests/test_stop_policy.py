"""合并拒绝只观察，外限超时可继续；执行错误仍全停。"""
import json
from pathlib import Path
import tempfile
import unittest

from scheduler.native.common import SCHEDULER
from scheduler.native.worker import LogSummary
from scheduler.scripts import run_remote


class StopPolicyTests(unittest.TestCase):
    def test_merge_rejections_remain_visible_without_becoming_a_problem(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            log = Path(directory) / 'log'
            stats = {'failures': 100, 'failure_reasons': {'SpeculativeRejectReason::IncompatibleState': 80,
                     'SpeculativeRejectReason::HasBackEdge': 60, 'SpeculativeRejectReason::RetryOperand': 70}}
            log.write_text('[MERGE_STATS_SNAPSHOT] ' + json.dumps(stats) + '\n')
            summary = LogSummary(log)
            summary.update()
            self.assertIsNone(summary.result()['problem'])
            self.assertEqual(summary.result()['snapshots']['MERGE_STATS_SNAPSHOT'], stats)

    def test_unknown_extern_and_panic_remain_fatal(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            log = Path(directory) / 'log'
            for line in ['panicked at failure', '[MERGE_STATS_SNAPSHOT] {"failure_reasons":{"SpeculativeRejectReason::UnknownExtern":1}}',
                         '[ARM_UNSUPPORTED_SNAPSHOT] {"reason_counts":{"SpeculativeRejectReason::UnknownExtern":1}}']:
                with self.subTest(line=line):
                    log.write_text(line + '\n')
                    summary = LogSummary(log)
                    summary.update()
                    self.assertIsNotNone(summary.result()['problem'])

    def test_only_verified_external_timeout_is_nonfatal_when_enabled(self):
        timeout = dict(outcome='timeout', return_code=124, timed_out=True, execution_confirmed=True)
        self.assertTrue(run_remote.stops_batch(timeout, False))
        self.assertFalse(run_remote.stops_batch(timeout, True))
        for change in [dict(problem='磁盘不足'), dict(error_count=1), dict(execution_confirmed=False),
                       dict(summary={'unfinished-paths': 1}), dict(outcome='partial'),
                       dict(return_code=1), dict(cancelled=True), dict(timed_out=False)]:
            with self.subTest(change=change):
                self.assertTrue(run_remote.stops_batch(dict(timeout, **change), True))
        self.assertFalse(run_remote.stops_batch(dict(outcome='interrupted', return_code=143,
                         cancelled=True, execution_confirmed=True), True))
        self.assertTrue(run_remote.stops_batch(dict(outcome='error', return_code=143,
                        problem='Poison', execution_confirmed=True), True))
