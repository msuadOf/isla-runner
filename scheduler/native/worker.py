#!/usr/bin/env python3
"""通过 SSH 发送的独立标准库 worker；stdin/stdout 是结构化协议。"""
import base64
import fcntl
import errno
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import select
import time
import uuid


DEFAULT_STORAGE_THRESHOLD_ACTION = 'warn'
MIN_FREE_DISK_BYTES = 10 * 1024**3
STORAGE_IO_ERRORS = ('No space left on device', 'Disk quota exceeded', 'Input/output error')


class LogSummary:
    """增量读取节点日志，只保存最后快照和有界错误；不传输产物。"""
    def __init__(self, path, started=None):
        self.path = Path(path)
        self.started = started
        self.last_activity = None
        self.offset = 0
        self.pending = b''
        self.snapshots = {}
        self.errors = []
        self.error_count = 0
        self.problem = None
        self.infrastructure_error = None

    def update(self):
        if not self.path.exists():
            return
        with self.path.open('rb') as stream:
            stream.seek(self.offset)
            while True:
                chunk = stream.read(65536)
                if not chunk:
                    break
                self.offset += len(chunk)
                if self.started is not None:
                    self.last_activity = time.monotonic()
                lines = (self.pending + chunk).split(b'\n')
                self.pending = lines.pop()[-65536:]
                for raw in lines:
                    line = raw.decode(errors='replace')
                    if any(message in line for message in STORAGE_IO_ERRORS):
                        self.infrastructure_error = line[:1000]
                    elif line.startswith(('错误', 'error:', '[PATH_LIMIT_PANIC]')) or any(word in line for word in (
                            'panicked', 'does not exist', 'Poison', '执行错误:')):
                        self.error_count += 1
                        self.errors = (self.errors + [line[:1000]])[-20:]
                        self.problem = line[:1000]
                    for name in ('MERGE_STATS_SNAPSHOT', 'FORK_STATS_SNAPSHOT', 'ARM_UNSUPPORTED_SNAPSHOT'):
                        if line.startswith('[' + name + ']'):
                            try:
                                stats = json.loads(line.split(']', 1)[1])
                            except ValueError:
                                continue
                            self.snapshots[name] = stats
                            reasons = stats.get('failure_reasons', stats.get('reason_counts', {}))
                            # 普通合并拒绝只记录，是否完成由外限及最终执行结果判断。
                            if reasons.get('SpeculativeRejectReason::UnknownExtern', 0):
                                self.problem = '合并遇到 SpeculativeRejectReason::UnknownExtern'

    def result(self):
        result = dict(snapshots=self.snapshots, errors=self.errors, error_count=self.error_count,
                      problem=self.infrastructure_error or self.problem, log_bytes=self.offset)
        if self.infrastructure_error:
            result['infrastructure_error'] = self.infrastructure_error
        return result


def output_summary(cwd, clause):
    """summary 位于 isarch JSON 首部，不把可能很大的 gen 数组载入内存。"""
    path = Path(cwd) / 'output' / f'rv64_z{clause}.json'
    if not path.exists():
        return None
    with path.open('rb') as stream:
        header = stream.read(65536).decode(errors='replace')
    import re
    match = re.match(r'\s*\{\s*"summary"\s*:\s*', header)
    if not match:
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(header[match.end():])
        return value
    except ValueError:
        return None


def direct_result(cwd, clause, log_summary, argv=()):
    log_summary.update()
    result = log_summary.result()
    result['summary'] = output_summary(cwd, clause)
    for index, token in enumerate(argv):
        if token == '--check-samples-report' or token.startswith('--check-samples-report='):
            name = token.split('=', 1)[1] if '=' in token else argv[index + 1]
            path = Path(cwd) / name
            if path.exists():
                report = json.loads(path.read_text())
                result['sample_report'] = {key: report[key] for key in
                    ('completed', 'sample_total', 'unaccepted_sample_ids', 'inconsistent') if key in report}
    path = Path(cwd) / 'output' / f'rv64_z{clause}.json'
    result['cases'] = None
    if path.exists():
        with path.open('rb') as stream:
            result['cases'] = sum(line.startswith(b'      "path-signature":') for line in stream)
    return result


def process_rss(pid):
    """只统计本任务的后代，不读取其他用户目录。"""
    pending, seen, total = [pid], set(), 0
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        try:
            for line in Path(f'/proc/{current}/status').read_text().splitlines():
                if line.startswith('VmRSS:'):
                    total += int(line.split()[1]) * 1024
            pending.extend(map(int, Path(f'/proc/{current}/task/{current}/children').read_text().split()))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return total


def memory_state():
    """Linux节点的可用内存及全机OOM计数；不把空闲页误当可用内存。"""
    fields = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
    counters = dict(line.split() for line in Path('/proc/vmstat').read_text().splitlines())
    return int(fields['MemAvailable'].split()[0]) * 1024, int(counters['oom_kill'])


def progress(cwd, pid, summary, resource_limits=None, *, storage_threshold_action=DEFAULT_STORAGE_THRESHOLD_ACTION):
    summary.update()
    now = time.monotonic()
    # 排队时已创建的空文件没有运行期写入；mtime只作诊断，不参与停写判定。
    running = None if summary.started is None else max(0, now - summary.started)
    idle = None if summary.last_activity is None else max(0, now - summary.last_activity)
    result = dict(summary.result(), running_seconds=running, log_idle_seconds=idle,
                  rss_bytes=process_rss(pid), updated=time.time(),
                  log_mtime=summary.path.stat().st_mtime if summary.path.exists() else None,
                  free_bytes=shutil.disk_usage(cwd).free)
    limits = resource_limits or {}
    rss_limit = limits.get('rss_limit_bytes', 32 * 1024**3)
    memory_floor = limits.get('min_available_memory_bytes', 0)
    if rss_limit and result['rss_bytes'] > rss_limit:
        result['rss_resource_terminated'] = True
        result['problem'] = result.get('problem') or f'本任务 RSS 超过 {rss_limit / 1024**3:g}GiB'
    if memory_floor or limits.get('stop_on_oom'):
        available, oom_count = memory_state()
        result.update(memory_available_bytes=available, oom_kill_count=oom_count)
        # 节点内存与全机OOM仅作诊断，不据此取消本任务或其他任务。
    if result['free_bytes'] < MIN_FREE_DISK_BYTES:
        threshold = '节点可用空间低于 10GiB'
        if storage_threshold_action == 'warn':
            result['storage_warning'] = threshold
        else:
            result['problem'] = threshold
    stall = limits.get('log_stall_seconds', 0)
    if stall and running is not None and idle is not None and idle > stall:
        result['problem'] = f'日志超过 {stall / 60:g} 分钟未更新'
    return result



