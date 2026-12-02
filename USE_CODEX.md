# USE_CODEX.md

本文件记录 Claude 与 Codex 配合的实际做法，供其他 agent 会话直接沿用。分工原则见 [AGENTS.md](AGENTS.md) 的“Claude 与 Codex 的分工”，本文只补充“怎么调用、怎么监控、怎么避坑”。表达方式遵循 [GPT_SAY.md](GPT_SAY.md)。

## 1. 分工一句话

Claude 管方案、取舍、与用户沟通和监控；Codex（gpt-6.2-sol high）管写代码、测试和审查。方案不确定时先和用户定下来，再派给 Codex，不让它自选方案。

出点子、设计计划、设计代码、设计架构这类创造性设计工作，交给 Opus 子代理（`Agent` 工具，`model: opus`，按需 `high`）或 advisor，不交给 Codex。Codex 只做两类事：按已定方案实现和验证；只读的事实调查（读代码、查配置、确认现状）。向 Codex 咨询时，只采纳它核实过的事实，不把它给出的设计建议当作方案。2026-11-07 用户确认。

**更正（2026-11-08 用户确认）**：总体架构由 advisor（`advisor` 工具）设计，不再使用 Opus 子代理（`Agent` 工具 `model: opus`）。isarch 的 fuzz 闭环项目里，用户要求 Claude 按其想法自动推进各阶段：先由 advisor 定下总体架构，再自动派 Codex 执行；架构范围内的细节取舍（数据格式、模块拆分、接口命名等）让 Codex 放手去做，不必事事回头请示；阶段之间由 Claude 提交并独立复核。与用户已定原则冲突、重大取舍或对外发布动作仍要先问用户。

## 2. 调用链路

```
Claude ──SendMessage──▶ 中转子代理（只转发指令、回传报告，不做判断）
                           │  node codex-companion.mjs task --resume-thread <会话 id> --write
                           │       --model gpt-6.2-sol --effort high "<指令>"
                           ▼
                        Codex（同一线程，保留上下文）
```

- **续同一条 Codex 线程必须明确指定会话**：`task --resume-thread <Codex 会话 id> [--write] "<指令>"`，或 `task --resume-job <任务 id>`（从本工作区任务记录里查会话 id）。会话 id 在 `status` 的 “Codex Session ID” 一列，也在任务日志的 `Thread ready (...)` 行。**不要用 `--resume-last`**：它续的是整个工作区里最近的一条线程，并行任务多时会续到别的任务上（2026-11-12 实际发生过：续 campaign 却续到 E2 被拒绝）。多轮任务共用上下文，不必每次重讲背景。
- 中转子代理不能轮询输出，也不能发中途消息；Claude 直接调用时可用 `steer <job-id> "<指令>"` 向运行中的任务追加指令（不打断）。
- 查看状态、取消、追加指令使用 `codex-companion.mjs`（仓库自带，`tools/codex-companion/scripts/`，说明见该目录 README）：
  - `status`：看当前任务及阶段。
  - `cancel <job-id>`：真正取消 Codex 侧的任务。

### 2.1 多个 Codex 会话并行

可以同时开多个 Codex 会话，不必只用一条线程。

| 用法 | 命令要点 | 状态 |
| --- | --- | --- |
| 续接指定会话（写代码） | `task --resume-thread <会话 id> --write` 或 `--resume-job <任务 id>` | 2026-11-12 已验证：续一个已结束的会话成功回复；续仍在运行的会话会被明确拒绝（“still running as job …”）。偶见 “already has an active writer”：说明别的 Codex 进程还占着该会话，换个已结束的会话或等待 |
| 另开独立会话做调查咨询 | `task --fresh --write`（2026-11-24 起一律带 `--write`，只读开法会让 `/data1` 只读、报告落不了盘） | 旧结论：不加 `--write` 的咨询与写代码主线任务同时运行互不影响；现改为靠简报约定“不改源码”，报告写进指定文件 |
| 另开独立会话做写代码 | `task --fresh --write`，必须用独立的 `.worktree/` | 未验证，首次使用时先小范围试 |

