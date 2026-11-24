"""状态库连接及 SQLite 锁竞争重试。"""
from functools import cache
import logging
from pathlib import Path
import sqlite3
import time

BUSY_TIMEOUT_MS = 30000
RETRY_SECONDS = 60


def retry_locked(fn, attempts=4, base_delay=.1, *, db=None, deadline=None):
    """仅对 SQLite locked/busy 退避，并限制剩余的 SQLite 等锁时间。"""
    started = time.monotonic()
    deadline = min(started + RETRY_SECONDS, deadline) if deadline is not None else started + RETRY_SECONDS
    busy_timeout = BUSY_TIMEOUT_MS
    now = started
    last_error = None
    try:
        for attempt in range(attempts):
            remaining_ms = int((deadline - now) * 1000)
            if remaining_ms <= 0:
                if last_error is None:
                    raise TimeoutError('状态库写入期限已到')
                raise last_error
            if db is not None and remaining_ms < busy_timeout:
                db.execute(f'PRAGMA busy_timeout={remaining_ms}')
                busy_timeout = remaining_ms
            try:
                return fn()
            except sqlite3.OperationalError as error:
                if not any(word in str(error).lower() for word in ('locked', 'busy')) or attempt + 1 == attempts:
                    raise
                delay = base_delay * 2**attempt
                if time.monotonic() + delay >= deadline:
                    raise
                last_error = error
                time.sleep(delay)
                now = time.monotonic()
    finally:
        if busy_timeout != BUSY_TIMEOUT_MS:
            db.execute(f'PRAGMA busy_timeout={BUSY_TIMEOUT_MS}')
    raise ValueError('重试次数必须为正数')


def state_transaction(db, fn, *, deadline=None):
    def write():
        with db:
            # WAL 下等同于 IMMEDIATE；回退日志模式下将等锁集中在事务开始。
            db.execute('BEGIN EXCLUSIVE')
            return fn()

    return retry_locked(write, db=db, deadline=deadline)


@cache
def warn_wal_unavailable(path):
    logging.getLogger(__name__).warning('状态库 %s 不支持 WAL，沿用当前日志模式', path)


def open_state(path, *, readonly=False, check_same_thread=True):
    path = Path(path).resolve()
    db = sqlite3.connect(path.as_uri() + '?mode=ro' if readonly else path, uri=readonly,
                         timeout=BUSY_TIMEOUT_MS / 1000, check_same_thread=check_same_thread)
    try:
        db.execute(f'PRAGMA busy_timeout={BUSY_TIMEOUT_MS}')
        if not readonly:
            def configure_journal():
                mode = db.execute('PRAGMA journal_mode').fetchone()[0]
                # WAL 已启用时避免再次尝试切换日志模式。
                if mode == 'wal':
                    return mode
                try:
                    return db.execute('PRAGMA journal_mode=WAL').fetchone()[0]
                except sqlite3.OperationalError as error:
                    if 'not supported' not in str(error).lower():
                        raise
                    return mode

            if retry_locked(configure_journal, db=db) != 'wal':
                warn_wal_unavailable(path)
            db.execute('PRAGMA synchronous=NORMAL')
        return db
    except BaseException:
        db.close()
        raise
