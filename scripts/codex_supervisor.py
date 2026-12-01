#!/usr/bin/env python3
"""登记、监控并恢复由 systemd 用户服务承载的 Codex 任务。"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import uuid

from codex_guard import FLAG, NO_ASK_MSG, QUESTION_END, SUPERVISED_COMPANION, THREAD
from codex_task_watch import RECONNECT
from detached_service import iso, launch_unit, lock, read_json, stop_unit, unit_state, write_json


SCRIPTS = Path(__file__).resolve().parent
LIVE = {"queued", "running"}
TERMINAL = {"completed", "failed", "stopped"}
STALE_UNIT = {"inactive", "failed"}
NOTICE = {"completed", "failed", "stalled", "supervisor_exit", "stopped"}
MISSING_THREAD = re.compile(r"thread not found|no thread (?:found|with id)|no rollout found", re.I)
TRANSPORT_ERROR = re.compile(
    r"stream disconnected|stream closed|reconnecting|connection (?:refused|reset)|"
    r"ECONN(?:REFUSED|RESET)|app-server exited|active writer|broker is busy|"
    r"still running as job|timed out", re.I
)
COMMIT = re.compile(r"(?<![0-9a-f])(?=[0-9a-f]{7,40}\b)(?=[0-9a-f]*[a-f])[0-9a-f]+", re.I)
LOG_PREFIX = re.compile(r"^\[(?:codex|\d{4}-\d\d-\d\dT[^\]]+)\]\s*")



def worktree_write_roots(worktree):
    """只放开一个私有工作树写权限：工作树本身、它在主仓库的管理目录、对象库，以及该分支所在前缀目录的 ref 与日志。

    主仓库工作区、isarch 等其他分支的 ref、packed-refs 与配置均不可写，
    Codex 因此无法把改动合进主线（2026-12-01 用户要求）。
    """
    tree = Path(worktree).resolve(strict=True)
    pointer = tree / ".git"
    if not pointer.is_file():
        raise RuntimeError(f"{tree} 不是 git worktree（.git 应为指向管理目录的文件）")
    text = pointer.read_text().strip()
    if not text.startswith("gitdir:"):
        raise RuntimeError(f"无法解析 {pointer}")
    gitdir = (tree / text.split(":", 1)[1].strip()).resolve(strict=True)
    head = (gitdir / "HEAD").read_text().strip()
    if not head.startswith("ref: refs/heads/"):
        raise RuntimeError(f"{tree} 没有检出分支：{head}")
    branch = head[len("ref: refs/heads/"):]
    # 分支名自选，但须带目录前缀（如 fix/xxx、perf/xxx）：git 在 ref 所在目录建锁文件，
    # 只能按目录放开写权限；顶层分支（isarch、master 等）与前缀目录分离，因此保持只读。
    if "/" not in branch or branch in ("isarch", "master", "main"):
        raise RuntimeError(f"分支 {branch} 须带目录前缀（如 fix/{branch}），以免放开顶层 ref 目录")
    commondir = gitdir / "commondir"
    common = (gitdir / commondir.read_text().strip()).resolve(strict=True) if commondir.exists() else gitdir.parent.parent
    parent = branch.rsplit("/", 1)[0]
    refs = common / "refs" / "heads" / parent
    logs = common / "logs" / "refs" / "heads" / parent
    refs.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    out = tree / "codex-out"
    out.mkdir(exist_ok=True)
    # 例外：scheduler 共享的调度状态（节点预约锁、daemon 状态、缓存，不含代码），否则 Codex 无法派本机和 4090 的任务（2026-12-01 用户确认）。
    runtime = Path(__file__).resolve().parent.parent / "scheduler" / "runtime"
    # 构建产物和临时文件放到 NVMe 上的 /var/tmp，避免 /data1（bcache 机械盘）IO 阻塞（2026-12-02 用户要求）。
    # 每个工作树一个目录，随工作树一起删除；简报里用 CARGO_TARGET_DIR 和 TMPDIR 指向它。
    scratch = SCRATCH_ROOT / tree.name
    (scratch / "tmp").mkdir(parents=True, exist_ok=True)
    return [str(tree), str(gitdir), str(common / "objects"), str(refs), str(logs), str(runtime), str(scratch)]


SCRATCH_ROOT = Path("/var/tmp/codex-scratch")

class CompanionError(RuntimeError):
    pass


def event(root, job, kind, detail, deduplicate=False):
    entry = {"time": iso(), "job": job["name"], "event": kind, "detail": detail}
    path = root / "events.log"
    with lock(root / "events.lock"):
        if deduplicate:
            entry["id"] = f"{job['id']}:{kind}"
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if json.loads(line).get("id") == entry["id"]:
                        return
        path.touch(mode=0o600, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            print(json.dumps(entry, ensure_ascii=False), file=handle, flush=True)


def finish(root, job, status, detail):
    job.update(status=status, detail=detail, completed_at=iso())
    write_json(root / "jobs" / f"{job['name']}.json", job)
    publish_terminal(root, job)


def publish_terminal(root, job):
    path = root / "done" / f"{job['name']}.json"
    if not path.exists():
        result = {key: job.get(key) for key in
                  ("name", "brief", "log", "thread_id", "status", "resumes", "completed_at")}
        result["summary"] = job["detail"]
        result["commits"] = job.get("commits", [])
        event(root, job, job["status"], job["detail"], deduplicate=True)
        write_json(path, result)


def log_tail(path, offset=0):
    if not path or not Path(path).is_file():
        return ""
    with Path(path).open("rb") as handle:
        end = handle.seek(0, os.SEEK_END)
        handle.seek(min(end, max(offset, end - 65536)))
        return handle.read().decode("utf-8", errors="replace")


def mtime(path):
    try:
        return Path(path).stat().st_mtime if path else 0
    except FileNotFoundError:
        return 0


class Supervisor:
    def __init__(self, root, job):
        self.root = root
        self.job = job
        self.name = job["name"]
        self.record = root / "jobs" / f"{self.name}.json"
        self.mailbox = root / "steer" / f"{self.name}.json"
        self.log = Path(job["log"])
        self.child = None
        self.stopping = False
        self.reported_error = None
        self.next_probe = 0

    def save(self):
        write_json(self.record, self.job)

    def notify(self, kind, detail):
        event(self.root, self.job, kind, detail)

    def companion(self, command, *args):
        replacement = self.job["companion"]
        base = [replacement] if replacement else ["node", SUPERVISED_COMPANION]
        try:
            result = subprocess.run([*base, command, *args], cwd=self.job["cwd"],
                                    env=self.environment(), text=True, capture_output=True,
                                    timeout=12, check=False)
            if result.returncode != 0:
                raise CompanionError(result.stderr.strip() or result.stdout.strip()
                                     or f"{command} 退出码 {result.returncode}")
            return json.loads(result.stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            raise CompanionError(f"{command}：{error}") from error

    def environment(self):
        return dict(os.environ, CODEX_COMPANION_SESSION_ID=self.job["attempt"]["scope"],
                    CODEX_ALLOW_ASK="0")

    def companion_job(self):
        attempt = self.job["attempt"]
        report = self.companion("status", "--json", "--all")
        records = [*report["running"], report.get("latestFinished"), *report.get("recent", [])]
        scoped = [record for record in records if record and record.get("sessionId") == attempt["scope"]]
        if len(scoped) > 1:
            raise CompanionError("同一次尝试关联了多条 companion 记录")
        current = scoped[0] if scoped else None
        return current

    def update_progress(self, current):
        job = self.job
        attempt = job["attempt"]
        output = log_tail(self.log, attempt["offset"])
        companion_log = current.get("logFile") if current else None
        thread = current.get("threadId") if current else None
        threads = THREAD.findall(output)
        thread = thread or (threads[-1] if threads else None)
        progress = max(attempt["started"], mtime(self.log), mtime(companion_log))
        companion_id = current.get("id") if current else None
        if (progress > job["progress_ts"] or thread and thread != job["thread_id"]
                or companion_id and attempt.get("companion_id") != companion_id):
            job["thread_id"] = thread or job["thread_id"]
            if companion_id:
                attempt["companion_id"] = companion_id
            job["progress_ts"] = max(progress, job["progress_ts"])
            job["last_progress_at"] = iso(job["progress_ts"])
            self.save()
        return output, log_tail(companion_log)

    def launch(self):
        job = self.job
        thread = job["thread_id"]
        job["attempt"] = {
            "scope": uuid.uuid4().hex, "started": time.time(), "offset": self.log.stat().st_size,
        }
        job.update(status="running", detail="启动 Codex 回合")
        self.save()
        args = ["--resume-thread", thread] if thread else ["--fresh"]
        args.extend(["--model", job["model"], "--effort", job["effort"]])
        if job.get("write_roots"):
            args.extend(["--write-roots", ",".join(job["write_roots"])])
        elif not job["read_only"]:
            args.append("--write")
        prompt = job["prompt"]
        if job["continuation"] == "question":
            prompt = NO_ASK_MSG
        if job["instructions"]:
            prompt += "\n\n用户追加指令\n" + "\n\n".join(job["instructions"])
        guard = [sys.executable, str(SCRIPTS / "codex_guard.py"), "--single-turn", "--log", str(self.log)]
        if job["companion"]:
            guard.extend(["--companion", job["companion"]])
        self.next_probe = 0
        self.child = subprocess.Popen([*guard, "--", *args, prompt], cwd=job["cwd"],
                                      env=self.environment(), stdin=subprocess.DEVNULL,
                                      start_new_session=True)
        self.notify("resume" if job["resumes"] else "started", f"第 {job['resumes'] + 1} 次运行")

    def end_child(self):
        if self.child is None:
            return
        # 即使 guard 已退出，仍可清理同组的 companion 后代。
        try:
            os.killpg(self.child.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            self.child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(self.child.pid, signal.SIGKILL)
            self.child.wait()
        self.child = None

    def cancel(self, current):
        if current and current["status"] in LIVE:
            try:
                self.companion("cancel", current["id"], "--json")
            except CompanionError:
                # 取消请求与自然完成可能同时发生。只在重查确认已结束时继续。
                updated = self.companion_job()
                if updated is None or updated["status"] in LIVE:
                    raise
        self.end_child()

    def retry(self, current, reason, continuation="original", stalled=False):
        job = self.job
        if job["status"] != "stalled" and stalled:
            self.notify("stalled", reason)
        job.update(status="stalled" if stalled else "recovering", detail=reason)
        self.save()
        self.cancel(current)
        if self.stopping:
            return
        if job["max_resume"] is not None and job["resumes"] >= job["max_resume"]:
            finish(self.root, job, "failed", f"{reason}，已达到续跑上限")
            return
        if continuation == "question":
            job["questions"] += 1
            if job["questions"] > 3 or job["thread_id"] is None:
                finish(self.root, job, "failed", "回合以问句结束，已无法继续自动处理")
                return
        job.update(attempt=None, continuation=continuation, resumes=job["resumes"] + 1, steer_restart=False,
                   next_launch=time.time() + (job["cooldown"] if stalled else 0))
        self.save()

    def get_completion(self, current):
        result = self.companion("result", current["id"], "--json")
        stored = result.get("storedJob") or {}
        payload = stored.get("result") or {}
        return payload.get("rawOutput", "").strip()

    def accept_instruction(self, current, completed=False):
        request = read_json(self.mailbox)
        if request is None:
            return False
        if request["id"] == self.job["last_instruction"]:
            self.mailbox.unlink(missing_ok=True)
            return False
        if not completed and not (current and current["status"] in LIVE and current.get("turnId")):
            return False
        job = self.job
        restart = job["resumes"] > 0 or bool(job["initial_thread"]) or completed
        if not restart:
            try:
                self.companion("steer", current["id"], "--json", request["text"])
            except CompanionError as error:
                if MISSING_THREAD.search(str(error)) or "turn" in str(error).lower():
                    restart = True
                else:
                    raise
        job["instructions"].append(request["text"])
        job["last_instruction"] = request["id"]
        if restart:
            job["steer_restart"] = True
        self.save()
        self.mailbox.unlink(missing_ok=True)
        self.notify("steered", "已登记追加指令，续接线程" if restart else "已追加指令到当前回合")
        return restart

    def tick(self):
        job = self.job
        # 先查退出，再读 companion 记录。回合可能在两次查询之间完成。
        exited = self.child is None or self.child.poll() is not None
        current = self.companion_job()
        output, task_log = self.update_progress(current)
        if job["steer_restart"]:
            self.retry(current, "按追加指令续接线程")
            return
        if current and current["status"] == "completed":
            self.complete(current)
            return
        if self.accept_instruction(current):
            return
        if not current or current["status"] in LIVE:
            if any(FLAG.search(diagnostic(part)) for part in (output, task_log)):
                self.cancel(current)
                finish(self.root, job, "failed", "Codex 报告内容过滤，详情见日志")
                return
        if current and current["status"] == "failed":
            detail = current.get("errorMessage") or ""
            failure = "\n".join((detail, diagnostic(output), diagnostic(task_log)))
            if FLAG.search(failure):
                finish(self.root, job, "failed", "Codex 报告内容过滤，详情见日志")
            elif MISSING_THREAD.search(failure) or TRANSPORT_ERROR.search(failure):
                self.retry(current, (detail or failure.strip())[-350:], stalled=True)
            else:
                finish(self.root, job, "failed", detail[-350:] or "Codex 回合失败，详情见日志")
            return
        reason = self.stall_reason(current, output, task_log, exited)
        if reason:
            self.retry(current, reason, stalled=True)
        elif current and current["status"] in LIVE and job["status"] == "stalled":
            job.update(status="running", detail="回合运行中")
            self.save()

    def complete(self, current):
        message = self.get_completion(current)
        with lock(self.mailbox.with_suffix(".lock")):
            if self.accept_instruction(current, completed=True):
                return
            if not QUESTION_END.search(message):
                self.job["commits"] = list(dict.fromkeys(COMMIT.findall(message)))[:20]
                finish(self.root, self.job, "completed", message[:600] or "回合已完成")
                return
        self.retry(current, "回合以问句结束", continuation="question")

    def stall_reason(self, current, output, task_log, exited):
        if self.child is None:
            return "监督进程中断后接管旧回合"
        if exited:
            return f"guard 意外退出（{self.child.returncode}）"
        for line in (diagnostic(task_log), diagnostic(output)):
            if MISSING_THREAD.search(line):
                return "companion 报告 thread not found"
            reconnect = RECONNECT.search(line)
            if reconnect and reconnect[1] == reconnect[2]:
                return f"断流重连已用尽（{reconnect[1]}/{reconnect[2]}）"
        if current and current["status"] == "cancelled":
            return "companion 回合被取消"
        if time.time() - self.job["progress_ts"] >= self.job["stale"]:
            return f"任务已有 {self.job['stale'] / 60:g} 分钟无进展"
        if (current and current["status"] == "running" and current.get("threadId") and current.get("turnId")
                and time.monotonic() >= self.next_probe):
            self.next_probe = time.monotonic() + max(15, self.job["poll"])
            try:
                status = self.companion("thread-status", current["threadId"])["status"]
            except CompanionError:
                return None  # 查询失败本身不足以判定线程消失。
            if status in {"missing", "notLoaded"}:
                return f"companion 仍为 running，app-server 线程状态为 {status}"
        return None

    def run(self):
        job = self.job
        if job["attempt"] is not None:
            self.notify("supervisor_exit", "监督进程已退出，正在核对已登记的回合")
            self.notify("recovered", "已接管任务登记")
        while job["status"] not in TERMINAL and not self.stopping:
            try:
                if job["attempt"] is not None:
                    self.tick()
                elif time.time() >= job["next_launch"]:
                    self.launch()
                self.reported_error = None
            except CompanionError as error:
                detail = str(error)[:350]
                if self.reported_error != detail:
                    detail = f"暂时无法确认 companion 状态：{detail}"
                    job.update(status="stalled", detail=detail)
                    self.save()
                    self.notify("stalled", detail)
                    self.reported_error = str(error)[:350]
            if job["status"] not in TERMINAL:
                delay = job["poll"] if job["attempt"] else min(job["poll"], 1)
                deadline = time.monotonic() + delay
                while not self.stopping and time.monotonic() < deadline:
                    time.sleep(min(1, max(0, deadline - time.monotonic())))
        if self.stopping and job["status"] not in TERMINAL:
            self.stop()
        else:
            self.end_child()

    def stop(self):
        if self.job["attempt"]:
            self.cancel(self.companion_job())
        finish(self.root, self.job, "stopped", "已停止监督器和 Codex 回合")


def diagnostic(output):
    """只检查近期的 companion 诊断，避免命令输出里的同名字符串触发续跑。"""
    for line in reversed(output.splitlines()):
        line = LOG_PREFIX.sub("", line)
        if re.match(r"(?:Codex error:|Error:|Reconnecting|Failed:|thread not found)", line, re.I):
            return line
        if re.match(r"(?:Turn |Running |Command completed|Assistant message captured|Thread ready)", line):
            return ""
    return ""


def name_arg(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", value):
        raise argparse.ArgumentTypeError("名称需由字母、数字、下划线或连字符组成")
    return value


def nonnegative(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise argparse.ArgumentTypeError("请输入有限的非负数")
    return result


def load_job(root, name):
    job = read_json(root / "jobs" / f"{name}.json")
    if job is None:
        raise RuntimeError(f"任务尚未登记：{name}")
    return job


def start(root, args):
    name = args.name
    path = root / "jobs" / f"{name}.json"
    unit = f"codex-sup-{name}"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with lock(root / "control" / f"{name}.lock"):
        job = read_json(path)
        if job is not None:
            if args.brief and Path(args.brief).resolve() != Path(job["brief"]):
                raise RuntimeError(f"{name} 已登记另一份简报，请使用新名称")
            if job["status"] in TERMINAL:
                publish_terminal(root, job)
                print(f"{name} 已结束（{job['status']}），用 wait 读取结果")
                return
        owner = f"Codex supervisor {job['id']}" if job else None
        if unit_state(unit, owner) not in STALE_UNIT:
            if job is None:
                raise RuntimeError(f"systemd 单元 {unit} 已存在，使用另一任务名")
            print(f"{name} 已由 {unit} 监督")
            return
        if job is None:
            if not args.brief:
                raise RuntimeError("首次登记需传入 --brief")
            brief = Path(args.brief).resolve(strict=True)
            if not brief.is_file():
                raise RuntimeError(f"简报需为文件：{brief}")
            if (args.poll_seconds == 0 or args.stale_min == 0
                    or args.max_resume is not None and args.max_resume < 0):
                raise RuntimeError("轮询和无进展阈值须大于 0，续跑次数须为非负整数")
            replacement = str(Path(args.companion).resolve(strict=True)) if args.companion else None
            if replacement and not os.access(replacement, os.X_OK):
                raise RuntimeError(f"companion 命令无法执行：{replacement}")
            log = root / "logs" / f"{name}.log"
            log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            log.touch(mode=0o600)
            # 模型一律显式确定，不依赖 ~/.codex/config.toml 的缺省（2026-11-28 用户要求）。
            if args.resume_thread and not (args.model and args.effort):
                from codex_guard import thread_settings
                model, effort = thread_settings(args.resume_thread)
                if not args.model and not model:
                    sys.exit(f"会话 {args.resume_thread} 找不到模型记录，请显式传 --model")
                args.model = args.model or model
                args.effort = args.effort or effort or "high"
            args.model = args.model or "gpt-6.2-sol"
            args.effort = args.effort or "high"
            if args.model in ("gpt-6.1-sol", "gpt-6.1-astra"):
                sys.exit(f"{args.model} 已停用，改用 {args.model.replace('6.1', '6.2')}（2026-11-28 用户要求）")
            job = {
                "id": uuid.uuid4().hex, "name": name, "brief": str(brief), "log": str(log),
                "cwd": str(Path.cwd()), "created_at": iso(), "last_progress_at": iso(),
                "progress_ts": time.time(), "status": "queued", "detail": "已登记",
                "thread_id": args.resume_thread, "initial_thread": args.resume_thread,
                "prompt": f"读 {brief} 并完整执行。", "resumes": 0, "questions": 0,
                "attempt": None, "continuation": "original", "instructions": [],
                "last_instruction": None, "steer_restart": False, "next_launch": 0,
                "model": args.model, "effort": args.effort, "read_only": args.read_only,
                "poll": args.poll_seconds, "stale": args.stale_min * 60,
                "cooldown": args.cooldown_min * 60, "max_resume": args.max_resume,
                "companion": replacement,
                "write_roots": worktree_write_roots(args.worktree) if args.worktree else None,
                "env": {key: os.environ[key] for key in
                        ("PATH", "CODEX_HOME", "CODEX_COMPANION_DATA", "CODEX_COMPANION_SOCK") if key in os.environ},
            }
            write_json(path, job)
        try:
            launch_unit(unit, [sys.executable, str(Path(__file__).resolve()), "_run", str(root), name],
                        cwd=job["cwd"], env=job["env"],
                        properties=[f"Description=Codex supervisor {job['id']}",
                                    "KillMode=mixed", "TimeoutStopSec=35s",
                                    "Restart=on-failure", "RestartSec=5s"])
        except RuntimeError as error:
            event(root, job, "supervisor_exit", f"无法启动用户服务：{error}")
            raise
        print(f"{name} 已登记，由 {unit} 监督，日志 {job['log']}")


def status(root, as_json):
    jobs = []
    for path in sorted((root / "jobs").glob("*.json")):
        job = read_json(path)
        job["unit_state"] = None
        if job["status"] not in TERMINAL:
            job["unit_state"] = unit_state(f"codex-sup-{job['name']}")
            if job["unit_state"] in STALE_UNIT:
                job.update(status="stalled", detail="监督服务已退出，可用 start 同名接管")
        jobs.append(job)
    if as_json:
        print(json.dumps(jobs, ensure_ascii=False, indent=2))
    else:
        for job in jobs:
            print(f"{job['name']}\t{job['status']}\t{job['last_progress_at']}\t"
                  f"续跑 {job['resumes']} 次\t{job['detail'].splitlines()[0]}")


def wait(root, name):
    load_job(root, name)
    while True:
        result = read_json(root / "done" / f"{name}.json")
        if result is not None:
            print(result["summary"])
            print(f"日志 {result['log']}")
            return 0 if result["status"] == "completed" else 1
        time.sleep(0.25)


def stop(root, name):
    with lock(root / "control" / f"{name}.lock"):
        job = load_job(root, name)
        if job["status"] not in TERMINAL:
            unit = f"codex-sup-{name}"
            if unit_state(unit, f"Codex supervisor {job['id']}") not in STALE_UNIT:
                stop_unit(unit)
            with lock(root / "daemon" / f"{name}.lock"):
                job = load_job(root, name)
                if job["status"] not in TERMINAL:
                    # 接管已退出的服务时仍需确认远端回合被取消。
                    os.environ.update(job["env"])
                    Supervisor(root, job).stop()
        else:
            publish_terminal(root, job)
        print(f"{name} {load_job(root, name)['status']}")


def steer(root, name, message):
    path = root / "steer" / f"{name}.json"
    with lock(path.with_suffix(".lock")):
        job = load_job(root, name)
        if job["status"] in TERMINAL:
            raise RuntimeError(f"{name} 已结束")
        if path.exists():
            raise RuntimeError("上一条追加指令等待处理，可用 watch 查看处理结果")
        if not message.strip():
            raise RuntimeError("追加指令不能为空")
        write_json(path, {"id": uuid.uuid4().hex, "text": message})
        print(f"{name} 已登记追加指令")


def watch(root, history):
    path = root / "events.log"
    position = path.stat().st_size if path.exists() and not history else 0
    while True:
        if path.exists():
            with path.open("rb") as handle:
                handle.seek(position)
                for line in handle:
                    if not line.endswith(b"\n"):
                        break
                    print(line.decode("utf-8").rstrip(), flush=True)
                    position += len(line)
        time.sleep(0.5)


def session_start(root):
    path = root / "events.log"
    cursor = root / "session-start.json"
    if not path.exists():
        return
    with lock(root / "events.lock"):
        with path.open("rb") as handle:
            position = (read_json(cursor) or {}).get("position", 0)
            handle.seek(position if position <= path.stat().st_size else 0)
            for line in handle:
                item = json.loads(line)
                if item["event"] in NOTICE:
                    print(f"{item['time']} {item['job']} {item['event']} {item['detail'].splitlines()[0]}")
            write_json(cursor, {"position": handle.tell()})


def daemon(root, name):
    try:
        with lock(root / "daemon" / f"{name}.lock", blocking=False):
            job = load_job(root, name)
            if job["status"] in TERMINAL:
                publish_terminal(root, job)
                return
            supervisor = Supervisor(root, job)

            def request_stop(_signal, _frame):
                supervisor.stopping = True

            signal.signal(signal.SIGTERM, request_stop)
            try:
                supervisor.run()
            except (OSError, RuntimeError, ValueError) as error:
                supervisor.notify("supervisor_exit", f"监督进程异常退出：{error}")
                raise
    except BlockingIOError:
        return  # 这个登记已有监督进程。


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    begin = subs.add_parser("start", help="登记任务或接管同名任务")
    begin.add_argument("--name", type=name_arg, required=True)
    begin.add_argument("--brief")
    begin.add_argument("--model", help="缺省：新开会话 gpt-6.2-sol；续跑沿用会话原模型")
    begin.add_argument("--effort", help="缺省：新开会话 high；续跑沿用会话原强度")
    begin.add_argument("--resume-thread")
    begin.add_argument("--read-only", action="store_true")
    begin.add_argument("--worktree", help="私有工作树路径（分支名自选，须带目录前缀）：只允许写该工作树、其分支的 git 管理目录与调度状态，其余位置只读")
    begin.add_argument("--poll-seconds", type=nonnegative, default=5)
    begin.add_argument("--stale-min", type=nonnegative, default=20)
    begin.add_argument("--cooldown-min", type=nonnegative, default=10)
    begin.add_argument("--max-resume", type=int, help="默认不限次")
    begin.add_argument("--companion", help="注入兼容 companion 命令")
    listing = subs.add_parser("status", help="列出登记任务")
    listing.add_argument("--json", action="store_true")
    for action in ("wait", "stop", "steer"):
        sub = subs.add_parser(action)
        sub.add_argument("name", type=name_arg)
        if action == "steer":
            sub.add_argument("message")
    watcher = subs.add_parser("watch", help="实时输出通知事件")
    watcher.add_argument("--all", action="store_true", help="先输出历史事件")
    worker = subs.add_parser("_run")
    worker.add_argument("root", type=Path)
    worker.add_argument("name", type=name_arg)
    subs.add_parser("_session-start")
    args = parser.parse_args()
    root = Path(os.environ.get("CODEX_SUPERVISOR_HOME", "~/.codex-supervisor")).expanduser().resolve()
    try:
        match args.command:
            case "start":
                start(root, args)
            case "status":
                status(root, args.json)
            case "wait":
                return wait(root, args.name)
            case "stop":
                stop(root, args.name)
            case "steer":
                steer(root, args.name, args.message)
            case "watch":
                watch(root, args.all)
            case "_run":
                daemon(args.root, args.name)
            case "_session-start":
                session_start(root)
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
