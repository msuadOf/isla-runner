# 做一个 Codex 任务监督器：断连不丢任务、任务退出必有通知、重连能接上

## 背景（真实事故）
11-19 02:36 前后 Claude 会话重启，挂在 Claude 会话里的 `codex_guard.py` 后台命令全部被杀，companion 里的任务记录停在 `running`（线程已不存在，steer 报 `thread not found`），之后 5 小时没人发现，LOAD 与候选任务全部空转。T2 的 scheduler 也曾死了一晚没人发现。用户要求：杜绝这类情况——任务退出要通知；断连不影响目标机器上的程序；重连后能接上。

## 现状可复用
`scripts/codex_guard.py`（内容过滤/问句结尾自动续跑）、`scripts/codex_task_watch.py`（断流死锁看门狗：判定已死→cancel→冷却→原样 resume）、`scripts/codex_resilient.py`、`tools/codex-companion/scripts/codex-companion.mjs`（status/steer/cancel/result/resume）。本机 `loginctl` Linger=yes，`systemd-run --user` 可用。

## 要做的东西
1. `scripts/codex_supervisor.py`，子命令：
   - `start --name N --brief PATH [--model gpt-6.2-sol --effort high] [--resume-thread ID]`：把任务登记到 `~/.codex-supervisor/jobs/N.json`（name、brief、log、thread id、状态、创建/最后进展时间、resume 次数），并用 `systemd-run --user --unit=codex-sup-N --collect` 启动守护进程（**脱离 Claude 会话与终端**），守护进程内部：运行 guard → 监测任务健康（任务日志停更超阈值、companion 记录 running 但线程不存在、`Reconnecting M/M`、`thread not found`、进程意外退出）→ 自动 `cancel` 旧记录并用同一线程 id 原样 resume（模型/强度不变，冷却与最大次数可配，默认不限次）→ 任务正常结束（回合结束且不以问句收尾、最终 completed）时写 `~/.codex-supervisor/done/N.json`（含最终消息摘要、提交号线索、日志路径）。
   - `status`：列出全部登记任务（运行中/已完成/已失败/疑似卡死）与最后进展时间、resume 次数。
   - `wait N`：阻塞到 done 标记出现后打印摘要，退出码 0（供 Claude 后台命令使用；Claude 会话死了也只丢这条等待，监督器与任务不受影响，重连后再 `wait` 即可）。
   - `stop N`：停止守护与任务。`steer N "msg"`：转发给当前活跃任务（任务被 resume 过则按"杀掉重启 + 附加指令"处理，沿用现有经验：resume 过的任务 steer 不生效）。
2. **通知**：done 标记出现、任务失败超过阈值、或任务 N 分钟无进展，监督器要主动通知：写 `~/.codex-supervisor/events.log`；同时提供 `codex_supervisor.py watch`（持续输出事件行，配合 Claude 的 Monitor 工具即时通知）；另提供一个可选的 Claude Code SessionStart hook 脚本 `scripts/codex_supervisor_hook.sh`，新会话启动时打印"自上次以来已完成/失败/卡死的任务"（hook 注册交给 Claude，你只提供脚本和说明）。
3. **实验进程断连不受影响**：提供 `scripts/run_detached.py`（或同名子命令）用 `systemd-run --user` 启动本机实验命令：标准输出落盘、退出码与起止时间写入 `<outdir>/exit.json`、资源上限可选；Codex 回合内等 exit.json；Codex 会话死了实验照常跑完，resume 后读 exit.json 即可。把"如何使用"写进 `USE_CODEX.md` 与 `/home/baiyifan/.claude/skills/use-codex/SKILL.md`（先备份再改，路径不要被 Codex 的沙箱拦就用 Claude 提供的补丁文件说明）。
4. 与现有规矩的关系：此前"Codex 不许留下脱离会话进程"指 Codex 自己不得私自起后台脚本；本监督器与 run_detached 是登记在案、有 exit.json/done 标记的受控脱离，允许。不使用 scheduler（用户 2026-11-19：Codex 实验一律本机直接运行）。
5. 先写失败测试（TDD）：用假 companion（可注入）模拟：任务线程消失→被检测→自动 resume；回合以问句结尾→续跑；正常结束→done 标记+事件；监督器自身被 kill 后重新 `start` 同名任务可接管而不重复启动；`wait` 在 done 已存在时立即返回。真实冒烟：起一个只读小 Codex 任务（读一个文件回答一句话），中途 `systemctl --user kill` 守护进程，确认可恢复。
6. 文档：`USE_CODEX.md` 新增一节；`AGENTS.md` 不改（用户未提交改动混在里面，补丁说明给 Claude）。

## 约束
工作树 `.worktree/codex-supervisor-20261119`（父仓分支 `feat/codex-supervisor-20261119`，基于 master），只改 `scripts/`、`USE_CODEX.md`、`tests`；不碰 scheduler、不碰 isla；不碰用户未提交文件（AGENTS.md、TRANSLATOR.md、agents/findings.md、docs/RESULTS.md、specs/TODOs.md、scheduler/nodes.conf）。中文、先结论后例子汇报。单步 30 分钟无进展停下。提交到分支，不合入主线。