并行的规则：

1. 同一工作树同一时间只允许一个会话写文件；多个写会话必须各用独立工作树，或明确划分互不重叠的文件。
2. 调查咨询（仍带 `--write`）必须在指令里写明“不要修改任何文件、不要运行 cargo/isarch、不要做 git 写操作”，因为同一工作树里可能有写会话在编译。
3. 咨询指令要自成一体：背景、待决问题、需要读的文件、期望的回答格式都写进去，因为新会话没有主线的上下文。
4. 用于设计取舍时，让新会话独立评估，并在指令里写“不要迎合已有倾向”，再与 advisor 的意见并排比较。
5. 并行会话的 CPU 与磁盘占用要计入总预算（单个测试 `-T 64`，批量每个 `-T 32`、同时最多 4 个）。
6. **调用 Codex 一律用 Bash 的 `run_in_background` 挂住，命令末尾绝不加 `&`**（2026-11-22 用户强调）：加了 `&` 会让 Bash 立刻返回，完成通知在 Codex 才启动时就触发，等于没有挂住，Claude 会误判或丢失结果。脱离会话的长任务只走监督器／scheduler 登记，不用 `&`。

### 2.2 调用与后台的规矩（2026-11-19 更新）

1. Claude 用 [Codex 任务监督器](#codex-任务监督器与本机实验2026-11-19) 登记任务。Bash 的 `run_in_background` 只挂 `wait`，重连后可用同一任务名重新等待。
2. Codex 实验在本机直接运行。需要在断连后继续的实验用 `run_detached.py` 登记，在本回合里等待 `exit.json`，取回日志和结果后再汇报。
3. 监督器和 `run_detached.py` 是两条可查询、可停止的脱离会话入口。简报里写清使用入口、程序限时和外限，并禁止自行用 `nohup`、`setsid` 或 `&` 留后台任务。确实等不了时，在最终消息写明仍在运行的命令和输出目录。

## 3. 一条好指令要写什么

1. 目标：要做成什么，不是怎么想。
2. 技术路径：用户已确认的做法，写明后 Codex 会照做。
   **实现细节要写清楚**（2026-11-18 用户要求，gpt-6.2-sol 起提示词要比以前详细）：涉及哪些文件和函数（文件:行号）；要复用哪些现有函数/类型（逐个点名，写“复用、不要复制”）；新增的数据结构和字段含义；核心算法逐步写（必要时给伪代码）；必须保持的不变量与边界情形；明确禁止的做法（例如不得加 `if no_smt {一套}else{另一套}`、不得特判模型名）；测试用例清单（输入、期望输出、哪些先写成红测）；每个阶段的提交点与验收门。只写“实现 X”而不写怎么做，会让 Codex 自行选方案。
3. 范围：可改的文件、不许改的文件和内容；上一轮已提交的内容不要动。
4. 验收：具体命令、期望数字、对照基准。
5. 硬性规则：输出和日志只放数据盘（不放 `/home`）；并行协作一律用 git worktree（`git worktree add`，分支 `perf/<任务名>-<日期>`，基线可 detached），基线或探针构建也开独立 worktree，cargo target 放在 worktree 内；一律放 `.worktree/isla-<任务名>-<日期>`（不放 `/tmp`、`/var/tmp`），必须是 git worktree，**不得复制源码**，便于 `git worktree list` 跟踪；用完 `git worktree remove`；有里程碑时才提交，一个功能一个提交（实现与它的测试同一提交，同质改动合在一起，不拆碎），提交说明用 `类型(范围): 中文描述`（如 `fix(merge): …`、`test(path-merge): …`，格式见 GIT.md）（2026-11-29 用户要求）；`/tmp`、`/var/tmp` 空间不够先清旧文件；中文文档；TDD；`cargo fmt`；未使用变量不加下划线；内部不变量违反直接 panic，不做 fallback；不过度封装、复用已有抽象；git 写操作由 Claude 做。
   - **不 rebase，交付前整理提交**（2026-12-01 用户要求）：简报里不要让 Codex rebase 到主线。分支落后时由 Claude 用 `--no-ff` 合入，冲突在合并提交里解决；要用最新主线做验证，就把 isarch merge 进私有分支。交付前，把中间提交合并成按功能划分的提交，一个功能一个提交，实现与测试放在同一个提交里。详见 [GIT.md](GIT.md)。
   - **两种权限模式**（2026-12-01 用户确认）：平时用受限模式（`codex_supervisor.py start --worktree <工作树>`），只有该工作树、它的 git 管理目录、对象库、该分支前缀目录下的 ref 和 `scheduler/runtime/` 可写；主仓库、isarch 等分支的 ref、`/tmp` 都是只读，Codex 无法自己合进主线。工作树由 Claude 预先建好，报告和产物写在工作树的 `codex-out/` 里；构建或运行前要 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`（构建产物、临时文件和日志一律放工作树内，不用 `/tmp`、`/var/tmp`，2026-12-03 用户要求）：构建产物和临时文件放在 NVMe 上，避开 /data1 机械盘的 IO 阻塞。这个目录由监督器创建，并加入可写范围；删除工作树时一并删除（2026-12-02 用户要求）。不要用 `/dev/shm`（沙箱里每条命令各自私有）；不用 shell here-document（zsh 要在 `/tmp` 建临时文件，会失败），改用 `printf` 或直接编辑文件。受限模式跑不通时，临时改用全权限模式（不传 `--worktree`，即 `--write`），并在简报里写明原因。详见 use-codex skill。
6. 资源与停止条件：线程数（单个测试 `-T 64`，批量每个 `-T 32`、同时最多 4 个）；磁盘预算；运行多久无进展就停下报告。
7. 汇报格式：先说结论，再给例子。

## 4. 监控与验收

- 以 Codex 任务状态和工作树里的日志、进度文件为准，不以“看起来在跑”为准。
- 它发来结果后，Claude 独立复核：重跑 `cargo fmt --check` 和相关测试，核对改动范围，再提交。
- 评审只针对本次改动；发现问题让 Codex 同一轮直接修，不反复评审。
- 测试跑得过长或偏离主题，及时停止并纠正方向。
- 实验和实现放在 `.worktree/` 独立工作树，不动主工作区；基线、探针构建同样各开一个 git worktree（一律在 `.worktree/` 下 `git worktree add`，不放 `/tmp`、`/var/tmp`），不复制源码，便于用 `git worktree list` 和分支跟踪。

## 5. 已踩过的坑

| 现象 | 实际情况 | 做法 |
| --- | --- | --- |
| 指令里写了工作目录，Codex 却报“目录不可写 / Read-only file system” | Codex 的可写范围跟的是**启动它时 Claude 会话的当前工作目录**，不是指令里写的目录；换 worktree 时指令里写目标目录没用 | 派发前先用 Bash `cd` 到目标 worktree（让当前工作目录变成它），再启动 Codex；多个 worktree 并行写时，各自先 `cd` 再派发 |
| 通知写 “completed / waiting on background work” | 只是转入后台，不是做完 | 看任务状态和结果内容，不以通知字样判断完成 |
| 用 `TaskStop` 停任务 | 只停了本侧包装命令，Codex 侧任务仍在跑，后续续接该会话会被拒绝 | 用 `codex-companion.mjs cancel <job-id>` |
| 同一工作树同时派两份会写文件的 Codex | 互相覆盖文件 | 同一工作树同一时间只允许一个写会话；只读咨询可以并行，见 2.1 |
| 用输出文件行数当进度 | 样本按批落盘，行数不反映进度 | 看程序自己打印的进度行或进度 JSON |
| 中途被打断留下半成品 | 未提交改动留在工作树 | 下一条指令让 Codex 先看 `git diff`，保留可用部分，撤回无关部分 |
| Codex 回复名词晦涩 | 它不擅长讲人话 | Claude 翻译成“先结论、再例子”后再给用户 |
| 估算数字被当承诺 | 例如“二进制 30–40 B/类”只是索引记录，不含载荷 | 目标值与实测总量分开报告 |

## 6. 修订

首版根据 isla-runner 中 F8 到 F11 的实际协作整理。发现新的坑或做法变化时在此更新。

## 断流自动续跑（2026-11-12）

现象：Codex 偶尔报 `Reconnecting... 5/5` 后以 `stream disconnected before completion: stream closed before response.completed` 失败，多发生在读完材料后的第一轮长时间推理（长时间无输出）。排查结果：本机到中转（CPA，`us.02f.cc:8317`）的网络正常（往返约160ms、无丢包），不是本机网络问题；更可能是中转或其前面的链路在长时间无输出时关掉流，未做逐包证实。

两项措施：
1. `~/.codex/config.toml` 的 `[model_providers.cpa]` 加了 `stream_max_retries = 15`、`stream_idle_timeout_ms = 900000`、`request_max_retries = 8`（原文件备份为 `config.toml.before-stream-retry-20261112`）。
2. `scripts/codex_resilient.py`：包装 `codex exec`。若因流断开退出且已拿到 thread_id，自动用 `codex exec resume <thread> ... "继续"` 续跑，最多 8 次、每次递增等待；其他失败（沙箱、参数、认证）不重试。用法：`python3 scripts/codex_resilient.py -- codex exec <参数> - < msg.md`（resume 形式同理）。必须在受信任目录下运行。

**Codex hook 方案的实测结论（2026-11-12）**：用本地假服务器（返回一半就关流）复现了同样的 `stream disconnected before completion` 错误，然后测 hook。
- hook 需要信任；`codex exec` 要加 `--dangerously-bypass-hook-trust` 才执行（否则 hooks.json 不生效）。
- `Stop` hook **不会**在断流失败时触发（这时回合是失败，不是正常停止），所以“Stop hook 发继续”接不住这个故障。
- `SessionEnd` hook 会触发，载荷带 `session_id` 和 `transcript_path`；失败可从 transcript 末尾的 `task_complete` 里 `last_agent_message` 为空来判断。但 Codex 退出时不会等 hook 跑完（睡 6 秒的 hook 没写出结果，超时被截到 3 秒），hook 里只能起一个脱离的 `codex exec resume`，这样 Claude 的后台任务通知会在第一次退出时就响，结果也不会写进原来的 `-o` 文件。
- 因此长任务仍用 `scripts/codex_resilient.py`（父进程一直在，通知时机和退出码准确）。包装脚本已用假服务器对真实 `codex exec` 验证：断流后自动 resume 并成功返回。验证中发现并修掉一处 bug：`codex exec resume` 不接受 `-C`、`-s`，包装脚本现在把它们改成工作目录和 `-c sandbox_mode`。

**规则（2026-11-12 用户确认）：断流后原样重新发起，不降推理强度、不换模型档位、不加退避。** 断流多半只是正常网络波动：成功率九成多的 API，一个会话请求多了断开率自然升高，重发即可。
- 包装脚本 `scripts/codex_resilient.py` 已改成固定 3 秒间隔、最多 50 次、续跑参数与原命令一致。
- 曾做过 SessionEnd hook 版（`codex_resume_hook.py`）并验证可用，但 Codex 把 SessionEnd hook 超时压到 3 秒、退出时不等 hook，且没有“回合失败”事件可挂，hook 只能起脱离进程，调用方通知会早于真正做完；2026-11-12 用户决定去掉，现已删除，只保留包装脚本。

## 断流死锁看门狗（2026-11-15 用户要求，已实现）

以下记录适用于直接运行 companion 的历史任务。监督器已接管新任务的监控与恢复。

现象：用 `codex-companion.mjs task` 时，重连用尽（日志最后一行是 `Codex error: Reconnecting... 15/15`）后，任务不退出，状态一直是 `running`（`status --json` 里 `phase` 为 `failed`），外层“退出后重试”的脚本永远等不到，2026-11-15 的消融续跑因此白等了 1 小时多。

`scripts/codex_task_watch.py`：脚本每 30 秒读一次该会话任务的日志（不调用模型，不耗 token）。判定已死：最后一行是重连用尽（M/M），或最后一行是重连且 20 分钟无更新。动作：打印一行事件 → `cancel` 该任务 → **冷却 10 分钟** → 用同一会话 id、同一指令 `resume`（模型、强度不变），最多 30 次；任务 `completed` 则打印并退出 0。

用法（用 Monitor 工具启动，每行输出就是通知；Monitor 单次最长 30 分钟，到期重挂即可，脚本只附着已有任务，不会重复启动）：

```
python3 -u scripts/codex_task_watch.py --thread <会话id> --msg-file <续跑指令文件> --log <日志> [--cooldown-min 10] [--stale-min 20] [--interval 30]
```

与 2026-11-12 “断流后原样重发、不加退避”的关系：单次断流仍是原样重发（companion 自带 15 次重连）；只有这 15 次全部用完，才说明当前时段链路多半不通，此时冷却 10 分钟再重发，仍不改模型和强度。

## 续接会话用会话 id（2026-11-12 用户要求，已实现）

`codex-companion.mjs task` 新增两个选项（改的是 `/data2/baiyifan/workplace/isla-runner/tools/codex-companion/scripts/codex-companion.mjs`，原文件备份为同目录 `.orig2-20261112`；该工具 2026-11-16 起已纳入仓库自带的 `tools/codex-companion/`，不再被插件升级覆盖）：

- `--resume-thread <Codex 会话 id>`：直接续指定会话。
- `--resume-job <任务 id>`：从本工作区任务记录里查出该任务的会话 id 再续。
- 目标会话仍在运行时直接报错“still running as job …”，不会误续；与 `--fresh`、`--resume-last` 互斥；`--resume-last` 仍可用，但会向标准错误打印警告。
- 同时已把插件自带的 `skills/codex-cli-runtime/SKILL.md`、`agents/codex-rescue.md`、`skills/gpt-5-4-prompting/SKILL.md` 里的 `--resume-last` 指引改为优先使用显式会话。
- 查会话 id：`node codex-companion.mjs status` 的 “Codex Session ID” 列；任务日志里的 `Thread ready (...)`；断流失败的任务也有。
- 注意：同一个仓库下的 `status`/任务记录是按工作区（git 仓库根）共用的，E1、E2、campaign 这类并行任务都在同一个列表里，所以必须用 id 区分。
- 与 `scripts/codex_resilient.py`（`codex exec resume <thread>`，本来就是显式会话 id）并存：直接用 `codex exec` 时用后者；用 companion 的 `task` 时用上面两个选项。

## 自带工具与托管 app-server（2026-11-16，现行）

**演变**：最初用官方插件 `openai-codex/codex` 1.0.6，我们给它打了补丁；2026-11-16 起整套脚本连同补丁放进仓库 `tools/codex-companion/`，官方插件已卸载（卸载会删掉插件数据目录并让在途任务崩溃，所以任务状态改放固定的 `~/.codex-companion/state`，不再依赖插件目录）。

**连哪个 app-server**：连本机常驻的托管守护进程（与 Codex 桌面应用同一个，控制套接字 `~/.codex/app-server-control/app-server-control.sock`，讲 WebSocket 而非按行 JSON，所以由 `lib/app-server-ws-bridge.mjs` 做握手与分帧）。全机固定一个 broker：状态在 `state/_shared-broker/broker.json`，复用检查放宽，创建加互斥锁，会话结束不关 broker。
- 曾试过专用 app-server（独立套接字），目的是不让 skill 开的会话出现在桌面端并发通知；用户决定仍用同一个，已撤销。代价：skill 开的会话会出现在桌面端。`CODEX_COMPANION_SOCK` 仍可指定别的套接字。
- 老会话还挂在托管 app-server 里释放不掉（报 `already has an active writer`；`thread/unsubscribe` 对无订阅线程无效，重启守护进程会影响桌面端）时，对该会话做 `thread/fork`，用新 thread id 续接，历史相同。

**追加指令 `steer`**：`steer <job-id> "<指令>"` 走 app-server 的 `turn/steer`（需 `expectedTurnId` 与当前回合一致）；broker 对 `turn/steer` 与 `turn/interrupt` 一样放行。

**避免中途提问的依据**：OpenAI app-server 文档与本机 schema 显示，服务端会向客户端发 `item/tool/requestUserInput`、MCP 征询、审批等交互请求，客户端不回应会无限阻塞；companion 对一切服务端请求直接回绝，所以实际表现是“最终消息是问句、回合结束”。本机 `~/.codex/config.toml` 默认 `approval_policy="on-request"` 且开着 `auth_elicitation`、`tool_call_mcp_elicitation`，因此 companion 在线程启动/续接参数里显式覆盖（审批 never、关这两个特性、`developerInstructions` 写入“无人值守”约定），不改 config.toml；`default_mode_request_user_input` 本机默认关，保持不动。

## 内容过滤误报自动续跑（2026-11-16）

纯工程任务偶尔被误判为“cybersecurity risk”，回合以 `Turn failed` 结束。用 `scripts/codex_guard.py` 包住命令，日志出现该误报时自动用同一会话续跑“继续”（默认最多 8 次）：

```
python3 scripts/codex_guard.py --log <日志> -- --fresh --write --model gpt-6.2-sol --effort high "读 <简报> 并完整执行。"
```

整条用 Bash 的 `run_in_background` 挂，末尾不加 `&`。简报尽量切小、聚焦局部文件：每步只列要读的几个文件，不让 Codex 通读仓库（读得越杂越容易被误拦）。

**卡死检测（2026-11-28）。** companion 前台进程可能先退出（退出码 1），任务仍停在 `running`。任务本身也可能卡死但状态不变，例如被追加指令后挂起，或遇到磁盘配额错误；这时日志不再更新，`running` 也永远不清。当天有三个任务因此停了 4–7 小时没被发现。`codex_guard.py` 现在会在前台退出后继续按任务的 `logFile` 等待：
- 任务结束：completed 退出 0，其他终态退出 1；
- 日志 `--stale-min`（默认 30）分钟无更新：自动 `cancel`，以退出码 75 退出，stderr 和 `--log` 写明会话 id。

这样后台退出通知一定能触发。新任务仍优先用监督器（`codex_supervisor.py`，自带无进展通知）。

## 看 scheduler 里的探针（2026-11-16）

`python3 scripts/sched_probes.py` 一行一个任务，列出运行中／排队任务的状态、节点、`-T` 线程数、程序 `--timeout` 限时、scheduler 外限和子句；`--all` 连已结束的一起列，`--filter 子串` 只看某个议题的任务。核对 Codex 提交的命令有没有按约定（`-T 32`、短时限）时用它，不用逐个翻任务 JSON。


## Codex 任务监督器与本机实验（2026-11-19）

### 启动、重连和控制

从任务工作目录执行。一律不加 `--read-only`（2026-11-24 起给完整权限），写代码任务使用独立工作树；查询任务靠简报约定不改源码。监督器默认用 `gpt-6.2-sol` 和 `high`，已有会话用 `--resume-thread` 指定线程 ID。

```bash
python3 scripts/codex_supervisor.py start --name demo --brief /path/to/brief.md
python3 scripts/codex_supervisor.py status
python3 scripts/codex_supervisor.py wait demo
python3 scripts/codex_supervisor.py steer demo "只核对日志里的退出码。"
python3 scripts/codex_supervisor.py stop demo
```

`start` 登记任务并启动 `codex-sup-demo.service`。日志在 `~/.codex-supervisor/logs/`，登记在 `jobs/demo.json`。任务名在本机用户服务内唯一。重连后可直接 `wait demo`。监督器自己异常退出时 systemd 会重启它。如果状态显示服务已退出，可运行 `start --name demo` 接管原登记。同名启动沿用第一次登记的简报、目录和模型。新任务用新名称。

默认每 5 秒检查任务日志，20 分钟无更新会通知并尝试恢复。也会识别线程消失、断流重连耗尽和 guard 意外退出。恢复前取消旧回合，默认冷却 10 分钟，然后按原模型、推理强度和线程 ID 续跑。可通过 `--poll-seconds`、`--stale-min`、`--cooldown-min` 和 `--max-resume` 调整。断连续跑默认不限次数，问句结尾最多自动追加三次无人值守指令。内容过滤和明确的任务失败会写入终态。监督任务通过独立连接访问本机托管 app-server，使用 `thread/read` 检查线程是否仍加载。[OpenAI App Server 文档](https://developers.openai.com/codex/app-server)

`wait` 可以用 Bash 的 `run_in_background` 挂起。Claude 会话断开后，systemd 仍监督任务。终态写入 `done/demo.json`，包含摘要、提交号线索和日志路径。正常完成时 `wait` 返回 0，失败或停止时返回 1。业务验收仍以简报要求的结果和证据为准。首次回合中的 `steer` 转发给当前回合，续过的任务会取消当前回合并在原线程带着追加指令启动。用 `watch` 查看追加处理结果。停止 Codex 时，独立登记的本机实验仍由自己的服务管理。

### 实时通知和重连补报

`~/.codex-supervisor/events.log` 每行一条 JSON，记录完成、失败、无进展、恢复和停止。Claude 可将下列命令交给 Monitor。加 `--all` 会先重放已有事件。

```bash
python3 -u scripts/codex_supervisor.py watch
```

Claude 可选用 [SessionStart 脚本](scripts/codex_supervisor_hook.sh)。在 Claude Code 的 `SessionStart` hook 中添加类型为 `command` 的条目，命令填脚本的绝对路径。脚本首次报告已有事件，以后仅打印上次运行之后的完成、失败、无进展和停止事件。hook 注册由 Claude 管理。

### 断连后继续本机实验

从实验工作目录启动，输出使用数据盘的新目录。把需要的环境变量放在命令前的 `env` 中。短探针按简报给定的程序限时和 systemd 外限执行，以下命令以 30 秒程序限时、35 秒外限为例。

```bash
python3 scripts/run_detached.py start --outdir /path/to/output/demo \
  --timeout 35s --memory-max 8G --cpu-quota 3200% --tasks-max 128 \
  -- /usr/bin/timeout 30s ./experiment -T 32
python3 scripts/run_detached.py wait /path/to/output/demo
```

资源上限可按实验需要选用。命令的输出在 `stdout.log` 和 `stderr.log`，结束后 systemd 收尾写入 `exit.json`，记录退出码、信号、起止时间和服务结果。`wait` 返回实验退出码。续跑 Codex 时用原输出目录再次 `wait` 或读取 `exit.json`。如需停止，执行 `python3 scripts/run_detached.py stop /path/to/output/demo`。

这些入口依赖本机 systemd 用户服务和 `Linger=yes`。断开终端或 Claude 会话保留服务，整机重启后 Codex 可用同名 `start` 接管登记，已经中断的实验进程须按实验自身的恢复方式处理。

Claude 合入时可在 `AGENTS.md` 的实验规矩中补充一句。2026-11-19 起 Codex 实验在本机直接运行，经监督器或 `run_detached.py` 登记的任务可脱离会话，Codex 在当前回合等待并核对退出记录。

## 2026-11-26 使用教训（摘要）

- 判活看日志修改时间和进程，不凭印象；超过 30 分钟无输出视为卡死，`cancel` 后用明确 thread id（在原 app-server 的套接字上）`--resume-thread`，并手动 kill 被取消任务遗留的 guard／companion 进程。
- 回合可能在 scheduler 实验仍在跑时结束（如返回 125 但进程活着）：收到完成通知先看日志末尾和 `pgrep`，有在途实验就 resume 让它等到结果。
- 简报里的实验参数要对着目标写，不得沿用对照命令：2 小时目标曾误沿用 `--timeout 3600s --on-path-timeout dead`，首轮作废。
- 复杂 Astra 任务要在简报里写总时长上限和阶段性提交，到点先交报告。
