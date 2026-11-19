# scheduler 计划交接实现结果

本轮遗留问题复核完成：完整阶段 1–3 **17/17 PASS**、阶段 4 **14/14 PASS**、相关回归 **47/47 PASS**，另有 7 项期限／进展／pidfd 边界测试通过。混合交接确有期限判断缺陷，已修；两项远端启动失败属于固定总等待与慢准备／落盘不相容的夹具问题。复验还发现当前 Conda Python 缺少 pidfd API 的兼容缺陷，已使用系统 Python 的同等 pidfd 校验修复。没有把“加大超时”作为唯一处理。

阶段 1–4 的实现与本轮修复均保留在指定工作树，未提交、未合并、未推送。阶段 1–3 在追加阶段 4 前的历史结果为 **14/17**（192.107 秒）：混合交接被认领期限拒绝，两项远端尚未 RUNNING 就超过旧夹具等待。这份失败证据保留，不改写成当时已通过；本轮使用修复后的统一源码重新执行完整测试，最终结果与调查依据见末节。真实 SSH、真实 systemd cgroup 仍未实机验收。

**首次真实部署必须等旧批次正常结束。当前运行的旧 daemon 没有这些能力，不能通过改磁盘源码获得。** 评审本分支后，让下一轮从新版 driver 启动，再先以短任务试交接。此轮没有启动、停止或重启共享 daemon，没有接触现有队列，也没有修改 `scheduler/runtime/`。

## 交付位置与版本

- 基线：父仓库 `ac22d46053b3cff07572c3f3e6422a816755d804`。
- 分支：`feat/sched-handover-20261116`。
- 工作树：`.worktree/sched-handover-20261116`；源码和测试全部留在该树，均未暂存。
- 本报告写入主工作区的指定交付路径；其他主工作区内容保持原状。
- 工作树内使用说明：[scheduler/README.md](../../../../.worktree/sched-handover-20261116/scheduler/README.md)。

下文源码路径均相对于指定工作树根目录。阶段没有拆提交，遵守 brief-2 的“不 commit、不 merge、不 push”；可由评审者在此分支整理提交。

## 实现

| 阶段 | 代码入口 | 实际行为 |
| --- | --- | --- |
| 1 | `scheduler/native/handover.py`、`controller.py` | `run-identity.json` 保存协议 1、run id、owner session、主机 boot id；`controller.lock` 用跨进程 flock 限制唯一写者。SQLite 的 `completions` 同一事务更新 job/attempt 与唯一完成记录；旧 attempt 不能覆盖当前最终结果。JSON 可以重做导出，driver 的 `driver_results` 按 job 唯一登记并生成 `results.jsonl`。 |
| 1 | `worker.py:probe`、`transport.py:probe`、`scripts/check_handover.py` | 查询原 attempt，不更新 control、租约、取消位，缺失的 worker 目录也不创建；SQLite 检查使用只读连接。 |
| 2 | `native/driver_handover.py`、`native/controller_handover.py`、`scripts/run_remote.py` | 新代码冻结到独立代次并先加载检查；暂停新入队和派发，等待过渡状态确定，取得 proxy 确认。先停辅助线程、期间仍续任务租约，再停任务观察线程、刷新原任务及 owner 租约、保存检查点。driver 回收旧 controller 后才启动新进程。 |
| 2 | `native/transport.py:follow_resilient` | 恢复只观察原 attempt，不经过 stage 或 launch；沿用日志位置和原冻结参数，保持 session、attempt 及 worker 身份。 |
| 3 | `native/handover.py:DriverOwners`、`native/proxy.py`、`controller.py:observe_local` | driver 持有本机 owner 子进程及管道；proxy 在明确且有期限的窗口内继续监督。新 controller 只恢复对原 proxy 的观察，不重新写启动请求。drain 释放本机 owner 时等待 driver 确认。 |

