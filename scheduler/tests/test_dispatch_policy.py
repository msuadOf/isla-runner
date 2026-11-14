"""派发使用模拟时钟；不启动任务，不访问节点。"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from scheduler.native.common import SCHEDULER, atomic_json, load_config
from scheduler.native.controller import Controller
from scheduler.native import queue as queue_module


class DispatchPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime')
        self.run = Path(self.tmp.name)
        nodes = [dict(name=name, cpus=128, priority=priority, weight=1,
                      local=True, work_dir=str(self.run / name), address='localhost', ssh_user='test')
                 for name, priority in [('low', 1), ('high', 100), ('middle', 50)]]
        self.c = Controller(self.run, dict(nodes=nodes, native={}), self.run)
        self.now = 100
        self.clock = patch('scheduler.native.controller.time.monotonic', side_effect=lambda: self.now)
        self.thread = patch('scheduler.native.controller.threading.Thread')
        self.clock.start(); self.mock_thread = self.thread.start()

    def tearDown(self):
        self.thread.stop(); self.clock.stop()
        self.c.close(); self.tmp.cleanup()

    def add(self, name, cores=16, **fields):
        self.c.jobs[name] = dict(job_id=name, attempt_id=name, state='WAITING',
                                 manifest=dict(cores=cores), **fields)
        return self.c.jobs[name]

    def test_cooldown_spills_immediately_in_priority_order_and_expires(self):
        for name in ('a', 'b', 'c'): self.add(name)
        self.c.schedule()
        self.assertEqual([self.c.jobs[n]['node'] for n in ('a', 'b', 'c')], ['high', 'middle', 'low'])
        self.now += 4.99
        fourth = self.add('d'); self.c.schedule()
        self.assertEqual(fourth['state'], 'WAITING')
        self.now = 115
        self.c.schedule()
        self.assertEqual(fourth['node'], 'high')
        self.assertEqual(self.mock_thread.call_count, 4)

    def test_cooldown_expires_at_five_seconds_without_an_intermediate_block(self):
        self.add('a'); self.c.schedule()
        self.now += 5
        job = self.add('b'); self.c.schedule()
        self.assertEqual(job['node'], 'high')

    def test_all_full_retries_only_at_poll_interval(self):
        for node in self.c.qos.nodes.values(): node['external'] = 128
        job = self.add('head')
        with patch.object(self.c.qos, 'reserve', wraps=self.c.qos.reserve) as reserve:
            self.c.schedule(); self.assertEqual(reserve.call_count, 1)
            for node in self.c.qos.nodes.values(): node['external'] = 0
            self.now = 109.99
            self.c.schedule(); self.assertEqual(reserve.call_count, 1)
            self.now = 110
            self.c.schedule(); self.assertEqual(reserve.call_count, 2)
        self.assertEqual(job['node'], 'high')

    def test_strict_head_and_skip_blocked_head(self):
        for node in self.c.qos.nodes.values(): node['external'] = 120
        head = self.add('head', 32); tail = self.add('tail', 16)
        self.c.schedule()
        self.assertEqual((head['state'], tail['state']), ('WAITING', 'WAITING'))
        revised = copy.deepcopy(self.c.config)
        revised['native'].update(skip_blocked_head=True, poll_interval_seconds=1)
        self.c.reload_config(revised); self.now += 1
        self.c.schedule()
        self.assertEqual(head['state'], 'WAITING')
        self.assertEqual(tail['node'], 'high')
        self.assertEqual(self.c.qos.nodes['high']['reserved'], 16)

    def test_node_override_zero_and_max_jobs_still_limit_reservations(self):
        revised = copy.deepcopy(self.c.config)
        revised['nodes'][1].update(dispatch_cooldown_seconds=0, max_jobs=1)
        self.c.reload_config(revised)
        first = self.add('a'); second = self.add('b')
        self.c.schedule()
        self.assertEqual((first['node'], second['node']), ('high', 'middle'))
        self.c.qos.release('a')
        third = self.add('c'); self.c.schedule()
        self.assertEqual(third['node'], 'high')

    def test_hot_reload_cooldown_and_poll_preserves_last_dispatch_and_leases(self):
        self.add('a'); self.c.schedule()
        revised = copy.deepcopy(self.c.config)
        revised['native'].update(dispatch_cooldown_seconds=20, poll_interval_seconds=2)
        self.c.reload_config(revised)
        for name in ('low', 'middle'): self.c.qos.nodes[name]['online'] = False
        job = self.add('b'); self.now = 105; self.c.schedule()
        self.assertEqual(job['state'], 'WAITING')
        revised['native']['dispatch_cooldown_seconds'] = 0
        self.c.reload_config(revised)
        self.now = 106.99; self.c.schedule()
        self.assertEqual(job['state'], 'WAITING')
        self.now = 107; self.c.schedule()
        self.assertEqual(job['node'], 'high')
        self.assertIn('a', self.c.qos.leases)

    def test_cancel_behind_blocked_head_is_not_delayed(self):
        for node in self.c.qos.nodes.values(): node['external'] = 128
        self.add('a'); tail = self.add('b')
        self.c.schedule(); (self.run / 'cancel' / 'b').touch()
        self.c.schedule()
        self.assertEqual(tail['state'], 'CANCELLED')

    def test_only_received_waiting_jobs_participate_in_file_order(self):
        # 只在已收到的 WAITING 任务中选择，不维护另一层提交顺序。
        self.c.queue_policy = dict(entries={'first': dict(priority=0), 'second': dict(priority=0)})
        tail = self.add('uuid-second'); tail['manifest']['entry_id'] = 'second'
        self.c.schedule(); self.assertEqual(tail['state'], 'RESERVED')
        head = self.add('uuid-first'); head['manifest']['entry_id'] = 'first'
        self.c.schedule()
        self.assertEqual((head['node'], tail['node']), ('middle', 'high'))

    def test_config_file_hot_reload_and_invalid_revision_are_atomic(self):
        path = self.run / 'nodes.conf'; self.c.config_path = path
        def write(native='', node=''):
            path.write_text('[native]\n' + native + '\n' + ''.join(
                '[[nodes]]\n' + '\n'.join(f'{k}={json.dumps(v)}' for k,v in n.items()) + '\n' + node + '\n'
                for n in self.c.config['nodes']))
        write('dispatch_cooldown_seconds=7\npoll_interval_seconds=3\nskip_blocked_head=true',
              'dispatch_cooldown_seconds=2')
        self.c.poll_reload()
        self.assertEqual(self.c.config['native']['poll_interval_seconds'], 3)
        self.assertEqual(self.c.qos.dispatch_cooldown_seconds, 7)
        self.assertEqual(self.c.qos.nodes['high']['dispatch_cooldown_seconds'], 2)
        for field, value in [('dispatch_cooldown_seconds', '-1'), ('poll_interval_seconds', '0'),
                             ('dispatch_cooldown_seconds', 'true'), ('poll_interval_seconds', 'nan'),
                             ('skip_blocked_head', '1')]:
            before = copy.deepcopy(self.c.config)
            write(f'{field}={value}')
            self.c.poll_reload(); self.assertEqual(self.c.config, before)
            with self.assertRaises(ValueError): load_config(path)


class SharedAppendTests(unittest.TestCase):
    def test_concurrent_append_preserves_all_entries_metadata_and_queue_order(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            path = Path(directory) / 'queue.json'
            atomic_json(path, dict(clauses=[], closed=False, updated_by='owner'))
            def append(i):
                queue_module.append_queue(path, [dict(id=f'T{i}', argv=['isarch', '--clause=A'])])
            with ThreadPoolExecutor(max_workers=8) as pool: list(pool.map(append, range(32)))
            result = json.loads(path.read_text())
            self.assertEqual({e['id'] for e in result['clauses']}, {f'T{i}' for i in range(32)})
            self.assertEqual(len(result['clauses']), 32)
            self.assertFalse(result['closed']); self.assertEqual(result['updated_by'], 'owner')
            queue_module.append_queue(path, [result['clauses'][0]])
            self.assertEqual(json.loads(path.read_text()), result)
            with self.assertRaises(ValueError):
                queue_module.append_queue(path, [dict(result['clauses'][0], priority=9)])
            self.assertEqual(json.loads(path.read_text()), result)

    def test_array_missing_ids_and_closed_queue(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER / 'runtime') as directory:
            path = Path(directory) / 'queue.json'; atomic_json(path, [])
            queue_module.append_queue(path, [dict(id='T1', clause='A')])
            self.assertEqual(json.loads(path.read_text())[0]['id'], 'T1')
            with self.assertRaises(ValueError): queue_module.append_queue(path, [dict(clause='B')])
            atomic_json(path, dict(clauses=[], closed=True))
            with self.assertRaises(ValueError): queue_module.append_queue(path, [dict(id='T2', clause='B')])
