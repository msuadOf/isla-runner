# S1 STORE 固定根化简诊断

## 结论

- 修复后的 SD 根在 600 秒详细档调用原生化简 **67,859 次、356.535 秒**，原生可满足性检查为 0 次。解释器中首次读取待化简的常量绑定和未命中缓存的结构布尔判定合计 221.030 秒，按调用点与阶段拆分后的前五项占 97.68%。[调用汇总](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/profile-summary.json)
- 相同输入指纹的后续调用有 **29,573 次，占 43.58%**，耗时 **74.137 秒，占 20.79%**。即使这些已观测的后续调用全部消失，原生化简时间也只从 356.535 秒降到约 282.398 秒，理想比值约 1.26 倍。重点 CLINT 区间的重复耗时比例更低。 [全窗重复分布](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/profile-summary.json) · [末段重复分布](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/intervals.json)
- `clint_store@18 / finish_arrivals` 是末段最后一次登记的汇合位置。该站点两次汇合合计约 **1.565 毫秒**。随后实际执行栈顶在 `clint_store@454`，540–600 秒间发生 **3,047 次、38.789 秒**的指令内原生化简，逐窗快照没有在途汇合。 [汇合子阶段](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/simplify-joins.json) · [CLINT 末段](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L54363)
- 修复后的两档均通过了此前触发 `$27` 拒绝的写循环出口折叠，保留一个累计出口与一个继续前沿。轻量档第二次写值提前 31.42 秒，仍在 `clint_store@454` 耗尽 600 秒根预算。三个同窗样本都没有根出口时间。 [修复前折叠](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49055) · [修复后折叠](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L50445) · [详细档终点](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L55097)

## 测量口径

探针提交 `b0a4405b` 位于本地 `probe/s1-diag-20261128`，包含生产修复 `438662e3`。沿用冻结 IR、TOML、Z3 运行库、`-T 64` 和 task 273 的真实前缀。固定根为 `execute@881 → vmem_write@22 → vmem_write_addr@106`。调度器继续预约 16 核并选择 4090 节点。详细档进场 371.57 秒，根时钟 600.44 秒。调度器记录程序按限时退出，只有一条未完成路径。 [探针提交](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/probe-commit.txt) · [输入哈希](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/provenance.sha256) · [进场日志](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L22863) · [调度任务](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/task.json) · [详细档退出](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/scheduler/results.jsonl)