交接记录为 `PREPARING → PREPARED → RELEASED → COMMITTED`，每次使用新 token 和代码代次。新 ready 必须与该 token、代次及实际新 PID 对应。旧 controller 释放独占锁后不再写状态；交接不创建 stop/ended，不把 `stopping` 用作交接开关。

检查点保留 jobs、全部历史 attempts 的数据库记录、LOST 待清理记录、预约、节点隔离和 drain 状态、冻结 manifest、资源策略及版本、日志位置、派发策略和冷却时间。恢复核对 job 与预约一一对应，再开放派发。原 attempt 和 owner 的租约预算保留；认领截止还受原 attempt 最近一次续租的剩余时间限制。worker 已进入租约清理时拒绝无损交接。

拒绝或失败的处理：

- UNKNOWN、legacy 远端节点、死亡的本机 proxy、监督器身份不明，直接拒绝。
- STARTING、DISCONNECTED、STAGING 等过渡状态继续由旧 controller 取证；确定后才准备交接，超时拒绝，不重新 launch。
- 新代码加载失败或旧进程退场前的失败，保留原 controller。
- 新 controller 已退出且仍在窗口内，可用兼容旧快照恢复控制，返回 `ROLLED_BACK`，CLI 非零退出。
- 新 controller 仍活着但超时，不启动第二个竞争者，进入已有停止和有期限清理。无法恢复不能记成成功或直接重派。

## 阶段 1–3 首次实施与历史验证

新增测试先于实现：最初三个记录／探测测试分别因缺少 RunIdentity、交接窗口和 probe 失败；实现后通过。所有新增进程测试都在工作树 `output/` 的独立目录创建配置、队列、任务与 work_dir，只使用 `lab_local`、`lab_remote`，不读取生产 nodes.conf。使用原 `solve_process.py` 和 `command_task`，业务只记录启动次数、执行短 sleep 或测试专用同步点。

验收命令，在指定工作树执行：

```bash
mkdir -p output
python3 -m unittest discover -s scheduler/tests -p test_handover.py -v > output/handover-acceptance.log 2>&1
python3 -m py_compile scheduler/native/*.py scheduler/scripts/handover.py scheduler/scripts/check_handover.py
git diff --check
```

| 检查 | 证据／结果 |
| --- | --- |
| 新增隔离测试 | 17 项：14 PASS、3 FAIL（192.107 秒）；[日志](../../../../.worktree/sched-handover-20261116/output/handover-acceptance.log)。 |
| 本机交接 | 新 PID／代次和 `candidate-v2` 标记；原监督器及 attempt 不变；竞争者每 5ms 尝试取 owner 锁，没有取到；原 owner 进程不变；随后第二项正常完成，两项各启动一次。 |
| 远端交接 | 8 秒实验租约及默认 180 秒租约分别验证；原 worker、attempt、owner session 不变；starts 一行、最终登记一条。 |
| 混合与并发 | 同时存在本机和远端 RUNNING 任务时交接；并发请求被独占请求锁拒绝；两项各执行一次。测试同步点只保证两任务重叠，不负责排队或调度。 |
| 自然完成与结果唯一性 | 本机任务在交接窗口内完成后只收取一次；模拟 DB 提交后导出中断，重复导出及重复完成登记均不重复结果。 |
| 失败与清理 | 语法错误候选拒绝；新 controller 初始化失败后恢复旧代码；stop、本机 proxy 死亡、窗口过期均保留清理语义。暂停远端续租直到 8 秒租约过期，得到 143、infrastructure_lost 和真实退出证据，没有重新启动。 |
| 相关既有回归 | 45 项中 44 通过；LOST 重排测试在原 25 秒夹具期限内未完成。仅将测试 controller 的派发冷却设 0、轮询设 0.1 秒后定向复验；PASS：1 项，使用实验级 0 冷却／0.1 秒轮询；不改生产默认值。[原回归日志](../../../../.worktree/sched-handover-20261116/output/handover-regressions.log)、[定向日志](../../../../.worktree/sched-handover-20261116/output/handover-lost-regression-final.log)。 |
| 静态检查 | `py_compile`、新增模块重复方法检查、`git diff --check` 通过。审查仅针对本次增量。 |

