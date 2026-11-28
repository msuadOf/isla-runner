# 简报：修保存点回滚不完整的两处既有缺陷（sol high，2026-11-29）

## 背景

[片间并行结果](result-slice-parallel.md) 用三个小探针（[补丁](slice-parallel-transaction-probes.md)）在 isarch `9287f43d` 上复现了事务回滚问题，其中两项是**现有串行路径也会碰到的正确性缺陷**：

1. 父保存点已有两个逻辑臂，子保存点临时把其中一臂的周期经新臂接到另一臂，再回滚子保存点：回滚后后者的错误快照仍计 1 个周期（应为 0）。原因：回滚截断了后缀事件，但既有逻辑臂上的 `sources` 关系没撤销（`smt/logical_arm.rs` ~L141，`smt/transaction.rs` 回滚 ~L315）。
2. 子保存点导入远端出口标记与阻塞计数并提交，再回滚仍在活动根事务内的祖先保存点：远端符号定义已撤回，但出口集合仍为 `{0,1}`（应 `{0}`），阻塞记录仍有 `remote=1`。原因：`smt/deferred_assertions.rs`（~L140）的出口标记与阻塞记录不随保存点恢复，保存点只恢复义务与类型域事实的长度。

## 目标

只做方案“B2 事务实施方案”第 1 步：保存点完整性。片间并行的其余部分（事件流归属、失败前缀、跨线程导入、调度接入）**本任务不做**。

## 步骤

1. 工作树 `.worktree/isla-slice-parallel-20261129`、分支 `perf/slice-parallel-20261129`（在 `9287f43d`）。
2. 把两个回滚探针改成正式回归测试（先红）。第三个探针（单臂导出限制）不属本任务，不加。
3. 实现：在 `smt/transaction.rs`、`smt/logical_arm.rs` 给逻辑臂分配、有序读取标记和既有臂 `sources` 变更加回滚水位；先撤销既有臂上后加的连接，再丢弃本层新增的臂；子保存点提交后祖先仍能撤销。给 `smt/deferred_assertions.rs` 的出口标记和阻塞记录记录插入或旧值，回滚恢复旧集合与首条阻塞位置，前缀缓存按恢复后的标记重新扫描。保持符号编号只增。不加开关。
4. 后绿；查一下现有串行代码里哪些路径会触发这两种回滚（例如嵌套区域的保存点回滚、远端臂导入后祖先撤销），在报告中列出可能受影响的场景。
5. 回归：全矩阵 `make -C isla test-path-merge`（从上层）逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-savepoint-rollback.md`，中文：先结论，再写根因（文件:行号）、修复、测试、可能受影响的现有路径、提交号。
