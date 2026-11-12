"""资源扫描须重试消失中的临时文件，但不能接受不完整计数或掩盖磁盘错误。"""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scheduler.native.common import SCHEDULER
from scheduler.native.worker import disk_usage


class StorageTests(unittest.TestCase):
    def test_vanishing_file_retries_the_whole_scan_without_counting_partial_output(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            path = Path(directory)
            partial = subprocess.CompletedProcess([], 1, '4096\troot\n',
                "du: cannot access 'root/progress.json.tmp': No such file or directory\n")
            complete = subprocess.CompletedProcess([], 0, '12288\troot\n', '')
            with patch('scheduler.native.worker.subprocess.run', side_effect=[partial, complete]) as run:
                self.assertEqual(disk_usage([path, path/'child']), 12288)
                self.assertEqual(run.call_count, 2)
                self.assertEqual(run.call_args.kwargs['env']['LC_ALL'], 'C')

    def test_permission_io_and_mixed_errors_stop_with_the_actual_diagnostic(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            for message in ['Permission denied', 'Input/output error',
                            "No such file or directory\ndu: cannot read directory 'root/private': Permission denied"]:
                with self.subTest(message=message):
                    failed = subprocess.CompletedProcess([], 1, '4096\troot\n', 'du: '+message+'\n')
                    with patch('scheduler.native.worker.subprocess.run', return_value=failed) as run:
                        with self.assertRaisesRegex(RuntimeError, 'Permission denied|Input/output error'):
                            disk_usage([directory])
                        self.assertEqual(run.call_count, 1)

    def test_persistently_changing_tree_stops_after_three_scans(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            failed = subprocess.CompletedProcess([], 1, '4096\troot\n',
                "du: cannot access 'root/tmp': No such file or directory\n")
            with patch('scheduler.native.worker.subprocess.run', return_value=failed) as run:
                with self.assertRaisesRegex(RuntimeError, 'No such file or directory'):
                    disk_usage([directory])
                self.assertEqual(run.call_count, 3)


class ResourceTransportTests(unittest.TestCase):
    def test_loaded_node_can_return_a_complete_report_after_thirty_seconds(self):
        from scheduler.native import transport
        child = unittest.mock.Mock()
        child.wait.return_value = 0
        timer = unittest.mock.Mock()
        created = {}

        def make_timer(seconds, callback):
            created.update(seconds=seconds, callback=callback)
            return timer

        def delayed_response(process):
            # 用逻辑时间复现满载节点30秒后返回，不让测试实际等待。
            if created['seconds'] <= 30:
                created['callback']()
                raise EOFError('资源查询被过短看门狗结束')
            return {'free_bytes': 100 * 1024**3, 'cache_bytes': 1234}

        with patch.object(transport, 'start', return_value=child), \
             patch.object(transport.threading, 'Timer', side_effect=make_timer), \
             patch.object(transport, 'response', side_effect=delayed_response), \
             patch.object(transport, 'close'):
            self.assertEqual(transport.usage({'name': 'loaded'}),
                             {'free_bytes': 100 * 1024**3, 'cache_bytes': 1234})
            child.kill.assert_not_called()
            timer.cancel.assert_called_once()
            timer.join.assert_called_once()

    def test_resource_deadline_remains_bounded_and_reports_its_actual_cause(self):
        from scheduler.native import transport
        child = unittest.mock.Mock()
        timer = unittest.mock.Mock()
        created = {}

        def make_timer(seconds, callback):
            self.assertLessEqual(seconds, 60)
            created.update(callback=callback)
            return timer

        def timeout_response(process):
            created['callback']()
            raise EOFError('worker连接结束')

        with patch.object(transport, 'start', return_value=child), \
             patch.object(transport.threading, 'Timer', side_effect=make_timer), \
             patch.object(transport, 'response', side_effect=timeout_response), \
             patch.object(transport, 'close'):
            with self.assertRaisesRegex(TimeoutError, '资源查询.*60秒'):
                transport.usage({'name': 'loaded'})
            child.kill.assert_called_once()


class UsagePhaseTests(unittest.TestCase):
    def test_timeout_identifies_the_last_worker_phase(self):
        from scheduler.native import transport
        child = unittest.mock.Mock()
        timer = unittest.mock.Mock()
        callbacks = {}
        def timer_for(seconds, callback):
            callbacks['expire'] = callback
            return timer
        replies = iter([{'usage_phase': '读取可用空间'}, {'usage_phase': 'du完整缓存扫描'}])
        def response(process):
            try:
                return next(replies)
            except StopIteration:
                callbacks['expire']()
                raise EOFError('查询结束')
        with patch.object(transport, 'start', return_value=child), \
             patch.object(transport.threading, 'Timer', side_effect=timer_for), \
             patch.object(transport, 'response', side_effect=response), \
             patch.object(transport, 'close'):
            with self.assertRaisesRegex(TimeoutError, 'du完整缓存扫描'):
                transport.usage({'name': 'loaded'})

    def test_du_has_its_own_bound_so_an_ssh_timeout_does_not_leave_unbounded_scans(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            def stalled_scan(argv, **kwargs):
                self.assertGreater(kwargs['timeout'], 0)
                self.assertLessEqual(kwargs['timeout'], 45)
                raise subprocess.TimeoutExpired(argv, kwargs['timeout'])
            with patch('scheduler.native.worker.subprocess.run', side_effect=stalled_scan):
                with self.assertRaisesRegex(TimeoutError, 'du.*45秒'):
                    disk_usage([directory])