相关既有回归范围为 `test_local_execution`、`test_code_snapshot`、`test_nodepin`、`test_hotreload`、`test_resilience_dispatch`、`test_qos`、`test_resource_policy`。运行时将既有测试中指向 `scheduler/runtime` 的 TemporaryDirectory 改到本树 output，并用 `ISLA_SCHEDULER_SOURCE_ROOT` 指向主 checkout 读取原监督器。没有初始化或修改 Isla 子模块。首次未指定该来源时的三个“缺少 isla/scripts”失败属于夹具来源问题，修正后不再出现。

早期隔离测试也遇到固定 5 秒 sleep 无法保证两节点同时 RUNNING，以及过短启动等待；分别通过同步点和有限启动等待修正。早期失败保留在 `output/handover-tests.log` 等日志；不能将这些中途测试写成整套 PASS。收尾只复验受影响项，最后再执行新增隔离验收，不重复整个 scheduler 测试集。

测试结束会等待 driver，核对本例 proxy／监督器启动身份已退出；远端 case 另核对原 worker 已退出。阶段 1–3 测试临时目录中的 driver 已退出，测试记录的 proxy／本机监督器身份已核对退出，进程 case 临时目录已清理。没有本轮待跑的测试会话。

## 首次部署步骤与剩余限制

1. 先评审本工作树源码与报告，再由评审者在该分支提交；本轮不合入。
2. 等现有旧 daemon 的批次结束，按现有流程从新版代码启动下一轮。不得对旧在途任务使用此交接能力。
3. 先提交短 command_task，记录新轮 `run-identity.json`、ready、job/attempt 和 owner。
4. 在新轮的明确 run 上检查，再执行交接：

```bash
python3 scheduler/scripts/check_handover.py --run "$RUN"
python3 scheduler/scripts/handover.py --run "$RUN" --source "$NEW_SCHEDULER" --timeout 30
```

5. 确认 `COMMITTED`、新 controller PID／代次、原 attempt 和执行进程身份、唯一结果，再在正常任务批次使用。`ROLLED_BACK` 表示原代码恢复，不能记成新版本上线。

真实 SSH、整服务替换、driver 崩溃、旧 controller 暂停后强制接管及电源故障恢复均未验收。大量并发 attempt 或慢 RPC 可能没有足够切换余量，此时拒绝交接而不是延长原租约。旧 proxy／监督器／远端 worker 的运行代码不会随 controller 更新；改变它们的协议需要先保证兼容，不能仅凭同一协议号假定安全。


## 阶段 4：整个 daemon／driver 替换及崩溃恢复（追加任务）

上轮阶段 4 验收：专项 14/14 PASS（15.958 秒），相关回归 47/47 PASS（4.687 秒）。本轮统一版本复验的最新结果见末节。执行管理进程持有原任务，外层 daemon、driver 和 controller 可以替换或恢复；driver 不再依赖自己最初创建的 Popen 对象来识别在途任务。测试中整个 daemon 和 driver 的 PID 都变化，原监督器和本机 owner 不变；远端 controller 暂停后被精确清理，新 controller 接管原 worker，旧代次的取消被拒绝。

收尾核对以当前保存的日志为准：将早稿中与日志不一致的 11/11、50/50 修订为 14/14、47/47；不沿用缺少当前日志支持的数字。

### 范围与保守取舍

