# 区域保存点回滚修复（2026-11-29）

**两个回滚缺陷已修复。** 子保存点提交后，祖先仍能撤销新接入的逻辑臂关系和延迟认证记录。两项回归先红后绿，全矩阵与 `9287f43d` 的留存结果逐格一致。 [任务简报](brief-savepoint-rollback.md)

## 根因与修复

- 旧版 `join_logical_arm` 直接给既有臂追加 `sources`。回滚只截断事件和归属表，已撤销的连接仍让错误快照计入兄弟臂的周期。现在保存点记录逻辑臂数、有序读取标记和连接撤销记录的长度。回滚先恢复仍存活各臂的旧连接长度，再截断新臂和事件归属。子层提交保留祖先所需的撤销记录。循环压缩只重编号当前保存点之后分配的臂。 [旧连接](../../isla/isla-lib/src/smt/logical_arm.rs#L141) · [旧回滚](../../isla/isla-lib/src/smt/transaction.rs#L346) · [修复](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/logical_arm.rs#L71) · [循环压缩](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/logical_arm/dependencies.rs#L133)
- 旧版导入直接扩展出口集合并累加阻塞计数，保存点只截断义务和类型域事实。现在本地记录和远端导入都登记新插入的出口标记及计数旧值，保存点另存首条阻塞位置。回滚时按逆序恢复，出口标记有撤销时重新扫描义务前缀，并沿原逻辑丢弃回滚范围内的前缀起点。SMT 符号编号继续单调递增。 [旧导入](../../isla/isla-lib/src/smt/deferred_assertions.rs#L140) · [旧回滚](../../isla/isla-lib/src/smt/transaction.rs#L325) · [认证状态恢复](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/deferred_assertions.rs#L54) · [保存点入口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/transaction.rs#L196)

## 测试

| 验证 | 结果 |
| --- | --- |
| 基点 `9287f43d` 加两项回归后执行 `cargo test --offline --locked -p isla-lib --lib savepoint_rollback -- --nocapture` | 退出 101。两项新增测试分别复现错误快照周期 1（预期 0）和远端出口标记残留，同名筛选出的两项既有测试通过。 [红测日志](../../output/savepoint-rollback-20261129/red.log) |
| 候选执行 `cargo test --offline --locked -p isla-lib --lib savepoint_rollback_restores -- --nocapture` | 2 项通过。覆盖直接回滚、子层提交后祖先回滚、逻辑臂分配及有序读取标记恢复。同名阻塞计数恢复旧值，新阻塞记录撤销，首条阻塞位置恢复。前缀与参考式互相蕴含。 [绿测日志](../../output/savepoint-rollback-20261129/green.log) |
| 从隔离的上层目录执行 `make -C isla test-path-merge` | 退出 0，1,260 格逐格一致。1,240 PASS、8 XFAIL、12 TODO。覆盖 B64、B129，缺省／长跑配置，关闭／递归／平铺三种模式。场景核对逐输入结果，和旧版逐格对照状态、错误、守卫形状及能力检查。 [基线矩阵](../../.worktree/isla-loop-split-20261128/artifacts/evidence/l14-query/matrix-candidate.json) · [候选矩阵](../../output/savepoint-rollback-20261129/matrix-results.json) · [对照](../../output/savepoint-rollback-20261129/matrix-comparison.json) |
| `cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` | 单测 1,544 项通过、27 项忽略、3 项匹配跳过，集成测试 52 项、文档测试 3 项通过。 [库测试日志](../../output/savepoint-rollback-20261129/lib.log) |
| `python3 -m unittest discover -s test/path-merge`、`cargo fmt`、`cargo fmt --check`、`git diff --check` | Python 22 项通过，格式和差异检查通过。 [Python 日志](../../output/savepoint-rollback-20261129/python.log) |

本机具备对应的 Rust 1.93.1、官方 Z3 5.4.0 `d6c9b4fbb` 和 Sail 0.20.1 `446fb477`，因此使用本机 scheduler。程序／调度外限分别为红测 1200／1230 秒，绿测及库测试分段 720、420／1170 秒，全矩阵 1200／1230 秒。定向测试手工构造事务，矩阵由各场景的 Sail 源码生成测试 IR。复用同一基点的留存矩阵作对照。在线构建到限后改用 Cargo 离线缓存，磁盘写回阻塞后改用私有临时文件系统构建。 [测试 IR 来源清单](../../output/savepoint-rollback-20261129/matrix-ir-sha256.txt) · [工具版本](../../output/savepoint-rollback-20261129/toolchain.txt) · [调度终态](../../output/savepoint-rollback-20261129/validation-scheduler.jsonl)

## 可能受影响的现有路径

- 串行嵌套区域可以把子臂接入入口已有的逻辑臂。若外层推演随后因分支执行或汇合被拒绝，`close_arm` 或区域入口会回滚。祖先继续投影错误前缀时，只应看到保留下来的连接、读取和周期。 [接入来源](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_engine.rs#L644) · [臂回滚](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_engine.rs#L148) · [区域回滚](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge.rs#L1098)
- 串行循环收尾先记录退出守卫，再汇合前沿。后续汇合失败、外层拒绝或重试指令放弃时，回滚会撤销这层的出口标记，以及该层累计的本地阻塞记录。试折叠失败保留原前沿继续执行，也经过同一保存点回滚。 [循环出口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge.rs#L2260) · [试折叠回滚](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_engine.rs#L310) · [重试回滚](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge.rs#L2729)
- 现有普通分支远端臂由组织者导入认证数据及后缀。若导入后通过了子层交付，仍可能在活动根事务中被祖先撤销。此时远端的出口标记、阻塞计数和定义一并消失，后续义务认证使用恢复后的本地前缀。 [普通远端臂接收](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/parallel_arms.rs#L516) · [导入点](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/parallel_arms.rs#L607)

## 提交

Isla `715c8496b66b814be07edc5a62d7d23588c2c3b0`，私有分支 `perf/slice-parallel-20261129`，基点 `9287f43dd504e3695cee8de6c3faa56ea8e8526c`。本次交付覆盖 B2 第一步的保存点完整性。
