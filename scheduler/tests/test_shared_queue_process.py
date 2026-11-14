"""两个提交进程只追加队列，由同一个测试 controller 执行模拟任务。"""
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys
import unittest

import test_live_process as live
from scheduler.native.common import SCHEDULER, atomic_json


class SharedQueueProcessTests(unittest.TestCase):
    setUp = live.LiveProcessTests.setUp
    tearDown = live.LiveProcessTests.tearDown
    configure = live.LiveProcessTests.configure
    command = live.LiveProcessTests.command
    launch = live.LiveProcessTests.launch
    wait_for = live.LiveProcessTests.wait_for
    states = live.LiveProcessTests.states
    events = live.LiveProcessTests.events
    finish = live.LiveProcessTests.finish

    def test_hot_file_reorder_updates_waiting_order_snapshot_and_entry_timeout(self):
        entries=[dict(id=n,argv=self.command(n),cwd=str(self.cwd)) for n in ('A','B','C')]
        process,log=self.launch(entries)
        try:
            self.wait_for(lambda:any(s['state']=='RUNNING' for s in self.states()) and
                          sum(s['state']=='WAITING' for s in self.states())==2)
            # 这里只缩短测试夹具的轮询和冷却；无需等待真实的十秒周期。
            self.config.write_text(self.config.read_text().replace('[native]',
                '[native]\ndispatch_cooldown_seconds=0\npoll_interval_seconds=0.05'))
            atomic_json(self.run/'queue.json',[entries[0],dict(entries[2],timeout='90m',owner='T1'),entries[1]])
            self.wait_for(lambda:(self.run/'queue-policy.json').exists() and
                          '90m' in json.loads((self.run/'queue-policy.json').read_text())['entries']['C']['command'])
            (self.cwd/'A.release').touch()
            process.wait(timeout=25)
            self.assertEqual(process.returncode,0,(self.base/'cli.log').read_text()[-4000:])
            results=[json.loads(line) for line in (self.run/'results.jsonl').read_text().splitlines()]
            self.assertEqual([r['id'] for r in results],['A','C','B'])
            states={s['manifest']['entry_id']:s for s in self.states()}
            command=states['C']['manifest']['original_argv']
            self.assertEqual(command[command.index('--kill-after=30s')+1],'90m')
            command=states['B']['manifest']['original_argv']
            self.assertEqual(command[command.index('--kill-after=30s')+1],'60s')
            snapshot=json.loads((self.run/'queue-status.json').read_text())
            self.assertEqual({r['id'] for r in snapshot},{'A','B','C'})
            self.assertTrue(all(r['state']=='finished' and r['result']['return_code']==0 for r in snapshot))
        finally:self.finish(process,log)

    def test_two_submitters_watch_empty_queue_append_and_close_one_controller(self):
        process, log = self.launch([], watch_queue=True)
        queue = self.base / 'batch.json'
        def submit(name):
            additions = self.base / (name + '.json')
            atomic_json(additions, [dict(id=name, argv=self.command(name), cwd=str(self.cwd))])
            result = subprocess.run([sys.executable, str(SCHEDULER / 'scripts/append_queue.py'),
                                     '--queue-file', str(queue), '--batch', str(additions)],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
        try:
            self.wait_for(lambda: (self.run / 'ready.json').exists())
            controller_pid = json.loads((self.run / 'ready.json').read_text())['pid']
            self.assertIsNone(process.poll())
            with ThreadPoolExecutor(max_workers=2) as pool: list(pool.map(submit, ('T1', 'T2')))
            def results():
                path = self.run / 'results.jsonl'
                return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
            self.wait_for(lambda: len(results()) == 2)
            self.assertIsNone(process.poll())
            self.assertEqual(json.loads((self.run / 'ready.json').read_text())['pid'], controller_pid)
            self.assertEqual({r['id'] for r in results()}, {'T1', 'T2'})
            self.assertTrue(all(r['return_code'] == 0 for r in results()))
            result = subprocess.run([sys.executable, str(SCHEDULER / 'scripts/append_queue.py'),
                                     '--queue-file', str(queue), '--close'],
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            process.wait(timeout=15)
            self.assertEqual(process.returncode, 0, (self.base / 'cli.log').read_text()[-3000:])
            self.assertEqual(len(list((self.run / 'requests').glob('*.json'))), 2)
        finally:
            self.finish(process, log)
