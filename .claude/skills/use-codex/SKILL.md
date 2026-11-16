---
name: use-codex
description: 调用 Codex（gpt-6.1-sol）做实现、验证或只读调查时使用。给出本项目调用 Codex 的固定命令形态、后台挂载与通知规矩、简报必备条目、resume 规则。每次要启动或续接 Codex 前先读。
---

# 调用 Codex

完整做法、踩坑和监控见仓库根的 [USE_CODEX.md](../../../USE_CODEX.md)；下面是每次调用必须照做的硬规矩（2026-11-13 用户确认）。

## 命令形态（不得自行改写）

```
node /data1/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs task --fresh --write --model gpt-6.1-sol --effort high "读 <简报绝对路径> 并完整执行。" > <日志> 2>&1
node /data1/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs task --resume-thread <Codex 会话 id> --write "<指令>" >> <日志> 2>&1
```

- 续接必须用明确会话 id（`status` 的 “Codex Session ID”），不用 `--resume-last`；续仍在运行的会话会被拒绝，先等它结束或 `cancel <job-id>`。
- 写代码用 `--write`，必须在独立 `.worktree/`；只读咨询不加 `--write`，并在简报里写明不改文件、不跑 cargo/isarch。

## 后台与通知

1. 每次调用都用 Bash 的 `run_in_background`，命令末尾**不加 `&`**（加了会立刻报完成，通知失真）。
2. 完成通知只说明 Codex 回合结束；用 `status` 和日志、`result.md` 核对是否真做完。
3. Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交给 scheduler 提交，Codex 在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，要在最终消息里写明还有哪些进程在跑、结果写到哪。
4. 节点是否空闲、往哪台派，全交给 scheduler（本机、preston、4090 都可调度）；Codex 不自己写调度逻辑。**节点偏好（2026-11-16 用户定）：少放 preston，多放 4090**；需要钉节点就用队列项 `nodes:["public-4090server"]`，不要指定 preston。
4b. **测试时长规矩（用户定）**：profiling／定位性能问题一律先短测——10、20 分钟起步（程序限时 10–20m，外限只多 5–8 分钟，不给 2 小时），数据不够再加到 30、40 分钟；只有已证明有效的候选才做 60 分钟以上，最长 2 小时。数据够判断就提前取消，不等满。每次提交前在报告里写明程序限时与外限。
5. 每份简报都要写上第 3、4 条。若 Codex 回合结束但仍有 pending 作业，resume 它让它等到结果。

## 运行中任务的控制：查看、追加指令、中断/取消（2026-11-16）

Codex 工具是仓库自带的 `tools/codex-companion/`；下面的 `N` 指 `node /data1/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs`。

| 要做什么 | 命令 | 说明 |
| --- | --- | --- |
| 看哪些在跑 | `N status --json` | 取 `running` 里的 job id、threadId、turnId |
| 追加指令（不打断） | `N steer <job-id> "<指令>"` | 走 `turn/steer`，对 `running` 任务有效；日志出现 `Steered turn ...` |
| 中断/取消 | `N cancel <job-id>` | 先对当前回合发 `turn/interrupt`，再结束 companion 进程树，任务标为 cancelled；会话保留，可用 `--resume-thread` 续接 |
| 取回结果 | `N result <job-id>` | 任务已结束时 |

注意：
- `cancel` 只停 Codex 这一端。它已经提交给 scheduler 的任务**不会**被取消，要取消用队列项的 `cancel:true`；Claude 侧后台命令（`run_in_background` 挂的 guard）由 `TaskStop` 停。
- 取消后紧接着续接，偶尔报 `already has an active writer`（线程还挂在 app-server 里）：不要重启守护进程，对该会话做 `thread/fork`，用新 thread id 续接。
- 想改方向用 `steer`；想停手或换方案才 `cancel`，取消后在续接指令里把新要求写清。

## 避免 Codex 中途提问（2026-11-16）

查证（OpenAI app-server 文档与本机 schema）：服务端会向客户端发 `item/tool/requestUserInput`、MCP 征询、审批等“交互请求”，客户端不回应会无限阻塞；我们的 companion 对一切服务端请求直接回绝，并且审批策略为 never，所以任务不会卡住，只会以“最终消息是问句”的方式结束。本机 `~/.codex/config.toml` 默认 `approval_policy = "on-request"` 且开着 `auth_elicitation`、`tool_call_mcp_elicitation`，所以 companion 在每个线程的启动/续接参数里显式覆盖：
1. `approvalPolicy: "never"`，`config.features` 里关掉 `auth_elicitation` 与 `tool_call_mcp_elicitation`；`default_mode_request_user_input` 本机默认关，不要打开。
2. `developerInstructions` 写入“无人值守”约定（不得提问，按简报推荐或最保守、可回退的方案自行决定并写进报告，不要用问句收尾）。需要人工交互时设环境变量 `CODEX_ALLOW_ASK=1`。
3. 简报里有选项就写清推荐；`scripts/codex_guard.py` 发现回合以问句结尾会自动续跑让它自行决定（最多 3 次）。
遇到真正的阻塞，期望的行为是写进报告后直接结束回合（进程退出通知调用方），而不是提问。

## 接入已有的托管 app-server（2026-11-16 定稿）

companion 连本机常驻的托管 app-server（与 Codex 桌面应用同一个），不另起实例。曾试过专用 app-server（独立套接字，避免桌面端看到会话并发通知），用户决定仍用同一个，该方案已撤销；`CODEX_COMPANION_SOCK` 仍可指定别的套接字。代价是 skill 开的会话会出现在桌面端。
- 续接已结束的会话若报 `already has an active writer`：线程还挂在托管 app-server 里释放不掉（`thread/unsubscribe` 对无订阅线程无效），不要重启守护进程（影响桌面端）；对该会话做 `thread/fork`，用新 thread id 续接（历史相同）。
- 命令形态、后台与通知规矩不变；任务状态在 `~/.codex-companion/state`。

## 断流死锁

任务日志出现 `Reconnecting... N/N`（重连用尽）后，任务会一直卡在 `running` 且不退出。长任务用 Monitor 挂 `scripts/codex_task_watch.py --thread <会话id> --msg-file <续跑指令> --log <日志>`：它每 30 秒查一次日志，判定已死就通知、取消、冷却 10 分钟后原样 resume（模型、强度不变）。细节见 USE_CODEX.md “断流死锁看门狗”。手动处理同理：先 `cancel <job-id>` 再 `--resume-thread`。

## 简报必备

目标、技术路径、可改/不可改范围、验收命令、硬性规则（输出放数据盘、中文、TDD、`cargo fmt`、git 写操作由 Claude 做）、资源与停止条件（单步 30 分钟无进展停下）、汇报格式（先结论后例子）。详见 USE_CODEX.md 第 3 节。
