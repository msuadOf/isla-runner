---
name: use-codex
description: 调用 Codex（gpt-6.2-sol）做实现、验证或调查时使用。给出本项目调用 Codex 的固定命令形态、后台挂载与通知规矩、简报必备条目、resume 规则。每次要启动或续接 Codex 前先读。
---

# 调用 Codex

完整做法、依据、踩坑和监控见仓库根的 [USE_CODEX.md](../../../USE_CODEX.md)；下面是每次调用必须照做的硬规矩（2026-11-13 用户确认）。

**硬规矩（2026-11-22 用户强调）：调用或续接 Codex 的命令绝不许写 `&`。** 用 `&` 会让 Bash 立刻返回，完成通知在 Codex 刚启动时就触发，等于没挂住。无论走监督器还是 `codex_guard.py`，都用 Bash 的 `run_in_background` 挂住整条命令（监督器则挂 `wait`），等真正的结束通知。

**硬规矩（2026-11-22 用户强调）：调用或续接 Codex 的命令绝不许写 `&`。** 用 `&` 会让 Bash 立刻返回，完成通知在 Codex 刚启动时就触发，等于没挂住。无论走监督器还是 `codex_guard.py`，都用 Bash 的 `run_in_background` 挂住整条命令（监督器则挂 `wait`），等真正的结束通知。

## 登记 Codex 任务（2026-11-19）

先进入仓库根。简报用绝对路径。

### 两种权限模式（2026-12-01 用户确认）

**受限模式（平时一律用这个）：`--worktree <工作树>`**

