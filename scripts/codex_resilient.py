#!/usr/bin/env python3
"""包装 `codex exec`：遇到流断开自动续跑。

用法（与 codex exec 参数一致，提示词从 stdin 读）：
  codex_resilient.py [--max-resumes N] [--wait S] -- codex exec <参数...> - < msg.md
  codex_resilient.py [...] -- codex exec resume <thread> <参数...> - < msg.md

首次运行把 stdin 提示词交给 codex；若进程因流断开（stderr/stdout 含
"stream disconnected"、"stream closed before response.completed"、"Reconnecting"
且未见 turn.completed）退出，就从 stdout 的 JSON 事件里取 thread_id，
用 `codex exec resume <thread_id> ... "继续"` 重新续上，最多 N 次，每次固定先等 S 秒（默认3秒，不递增；断流多半只是正常网络波动，原样续跑，不降推理强度/模型档位）。
其他失败（沙箱、参数、认证）不重试，原样返回退出码。
"""
import argparse, json, os, re, subprocess, sys, time

PAT = re.compile(r"stream disconnected|stream closed before response\.completed|Reconnecting\.\.\.", re.I)

def run(cmd, stdin_text, cwd=None):
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd)
    out, err = p.communicate(stdin_text)
    return p.returncode, out, err

def thread_id(out):
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        if e.get("type") == "thread.started":
            return e.get("thread_id")
    return None

def to_resume_args(args):
    """`codex exec resume` 不接受 -C/--cd 和 -s/--sandbox：前者改成子进程工作目录，后者改成 -c sandbox_mode。"""
    out, cwd, i = [], None, 0
    while i < len(args):
        a = args[i]
        if a in ("-C", "--cd") and i + 1 < len(args):
            cwd = args[i + 1]; i += 2; continue
        if a in ("-s", "--sandbox") and i + 1 < len(args):
            out += ["-c", 'sandbox_mode="%s"' % args[i + 1]]; i += 2; continue
        out.append(a); i += 1
    return out, cwd

def completed(out):
    return any('"turn.completed"' in l for l in out.splitlines())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-resumes", type=int, default=50)
    ap.add_argument("--wait", type=float, default=3)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    stdin_text = sys.stdin.read()
    tid = None
    for attempt in range(a.max_resumes + 1):
        if attempt == 0:
            rc, out, err = run(cmd, stdin_text)
        else:
            time.sleep(a.wait)  # 固定短间隔，不递增、不降档
            # 取 exec 之后的参数，去掉末尾提示词占位 '-'，改成续跑
            base = [x for x in cmd if x != "-"]
            if "resume" in base:
                head = base[: base.index("resume") + 2]
                tail = base[base.index("resume") + 2:]
            else:
                head = base[: base.index("exec") + 1] + ["resume", tid]
                tail = base[base.index("exec") + 1:]
            tail, cwd = to_resume_args(tail)
            rc, out, err = run(head + tail + ["-"], "继续。上一次因网络流断开中断，请接着刚才的工作继续，不要从头开始。\n", cwd)
        sys.stdout.write(out); sys.stderr.write(err)
        tid = tid or thread_id(out)
        if rc == 0 or completed(out):
            return rc
        if not PAT.search(err + out) or not tid:
            return rc
        sys.stderr.write(f"[codex_resilient] 流断开，第 {attempt+1} 次自动续跑 thread={tid}\n")
    return rc

sys.exit(main())
