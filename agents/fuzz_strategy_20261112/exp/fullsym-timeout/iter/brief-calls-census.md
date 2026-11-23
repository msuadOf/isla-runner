# 简报：长根里到底调用了多少次 pmpCheck/pt_walk/read_pte（只读分析已有日志）
背景：读 `result-ptwalk-probe.md`、`result-review-pmp.md`、`result-long-roots.md`。`pt_walk` 上界修复后，600 秒探针（`.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/{load-600,store-600}/B-retry/raw.log` 与 `metrics-*.json`）里完成根数、长根数（LOAD 7/STORE 4，均 `translateAddrWithPBMT@13`）都没变，所以“递归越界”不是长根的主因。审查里提到一次 PMP 扫描在 LOAD 的 `call_instance=629`，意味着同一个根内 `pmpCheck` 被调用了数百次，而单个翻译按模型最多只需读 5 级 PTE 各做一次 PMP 检查、加上最终物理地址一次。
要回答（用 python 解析 raw.log 的诊断事件，如 `merge_inflight`、`merge_root_*`、`region_*`、`loop_iteration_fold`、PATH_ACCOUNT；字段含义看 `isla/isla-lib/src/executor/stats/merge_diagnostics.rs`，不要改源码、不跑 cargo/isarch/scheduler）：
1. 对每个长根（`translateAddrWithPBMT@13`，LOAD 7 个/STORE 4 个），随时间（按快照或事件序号）统计该根内已进入的 `pmpCheck@*`、`pt_walk@*`、`read_pte`/`pmpMatchAddr` 的**调用实例数**（`call_instance` 的最大值、不同调用实例个数）与已完成/在途区域数。给出每个长根每 60 秒的增量曲线。
2. 同样统计一个**成功完成的普通根**（例如同 clause 里完成根中耗时最长的几个）里这些调用的实例数，作为“正常翻译需要多少次”的参照。
3. 理想值：单个 `translateAddrWithPBMT` 在 `split_misaligned` 多次小访存的情况下，每次访存最多 (5 层 PTE + 1 次最终) 次 PMP 检查；估计长根里的实例数相当于多少次“完整翻译”。若远多于理想，说明路径在 pt_walk/split_misaligned 之间**没有合并**而在相乘：指出实例数随时间是线性、二次还是指数增长，并按调用站点的父链（`parent_attempt` 链）找出是哪个汇合点没有收成一个状态（例如 `pt_walk@167`、`@220`、`@236` 的各个臂是否都各自继续而不是在函数出口合并）。
4. 给出最可疑的一个“应合并而未合并”的站点和证据（行号/快照编号），以及你认为最小的验证实验（只写意见）。
规则：中文；先结论后例子；不删文件；不算哈希；不产生二级子代理；30 分钟无进展停下写明卡点。结果写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-calls-census.md`。