- 增加独立执行管理进程 `guardian`。它持有 controller、proxy、日志句柄和本机 owner 管道；只替换外层代码时，执行层继续运行原代码。新 daemon 默认启用 `--durable`，直接 driver 需显式启用。
- driver 使用跨进程独占锁及代次；`guardian-children.json` 持久保存客户端 entry、PID／启动身份、日志与退出码。新 driver 从这些记录和 SQLite 唯一结果恢复 active/done，不重复创建已有 entry。
- controller 定期保存恢复配置与节点状态，恢复时以 SQLite 当前 job/attempt 为依据重建预约，保留 UNKNOWN、LOST 历史和隔离。STARTING 必须先按原 attempt 探测；已发布的本机启动请求只恢复观察，不再发布一次。
- 强制恢复先按保存的启动身份终止旧 driver/controller 及 controller 的 RPC 进程组，包括暂停的旧进程。不能只改 PID 文件后允许它复活。远端先提升 `controller_generation`，worker 在 owner/launch/observe/释放入口核对；该字段与输入缓存的 `generation` 分开，避免混淆。
- 已有 stop/ended、管理进程死亡、租约已失效或退出证据不足时，拒绝无损恢复，不能据此重新执行状态未知的任务。legacy 远端的在途计划交接和 controller 崩溃恢复均拒绝。
- **稳定执行管理进程及其执行 unit 本身不在轮次内升级；其死亡或主机重启不承诺无损恢复。** 这是本次最保守的生命周期边界，不把整个执行层都被杀死称为可无损恢复。失去接管超过有限宽限时清理任务，避免无限留存。

### 新增入口与代码

| 入口 | 行为 |
| --- | --- |
| `scheduler/native/durable.py`、`guardian.py` | 独立生命周期、持久客户端、精确进程信号和可重新连接的进程句柄；原 driver 崩溃不会切断 owner/proxy 管道。 |
| `scheduler/native/recovery.py` | controller 恢复、当前代次写权限检查、预约和未知状态重建。 |
| `scheduler/native/replacement.py` | 新代码独立快照与预检；计划交接后释放旧 driver，或精确撤销旧进程再恢复；保留原 run。 |
| `scheduler/scripts/run_remote.py --resume-run RUN` | 读取原 driver 参数、代码位置、客户端和结果，补齐 JSONL 后继续原队列。 |
| `scheduler/scripts/replace.py --run RUN --source SCHEDULER [--recover]` | 直接 driver 的计划替换或恢复。 |
| `scheduler/scripts/sched_ctl.py replace/recover --home HOME --source SCHEDULER --wait 60` | 替换或恢复整个 daemon 包装和 driver；真实任务不由包装进程持有。 |

SQLite 的 driver_results 提交成功后，即使 JSONL 尚未替换，新 driver 也会重建导出；同一 job 重试导出不增加第二行。controller 的完成记录与 JSON 导出保留阶段 1 的唯一性约束。

systemd 调度 unit 使用 `KillMode=process`；执行管理进程进入独立 `isla-execution-*.service`，执行 unit 使用 `KillMode=control-group`。外层 TERM 表示脱离已有 driver；停止任务使用 scheduler 的 stop 入口。`_service` 再次启动发现兼容执行管理进程时恢复原轮次，不归档活动 run。单元启动显式传递原源码根目录，不把代次快照目录误当工作区。

### 阶段 4 验证

在指定工作树执行：

```bash
python3 -m unittest discover -s scheduler/tests -p test_durable.py -v > output/durable-acceptance-final.log 2>&1
```

[阶段 4 专项日志](../../../../.worktree/sched-handover-20261116/output/durable-acceptance-final.log)：14/14 PASS，15.958 秒。

