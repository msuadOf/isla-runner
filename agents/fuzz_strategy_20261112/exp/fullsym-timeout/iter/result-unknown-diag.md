# 延后模式首个未判定查询关联诊断

## 结论

已在 `.worktree/isla-diag-20261122` 的 `perf/unknown-diag-20261122` 实现只读诊断：

- `merge_root_end.first_unknown` 在根区域因 `solver_unknown` 被拒绝时，记录首个实际返回 `Unknown` 的查询类别、Sail `location`、当前函数、pc 和嵌套深度；其他拒绝原因为 `null`。
- `region_deferred_exit.attempt` 记录所属根 attempt id。
- 周期和最终摘要新增 `region_first_unknown_summary`，按根站点及首个查询的类别／Sail 位置累计拒绝根数与根墙钟秒。

`general`、`model_or_general` 和 `range_proof` 才会写入 `first_unknown`。`branch_feasibility`、范围／构造子出口义务继续计数，但它们不直接返回 `Unknown`，不会被错误归为首个未判定查询。求解、拒绝和普通回退路径均未修改。

相关测试 `cargo test -p isla-lib merge_diagnostics -- --nocapture` 通过（8 项）；release `isarch` 构建通过。

10 分钟探针没有实际启动，因而没有 `first_unknown` 分布或最浪费前三位置可报告。scheduler 在本机、4090、preston 均无法取得 node owner 后被显式停止；结果为 `execution_confirmed=true`、`cancelled=true`、`node=null`、退出 130，而非程序超时或模型结果。

## 实施与证据

改动文件：

- `.worktree/isla-diag-20261122/isla-lib/src/executor/stats/merge_diagnostics.rs`
- `.worktree/isla-diag-20261122/isla-lib/src/smt/deferred_assertions.rs`
- `.worktree/isla-diag-20261122/isla-lib/src/smt.rs`
- `.worktree/isla-diag-20261122/isla-lib/src/smt/dedup.rs`
- `.worktree/isla-diag-20261122/isla-lib/src/executor.rs`
- `.worktree/isla-diag-20261122/isla-lib/src/executor/stats/merge_diagnostics_tests.rs`

新回归构造延后区域内的 `general` 查询及 `solver_unknown` 拒绝，断言根结束记录包含 `purpose=general`、当前函数／pc、深度和来源位置。先缺少记录接口而编译失败，补齐实现后转绿。

probe 的冻结输入是 long11 B-retry 的 `rv64d.ir`、`scenario-B-retry.toml` 和 `observe-z3.so`；任务说明位于 `.worktree/isla-diag-20261122/artifacts/probe/task.json`，程序限时 600 秒、scheduler 外限 720 秒、`-T 32`、缓存格式 `bin`。它保留了旧观察器与相同的求解参数，缓存目标为 `cache/LOAD`。

调度证据在 `.worktree/isla-diag-20261122/artifacts/probe/run-1/`：`status.json` 记录 4090 与 preston 均为“节点被其他 controller 占用”，本机等待其他 driver 的 owner；`results.jsonl` 和 `ended.json` 证明任务未启动且主控已收尾。没有残留 `controller.py` 或 `solve_process.py`。

## 后续

节点 owner 可用后，用同一 `task.json` 重建新的 `run-dir` 后重跑一次 600／720 秒窗口；若仍未出现足够 `solver_unknown` 拒绝，再依简报放宽为一次 1,200／1,320 秒窗口。届时从 `raw.log` 的 `merge_root_end.first_unknown` 和最终 `region_first_unknown_summary` 汇总根墙钟，列出前三位置。
