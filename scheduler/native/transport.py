"""SSH 只启动固定 worker；业务 argv 和路径通过 JSON / 二进制 stdin 传递。"""
import json
import os
from pathlib import Path
import select
import shlex
import subprocess
import sys
import tempfile
import threading
import time

SOURCE = (Path(__file__).with_name('worker.py')).read_text()


def command(node):
    argv = [sys.executable if node.get('local') else 'python3', '-u', '-c', SOURCE]
    if node.get('local'):
        return argv
    return ['ssh', '-F', '/dev/null', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=5', '-o', 'ServerAliveCountMax=3',
            node['ssh_user'] + '@' + node['address'], shlex.join(argv)]


def errors(child):
    child.stderr.seek(0)
    return child.stderr.read(65536).decode(errors='replace')


def close(child):
    if child.poll() is None:
        child.kill()
    child.wait()
    for stream in (child.stdin, child.stdout, child.stderr):
        if stream is not None and not stream.closed:
            stream.close()


def start(node, request, timeout=None):
    # SSH 诊断不占有限容量的 pipe；错误再从临时文件有界读取。
    stderr = tempfile.TemporaryFile()
    try:
        child = subprocess.Popen(command(node), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=stderr, bufsize=0)
    except Exception:
        stderr.close()
        raise
    child.stderr = stderr
    expired = threading.Event()
    def expire():
        expired.set()
        child.kill()
    timer = threading.Timer(timeout, expire) if timeout is not None else None
    if timer:
        timer.start()
    try:
        data = (json.dumps(dict(request, work_dir=node['work_dir'])) + '\n').encode()
        while data:
            data = data[child.stdin.write(data):]
        return child
    except Exception as error:
        close(child)
        if expired.is_set():
            raise TimeoutError(f"{request['action']} 请求写入超时") from error
        raise
    finally:
        if timer:
            timer.cancel()
            timer.join()


def response(child):
    buffer = getattr(child, '_response_buffer', b'')
    while b'\n' not in buffer:
        chunk = os.read(child.stdout.fileno(), 65536)
        if not chunk:
            code = child.wait()
            raise RuntimeError(f'worker 连接结束 ({code})：' + errors(child))
        buffer += chunk
    line, child._response_buffer = buffer.split(b'\n', 1)
    return json.loads(line)


