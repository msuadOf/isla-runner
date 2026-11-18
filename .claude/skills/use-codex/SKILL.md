---
name: use-codex
description: 调用 Codex（gpt-6.2-sol）做实现、验证或只读调查时使用。给出本项目调用 Codex 的固定命令形态、后台挂载与通知规矩、简报必备条目、resume 规则。每次要启动或续接 Codex 前先读。
---

# 调用 Codex

完整做法、依据、踩坑和监控见仓库根的 [USE_CODEX.md](../../../USE_CODEX.md)；下面是每次调用必须照做的硬规矩（2026-11-13 用户确认）。

## 命令形态（不得自行改写）

```
python3 /data1/baiyifan/workplace/isla-runner/scripts/codex_guard.py --log <日志> -- --fresh --write --model gpt-6.2-sol --effort high "读 <简报绝对路径> 并完整执行。"
python3 /data1/baiyifan/workplace/isla-runner/scripts/codex_guard.py --log <日志> -- --resume-thread <Codex 会话 id> --write "<指令>"
```

`codex_guard.py` 只是包住 companion 的 `task`：内容过滤误报或回合以问句结尾时自动续跑，其他情况原样返回；`--` 后面就是 companion 的参数。

- 续接必须用明确会话 id（`status` 的 “Codex Session ID”），不用 `--resume-last`；续仍在运行的会话会被拒绝，先等它结束或 `cancel <job-id>`。
- 写代码用 `--write`，必须在独立 `.worktree/`；只读咨询不加 `--write`，并在简报里写明不改文件、不跑 cargo/isarch。

## 后台与通知

1. 每次调用都用 Bash 的 `run_in_background`，命令末尾**不加 `&`**（加了会立刻报完成，通知失真）。
2. 完成通知只说明 Codex 回合结束；用 `status` 和日志、`result.md` 核对是否真做完。
3. Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交给 scheduler 提交，Codex 在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，要在最终消息里写明还有哪些进程在跑、结果写到哪。
4. 节点是否空闲、往哪台派，全交给 scheduler（本机、preston、4090 都可调度）；Codex 不自己写调度逻辑。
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

## 避免 Codex 中途提问

companion 已在每个线程的启动/续接参数里设好：审批策略 never、关掉会弹交互的特性、写入“无人值守”约定，所以任务不会卡在提问上。要允许人工交互时设环境变量 `CODEX_ALLOW_ASK=1`。简报里有选项就写清推荐；真正阻塞时期望 Codex 写进报告后直接结束回合。回合仍以问句结尾时，`codex_guard.py` 会自动续跑让它自行决定（最多 3 次）。依据与细节见 USE_CODEX.md。

## app-server 与会话

companion 连本机常驻的托管 app-server（与 Codex 桌面应用同一个），任务状态在 `~/.codex-companion/state`；`CODEX_COMPANION_SOCK` 可指定别的套接字。续接已结束的会话报 `already has an active writer` 时，处理办法见上节“注意”。历史与取舍见 USE_CODEX.md。

## 断流死锁

任务日志出现 `Reconnecting... N/N`（重连用尽）后，任务会一直卡在 `running` 且不退出。长任务用 Monitor 挂 `scripts/codex_task_watch.py --thread <会话id> --msg-file <续跑指令> --log <日志>`：它每 30 秒查一次日志，判定已死就通知、取消、冷却 10 分钟后原样 resume（模型、强度不变）。细节见 USE_CODEX.md “断流死锁看门狗”。手动处理同理：先 `cancel <job-id>` 再 `--resume-thread`。

## 简报必备

目标、技术路径（含**实现细节**：涉及的文件/函数与行号、要复用的现有函数、新数据结构与字段含义、核心算法逐步描述、不变量与边界情形、禁止的做法、测试用例清单与提交点；gpt-6.2-sol 起提示词须详细，2026-11-18 用户要求）、可改/不可改范围、验收命令、硬性规则（输出放数据盘、中文、TDD、`cargo fmt`、git 写操作由 Claude 做）、资源与停止条件（单步 30 分钟无进展停下）、汇报格式（先结论后例子）。详见 USE_CODEX.md 第 3 节。