def rss_termination(report):
    """只有已标记的纯任务内存终止可隔离，真实错误始终优先。"""
    counts=('errors','unfinished-paths','execution-timeouts','smt-timeouts',
            'omitted-cases','model-query-timeouts','pending-batches')
    sample=report.get('sample_report') or {}
    return bool(report.get('rss_resource_terminated') and
                not report.get('infrastructure_error') and
                str(report.get('problem','')).startswith('本任务 RSS') and
                not report.get('error_count') and not report.get('errors') and
                not any((report.get('summary') or {}).get(k,0) for k in counts) and
                not sample.get('unaccepted_sample_ids') and not sample.get('inconsistent'))


class MemoryGuard:
    """只把payload放入用户scope，监督器留在外面记录可信退出证据。"""
    def __init__(self,manifest):
        self.enabled=manifest.get('memory_guard','none')=='systemd-run'
        self.command_task=manifest.get('command_task')
        self.index=manifest.get('binary_index',0)
        self.unit='isla-isarch-'+uuid.uuid4().hex+'.scope'
        self.limit=(manifest.get('resource_limits') or {}).get('rss_limit_bytes',32*1024**3)
        if self.enabled and self.limit<=0:raise ValueError('systemd-run 需要正的单任务 RSS 上限')
        self.path=None;self.oom=False;self.error=None;self.last_query=0;self.evidence={}
        self.env=dict(os.environ)
        if self.enabled:
            runtime='/run/user/'+str(os.getuid())
            self.env.setdefault('XDG_RUNTIME_DIR',runtime)
            self.env.setdefault('DBUS_SESSION_BUS_ADDRESS','unix:path='+runtime+'/bus')

    def wrap(self,command):
        if not self.enabled:return list(command)
        if self.command_task and (self.index!=10 or len(command)!=13 or
                command[2:9]!=['run','--clause',self.command_task['id'],'--',
                               'timeout','--signal=TERM','--kill-after=30s'] or
                command[10]!='python3' or Path(command[11]).name!='commands.py'):
            raise ValueError('command_task 无法使用标准 timeout/launcher 包裹 scope，拒绝无保护执行')
        prefix=['systemd-run','--user','--scope','--quiet','--unit='+self.unit,
                '-p','MemoryMax='+str(self.limit),'-p','MemorySwapMax=0','--']
        return [*command[:self.index],*prefix,*command[self.index:]]

    def run(self,args):
        return subprocess.run(['systemctl','--user',*args],env=self.env,
                              capture_output=True,text=True,timeout=3)

    def poll(self,final=False):
        if not self.enabled:return False
        try:
            if final or self.path is None and time.monotonic()-self.last_query>=1:
                self.last_query=time.monotonic()
                report=self.run(['show',self.unit,'--property=ControlGroup','--property=Result'])
                if report.returncode==0:
                    fields=dict(line.split('=',1) for line in report.stdout.splitlines() if '=' in line)
                    self.evidence['systemd_result']=fields.get('Result')
                    self.oom=self.oom or fields.get('Result')=='oom-kill'
                    if fields.get('ControlGroup'):
                        path=Path('/sys/fs/cgroup')/fields['ControlGroup'].lstrip('/')
                        if path.resolve().is_relative_to(Path('/sys/fs/cgroup')):self.path=path
            if self.path is not None:
                events=self.path/'memory.events'
                if events.exists():
                    counters=dict(line.split() for line in events.read_text().splitlines())
                    self.evidence['memory_events']=counters
                    self.oom=self.oom or int(counters.get('oom_kill',0))>0 or int(counters.get('oom_group_kill',0))>0
        except (OSError,ValueError,subprocess.TimeoutExpired) as error:self.error=str(error)
        return self.oom

    def update_limit(self,limits):
        limit=(limits or {}).get('rss_limit_bytes',32*1024**3)
        if not self.enabled or limit==self.limit:return
        if limit<=0:raise ValueError('systemd-run 不能改为无界内存')
        try:
            report=self.run(['set-property','--runtime',self.unit,'MemoryMax='+str(limit),'MemorySwapMax=0'])
            if report.returncode==0:self.limit=limit;self.error=None
            else:self.error=report.stderr.strip()
        except (OSError,subprocess.TimeoutExpired) as error:self.error=str(error)

    def kill(self):
        if self.enabled:
            try:self.run(['kill','--kill-who=all','--signal=KILL',self.unit])
            except (OSError,subprocess.TimeoutExpired) as error:self.error=str(error)

    def finish(self,result,hit=False,problem=None):
        self.poll(final=True)
        if self.oom or hit or result.get('cancelled'):self.kill()
        if hit or self.oom:
            result['rss_resource_terminated']=True
            result['problem']=result.get('problem') or problem or ('本任务 RSS scope OOM' if self.oom else '本任务 RSS 轮询上限触发')
        if self.enabled:
            result['memory_guard']=dict(mode='systemd-run',unit=self.unit,memory_max=self.limit,oom_killed=self.oom,error=self.error,evidence=self.evidence)
        return result