- **能写的**：只有该工作树、它在主仓库的 git 管理目录、对象库、该分支前缀目录（如 `refs/heads/fix/`）的 ref 及其日志，以及调度共享状态 `scheduler/runtime/`。
- **只读的**：主仓库工作区、isla 主检出、`isarch` 等其他分支的 ref、`/tmp`。Codex 因此无法自己把代码合进主线，合入一律由 Claude 做。
- **前置**：工作树和分支由 Claude 先建好（分支名自选，但须带目录前缀如 `fix/…`，不能是顶层分支），命令为 `git -C isla worktree add <绝对路径> -b <前缀>/<任务>-<日期> isarch`。路径必须写绝对路径，相对路径会建到 `isla/` 下面。
- **报告和产物**：都写进工作树的 `codex-out/`（已加入 isla 的本地 exclude）。Claude 验收时把报告搬到 `agents/`。
- **简报里必须写清以下几条**：
  - 构建或运行前，在同一条命令里先执行 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`（绝对路径）。不设 TMPDIR，rustc 会因为临时目录只读而失败。**构建产物、临时文件和日志一律放在工作树内，不用 `/tmp`、`/var/tmp` 等外部目录**（2026-12-03 用户要求，取代 12-02 的 `/var/tmp/codex-scratch`）；监督器会建好 `.tmp/`，`target/`、`.tmp/` 已在 git exclude 里，随工作树一起删除。
  - 不用 `/dev/shm`，沙箱里那是每条命令私有的，写入的内容随后就丢。
  - 不用 shell 的 here-document（`<<EOF`）：zsh 要在 `/tmp` 下建临时文件，受限模式里会失败。改用 `printf` 或直接编辑文件。
  - 不建工作树、不 rebase、不合并。
  - 需要多机或长任务时用 scheduler：它的 ssh 带 `-F /dev/null`，在沙箱里也能连 4090。
    - **一律提交到共享 daemon 的队列**：
      - 用 `append_queue.py --home <共享 home> --session default --batch <json>` 追加，条目 id 带任务名前缀；
      - 用 `sched_ctl.py status --home <共享 home> --session default --json` 查进度；
      - 不自己起 controller，也不 stop/restart daemon。
    - 共享 home 写在当期的公共简报里，12-03 起是 `scheduler/runtime/shared-20261203`（12-02 那个随机器重启停止）。
    - daemon 由 Claude 在沙箱外启动：`sched_ctl.py start --home <home> --backend systemd --durable --continue-on-error --continue-on-timeout --timeout 130m --startup-wait 240`。
    - 原因：每个任务各起一个 controller 时，它们会互相抢节点的 owner 锁，某个任务曾在 4090 上排队 15 分钟。

**全权限模式（遇到问题时用）**：不传 `--worktree`，监督器沿用 `--write`（`danger-full-access`）。只在受限模式跑不通时临时使用，例如需要写工作树外的路径，或者排查沙箱本身的问题。简报里写明为什么要用全权限；合入仍由 Claude 做。

**只读调查**：仍然在简报里约定行为（不改源码、不跑 cargo/isarch、不做 git 写操作），并配受限模式运行。

```bash
repo=/data2/baiyifan/workplace/isla-runner
entry="$repo/scripts/codex_supervisor.py"
wt="$repo/.worktree/isla-demo-20261201"
git -C "$repo/isla" worktree add "$wt" -b demo/run-20261201 isarch   # 分支名自选，须带目录前缀
python3 "$entry" start --name demo --brief /path/to/brief.md --worktree "$wt"   # 受限模式（默认）
python3 "$entry" start --name demo-full --brief /path/to/brief.md                 # 全权限模式（遇到问题时）
python3 "$entry" status
python3 "$entry" wait demo
```

- 默认模型 `gpt-6.2-sol`，推理强度 `high`。已有会话用 `start --resume-thread ID` 登记，使用明确的 Codex 线程 ID；不写 `--model`／`--effort` 时沿用该会话记录里的原模型和强度。
- **模型一律显式确定，不受 `~/.codex/config.toml` 缺省影响**（2026-11-28 用户要求）：监督器和 `codex_guard.py` 每次调用都传 `--model`／`--effort`，续跑从 `~/.codex/sessions` 里该会话的记录读原模型；找不到记录就报错要求显式传。`gpt-6.1-sol`／`gpt-6.1-astra` 已停用，会被拒绝。
- **一律不用 fast**（2026-12-03 用户要求）：靠调用时的 flag 关闭，只作用于本次线程，不改 `~/.codex/config.toml`，不影响其他会话。监督器每次都给 companion 传 `--no-fast`（线程启动和续接时覆盖 `features.fast_mode`／`features.ultrafast_mode` 为 false）；直接跑 companion 也要加 `--no-fast`；直接跑 `codex exec` 时加 `-c features.fast_mode=false -c features.ultrafast_mode=false`。
- Bash 的 `run_in_background` 只挂 `wait`。Claude 断开后服务接着运行，重连可用同一名称再次 `wait`。监督服务退出时用 `start --name demo` 接管原登记。
- `steer demo "追加指令"` 会转发给首次回合。对于已续过的任务，监督器取消当前回合，并在原线程带上追加指令续跑。`stop demo` 停监督和 Codex 回合。
- 将 `python3 -u "$entry" watch` 交给 Monitor，可收到完成、失败和无进展事件。持久记录在 `~/.codex-supervisor/events.log`。需要启动补报时，由 Claude 将同目录的 `codex_supervisor_hook.sh` 注册为 `SessionStart` 的 command hook。脚本会打印自上次运行以来的终态和无进展事件。
- `wait` 成功返回 0，失败或停止返回 1。根据 `done/<name>.json` 里的摘要和日志路径核对简报要求的交付结果。监督器会续跑断流和问句结尾。已登记的任务默认 20 分钟无进展时通知并尝试恢复。

## 本机实验

2026-11-19 起 Codex 实验在本机直接运行。需要在断连后继续的实验，用与监督器同目录的 `run_detached.py` 登记。简报应给出输出目录、程序限时和 systemd 外限。

```bash
runner="$(dirname "$entry")/run_detached.py"
python3 "$runner" start --outdir /path/to/output/demo --timeout 35s \
  -- /usr/bin/timeout 30s ./experiment -T 32
