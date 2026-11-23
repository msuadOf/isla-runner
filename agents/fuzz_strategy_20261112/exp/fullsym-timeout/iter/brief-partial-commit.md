# 简报：Isla 区域合并能否"在出问题的那一点切开提交"，而不是整区域回滚（只读调查）

## 背景
整场 LOAD（`result-full1h-attr.md`）：28 条到限路径里 99.75% 的 IR 步被回滚，SMT 仅 0.25%；用户观察到关 SMT 时合并没问题。参考 angr veritesting 的做法：遇到不支持的点时，已合并的前半段提交，只从该点起退回普通分叉，而不是整段回滚。

## 要回答（只读，不改源码、不跑 cargo/isarch/scheduler；只新建 `result-partial-commit.md`，中文先结论后例子）
1. 区域拒绝时现在到底回滚到哪里：读 `isla-lib/src/executor/region_merge.rs`、`region_engine.rs`、`symbolic_length.rs`（`reject(.., SolverUnknown)` 入口约 `region_merge.rs:189,685,690,716,721`、`region_engine.rs:150,193`、`symbolic_length.rs:742`）和 `SpeculativeRejectReason` 的所有取值，列表说明每种拒绝原因的触发位置、被丢弃的是什么（只丢最内层区域？整个根？已合并的子区域结果是否保留？）。
2. Isla 是否已有任何"提前提交／部分提交"机制（grep `early`、`commit`、`widen`、`continue merge`、`partial`；`agents/` 下相关议题文档也读一下），已有的覆盖了哪些情形。
3. 若要实现"在第一个无法延后处理的点切开"：需要在该点把已合并的状态（含路径条件、保留的读写足迹、延后义务）固化成一个普通状态并继续普通分叉；列出所需改动点（函数、数据结构）、必须保持的不变量（义务验证、读足迹、DAG 与 judge 语义）、风险和最小的第一步（可只对一种拒绝原因，如 `solver_unknown` 或 timeout，先做）。
4. 对 `pt_walk` 四个站点各 82 次的 timeout 臂拒绝（`result-full1h-attr.md`）：它们的 timeout 是区域级时间限制还是路径预算？由哪个配置决定（grep `timeout` 在 region 代码里的来源）？区域内 timeout 触发时丢弃什么？这是否就是 99.75% 回滚的主要来源，给出代码依据。

## 规则
中文；不删文件；不算哈希；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；git 写操作由 Claude 做。汇报先结论后例子。
