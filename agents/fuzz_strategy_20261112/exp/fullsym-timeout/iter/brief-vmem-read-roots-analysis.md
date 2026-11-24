# 简报（只读）：LOAD 里耗时约 5100 秒的根的时间去向

只读调查：不改任何文件（除写报告）、不跑 cargo、不跑 isarch、不提交 scheduler。

数据：`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/`（`raw.log`、`output/`、`monitor.jsonl`、`cache/LOAD/manifest.json`）。这次 2 小时 LOAD 在 5927 秒退出，manifest 记 10 条路径超时、6 条终态；`vmem_read_addr@149`（`sys/vmem_utils.sail 183:6`）的根 task 273–280 各耗约 5100 秒后被拒绝（`merge_root_end` 记录里 `outcome":"rejected"`）。

回答：
1. 这些根各在哪些阶段耗时：用 `merge_root_end`、`region_cost`、区域计时记录，按阶段（遍历、合并、认证、原生 Z3、有限域）汇总，列表给出秒数与占比。
2. 它们拒绝的具体原因与位置（`PathTimeout` 的逐路径限时 3600 秒是从何时起算、被哪一步消耗掉的），`UnknownDeferredMode` 4 次发生在哪个函数（日志里是 `zset_X` pc 31 一带）。
3. 5100 秒里，错误叶认证与原生 Z3 分支查询各占多少（若有 CPU 采样或调用栈记录就用，没有就说没有）。
4. 对照阶段 3（`IncrementalChoiceDag`，设计见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md`）：从这份数据看，阶段 3 能省掉哪一部分、预计量级，以及数据不足以判断的地方。

规则：中文；先结论后例子；不编辑 STATUS.md；不 git 提交；输出放 /data1/baiyifan。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-vmem-read-roots-analysis.md`。
