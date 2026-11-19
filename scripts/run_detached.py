#!/usr/bin/env python3
"""用 systemd 用户服务运行本机实验，在输出目录保存日志和退出结果。"""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import uuid

from detached_service import exec_property, iso, launch_unit, lock, read_json, stop_unit, unit_state, write_json


def start(args):
    command = args.program
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        raise RuntimeError("请在 -- 后提供实验命令")
    outdir = args.outdir.resolve()
    outdir.mkdir(mode=0o700, parents=True, exist_ok=True)
    request = outdir / "request.json"
    with lock(outdir / ".launch.lock"):
        if request.exists() or any((outdir / name).exists() for name in ("exit.json", "stdout.log", "stderr.log")):
            raise RuntimeError(f"此输出目录已有实验记录，可用 wait 取回结果：{outdir}")
        unit = f"codex-detached-{uuid.uuid4().hex}"
        job = {"unit": unit, "cwd": str(Path.cwd()), "command": command,
               "submitted_at": iso(), "started_at": None}
        write_json(request, job)
        worker = [sys.executable, str(Path(__file__).resolve())]
        properties = ["KillMode=control-group", "TimeoutStopSec=5s", "OOMPolicy=kill",
                      "ExecStopPost=" + exec_property([*worker, "_record-exit", outdir])]
        for name, value in (("MemoryMax", args.memory_max), ("CPUQuota", args.cpu_quota),
                            ("TasksMax", args.tasks_max), ("RuntimeMaxSec", args.timeout)):
            if value is not None:
                properties.append(f"{name}={value}")
        try:
            launch_unit(unit, [*worker, "_exec", str(outdir)], cwd=job["cwd"],
                        env={"PATH": os.environ.get("PATH", os.defpath)},
                        properties=properties)
        except RuntimeError as error:
            if not (outdir / "exit.json").exists() and unit_state(unit) in {"inactive", "failed"}:
                write_json(outdir / "exit.json", {
                    "exit_code": 125, "service_result": "launch-error", "started_at": None,
                    "ended_at": iso(), "error": str(error), "unit": unit,
                })
            raise
    print(f"{unit} 已启动，结果 {outdir / 'exit.json'}")


def run_payload(outdir):
    request = outdir / "request.json"
    job = read_json(request)
    with (outdir / "stdout.log").open("ab") as stdout, (outdir / "stderr.log").open("ab") as stderr:
        os.dup2(stdout.fileno(), 1)
        os.dup2(stderr.fileno(), 2)
    job["started_at"] = iso()
    write_json(request, job)
    command = job["command"]
    try:
        os.execvp(command[0], command)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 127
    except OSError as error:
        print(error, file=sys.stderr)
        return 126


def record_exit(outdir):
    job = read_json(outdir / "request.json")
    kind = os.environ.get("EXIT_CODE")
    status = os.environ.get("EXIT_STATUS")
    signum = None
    if kind == "exited" and status and status.isdecimal():
        code = int(status)
    elif kind in {"killed", "dumped"} and status:
        signum = int(status) if status.isdecimal() else getattr(signal, f"SIG{status}", None)
        code = 128 + int(signum) if signum is not None else 125
    else:
        code = 125
    result = {"unit": job["unit"], "exit_code": code, "signal": int(signum) if signum else None,
              "service_result": os.environ.get("SERVICE_RESULT", "unknown"),
              "started_at": job["started_at"], "ended_at": iso()}
    write_json(outdir / "exit.json", result)


def registered(outdir):
    job = read_json(outdir / "request.json")
    if job is None:
        raise RuntimeError(f"输出目录没有已登记的实验：{outdir}")
    return job


def wait(outdir):
    job = registered(outdir)
    path = outdir / "exit.json"
    while True:
        result = read_json(path)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return result["exit_code"]
        state = unit_state(job["unit"])
        if state in {"inactive", "failed"} and not path.exists():
            raise RuntimeError(f"{job['unit']} 已退出，缺少 {path}。请查看该服务的用户日志")
        time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    begin = subs.add_parser("start", help="登记并启动本机命令")
    begin.add_argument("--outdir", type=Path, required=True)
    begin.add_argument("--timeout", help="systemd 运行时间上限，例如 2min")
    begin.add_argument("--memory-max", help="内存上限，例如 8G")
    begin.add_argument("--cpu-quota", help="CPU 用量上限，例如 200%% 表示两个核")
    begin.add_argument("--tasks-max", type=int, help="进程与线程数上限")
    begin.add_argument("program", nargs=argparse.REMAINDER)
    for action in ("wait", "stop", "_exec", "_record-exit"):
        subs.add_parser(action).add_argument("outdir", type=Path)
    args = parser.parse_args()
    try:
        match args.command:
            case "start":
                start(args)
            case "wait":
                return wait(args.outdir)
            case "stop":
                stop_unit(registered(args.outdir)["unit"])
            case "_exec":
                return run_payload(args.outdir)
            case "_record-exit":
                record_exit(args.outdir)
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
