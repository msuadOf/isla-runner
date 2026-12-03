"""网络恢复配置；求解参数和资源停止规则不在此处改变。"""
import json
import math

DEFAULTS = dict(enabled=True, preflight_attempts=3, preflight_timeout=20,
                retry_backoff=2, probe_interval=10, grace_seconds=180, rpc_timeout=15)


def settings(native):
    values = native.get('resilience', {})
    if not isinstance(values, dict) or set(values) - DEFAULTS.keys():
        raise ValueError('native.resilience 字段非法')
    result = dict(DEFAULTS, **values)
    if type(result['enabled']) is not bool:
        raise ValueError('resilience.enabled 必须为布尔值')
    if type(result['preflight_attempts']) is not int or result['preflight_attempts'] < 1:
        raise ValueError('preflight_attempts 必须为正整数')
    for key in DEFAULTS.keys() - {'enabled', 'preflight_attempts'}:
        value = result[key]
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f'resilience.{key} 必须为有限正数')
    return result



def resource_problem(problem):
    return bool(problem) and any(word in problem for word in (
        'RSS', '可用内存', '可用空间', 'OOM', '缓存与输出', '日志超过'))


def shutdown_timeout(native):
    config = settings(native)
    return max(100, config['grace_seconds'] + 2 * config['rpc_timeout'] + 60) if config['enabled'] else 100


def append_infrastructure_event(run, record):
    with (run / 'infrastructure-events.jsonl').open('a') as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def cleanup_confirmed(cleanup, attempt):
    return isinstance(cleanup, dict) and all(cleanup.get(key) == value for key, value in (
        ('status', 'absent'), ('job_id', attempt['job_id']), ('attempt_id', attempt['attempt_id'])))


def write_summary(run, return_code):
    """outcomes 只计最终 job；迟到真实错误按 job 去重，LOST 另记基础设施。"""
    from scheduler.native.common import atomic_json
    from scheduler.scripts.run_remote import INCOMPLETE_COUNTS, outcome
    outcomes = {}
    solver_errors = set()
    resource_problems = set()
    def account(job_id, result, direct=False):
        problem = result.get('problem')
        if resource_problem(problem):
            resource_problems.add(job_id)
        elif ((problem and problem != result.get('infrastructure_error')) or result.get('error_count') or
              any((result.get('summary') or {}).get(k, 0) for k in INCOMPLETE_COUNTS) or
              (not result.get('infrastructure_error') and not result.get('infrastructure_lost') and
               (outcome(result) in ('error', 'sample-error') or direct and outcome(result) == 'partial'))):
            solver_errors.add(job_id)
    for path in (run / 'jobs').glob('*/result.json'):
        result = json.loads(path.read_text())
        label = outcome(result)
        outcomes[label] = outcomes.get(label, 0) + 1
        state = path.parent / 'state.json'
        job = json.loads(state.read_text()) if state.exists() else {}
        account(path.parent.name, result, job.get('manifest', {}).get('direct', False))
    path = run / 'infrastructure-summary.json'
    infrastructure = json.loads(path.read_text()) if path.exists() else dict(counts={}, total=0)
    unresolved = []
    for path in (run / 'jobs').glob('*/attempts/*/state.json'):
        old = json.loads(path.read_text())
        if old['state'] != 'LOST':
            continue
        result_path = path.parent / 'result.json'
        result = json.loads(result_path.read_text()) if result_path.exists() else {}
        cleanup_path = path.parent / 'cleanup.json'
        cleanup = json.loads(cleanup_path.read_text()) if cleanup_path.exists() else None
        if not result.get('execution_confirmed') and not cleanup_confirmed(cleanup, old):
            unresolved.append(dict(job_id=old['job_id'], attempt_id=old['attempt_id'], node=old['node']))
        if result:
            account(old['job_id'], result, old.get('manifest', {}).get('direct', False))
    infrastructure['unresolved_attempts'] = unresolved
    atomic_json(run / 'summary.json', dict(return_code=return_code, outcomes=outcomes,
                solver_errors=len(solver_errors), resource_problems=len(resource_problems), infrastructure=infrastructure,
                reload=json.loads((run/'reload-summary.json').read_text()) if (run/'reload-summary.json').exists() else dict(total=0,counts={})))