| case | 已观察到的结果 |
| --- | --- |
| 整个 daemon／driver 计划替换 | 两个外层 PID 变化，原监督器、owner、业务启动次数保持，最终一条结果。 |
| 包装进程崩溃后 recover | 精确撤销旧 driver／包装，保留仍存活的 controller；原任务和原 run 保持。 |
| driver 崩溃后重连 | 原 proxy、监督器及 owner 保持，只执行一次。 |
| controller 崩溃恢复 | 新 controller 代次推进，恢复原 proxy 和本机任务。 |
| 完成后 driver 尚未导出即崩溃 | 从完成记录与客户端退出记录补出唯一结果。 |
| 数据库提交后导出丢失 | 重建 JSONL，重复登记仍一条。 |
| driver 未确认客户端创建即中断 | 从持久客户端恢复 active，不重新派发相同 entry。 |
| 旧 controller 暂停后接管 | 原进程被精确清理，远端 worker／attempt 保持；旧代次 cancel 被拒绝。 |
| 旧代次续租／取消／owner 释放 | 拒绝且原控制文件和 owner 记录不被修改。 |
| 子进程已退出但尚未 wait | 不抢先伪造 125，等待管理进程给出真实退出码。 |
| 失联超过认领期限 | 专用短租约结束后清理管理进程持有的 sleep，stop 标记存在，执行进程和管理进程均退出。 |
| systemd 生命周期边界 | mock 验证外层 process 与独立执行 unit control-group，未操作真实服务。 |

本机与模拟远端都使用原监督器和隔离 command_task。测试同步点受业务外限约束，只保证崩溃／替换发生时任务仍在运行，不承担排队和调度。每个 case 结束前关闭本例执行管理进程，核对原 proxy／监督器／worker 退出；不留待本轮结束后运行的假任务。

[相关回归日志](../../../../.worktree/sched-handover-20261116/output/durable-regressions.log)：47/47 PASS，4.687 秒；覆盖 `test_daemon`、`test_resilience`、`test_code_snapshot`、`test_nodepin`、`test_local_execution`。所有 TemporaryDirectory 强制放本工作树 output，监督器只读来自主 checkout。未访问共享 runtime、真实节点或真实 systemd。

14 项专项日志中保留了一条测试 SQLite 连接未显式关闭的 ResourceWarning。生产导出及恢复连接已使用 closing；最后补齐测试连接的 close，两个导出用例在将 ResourceWarning 设为 error 后通过（[定向日志](../../../../.worktree/sched-handover-20261116/output/durable-export-cleanup.log)）。不删除原日志中的警告，也不把警告称为进程残留。

本次还修正了一个交接竞态：进程退出但管理进程尚未 wait 时，不能先按 PID 消失伪造 125，否则正常的 75 交接退出会被误判失败。修复后整个 daemon／driver 替换通过；此前失败保留在中途日志，不记为 PASS。

静态检查：`python3 -m py_compile scheduler/native/*.py scheduler/scripts/*.py`、`git diff --check` 通过。阶段 1–3 的最后完整验收失败保留为历史边界，未用阶段 4 的专项结果冒充全仓测试。

### 真实部署与未测边界

首次仍须等旧 daemon 正常收尾，再从评审后的新版启动新轮次。新轮先用短任务验证 durable 模式和目标代码兼容，再使用 replace/recover。当前共享 daemon 没有重启、没有迁移，已有队列没有修改。

真实 SSH、真实用户 systemd 的 cgroup 行为尚未实机验收；本轮按要求只跑隔离假任务，服务调用全部模拟。执行管理进程／执行 unit 自身死亡、主机重启、磁盘损坏、任意跨协议升级，以及已经超租约的任务，不承诺无损恢复。大并发或慢 RPC 可能不足以在原租约内恢复，此时失败收尾而不放宽原预算。

最后核对：output 下没有仍持有测试 cwd 的活动进程，没有未清理的进程 case 临时目录；proxy／监督器／worker 及管理进程的清理由各 case 的退出核对保证。源码语法、diff 空白检查通过，HEAD 仍为上述基线、暂存区为空。所有实现和测试保留在原指定工作树；没有提交、merge 或 push。


## 遗留三项调查、修复与统一版本复验

### 三项的归因与证据

