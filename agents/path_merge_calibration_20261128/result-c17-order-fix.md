# C17 寄存器读与 RAM 访问顺序修复（2026-11-29）

**C17 的八个合并格全部由 FAIL 转为 PASS。** 在 `x=1` 下，合并后先读 RAM `0x1000`，再写 RAM `0x1002`，最后读 `R`。四个关闭格继续通过，其余 1,056 格的状态、错误和形状诊断逐格一致。同位置对照在递归和平铺模式下都只发布一笔 `ReadReg(R)`。修复提交为私有分支 `perf/calib-order-scan-20261128` 上的 `2f8142bd`。 [逐格比较](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/matrix-comparison.json)

## 根因

区域执行在实际读寄存器时调用 `add_region_register_read`。寄存器读和 RAM 读写通过 `Solver::add_event` 进入同一事务缓冲，原始位置齐全。汇合计划负责准备状态，完成汇合时登记共同逻辑臂及其来源。 [寄存器读入口](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_merge.rs#L195) · [RAM 事件](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/memory.rs#L1159) · [事件缓冲](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt.rs#L3776) · [汇合计划](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_engine/join_groups.rs#L409) · [逻辑臂登记](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/region_engine.rs#L639)

次序在发布事务迹时丢失。基点 `a082ea31` 的 `smt/transaction.rs:679` 按寄存器、字段、读取序号和值归并读取。`:700` 把两臂的守卫取并集，只留下第一次可见读取的索引。`:728` 再给这个代表选位置，已经无法检查第二笔读前面的 RAM 事件。C17 因此把 `x=1` 的读 `R` 放到了 `x=0` 臂的较早位置。 [根事务发布](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt/transaction.rs#L504) · [原投影逻辑](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt/transaction.rs#L699) · [红测执行迹](../../.worktree/isla-calib-order-scan-20261128/artifacts/verification/C17/B64-default/recursive.paths.json)

## 修复

`ordered_events = true` 时，只有在两笔等价读的守卫互斥，并且本次读与候选位置之间的已投影事件都与它互斥时，才复用较早位置并合并守卫。守卫表达式无法直接证明互斥时，保留原位置和原守卫。这一取舍避免了为事件投影发起新的 SMT 查询。完整汇合、独立汇合组及错误快照共用投影逻辑，远端臂的后缀携带已有的有序设置。普通有序执行迹也保存寄存器读守卫，以便按输入筛选。`ordered_events = false` 继续用原投影逻辑。 [有序投影](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt/transaction.rs#L743) · [后缀导入](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt/transaction.rs#L633) · [迹守卫发布](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/smt.rs#L938)

| C17 输入 | 修复后按守卫筛出的访问顺序，省略公共初始化写 |
| --- | --- |
| `x=0` | 读 `R` → RAM 读 `0x1000` → RAM 写 `0x1001` |
| `x=1` | RAM 读 `0x1000` → RAM 写 `0x1002` → 读 `R` |

首轮实现按缓冲里的原始读位置检查顺序。库测试发现，两臂各连续读两次时，已合成的第一次读仍在旧位置阻挡第二次读，最终发布了三笔。改用已投影位置后，原有重复读取测试和新增对照均通过。新增对照放在 Rust 库测试中，直接检查同位置读的发布次数，并逐输入检查寄存器读和 RAM 读的顺序。 [首轮库测试](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/lib.log) · [同位置对照](../../.worktree/isla-calib-order-scan-20261128/isla-lib/src/executor/tests/region_merge_tests.rs#L632)

## 验收

| 命令或对照 | 实测 |
| --- | --- |
| 先红 | 基点生产源码 `20ca12e0` 的矩阵中，C17 八个合并格均因 `x=1` 的跨种类事件顺序失败，四个关闭格通过。后继 `a082ea31` 只改库测试。 |
| 从上层运行 `make -C isla test-path-merge` | 退出 0。B64、B129，缺省和长跑配置，递归和平铺共八个 C17 合并格通过逐输入事件顺序、地址、宽度和数据核对，并留下实际汇合记录。矩阵共 1,040 PASS、16 XFAIL、12 TODO。 |
| `cargo test --locked -p isla-lib -- --test-threads=16 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | 退出 0。1,520 个单元测试、54 个集成测试、3 个文档测试通过。沿用 27 个忽略标记，按简报跳过 1 项。 |
| `cargo fmt`、`cargo fmt --check`、`git diff --check` | 退出 0。 |

矩阵和库测试由本机 scheduler 确认完成，墙钟分别为 409.17 秒及 92.39 秒。矩阵每条外部命令限时 30 秒，调度外限 1,500 秒。库测试调度外限 600 秒。使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 `d6c9b4fbb`。构建和矩阵中间产物放在内存盘，复用已有工具链和缓存。C17 由场景运行器逐次生成 IR，本轮 C17 IR 的 SHA-256 为 `45a5f276e95e479ddf63b9683e613e58eddb3a95a868b0fdedda514ed8a9b701`，用于追溯。 [基点报告](result-calib-order-scan.md) · [完整矩阵](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/matrix-scenarios.md) · [C17 修复后执行迹](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/C17/B64-default/recursive.paths.json) · [库日志](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/lib-r2.log) · [调度终态](../../.worktree/isla-calib-order-scan-20261128/artifacts/c17-order-fix/queue-status.json)
