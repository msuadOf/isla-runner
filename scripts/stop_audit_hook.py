#!/usr/bin/env python3
"""Stop 钩子：后台没有 Codex 任务、而本回合以向用户提问或请求决定收尾时，拦一次并要求先自查。

自查内容：
1. 还有没有现在就能做的事（让 Codex 跑数据、统计、复核，而不是丢给用户）。
2. 要用户做的决定是否已有数据或实验证据支撑。
3. 剩下的是否真的只有必须等用户输入的事项。

只拦一次：钩子输入里 stop_hook_active 为 true 时直接放行，避免死循环。
Codex 仍有任务在跑时放行（那是正常的等待）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPANION = ROOT / "tools/codex-companion/scripts/codex-companion.mjs"
ASK = re.compile(
    r"[？?]\s*$|需要你(决定|确认|选择|回复)|请你(决定|确认|选择)|你(来)?决定|你来选|要不要|是否(需要)?我|等你|请回复|回复[“\"「]"
)
REASON = """后台没有在跑的 Codex 任务，而你本回合以向用户提问／请求决定收尾。结束前先自查，逐条回答（写在下一条消息里，不必很长）：
1. 还有哪些现在就能做的事没做？凡是能靠跑数据、统计、复核、只读调查得到依据的，现在就派 Codex（只读调查可并行 --fresh）去做，不要先让用户在没有依据的情况下做决定。
2. 你要用户决定的每一项，是否已经带上了数据或实验证据（数字、日志位置、对比结果）？没有就先补，补完再问。
3. 去掉以上两类后，剩下的是否真的只能等用户（需要授权、破坏性操作、产品取舍）？是就只留这些，并把每项的依据写清楚。
如果自查发现还有可做的事，直接去做，不要停。"""


COMPANION_STATE = Path.home() / ".codex-companion/state"
SUPERVISOR = ROOT / "scripts/codex_supervisor.py"


def codex_running(session_id):
    """本会话是否还有 Codex 任务在跑。

    companion 的任务状态按工作区分目录存放，只在仓库根目录查 `status` 看不到
    `.worktree/` 里起的任务（2026-11-28 因此反复误报）；监督器登记的任务另有一份状态。
    两处都查：companion 读全部工作区的 state.json，只算本仓库内、本会话派出的 running 任务；
    监督器任务按 status 输出里的 running 行计。
    """
    try:
        for state in COMPANION_STATE.glob("*/state.json"):
            for job in json.loads(state.read_text(encoding="utf-8")).get("jobs") or []:
                if job.get("status") != "running":
                    continue
                if not str(job.get("workspaceRoot", "")).startswith(str(ROOT)):
                    continue
                # 只看本会话派出的任务；别的会话（如 T2）的任务不算本会话的后台。
                if not session_id or job.get("sessionId") == session_id:
                    return True
        out = subprocess.run(
            [sys.executable, str(SUPERVISOR), "status"],
            capture_output=True, text=True, timeout=15, cwd=str(ROOT),
        ).stdout
        return any(line.split("\t")[1:2] == ["running"] for line in out.splitlines())
    except Exception:
        # 查不出状态时不拦，宁可漏过也不误挡。
        return True


def last_assistant_text(path):
    text = ""
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            message = row.get("message") or {}
            if row.get("type") != "assistant" or message.get("role") != "assistant":
                continue
            blocks = message.get("content")
            if isinstance(blocks, str):
                text = blocks
            elif isinstance(blocks, list):
                parts = [b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
                if parts:
                    text = "\n".join(parts)
    except Exception:
        return ""
    return text


def main():
    payload = json.load(sys.stdin)
    if payload.get("stop_hook_active"):
        return
    if codex_running(payload.get("session_id")):
        return
    text = last_assistant_text(payload.get("transcript_path", ""))
    if not ASK.search(text.strip()[-400:]):
        return
    print(json.dumps({"decision": "block", "reason": REASON}, ensure_ascii=False))


if __name__ == "__main__":
    main()
