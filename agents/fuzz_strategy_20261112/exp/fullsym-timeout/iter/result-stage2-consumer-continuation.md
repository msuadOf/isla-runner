# 阶段 2 · 纯包装调用后的定长汇合

**定长汇合已实现，功能验证通过，开关缺省关闭。** 在 4090 的两次 T32／600 秒 LOAD 对照中，两侧都完成 33 个根，其中各有 2 个翻译根。开启侧记录了 21 次从 `zeros@0` 到 `pt_walk@363` 的定长汇合。`Val::Guarded` 创建数从 9,779 降到 9,730，消费者区域从 5,817 降到 5,782。本轮未达到设计中的结构消重和提速目标。两侧都未到达 `vmem_read_addr@149` 或 `sail_mem_read@78`。 [关闭侧汇总][off-final] · [开启侧汇总][on-final]

两个普通分叉在两层纯包装后汇成一条，返回值、覆盖和模型事件顺序一致。包装内有寄存器写入时，延续器保留调用边界。四种位宽穿过两次返回后也汇成一条。最终 Rust 整库排除已知失败后通过，Sail I1–I5 共 15 项通过。 [定向验证][green] · [最终整库][rust-final] · [Sail 验证][sail]

## 原停止位置

旧延续器只从 `Copy` 或一元、二元、多元原语的局部目的槽启动，排除 `RETURN`。它随后只扫描本帧中的声明、初始化、赋值和可推演原语，遇到 `Call`、`End` 或控制流边界即结束。它只跟踪原始目的槽，所以变长值转入下一槽后也会失去继续跟踪的机会。已有不同位宽的位向量如果能先合成 `Val::Guarded`，就不会进入旧的 `IncompatibleState` 延续入口。 [旧延续器][old] · [守卫位向量合并][merge-value]

