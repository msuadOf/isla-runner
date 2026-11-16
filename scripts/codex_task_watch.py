#!/usr/bin/env python3
"""盯住 codex-companion 的一个任务，发现断流死锁就取消并原样续跑。

背景：断流重连用完（Reconnecting... N/N）后，companion 的任务会一直停在 running，
进程不退出，外层“退出后重试”的脚本永远等不到。本脚本按任务日志判断是否已死。

用法：
  codex_task_watch.py --thread <会话id> --msg-file <续跑指令文件> --log <日志>
  [--interval 30] [--stale-min 20] [--cooldown-min 10] [--max-resume 30]

判定“已死”：任务日志最后一条有效行是 Reconnecting... M/M（重连用尽），
或最后一条是 Reconnecting 且日志已 stale-min 分钟无更新。
动作：打印一行事件（配合 Monitor 工具即可通知调用方）→ cancel 该任务 → 冷却 cooldown-min 分钟
（重试次数用尽多半是当前时段链路不通，立刻重试没有用）→ 用同一会话 id、原指令 resume。
其余不改（模型、强度不变）。
任务正常结束（不再 running 且最终状态 completed）则退出码 0。
"""
import argparse, json, re, subprocess, sys, time, os

COMPANION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "codex-companion", "scripts", "codex-companion.mjs")
RECONNECT = re.compile(r"Reconnecting\.\.\. (\d+)/(\d+)")


def companion(*args):
    return subprocess.run(["node", COMPANION, *args], capture_output=True, text=True)


def status():
    return json.loads(companion("status", "--json").stdout)


def job_for_thread(st, thread):
    for j in st.get("running", []):
        if j.get("threadId") == thread:
            return j
    return None


def last_line(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4000))
            lines = [l for l in f.read().decode("utf-8", "replace").splitlines() if l.strip()]
    except OSError:
        return "", 0
    return (lines[-1] if lines else ""), os.path.getmtime(path)


def is_dead(job, stale_min):
    line, mtime = last_line(job["logFile"])
    m = RECONNECT.search(line)
    if not m:
        return False
    if m.group(1) == m.group(2):
        return True
    return time.time() - mtime > stale_min * 60


def resume(a):
    msg = open(a.msg_file, encoding="utf-8").read()
    with open(a.log, "ab") as lg:
        return subprocess.Popen(
            ["node", COMPANION, "task", "--resume-thread", a.thread, "--write", msg],
            stdout=lg, stderr=subprocess.STDOUT)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--thread", required=True)
    p.add_argument("--msg-file", required=True)
    p.add_argument("--log", required=True)
    p.add_argument("--interval", type=int, default=30)
    p.add_argument("--stale-min", type=int, default=20)
    p.add_argument("--cooldown-min", type=int, default=10)
    p.add_argument("--max-resume", type=int, default=30)
    a = p.parse_args()
    resumes = 0
    child = None
    seen_job = None
    while True:
        job = job_for_thread(status(), a.thread)
        if job:
            seen_job = job["id"]
            if is_dead(job, a.stale_min):
                print(time.strftime("%F %T"), f"断流重试用尽，已取消 {job['id']}，{a.cooldown_min} 分钟后原样续跑", flush=True)
                companion("cancel", job["id"])
                time.sleep(a.cooldown_min * 60)
                job = None
        if job is None:
            if child is not None and child.poll() is None:
                child.terminate()
            final = None
            if seen_job:
                r = companion("status", seen_job, "--json")
                try:
                    final = json.loads(r.stdout).get("job", {}).get("status")
                except ValueError:
                    final = None
            if final == "completed":
                print(time.strftime("%F %T"), "任务完成", seen_job, flush=True)
                return 0
            if resumes >= a.max_resume:
                print("续跑次数用尽", file=sys.stderr)
                return 2
            resumes += 1
            print(time.strftime("%F %T"), f"续跑第 {resumes} 次", flush=True)
            child = resume(a)
            time.sleep(10)
            continue
        time.sleep(a.interval)


if __name__ == "__main__":
    sys.exit(main())
