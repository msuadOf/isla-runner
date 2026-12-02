# 完备化第二批前五个提交的合入复验

## 结论

五个提交已按原顺序移植至 `perf/part1-merge39-20261201`，基点 `7c61e199`，分支头 `3526bcbe`。交付时 `isarch` 可以快进到该分支，交由 Claude 用 `--no-ff` 合入。逐输入寄存器写次数、顺序和值只在显式 `ordered_events=true` 时按新逻辑记录。

基线与候选各通过 1,332 个矩阵格。仅字符串末次使用场景的 8 格如预期从两组合为一组。库测试通过。冻结 SD 和 LOAD 在各自的 600 秒窗口内达到同一阶段，未观察到持续推进退化。

## 移植与代码核对

| 原提交 | 交付提交 | 行为及入口 |
| --- | --- | --- |
| `0fc068fa` | `42b1e10a` | 字符串末次使用后认证顶层续行，在保留逐输入旧值的同时合并结果。`isla-lib/src/executor/region_merge/top_level_continuation.rs:193` |
| `c8d89421` | `7a49d6c6` | 在父区域保留嵌套跳转已求值的操作数和完整守卫，供具体化重试。`isla-lib/src/executor/region_merge.rs:3139` |
| `3e0efd70` | `d6557103` | 用本次调用的只读布尔实参证明准入拒绝点不可达，依赖实参的拒绝不进入通用负缓存。`isla-lib/src/executor/region_merge.rs:1133`、`isla-lib/src/ir/regions/constants.rs:44` |
| `62365ee8` | `e890051d` | 显式有序模式按原顺序记录写事件，能逐项对齐的直线两臂在出口逐项合并写值。`isla-lib/src/executor/region_merge.rs:510`、`isla-lib/src/executor/region_engine.rs:657`、`:1205` |
| `fe868e61` | `3526bcbe` | 按无环区域的 PC 拓扑次序推进就绪片段，在同一指令位置合并可合并的成员。`isla-lib/src/executor/region_merge.rs:1766` |

五个提交的 `git range-diff` 均为 `=`。工作树为 `.worktree/isla-part1-merge39-20261201`，基线矩阵在单独的 `7c61e199` detached 工作树运行。 [提交差异](../../output/part1-merge39-20261201/range-diff.txt)

`ExecutionLimits` 的 `ordered_events` 缺省为 `false`，配置有显式值时才覆盖（`isla-lib/src/executor/execution_limits.rs:172`、`:342`）。区域入口只在开启时创建 `ordered_writes`（`isla-lib/src/executor/region_merge.rs:1664`），缺省沿用按寄存器最终值发布。保留顺序的事件守卫也由这个路径的有序标志触发（`isla-lib/src/smt/transaction.rs:725`、`isla-lib/src/smt.rs:843`）。定向测试核对同一寄存器写两次的两个值、严格与缺省模式的分组、寄存器写与 RAM 写读的顺序（`region_global_state_tests.rs:1105`、`region_any_depth_tests.rs:420`、`region_poison_slots_tests.rs:222`）。 [库测试日志](../../output/part1-merge39-20261201/full-lib.log)

## 回归

两侧各自从工作树上层运行 `make -C isla test-path-merge`。矩阵涵盖 111 个场景、default 和 long、B64 和 B129、off／recursive／flat。首轮基线有 25 格受 30 秒外限影响，其中 `control-and-data`、`decided-merge-condition` 的 Sail 编译各影响 12 格，`four-level-middle-incompatible` 的 property 超时影响 1 格。候选有 7 格受 property 外限影响，其中 `four-level-middle-incompatible` 1 格，`fixed-loop-body-merge` 和 `top-level-dead-string-split` 各有 1 格 off 超时及 2 格失去 off 对照。用相同命令和外限通过 `PATH_MERGE_FILTER` 重跑这些场景。逐格汇总只用复验结果补齐受超时影响的格，保留两份首轮结果。 [基线首轮](../../output/part1-merge39-20261201/matrix-baseline/results/results.json) · [候选首轮](../../output/part1-merge39-20261201/matrix-candidate/results/results.json) · [基线复验](../../output/part1-merge39-20261201/matrix-baseline/retry-results/results.json) · [候选复验一](../../output/part1-merge39-20261201/matrix-candidate/retry-results/results.json) · [候选复验二](../../output/part1-merge39-20261201/matrix-candidate/retry-results-extra/results.json)

1,312 格的状态、路径数、形状判据和诊断计数逐格一致。其余 20 格都通过。每行的 4 格涵盖 B64、B129 和两种合并策略。调用计数、正反顺序的形状与逐输入结果均通过各场景的判据。 [逐格比较](../../output/part1-merge39-20261201/matrix-comparison.json)

