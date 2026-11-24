"""有期限的计划交接；只允许已退出的 controller 交给同一 driver。"""
from contextlib import closing
import fcntl
import json
import os
from pathlib import Path
import time
import uuid

from scheduler.native.common import atomic_json, process_identity
from scheduler.native.state import open_state, retry_locked, state_transaction

PROTOCOL = 1
EXIT_HANDOVER = 75
FINAL_STATES = {'SUCCEEDED', 'FAILED', 'CANCELLED', 'UNKNOWN'}


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return default


def alive(record):
    return bool(record and record.get('start') is not None and
                process_identity(record.get('pid')) == record['start'])


class RunIdentity:
    def __init__(self, run):
        self.lock = (Path(run) / 'controller.lock').open('a')
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = Path(run) / 'run-identity.json'
            self.record = read(path)
            boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
            if self.record is None:
                self.record = dict(protocol=PROTOCOL, run_id=uuid.uuid4().hex,
                                   session=uuid.uuid4().hex, boot_id=boot)
                atomic_json(path, self.record)
            if self.record['protocol'] != PROTOCOL or self.record['boot_id'] != boot:
                raise ValueError('交接协议或主机启动身份不兼容')
        except BaseException:
            self.lock.close()
            raise

    def close(self):
        self.lock.close()


def controller_alive(run, run_id, job_id):
    run = Path(run)
    if (run / 'ended.json').exists():
        return False
    guardian=read(run/'guardian.json')
    if guardian and not alive(guardian):return False
    ready = read(run / 'ready.json', {})
    if (run / 'stop').exists():
        # 停止时仍由存活的 controller 收取退出证据，但不再允许交接等待。
        return ready.get('run_id') == run_id and alive(ready)
    handover = read(run / 'handover.json', {})
    if handover.get('run_id') == run_id and handover.get('state') in ('PREPARING', 'PREPARED', 'RELEASED'):
        if time.monotonic() < handover['deadline']:
            atomic_json(run / 'handover-acks' / (job_id + '.json'), dict(token=handover['token']))
            return True
        return False
    outages=getattr(controller_alive,'outages',{})
    controller_alive.outages=outages
    if ready.get('run_id') == run_id and alive(ready):
        outages.pop(str(run),None);return True
    if guardian and alive(guardian):
        since=outages.setdefault(str(run),time.monotonic())
        deadline=guardian.get('recovery_deadline') or since+guardian['grace']
        return time.monotonic()<deadline
    return False


def export_finals(run, rows):
    """DB 已提交而 JSON 尚未写完时，可以用已取出的结果重复导出。"""
    for job_id, attempt_id, record in rows:
        result = json.loads(record)
        directory = Path(run) / 'jobs' / job_id
        atomic_json(directory / 'result.json', result)
        if attempt_id:
            atomic_json(directory / 'attempts' / attempt_id / 'result.json', result)


def missing_state_evidence(result, error, *, execution_result):
    """保留原执行结果供诊断和原有批次停止条件使用。"""
    return dict(result, return_code=125, execution_confirmed=False,
                infrastructure_error='缺少状态库证据：' + str(error),
                state_db_error=str(error), execution_result=execution_result)


def export_driver_result(run, job_id, result):
    """driver 不追加同一 job；SQLite 唯一记录生成完整 results.jsonl。"""
    run = Path(run)
    with closing(open_state(run / 'state.sqlite')) as db:
        def persist():
            db.execute('CREATE TABLE IF NOT EXISTS driver_results(job_id TEXT PRIMARY KEY,record TEXT)')
            db.execute('INSERT OR IGNORE INTO driver_results VALUES(?,?)', (job_id, json.dumps(result)))
            return db.execute('SELECT record FROM driver_results ORDER BY rowid').fetchall()

        rows = state_transaction(db, persist)
    return rebuild_driver_results(run, rows)


def rebuild_driver_results(run, rows=None, *, ensure_table=False):
    run = Path(run)
    if rows is None:
        with closing(open_state(run / 'state.sqlite')) as db:
            def read_rows():
                if ensure_table:
                    db.execute('CREATE TABLE IF NOT EXISTS driver_results(job_id TEXT PRIMARY KEY,record TEXT)')
                return db.execute('SELECT record FROM driver_results ORDER BY rowid').fetchall()

            rows = state_transaction(db, read_rows) if ensure_table else retry_locked(read_rows, db=db)
    failures = sorted((run / 'driver-result-failures').glob('*.json'))
    if failures:
        present = {json.loads(row[0]).get('id') for row in rows}
        for path in failures:
            result = read(path)
            if result['id'] not in present:
                rows.append((json.dumps(result),))
                present.add(result['id'])
    temporary = run / 'results.jsonl.tmp'
    temporary.write_text(''.join(row[0] + '\n' for row in rows))
    os.replace(temporary, run / 'results.jsonl')
    return rows


class DriverOwners:
    """本机 owner 子进程和管道由稳定 driver 持有，换 controller 不断管。"""
    def __init__(self, run, publish_driver=True):
        self.run = Path(run)
        self.children = {}
        self.records = {}
        if publish_driver:
            atomic_json(self.run / 'driver.json', dict(pid=os.getpid(), start=process_identity(os.getpid()), protocol=PROTOCOL))
        self.save()

    def save(self):
        atomic_json(self.run / 'driver-owners.json', self.records)

    def service(self):
        from scheduler.native import transport
        for path in (self.run / 'owner-requests').glob('*.json'):
            request = read(path)
            name = request['node']['name']
            if request['action'] == 'release':
                self.release(name)
                path.unlink(missing_ok=True)
                continue
            if name not in self.children:
                child = None
                try:
                    child = transport.start(request['node'], dict(action='owner',owner_run=str(self.run)), timeout=3)
                    import selectors
                    with selectors.DefaultSelector() as selector:
                        selector.register(child.stdout, selectors.EVENT_READ)
                        if not selector.select(3):
                            raise TimeoutError('driver 本机 owner 预检超时')
                    report = transport.response(child)
                    self.children[name] = child
                    self.records[name] = dict(pid=child.pid, start=process_identity(child.pid),
                                              work_dir=request['node']['work_dir'], report=report)
                except Exception as error:
                    if child is not None:
                        transport.close(child)
                    self.records[name] = dict(error=str(error))
            self.save()
            path.unlink(missing_ok=True)
        for name, child in self.children.items():
            if child.poll() is not None:
                self.records[name] = dict(error='driver 的本机 owner 已退出')
                self.save()

    def release(self, name):
        from scheduler.native import transport
        child = self.children.pop(name, None)
        if child is not None:
            try:
                child.stdin.close()
                child.wait(timeout=5)
            finally:
                transport.close(child)
        self.records.pop(name, None)
        self.save()

    def close(self):
        for name in list(self.children):
            self.release(name)


def managed_owner(run, node):
    run = Path(run)
    if not alive(read(run / ('guardian.json' if (run/'guardian.json').exists() else 'driver.json'))):
        raise RuntimeError('driver 已退出，不能使用其本机 owner')
    record = read(run / 'driver-owners.json', {}).get(node['name'], {})
    if alive(record) and record.get('work_dir') == node.get('work_dir'):
        return record['report']
    atomic_json(run / 'owner-requests' / (node['name'] + '.json'), dict(action='acquire', node=node))
    raise RuntimeError(record.get('error', '等待 driver 持有本机 owner'))