def stage(node, workspace, generation, entries, cancelled=lambda: False):
    child = start(node, dict(action='stage', workspace=workspace, generation=generation,
                            entries=entries, local=node.get('local', False)))
    finished = threading.Event()

    def watchdog():
        deadline = time.monotonic() + 300
        while not finished.wait(.1):
            if cancelled() or time.monotonic() >= deadline:
                child.kill()
                return

    thread = threading.Thread(target=watchdog)
    thread.start()
    try:
        missing = response(child)['missing']
        objects = {e['digest']: e for e in entries.values()}
        for key in missing:
            with open(objects[key]['source'], 'rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    view = memoryview(chunk)
                    while view:
                        view = view[child.stdin.write(view):]
        result = response(child)
        child.stdin.close()
        if child.wait() != 0:
            raise RuntimeError(errors(child))
        return result
    finally:
        finished.set()
        thread.join()
        close(child)


def execute(node, request, cancelled, event, policy=None):
    child = start(node, dict(request, action='execute'))
    # 单一 IO 循环：心跳写入不能把退出线程卡在 Python pipe 锁上。
    os.set_blocking(child.stdin.fileno(), False)
    os.set_blocking(child.stdout.fileno(), False)
    buffer = b''
    next_heartbeat = 0
    interval = min(2, request.get('lease_seconds', 60) / 3)
    try:
        while True:
            if time.monotonic() >= next_heartbeat:
                message = (json.dumps({'cancel': cancelled(), 'resource_policy':policy() if policy else None}) + '\n').encode()
                try:
                    written = os.write(child.stdin.fileno(), message)
                    if written != len(message):
                        raise RuntimeError('控制消息未完整写入')
                except BlockingIOError:
                    pass  # 租约仍由 worker 在控制通道不可用时结束任务。
                except BrokenPipeError:
                    pass  # 继续读取已落盘的最终结果。
                next_heartbeat = time.monotonic() + interval
            if not select.select([child.stdout], [], [], min(interval, .1))[0]:
                continue
            chunk = os.read(child.stdout.fileno(), 65536)
            if not chunk:
                code = child.wait()
                raise RuntimeError(f'worker 连接结束 ({code})：' + errors(child))
            buffer += chunk
            while b'\n' in buffer:
                line, buffer = buffer.split(b'\n', 1)
                message = json.loads(line)
                event(message)
                if 'result' in message:
                    return message['result']
    finally:
        child.stdin.close()  # EOF 由 worker 转发给原监督器；不提前终止清理。
        try:
            child.wait(timeout=25)
        except subprocess.TimeoutExpired:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
        close(child)


def inspect(node, job_id, attempt_id):
    child = start(node, {'action': 'inspect', 'job_id': job_id, 'attempt_id': attempt_id})
    timer = threading.Timer(15, child.kill)
    timer.start()
    try:
        reply = response(child)
        child.stdin.close()
        child.wait(timeout=5)
        return reply.get('result')
    finally:
        timer.cancel()
        timer.join()
        close(child)


def usage(node, extra_paths=()):
    started = time.monotonic()
    phase = 'SSH／Python启动或读取请求'
    child = start(node, dict(action='usage', extra_paths=list(extra_paths), progress=True))
    expired = threading.Event()
    def expire():
        expired.set()
        child.kill()
    # 单次查询仍有界；失败由controller按节点暂停并退避，不能伪造完整资源值。
    timer = threading.Timer(60, expire)
    timer.start()
    try:
        while True:
            report = response(child)
            if 'usage_phase' not in report:
                break
            phase = report['usage_phase']
        child.stdin.close()
        if child.wait(timeout=5) != 0:
            raise RuntimeError(errors(child))
        return report
    except Exception as error:
        if expired.is_set():
            raise TimeoutError(f"{node.get('name', 'node')} 资源查询在60秒内未返回，已结束查询worker；最后阶段={phase}，耗时{time.monotonic() - started:.2f}秒") from error
        raise
    finally:
        timer.cancel()
        timer.join()
        close(child)


def rpc(node, request, timeout=15):
    """截止时间覆盖启动、完整 JSON 行及退出；半条响应也不能无限等待。"""
    started = time.monotonic()
    child = start(node, request, timeout=timeout)
    remaining = max(.001, timeout - (time.monotonic() - started))
    expired = threading.Event()
    def expire():
        expired.set()
        child.kill()
    timer = threading.Timer(remaining, expire)
    timer.start()
    try:
        reply = response(child)
        child.stdin.close()
        if child.wait(timeout=timeout) != 0:
            raise RuntimeError(errors(child))
        return reply
    except Exception as error:
        if expired.is_set():
            raise TimeoutError(f"{request['action']} 在 {timeout} 秒内未完成") from error
        raise
    finally:
        timer.cancel()
        timer.join()
        close(child)


def owner(node, session, grace_seconds, timeout=20, generation=0, *, require_existing=False):
    return rpc(node, dict(action='resilient-owner', session=session,
                         grace_seconds=grace_seconds, controller_generation=generation,
                         require_existing=require_existing), timeout)


def observe(node, job_id, attempt_id, cancelled=False, timeout=15, log_offset=None,
            resource_policy=None, session=None, generation=0, *, require_lease=False, retired=None):
    request = dict(action='observe', job_id=job_id, attempt_id=attempt_id,
                   cancel=cancelled, log_offset=log_offset, resource_policy=resource_policy,
                   session=session, controller_generation=generation, require_lease=require_lease)
    if retired is not None:
        request['retired'] = retired
    return rpc(node, request, timeout)


def execute_resilient(node, request, cancelled, event, timeout=15, interval=2, policy=None):
    rpc(node, dict({k:v for k,v in request.items() if k not in ('detach','detach_event','cursor')}, action='launch'), timeout)
    return follow_resilient(node, request, cancelled, event, timeout, interval, policy)


class HandoverDetached(BaseException):
    """专门离开观察循环；不能被普通执行失败分支当成取消。"""


def probe(node, job_id, attempt_id, timeout=15):
    return rpc(node, dict(action='probe', job_id=job_id, attempt_id=attempt_id), timeout)


def follow_resilient(node, request, cancelled, event, timeout=15, interval=2, policy=None):
    cursor = request.setdefault('cursor', {})
    offset = cursor.get('offset', 0)
    sent = cursor.get('sent', 0)
    while True:
        if request.get('detach') and request['detach']():
            raise HandoverDetached()
        reply = observe(node, request['job_id'], request['attempt_id'], cancelled(), timeout,
                        log_offset=offset if request['manifest'].get('direct') or sent < 1024 * 1024 else None,
                        resource_policy=policy() if policy else None,session=request.get('session'),generation=request.get('controller_generation',0))
        if 'progress' in reply:
            event({'progress': reply['progress']})
        if reply.get('attempt'):
            event(dict(state='RUNNING', attempt=reply['attempt']))
        if 'log' in reply:
            event({'log': reply['log']})
            offset = reply['log_offset']
            sent += 4096
            cursor.update(offset=offset, sent=sent)
        if 'result' in reply:
            return reply['result']
        if reply.get('worker-error'):
            raise RuntimeError(reply['worker-error']['error'])
        if reply.get('unknown'):
            raise RuntimeError('attempt 尚未确认启动')
        if request.get('detach_event'):
            request['detach_event'].wait(interval)
        else:
            time.sleep(interval)
