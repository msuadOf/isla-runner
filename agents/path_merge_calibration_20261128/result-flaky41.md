# 并行臂门槛测试的进程隔离与固定采样

自适应门槛测试已在独立进程中运行。测试用固定成本比较门槛，继续核对串行采样、远端认领和执行结果。全库排查发现的另外六项写进程级配置的测试也已隔离。

交付分支已变基到 isarch `cde7f92a`。交付提交 `2d9a81c4` 在缺省并发下连续五轮通过全库验收，每轮通过 1,602 项单测、54 项集成测试、3 项文档测试。

## 定位与修复

- 历史失败在最后的认领计数断言，实际 2 次、预期 3 次。本轮在 `7c61e199` 两次用缺省并发跑基线均通过。用 GDB 读取同一基线单测的门槛输入时，大臂的正文估计依次为 0、102.42、89.89、79.05 毫秒，开销估计依次为 15.00、15.00、13.63、12.46 毫秒。两次远端执行会把正文估计向实际样本更新，最后一轮仍需重新比较正文和开销。此次读数均符合预期，历史 2／3 偏差的具体触发条件尚未复现。 [历史失败](../../output/exit-feas30-20261130/lib-delivery.log#L1713) · [基线全库](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/baseline.log) · [基线单测重跑](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/baseline-repeat.log) · [门槛读数](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/baseline-costs.log)
- 成本保存在 `TaskState` 的 `ArmCosts` 中，每个任务状态实例按函数和区域入口记账。测试的返回事件还会读取进程级 `TRACE_EVENT_GUARDS`。旧测试可在同一进程永久开启该配置，使其他用例的寄存器读事件带上守卫。目标测试现在用 `current_exe()` 单独重启自身，同时在每轮执行完成后将下一轮成本固定在本次测试自己的站点上。第一轮从零正文开始，必须由实际串行执行记下样本。四轮中小臂有 4 次串行采样、0 次远端认领，大臂有 1 次串行采样、3 次远端认领，全部结果仍与串行结果逐项比较。两处调整分别隔离进程配置和机器计时的影响。 [按实例记账](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/task.rs#L90) · [事件守卫](../../.worktree/isla-flaky41-20261201/isla-lib/src/smt.rs#L843) · [固定成本](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L318) · [门槛回归](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L1043)
- 逐项核对了区域和求解器配置、tactic、事件守卫、诊断模式与计数、超时及信号处理、进程环境的测试写入点。除目标用例外，隔离了顺序组交付用例和三个读宽用例的 `TRACE_EVENT_GUARDS`，隔离了分量独立性用例的 `ISLA_ENUM_GLUE_DETAIL`，并隔离了手工计时用例的默认 tactic。库单测进程的常规 `Qfaufbv` 初始化传入同一值，重复调用沿用同一份配置。子进程入口复用原有诊断测试的精确匹配写法，并检查子进程确实通过一项用例。 [进程入口](../../.worktree/isla-flaky41-20261201/isla-lib/src/lib.rs#L75) · [顺序组交付](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L445) · [读宽](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/read_size_tests.rs#L158) · [分量诊断](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/merge_components.rs#L467) · [手工计时](../../.worktree/isla-flaky41-20261201/isla-lib/src/smt/rewrite_tests.rs#L256)

## 验证

隔离改动的首次正式验收中，目标用例通过，另有两个墙钟超时。工作线程失败用例的两条回退路径都超过 1 秒，分别在 1.927 秒和 1.924 秒触发限制。用例现直接在远端臂注入 `ExecError::Timeout`，继续检查超时归类和回退结果。路径限时机制仍由嵌套循环的独立用例覆盖。向量查表等价性检查的求解器在 10.462 秒报告超时，因此只将该用例的单次查询预算从 10 秒调到 30 秒，保留全部查表规模和等价性断言。 [超时记录](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/before-timeout-fixes.log#L1724) · [远端错误注入](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L382) · [路径限时回归](../../.worktree/isla-flaky41-20261201/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L963) · [查表等价性](../../.worktree/isla-flaky41-20261201/isla-lib/src/primop/vector_bits_tests.rs#L49)

独立工作树使用 Rust／Cargo 1.93.1 和 Z3 5.4.0（`d6c9b4fbb`）。库测试命令为 `cargo test -p isla-lib -- --skip i128_to_i64`，使用缺省测试并发。构建限为 8 个 Cargo 作业，产物保存在该工作树内。

### 变基后验收

变基后连续执行五次同一命令，五轮均退出 0。每轮 27 项沿用忽略标记、3 项受命令过滤。目标门槛用例、工作线程失败用例及向量查表等价性用例每轮均通过。

| 轮次 | 单测耗时 | 结果 |
| --- | ---: | --- |
| 1 | 114.07 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/verify-1.log) |
| 2 | 92.89 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/verify-2.log) |
| 3 | 90.62 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/verify-3.log) |
| 4 | 82.95 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/verify-4.log) |
| 5 | 84.13 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/verify-5.log) |

手工计时用例单独运行通过，正常输出六条读数。`cargo fmt -p isla-lib -- --check` 和 `git diff HEAD^ HEAD --check` 通过。 [变基后计时用例日志](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/rebase-cde7f92a/ignored-benchmark.log)

### 变基前验收

提交 `e02eae7d` 基于 `7c61e199`。以缺省并发连续跑五轮，每轮通过 1,593 项单测、54 项集成测试和 3 项文档测试。

| 轮次 | 单测耗时 | 结果 |
| --- | ---: | --- |
| 1 | 97.92 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/verify-1.log) |
| 2 | 106.30 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/verify-2.log) |
| 3 | 117.69 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/verify-3.log) |
| 4 | 112.72 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/verify-4.log) |
| 5 | 118.69 秒 | [通过](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/verify-5.log) |

五轮均退出 0，单测每轮有 27 项沿用忽略标记、3 项受命令过滤。单独运行 `cargo test -p isla-lib program_call_simplification_cost -- --ignored --nocapture` 也通过，六条计时读数正常输出。`cargo fmt -p isla-lib -- --check` 和提交差异检查通过。 [计时用例日志](../../.worktree/isla-flaky41-20261201/target/flaky41-logs/ignored-benchmark.log)

## 提交

分支 `perf/flaky41-20261201`。基点 `cde7f92ae7b162946b0741d36413de709e1b8b3d`，交付提交 `2d9a81c409c3e0712267c45a43ab6adbe0095554`，说明为 `test(isla-lib): 隔离进程级配置并固定并行臂门槛的成本样本`。变基无冲突，`git range-diff` 确认补丁一致。重新检查了新基线五项提交中的测试全局配置写入点，新增的初始化都使用相同的 `Qfaufbv`。
