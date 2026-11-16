#!/usr/bin/env python3
"""只读检查 run 和原 attempt；不续租，不取消，不创建运行目录。"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native import transport
from scheduler.native.handover import PROTOCOL, read, alive


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--probe-remote',action='store_true',help='额外只读查询远端 attempt（需要连接）')
    args=parser.parse_args()
    run=args.run.resolve(strict=True)
    identity=read(run/'run-identity.json',{})
    if identity.get('protocol')!=PROTOCOL:raise ValueError('本轮没有兼容的交接记录')
    invocation=read(run/'invocation.json',{})
    checkpoint=read(run/'handover-checkpoint.json',{})
    config=checkpoint.get('config',invocation.get('config',{}))
    nodes={node['name']:node for node in config.get('nodes',[])}
    if not (run/'state.sqlite').is_file():raise ValueError('缺少状态数据库')
    with sqlite3.connect((run/'state.sqlite').as_uri()+'?mode=ro',uri=True) as db:
        jobs=[json.loads(row[0]) for row in db.execute('SELECT record FROM jobs')]
    problems=[]
    for job in jobs:
        state=job['state']
        node=nodes.get(job.get('node'),{})
        if state=='UNKNOWN':problems.append('存在 UNKNOWN：'+job['job_id'])
        if state in ('PREPARING','RESERVED','STAGING','STARTING','DISCONNECTED','COLLECTING'):
            problems.append('须等待过渡状态确定：'+job['job_id'])
        if state=='RUNNING' and args.probe_remote and not node.get('local'):
            job['probe']=transport.probe(node,job['job_id'],job['attempt_id'])
    print(json.dumps(dict(identity=identity,controller=read(run/'ready.json'),
        driver_alive=alive(read(run/'driver.json')),problems=problems,jobs=jobs),ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,sqlite3.Error) as error:
        print('scheduler check: '+str(error),file=sys.stderr)
        raise SystemExit(1)
