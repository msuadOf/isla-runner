
## 求解器超时：路径直接 dead

Isla `fb0fa098` 已在 `perf/solver-timeout-dead-20261118` 提交。scheduler 的退出码分类已在父仓独立分支 `fix/solver-timeout-exit-code-20261118` 提交为 `85b8c7f3`。两者均待合入。PMP=2 两输入逐字段签收通过。4090 上的 LOAD 短探针实际丢弃 10 条路径并返回 **66**，scheduler 记录 `error`，运行 JSON 与缓存 manifest 的计数均为 10。 [原始证据](raw/solver-timeout-dead-20261118/probe-results.json)

### 实现与约定

- 缺省 `[execution_limits.solver] on_unknown = "dead"`。CLI `--solver-on-unknown=dead|error` 覆盖 TOML。解释器在路径边界处理真实 Z3 Unknown 和线程中断超时。普通分支逐侧判定，两侧都丢弃时计两条。区域沿用死臂事务处理，撤销该臂的事件、定义、周期和义务。符号值具体化保留仍可行的剩余候选及重试操作数。
- 根出口可行性和整体义务没有单臂归属。真实未判定时复用区域拒绝和普通分叉回放，随后每条路径各自查询。defer 主动略过的查询、无 SMT 的未查询判定及显式可选布尔证明资源预算沿用原有控制流。单次 SMT 限时和独立终值限时按原参数生效。
- 逐路径记录 IR 函数和 PC、Sail 位置、用途、耗时、限额和累计计数。输出 `valid=false`、`invalid_reasons`、丢弃计数和前五个位置。缓存顶层与内部执行摘要都有同一作废标记。读取端先检查标记，再读路径和前态。验收求解继续传播真实失败。
- 已丢弃路径的运行收尾优先返回 66，覆盖正常退出和普通 partial 或执行错误的 1。强制区域失败、panic、信号、外层限时以及资源和基础设施失败保留原状态。`error` 模式遇到真实失败后停止探索，按旧错误码非零退出。 [源码盘点](raw/solver-timeout-dead-20261118/audit.md) · [实施前设计](raw/solver-timeout-dead-20261118/design.md)

### 回归

| 检查 | 结果 |
| --- | --- |
| 普通分支红测 | 注入一侧 Unknown 时，基线未继续另一侧。 [日志](raw/solver-timeout-dead-20261118/rust-red-test.log) |
| 协议红测与绿测 | scheduler 基线将 66 加 partial 摘要归为 partial，修正后归为 error。 [红测](raw/solver-timeout-dead-20261118/scheduler-red.log) · [绿测](raw/solver-timeout-dead-20261118/scheduler-green.log) |
| 路径策略 | 7 项通过，含断言、两侧 Unknown、具体化剩余候选、验收传播、error 模式及递归和平铺区域。 [日志](raw/solver-timeout-dead-20261118/lib-final-policy.log) |
| 区域与既有回归 | `RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1` 148 通过、5 忽略，`nested_merge_failure` 15 通过，含原 13 项。去重 24、历史 8、配置 76 通过。 [区域](raw/solver-timeout-dead-20261118/retest-region_merge.log) · [嵌套](raw/solver-timeout-dead-20261118/test-nested_merge_failure.log) · [去重](raw/solver-timeout-dead-20261118/test-dedup.log) · [历史](raw/solver-timeout-dead-20261118/test-history.log) · [配置](raw/solver-timeout-dead-20261118/retest-config.log) |
| isarch 入口 | 进程专用码、无丢弃时的 0／1、严重状态优先级、作废缓存拒绝、配置位置和终值收集定向回归通过。 [摘要与缓存](raw/solver-timeout-dead-20261118/isarch-tests.log) · [CLI](raw/solver-timeout-dead-20261118/test-solver_unknown_policy.log) · [终值](raw/solver-timeout-dead-20261118/test-terminal_query.log) |
| 构建 | `cargo fmt --check`、`git diff --check` 和官方 Z3 5.4.0 下启用 `smt-thread-interrupt` 的 release 构建通过。 [构建](raw/solver-timeout-dead-20261118/release-verified.log) |

### 4090 LOAD／STORE 对照