| 场景 | 配置与格数 | 原生查询数 | 差异说明 |
| --- | --- | ---: | --- |
| `fewest-paths-equivalent-fragments` | default 4 | 22 → 20 | 两次 `encode_label` 后，字符串已失活，从 2 组合为 1 组。区域尝试 5 → 6，包含顶层续行的额外合并尝试。 |
| `fewest-paths-equivalent-fragments` | long 4 | 5 → 2 | 同样从 2 组合为 1 组。两个标签各执行一次尾段，出口共用，区域尝试 9 → 6。两套配置关闭合并均为 4 条路径。 |
| `four-level-middle-incompatible` | default 4 | 27 → 29 | 续行推进后 `prop@23` 的局部槽 `$11` 仍不能合并，执行迹记录了额外的合并拒绝，结果仍为 2 组。 |
| `no-over-merge-distinct-labels` | default 4 | 22 → 25 | 续行推进后 `prop@20` 仍有局部槽 `$9`、`$14` 不兼容，按原输入交付三个标签，结果仍为 3 组。 |
| `two-level-inner-incompatible` | default 4 | 13 → 15 | 续行推进后 `prop@17` 的局部槽 `$9` 仍不能合并，执行迹记录了额外的合并拒绝，结果仍为 2 组。 |

`cargo test --offline --locked -p isla-lib -- --test-threads=4 --skip i128_to_i64` 退出 0。1,602 项单测通过，27 项忽略，3 项按简报过滤。54 项集成测试和 3 项文档测试通过。`cargo fmt --all --check` 和 `git diff --check 7c61e199..HEAD` 通过。 [库测试日志](../../output/part1-merge39-20261201/full-lib.log)

## 冻结 SD／LOAD

同在 `public-4090server` 启动四个 release 进程，启动时刻最大相差 48 毫秒。基线复用正式验收已从干净 `7c61e199` 构建的 release 二进制，候选从 `3526bcbe` 构建。两侧使用 Rust 1.93.1、release 无调试信息和官方 Z3 5.4.0 `d6c9b4fbb`，观察内置诊断。SD 使用冻结 `STORE / 0x0020b023`，LOAD 使用 `LOAD / 0x0000b103`。沿用 bisect36 的对应 IR 与 TOML，每进程 `-T 32 --tastic default --path-merging --path-cache-only --merge-diagnostics detail`，程序限时 600 秒，调度外限 650 秒。 [IR 来源](../../output/merge-recheck17-20261129/frozen-ir-provenance.txt) · [基线构建](../../output/formal-2h35-20261201/build/job.log) · [候选构建](../../output/part1-merge39-20261201/build-candidate.log) · [实际命令与退出](../../output/part1-merge39-20261201/frozen-cohort/evidence/runs.json)

每格顺序为基线／候选。`n` 是当前拆片的段数，片内耗时从进入该片算起。

| 负载 | 进入 `n=4`（秒） | `n=4` 片内耗时（秒） | 进入 `n=8`（秒） | `n=8` 首个回边（秒） | 峰值 RSS（MiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| SD | 124.43／140.28 | 289.53／287.85 | 414.63／428.75 | 424.29／440.19 | 1875.5／1847.7 |
| LOAD | 133.32／135.25 | 297.50／285.09 | 431.55／420.94 | 441.69／432.62 | 1844.7／1872.1 |

四个进程的原生查询均为 9 次，PMP 折叠均为 2,062 次，其中各有 32 次调用达到第 63 次折叠。两种负载到限都已完成 `n=8` 的首个回边。SD 候选在较早阶段慢约 16 秒，进入 `n=4` 后差距未继续扩大。LOAD 候选约提前 11 秒进入 `n=8`。本轮给出共享机同窗下的单次观测。四个进程均以 `124 / program-timeout` 退出，墙钟 607.61–608.32 秒，均写出 `partial` 缓存，执行错误、模型异常路径和 panic 均为 0，各留 1 条未完成路径。 [冻结对照汇总](../../output/part1-merge39-20261201/frozen-cohort/comparison.json) · [原始日志和计量](../../output/part1-merge39-20261201/frozen-cohort/evidence/)

使用现有持久队列，在 4090 有空余时以 4 核预约成组调度。每个进程仍使用 `-T 32`。本任务小批次的相对优先级调高一级，让它使用 4090 的空余核数，排在前面的较大任务当时无法满足准入。首次因脚本重复创建证据目录退出，第二次因调度器沿用旧路径的输入快照仍在启动前退出。第三次用已修正脚本的新路径提交，四个进程均完成窗口，调度器确认无 OOM 并释放本任务预约。 [队列终态](../../output/part1-merge39-20261201/scheduler-terminal.json)
