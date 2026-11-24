# 简报：Path Merge 设计的创意性审视——内层／外层判定与出口汇合组合

你的角色是**出新点子、给 insight**，不是核实别人的做法。我们现在的做法不一定对；你完全可以想：“不对呀，这样做效果更好。”

## 背景
Isla `isarch` 的路径合并：函数／区域内部分叉出多个“臂”，在汇合点把兼容的路径合成一个（用 `ite` 汇合值），不兼容的保留多组；失败时回退成普通分叉。已知两部分：
1. **内层／外层的判定**：嵌套区域里，何时能合并、不能合并时如何只在内层局部处理、不连累外层。
2. **出口汇合处的组合**：到达出口的多个片段如何分组、怎样让最终叶（Test）数最少（外层可合并的同属一个外层的项合并，剩余数目取决于内层；外层允许部分合并，如 match 块有 3、4 个 B 时能合的合；各层都部分合并时数量是各层数量的乘积）。
当前实现与审查结果见 `../iter/result-merge-ideas-review.md`（想法 1、2 部分实现）；用户要求做完整：去掉预算限制、内外层互不传播、保证最小叶数（Astra 正在实现，见 `../iter/brief-merge-complete.md`）。

## 你可以做什么
- 读 `isla/isla-lib/src/executor/region_merge*`、`region_engine*`（尤其 `join_groups.rs` 的规划器、`finish_arrivals`）、`consumer_continuation*`、`speculation.rs`、`task.rs`；读 `isla/specs/` 里的路径合并说明、`isla/test/path-merge/scenarios/` 里的夹具；读 `../iter/result-stage1b.md`、`result-min-paths.md`、`result-nested-localization-review.md` 等记录。
- 跑短实验（30–120 秒，`-T 64`；本机很空，可直接占用）：新工作树 `.worktree/isla-carbon-pm-20261125`（`git -C isla worktree add ../.worktree/isla-carbon-pm-20261125 -b perf/carbon-pm-20261125 isarch`）里加临时计数／dump；Sail 夹具用 `isla/test/path-merge/run_scenarios.py` 的方式跑；LOAD／STORE 命令参考 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`。不改产品源码做最终实现；不 git 提交；输出放 /data1。

## 交付：`carbon-pathmerge-design-1.md`（中文，先结论后细节）
1. 你的 insight：合并的本质、现有做法里被忽略的结构（例如把合并看成什么代数／格／图问题，叶数最小的真正下界是什么，哪些地方现在的“分类”其实可以更粗或更细）。每条标来源（代码、实验、推断）。
2. 点子清单（越多越好，按价值排序）：想法、为什么更好、涉及源码位置、最小例子、预计效果（叶数、耗时、可合并范围）、风险与正确性不变量。特别关注：能否让“最小叶数”有可证明的保证；能否让内层问题完全不影响外层的合并（统一的局部化机制）；能否取消所有预算类限制而不带来爆炸（例如结构共享、延迟分组、增量分组）；跨已发布任务的重新分组；预知未来分支（先合并后拆分？）。
3. 你的实验（命令、数据）。
4. 觉得不值得做的方向。
