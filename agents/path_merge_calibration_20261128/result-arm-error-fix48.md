# 交付前错误臂认证提速

最终候选 `55e23ac1` 的冻结 **SD 在 3,628.11 秒、LOAD 在 1,966.94 秒**写出 `completeness=complete` 的 DAG。两项各有一条正常路径、三个 DAG 段，错误、panic 和未完成路径均为 0。第 143 行的 PTE 失败叶各 21 条，全部局部判死。认证耗时 SD **38.11 秒**、LOAD **19.98 秒**，原生查询均为 **0 次**。 [SD 清单](../../output/arm-error-fix48-20261201/final-evidence/sd/manifest.json) · [LOAD 清单](../../output/arm-error-fix48-20261201/final-evidence/load/manifest.json)

## 正式验收

| 从 isarch 启动计时 | SD，4090 | LOAD，本机 |
| --- | ---: | ---: |
| 四片到齐 | 1,426.72 秒 | 809.45 秒 |
| 出口义务认证返回 | 3,178.00 秒，`Unsat` | 1,694.41 秒，`Unsat` |
| 首片可行性返回 | 3,505.82 秒，`Sat` | 1,897.15 秒，`Sat` |
| 第 143 行局部反证 | 21 叶，38.11 秒 | 21 叶，19.98 秒 |
| 第 143 行批证／逐叶原生查询 | 0 次／0 次，0 秒 | 0 次／0 次，0 秒 |
| 整组出口交付 | 3,569.96 秒 | 1,934.34 秒 |
| 正常终态收集 | 3,617.73 秒 | 1,961.21 秒 |
| 完整 DAG 清单写出 | 3,628.11 秒 | 1,966.94 秒 |
| 进程结束 | 3,631.67 秒，退出 0 | 1,970.14 秒，退出 0 |
| 错误／panic／未完成路径 | 0／0／0 | 0／0／0 |
| 峰值 RSS | 15,158,076 KiB，14.46 GiB | 15,161,000 KiB，14.46 GiB |

两项均在 `n=2、4、8` 分别判死 1、5、15 条。逐叶表记录选择符、片、方法、结果、耗时和日志行。旧正式基线的 SD 在停止前已返回 9 次原生查询，共 3,619.56 秒。旧 LOAD 的 11 次共 1,290.82 秒。候选用数十秒结清了实际收到的全部失败叶。上游改动增加了快照数，运行在共享节点，前后时间用于比较认证阶段的量级。 [SD 逐叶表](../../output/arm-error-fix48-20261201/final-evidence/sd/pte-failure-leaves.tsv) · [LOAD 逐叶表](../../output/arm-error-fix48-20261201/final-evidence/load/pte-failure-leaves.tsv) · [正式基线](result-formal-2h35.md)

两项复用原冻结 IR、TOML 和指令编码。SD 为 STORE `0x0020b023`，LOAD 为 `0x0000b103`。同一 release 构建使用官方 Z3 5.4.0，参数含 `-T 32 --path-merging --merge-diagnostics detail --path-cache-only`。程序限时 7,200 秒，调度外限 7,260 秒，监督器沿用 1,800 秒无进展判定。4090 有可用配额，SD 与本机 LOAD 并行。最终运行从内存盘工作目录启动，避免本机磁盘配额再次阻断日志和缓存写入。 [SD 命令与终态](../../output/arm-error-fix48-20261201/final-evidence/sd/run.json) · [LOAD 命令与终态](../../output/arm-error-fix48-20261201/final-evidence/load/run.json) · [调度终态](../../output/arm-error-fix48-20261201/final-evidence/scheduler/queue-status.json) · [构建](../../output/arm-error-fix48-20261201/wide-release/direct.log) · [监督器](../../output/arm-error-fix48-20261201/run-wide.py)

## 实现

