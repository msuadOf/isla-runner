#!/usr/bin/env python3
"""把直接 isarch 命令交给原生调度器；默认只回传日志、快照及退出摘要。"""
import argparse
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scheduler.native.common import ROOT, SCHEDULER, atomic_json, load_config
from scheduler.native.inputs import describe, options
from scheduler.native.resilience import append_infrastructure_event, shutdown_timeout, write_summary
from scheduler.native.hotreload import EventLog, FilePoller
from scheduler.native.queue import QueueState, initialize_queue
from scheduler.native.snapshot import freeze_code, snapshot_environment
from scheduler.native.worker import rss_termination
from scheduler.native.handover import DriverOwners, export_driver_result, missing_state_evidence, rebuild_driver_results
from scheduler.native.driver_handover import DriverHandover
from scheduler.native.durable import GuardianClient, DriverLock, restore_queue
from scheduler.native.stop_policy import INCOMPLETE_COUNTS, PATH_FAILURE_EXIT_CODES, task_error
from scheduler.native.sessions import DEFAULT_SESSION, session_name, submission_sessions


def prepare_command(entry, cwd, timeout, supervisor, threads=None):
    timeout = entry.get('timeout', timeout)
    argv = list(entry['argv'])
    if not argv or not Path(argv[0]).name.startswith('isarch'):
        raise ValueError('命令必须直接以 isarch 开头；外限由 --timeout 指定')
    clauses = [value for index, key, value, sep in options(argv, 1) if key == '--clause']
    if len(clauses) != 1:
        raise ValueError('必须指定唯一的 --clause')
    command = ['python3', str(supervisor), 'run', '--clause', clauses[0], '--',
               'timeout', '--signal=TERM', '--kill-after=30s', timeout, *argv]
    description = describe(command, cwd, direct=True)
    if threads is not None and description['cores'] != threads:
        raise ValueError('--threads 与 isarch 的 -T 不一致')
    return command


def wall_timeout(result):
    """只放行监督器已确认的纯外部墙钟超时，不掩盖同时出现的错误。"""
    return (result.get('execution_confirmed') and result.get('outcome') == 'timeout'
            and result.get('return_code') == 124 and result.get('timed_out')
            and not result.get('cancelled') and not result.get('problem')
            and not result.get('error_count')
            and not any((result.get('summary') or {}).get(k, 0) for k in INCOMPLETE_COUNTS))


def stops_batch(result, continue_on_timeout=False, continue_on_error=False):
    if result.get('state_db_error'):
        original = result.get('execution_result')
        if original is None:
            return False
        result = dict(original, outcome=outcome(original),
                      timed_out=original['return_code'] == 124 and not original.get('cancelled', False))
    if result.get('execution_confirmed') and result.get('config_error'):
        return False
    if continue_on_error and task_error(result):
        return False
    if (not result.get('execution_confirmed') or result.get('infrastructure_error') or result.get('error_count')
            or any((result.get('summary') or {}).get(k, 0) for k in INCOMPLETE_COUNTS)):
        return True
    if rss_termination(result):return False
    if result.get('problem'):return True
    if result.get('queue_cancelled') and result.get('cancelled') and result['return_code']==130:
        return False
    if result.get('outcome') in ('finished', 'not-applicable') and result['return_code'] == 0:
        return False
    if (result.get('outcome') == 'interrupted' and result['return_code'] == 143
            and result.get('cancelled')):
        return False
    return not (continue_on_timeout and wall_timeout(result))


def outcome(result):
    code = result['return_code']
    if not result.get('execution_confirmed'):
        return 'unknown'
    if result.get('config_error'):
        return 'config-error'
    if result.get('task_error') and task_error(result):return 'error'
    if rss_termination(result):return 'rss_resource_terminated'
    if code in PATH_FAILURE_EXIT_CODES or result.get('problem') or result.get('error_count'):
        return 'error'
    summary = result.get('summary') or {}
    if any(summary.get(k, 0) for k in INCOMPLETE_COUNTS):
        return 'partial'
    if result.get('cancelled'):
        return 'interrupted'
    if code == 124:
        return 'timeout'
    if code != 0:
        return 'error'
    report = result.get('sample_report')
    if report is not None and (not report.get('completed') or report.get('unaccepted_sample_ids')
                               or report.get('inconsistent')):
        return 'sample-error'
    if result.get('command_task'):
        return 'finished'
    return summary.get('status') if summary.get('status') in ('finished', 'not-applicable') else 'partial'


