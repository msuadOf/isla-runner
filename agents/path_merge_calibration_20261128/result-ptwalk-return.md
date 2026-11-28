# `pt_walk` 递归返回阶段定位与修复

**冻结 SD 的慢点在布尔有限域证明。逐条化简带守卫的断言时，Z3 重走了相同的 PTE、PMP 子图。把残余断言放进同一个合取再化简后，候选首片写侧 PMP 于 79.01 秒结束，同轮旧快版为 79.04 秒。最后一笔 PTE 到返回降为 16.21 秒，旧快版为 13.70 秒。** SD 的 `n=2` 第二段返回为 76.52 秒，基线到限前超过 316 秒。`n=1`、`n=2` 均到达单片 `@298`，`n=4` 首段完成 3 笔 PTE，整组汇合在 1200 秒程序限时内未到达。LOAD 首段用时 114.49 秒。

## 实验配置

隔离工作树 `.worktree/isla-ptwalk-return-20261129`，私有分支 `perf/ptwalk-return-20261129` 从 `06ca0d47` 建立。对照用 `f5e11553`，冻结 SD 指令为 `0x0020b023`，冻结 LOAD 指令为 `0x0000b103`。沿用冻结 RV64D IR、两份场景 TOML、Rust 1.93.1、Z3 `d6c9b4fbb`。IR 的已有来源记录为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [冻结输入来源](result-recursion-guarded-keep.md)

诊断短档两版在 `public-4090server` 同时运行，均为 `-T 32`，程序限时 240 秒，调度外限 270 秒。为保证重叠，两版进程放在同一个调度项内，由同一包装程序启动并在写侧 PMP 返回后分别停止。两个探针沿用上一轮站点和适配脚本。采样用节点已有的 `perf record -e cpu-clock:u -F 49 --call-graph dwarf,8192 --clockid mono`，以最后 PTE 的 RAM 读取和最外层 `pt_walk` 返回的单调时间戳裁切相应线程的样本。 [调度参数](../../.worktree/isla-ptwalk-return-20261129/artifacts/queue-diagnostics.json) · [探针补丁生成器](../../.worktree/isla-ptwalk-return-20261129/artifacts/profile_probe.py)

## 修复方案

短档窗口的样本指向 `try_concretize_bool_exp → check_sat_with_strategy → finite_domain_predicate → combined_values → Rewrites::narrow`。延后区域的布尔查询只使用不可满足结论。有限域组合先算出目标值，此后仍为目标已为假的组合重算路径断言、活动守卫和派生绑定。候选先检查组合的目标值，只有目标可能为真时才做原有可行性检查。找到一个仍可能成立的组合即保留未证明结果。仅在完整遍历排除了所有可能为真的组合时交付不可满足结论。该路径只读取既有完整候选缓存，避免把筛过的结果写入供数值投影使用的缓存。保留原有分支证明、认证和回滚约定。

红测从延后区域的布尔证明入口构造依赖共同输入的两个算术端点，要求结果仍为不可满足且路径断言改写次数为零。另检查可能取真时保持未证明，并核对同一条件的数值投影入口仍能得到完整结果。

## 定位数据

| 冻结 SD 短档 | 旧版 `f5e11553` | 当前基线 `06ca0d47` |
| --- | ---: | ---: |
| 首段入口 | 8.92 秒 | 12.75 秒 |
| 最后一笔 PTE → 最外层返回 | 43.43→57.87 秒 | 69.78→184.06 秒 |
| 写侧 PMP 结束 | 79.26 秒 | 202.48 秒 |
| 窗口 CPU 样本 | 697 | 5,595 |
| 命中 `finite_domain_predicate` | 459 | 3,974 |
| 命中 `Rewrites::narrow` | 387 | 3,806 |
| 活跃线程完成 SMT check | 0 | 0 |

`Rewrites::narrow` 的采样调用点在联合有限域组合中遍历断言的循环。当前基线的 3,806 个栈样本全部落在该调用点，其中大头在 `Ast::simplify_native`。另外有 1,126 个样本命中原始定义投影 `project_finite_definition_with_dependencies`，计数可与其他函数重叠。短档最高的守卫 DAG 反而从 13,246 变为 12,861 个节点。可见瓶颈是比较后重复代入并化简断言。 [旧版 CPU](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-short/fast/cpu.txt) · [基线 CPU](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-short/current/cpu.txt) · [分层计数](../../.worktree/isla-ptwalk-return-20261129/artifacts/profile-layers-baseline.txt)

两版依次有五层返回。旧版每层有 10／16／16／13／23 次汇合，当前基线为 16／28／28／25／50。参与值合并的槽位数合计 307／1,227，最大单槽节点数 18／24，带守卫分支节点数最大 2／5，累计可见的最大构造子载荷数均为 6。登记义务 30／33 条，出口认证调用为零。前缀扫描累计约 105,691／110,830 个事件，用时 2.13／2.43 秒。 [槽位、守卫与义务逐层记录](../../.worktree/isla-ptwalk-return-20261129/artifacts/profile-layers-baseline.txt)