| 历史失败 | 结论 | 依据与处理 |
| --- | --- | --- |
| 混合交接超过认领期限 | **实际代码缺陷，兼有原 8 秒实验预算过紧的影响。** 新 controller 已成功续租，仍被旧 controller 的续租截止拒绝。 | 受控时钟用例在修复前稳定报“认领超出交接期限”，修复后通过。分开首次认领与收尾的期限，保留请求总时限及新的同长度租约检查；不延长 worker 原 lease_seconds。 |
| 普通远端测试在 RUNNING 前超时 | **启动夹具的固定总等待不足，非业务执行失败。** 历史记录仍在 RESERVED，尚未启动业务。 | queue-policy 比首个 job 事件早 10.726 秒；最后 RESERVED 事件到对应 JSON 的落盘相隔 2.659 秒。初始化、缓存准备、同步提交都消耗同一个 30 秒墙钟预算。改成只接受真实状态推进的等待，并记录时间线。 |
| 超租约远端测试在 RUNNING 前超时 | **同类启动夹具问题，原测试未进入租约失联验证。** | queue-policy 比首个 job 事件早 8.934 秒；RESERVED 事件到 JSON 落盘相隔 3.645 秒。仍有事务 journal，不能据此把任务判为已启动后卡死。新用例先观察 RUNNING，再停止续租并验证原 8 秒租约清理。 |

[历史快照提取数据](../../../../.worktree/sched-handover-20261116/output/handover-followup-diagnosis.json)来自失败时保存的 run。SQLite 热 journal 只在临时副本中恢复，原失败证据不改。事件到 JSON 的时间差包括提交、文件写入和调度等待；没有当时的系统性能采样，不能把它全部称为 fsync 延迟，也不能断言某个具体 CPU 负载。

### 实际修复与夹具约束

`controller_handover.py` 保留两个时限：旧 lease 决定首次认领必须何时发生，`request_deadline` 保留用户请求的总截止。新 controller 在每项原租约内续租成功后，导出和就绪不再受旧续租绝对截止误伤，但同时受请求总截止和新续租截止约束。进入 ready 前再检查一次。续租时间使用 RPC 开始时间估计，避免把返回延迟当成额外租约。整组交接状态一次事务提交，减少停观察期间逐项同步提交；没有关闭 SQLite 同步或放松结果唯一登记。

例如：原来 10:00 续租、租约 8 秒，新 controller 在 10:06 已续上，10:09 完成导出。原代码仍拿旧 10:08 拒绝；现在只有在请求总时限内、且新的 8 秒租约尚未到期时允许完成。首次认领晚于旧租约、导出超过新租约、或超过用户总时限，仍然拒绝。

夹具没有只把 30 秒改成更大的固定 sleep：

- 启动观察以真实 job 状态及 attempt 身份推进为依据。相同状态、重复心跳不重置进展计时；同一阶段连续 30 秒无进展即失败，整个启动还有 90 秒上限。该上限只用于控制面初始化及准备，不改业务外限或租约。受控时钟验证“逐阶段推进的 80 秒启动可完成”，同时验证“RESERVED 重复 31 秒仍失败”。
- 远端任务在 driver 启动之前就配置测试同步点；保持在途直到测试完成身份核对，不再赌固定 5 秒 sleep 足以跨过准备、观察和交接，也不再在启动后修改 task.json。
- 普通远端／混合成功用例使用 30 秒实验租约，覆盖已观察到的多次同步提交和 RPC；交接请求总限仍是 20 秒。原 8 秒短租约保留给真实失联清理用例，默认 180 秒交接用例也保留。生产默认值未修改。受控时钟的认领边界用例仍用 8 秒，避免较长的成功用例预算掩盖期限错误。
- 新增 `handover-timing.jsonl`，失败时可区分准备、检查点、首次续租与收尾；夹具启动阶段记录保存于 [时间线](../../../../.worktree/sched-handover-20261116/output/handover-followup-startup.jsonl)。最终 17 项中的 9 个单任务启动记录全部完成，最慢为 8.795 秒（[摘要](../../../../.worktree/sched-handover-20261116/output/handover-followup-startup-summary.json)）；混合用例单独等待两项 RUNNING。

