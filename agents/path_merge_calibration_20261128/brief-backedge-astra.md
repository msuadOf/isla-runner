# 简报：延后模式下循环回边的终止性——重新设计改法 B（gpt-6.2-astra high，只读）

只读调查：不改源码、不跑 cargo／isarch、不做 git 写操作。总时长上限 2 小时，不开子代理。源码看 `.worktree/isla-h5-e5-fix-20261128`（分支 `perf/h5-e5-fix-20261128`，含 A `4e6a457e`、B `4f3a473d`、C `20b62254`）。

## 事实

- [诊断](result-h5-e5-diagnose.md)：延后模式下 `check_sat_with_for_branch`（`smt/dedup.rs` 约 39 行）在结构／有限域判不了时只计数返回 `None`，分支被当作可行。H5（`test/path-merge/scenarios/H5-split-store-loop.sail`）的循环由符号低位决定写 1/2/4 次，延后模式推了约 495 次回边不停止；`compute_finite_domain(i)` 在第 4 次回边起是 `Known([])`，但分支判定走的 `finite_domain_bool` 用的是 `prefix.bounds`／`choice_bounds`，没有该信息。真实 RISC-V 模型的拆分写循环（`vmem_utils.sail` 的 misaligned 拆分）与 H5 同形。
- [修复结果](result-h5-e5-fix.md)：改法 B 让判不了的循环回边（用 `region_merge/loop_fold.rs` 的 `back_edge_predecessors` 识别）当场做一次原生可行性检查。功能上 H5 长跑 4 格全转 PASS，但 300 秒同窗短测 STORE 成功根 50→22、LOAD 33→21。新增回边检查全部落在 `pmpCheck@80` 的 `PMP_NoMatch` 继续侧（`pmp/pmp_control.sail:123`），STORE 24 次、LOAD 30 次，单次最慢 88–94 秒。这个循环按具体下标遍历 PMP 表项，继续侧本来就可行。
- 约束：不能加探索限制（步数、迭代次数上限等，用户规定全部不限）；不能加开关；结论不能变弱（只能剪掉真不可达的路径）。

## 要回答的问题

1. 读 `pmpCheck` 的 Sail 源码与 IR，以及 `execute_loop_region`／`run_loop_inner`／`loop_fold.rs`：`pmpCheck` 循环为什么本来就会终止（具体计数？），H5 为什么不会（下标变成符号）？给出一个**能在回边处廉价判定的、区分两者的条件**，例如“循环携带的、决定能否再次进入的状态是否仍为具体值”“循环头的退出测试在本轮是否已被结构判定”等。必须说明该条件对任意 Sail 循环都正确（不依赖 RISC-V 模型名），并说明它保证了什么（例如：条件不成立时循环必然在有限步内由具体计数退出，所以不检查也终止）。
2. 另一条路：让分支判定在回边处能用上 `compute_finite_domain` 对循环携带符号的结果（诊断里 H5 第 4 次回边即 `Known([])`）。代价会不会落回 LOAD 慢入口那种量级（[锚点测量](result-anchor-scan-measure.md)）？能否只对“循环携带、且出现在回边条件里”的少数符号做，并复用缓存？
3. 两条路（或你提出的更好的）分别给出：正确性与终止性论证、预期新增查询（对 `pmpCheck` 应为 0）、需要改的文件:函数、风险。给出推荐。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-backedge-astra.md`，先结论，300 行以内。
