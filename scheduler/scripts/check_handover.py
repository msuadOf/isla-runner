#!/usr/bin/env python3
"""只读检查 run 和原 attempt；不续租，不取消，不创建运行目录。"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native import transport
from scheduler.native.handover import PROTOCOL, read, alive
from scheduler.native.state import open_state


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--probe-remote',action='store_true',help='额外只读查询远端 attempt（需要连接）')
    parser.add_argument('--require-durable', action='store_true', help='在本轮未就绪或存在接管问题时返回非零')
    args=parser.parse_args(argv)
    run=args.run.resolve(strict=True)
    identity=read(run/'run-identity.json',{})
    if identity.get('protocol')!=PROTOCOL:raise ValueError('本轮没有兼容的交接记录')
    invocation=read(run/'invocation.json',{})
    checkpoint=read(run/'handover-checkpoint.json',{})
    config=checkpoint.get('config',invocation.get('config',{}))
    nodes={node['name']:node for node in config.get('nodes',[])}
    if not (run/'state.sqlite').is_file():raise ValueError('缺少状态数据库')
    with closing(open_state(run / 'state.sqlite', readonly=True)) as db:
        jobs=[json.loads(row[0]) for row in db.execute('SELECT record FROM jobs')]
    controller = read(run / 'ready.json', {})
    generation = read(run / 'controller-generation.json', {})
    driver = read(run / 'driver.json', {})
    driver_ready = read(run / 'driver-ready.json', {})
    driver_alive = alive(driver)
    controller_alive = (alive(controller) and controller.get('protocol') == PROTOCOL
                        and controller.get('run_id') == identity['run_id']
                        and all(controller.get(key) == generation.get(key) for key in ('pid', 'start', 'generation')))
    guardian_alive = alive(read(run / 'guardian.json'))
    durable_ready = (controller_alive and guardian_alive and driver_alive
                     and all(driver.get(key) == driver_ready.get(key) for key in ('pid', 'start', 'generation'))
                     and not (run / 'stop').exists() and not (run / 'ended.json').exists())
    problems=[]
    if args.require_durable and not durable_ready:
        problems.append('独立执行管理进程、当前 controller 或 driver 尚未就绪，或本轮已停止')
    for job in jobs:
        state=job['state']
        node=nodes.get(job.get('node'),{})
        if state=='UNKNOWN':problems.append('存在 UNKNOWN：'+job['job_id'])
        if state in ('PREPARING','RESERVED','STAGING','STARTING','DISCONNECTED','COLLECTING'):
            problems.append('须等待过渡状态确定：'+job['job_id'])
        if state=='RUNNING' and args.probe_remote and not node.get('local'):
            reply = transport.probe(node, job['job_id'], job['attempt_id'])
            job['probe'] = reply
            if reply.get('unknown') or reply.get('lease_expired') or reply.get('worker-error'):
                problems.append('远端 attempt 身份或租约异常：' + job['job_id'])
    print(json.dumps(dict(identity=identity,controller=controller,controller_alive=controller_alive,
        driver_alive=driver_alive,guardian_alive=guardian_alive,durable_ready=durable_ready,
        problems=problems,jobs=jobs),ensure_ascii=False,indent=2))
    return int(args.require_durable and bool(problems))


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,sqlite3.Error) as error:
        print('scheduler check: '+str(error),file=sys.stderr)
        raise SystemExit(1)