### 重跑中发现的 pidfd 兼容缺陷

本轮 app-server 的默认解释器为 Conda Python 3.13.9，没有 `os.pidfd_open`；系统 Python 3.14.4 同时支持 pidfd_open 和 pidfd_send_signal。阶段 4 首次在当前环境重跑出现 5 个 failure、2 个 error（含清理断言），不能沿用上一轮 PASS。

`durable.signal_identity` 现沿用已有本机恢复助手的办法：当前 Python 缺少能力时，通过 `/usr/bin/python3` 完成同样的启动身份核对与 pidfd 发送，且只传 PID／启动身份，不使用裸 PID 的弱化回退。系统助手仍不支持时明确失败。另补上进程刚退出时 pidfd_open 的 ProcessLookupError 处理。新增用例先验证错误启动身份不能发送信号，再实际验证有效 pidfd 信号使本例 sleep 退出。

失败轮留下的一项暂停 controller 已限定在本工作树 output、核对 PID 和启动身份后清理（[记录](../../../../.worktree/sched-handover-20261116/output/handover-followup-failed-process-cleanup.log)）。后续完整阶段 4 重跑通过，包括旧 controller 暂停后接管、超期清理和包装恢复。

### 最终统一版本验证

受测源码：原指定分支 `feat/sched-handover-20261116`、HEAD 仍为 `ac22d46053b3cff07572c3f3e6422a816755d804` 加工作树未提交改动。阶段 1–3 和阶段 4 串行运行，未并发压测共享磁盘，不操作共享 daemon 或现有队列。

| 验证 | 最终结果 | 日志 |
| --- | --- | --- |
| 完整阶段 1–3 | **17/17 PASS，71.531 秒** | [verified17](../../../../.worktree/sched-handover-20261116/output/handover-followup-verified17.log) |
| 完整阶段 4 | **14/14 PASS，28.697 秒** | [verified14](../../../../.worktree/sched-handover-20261116/output/handover-followup-verified14.log) |
| 相关回归 | **47/47 PASS，4.664 秒** | [regressions](../../../../.worktree/sched-handover-20261116/output/handover-followup-regressions.log) |
| 新增期限／进展／pidfd 边界 | **7/7 PASS，0.512 秒** | [timing](../../../../.worktree/sched-handover-20261116/output/handover-timing-tests.log) |

相关回归范围为 `test_daemon`、`test_resilience`、`test_code_snapshot`、`test_nodepin`、`test_local_execution`，与阶段 4 上轮的 47 项一致。该运行把所有 TemporaryDirectory 定位到本工作树 output，并只读使用主 checkout 的监督器。新增边界测试的修复前失败记录保留在 `output/handover-pidfd-red.log`；第一次期限回归也在本轮工具输出中确认了修复前的失败。

可复验命令（在指定工作树串行执行）：

```bash
python3 -m unittest discover -s scheduler/tests -p test_handover.py -v
python3 -m unittest discover -s scheduler/tests -p test_durable.py -v
python3 -m unittest discover -s scheduler/tests -p test_handover_timing.py -v
```

剩余边界不变：真实 SSH 和真实 systemd cgroup 尚未实机验收；管理进程本身死亡或主机重启仍不承诺无损恢复。历史失败日志保留；上述 PASS 只对应本轮统一源码与隔离配置。静态检查及最终残留核对见收尾记录；不提交、不合并、不推送。

本轮收尾：源码与相关测试 `py_compile`、`git diff --check` 通过。[残留审计](../../../../.worktree/sched-handover-20261116/output/handover-followup-process-audit.json)确认活动测试进程 0、进程 case 临时目录 0。工作树 HEAD 未变，暂存区为空；没有提交、merge 或 push。
