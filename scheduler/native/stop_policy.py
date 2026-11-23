"""区分任务自身错误与必须全停的资源／基础设施问题。"""
import signal

from scheduler.native.resilience import resource_problem


SOLVER_TIMEOUT_DROPPED_PATHS_EXIT_CODE = 66
PATH_FAILURE_EXIT_CODES = (SOLVER_TIMEOUT_DROPPED_PATHS_EXIT_CODE, 101, 128 + signal.SIGABRT, -signal.SIGABRT)

INCOMPLETE_COUNTS = ('errors', 'unfinished-paths', 'execution-timeouts', 'smt-timeouts',
                     'omitted-cases', 'model-query-timeouts', 'pending-batches')


def task_error(result, *, require_confirmed=True):
    """进度只用于避免提前全停；最终放行必须确认监督器及后代已结束。"""
    if require_confirmed and not result.get('execution_confirmed'):
        return False
    if (result.get('execution_confirmed') is False or result.get('infrastructure_error') or result.get('config_error')
            or result.get('infrastructure_lost') or result.get('remote_state') == 'unknown'):
        return False
    problem = result.get('problem')
    if resource_problem(problem):
        return False
    # 无法识别的 problem 不能借同时存在的求解错误放行。
    known_problem = problem and (problem in result.get('errors', []) or
        str(problem).startswith(('错误', 'error:')) or any(word in str(problem) for word in
        ('panicked', 'does not exist', 'Poison', '执行错误:', 'SpeculativeRejectReason::UnknownExtern')))
    if problem and not known_problem:
        return False
    if (known_problem or result.get('error_count') or result.get('errors') or
            any((result.get('summary') or {}).get(k, 0) for k in INCOMPLETE_COUNTS)):
        return True
    # 纯墙钟超时与普通取消各用原策略；不能混入执行错误选项。
    code = result.get('return_code')
    return (require_confirmed and (code in PATH_FAILURE_EXIT_CODES or
            not result.get('cancelled') and code not in (None, 0, 124, 130, 143)))


def stop_on_progress(report, continue_on_error=False):
    from scheduler.native.worker import rss_termination
    return bool(report.get('problem') and not rss_termination(report)
                and not (continue_on_error and task_error(report, require_confirmed=False)))
