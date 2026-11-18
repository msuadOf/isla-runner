"""停写保护以实际运行期间观察到的字节增长计时，不使用排队日志mtime。"""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER
from scheduler.native.stop_policy import stop_on_progress
from scheduler.native.worker import LogSummary, progress
from scheduler.scripts.run_remote import outcome, stops_batch


class LogLivenessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.cwd = Path(self.tmp.name)
        self.log = self.cwd / 'queued-console.log'
        self.log.touch()
        os.utime(self.log, (1, 1))

    def tearDown(self):
        self.tmp.cleanup()

    def report(self, summary, now, rss=0, *, limits=None, free_gib=100, **progress_options):
        with patch('scheduler.native.worker.time.monotonic', return_value=now), \
             patch('scheduler.native.worker.process_rss', return_value=rss), \
             patch('scheduler.native.worker.shutil.disk_usage', return_value=SimpleNamespace(free=free_gib*1024**3)):
            return progress(self.cwd, 123, summary, limits, **progress_options)

    def test_queued_old_empty_file_does_not_count_as_stalled(self):
        report = self.report(LogSummary(self.log), 100)
        self.assertIsNone(report['problem'])

    def test_started_but_never_written_log_is_left_to_the_external_deadline(self):
        summary = LogSummary(self.log, started=100)
        report = self.report(summary, 3000)
        self.assertIsNone(report['problem'])
        self.assertIsNone(report['log_idle_seconds'])
        self.assertEqual(report['running_seconds'], 2900)

    def test_default_silence_is_measured_without_terminating(self):
        summary = LogSummary(self.log, started=100)
        self.log.write_text('first\n')
        self.report(summary, 101)
        report = self.report(summary, 1902)
        self.assertEqual(report['log_idle_seconds'], 1801)
        self.assertIsNone(report['problem'])
        self.assertFalse(stop_on_progress(report))

    def test_explicit_stall_limit_still_terminates_after_observed_output(self):
        summary = LogSummary(self.log, started=100)
        limits = {'log_stall_seconds': 1800}
        self.log.write_text('partial output without newline')
        os.utime(self.log, (1, 1))
        first = self.report(summary, 101, limits=limits)
        self.assertIsNone(first['problem'])
        self.assertEqual(first['log_idle_seconds'], 0)
        self.assertIsNone(self.report(summary, 1901, limits=limits)['problem'])
        report = self.report(summary, 1902, limits=limits)
        self.assertEqual(report['problem'], '日志超过 30 分钟未更新')
        self.assertTrue(stop_on_progress(report, continue_on_error=True))

    def test_low_disk_warns_without_masking_a_write_failure(self):
        summary = LogSummary(self.log, started=100)
        self.assertIn('10GiB', self.report(summary, 101, free_gib=9)['problem'])
        report = self.report(summary, 102, free_gib=9, storage_threshold_action='warn')
        self.assertIn('10GiB', report['storage_warning'])
        self.assertIsNone(report['problem'])
        self.assertFalse(stop_on_progress(report))

        self.log.write_text('Error: Os { code: 28, kind: StorageFull, message: "No space left on device" }\n')
        report = self.report(summary, 103, free_gib=9, storage_threshold_action='warn')
        self.assertIn('No space left on device', report['infrastructure_error'])
        self.assertTrue(stop_on_progress(report, continue_on_error=True))
        result = dict(summary.result(), return_code=1, execution_confirmed=True)
        result['outcome'] = outcome(result)
        self.assertTrue(stops_batch(result, continue_on_timeout=True, continue_on_error=True))

    def test_new_bytes_reset_activity_even_when_wall_clock_or_mtime_are_old(self):
        summary = LogSummary(self.log, started=100)
        self.log.write_text('first\n')
        self.report(summary, 101)
        with self.log.open('a') as stream:
            stream.write('new partial bytes')
        os.utime(self.log, (1, 1))
        report = self.report(summary, 1902)
        self.assertIsNone(report['problem'])
        self.assertEqual(report['log_idle_seconds'], 0)
        self.assertEqual(self.report(summary, 1912)['log_idle_seconds'], 10)

    def test_empty_log_does_not_disable_the_rss_guard(self):
        self.assertEqual(self.report(LogSummary(self.log), 100, 33*1024**3)['problem'],
                         '本任务 RSS 超过 32GiB')
