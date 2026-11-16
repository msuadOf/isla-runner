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
4. 节点是否空闲、往哪台派，全交给 scheduler（本机、preston、4090 都可调度）；Codex 不自己写调度逻辑。
5. 每份简报都要写上第 3、4 条。若 Codex 回合结束但仍有 pending 作业，resume 它让它等到结果。

## 追加指令（steer）与自带工具（2026-11-16）

Codex 工具已改用仓库自带的 `tools/codex-companion/`（官方插件的 1.0.6 脚本加本机补丁，不再依赖 `~/.claude/plugins` 里的 openai-codex 插件）。运行中的任务可以追加指令，不用停掉重来：

```
node /data1/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs steer <job-id> "<追加指令>"
```

`job-id` 用 `status` 查；只对 `running` 的任务有效；追加成功后日志出现 `Steered turn ...`。任务已结束就用 `--resume-thread`。

## 避免 Codex 中途提问（2026-11-16）

查证（OpenAI app-server 文档与本机 schema）：服务端会向客户端发 `item/tool/requestUserInput`、MCP 征询、审批等“交互请求”，客户端不回应会无限阻塞；我们的 companion 对一切服务端请求直接回绝，并且审批策略为 never，所以任务不会卡住，只会以“最终消息是问句”的方式结束。本机 `~/.codex/config.toml` 默认 `approval_policy = "on-request"` 且开着 `auth_elicitation`、`tool_call_mcp_elicitation`，所以 companion 在每个线程的启动/续接参数里显式覆盖：
1. `approvalPolicy: "never"`，`config.features` 里关掉 `auth_elicitation` 与 `tool_call_mcp_elicitation`；`default_mode_request_user_input` 本机默认关，不要打开。
2. `developerInstructions` 写入“无人值守”约定（不得提问，按简报推荐或最保守、可回退的方案自行决定并写进报告，不要用问句收尾）。需要人工交互时设环境变量 `CODEX_ALLOW_ASK=1`。
3. 简报里有选项就写清推荐；`scripts/codex_guard.py` 发现回合以问句结尾会自动续跑让它自行决定（最多 3 次）。
遇到真正的阻塞，期望的行为是写进报告后直接结束回合（进程退出通知调用方），而不是提问。

## 专用 app-server（2026-11-16，取代“接入托管守护进程”）

skill 开出的会话原来挂在与 Codex 桌面应用共用的托管守护进程上，会出现在桌面端并发通知。现在 companion 连**专用 app-server**：systemd 用户服务 `codex-companion-app-server`，套接字 `~/.codex-companion/app-server.sock`（目录必须 0700），由 `tools/codex-companion/scripts/start-app-server.sh` 幂等启动，桥接脚本发现套接字不存在会自动拉起；`CODEX_COMPANION_SOCK` 可覆盖路径。
- 老会话若还挂在托管守护进程上（“already has an active writer”且无法释放，`thread/unsubscribe` 对无订阅线程无效），**不要重启托管守护进程**（会影响桌面端）：在专用 app-server 上对该会话做 `thread/fork`，用返回的新 thread id 续接（历史相同）。
- 命令形态、后台与通知规矩不变；任务状态在 `~/.codex-companion/state`。

## 断流死锁

任务日志出现 `Reconnecting... N/N`（重连用尽）后，任务会一直卡在 `running` 且不退出。长任务用 Monitor 挂 `scripts/codex_task_watch.py --thread <会话id> --msg-file <续跑指令> --log <日志>`：它每 30 秒查一次日志，判定已死就通知、取消、冷却 10 分钟后原样 resume（模型、强度不变）。细节见 USE_CODEX.md “断流死锁看门狗”。手动处理同理：先 `cancel <job-id>` 再 `--resume-thread`。

## 简报必备

目标、技术路径、可改/不可改范围、验收命令、硬性规则（输出放数据盘、中文、TDD、`cargo fmt`、git 写操作由 Claude 做）、资源与停止条件（单步 30 分钟无进展停下）、汇报格式（先结论后例子）。详见 USE_CODEX.md 第 3 节。
