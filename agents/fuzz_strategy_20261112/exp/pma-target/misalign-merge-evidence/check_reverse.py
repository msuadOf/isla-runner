import json,subprocess,time
from pathlib import Path
r=Path.cwd(); records=[]
for clause in ['LOAD','STORE']:
 d=r/clause;d.mkdir(); cmd=[str(r/'lib/ld-linux-x86-64.so.2'),'--library-path',str(r/'lib'),str(r/'runner'),str(r/'model.ir'),str(r/'config.toml'),'reverse-boundary',clause,'2']
 times=[]
 for mode in ['export','judge']:
  t=time.monotonic()
  with (d/(mode+'.log')).open('w') as log: p=subprocess.run(cmd+[mode],cwd=d,stdout=log,stderr=subprocess.STDOUT)
  times.append({'mode':mode,'return_code':p.returncode,'seconds':time.monotonic()-t})
  assert p.returncode==0
 s=json.loads((d/'samples.jsonl').read_text()); c=json.loads((d/'check.json').read_text())
 j=json.loads((d/'judged.jsonl').read_text())
 high=[x for x in s['pre_memory'] if x['address']==0x80000000]
 post=[x for x in s['post_memory'] if x['address']==0x80000000]
 ok=bool(high) and (clause=='LOAD' or bool(post))
 assert c['samples'][0]['accepted_paths']==c['samples'][0]['consistent_paths']==1
 assert not c['inconsistent'] and not c['unaccepted_sample_ids']
 assert j['guard_unique'] and j['post_unique']
 assert ('E_Load_Access_Fault' if clause=='LOAD' else 'E_SAMO_Access_Fault') in json.dumps(s['result'])
 records.append({'clause':clause,'pass':ok,'pre_memory':s['pre_memory'],'post_memory':s['post_memory'],'check':c,'commands':times})
(r/'result.json').write_text(json.dumps({'pass':all(x['pass'] for x in records),'records':records},indent=2)+'\n')
print(json.dumps({'pass':all(x['pass'] for x in records)}))
