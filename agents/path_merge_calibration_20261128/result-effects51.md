# 无序路径的状态更新合并

共享测试的 10 个状态更新场景共 120 格全部通过。缺省模式按守卫合并周期数、分支公告、间接寄存器写和 RAM 更新。普通分叉现在保留入口周期，原有的逐输入周期错误已修复。严格事件序下，交换寄存器写入次序的两臂仍各自交付。冻结 SD／LOAD 在同一窗口内推进到相同阶段，逐阶段墙钟的“不变慢”门槛尚未签收。

## 实现和边界

| 拒绝原因 | 处理 |
| --- | --- |
| `ZeroByteWrite` | 无序模式的空数据写沿用普通执行的成功结果。RAM 版本和访存事件保持原样。 |
| `MissingRamVersion` | 没有内存回调时，写入只发布带守卫的访存事件。第三方写回调若没有版本契约，仍会拒绝，因为它可能更新解释器之外的设备状态。 |
| `OpaqueRangeOverlap` | 保留可能命中自定义设备或不透明区域的写入检查。回调接口只接受具体地址，且可以修改宿主状态。能证实写范围与这些区域不相交时允许推演。 |
| `CustomRegion` | 无序模式允许声明纯读的自定义设备进入推演。需要原成员执行的不透明读继续走已有交付入口。有序模式仍执行原检查。 |
| `RemoteArmNotTransferable` | 远端臂可移交周期、分支公告、普通数据写和 RAM 版本。解释器同步、外部 I/O 等无法用事件和符号重放的指令仍会拒绝；远端错误叶带写入时仍由本地重推。 |
| `LoopMemoryWrite` | 无序循环允许带 RAM 版本的写和只发事件的写参与折叠。 |
| `LoopExitShape` | 无序折叠接受已抵达同一条续接指令的出口。尚未抵达同一续接点的前沿仍须保留自己的位置。提前返回等形状由公共续接的改动继续处理。 |
| `LoopRegisterOrder` | 无序折叠使用实际寄存器写集合。严格模式的写次序检查继续生效。 |
| `LoopExitPrefix` | 无序循环继续臂继续交由原有循环工作栈处理，早先到达的出口在闭合时参与合并。 |
| `IndirectWriteDepth` | 无序模式下，地址写按实际寄存器进入调用者写日志。若收到现有的带守卫引用值，复用寄存器向量写，逐候选保留旧值并用选择条件更新。严格模式仍检查深度。 |