python3 "$runner" wait /path/to/output/demo
```

在当前回合等到 `exit.json`，读退出状态和 `stdout.log`、`stderr.log` 后再汇报。续跑回合可用原目录再次 `wait`。可选资源上限为 `--memory-max`、`--cpu-quota`、`--tasks-max`。终端或 Claude 会话断开后，本机 systemd 用户服务会继续运行已登记的命令。简报禁止自行用 `nohup`、`setsid` 或 `&` 留后台任务。

## 直接运行 companion 的历史任务（2026-11-16）

以下命令仅用于收尾仍直接运行 companion 的历史任务。Codex 工具是仓库自带的 `tools/codex-companion/`；下面的 `N` 指 `node /data2/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs`。

| 要做什么 | 命令 | 说明 |
| --- | --- | --- |
| 看哪些在跑 | `N status --json` | 取 `running` 里的 job id、threadId、turnId |
| 追加指令（不打断） | `N steer <job-id> "<指令>"` | 走 `turn/steer`，对 `running` 任务有效；日志出现 `Steered turn ...` |
| 中断/取消 | `N cancel <job-id>` | 先对当前回合发 `turn/interrupt`，再结束 companion 进程树，任务标为 cancelled；会话保留，可用 `--resume-thread` 续接 |
| 取回结果 | `N result <job-id>` | 任务已结束时 |

**新任务一律用上面的监督器登记，不要直接跑 companion。**（2026-11-28：直接跑 companion 外套 `codex_guard.py` 时，三个任务卡在 `running` 数小时没人发现。原因是 companion 前台进程先退出而任务状态不清，自写的 `until status running` 等待永远不触发；监督器有无进展通知，这条路径没有。）若确需直接跑，`codex_guard.py` 现在会等到任务真正结束：任务日志 `--stale-min`（默认 30）分钟无更新即自动 `cancel` 并以**退出码 75** 退出（stderr 写明会话 id，可原样 `--resume-thread`），任务 completed 退出 0，其他终态退出 1。

注意：
- `cancel` 只停 Codex 这一端。它已经提交给 scheduler 的任务**不会**被取消，要取消用队列项的 `cancel:true`；Claude 侧后台命令（`run_in_background` 挂的 guard）由 `TaskStop` 停。
- 取消后紧接着续接，偶尔报 `already has an active writer`（线程还挂在 app-server 里）：不要重启守护进程，对该会话做 `thread/fork`，用新 thread id 续接。
- 想改方向用 `steer`；想停手或换方案才 `cancel`，取消后在续接指令里把新要求写清。
- **追加指令的正文用文件传**：`N steer <job-id> "$(cat <文件>)"`，文件放 scratchpad。正文里有反引号、`$`、引号时直接写在命令行会被 shell 当命令执行或解析失败，指令就没发出去（2026-11-23 踩过）。
- **`steer`/`cancel` 报 `No job found` 或 `status` 里看不到仍在跑的任务**：先看 `~/.codex-companion/state/<工作区哈希>/jobs/<job-id>.json` 里 `status` 是不是 `running`。若是，原因是多个并行任务（各自一个 companion 进程）同时读改写 `state.json`，后写者覆盖先写者，索引条目丢了 `status`，于是被当成非活动任务。2026-11-23 已修：`lib/state.mjs` 给 `updateState` 加目录锁、`saveState` 改为临时文件加改名、`listJobs` 对缺 `status` 的条目用该任务自己的 job 文件补全。若仍遇到，先确认用的是仓库里的 `tools/codex-companion`，再按 job 文件里的 `threadId`/`turnId` 核对，不要重复发多次。

## 模型分工（2026-11-19 用户确认）

- 普通的改代码、写测试、找证据用 `gpt-6.2-sol`（high）；实现复杂代码、debug、关键设计判断才用 `gpt-6.2-astra`（high，2026-11-23 用户确认）。被网络安全误报打断时：6.2 的 astra 与 sol 拦截力度相同，不要因此从 astra 退到 sol；先在原模型上自动续跑，续跑用尽就新开一个同模型会话接着做（简报写清“从工作树现状继续”）；仍被拦再考虑其他模型；凡原来写 gpt-6.1-sol／gpt-6.1-astra 的地方一律改用 gpt-6.2-sol／gpt-6.2-astra（2026-11-28 用户要求）。
- `gpt-5.6-terra`（high 或 xhigh）只用来**监控程序和任务的运行**：盯进程、取回数据、发现问题；有问题可小改代码，大改不做，写进状态文件交给 sol 或 Claude。sol 被误报反复打断期间，由 terra 继续盯运行。

## 避免 Codex 中途提问

companion 已在每个线程的启动/续接参数里设好：审批策略 never、关掉会弹交互的特性、写入“无人值守”约定，所以任务不会卡在提问上。要允许人工交互时设环境变量 `CODEX_ALLOW_ASK=1`。简报里有选项就写清推荐；真正阻塞时期望 Codex 写进报告后直接结束回合。回合仍以问句结尾时，监督器会自动续跑让它自行决定（最多 3 次）。依据与细节见 USE_CODEX.md。

## app-server 与会话

companion 连本机常驻的托管 app-server（与 Codex 桌面应用同一个），任务状态在 `~/.codex-companion/state`；`CODEX_COMPANION_SOCK` 可指定别的套接字。续接已结束的会话报 `already has an active writer` 时，处理办法见上节“注意”。历史与取舍见 USE_CODEX.md。

## 简报必备

目标、技术路径（含**实现细节**：涉及的文件/函数与行号、要复用的现有函数、新数据结构与字段含义、核心算法逐步描述、不变量与边界情形、禁止的做法、测试用例清单与提交点；gpt-6.2-sol 起提示词须详细，2026-11-18 用户要求）、可改/不可改范围、验收命令、硬性规则（输出放数据盘、中文、TDD、`cargo fmt`、git 写操作由 Claude 做）、资源与停止条件（单步 30 分钟无进展停下）、汇报格式（先结论后例子）。详见 USE_CODEX.md 第 3 节。
