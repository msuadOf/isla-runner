# 本轮诊断数据的可得性

本轮只读指定二进制，不追加打点，不重新构建，不修改退出信号或预算。

## 真实 SMT 查询数与累计线程秒

[第 1 块交付](../impl-1-result.md) 已明确移除 `fullsym_diag` 实验模块及调用。当前树的 `isla-lib/src/smt.rs` 中，`test_query_count` 仅在 `cfg(test)` 下存在，不进入本轮 release。`isla-lib/src/smt/z3_timeout.rs` 的 `PATH_SMT_STATS` 是可随 fork 复制的路径累计量，不是每个实际 Z3 查询只记一次的全局汇总；本轮日志也未输出这些路径累计量。

因此本轮不能从日志恢复真实查询总数或实际完成查询的累计线程秒。不得用 fork 数、终态数、累计路径统计、进程 CPU 秒或墙钟乘线程数代替。旧 LOAD 基线同样没有真实查询汇总，且简报禁止重跑。

## incompatible_state 的槽与形态

`isla-lib/src/executor/stats/merge_diagnostics.rs::print()` 输出 `merge_value_summary_key` 及总表；调用入口是 `isla-lib/src/executor/stats.rs::ExecutionStats::print()`。现有 `src/isarch/exec.rs` 的 15 秒周期快照只输出 `MERGE_STATS_SNAPSHOT`、`FORK_STATS_SNAPSHOT` 和 `ARM_UNSUPPORTED_SNAPSHOT`，不调用槽诊断的 `print()`。

外层 `timeout --signal=TERM --kill-after=5s 355s` 终止尚未收尾的进程时，槽汇总可能完全未输出。此时只能保留周期快照中的函数和 pc 位置；它们不包含变量槽或两侧值形态，不能当作槽／形态前 10 名。

本轮日志中的实际有无由 [comparison.json](comparison.json) 和各次 `diagnostics.jsonl` 记录；空文件表示缺少输出，不表示没有不兼容拒绝。后续若要补足这两类指标，需要另行授权诊断实现变更及新一轮实验；本轮不自行实施。