- 普通检查点原先从迹创建 `Checkpoint` 时把 `cycles` 初始化为零。恢复任务用该字段覆盖当前计数，因此被排队的分支丢掉公共前缀的周期。最小 Sail 红测中 (x=1) 应返回 `0x21`，实际返回 `0x20`。共享场景应读到 (x=0) 的累计周期 2，基线只读到 1。现在普通检查点和远端入口共用保留计数的实现。 [检查点](../../.worktree/isla-effects51-20261201/isla-lib/src/smt.rs#L4742) · [红测](../../output/effects51-20261201/checkpoint-red.log)
- 无序周期数随执行帧复制、恢复、重命名和选边。汇合使用已有的 SMT 条件选择，周期事件与分支公告事件使用原有事务守卫。按严格事件序执行时仍采用原周期原语。 [帧](../../.worktree/isla-effects51-20261201/isla-lib/src/executor/frame.rs#L68) · [状态汇合](../../.worktree/isla-effects51-20261201/isla-lib/src/executor/region_engine.rs#L904) · [周期原语](../../.worktree/isla-effects51-20261201/isla-lib/src/executor.rs#L3211) · [事件守卫](../../.worktree/isla-effects51-20261201/isla-lib/src/smt.rs#L845)
- 调用摘要按执行配置计算，实际写入继续沿用既有寄存器和内存入口。正宽写对不透明区域的限制仍在写入前检查。远端版本和事件通过已有臂后缀重命名及导入。 [间接写](../../.worktree/isla-effects51-20261201/isla-lib/src/executor.rs#L989) · [效应摘要](../../.worktree/isla-effects51-20261201/isla-lib/src/executor/region_summary.rs#L66) · [RAM](../../.worktree/isla-effects51-20261201/isla-lib/src/memory.rs#L357) · [远端臂](../../.worktree/isla-effects51-20261201/isla-lib/src/executor/region_merge/parallel_arms.rs#L119) · [循环出口](../../.worktree/isla-effects51-20261201/isla-lib/src/executor/region_merge.rs#L2564)

## 测试分支和环境

候选从 `isarch d77c384c` 起步，随主线依次变基到 `f2716604`、`281b06ac`、`084beb2f` 和最终基点 `e7d670cd`，每次变基后重跑全矩阵。最终分支为 `perf/effects51-20261201`，普通检查点修复 `7f2c16ab`，状态合并 `060d579c`，合并提交 `56b6f7fd`。新基点增加的汇合标签分支复用了同一个效应摘要入口。私有分支用 `git merge --no-ff` 合入共享测试，变基时仍保留原提交 `6db9e1af`（运行器）和 `d0ce68b2`（场景）。冲突沿用共享测试的逐输入和形状判据，删除本任务已实现的临时 XFAIL 声明。原 `-merges` 对照场景沿用基线。 [共享测试报告](result-merge-tests53.md)

配额写满期间第一次 scheduler 启动和基线 Cargo 构建失败，均从头复跑，未计入验证。一次工作树内构建在 property 编译中到限。合入共享测试后重试时，Rust 编译进程又在等待 Btrfs 分配空间，取消后短暂用一份内存盘 target 完成验证。共享 daemon 有一个旧队列项引用了已不存在的任务文件，本任务使用隔离的 scheduler controller。临时 /dev/shm 构建目录在迁回各自工作树后已清理；冻结对照和 clause 探针的原始日志以压缩包保存。 [配额失败记录](../../output/effects51-20261201/build-baseline/quota-failure.jsonl) · [基线复跑](../../output/effects51-20261201/build-baseline/scheduler.jsonl) · [最终验证命令](../../output/effects51-20261201/final-e7d670cd/task.json)

## 最终验证

在 `56b6f7fd` 上，用 Rust 1.93.1、Sail 0.20.1 和 Z3 `d6c9b4fbb` 运行 `make -C .worktree/isla-effects51-20261201 test-path-merge` 的全矩阵（B64／B129、通用／长跑、off／recursive／flat）。全矩阵共 **2,232 格，2,056 PASS、148 XFAIL、28 FAIL**。共享场景的 40 格 XFAIL 和 12 格周期 FAIL 转为 PASS。本任务另补普通分叉周期、被调函数间接写和无回调的条件写三组，各 12 格 PASS。变基继承的两个循环场景也各 12 格 PASS。 [逐格数据](../../output/effects51-20261201/final-e7d670cd/candidate.json.gz) · [状态更新日志](../../output/effects51-20261201/final-e7d670cd/scenario-logs.tar.gz) · [调度终态](../../output/effects51-20261201/final-e7d670cd/ended.json)

M4 的逐输入期望与 `d0ce68b2` 一致，包括访问次数、数据、路径分组和 `finish` 次数。 `guarded-cycle-count-progress` 在 off 下的两个输入分别读到 2、4，合并模式只调用一次 `finish`。同深度和跨调用间接写均通过。全局状态模式用库测试显式开启 `region_global_state=true` 核对同一组符号输入和寄存器后态。空写保留 RAM 旧值，固定上界循环只写各输入要求的字节。严格事件序的对照仍有两组，逐输入写序符合原判据。 [各场景判据与结果](../../output/effects51-20261201/final-e7d670cd/scoped-results.json)

以共享矩阵为基线，除 52 个转绿格外有 27 格诊断差异。组合场景三个长跑格的 `finish` 调用记录次序不同，路径分组、调用数和拒绝次数相同。继承 `e7d670cd` 后，`exit-after-inner-join`、`prefix-kept-after-midregion-failure` 的原生查询在各四格中从 7 降到 5，`shared-fault` 各四格从 5 降到 4，`union-guarded-register-reference` 各四格从 3 降到 2。`shifted-bounds-share-iterations` 的八个合并格随 `084beb2f` 将两轮循环的 `item_at` 下标具体化为 0、1，原有的三次循环体调用和逐输入结果保持一致。原矩阵改为共享验收后的 XFAIL 属于用户新要求的更少路径或续接次数，逐格记录保留其原结果。28 个硬失败来自已有的断言场景 12 格、字符串谓词 12 格和组合场景 4 格。 [逐格对照](../../output/effects51-20261201/matrix-comparison.json) · [共享基线的失败说明](result-merge-tests53.md)

`cargo test -p isla-lib -- --skip i128_to_i64` 按缺省并发通过，单测 1,632 项、集成测试 54 项、文档测试 3 项通过，28 项按仓库配置忽略，3 项由指定筛选跳过。运行器 46 项单测通过。`cargo fmt --all`、`cargo fmt --all --check`、`git diff --check` 通过。 [库测试](../../output/effects51-20261201/final-e7d670cd/library.log.gz) · [运行器测试](../../output/effects51-20261201/final-e7d670cd/runner.log) · [格式检查](../../output/effects51-20261201/final-e7d670cd/fmt.log)

不透明写回调及外部 I/O 的拒绝已有阻挡测试。正向场景没有独立观测纯设备读取、远端 RAM 写包实际交付，或函数出口以外的循环折叠。这些边界的验收依据为现有单测与实现核对。

## 120 秒拒绝统计

四个 clause 使用同一份最新 RV64D IR、全符号 TOML、Z3 `d6c9b4fbb`、`-T 32`。每个基线和候选成对在 4090 同时运行。有程序限时 120 秒和调度外限 150 秒。八个进程均因程序限时退出，缓存为 `partial`，执行错误路径数为零。不同运行在到限前到达的子路径数可不同，表内保留原始计数。 [实际命令](../../output/effects51-20261201/clauses/batch.json) · [IR 来源](result-ir-regen27.md)

| Clause | `[SPECULATION_REJECT_STATS]`（基线 → 候选） |
| --- | --- |
| RIVVTYPE | `UnknownFiniteDomain` 12 → 12，`RetryOperand` 336 → 336，`ProgramStopped` 4 → 4 |
| CSRImm | `UnknownFiniteDomain` 13,310 → 10,842，`UnknownDeferredMode` 16,064 → 14,302，`StateEffect` 923 → 842，`ProgramStopped` 5,110 → 5,107 |
| VSXSEGTYPE | `UnknownFiniteDomain` 32 → 32，`RetryOperand` 93 → 105，`IncompatibleState` 0 → 2，`ProgramStopped` 55 → 61 |
| AMO | `ProgramStopped` 118 → 119 |

[逐项统计及日志](../../output/effects51-20261201/clauses/) · [调度结果](../../output/effects51-20261201/clauses/scheduler-first-results.jsonl)

CSRImm 已采集的 `StateEffect` 详细条目来自 `get_16_random_bits` 内的 `undefined_bitvector`。这项原语需要产生新的未定义值，仍使用现有准入判据。表内 CSRImm 的下降是同一时窗观测，场景里的分支公告回归单独验证。 [CSRImm 统计明细](../../output/effects51-20261201/clauses/CSRImm/runs-summary.json)

## 冻结 SD／LOAD 的 600 秒对照

两侧在 4090 同时启动，最大启动时间差为 0.28 毫秒。沿用正式验收冻结的 SD（`STORE / 0x0020b023`）和 LOAD（`LOAD / 0x0000b103`）的 IR 与 TOML。每个进程使用 `-T 32`，程序限时 600 秒，调度外限 650 秒。基线 `d77c384c` 对照候选的 Rust 实现 `e5cc34c2`。合并提交只变化场景、运行器和测试文档，因此使用同一候选二进制。 [命令与输入](../../output/effects51-20261201/frozen/task.json) · [正式验收的冻结输入](result-formal-2h35.md) · [逐阶段数据](../../output/effects51-20261201/frozen/final/compact-comparison.json)

| 事件 | SD 基线 → 候选 | LOAD 基线 → 候选 |
| --- | ---: | ---: |
| 进入 `n=2` | 173.15 → 175.89 秒 | 172.78 → 175.18 秒 |
| 进入 `n=4` | 270.53 → 327.37 秒 | 312.37 → 326.12 秒 |
| `n=4` 首个回边 | 315.44 → 356.93 秒 | 353.68 → 356.23 秒 |
| 记录到的 PMP 折叠次数 | 2,047 → 2,047 | 2,047 → 2,047 |
| 原生求解查询 | 9 → 9 | 9 → 9 |

四个进程均在约 604 秒因程序限时退出，产出 `partial` 缓存，执行错误路径数均为零。窗口内到达的阶段相同，SD 候选到部分阶段较慢，因此这次对照未通过“不变慢”的时间验收。节点同时执行同一批次的短档统计，共享负载可能影响墙钟。 [压缩日志](../../output/effects51-20261201/frozen/final/probe-evidence.tar.gz) · [调度结果](../../output/effects51-20261201/frozen/final/scheduler.jsonl)


同节点单独复测时，基线与候选均推进到 `n=8` 首次回边。SD 为 432.13 → 416.02 秒，LOAD 为 426.26 → 444.88 秒。四个进程仍各查询 9 次，都在约 610 秒正常到限，执行错误路径数为零。SD 首轮的阶段延迟未在复测中重现，LOAD 在复测中有 18.62 秒延迟。两侧 600 秒末达到同一阶段，严格的逐阶段墙钟“不变慢”仍未签收。这两次对照均使用变基前的同一基点，变基后按简报重跑矩阵及库测试。 [复测对照](../../output/effects51-20261201/frozen/isolated/comparison.json) · [复测压缩日志](../../output/effects51-20261201/frozen/isolated/probe-evidence.tar.gz)