DISCONNECTED = False
ACTIVE_CHILD = None
PENDING = b''


def read_line():
    global PENDING
    while b'\n' not in PENDING:
        chunk = os.read(0, 65536)
        if not chunk:
            if PENDING:
                raise EOFError('不完整的协议消息')
            return b''
        PENDING += chunk
    line, PENDING = PENDING.split(b'\n', 1)
    return line


def read_bytes(size):
    global PENDING
    if PENDING:
        chunk, PENDING = PENDING[:size], PENDING[size:]
        return chunk
    return os.read(0, size)


def emit(value):
    global DISCONNECTED
    if DISCONNECTED:
        return
    payload = memoryview((json.dumps(value, ensure_ascii=False) + '\n').encode())
    deadline = time.monotonic() + 2
    while payload:
        try:
            # 日志管道拥塞不得阻塞控制消息和租约清理。
            if not select.select([], [1], [], max(0, deadline - time.monotonic()))[1]:
                DISCONNECTED = True
                return
            written = os.write(1, payload)
            payload = payload[written:]
        except BlockingIOError:
            continue
        except BrokenPipeError:
            DISCONNECTED = True
            return


def save(path, value):
    temp = path.with_name(path.name + '.tmp-' + uuid.uuid4().hex)
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    os.replace(temp, path)


def safe(root, name):
    path = root / name
    if (Path(name).is_absolute() or '..' in Path(name).parts
            or not path.resolve().is_relative_to(root.resolve())):
        raise ValueError('路径越界')
    return path


def object_path(cache, key):
    if len(key) != 66 or key[-2:] not in ('-x', '-r') or any(c not in '0123456789abcdef' for c in key[:64]):
        raise ValueError('非法对象标识')
    return cache / 'objects' / key