- 冻结 IR 中的 `ones`、`zeros`、`zero_extend` 和 `trunc` 包装把原语结果写进 `RETURN` 后直接 `End`。`bits_of_physaddr` 等则是局部拷贝再返回。`MemoryOpResult_add_meta` 按参数的构造子走前向分支，在各分支中用原载荷和元数据构造返回值。
- 历史 LOAD 中，task 280、278、275 的到达链均为 `vmem_read_addr@149 → checked_mem_read@6 → checked_mem_read@13 → sail_mem_read@78`。日志中的拒绝位于 RAM 读长证明，65 个候选上界里有 36 个越界值，原因均为 `unknown_finite_domain`。在冻结 IR 中该读调用后面紧接结构体构造、`Ok` 构造和返回出口。到达宽度延续的前提是原读调用先生成到达项。 [原始日志第 193495 行附近][old-load] · [历史读长报告](result-read-mem-bytes.md#候选走到了哪里)

## 实现与选择

- 在消费者首次合并前检查各到达项的实际位宽。不同宽度保留原守卫、逻辑臂和求解事务。同一生产指令继续枚举时，把具体宽度到达项交回外层统一推进，复用现有的有限域和互补守卫。四宽度夹具覆盖这条路径。 [消费者接入][consumer] · [延续实现][width]
- 函数摘要须为 `Pure`，并逐条证明只读已初始化参数和局部槽、只写局部槽、每条路径返回已定义值。允许局部构造、已分类的纯原语、纯包装子调用，以及包装体内的前向控制流。带寄存器或内存访问、递归、调用假设、跟踪事件或不透明调用的包装无法通过准入。
- 用现有活跃槽分析追踪变长值传递。遇到 `End` 时沿真实调用栈和目的槽传回，在同一确定后继上首次清空活跃变长槽时，用原 `finish_arrivals` 完成定长合并。跨调用者恢复原调用作用域，提交既有守卫、事件与待证义务。遇到父区域边界、调用者的条件分支或无法证明纯的指令时停止。暂不能跨过 `add_to_TLB` 原始 IR 中紧随 `ones` 的类型断言和后续条件分支。 [延续实现][width]
- 若试跑或合并无法到达已证明的出口，撤销该次延续，使用原出口。开关用 `--width-closed-continuation[=true/false]` 或 `[execution_limits.path_merge]` 下的 `width_closed_continuation`，缺省 `false`。 [CLI 规范][cli]

## 功能验证

| 项目 | 结果 |
| --- | --- |
| 先红后绿 | 旧实现缺少从生产指令 PC 4 到定长出口 PC 7 的合并记录，红测按该断言失败。开启后，`recursive` 和 `flat` 均有预期记录。 [红测][red] · [定向验证][green] |
| 有副作用的包装 | 寄存器写入按原先后顺序保留，PC 4 到 PC 7 的延续未成立。用 `equivalent_paths` 核对返回值与输入覆盖。 [夹具][tests] |
| 四位宽跨返回 | 32、39、48、57 位经两次返回，在调用者 PC 4 合并，两种组织者都只交付一条路径。 [夹具][tests] · [定向验证][green] |
| Rust 整库 | `isla-lib` 1385 通过，24 忽略，仅已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 失败。Isla 主库 302 通过，其他二进制、集成和文档测试通过。首轮漏连 `rv64d.ir` 导致 7 个解码用例报找不到文件，补齐冻结 IR 后重跑主库已全部通过。日志修正后重跑两个包，仅排除上述已知失败，所有执行项通过。 [最终整库][rust-final] · [已知失败][rust] · [IR 复验][rust-ir] |
| Sail I1–I5 常规配置 | B64 的 off、recursive、flat 共 15 项通过。 [Sail 验证][sail] |
| `make solve-MRET` | T32，单路径 30 秒，外限 60 秒，正常完成并产出 2 条用例。 [MRET 日志][mret] |

## LOAD 对照

从 Isla `isarch` 的 `d861e248f5ffd20179312319afe3b20efb02476d` 建立 `perf/stage2-consumer-cont-20261124`。同一 release 二进制、T32、`--timeout 3600s`、B-retry 和冻结 RV64 IR。IR 来自 Sail-RISC-V `2edce019`，VLEN128／ELEN64，旧来源记录 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。本机构建环境为 Rust 1.93.1、Sail 0.20.1（`446fb477`）、官方 Z3 5.4.0（`d6c9b4fbb`）。 [冻结输入来源](result-defaults-on-1124.md#运行口径) · [构建日志][build]

队列钉 `public-4090server`，该节点会话使用 `t2`。两侧程序限时 600 秒、调度外限 630 秒。先关闭，再开启，使用同一份二进制及参数，区别只有 `width_closed_continuation`。 [关闭侧参数][off-args] · [开启侧参数][on-args]

首个关闭侧队列项在派发前因共享 driver 写 SQLite 遇到 `database is locked` 而取消，退出码 130，未分配节点。保存取消记录后，用同一个 scheduler 的独立批次重试，沿用原配置、节点和限时。 [取消记录][retry-cancel] · [守护进程退出日志][retry-cause]

独立批次首轮关闭侧跑完 600 秒，七个翻译根完成一个。首轮开启侧在 156.98 秒触发了本次新增的成功日志错误，退出 134：通用拒绝日志要求 `difference` 字段，成功事件没有该字段。改为直接输出独立的 `width_closed_continuation` 成功事件，并在开启诊断的双层包装夹具中复验。修正后使用同一份新 release 二进制，依次重跑关闭和开启。此时 4090 已由另一独立批次占用，收尾本任务尚未派发的独立重跑，通过恢复后的共享队列等待。共享 driver 后来退出 125，修正后的关闭侧仍未分配节点。随后用独立批次等待 4090 owner 释放。 [第二次调度中止][retry-shared] [首轮关闭][off-r1] · [首轮开启 panic][on-r1] · [修正后构建][build]

### 同一二进制的最终对照

以下计数按程序 600 秒的日志截止偏移统计。合并与拒绝计数取各侧最后一次限时内快照。两个求解进程均由包装器在到限后发送 SIGTERM，包装器耗时关闭侧 601.02 秒、开启侧 601.07 秒，scheduler 确认退出 124，无 panic 或 OOM，两批控制器均退出 0。开启侧产物在本机 I/O 等待后取回，程序限时内的日志完整。 [关闭侧调度][off-sched] · [开启侧调度][on-sched] · [二进制来源][binary]

| 指标 | 关闭 | 开启 |
| --- | ---: | ---: |
| 最外层根启动／汇合／到限仍在途 | 38／33／5 | 38／33／5 |
| `translateAddrWithPBMT@13` 启动／汇合 | 7／2 | 7／2 |
| `vmem_read_addr@149` 启动／汇合 | 0／0 | 0／0 |
| 合并候选尝试／成功 | 53,535／53,530 | 53,535／53,530 |
| 推演拒绝总数／原因分布 | 0／空 | 0／空 |
| `Val::Guarded` 创建 | 9,779 | 9,730（−0.50%） |
| 消费者区域 | 5,817 | 5,782（−0.60%） |
| `zeros@0 → pt_walk@363` 成功日志 | 0 | 21 |
| 峰值 RSS | 8.26 GiB | 8.28 GiB |

已汇合根取结束事件的自身耗时，仍在途根取末次限时内快照。

| 翻译根 task | 关闭，根内耗时 | 开启，根内耗时 |
| --- | ---: | ---: |
| 274 | 553.72 秒，仍在途 | 553.26 秒，仍在途 |
| 275 | 573.00 秒，仍在途 | 572.14 秒，仍在途 |
| 276 | 567.12 秒 | 568.97 秒 |
| 277 | 552.04 秒，仍在途 | 551.98 秒，仍在途 |
| 278 | 572.16 秒，仍在途 | 572.30 秒，仍在途 |
| 279 | 561.17 秒 | 541.34 秒 |
| 280 | 555.24 秒，仍在途 | 557.04 秒，仍在途 |

两根的根内耗时中位数为 564.14 → 555.15 秒（−1.59%），其中一根变慢 1.85 秒，另一根变快 19.83 秒。完整 DAG 两侧均未发布。日志没有 `sail_mem_read@78` 样本，无法判断它前后的汇合是否提前。此次没有验证 `add_to_TLB` 每根的写入次数，也没有执行设计文档另列的 PMP=2 双输入 judge。开关保持缺省关闭，候选未提交。 [关闭侧逐根][off-final] · [开启侧逐根][on-final]

[old]: ../../../../../.worktree/isla-stage2-20261124/isla-lib/src/executor/region_merge/consumer_continuation.rs
[consumer]: ../../../../../.worktree/isla-stage2-20261124/isla-lib/src/executor/region_merge.rs
[width]: ../../../../../.worktree/isla-stage2-20261124/isla-lib/src/executor/region_merge/consumer_continuation/width_closed.rs
[merge-value]: ../../../../../.worktree/isla-stage2-20261124/isla-lib/src/primop_util.rs#L973
[cli]: ../../../../../.worktree/isla-stage2-20261124/specs/isarch-cli.md#L476
[old-load]: ../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/raw.log#L193495
[tests]: ../../../../../.worktree/isla-stage2-20261124/isla-lib/src/executor/tests/region_consumer_tests.rs#L300
[red]: ../../../../../.worktree/isla-stage2-20261124/artifacts/red-join.log
[green]: ../../../../../.worktree/isla-stage2-20261124/artifacts/rust-release-r2.log#L1248
[rust-final]: ../../../../../.worktree/isla-stage2-20261124/artifacts/rust-release-r2.log
[rust]: ../../../../../.worktree/isla-stage2-20261124/artifacts/rust-release.log
[rust-ir]: ../../../../../.worktree/isla-stage2-20261124/artifacts/rust-isla-lib-with-ir.log
[sail]: ../../../../../.worktree/isla-stage2-20261124/artifacts/sail-r2/scenarios.md
[mret]: ../../../../../.worktree/isla-stage2-20261124/output/log/MRET.log
[build]: ../../../../../.worktree/isla-stage2-20261124/artifacts/build-release-r2.log
[off-args]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off-r2/argv.json
[on-args]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/on-r2/argv.json
[retry-cancel]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off/shared-cancelled.json
[retry-cause]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off/shared-daemon-exit.log
[off-r1]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off/log-summary.json
[on-r1]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/on/raw.log#L121412
[retry-shared]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off-r2/shared-failed.json
[off-final]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off-r2/log-summary.json
[on-final]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/on-r2/log-summary.json
[off-sched]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/off-r2/scheduler-result.json
[on-sched]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/on-r2/scheduler-result.json
[binary]: ../../../../../.worktree/isla-stage2-20261124/artifacts/load/binary-r2.sha256

## 合并 isarch 后

**兼容性复验通过。** `perf/stage2-consumer-cont-20261124` 从 `d861e248` 快进到 `isarch@2437d715792d53ce2a65ca0acffcaaa6a9d68527`。阶段 2 的工作树改动原样恢复，Git 自动合并无冲突。索引无暂存内容，阶段 2 源码和本轮夹具改动均未提交。

`width_closed_continuation`、`incremental_choice_dag` 和 `coi_query_slicing` 缺省关闭。符号标量入口、P-F 和 `finite_domain_ground_eval` 缺省开启。`ImpureMemoryRead` 保留执行读原语前的准入检查和 `StateIncompatible` 归类，全量拒绝原因的六类归类测试通过。

| 验证 | 结果 |
| --- | --- |
| 阶段 2 红测 | 用同一测试二进制和测试专用环境变量关闭阶段 2。纯包装夹具在 PC 4 到 PC 7 的汇合记录断言按预期失败，退出 101。 [红测](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/width-closed-red.log) |
| 阶段 2 绿测与诊断 | 7 项定向测试通过。补充用例在同一诊断进程先跑有状态回调夹具，再跑纯包装夹具。日志有 2 条 `ImpureMemoryRead` 的 `merge_root_end` 拒绝事件和 2 条 `width_closed_continuation` 成功事件。 [定向结果](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/width-closed-green.log) · [同进程日志](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/width-closed-diagnostics.log) |
| Rust 整库 | `cargo test --release -j 8 -p isla-lib -p isla --no-fail-fast -- --test-threads=6 --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。`isla-lib` 1397 项通过、25 项忽略、1 项按要求过滤。`isla` 主库 302 项通过，其余二进制、集成测试和文档测试通过。 [整库日志](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/rust-release.log) |
| Sail I1–I6 | Sail 0.20.1，B64 的 off、recursive、flat 共 18 项通过。I6 路径数为 2／1／1，两种合并模式各记录 3 次根出口实际切片，每次保留 1 条、切掉 1 条断言。 [Sail 结果](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/sail/scenarios.md) · [I6 递归](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/sail/I6-coi-independent-assertion/B64/recursive.log) · [I6 平铺](../../../../../.worktree/isla-stage2-20261124/artifacts/merge-isarch/sail/I6-coi-independent-assertion/B64/flat.log) |
| 格式 | `cargo fmt --all`、`cargo fmt --all -- --check` 与 `git diff --check` 通过。 |

Rust 使用 1.93.1、官方 Z3 5.4.0 和工作树已有的冻结 `rv64d.ir` 链接。本轮复验限于功能，LOAD 数据仍对应上面的合并前版本。
