"""真实短任务故障注入：坏配置、drain、队列修订、外限和运行期 RSS。"""
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest

import test_direct as direct
from scheduler.native.common import SCHEDULER, atomic_json


class LiveProcessTests(unittest.TestCase):
    setUp=direct.DirectTests.setUp
    tearDown=direct.DirectTests.tearDown

    def configure(self,names=('one',),priority=1):
        text='nodes=[]\n[native]\nbackend="ssh"\n' if not names else '[native]\nbackend="ssh"\n'
        for name in names:
            text+=f'\n[[nodes]]\nname="{name}"\nlocal=true\naddress="localhost"\nssh_user="test"\ncpus=1\npriority={priority}\nweight=1\nreserved_cores=0\nwork_dir="{self.base/name}"\n'
        temp=self.config.with_suffix('.tmp');temp.write_text(text);temp.replace(self.config)

    def command(self,clause):
        return [str(self.program),'-A','model.ir','-C','isa.toml','-T','1','solve-state','--clause='+clause]

    def launch(self,entries,watch_queue=False):
        self.configure()
        self.program.write_text('''#!/usr/bin/env python3
import json,pathlib,sys,time
clause=next(a.split('=',1)[1] for a in sys.argv if a.startswith('--clause='))
print('START '+clause,flush=True)
if clause=='A':
    while not pathlib.Path('A.release').exists():time.sleep(.05)
else:time.sleep(.2)
pathlib.Path('output').mkdir(exist_ok=True)
pathlib.Path('output/rv64_z'+clause+'.json').write_text(json.dumps({'summary':{'status':'finished','errors':0,'unfinished-paths':0},'gen':[{}]}))
''')
        queue=self.base/'batch.json';atomic_json(queue,entries)
        self.run=self.base/'control'
        log=(self.base/'cli.log').open('wb')
        process=subprocess.Popen([sys.executable,str(SCHEDULER/'scripts/run_remote.py'),
            '--config',str(self.config),'--workspace',str(self.base),'--cwd',str(self.cwd),
            '--run-dir',str(self.run),*(['--queue-file',str(queue),'--watch-queue'] if watch_queue else ['--batch',str(queue)]),'--timeout','60s','--queue-depth','3'],stdout=log,stderr=subprocess.STDOUT)
        return process,log

    def wait_for(self,predicate,seconds=35):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            value=predicate()
            if value:return value
            time.sleep(.04)
        diagnostics=(self.run/'controller.log').read_text() if (self.run/'controller.log').exists() else (self.base/'cli.log').read_text()
        state_path=self.run/'status.json'
        states=state_path.read_text() if state_path.exists() else str(self.states())
        self.fail('等待状态超时: '+diagnostics[-3000:]+' states='+states[-3000:]+' reload='+str(self.events()[-4:]))

    def states(self):return [json.loads(p.read_text()) for p in (self.run/'jobs').glob('*/state.json')]
    def events(self):
        path=self.run/'reload-events.jsonl'
        return [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []

    def finish(self,process,log):
        if process.poll() is None:
            if self.run.exists():(self.run/'stop').touch()
            process.terminate()
        try:
            try:process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill();process.wait(timeout=5)
        finally:log.close()

    def test_invalid_config_drain_new_node_queue_and_timeout_preserve_running_attempt(self):
        entries=[dict(id=c,argv=self.command(c),cwd=str(self.cwd)) for c in ('A','B','C')]
        process,log=self.launch(entries[:1])
        try:
            running=self.wait_for(lambda:next((s for s in self.states() if s.get('manifest',{}).get('entry_id')=='A' and s['state']=='RUNNING'),None))
            attempt=running['attempt_id']
            atomic_json(self.run/'queue.json',entries)
            self.wait_for(lambda:len([s for s in self.states() if s['state']=='WAITING'])==2)
            self.config.write_text('[bad')
            self.wait_for(lambda:any(e['status']=='rejected' for e in self.events()))
            self.assertEqual(next(s for s in self.states() if s['job_id']==running['job_id'])['attempt_id'],attempt)
            self.configure(())
            self.wait_for(lambda:any(n.get('draining') and n['reserved']==1 for n in json.loads((self.run/'status.json').read_text())['nodes']))
            atomic_json(self.run/'wall-timeout.json',dict(wall_timeout_seconds=40,cap_seconds=60))
            atomic_json(self.run/'queue.json',[entries[0],dict(entries[2],priority=10),dict(id='D',argv=self.command('D'),cwd=str(self.cwd))])
            self.configure(('new',),priority=9)
            self.wait_for(lambda:any(s.get('manifest',{}).get('clause')=='C' and s['state']=='SUCCEEDED' for s in self.states()))
            self.assertEqual(next(s for s in self.states() if s['job_id']==running['job_id'])['state'],'RUNNING')
            (self.cwd/'A.release').touch()
            process.wait(timeout=25)
            self.assertEqual(process.returncode,0,(self.base/'cli.log').read_text()[-5000:])
            rows=[json.loads(s) for s in (self.run/'results.jsonl').read_text().splitlines()]
            self.assertEqual(sorted(r['id'] for r in rows),['A','B','C','D'])
            self.assertEqual(sum(r.get('queue_cancelled',False) for r in rows),1)
            states={s['manifest']['clause']:s for s in self.states()}
            self.assertEqual(states['A']['attempt_id'],attempt)
            self.assertEqual(states['C']['wall_timeout_seconds'],40)
            self.assertNotIn('wall_timeout_seconds',states['A'])
            self.assertGreater(json.loads((self.run/'summary.json').read_text())['reload']['counts']['applied'],0)
        finally:self.finish(process,log)

    def test_running_local_task_observes_new_rss_limit(self):
        process,log=self.launch([dict(id='A',argv=self.command('A'),cwd=str(self.cwd))])
        try:
            self.wait_for(lambda:any(s['state']=='RUNNING' for s in self.states()))
            atomic_json(self.run/'resource-limits.json',dict(clauses={'A':dict(rss_limit_bytes=1)},updated_by='test operator'))
            process.wait(timeout=20)
            self.assertEqual(process.returncode,0)
            self.assertFalse((self.run/'problem.json').exists())
            result=json.loads(next((self.run/'jobs').glob('*/result.json')).read_text())
            self.assertIn('RSS',result['problem'])
            self.assertTrue(any(e['status']=='worker_applied' and e['component']=='local' for e in self.events()))
            self.assertEqual(json.loads((self.run/'summary.json').read_text())['solver_errors'],0)
        finally:self.finish(process,log)