首个过滤候选通过了红绿测试和 1,260 格一致性回归，但 SD 短档复验仍用 118.09 秒完成返回窗口，写侧 PMP 在 211.13 秒结束。同轮旧版分别为 16.32／86.89 秒。下一轮根据断言类型和替换后的 AST 追踪定位剩余化简。 [候选站点](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-short/final/summary-local.json) · [旧版站点](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-short/fast/summary-local.json) · [矩阵](../../.worktree/isla-ptwalk-return-20261129/artifacts/matrix-first-comparison.json)

短档和基线长档的被测进程已按观测或程序时限退出。最初的 perf 后处理因内联符号解析触及包装程序的 35 秒后处理限时，调度任务退出 1。保留了完整采样原始文件，随后用 `perf script --no-inline` 单独解码，计时和采样数据有效。 [调度退出](../../.worktree/isla-ptwalk-return-20261129/artifacts/diagnostics-scheduler.jsonl)

补充探针在冻结 SD 上观察到，慢调用集中在缓冲的带守卫析取断言，典型形式为 `¬g₁ ∨ (¬g₂ ∨ … ∨ 读值等式)`。同层不同断言反复引用 PTE 及 PMP 守卫。首个方案减少了部分候选，但余下的各断言仍单独触发 Z3，Z3 每次都对共享子图重新走一遍。 [补充断言探针](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-detail/narrow-analysis.json)

第二个方案在延后布尔不可满足证明中沿用现有的代入和已知布尔值折叠。将尚待化简的残余先组成同一份合取，再交给 Z3 一次化简，让原生改写共享相同子图。原始定义投影可补入同一候选赋值下的等价事实。整份合取必须被证明为假才能排除候选。普通数值投影仍逐条处理认证信息。

### 段间增长

`06ca0d47` 的 SD 长档也在 4090 上用 `-T 32` 运行，程序／调度预算为 1200／1260 秒。`n=2` 第一段最后一笔 PTE 在 357.29 秒，141.13 秒后返回。回边之后第二段在 584.11 秒进入，880.85 秒完成最后一笔 PTE，至 1197.23 秒仍在返回阶段，已观测下界为 316.38 秒。该段写侧 PMP 到限仍未开始。 [长档分段](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-long/current/summary-local.json)

同取两段的前三层返回，耗时从 60.61 秒增至 197.74 秒。汇合和改值槽位都为 72 次和 400 个，最大守卫 DAG 从 12,864 增至 28,217 个节点。义务各 23 条，认证各零次。前三层前缀扫描由 35,063 增至 35,899 个事件，约占 1.89／3.57 秒。线程 CPU 样本分别为 2,969／9,683，命中 `Rewrites::narrow` 的样本为 1,254／5,387。跨段增长主要落在携带更多前态守卫的断言化简上。 [第一段 CPU](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-long/current/cpu-2-1.txt) · [第二段 CPU](../../.worktree/isla-ptwalk-return-20261129/artifacts/diag-long/current/cpu-2-2.txt) · [分层记录](../../.worktree/isla-ptwalk-return-20261129/artifacts/profile-layers-baseline.txt)

## 候选短档

候选和旧版同一次在 4090 上以 `-T 32` 运行，程序／调度预算为 240／270 秒。沿用站点探针，关闭 perf 采样。读到首片写侧 PMP 返回后分别向被测进程发 TERM，进程日志明确记录 `SIGTERM`，调度器确认进程退出。

| 版本 | 段入口 | PTE 笔数 | 末笔 PTE → 返回 | 写侧 PMP 结束 | 段入口 → PMP 结束 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 旧快版 `f5e11553` | 9.93 秒 | 5 | 45.36→59.07 秒 | 79.04 秒 | 69.11 秒 |
| 批量化简候选 | 12.39 秒 | 5 | 49.83→66.05 秒 | 79.01 秒 | 66.63 秒 |

候选实际使用了原有的路径约束、回滚和候选可行性判别。定向测试先以单条断言投影计数 8 次复现纯假组合的浪费，再以 2 次复现可能取真的组合中仍逐条化简。修复后两项计数均为 0，可能取真的组合仍保留为未证明。 [红测一](../../.worktree/isla-ptwalk-return-20261129/artifacts/red.log) · [红测二](../../.worktree/isla-ptwalk-return-20261129/artifacts/red-batch.log) · [绿测](../../.worktree/isla-ptwalk-return-20261129/artifacts/green-batch.log) · [候选站点](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-batch-short/batch/summary.json) · [旧版站点](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-batch-short/fast/summary.json)

## SD 长档

候选在 4090 上用 `-T 32` 运行，程序／调度限时 1200／1260 秒。以下时刻从首条探针起算。

| 分片与段 | 段入口 `@72` | 最后一笔 PTE | `pt_walk` 返回耗时 | 写侧 PMP 起止／耗时 | 段入口 → PMP 结束 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `n=1` 首段 | 12.24 | 50.44 | 15.95 秒 | 70.01–79.85／9.84 秒 | 67.61 秒 |
| `n=2` 首段 | 137.27 | 216.77 | 29.39 秒 | 254.94–266.79／11.85 秒 | 129.52 秒 |
| `n=2` 第二段 | 378.35 | 550.32 | 76.52 秒 | 647.41–684.47／37.06 秒 | 306.11 秒 |

