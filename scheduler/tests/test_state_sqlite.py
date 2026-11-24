"""用独立临时目录验证状态库竞争和 owner 占用诊断。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import fcntl
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from scheduler.native.common import SCHEDULER, atomic_json
from scheduler.native.controller import Controller
from scheduler.native.handover import export_driver_result, read
from scheduler.native.worker import resilient_owner


class StateSqliteTests(unittest.TestCase):
    def setUp(self):
        output = SCHEDULER.parent / 'output'
        output.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=output)
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)
        self.path = self.run / 'state.sqlite'

    def test_second_connection_waits_for_the_writer(self):
        from scheduler.native.state import open_state

        waiting = threading.Event()
        with ThreadPoolExecutor(max_workers=1) as pool, closing(open_state(self.path)) as first:
            def write():
                with closing(open_state(self.path)) as second, second:
                    self.assertEqual(second.execute('PRAGMA busy_timeout').fetchone()[0], 30000)
                    self.assertEqual(second.execute('PRAGMA journal_mode').fetchone()[0], 'wal')
                    self.assertEqual(second.execute('PRAGMA synchronous').fetchone()[0], 1)
                    waiting.set()
                    second.execute('INSERT INTO example VALUES (2)')

            first.execute('CREATE TABLE example(value)')
            with first:
                first.execute('INSERT INTO example VALUES (1)')
                result = pool.submit(write)
                self.assertTrue(waiting.wait(2))
                with self.assertRaises(TimeoutError):
                    result.result(timeout=.2)
            result.result(timeout=3)
            self.assertEqual(first.execute('SELECT value FROM example ORDER BY value').fetchall(), [(1,), (2,)])

    def test_driver_can_export_while_controller_has_a_write_transaction(self):
        controller = Controller(self.run, dict(nodes=[]), self.run)
        self.addCleanup(controller.close)
        with ThreadPoolExecutor(max_workers=1) as pool:
            with controller.lock, controller.db:
                controller.db.execute('INSERT INTO events VALUES (?, ?, ?)', ('job', 'WAITING', 0))
                future = pool.submit(export_driver_result, self.run, 'job', {'return_code': 0})
                with self.assertRaises(TimeoutError):
                    future.result(timeout=2)
            future.result(timeout=3)
        self.assertEqual(read(self.run / 'results.jsonl'), {'return_code': 0})

    def test_retry_only_retries_busy_and_locked_then_raises(self):
        from scheduler.native.state import retry_locked

        with patch('scheduler.native.state.time.sleep') as sleep:
            work = Mock(side_effect=[sqlite3.OperationalError('database is locked'),
                                     sqlite3.OperationalError('database is busy'), 'done'])
            self.assertEqual(retry_locked(work, attempts=3, base_delay=.25), 'done')
            self.assertEqual([call.args[0] for call in sleep.call_args_list], [.25, .5])

            for error in (sqlite3.OperationalError('no such table'), OSError('busy')):
                work = Mock(side_effect=error)
                with self.assertRaises(type(error)):
                    retry_locked(work, attempts=3)
                work.assert_called_once()

            error = sqlite3.OperationalError('database is locked')
            work = Mock(side_effect=error)
            with self.assertRaises(sqlite3.OperationalError) as caught:
                retry_locked(work, attempts=2)
            self.assertIs(caught.exception, error)
            self.assertEqual(work.call_count, 2)

    def test_retry_deadline_does_not_start_another_attempt(self):
        from scheduler.native.state import retry_locked

        work = Mock(side_effect=sqlite3.OperationalError('database is locked'))
        with patch('scheduler.native.state.time.monotonic', side_effect=[0, 60]), \
                patch('scheduler.native.state.time.sleep') as sleep:
            with self.assertRaises(sqlite3.OperationalError):
                retry_locked(work, attempts=3)
        work.assert_called_once()
        sleep.assert_not_called()

    def test_failed_finish_leaves_evidence_and_other_jobs_can_finish(self):
        from scheduler.scripts.run_remote import stops_batch

        controller = Controller(self.run, dict(nodes=[]), self.run)
        self.addCleanup(controller.close)
        job = dict(job_id='first', attempt_id='attempt', manifest=dict(command_task=True))
        controller.jobs['first'] = job
        controller.state(job, 'WAITING')
        with patch.object(controller, 'write_db', side_effect=sqlite3.OperationalError('database is locked')):
            controller.finish(job, dict(return_code=0))
        result = read(self.run / 'jobs/first/result.json')
        self.assertEqual(result['return_code'], 125)
        self.assertFalse(result['execution_confirmed'])
        self.assertFalse(stops_batch(result))
        self.assertEqual(job['state'], 'FAILED')
        event = json.loads((self.run / 'infrastructure-events.jsonl').read_text().splitlines()[-1])
        self.assertEqual((event['event'], event['job_id']), ('state_db_write_failed', 'first'))
        self.assertFalse((self.run / 'stop').exists())

        second = dict(job_id='second', attempt_id='another')
        controller.finish(second, dict(return_code=0))
        self.assertEqual(read(self.run / 'jobs/second/result.json')['return_code'], 0)
        controller.finish(job, dict(return_code=0))
        self.assertEqual(read(self.run / 'jobs/first/result.json')['return_code'], 125)

    def test_failed_reservation_never_launches_and_can_be_replayed(self):
        node = dict(name='node', cpus=1, weight=1, priority=1)
        controller = Controller(self.run, dict(nodes=[node]), self.run)
        self.addCleanup(controller.close)
        controller.qos.nodes['node']['online'] = True
        job = dict(job_id='job', attempt_id='attempt', manifest=dict(cores=1))
        controller.jobs['job'] = job
        controller.state(job, 'WAITING')

        with patch.object(controller, 'write_db', side_effect=sqlite3.OperationalError('database is locked')) as write:
            controller.schedule()
        write.assert_called_once()
        self.assertFalse(controller.threads)
        self.assertEqual(controller.qos.nodes['node']['reserved'], 0)
        self.assertEqual(controller.state_rows('SELECT state FROM jobs'), [('WAITING',)])
        self.assertEqual(read(self.run / 'jobs/job/result.json')['return_code'], 125)

        controller.restore_failed_completions()
        controller.export_completions()
        self.assertEqual(controller.state_rows('SELECT state FROM jobs'), [('FAILED',)])
        self.assertEqual(controller.state_rows('SELECT count(*) FROM completions'), [(1,)])
        self.assertFalse((self.run / 'jobs/job/state-db-failure.json').exists())

    def test_driver_can_rebuild_results_after_one_database_failure(self):
        from scheduler.native.handover import rebuild_driver_results
        from scheduler.scripts.run_remote import record_driver_result, stops_batch

        export_driver_result(self.run, 'first', dict(id='first', return_code=0))
        result = dict(id='second', return_code=0, command_task=True, execution_confirmed=True)
        with patch('scheduler.scripts.run_remote.export_driver_result',
                   side_effect=sqlite3.OperationalError('database is locked')):
            failed = record_driver_result(self.run, 'second', result)
        self.assertEqual(failed['return_code'], 125)
        self.assertFalse(stops_batch(failed))
        event = json.loads((self.run / 'infrastructure-events.jsonl').read_text().splitlines()[-1])
        self.assertEqual((event['event'], event['entry_id']), ('state_db_driver_export_failed', 'second'))

        export_driver_result(self.run, 'third', dict(id='third', return_code=0))
        rows = rebuild_driver_results(self.run)
        self.assertEqual({r['id']: r['return_code'] for r in (json.loads(row[0]) for row in rows)},
                         {'first': 0, 'second': 125, 'third': 0})

    def test_read_only_and_unsupported_wal(self):
        from scheduler.native.state import open_state

        with closing(open_state(self.path)) as writer:
            writer.execute('CREATE TABLE example(value)')
        with closing(open_state(self.path, readonly=True)) as reader:
            self.assertEqual(reader.execute('PRAGMA busy_timeout').fetchone()[0], 30000)
            with self.assertRaisesRegex(sqlite3.OperationalError, 'readonly'):
                reader.execute('INSERT INTO example VALUES (1)')

        with closing(sqlite3.connect(':memory:')) as fallback, \
                patch('scheduler.native.state.sqlite3.connect', return_value=fallback):
            unsupported = self.run / 'unsupported.sqlite'
            with self.assertLogs('scheduler.native.state', level='WARNING') as logs:
                for _ in range(2):
                    self.assertIs(open_state(unsupported), fallback)
            self.assertEqual(len(logs.records), 1)
            self.assertEqual(fallback.execute('PRAGMA journal_mode').fetchone()[0], 'memory')

    def test_owner_conflict_reports_identity_and_heartbeat_without_changing_owner(self):
        owner = dict(session='existing', generation=7, last=94.5, grace_seconds=10)
        atomic_json(self.run / 'owner-session.json', owner)
        request = dict(session='different', controller_generation=1, grace_seconds=10)
        with (self.run / 'owner.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with patch('scheduler.native.worker.time.monotonic', return_value=100):
                with self.assertRaisesRegex(RuntimeError, r'session=existing.*generation=7.*5\.5 秒'):
                    resilient_owner(self.run, request)
        self.assertEqual(read(self.run / 'owner-session.json'), owner)
