#!/usr/bin/env python3
"""用独立进程模拟 companion 命令及跨进程状态。"""
import json
import os
import signal
from pathlib import Path
import sys
import time


def main():
    command, *args = sys.argv[1:]
    root = Path(os.environ["FAKE_CODEX_STATE"])
    root.mkdir(exist_ok=True)
    scope = os.environ["CODEX_COMPANION_SESSION_ID"]
    thread = "ca334455-6677-4899-aabb-ccddeeff0011"
    job_file = root / f"{scope}.json"
    if command == "task":
        log = job_file.with_suffix(".log")
        log.write_text(f"Thread ready ({thread}).\n")
        job = {"id": scope, "sessionId": scope, "status": "running", "threadId": thread,
               "turnId": scope, "logFile": str(log), "pid": os.getpid(), "args": args}
        job_file.write_text(json.dumps(job))
        print(f"Thread ready ({thread}).", flush=True)
        mode = (root / "mode").read_text()
        resumed = "--resume-thread" in args
        if (mode in {"stale", "takeover", "vanish", "steer"} and not resumed
                or mode == "steer-resumed" and "追加内容" not in args[-1]):
            if mode == "vanish":
                log.write_text("Codex error: Reconnecting... 1/5\n")
            time.sleep(60)
        if mode == "exhausted":
            log.write_text("Codex error: Reconnecting... 5/5\n")
            time.sleep(60)
        message = "可以继续吗？" if mode == "question" and not resumed else "完成。提交 abc1234"
        job.update(status="completed", result={"rawOutput": message, "status": 0})
        job_file.write_text(json.dumps(job))
        print(f"Assistant message captured: {message}", flush=True)
        print("Turn completed.", flush=True)
    elif command == "thread-status":
        job = json.loads(job_file.read_text())
        mode = (root / "mode").read_text()
        missing = mode == "vanish" and "--resume-thread" not in job["args"]
        print(json.dumps({"status": "notLoaded" if missing else "active"}))
    elif command == "status":
        job = json.loads(job_file.read_text()) if job_file.exists() else {}
        print(json.dumps({"running": [job] if job.get("status") == "running" else [],
                          "latestFinished": job if job and job.get("status") != "running" else None,
                          "recent": []}))
    elif command in {"result", "cancel", "steer"}:
        job = json.loads(job_file.read_text())
        assert args[0] == job["id"]
        if command == "cancel":
            job["status"] = "cancelled"
            job_file.write_text(json.dumps(job))
            with (root / "cancels").open("a") as handle:
                print(job["id"], file=handle)
            try:
                os.kill(job["pid"], signal.SIGTERM)
            except ProcessLookupError:
                pass
            print(json.dumps({"status": "cancelled"}))
        elif command == "steer":
            (root / "steered").write_text(args[-1])
            print(json.dumps({"steered": True}))
        else:
            print(json.dumps({"job": job, "storedJob": job}))
    else:
        raise ValueError(command)
    return 0


if __name__ == "__main__":
    sys.exit(main())
