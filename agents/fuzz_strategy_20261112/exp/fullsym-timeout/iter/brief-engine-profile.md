# 简报：定位延后区域"引擎自身开销"热点（性能剖析，探索性短实验）

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-full1h-attr.md`。事实：整场 LOAD（Isla 584bc535）里 28 条最终到限路径（14 个 `timeout_region` 根）的活动时间中，SMT 仅 0.25%，解释器 45.77%、合并 24.64%、求解器设置 29.00%；99.75% 的 IR 步被回滚；每路径只前进约 143 个控制步却执行约 27.5 万 IR 步。全层 353 个 timeout 臂拒绝，`pt_walk` 四个位置各 82 次。

## 目标（只读调查 + 短探针；不改源码）
找出这些区域里"重复构造／合并／回滚"的**引擎热点**：时间主要花在哪些 Rust 函数（解释器单步？Checkpoint/restore 与求解器重建？合并的 ite 构造与化简？路径条件复制？）。

## 做法（探索性实验，预算从小到大，规矩见仓库根 AGENTS.md "实验规矩"）
1. 先读 `isla-lib/src/executor/region_merge.rs`、`region_engine.rs`、`executor/stats/merge_diagnostics.rs` 及 `PATH_ACCOUNT` 的时间桶（解释器／合并／求解器设置）定义，说明这三个桶各对应哪些代码路径。
2. 探针：用 `.worktree/isla-slice-enum-20261122/artifacts-full1h/` 的 `run-diag.py`、`scenario-B-retry.toml`、`rv64d.ir`、`isarch.bin`（自包含，环境 `ISLA_DIAG_SELF_CONTAINED=1 ISLA_DIAG_BINARY=isarch.bin`）复制到新目录，改 `PROGRAM_LIMIT`/`OUTER_LIMIT`/`PATH_LIMIT` 为 **180／300／3600** 起步；用 `perf record -F 99 -g`（先检查 `perf` 是否可用，不可用则用 `ISLA_STATS`／`PATH_ACCOUNT` 与已有的 merge_diagnostics 计数器，或在源码计时点上读数，不要改生产语义）采样 isarch 进程，T32。看不到热点再放宽到 10 分钟，不要更长。task 的可执行文件写绝对路径，`resource-limits.json` 的 `jobs` 里给该 id 加 `rss_limit_bytes` 68719476736；节点固定 `public-Super-Server`；`append_queue.py` 提交，本回合内轮询 `results.jsonl`。
3. 汇总：前 10 个热点函数占比，对应的 Isla 源码位置，每个热点"为什么重复发生"（例如每次回滚都重建求解器、每次区域重试都重放同一前缀），给出 2–3 个最小改法候选及预期收益，只写意见。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；不改 `isla/` 主工作树；结果写入 `result-engine-profile.md`，先结论后例子。