- 冻结失败点时保留该臂的循环片序号。原有错误位置、选择符和断言都随快照交给发布器。 [冻结入口](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/executor/region_engine.rs#L105) · [片信息](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/executor/region_merge/loop_control.rs#L499)
- 局部证明从失败守卫追到位向量的 ITE、拼接、切片及常量移位。重放保持定义当时的绑定。对冻结断言中的全宽等式，只连接目标与事实已经引用的位，带守卫的等式只在成立时生效。沿 ITE 分支传播字面量，剩余守卫由纯 Rust 的 Splr 布尔检查处理。抽象公式允许更多赋值，只有它也 `Unsat` 时才判死。遇到未决来源或达到证明预算时进入原生认证。 使用 Splr 的原因是单凭传播和枚举无法在预算内证明真实快照，而同一抽象公式在独立 Rust 检查中用时 0.08 秒。Splr 的布尔输入来自当前快照，结果无需原生 Z3 查询。 [抽象检查](../../output/arm-error-fix48-20261201/offline-splr-zero.log) · [快照重放](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/arm_error_replay.rs#L26) · [全宽等式投影](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/arm_error_proof.rs#L458) · [局部证明](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/arm_error_proof.rs#L30) · [常量移位量](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/finite_domain/ground.rs#L364)
- 把未决叶按循环入口和片序号分组。每个选择符控制本叶的完整公式，原生查询判断能否启用其中任一个。析取 `Unsat` 时整组结清。得到 `Sat` 时，只有完整公式在同一模型下验真通过的叶才可交付。其余叶和没有结论的批次沿原次序逐叶处理。已有停止信号走 `ProgramStopped`。 [分组和交付](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/executor/region_merge/parallel_errors.rs#L136) · [析取认证](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/query.rs#L128) · [模型验真](../../.worktree/isla-arm-error-fix48-20261201/isla-lib/src/smt/witness_shadow.rs#L524)

## 验证

- 新 Sail 场景先按有效性检查把值写入寄存器向量，再通过符号下标读取并断言。写死关闭及开启合并时的路径数、16 组逐输入结果、空失败断言集合和第 50 行的原生查询数。基线 4 个关闭格通过，另 8 格各有 1 次查询。完整候选 12 格通过。初次候选仍有查询，失败快照显示取位以常量右移和切片表示。接入已有的常量表达式求值后，逐叶诊断显示同一叶被局部判死。 [场景](../../.worktree/isla-arm-error-fix48-20261201/test/path-merge/scenarios/state-events/guarded-vector-read-assertion.sail#L1) · [红测](../../output/arm-error-fix48-20261201/red-sail/confirmed.log) · [局部判死日志](../../output/arm-error-fix48-20261201/shift-detail.log#L61)
- Rust 单测验证所有来源冲突时原生查询为 0，仍有可达来源或算术值无法追溯时各走 1 次原生查询。同片析取覆盖整组 `Unsat`、部分 `Sat` 逐叶验真及 `Unknown` 后重新逐叶查询，并核对不同快照的常量重绑定。第一次 Rust 红测编译达到外限。正式运行版本的最终库测试通过，库单测 1,608 通过、28 忽略、3 过滤，集成测试和文档测试均通过。命令为 `cargo test -p isla-lib --locked --offline --config profile.dev.debug=0 --config profile.test.debug=0 -j12 -- --skip i128_to_i64`。 [Rust 红测构建](../../output/arm-error-fix48-20261201/red-rust/run.log) · [库测试](../../output/arm-error-fix48-20261201/validation/final.log)
- 用 `make -C … test-path-merge` 分片覆盖 B64、B129、通用与长跑配置，以及 off、recursive、flat。正式运行版本的 1,812 个既有格与同基点 `e2362199` 逐格一致，包含 `zero-byte-store` 已有的 12 个同样失败格。加入 12 个通过的新格后，共 1,824 格。交付版本纳入上游零字节访存修复后，1,824 格全过。以与基点 `bd1b77fb` 同树的 `a35ca6b1` 作对照，1,812 个既有格的路径数、诊断、形状及结果均逐格一致。交付版本的 `cargo fmt --check` 与库测试均通过，库单测 1,611 通过、28 忽略、3 过滤。 [交付矩阵](../../output/arm-error-fix48-20261201/matrix-rebase/results.json) · [交付对照](../../output/arm-error-fix48-20261201/matrix-rebase/comparison.tsv) · [交付验证](../../output/arm-error-fix48-20261201/rebase-validation/run.log) · [全矩阵](../../output/arm-error-fix48-20261201/matrix/results.json) · [逐格对照](../../output/arm-error-fix48-20261201/matrix/comparison.tsv) · [既有失败](../../output/arm-error-fix48-20261201/matrix/zero-byte-store/B64-default-off.log)

最终候选 `55e23ac1` 的库单测 1,625 通过、28 忽略、3 过滤，集成及文档测试均通过。用同一 Sail 插件和官方 Z3 重跑基点 `9a5aebd3` 的全部矩阵。基点 1,824 格、候选 1,836 格均通过，1,824 个既有格的路径数、诊断、形状和结果逐格相同。比较仅规范化诊断中的工作树路径。 [最终库测试](../../output/arm-error-fix48-20261201/wide-validation/direct.log) · [最终矩阵](../../output/arm-error-fix48-20261201/matrix-wide/results.json) · [最终逐格对照](../../output/arm-error-fix48-20261201/matrix-wide/comparison.tsv)

## 前几轮运行与定位

首轮候选 `f1a780e4` 在本机并跑。共享调度器的本机 owner 退出后，两项在约 2,560 秒收到 SIGTERM。LOAD 在 2,557.54 秒记录了整组出口交付，SD 写出 0 路径的 `partial` 缓存。两项没有可信的最终子进程统计。 [首轮 LOAD 日志](../../output/arm-error-fix48-20261201/load/evidence/probe.log) · [首轮 SD 日志](../../output/arm-error-fix48-20261201/sd/evidence/probe.log)

第二轮 `5b4e1886` 基于 `541f49db`，由独立调度器在本机跑 LOAD、4090 跑 SD。两项均收到了 21 条 PTE 失败快照，各有 10 条局部判死。LOAD 其余 11 条由 2 次批查和 1 次逐叶查结清，原生查询共 2,073.19 秒。SD 的 `n=4` 批查判死 3 条，原生查询 642.96 秒，`n=8` 批查超过 1,800 秒无进展。SD 收尾时记录交付事件，随后被监督器终止。两项的错误叶处理明细保留到选择符及片序号。 [LOAD 逐叶](../../output/arm-error-fix48-20261201/load-retry/evidence/metrics.json) · [SD 逐叶](../../output/arm-error-fix48-20261201/sd-retry/evidence/metrics.json)

| 第二轮指标 | LOAD | SD |
| --- | ---: | ---: |
| 四片到齐，秒 | 786.93 | 1,225.75 |
| 整组出口交付，秒 | 3,965.00 | 5,186.59，停机收尾 |
| DAG 写出，秒 | 4,027.39，`complete` | — |
| 进程结束，秒 | 4,038.28，退出 0 | 5,194.29，SIGKILL |
| 错误／panic／未完成路径 | 0／0／0 | 日志无 panic，最终计数缺失 |
| 峰值 RSS，KiB | 17,122,952 | 17,131,188 |

隔离 LOAD 探针在 2,482.45 秒保存第一份未决快照后结束。目标位经过两条无条件全宽等式回到 ITE 来源，另有来源依赖带守卫的全宽等式。宽等式合成用例先失败，随后以 0 次原生调用通过。真实快照的原生文本导出需消除枚举打印重名，规范化文本回放有 743 条前提。完整集成的离线证明返回 `Unsat`，耗时 160.70 秒，该结果使用 debug 构建。独立 release 构建处理抽出的布尔公式用时 0.08 秒。 [探针日志](../../output/arm-error-fix48-20261201/observe/evidence/probe.log#L486) · [宽等式红测](../../output/arm-error-fix48-20261201/red-rust/wide-alias.log) · [宽等式绿测](../../output/arm-error-fix48-20261201/green-rust-wide-alias.log) · [离线证明](../../output/arm-error-fix48-20261201/offline-source-proof-rust-final.log)

最终候选第一次启动时，本机写日志遇到磁盘配额错误，调度器同时取消远端项。保留这一轮日志，迁移到内存盘后重新提交。 [配额失败日志](../../output/arm-error-fix48-20261201/wide-formal-scheduler.log)

## 提交

私有工作树为 `.worktree/isla-arm-error-fix48-20261201`，分支为 `perf/arm-error-fix48-20261201`。交付候选 `55e23ac1` 基于 `9a5aebd3`。原生 SMT 查询与纯 Rust 布尔证明分别计数，后者只用于判断不可达。