原生耗时直接围住 `Z3_simplify`／`Z3_simplify_ex`。调用点沿公共化简入口透传到发起化简的 Rust 行号，执行阶段按当时的指令、分支可行性、循环折叠、到达汇合或其他归类。每次调用记录输入可达 DAG 的唯一节点数，节点观察未持有新的 Z3 引用。全量遍历耗时 167.955 秒，单独分账。统计含一次在截止附近返回的 0.101 毫秒调用。 [原生入口](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt.rs#L1465) · [计时与输入观察](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/simplify_profile.rs#L196) · [DAG 遍历](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/query.rs#L420) · [逐调用 TSV](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/simplify-calls.tsv)

## 调用点与表达式规模

旧诊断的 320.386 秒是写循环前两个回边区间的累计分账，当时没有记录 Rust 调用点。修复后的详细档在第二次 `mem_write_value` 之前记录了 58,144 次、272.577 秒原生化简，前五项排名与整个 600 秒档相同。下表给出两个口径的实测分布。 [旧区间分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/round-costs.tsv) · [第二次写值](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L50458) · [分区间汇总](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/intervals.json)

| Rust 调用点 | 执行阶段 | 600 秒调用数 | 600 秒累计秒 | DAG 节点中位 / P90 / 最大 | 第二次写值前次数 / 秒 | 源码 |
| --- | --- | ---: | ---: | --- | --- | --- |
| `ConstBinding::ast` | 解释器指令 | 26,431 | 114.755 | 1,072 / 21,879 / 36,211 | 23,244 / 99.110 | [首次读绑定](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/const_binding.rs#L68) |
| `Ast::structural_bool_uncached` | 解释器指令 | 14,502 | 106.275 | 19,600 / 23,945 / 34,858 | 11,839 / 63.137 | [结构布尔化简](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/no_smt.rs#L243) |
| `ConstBinding::ast` | 到达汇合 | 9,336 | 54.827 | 19,897 / 20,395 / 33,169 | 8,248 / 47.140 | [首次读绑定](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/const_binding.rs#L68) |
| `Ast::structural_bool_uncached` | 分支可行性 | 5,574 | 36.552 | 19,906 / 20,387 / 34,847 | 5,031 / 31.803 | [结构布尔化简](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/no_smt.rs#L243) |
| `ConstBinding::ast` | 循环折叠 | 3,223 | 35.869 | 23,251 / 32,295 / 34,734 | 2,847 / 30.119 | [首次读绑定](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/const_binding.rs#L68) |

全窗输入 DAG 中位数 17,993，P90 22,141，最大 36,211。所有执行阶段共有 38,286 个不同输入指纹。重复键由 Z3 上下文编号、参数、输入原生哈希、DAG 遍历指纹和节点数构成，进一步要求相同 AST ID 时有 10,075 次后续调用。最常见的键出现 1,282 次，总耗时仅 0.407 秒。重复耗时最高的键出现 512 次，总耗时 4.696 秒。指纹复现是观测统计，化简的引用计数语义仍约束结果能否复用。 [频次与耗时排名](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/profile-summary.json) · [引用语义](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/rewrite.rs#L340)

## 到达汇合与 CLINT 末段

子步骤按活动阶段互斥计时。表中的次数是阶段入口次数。分组覆盖 `JoinPlan::prepare`，守卫计纯计划、发布和片段投影中的显式守卫构造，结果构造覆盖计划发布及交付，化简和输入观察从外层扣除。各站点的原生子步骤时间含进入和离开计时器的开销，和直接围住 FFI 的总秒数有少量差异。 [分组与构造入口](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/executor/region_engine.rs#L396) · [守卫构造](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/executor/region_engine/join_groups.rs#L39) · [互斥计时](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/simplify_profile.rs#L138) · [逐站点分账](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/simplify-joins.json)

| 子步骤 | 全部汇合次数 / 秒 | `clint_store@18` 次数 / 毫秒 |
| --- | --- | --- |
| 分组试探 | 11,550 / 7.939940 | 2 / 0.505756 |
| 守卫构造 | 12 / 0.000204 | 0 / 0.000000 |
| 结果构造 | 11,550 / 4.270856 | 2 / 0.225974 |
| 原生化简计时段 | 9,336 / 54.837663 | 2 / 0.548366 |
| DAG 输入观察 | 9,336 / 27.203361 | 2 / 0.266603 |
| 其余汇合准备 | 11,550 / 0.245373 | 2 / 0.018307 |

详细档最后一次更新根的合并位置在入根约 534.28 秒。540–600 秒的七条现场采样一直指向 `clint_store@454`，源于 Sail 写 `mip[MSI] = [data[0]]`。区间内全部 3,047 次原生化简归入解释器，其中 `structural_bool_uncached` 1,779 次、32.747 秒，`finite_bits` 1,254 次、6.039 秒。两者反复进入原生化简处理较大的表达式，单次调用远短于整段停滞。该段输入节点中位数 23,325，P90 34,831，重复耗时 2.408 秒；`structural_bool_uncached` 的输入指纹在这段没有重复。 [合并位置与步数](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L55082) · [最后活跃指令及采样](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L55094) · [末段汇总](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/intervals.json) · [修复前同一指令](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L52795) · [Sail 来源](../../sail-riscv/model/sys/platform.sail#L147) · [有限域位向量读取](../../.worktree/isla-s1-simplify-20261128/isla-lib/src/smt/finite_domain.rs#L383)

## 修复前后

详细档的逐次 DAG 观察占用约 168 秒。为核对执行进度，使用相同二进制、相同冻结输入和同样的调度预约，在详细档退出后关闭 DAG 统计，再运行轻量 600 秒档。三个窗口的根入口调用链、`zwidth`、`n`、`bytes` 与循环索引形状一致。 [轻量档参数](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/command.json) · [逐窗根对照](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/root-comparison.json)

| 同窗记录 | 修复前 | 修复后详细档 | 修复后轻量档 |
| --- | ---: | ---: | ---: |
| 进场前缀墙钟秒 | 344.71 | 371.57 | 380.60 |
| 根内截止含清理秒 | 600.48 | 600.44 | 600.46 |
| `$27` 导致的 `IncompatibleState` | 1 | 0 | 0 |
| 成功折叠的循环出口对数 | 505 | 506 | 506 |
| 出现原冲突的写循环折叠之后，出口加继续前沿 | 3 | 2 | 2 |
| 第二次 `mem_write_value` 根内秒 | 386.15 | 463.61 | 354.72 |
| 最后一次根位置更新的根内约数秒 | 434.27 | 534.28 | 404.27 |
| 根退出交付 | 超时未交付 | 超时未交付 | 超时未交付 |

轻量档约早 30 秒到达相同的 CLINT 停滞位置，末段仍停在 369,608 步，原生可满足性检查为 0。相同路径前缀和下一次写值的时间支持中间进度改善，窗口内没有可用于比较的成功出口。 [轻量档折叠](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/raw.log#L49057) · [第二次写值](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/raw.log#L49068) · [末次位置](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/raw.log#L55131) · [根内终点](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/raw.log#L55145)

## 复核

release 构建启用 `smt-thread-interrupt`。`cargo fmt --check`、提交差异检查与汇总器单元测试通过。两项调度任务均到终态并取回完整日志，进程已退出。两个窗口各保留 60 条根内十秒快照。 [构建日志](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/build-final.log) · [详细档逐窗表](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/windows.tsv) · [轻量档逐窗表](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/windows.tsv) · [轻量档调度终态](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/timing-600/scheduler/results.jsonl)