def record_driver_result(run, job_id, result):
    try:
        export_driver_result(run, job_id, result)
    except sqlite3.Error as error:
        original = result.get('execution_result') if result.get('state_db_error') else result
        result = missing_state_evidence(result, error, execution_result=original)
        result.update(outcome='unknown', timed_out=False)
        atomic_json(run / 'driver-result-failures' / (job_id + '.json'), result)
        append_infrastructure_event(run, dict(event='state_db_driver_export_failed', timestamp=time.time(),
                                             job_id=job_id, entry_id=result['id'], error=str(error)))
        # 本次 SQLite 不可写，先用上次导出加逐项备份继续提供 results.jsonl。
        path = run / 'results.jsonl'
        rows = [(line,) for line in path.read_text().splitlines()] if path.exists() else []
        rebuild_driver_results(run, rows)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--durable',action='store_true',help='由独立执行管理进程持有任务，允许 driver 恢复')
    parser.add_argument('--execution-backend', choices=('process', 'systemd'), default='process',
                        help='--durable 的执行管理进程后端')
    parser.add_argument('--resume-run',type=Path)
    parser.add_argument('--check-resume',action='store_true')
    parser.add_argument('--config', default=str(SCHEDULER / 'nodes.conf'))
    parser.add_argument('--sessions-config', type=Path, help='会话文件；缺省为 nodes.conf 同目录下的 sessions.toml')
    parser.add_argument('--workspace', type=Path, default=ROOT)
    parser.add_argument('--cwd', type=Path, default=Path.cwd())
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--node', action='append', help='只允许指定节点，可重复')
    parser.add_argument('--threads', type=int, help='核对 argv 的线程声明，不改写 -T')
    parser.add_argument('--timeout', default='120m')
    parser.add_argument('--supervisor', type=Path, default=ROOT / 'isla/scripts/solve_process.py')
    parser.add_argument('--queue-file',type=Path,help='持续监视的队列；默认 run/queue.json')
    parser.add_argument('--watch-queue',action='store_true',help='空队列继续服务，直到队列 closed=true 或显式停止')
    parser.add_argument('--command-task', type=Path, help='显式通用任务 JSON，声明 argv/cores/inputs/outputs/environment/links')
    parser.add_argument('--batch', type=Path, help='JSON 数组，每项为 {argv, cwd?, id?}')
    parser.add_argument('--session', help='为初始批次或直接命令中省略 session 的条目指定会话')
    parser.add_argument('--cache-root', type=Path, action='append', default=[], help='额外统计的本地缓存目录，可重复')
    parser.add_argument('--queue-depth', type=int, default=-1, help='未完成请求数上限；缺省或负数表示不限')
    parser.add_argument('--continue-on-timeout', action='store_true',
                        help='纯外部墙钟超时记录后继续派发；批次退出0只表示调度完成，逐项状态见results.jsonl')
    parser.add_argument('--continue-on-error', action='store_true',
                        help='已确认的单项执行错误记error并继续；UNKNOWN、全局保护及基础设施错误仍全停')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.check_resume:
        print(json.dumps(dict(protocol=1,durable=True)));return 0
    resumed=bool(args.resume_run)
    saved=None
    if resumed:
        from scheduler.native.handover import read
        saved=read(args.resume_run/'driver-invocation.json')
        source_root=read(args.resume_run/'code-snapshot.json',{}).get('source_root')
        if source_root:os.environ['ISLA_SCHEDULER_SOURCE_ROOT']=source_root
        if not saved:raise ValueError('没有 driver 恢复记录')
        resume_path=args.resume_run.resolve()
        args=argparse.Namespace(**saved['arguments'])
        for field in ('workspace','cwd','run_dir','supervisor','queue_file','command_task','batch'):
            if getattr(args,field,None) is not None:setattr(args,field,Path(getattr(args,field)))
        args.cache_root=[Path(value) for value in args.cache_root]
        args.resume_run=resume_path;args.durable=True
    if args.execution_backend == 'systemd' and not args.durable:
        raise ValueError('--execution-backend=systemd 需要 --durable')
    config = load_config(args.config)
    if args.durable and not config.get('native',{}).get('resilience',{}).get('enabled',True) and any(not n.get('local') for n in config['nodes']):
        raise ValueError('持久生命周期模式不支持 legacy 远端节点')
    if args.node and not set(args.node) <= {n['name'] for n in config['nodes']}:
        raise ValueError('选择了配置以外的节点')
    if args.queue_depth == 0:
        raise ValueError('queue-depth 须为正整数，或负数表示不限')
    queue_limit = args.queue_depth if args.queue_depth > 0 else float('inf')
    workspace, cwd = args.workspace.resolve(), args.cwd.resolve(strict=True)
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if sum(map(bool,[args.batch,command,args.command_task]))>1 or not (args.batch or command or args.command_task or args.queue_file):
        raise ValueError('指定 --batch 或命令模板；也可单独提供含 argv 的 --queue-file')
    entries = saved['entries'] if resumed else json.loads(args.batch.read_text()) if args.batch else [dict(argv=command,cwd=str(cwd))] if command else []
    if args.command_task and not resumed:entries=[dict(command_task=str(args.command_task.resolve()),cwd=str(cwd))]
    if isinstance(entries,dict):entries=entries['clauses']
    args.sessions_config = getattr(args, 'sessions_config', None)
    if args.sessions_config:
        args.sessions_config = Path(args.sessions_config).absolute()
    if not resumed:
        if args.session is not None:
            session_name(args.session)
            if not entries:
                raise ValueError('--session 需要非空初始批次或直接命令')
            entries = [dict(entry, session=entry.get('session', args.session)) for entry in entries]
        named = {session_name(entry['session']) for entry in entries if isinstance(entry, dict) and 'session' in entry}
        if args.session is not None:
            named.add(args.session)
        if named:
            unknown = named - submission_sessions(args.config, args.sessions_config)
            if unknown:
                raise ValueError('未知会话，请核对 sessions.toml：' + ', '.join(sorted(unknown)))
    metadata_root=(args.queue_file or args.batch).resolve().parent if args.queue_file or args.batch else cwd
    code_root=None
    def prepare_entry(entry):
        job_cwd=Path(entry.get('cwd',cwd)).resolve(strict=True);job_cwd.relative_to(workspace)
        timeout=entry.get('timeout',args.timeout)
        routing = {key: entry[key] for key in ('nodes', 'session') if key in entry}
        task_path=entry.get('command_task')
        if task_path:
            if entry.get('argv'):raise ValueError('同一项不能同时指定 command_task 和 argv')
            from scheduler.native.commands import prepare_task
            wrapped,task=prepare_task(task_path,job_cwd,timeout,args.supervisor.resolve(strict=True),args.threads)
            if code_root is not None:wrapped[11]=str(code_root/'native/commands.py')
            return dict(id=entry.get('id','0'),cwd=str(job_cwd),command=wrapped,clause=wrapped[4],
                        priority=entry.get('priority',0),cancel=entry.get('cancel',False),environment=entry.get('environment',{}),
                        command_task=str(Path(task_path).resolve()), **routing)
        argv=list(entry['argv'])
        for option,key in [('-C','config'),('--tastic','tastic')]:
            if key not in entry:continue
            value=str((metadata_root/entry[key]).resolve()) if key=='config' else entry[key]
            if option in argv:argv[argv.index(option)+1]=value
            else:raise ValueError(f'命令模板没有 {option}；请提供完整 argv')
        environment=entry.get('environment',{})
        if not isinstance(environment,dict):raise ValueError('environment 必须为对象')
        for key,value in environment.items():
            if key!='ISLA_EXPORT_SAMPLES' or not isinstance(value,str) or Path(value).is_absolute() or '..' in Path(value).parts:
                raise ValueError('逐任务环境仅支持 cwd 内相对样本输出')
        wrapped=prepare_command(dict(entry,argv=argv),job_cwd,timeout,args.supervisor.resolve(strict=True),args.threads)
        return dict(id=entry.get('id','0'),cwd=str(job_cwd),command=wrapped,clause=wrapped[4],
                    priority=entry.get('priority',0),cancel=entry.get('cancel',False),environment=environment,
                    **routing)
    queue=QueueState(entries,prepare_entry,
                     node_names=lambda:{n['name'] for n in load_config(args.config,allow_empty=True)['nodes']})
    pending=[prepare_entry(e) for e in queue.pending()]
    run = (args.run_dir or SCHEDULER / 'runtime/native/runs' / uuid.uuid4().hex).resolve()
    if not resumed:run.mkdir(parents=True, exist_ok=False)
    driver_lock=DriverLock(run) if args.durable else None
    if resumed:
        from scheduler.native.handover import read
        previous=read(run/'driver-state.json',{})
        code_root=Path(previous.get('code',run/'code/scheduler'))
    else:code_root=freeze_code(run,activate=True)
    queue_path=args.queue_file.resolve() if args.queue_file else run/'queue.json'
    initialize_queue(queue_path,entries)
    events=EventLog(run,'driver');watcher=FilePoller(events);queue_closed=False
    def accept_queue(value):
        nonlocal queue_closed
        candidate=queue.normalize(value)
        prepared={name:prepare_entry(entry) for name,entry in candidate.items()}
        if isinstance(value,dict) and type(value.get('closed',False)) is not bool:raise ValueError('closed 必须为布尔值')
        queue.apply(value)
        atomic_json(run/'queue-policy.json',dict(entries=prepared,queue_file=str(queue_path),templates=entries,
                    updated_by=value.get('updated_by') if isinstance(value,dict) else None))
        queue_closed=value.get('closed',False) if isinstance(value,dict) else False
    def refresh_queue():
        watcher.poll(queue_path,json.loads,accept_queue)
    watcher.poll(queue_path,json.loads,accept_queue)
    if not watcher.accepted:raise ValueError('初始队列无效，查看 reload-events.jsonl')
    if not resumed:atomic_json(run / 'invocation.json', dict(workspace=str(workspace), config=config, node=args.node,
                                              timeout=args.timeout, continue_on_error=args.continue_on_error,
                                              continue_on_timeout=args.continue_on_timeout, entries=entries, started=time.time()))
    print('scheduler run: ' + str(run), file=sys.stderr, flush=True)
    args.queue_file=queue_path;args.run_dir=run
    if not resumed:
        arguments={key:[str(p) for p in value] if key=='cache_root' else str(value) if isinstance(value,Path) else value for key,value in vars(args).items()}
        arguments['config']=str(Path(args.config).resolve())
        atomic_json(run/'driver-invocation.json',dict(arguments=arguments,entries=entries))
    received = []
    active = []
    controller = None
    def cancel(number, frame):
        received.append(number)
        (run / 'stop').touch()
    previous = {s: signal.signal(s, cancel) for s in (signal.SIGINT, signal.SIGTERM)}
    code = 0
    released=False
    owners = GuardianClient.ensure(run, grace=config.get('native', {}).get('resilience', {}).get('grace_seconds', 180),
                                   backend=args.execution_backend) if args.durable else DriverOwners(run)
    if args.durable:
        owners.claim()
        if resumed:(run/'driver-replace.json').unlink(missing_ok=True)
    def save_driver():
        if args.durable:
            atomic_json(run/'driver-state.json',dict(code=str(code_root),done=sorted(queue.done),identities=queue.identities))
    def launch_controller(root,token=None,recover=False):
        command=[sys.executable, str(root / 'native/controller.py'),
                '--run', str(run), '--direct-storage-guard',
                *(['--handover-token',token] if token else []),
                *(['--recover-run'] if recover else []),
                *(['--continue-on-timeout'] if args.continue_on_timeout else []),
                *(['--continue-on-error'] if args.continue_on_error else []),
                *[word for path in [run, *args.cache_root, *{entry['cwd'] for entry in pending}]
                  for word in ('--cache-root', str(Path(path).resolve()))], '--config', str(Path(args.config).resolve()), '--workspace', str(workspace),
                *(['--sessions-config', str(args.sessions_config)] if args.sessions_config else []),
                *[word for name in args.node or [] for word in ('--node', name)]]
        if args.durable:return owners.spawn('controller',command,workspace,snapshot_environment(),run/'controller.log')
        with (run/'controller.log').open('ab') as log:
            return subprocess.Popen(command,stdout=log,stderr=log,start_new_session=True,env=snapshot_environment())
    handovers=DriverHandover(run,owners,launch_controller)
    try:
        if resumed:
            clients=owners.clients()
            rows = rebuild_driver_results(run, ensure_table=True)
            saved_results = [json.loads(record) for record, in rows]
            done = {result['id'] for result in saved_results}
            if any(result.get('state_db_error') for result in saved_results):
                code = 125
            restore_queue(queue,clients,done)
            for name,record in clients.items():
                if name in done:continue
                directory=Path(record['log']).parent
                active.append((owners.process('client:'+name),open(os.devnull,'wb'),record['entry'],directory))
            controller=owners.process('controller')
            if controller.poll() is not None:
                owners.call('fence-controller')
                controller=launch_controller(code_root,recover=True)
        else:controller=launch_controller(code_root)
        save_driver()
        deadline = time.monotonic() + 35
        while not (run / 'ready.json').exists() or json.loads((run/'ready.json').read_text()).get('pid')!=controller.pid:
            owners.service()
            if received:
                return 128 + received[0]
            if controller.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('controller 启动失败，查看 ' + str(run / 'controller.log'))
            time.sleep(.05)
        ready = json.loads((run / 'ready.json').read_text())
        if 'error' in ready:
            raise RuntimeError(ready['error'] + '，查看 ' + str(run / 'preflight.json'))
        for name, report in json.loads((run / 'preflight.json').read_text()).items():
            if 'error' in report:
                print(f'{name} 未接单：{report["error"]}', file=sys.stderr, flush=True)
        if args.durable:
            from scheduler.native.common import process_identity
            atomic_json(run/'driver-ready.json',dict(pid=os.getpid(),start=process_identity(os.getpid()),
                generation=owners.generation,code=str(code_root)))
        next_report = 0
        while True:
            owners.service()
            if args.durable and (run/'driver-replace.json').exists():
                from scheduler.native.handover import read
                code_root=Path(read(run/'driver-replace.json')['code'])
                save_driver();released=True;return 75
            if args.durable and not (run/'stop').exists() and controller.poll() is not None:
                owners.call('fence-controller')
                controller=launch_controller(code_root,recover=True)
                deadline=time.monotonic()+30
                while json.loads((run/'ready.json').read_text()).get('pid')!=controller.pid:
                    if controller.poll() is not None or time.monotonic()>deadline:raise RuntimeError('controller 崩溃恢复失败')
                    owners.service();time.sleep(.05)
            if not received and not (run/'stop').exists():
                controller,code_root=handovers.replace(controller,code_root)
                save_driver()
            refresh_queue()
            if not (queue.pending() or active or args.watch_queue and not queue_closed):break
            # durable controller 可能在本轮第一次检查后退出。下一轮由恢复入口处理，
            # 不能在此把它当成批次停止，也不能提前取消原客户端。
            stopping = received or (run / 'stop').exists() or (not args.durable and controller.poll() is not None)
            pending=[prepare_entry(e) for e in queue.pending()]
            if stopping:
                for entry in pending:queue.finished(entry['id'])
                queue_closed=True
                pending.clear()
                (run / 'stop').touch()
            while len(active) < queue_limit and not stopping:
                refresh_queue()
                pending=[prepare_entry(e) for e in queue.pending()]
                if not pending:break
                entry = pending.pop(0)
                directory = run / 'clients' / uuid.uuid4().hex
                directory.mkdir(parents=True)
                atomic_json(directory / 'entry.json', dict(entry, cwd=str(entry['cwd'])))
                log = (directory / 'console.log').open('wb')
                env = {k: v for k, v in os.environ.items() if not k.startswith('ISLA_')}
                env.update(ISLA_STATS='1', RUST_BACKTRACE='1', ISLA_SCHEDULER_RUN=str(run),
                           ISLA_SCHEDULER_ENTRY_ID=entry['id'],ISLA_SCHEDULER_SOURCE_ROOT=os.environ.get('ISLA_SCHEDULER_SOURCE_ROOT',str(ROOT)))
                for key, value in entry['environment'].items():
                    if key not in ('ISLA_EXPORT_SAMPLES',):
                        raise ValueError('不支持的逐任务环境参数：' + key)
                    if Path(value).is_absolute() or '..' in Path(value).parts:
                        raise ValueError('样本导出必须使用 cwd 内的相对路径')
                    env[key] = value
                proxy_command=[sys.executable, str(code_root / 'native/proxy.py'), '--direct',
                                          *(['--command-task',entry['command_task']] if entry.get('command_task') else []),
                                          *entry['command']]
                if args.durable:
                    child=owners.spawn('client:'+entry['id'],proxy_command,entry['cwd'],env,directory/'console.log',entry=entry)
                else:
                    child=subprocess.Popen(proxy_command,cwd=entry['cwd'],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                queue.started(entry['id'])
                active.append((child, log, entry, directory))
                save_driver()
            for item in list(active):
                child, log, entry, directory = item
                if child.poll() is None:
                    continue
                log.close()
                active.remove(item)
                refresh_queue()
                queue.finished(entry['id'])
                # 每个 proxy 独占 PID；按请求里的启动身份关联 job，不能混用并发结果。
                requests = [p for p in (run / 'requests').glob('*.json')
                            if json.loads(p.read_text()).get('proxy_pid') == child.pid]
                result_path = run / 'jobs' / requests[0].stem / 'result.json' if len(requests) == 1 else None
                result = json.loads(result_path.read_text()) if result_path and result_path.exists() else dict(
                    return_code=125, execution_confirmed=False, infrastructure_error='proxy 缺少最终证据')
                if args.continue_on_error and task_error(result):
                    result['task_error'] = True
                result.setdefault('session', entry.get('session', DEFAULT_SESSION))
                result.setdefault('node', None)
                result.update(id=entry['id'], clause=entry['clause'], outcome=outcome(result),
                              timed_out=result['return_code'] == 124 and not result.get('cancelled', False),
                              client_log=str(directory / 'console.log'))
                job_id = requests[0].stem if len(requests) == 1 else 'client-' + str(child.pid)
                result = record_driver_result(run, job_id, result)
                if result.get('state_db_error') and not code:
                    code = 125
                save_driver()
                print(json.dumps(result, ensure_ascii=False), flush=True)
                if stops_batch(result, args.continue_on_timeout, args.continue_on_error):
                    code = 125 if result.get('infrastructure_error') else result['return_code'] or 1
                    (run / 'stop').touch()
            if time.monotonic() >= next_report:
                reports = {p.parent.name: json.loads(p.read_text()) for p in (run / 'jobs').glob('*/progress.json')}
                atomic_json(run / 'progress.json', dict(updated=time.time(), pending=len(pending),
                    active=len(active), jobs=reports))
                print(json.dumps(dict(progress=str(run / 'progress.json'), active=len(active),
                                      pending=len(pending)), ensure_ascii=False), file=sys.stderr, flush=True)
                next_report = time.monotonic() + 10
            if active and (not args.durable or (run / 'stop').exists()) and controller.poll() is not None:
                code = 125
                for child, log, entry, directory in active:
                    if child.poll() is None:
                        child.terminate()
            time.sleep(.05)
        if (run / 'problem.json').exists():
            problem = json.loads((run / 'problem.json').read_text())
            if problem.get('infrastructure_error'):
                code = 125
            elif not code:
                code = 1
        if controller.poll() not in (None, 0) and not code:
            code = 125
        return 128 + received[0] if received else code
    except (ValueError, RuntimeError, OSError, sqlite3.Error):
        code = 125
        raise
    finally:
        if released:
            for _,log,_,_ in active:log.close()
        else:
            (run / 'stop').touch()
            for child, log, entry, directory in active:
                if child.poll() is None:
                    child.terminate()
                try:
                    child.wait(timeout=40)
                finally:
                    log.close()
            if controller is not None:
                try:
                    controller.wait(timeout=shutdown_timeout(config.get('native', {})))
                except subprocess.TimeoutExpired:
                    controller.terminate()
                    controller.wait(timeout=40)
            owners.close()
            atomic_json(run / 'ended.json', dict(return_code=128 + received[0] if received else code,
                                                controller_return_code=controller.returncode if controller else None))
            write_summary(run, 128 + received[0] if received else code)
        if driver_lock:driver_lock.close()
        for number, handler in previous.items():
            signal.signal(number, handler)


if __name__ == '__main__':
    sys.modules.setdefault('scheduler.scripts.run_remote',sys.modules[__name__])
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
        print('scheduler: ' + str(error), file=sys.stderr)
        raise SystemExit(125)
