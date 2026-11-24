# 简报（Astra）：让“首次读绑定”的 `Z3_simplify` 降一个数量级以上（目标：同窗约 106 万次→≤10 万次）

## 现状
[result-incremental-rewrite.md](result-incremental-rewrite.md)「Z3_simplify 剩余调用点」：增量重写后 LOAD 长根窗口 `Z3_simplify` 仍约 114 万次（基线 204 万），其中 `isla-lib/src/smt/const_binding.rs` 的“首次读绑定”约 106 万次，单这一处超过整个 1/10 预算。W 已做并已合入 isarch（`4a98d3ce`）：≤16 节点的布尔／BV 小式缓存、构造期折叠已知值、复验不动点、Jump 判定合并。首次读绑定输入即输出 30.6%；输出再化简改变仅 0.40%；但有“引用数相关”的反例（Z3 5.4.0 的 `extract` 化简会检查子项引用数：同一 Context 里内层 ITE 被额外引用时返回原 AST，释放后会推到叶端）。Z3 的 `Z3_simplify` 每次新建 `th_rewriter`、不跨调用缓存。98.2% 的 `DefineConst` 紧接着就被下一条指令读取。Carbon 另有一份并行的创意性分析（`../agy/carbon-first-read-simplify-1.md`，完成后你可以读）。

## 你独立想办法解决
1. **先拆清问题**（读 `const_binding.rs`、`smt.rs` 的 `define_const`／`translate_exp`、`finite_domain*`、`no_smt.rs`）：首次读绑定的消费者是谁、为什么必须先化简、哪些消费者其实只需要“是否已知常量／是否原子”这类结构信息；用 `#[track_caller]` 计数在 LOAD 窗口里按消费者给出调用数分布（沿用 `result-incremental-rewrite.md` 的计数口径与探针做法，探针只放临时分支）。
2. **设计并实现数量级的降法**，由你按数据选：例如 Rust 侧在构造时保持规范形（smart constructor + 常量传播 + 位向量／布尔恒等式／吸收律，hash-consing），让读时化简几乎总是 no-op；消费者按需延迟化简，对一棵大树只化简一次（批量／合并调用）；`Z3_update_term` 或带共享的稀疏重建（`AnchorProjection` 已有）；把化简下推到只变化的子图。约束：结果与改前语义逐项等价（用独立 Z3 证明；结构敏感处——数据相等展开、字面量识别、二次化简会变的反例——要保留）；通用，不依赖 ISA；不加开关；不改外部契约。
3. TDD：红测断言目标站点的 Z3 调用数下降且结果等价（沿用增量重写的 768 组随机断言等价框架）。验收（数量级）：同窗 `Z3_simplify` 总数降到 ≤基线（204 万）的 1/10，或写明每个剩余站点的剩余次数与不可再降的确切原因；LOAD 本机 `-T 64` 600 秒记录根数、`Z3_simplify`／`Z3_substitute` 调用数、CPU（约 2 倍以内的差异照实记录，不为精度重跑）；isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6、区域臂、MRET、`cargo fmt`。

## 规矩
工作树 `.worktree/isla-first-read-simp-20261125`（分支 `perf/first-read-simp-20261125`，基于 isarch `4a98d3ce`）。中文；TDD；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。被内容过滤误报打断时原样续跑，用尽就新开会话，不降级。报告 `result-first-read-simplify.md`（先结论后例子）。