`n=1` 在 137.26 秒到达单片 `@298`。在 `n=2` 首段，RAM 实际写入发生在 376.75 秒，成功臂 `@231` 的内存版本为 111180。378.35 秒跨 `@292 → @72`，第二段入口和首笔 PTE 都使用版本 111180。第二段在 1026.15 秒写入，1029.37 秒到达单片 `@298` 并启动 `n=4`。第二段的页表返回耗时为基线已观测下界的四分之一以内。第二段写侧 PMP 本身仍为首段的 3.13 倍，且当前耗时还集中在写侧 PMP 完成后的 `clint_store`，该段在 764.26 秒进入此函数。 [分段、PMP 与 RAM](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-batch-sd/batch/summary-local.json)

程序在约 1202.92 秒按限时退出。`n=4` 首段从 1029.38 秒开始，到限前完成 3 笔 PTE，末笔已记录的读取在 1164.40 秒。该片写侧 PMP、`n=8` 与整组 `@298` 交付未观测到。短档、SD 长档和 LOAD 的调度任务均已确认收尾，执行错误及 OOM 均为零。包装程序退出 0 表示确认了预期停机，SD 求解器本身以 124 到限。 [逐项终态](../../.worktree/isla-ptwalk-return-20261129/artifacts/verification-scheduler.jsonl) · [调度退出](../../.worktree/isla-ptwalk-return-20261129/artifacts/verification-ended.json)

## LOAD 复验

候选在 4090 上用 `-T 32` 运行冻结 LOAD，程序／调度限时 600／630 秒。首片在 11.63 秒进入 `@115`，完成 5 笔 PTE，最后一笔到 `pt_walk` 返回用时 15.78 秒。读侧 PMP 在 66.81–76.22 秒执行。126.13 秒抵达单片 `@277`，首段用时 114.49 秒，较同一冻结场景的上一轮 `c3306a2b` 的 210.81 秒缩短 46%。取到首段数据后约 129.21 秒发 TERM 收尾。 [LOAD 站点](../../.worktree/isla-ptwalk-return-20261129/artifacts/verify-batch-load/batch/summary.json) · [冻结历史](result-recursion-guarded-keep.md#load)

## 实现与回归

- 延后区域的布尔证明从 [`smt.rs:4074`](../../.worktree/isla-ptwalk-return-20261129/isla-lib/src/smt.rs#L4074) 调用 [`finite_domain_predicate_impossible`](../../.worktree/isla-ptwalk-return-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L746)。普通数值投影沿用完整候选和认证；布尔反证先略过目标已为假的候选，遇到仍可能成立的组合就结束。筛过的结果不进入完整投影缓存。
- [`arithmetic.rs:930`](../../.worktree/isla-ptwalk-return-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L930) 复用已有的子图代入，把仍需化简的事实连同原始定义投影归入同一合取。已知真假可直接处理。Z3 在一次改写中共享相同子图。显式受限的原生改写继续走逐条入口。
- [`arithmetic_tests.rs:81`](../../.worktree/isla-ptwalk-return-20261129/isla-lib/src/smt/finite_domain/arithmetic_tests.rs#L81) 核对两类候选的断言改写次数、可取真的结果、守卫排除和回滚后恢复。两次定向红测和最终绿测均在本机运行。
- 上层执行 `make -C isla test-path-merge`，Sail 0.20.1 `446fb477`、官方 Z3 `d6c9b4fbb`。两版共 105 场景、1,260 格，状态、错误、形状逐格一致。计 1,240 PASS、8 XFAIL、12 TODO，两个 Make 进程均退出 0。 [逐格差异](../../.worktree/isla-ptwalk-return-20261129/artifacts/matrix-batch-comparison.json) · [基线调度](../../.worktree/isla-ptwalk-return-20261129/artifacts/matrix-base-scheduler.jsonl) · [候选调度](../../.worktree/isla-ptwalk-return-20261129/artifacts/regression-batch-scheduler.jsonl)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过 1,548 项库单测、54 项集成测试和 3 项文档测试，27 项忽略、1 项跳过。`python3 -m unittest discover -s test/path-merge` 通过 22 项。`cargo fmt`、`cargo fmt --check`、`git diff --check` 均通过。 [Rust](../../.worktree/isla-ptwalk-return-20261129/artifacts/lib-batch.log) · [Python](../../.worktree/isla-ptwalk-return-20261129/artifacts/python-batch.log)

私有分支 `perf/ptwalk-return-20261129` 提交 `63df97b2 优化延后布尔证明中的共享守卫化简`。冻结性能实验用同一生产改动加临时站点探针。配对诊断约消耗每进程一核，短档复验与长档包装任务各预约 8 核，isarch 的 `-T 32` 不变。共享节点上的单次计时随负载变化。
