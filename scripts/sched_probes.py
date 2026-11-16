#!/usr/bin/env python3
"""一眼看清 scheduler 里运行中／排队任务的线程数、程序限时、外限、节点和已运行时间。

用法：python3 scripts/sched_probes.py [--all] [--filter 子串]
默认只列 running 和 queued；--all 连已结束的一起列。
-T、程序 --timeout 取自任务命令（command_task 指向的 JSON，或队列项里的 argv）；取不到显示 ?。
"""
import argparse, json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAEMON = ROOT / "scheduler/runtime/daemon"


def argv_text(clause):
    if clause.get("argv"):
        return " ".join(map(str, clause["argv"]))
    path = clause.get("command_task")
    if path:
        try:
            task = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            return ""
        return " ".join(map(str, task.get("argv", task.get("command", []))))
    return ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true")
    p.add_argument("--filter", default="")
    a = p.parse_args()
    queue = {c["id"]: c for c in json.loads((DAEMON / "queue.json").read_text())["clauses"]}
    status = json.loads((DAEMON / "run/queue-status.json").read_text())
    rows = []
    for item in status:
        i, state = item["id"], item["state"]
        if a.filter and a.filter not in i:
            continue
        if not a.all and state not in ("running", "queued"):
            continue
        clause = queue.get(i, {})
        text = argv_text(clause)
        threads = re.search(r"(?<![-\w])-T (\d+)", text)
        prog = re.search(r"--timeout (\d+[smh])", text)
        clause_name = re.search(r"--clause=(\w+)", text)
        rows.append((i, state, item.get("node") or "-", "T" + threads.group(1) if threads else "T?",
                     prog.group(1) if prog else "-", str(clause.get("timeout", "-")),
                     clause_name.group(1) if clause_name else "?"))
    if not rows:
        print("没有符合条件的任务")
        return 0
    width = max(len(r[0]) for r in rows)
    print(f"{'任务':<{width}}  状态     节点                 线程  程序限时  外限   子句")
    for r in rows:
        print(f"{r[0]:<{width}}  {r[1]:<8} {r[2]:<20} {r[3]:<5} {r[4]:<9} {r[5]:<6} {r[6]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