同一候选程序、冻结 IR、PMP64 配置和 T32。启用延迟出口检查、延迟 Z3 作用域及见证求值，沿用历史配方的 8192 步预算。逐路径 120 秒，程序墙钟 120 秒，scheduler 外限 150 秒，单次 SMT 限时 5 秒，scope 32 GiB。表中根区域按返回 `attempt_end` 的次数计，终态按 `PATH_CACHE_TERMINAL` 计。 [任务清单](raw/solver-timeout-dead-20261118/run-batch.json) · [原始统计与完整结果分布](raw/solver-timeout-dead-20261118/probe-results.json)

| 指令 | 策略 | 实际秒／退出码 | 丢弃 | 根成功／观察到的根结果 | 正常／异常终态 | scope 峰值 GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LOAD | dead | 120.77／124 | 33 | 256／401 | 6／18 | 7.015 |
| LOAD | error | 21.88／1 | 0 | 147／254 | 0／9 | 1.976 |
| STORE | dead | 120.75／124 | 33 | 250／387 | 11／14 | 6.809 |
| STORE | error | 19.51／1 | 0 | 146／247 | 0／10 | 1.837 |

LOAD 和 STORE 各有 32 次丢弃在 `core/range_util.sail:22` 的 `range_subset`，另各有一次在 `sys/vmem_utils.sail:141` 或 `:191`。两侧的根拒绝统计仍分别保留 23／24 个旧 `solver_unknown` 标签，来自 `get_X` 和 `split_misaligned` 等延迟模式挡下的必需查询。这些根尝试的真实查询数为零。窗口内可见的整体义务查询均为 UNSAT，出口可行性查询均为 SAT。两路 dead 都碰到程序外限，124 优先，保留逐条日志。error 提前停止，根成功率和终态数据只反映各自观察窗口。 [LOAD 日志](raw/solver-timeout-dead-20261118/load_dead_r2/raw.log) · [STORE 日志](raw/solver-timeout-dead-20261118/store_dead_r2/raw.log)

附加 LOAD 探针把逐路径限时缩到 10 秒、单次 SMT 限时缩到 1 秒，以便观察自然收尾。程序和 scheduler 外限仍为 120／150 秒。实际 60.95 秒返回 **66**。10 条丢弃都在 `sys/vmem_utils.sail:89`，同一计数见逐条诊断、最终统计、stderr 作废结论、运行摘要和 manifest。完成窗口记录了 99 条正常终态及 66 条 Sail 异常终态，scope 峰值 2.721 GiB。 用正式 CLI 以签收样例读回该 manifest 时，在加载路径前明确报作废并返回 134，沿用 release 对无效缓存的终止方式。 [拒绝日志](raw/solver-timeout-dead-20261118/cache-read-reject/raw.log) · [日志](raw/solver-timeout-dead-20261118/load_dead_exit_probe/raw.log) · [摘要](raw/solver-timeout-dead-20261118/load_dead_exit_probe/output/rv64_zLOAD.json) · [manifest](raw/solver-timeout-dead-20261118/load_dead_exit_probe/cache/LOAD/manifest.json) · [scheduler](raw/solver-timeout-dead-20261118/scheduler-results.jsonl)

### PMP=2 两输入语义门

沿用 owed-verify 的两份输入、固定编码 `0x00008103`、延迟及见证配方、T32 和单路径 30 秒。使用缺省 SMT 时限，程序／scheduler 外限 900／1000 秒。4090 在 446.27 秒收尾，峰值 7.173 GiB。85 批恢复 2707 条路径，共绑定 5414 次，最大同时驻留 solver 为 32。sample0 接纳 0 条，sample1 唯一接纳。全部前态、后态、访存、返回和按顺序核对的守卫同已签收参照。执行路径时限报 337 次，真实 SMT 超时、终值超时和丢弃均为 0，运行摘要无作废标记，退出沿用 1。 [签收摘要](raw/solver-timeout-dead-20261118/candidate-summary.json) · [逐字段对照](raw/solver-timeout-dead-20261118/candidate-field-comparison.json)

首次提交的四个探针清单遗漏了 `-A`，四项均在启动期退出。共享队列随后因旧任务清单缺失退出。两次独立磁盘队列遇到数据库落盘慢于主控就绪限时，最终将独立队列状态放在 tmpfs，仍由 scheduler 在 4090 运行。最终六项均确认退出，scope OOM 为零。本轮无在途请求。PMP64 两个 120 秒窗口只覆盖已观察的路径。 [调度退出](raw/solver-timeout-dead-20261118/scheduler-ended.json) · [最终队列](raw/solver-timeout-dead-20261118/scheduler-queue-status.json) · [首次退出](raw/solver-timeout-dead-20261118/scheduler-initial-results.jsonl)