def stage(base, request):
    cache = safe(base / 'cache', request['workspace'])
    (cache / 'objects').mkdir(parents=True, exist_ok=True)
    with (cache / 'stage.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        unique = {entry['digest']: entry for entry in request['entries'].values()}
        missing = []
        for key, entry in unique.items():
            target = object_path(cache, key)
            if (type(entry['size']) is not int or entry['size'] < 0
                    or entry['mode'] != (0o555 if key.endswith('-x') else 0o444)
                    or target.is_symlink()):
                raise ValueError('非法缓存对象元数据')
            if target.is_file() and target.stat().st_size == entry['size']:
                continue
            if request.get('local') and entry.get('source'):
                source = Path(entry['source'])
                if source.is_file() and source.stat().st_size == entry['size']:
                    # source 是主控已冻结的只读对象，绝不链接原始工作文件。
                    if target.exists():
                        raise RuntimeError('缓存对象大小冲突')
                    try:
                        os.link(source, target)
                    except OSError as error:
                        if error.errno != errno.EXDEV:
                            raise
                        temporary = target.with_name('.partial-' + uuid.uuid4().hex)
                        try:
                            shutil.copy2(source, temporary)
                            os.replace(temporary, target)
                        finally:
                            temporary.unlink(missing_ok=True)
                    continue
            missing.append(key)
        emit({'missing': missing})
        for key in missing:
            entry = unique[key]
            fd, temporary = tempfile.mkstemp(dir=cache / 'objects', prefix='.partial-')
            digest = hashlib.sha256()
            try:
                remaining = entry['size']
                with os.fdopen(fd, 'wb') as stream:
                    while remaining:
                        chunk = read_bytes(min(1024 * 1024, remaining))
                        if not chunk:
                            raise EOFError('缓存传输中断')
                        remaining -= len(chunk)
                        digest.update(chunk)
                        stream.write(chunk)
                if digest.hexdigest() != key[:64]:
                    raise RuntimeError('缓存内容校验失败')
                os.chmod(temporary, entry['mode'])
                os.replace(temporary, object_path(cache, key))
            finally:
                Path(temporary).unlink(missing_ok=True)
        generation = safe(cache / 'generations', request['generation'])
        generation.mkdir(parents=True, exist_ok=True)
        save(generation / 'manifest.json', request['entries'])
        (generation / 'READY').touch()
        emit({'ready': True, 'transferred_bytes': sum(unique[k]['size'] for k in missing)})


def owner(base, request):
    with (base / 'owner.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        unfinished = [str(p.parent) for p in pending_attempts(base)]
        unfinished += [str(p) for p in (base / 'local-unknown').glob('*.json')]
        if unfinished:
            raise RuntimeError('存在未确认的旧 attempt，须先取回证据：' + ', '.join(unfinished[:5]))
        cpus = min(os.cpu_count() or 1, len(os.sched_getaffinity(0)))
        for tool in ('bash', 'timeout', 'python3'):
            if not shutil.which(tool):
                raise RuntimeError('缺少原生工具：' + tool)
        emit({'ready': True, 'cpus': cpus, 'machine': platform.machine(), 'python': sys.version,
              'kernel': platform.release(), 'base': str(base)})
        # run 结束前持续持锁；断线时等待 attempt 的租约清理完成。
        while True:
            line = read_line()
            if not line or json.loads(line).get('close'):
                break
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            pending = [p for p in (base / 'jobs').glob('*/attempt-*/task.json')
                       if not (p.parent / 'result.json').exists()]
            if request.get('owner_run'):
                for path in (Path(request['owner_run'])/'jobs').glob('*/local-running.json'):
                    info=json.loads(path.read_text());pid=info['supervisor_pid']
                    try:
                        values=Path(f'/proc/{pid}/stat').read_text().rsplit(') ',1)[1].split()
                        if values[0] not in ('Z','X') and values[19]==info['supervisor_start']:pending.append(path)
                    except (FileNotFoundError,ProcessLookupError):pass
            if not pending:
                return
            time.sleep(.2)



def detach(session_lock=None):
    """只分离本次 worker；任务仍由原监督器清理其后代。"""
    pid = os.fork()
    if pid:
        return pid
    if session_lock is not None:
        session_lock.close()
    os.setsid()
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(null, fd)
    if null > 2:
        os.close(null)
    return 0


def pending_attempts(base):
    paths = list((base / 'jobs').glob('*/attempt-*/task.json'))
    paths += list((base / 'jobs').glob('*/attempt-*/accepted.json'))
    return [p for p in paths if not (p.parent / 'result.json').is_file()
            or not json.loads((p.parent / 'result.json').read_text()).get('execution_confirmed', False)]



def session_action(function):
    def locked(base, request):
        with (base / 'owner-session.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return function(base, request, lock)
    return locked


def check_generation(base, request):
    session=json.loads((base/'owner-session.json').read_text())
    generation=session.get('generation',0)
    if request.get('controller_generation',0)!=generation or (generation and request.get('session')!=session.get('session')):
        raise RuntimeError('controller 代次或 owner session 已过期')
    return session


def retired_fence(base, request):
    return safe(safe(base / 'retired', request['job_id']), 'attempt-' + request['attempt_id'] + '.json')


def system_session_process(process, status, uid):
    """识别 procfs 不允许读取 cwd／环境的 SSH 和 PAM 会话进程。"""
    name = status[b'Name'].strip()
    if name in (b'(sd-pam)', b'fusermount3'):
        service = b'0::/user.slice/user-' + uid + b'.slice/user@' + uid + b'.service/'
        groups = (process / 'cgroup').read_bytes().splitlines()
        return (name == b'(sd-pam)' and service + b'init.scope' in groups
                or name == b'fusermount3' and service + b'session.slice/xdg-document-portal.service' in groups)
    if name in (b'sshd', b'sshd-session'):
        parent = process.parent / status[b'PPid'].strip().decode()
        return (parent.stat().st_uid == 0 and (parent / 'comm').read_bytes().strip() == name
                and (process / 'cmdline').read_bytes().startswith(b'sshd: '))
    return False


def attempt_process_present(attempt):
    prefix = os.fsencode(attempt)
    uid = str(os.geteuid()).encode()

    def inside(path):
        path = path.removesuffix(b' (deleted)')
        return path == prefix or path.startswith(prefix + b'/')

    for process in Path('/proc').iterdir():
        if not process.name.isdecimal():
            continue
        try:
            status = dict(line.split(b':', 1) for line in (process / 'status').read_bytes().splitlines()
                          if b':' in line)
            if uid not in status[b'Uid'].split() or status[b'State'].split()[0] in (b'Z', b'X'):
                continue
            try:
                for name in ('cwd', 'fd/0', 'fd/1', 'fd/2'):
                    try:
                        if inside(os.readlink(os.fsencode(process / name))):
                            return True
                    except FileNotFoundError:
                        continue
                for variable in (process / 'environ').read_bytes().split(b'\0'):
                    if variable.startswith(b'TMPDIR=') and inside(variable.removeprefix(b'TMPDIR=')):
                        return True
            except PermissionError:
                if not system_session_process(process, status, uid):
                    raise
        except (FileNotFoundError, ProcessLookupError):
            continue
    return False


def observe_retired_absence(base, request, attempt, session):
    # 与 launch 共用 owner-session.lock。只有明确的 ENOENT 可以进入缺失确认。
    try:
        attempt.lstat()
    except FileNotFoundError:
        pass
    else:
        return dict(unknown=True)
    if not session or session['session'] != request.get('session'):
        return dict(unknown=True)
    retired = request['retired']
    now = time.monotonic()
    if (session.get('generation', 0) <= retired['generation']
            and now - session['last'] < session['grace_seconds']):
        return dict(unknown=True)
    lease = retired['lease_seconds']
    if type(lease) not in (int, float) or not 0 < lease < float('inf'):
        return dict(unknown=True)
    fence_path = retired_fence(base, request)
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    try:
        fence = json.loads(fence_path.read_text())
    except FileNotFoundError:
        fence = {}
    if fence.get('boot_id') != boot:
        # 旧 control.json 已不在。从禁止再接纳起等满一整段 attempt 租约。
        fence = dict(boot_id=boot, fenced_at=now)
        fence_path.parent.mkdir(parents=True, exist_ok=True)
        save(fence_path, fence)
    if now - fence['fenced_at'] < lease or attempt_process_present(attempt):
        return dict(unknown=True)
    return dict(cleanup=dict(status='absent', job_id=request['job_id'], attempt_id=request['attempt_id'],
                             lease_seconds=lease, checked_at=now, **fence))


@session_action
def resilient_owner(base, request, session_lock):
    session_path = base / 'owner-session.json'
    with (base / 'owner.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            session = json.loads(session_path.read_text()) if session_path.exists() else {}
            if session.get('session') != request['session']:
                last = session.get('last')
                age = f'{max(0, time.monotonic() - last):.1f} 秒' if isinstance(last, (int, float)) else '未知'
                raise RuntimeError(f"节点被其他 controller 占用（session={session.get('session', '未知')}，"
                                   f"generation={session.get('generation', '未知')}，距上次心跳 {age}）")
            if request.get('controller_generation',0)<session.get('generation',0):
                raise RuntimeError('controller 代次已过期')
            if request.get('require_existing') and time.monotonic() - session['last'] >= session['grace_seconds']:
                raise RuntimeError('原 owner 租约已过期')
            session['generation']=request.get('controller_generation',0)
            # 同一 run 只接受向前推进的 controller 代次。
            session['last'] = time.monotonic()
            session['grace_seconds']=request['grace_seconds']
            save(session_path, session)
        else:
            if request.get('require_existing'):
                raise RuntimeError('原 owner 租约已释放')
            if pending_attempts(base) or list((base / 'local-unknown').glob('*.json')):
                raise RuntimeError('存在未确认的旧 attempt，须先取回证据')
            for tool in ('bash', 'timeout', 'python3'):
                if not shutil.which(tool):
                    raise RuntimeError('缺少原生工具：' + tool)
            session = dict(session=request['session'], generation=request.get('controller_generation',0),last=time.monotonic(),
                           grace_seconds=request['grace_seconds'])
            save(session_path, session)
            pid = detach(session_lock)
            if not pid:
                try:
                    while True:
                        current = json.loads(session_path.read_text())
                        if time.monotonic() - current['last'] > current['grace_seconds']:
                            break
                        time.sleep(min(.2, current['grace_seconds'] / 3))
                finally:
                    os._exit(0)
        emit(dict(ready=True, cpus=min(os.cpu_count() or 1, len(os.sched_getaffinity(0))),
                  machine=platform.machine(), base=str(base)))


@session_action
def launch(base, request, session_lock):
    session = check_generation(base,request)
    if (session['session'] != request['session'] or
            time.monotonic() - session['last'] > session['grace_seconds']):
        raise RuntimeError('owner 租约失效，拒绝启动')
    try:
        retired_fence(base, request).lstat()
    except FileNotFoundError:
        pass
    else:
        raise RuntimeError('attempt 已退役，拒绝启动')
    job = safe(base / 'jobs', request['job_id'])
    job.mkdir(parents=True, exist_ok=True)
    attempt = safe(job, 'attempt-' + request['attempt_id'])
    with (job / 'launch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not attempt.exists():
            attempt.mkdir()
            save(attempt / 'accepted.json', request)
            save(attempt / 'control.json', dict(last=time.monotonic(), cancel=False))
            pid = detach(session_lock)
            if not pid:
                lock.close()
                try:
                    os.chdir(attempt)
                    execute(base, dict(request, detached=True))
                except Exception as error:
                    # 不伪造监督器已结束；保留异常供主控隔离与重排。
                    save(attempt / 'worker-error.json', dict(error=str(error)))
                finally:
                    if ACTIVE_CHILD is not None and ACTIVE_CHILD.poll() is None:
                        ACTIVE_CHILD.terminate()
                        ACTIVE_CHILD.wait(timeout=35)
                    os._exit(0)
        emit(dict(accepted=True, attempt=str(attempt)))



@session_action
def release_owner(base, request, session_lock):
    path = base / 'owner-session.json'
    session = json.loads(path.read_text()) if path.exists() else {}
    if session.get('session') == request['session']:
        check_generation(base,request)
        session['last'] = 0
        save(path, session)
        session_lock.close()
        with (base / 'owner.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
    emit(dict(released=True))


@session_action
def observe(base, request, session_lock=None):
    session = None
    if (base / 'owner-session.json').exists() or request.get('controller_generation', 0) or request.get('require_lease'):
        session = check_generation(base, request)
    attempt = safe(safe(base / 'jobs', request['job_id']), 'attempt-' + request['attempt_id'])
    if not attempt.is_dir():
        if request.get('retired') is not None:
            return observe_retired_absence(base, request, attempt, session)
        return dict(unknown=True)
    control = attempt / 'control.json'
    old = json.loads(control.read_text()) if control.exists() else {}
    now = time.monotonic()
    if session and (session.get('generation') or request.get('require_lease')):
        if session['session'] != request.get('session'):
            raise RuntimeError('owner session 不匹配')
        if (attempt / 'result.json').exists():
            return probe(base, request)
        accepted = json.loads((attempt / 'accepted.json').read_text())
        if accepted['session'] != session['session']:
            raise RuntimeError('原 attempt 的 owner session 不匹配')
        if now - session['last'] >= session['grace_seconds']:
            raise RuntimeError('原 owner 租约已过期')
        if (attempt / 'lease-expired.json').exists() or now - old['last'] >= accepted['lease_seconds']:
            return dict(probe(base, request), lease_expired=True)
    renewal = dict(old, last=now, cancel=old.get('cancel', False) or request.get('cancel', False))
    if request.get('resource_policy') is not None:renewal['resource_policy']=request['resource_policy']
    save(control,renewal)
    return probe(base, request)


def probe(base, request):
    """只读取原 attempt；不更新控制文件、租约或取消位。"""
    attempt = safe(safe(base / 'jobs', request['job_id']), 'attempt-' + request['attempt_id'])
    if not attempt.is_dir():
        return dict(unknown=True)
    if (attempt / 'result.json').is_file():
        return dict(result=json.loads((attempt / 'result.json').read_text()))
    reply = dict(pending=True)
    if (attempt/'lease-expired.json').exists():reply['lease_expired']=True
    running = attempt / 'running.json'
    if running.exists():
        info = json.loads(running.read_text())
        try:
            stat = Path(f"/proc/{info['worker_pid']}/stat").read_text().rsplit(') ', 1)[1].split()
            alive = stat[0] not in ('Z', 'X') and stat[19] == info['worker_start']
        except (FileNotFoundError, ProcessLookupError):
            alive = False
        if alive:
            reply['attempt'] = str(attempt)
        else:
            reply['worker-error'] = dict(error='worker 已退出但最终证据缺失')
    log = attempt / 'work/stdout.log'
    if request.get('log_offset') is not None and log.exists():
        with log.open('rb') as stream:
            stream.seek(max(request['log_offset'], log.stat().st_size - 4096))
            chunk = stream.read(4096)
            if chunk:
                reply.update(log=base64.b64encode(chunk).decode(), log_offset=stream.tell())
    for name in ('progress', 'worker-error'):
        path = attempt / (name + '.json')
        if path.exists():
            reply[name] = json.loads(path.read_text())
    return reply

def execute(base, request):
    global ACTIVE_CHILD
    job = safe(base / 'jobs', request['job_id'])
    attempt = safe(job, 'attempt-' + request['attempt_id'])
    (base / 'jobs').mkdir(parents=True, exist_ok=True)
    with safe(base / 'jobs', request['job_id'] + '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job.mkdir(exist_ok=True)
        if attempt.exists() and not request.get('detached'):
            if (attempt / 'result.json').exists():
                emit({'result': json.loads((attempt / 'result.json').read_text())})
                return
            raise RuntimeError('相同 lease 已启动，拒绝重复运行')
        attempt.mkdir(exist_ok=request.get('detached', False))
    work = attempt / 'work'
    root = work / 'root'
    root.mkdir(parents=True)
    manifest = request['manifest']
    cache = safe(base / 'cache', request['workspace'])
    generation = safe(cache / 'generations', request['generation'])
    if not (generation / 'READY').is_file():
        raise RuntimeError('generation 尚未 READY')
    for logical, entry in manifest['entries'].items():
        destination = safe(root, logical)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.symlink_to(object_path(cache, entry['digest']))
    cwd = safe(root, manifest['cwd'])
    cwd.mkdir(parents=True, exist_ok=True)
    for name in ('output/log', 'output/trace', 'output/process', 'outputs'):
        (cwd / name).mkdir(parents=True, exist_ok=True)
    for name in manifest['outputs']:
        output = safe(cwd, name)
        if name in manifest.get('output_directories', ['output', 'outputs']) or name.endswith('/'):
            output.mkdir(parents=True, exist_ok=True)
        else:
            output.parent.mkdir(parents=True, exist_ok=True)
    command = list(manifest['effective_argv'])
    loader = manifest.get('loader')
    if loader:
        i = manifest['binary_index']
        library_dir = os.path.relpath(root / '_runtime', cwd)
        command[i:i] = [library_dir + '/' + loader, '--library-path', library_dir,
                         '--argv0', command[i]]
    # 使用远端已预检的 timeout/Python，保留全部业务参数。
    command[0] = sys.executable
    guard=MemoryGuard(manifest)
    command=guard.wrap(command)
    (work / 'tmp').mkdir()
    control = {'last': time.monotonic(), 'cancel': False}
    signal.signal(signal.SIGTERM, lambda number, frame: control.update(cancel=True))
    signal.signal(signal.SIGINT, lambda number, frame: control.update(cancel=True))
    save(attempt / 'task.json', request)
    try:
        with (work / 'stdout.log').open('wb') as log:
            child = subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                     env=dict(guard.env, **manifest['environment'], TMPDIR=str(work / 'tmp')))
    except OSError as error:
        result = dict(job_id=request['job_id'], attempt_id=request['attempt_id'], node=request['node'],
                      attempt=str(attempt), return_code=125, execution_confirmed=True,
                      infrastructure_error=str(error), retrieval='complete')
        save(attempt / 'result.json', result)
        emit({'result': result})
        return
    ACTIVE_CHILD = child
    save(attempt / 'running.json', {'supervisor_pid': child.pid, 'worker_pid': os.getpid(),
                                   'worker_start': Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
                                   'started': time.time(), 'effective_argv': command})
    emit({'state': 'RUNNING', 'attempt': str(attempt), 'pid': child.pid})
    # 同一事件循环读取控制通道，避免守护线程在 Python 退出时持有 stdin 锁。
    global PENDING
    controls, PENDING = PENDING, b''
    control_closed = False
    stopping = False
    lease_expired = False
    sent = 0
    offset = 0
    next_log = 0
    started = time.monotonic()
    summary = LogSummary(work / 'stdout.log', started=started) if manifest.get('direct') or guard.enabled else None
    next_progress = 0
    last_problem = None
    rss_hit=False
    while child.poll() is None:
        if guard.poll():
            rss_hit=True
            last_problem=last_problem or '本任务 RSS scope OOM'
            guard.kill()
            control['cancel']=True
        if request.get('detached'):
            renewal = json.loads((attempt / 'control.json').read_text())
            control['last'] = renewal['last']
            control['cancel'] = control['cancel'] or renewal.get('cancel', False)
            if renewal.get('resource_policy') is not None:
                control['resource_policy']=renewal['resource_policy']
        if not request.get('detached') and not control_closed and select.select([0], [], [], 0)[0]:
            chunk = os.read(0, 65536)
            if chunk:
                controls += chunk
            else:
                control_closed = True
                control['cancel'] = True
        while b'\n' in controls:
            line, controls = controls.split(b'\n', 1)
            message = json.loads(line)
            control['last'] = time.monotonic()
            if message.get('resource_policy') is not None:
                control['resource_policy']=message['resource_policy']
            if message.get('cancel'):
                control['cancel'] = True
        lease_expired = lease_expired or time.monotonic() - control['last'] > request.get('lease_seconds', 60)
        if lease_expired and request.get('detached') and not (attempt/'lease-expired.json').exists():
            save(attempt/'lease-expired.json',dict(expired=True))
        if (DISCONNECTED and not request.get('detached')) or control['cancel'] or lease_expired:
            try:
                supervisor_ready = bool(Path(f'/proc/{child.pid}/task/{child.pid}/children').read_text().strip())
            except FileNotFoundError:
                supervisor_ready = False
            if not stopping and (supervisor_ready or time.monotonic() - started > 2):
                try:
                    child.terminate()  # 原监督器负责其另建 session 的 timeout 与后代。
                except ProcessLookupError:
                    pass
                stopping = True
        if summary and time.monotonic() >= next_progress:
            policy=control.get('resource_policy')
            limits=policy['resource_limits'] if policy else manifest.get('resource_limits')
            guard.update_limit(limits)
            report = progress(cwd, child.pid, summary, limits,
                              storage_threshold_action=manifest.get('storage_threshold_action', DEFAULT_STORAGE_THRESHOLD_ACTION))
            rss_hit=rss_hit or report.get('rss_resource_terminated',False)
            if guard.oom:
                report['rss_resource_terminated']=True
                report['problem']=report.get('problem') or '本任务 RSS scope OOM'
            if policy:report.update(resource_policy_revision=policy['revision'],resource_limits=limits)
            if request.get('detached'):
                save(attempt / 'progress.json', report)
            emit({'progress': report})
            if report.get('problem'):
                if report.get('rss_resource_terminated'):guard.kill()
                last_problem = report['problem']
                control['cancel'] = True
            next_progress = time.monotonic() + 5
        if time.monotonic() >= next_log and (summary or sent < 1024 * 1024):
            with (work / 'stdout.log').open('rb') as stream:
                if summary:
                    stream.seek(max(offset, (work / 'stdout.log').stat().st_size - 4096))
                else:
                    stream.seek(offset)
                chunk = stream.read(4096 if summary else min(4096, 1024 * 1024 - sent))
                offset = stream.tell() - len(chunk)
            if chunk:
                emit({'log': base64.b64encode(chunk).decode(), 'offset': offset})
                offset += len(chunk)
                sent += len(chunk)
            next_log = time.monotonic() + 1
        time.sleep(.05)
    # 快任务可能在第一次定时 tail 前退出，仍回传首块实时日志。
    if sent == 0:
        with (work / 'stdout.log').open('rb') as stream:
            chunk = stream.read(4096)
        if chunk:
            emit({'log': base64.b64encode(chunk).decode(), 'offset': 0})
    code = child.wait()
    code = code if code >= 0 else 128 - code
    with (work / 'stdout.log').open('rb') as stream:
        stream.seek(max(0, (work / 'stdout.log').stat().st_size - 65536))
        tail = stream.read(65536)
    evidence = {}
    clause = manifest.get('clause') or command[command.index('--clause') + 1]
    for path in [(cwd / 'output/process' / f'{clause}-{child.pid}.json')]:
        if path.is_file() and path.stat().st_size <= 1024 * 1024:
            evidence[path.name] = json.loads(path.read_text())
    statuses = {p.name: p.read_text()[:65536] for p in (cwd / 'output').glob('status.*.log')}
    artifacts = []
    for path in (() if manifest.get('direct') else work.rglob('*')):
        if path.is_file() and not path.is_symlink():
            artifacts.append({'path': path.relative_to(attempt).as_posix(), 'size': path.stat().st_size,
                              'partial': code != 0})
    result = {'job_id': request['job_id'], 'attempt_id': request['attempt_id'],
              'node': request['node'], 'attempt': str(attempt), 'return_code': code,
              'cancelled': stopping, 'elapsed_seconds': time.monotonic() - started,
              'tail': base64.b64encode(tail).decode(), 'evidence': evidence, 'statuses': statuses,
              'artifacts': artifacts, 'effective_argv': command, 'retrieval': 'complete',
              'execution_confirmed': len(evidence) == 1
                  and next(iter(evidence.values())).get('return_code') == code
                  and next(iter(evidence.values())).get('supervisor_pid') == child.pid
                  and next(iter(evidence.values())).get('cwd') == str(cwd)}
    if not result['execution_confirmed']:
        result['infrastructure_error'] = '监督器退出证据缺失或不一致，不能确认后代结束'
        result['remote_state'] = 'unknown'
        result['return_code'] = 125
    if request.get('detached') and lease_expired:
        result['infrastructure_lost'] = True
    if summary:
        summary.update()
        result.update(summary.result() if manifest.get('command_task') else direct_result(cwd, clause, summary, command))
    if last_problem:
        result['problem'] = result.get('problem') or last_problem
    guard.finish(result,rss_hit,last_problem)
    save(attempt / 'result.json', result)
    emit({'result': result})


def data(base, request):
    if request['action'] == 'list':
        emit([{'job_id': p.name, 'attempts': [a.name for a in sorted(p.glob('attempt-*'))]}
              for p in sorted((base / 'jobs').iterdir()) if p.is_dir()] if (base / 'jobs').exists() else [])
        return
    job_id = request['job_id']
    if len(job_id) != 32 or any(c not in '0123456789abcdef' for c in job_id):
        raise ValueError('非法 job-id')
    (base / 'jobs').mkdir(parents=True, exist_ok=True)
    with (base / 'jobs' / (job_id + '.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job = safe(base / 'jobs', job_id)
        attempts = sorted(job.glob('attempt-*'))
        if not attempts or any(not (p / 'result.json').is_file() for p in attempts):
            raise RuntimeError('任务不存在或 attempt 未确认结束')
        if request['action'] == 'summary':
            emit([json.loads((p / 'result.json').read_text()) for p in attempts])
        elif request['action'] == 'delete':
            if any(not json.loads((p / 'result.json').read_text()).get('execution_confirmed', False) for p in attempts):
                raise RuntimeError('执行退出证据未确认，拒绝删除')
            shutil.rmtree(job)
            emit({'deleted': job_id})
        elif request['action'] == 'fetch':
            os.set_blocking(1, True)
            with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz', dereference=False) as archive:
                archive.add(job, arcname=job_id)
        else:
            raise ValueError('未知数据操作')


def disk_usage(paths):
    """du 不跟随输入链接，按实际分配块计数，并消除父子路径重复。"""
    roots = []
    for path in sorted({Path(p).resolve() for p in paths}, key=lambda p: len(p.parts)):
        if path.exists() and not any(path.is_relative_to(parent) for parent in roots):
            roots.append(path)
    total = 0
    deadline = time.monotonic() + 45
    for path in roots:
        for attempt in range(3):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('du资源扫描在45秒内未完成')
            try:
                result = subprocess.run(['du', '-s', '-B1', '--', str(path)], capture_output=True, text=True,
                                        env=dict(os.environ, LC_ALL='C'), timeout=remaining)
            except subprocess.TimeoutExpired as error:
                raise TimeoutError('du资源扫描在45秒内未完成，扫描子进程已清理') from error
            if result.returncode == 0:
                total += int(result.stdout.split()[0])
                break
            # 原子写入会删除临时文件；部分扫描结果不能计入总量，须重新完整扫描。
            errors = result.stderr.strip().splitlines()
            vanished = result.returncode == 1 and errors and all(
                line.startswith('du: ') and line.endswith(': No such file or directory') for line in errors)
            if not vanished or attempt == 2:
                raise RuntimeError(f'du 资源扫描失败 {path} ({result.returncode})：{result.stderr.strip()}')
    return total


def usage(base, request):
    paths = [base, *request.get('extra_paths', [])]
    started = time.monotonic()
    if request.get('progress'):
        emit({'usage_phase': '读取可用空间'})
    free = shutil.disk_usage(base).free
    free_done = time.monotonic()
    if request.get('progress'):
        emit({'usage_phase': 'du完整缓存扫描'})
    cache = disk_usage(paths)
    return dict(free_bytes=free, cache_bytes=cache,
                timings=dict(free_seconds=free_done-started, du_seconds=time.monotonic()-free_done))


def prune_cache(base):
    """只有无主控且全部退出已确认时，回收没有 attempt 引用的缓存对象。"""
    with (base / 'owner.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if pending_attempts(base):
            raise RuntimeError('存在未确认 attempt，拒绝清理缓存')
        used = {}
        generations = {}
        for task in (base / 'jobs').glob('*/attempt-*/task.json'):
            result = task.parent / 'result.json'
            if not result.exists() or not json.loads(result.read_text()).get('execution_confirmed'):
                raise RuntimeError('存在未确认 attempt，拒绝清理缓存')
            record = json.loads(task.read_text())
            used.setdefault(record['workspace'], set()).update(
                entry['digest'] for entry in record['manifest']['entries'].values())
            generations.setdefault(record['workspace'], set()).add(record['generation'])
        freed = 0
        for cache in (base / 'cache').iterdir() if (base / 'cache').exists() else []:
            for path in (cache / 'objects').iterdir() if (cache / 'objects').exists() else []:
                if path.name not in used.get(cache.name, set()):
                    freed += path.stat().st_blocks * 512
                    path.unlink()
            for path in (cache / 'generations').iterdir() if (cache / 'generations').exists() else []:
                if path.name not in generations.get(cache.name, set()):
                    shutil.rmtree(path)
        return dict(freed_bytes=freed)



def cpu_usage(base, request, proc_root=Path('/proc')):
    fields=list(map(int,(proc_root/'stat').read_text().splitlines()[0].split()[1:9]))
    hz=os.sysconf('SC_CLK_TCK')
    roots=list(request.get('roots',[]))
    for path in (base/'jobs').glob('*/attempt-*/running.json'):
        accepted=path.parent/'accepted.json'
        if (path.parent/'result.json').exists() or not accepted.exists():continue
        task=json.loads(accepted.read_text())
        if task.get('session')!=request.get('session'):continue
        record=json.loads(path.read_text())
        # worker 与监督器树均为本轮开销，PID 身份不能只按数字匹配。
        roots.append(dict(pid=record['worker_pid'],start=record.get('worker_start')))
    processes={}
    for path in proc_root.glob('[0-9]*/stat'):
        try:
            values=path.read_text().rsplit(') ',1)[1].split()
            processes[int(path.parent.name)]=dict(parent=int(values[1]),start=values[19],ticks=int(values[11])+int(values[12]))
        except (FileNotFoundError,ProcessLookupError,PermissionError):continue
    children={}
    for pid,record in processes.items():children.setdefault(record['parent'],[]).append(pid)
    stack=[r['pid'] for r in roots if r['pid'] in processes and str(r['start'])==processes[r['pid']]['start']]
    seen=set();own={}
    while stack:
        pid=stack.pop()
        if pid in seen:continue
        seen.add(pid);record=processes[pid]
        own[f"{pid}:{record['start']}"]=record['ticks'];stack.extend(children.get(pid,[]))
    return dict(monotonic=time.monotonic(),hz=hz,busy_ticks=sum(fields)-fields[3]-fields[4],
                own_ticks=own,uptime_ticks=int(float((proc_root/'uptime').read_text().split()[0])*hz))


def main():
    os.set_blocking(1, False)
    request = json.loads(read_line())
    base = Path(request['work_dir']).expanduser().resolve() / 'native'
    action = request['action']
    if action != 'probe':
        base.mkdir(parents=True, exist_ok=True)
    if action == 'stage':
        stage(base, request)
    elif action == 'owner':
        owner(base, request)
    elif action == 'resilient-owner':
        resilient_owner(base, request)
    elif action == 'release-owner':
        release_owner(base, request)
    elif action == 'launch':
        launch(base, request)
    elif action == 'observe':
        emit(observe(base, request))
    elif action == 'probe':
        emit(probe(base, request))
    elif action == 'execute':
        execute(base, request)
    elif action == 'cpu':
        emit(cpu_usage(base,request))
    elif action == 'usage':
        emit(usage(base, request))
    elif action == 'prune-cache':
        emit(prune_cache(base))
    elif action == 'inspect':
        path = safe(safe(base / 'jobs', request['job_id']), 'attempt-' + request['attempt_id'])
        if (path / 'result.json').is_file():
            emit({'result': json.loads((path / 'result.json').read_text())})
        else:
            emit({'unknown': True, 'exists': path.exists()})
    else:
        data(base, request)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('native worker: ' + str(error), file=sys.stderr, flush=True)
        raise SystemExit(125)
    finally:
        if ACTIVE_CHILD is not None and ACTIVE_CHILD.poll() is None:
            try:
                ACTIVE_CHILD.terminate()
            except ProcessLookupError:
                pass
            ACTIVE_CHILD.wait(timeout=30)
