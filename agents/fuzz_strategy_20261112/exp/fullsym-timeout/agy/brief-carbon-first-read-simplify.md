# 简报：首次读绑定的 `Z3_simplify` 为什么每次都是新表达式、怎么让它几乎不进 Z3（Carbon，创意性）

你的角色是**出点子、给算法**。Isla 是通用符号执行器：方案必须通用，不能依赖具体 ISA 或模型语义。

## 问题
增量重写（已合入）之后，LOAD 长根窗口里 `Z3_simplify` 仍有约 114 万次（基线 204 万）。最大的站点是 `isla-lib/src/smt/const_binding.rs` 的“首次读绑定”（`ConstBinding::ast` 附近）：约 106 万次，单这一处就超过整个 1/10 预算（约 20 万次）。W 任务已做过：小式缓存（≤16 节点的布尔／BV 式）、构造期折叠已知值、复验不动点（首次读绑定输入即输出 30.6%；输出再化简改变仅 0.40%；有“引用数相关”的反例：同一 Z3 Context 里内层 ITE 额外引用会让 `extract` 化简返回原 AST，释放引用后会推到叶端）、Jump 判定合并。详见 `../iter/result-incremental-rewrite.md` 的「Z3_simplify 剩余调用点」与 `../iter/result-simplify-incremental.md`、你自己上一份 `carbon-ideas-2.md` 的 Insight 4、点子 4、点子 11。
事实：Z3 的 `Z3_simplify` 每次调用新建 `th_rewriter`，缓存随调用结束释放；`Z3_substitute` 同理；没有跨调用缓存开关。首次读绑定的表达式大多是“刚拼出来的新节点”：98.2% 的 `DefineConst` 紧接着被下一条指令读取，惰性化简退化成每拼一步就重扫。

## 要你想的
1. **根本原因**：为什么每次读都需要先化简？消费者拿 AST 做什么（求有限域、结构布尔判定、喂给 Z3 求解器、写进事件）？哪些消费者**真的需要**化简后的形式，哪些只需要“结构上是否常量／是否已知”？按消费者逐个分类（读代码：`const_binding.rs`、`smt.rs` 的 `Solver::define_const`/`translate_exp`、`primop*`、`finite_domain*`、`no_smt.rs` 的 `structural_bool`）。
2. **在 Rust 侧完全不进 Z3 的做法**：Isla 自己的表达式 `Exp<Sym>`（`isla-lib/src/ir.rs`/`smtlib.rs`）上做轻量的常量传播与代数化简（位向量、布尔的恒等式、吸收律、常量折叠），在**构造时**就保持规范形（hash-consing + 规范化），让“读时化简”几乎总是 no-op；对复杂残余才交给 Z3。请给出具体的规则集、数据结构（如带规范化的 smart constructor、`Sym` 到其规范 AST 的映射）、与现有 `Rewrites`／`rewrite.rs`（`bv_rewrite`）的关系，以及怎样保证与 Z3 化简**语义等价**（不要求结构等价，但要说明依赖结构的地方，例如数据相等展开、字面量识别）。
3. **延迟化简**：只在消费者真正需要时、一次性化简一棵大树（而不是每层都化简），并给出判定“需要”的接口设计；以及把一批待化简的表达式合成一次 Z3 调用的批量化办法（`Z3_simplify` 对共享子图只算一次）。
4. **其他非常规点子**：例如让 Z3 的 AST 创建时自动折叠（`Z3_mk_*` 之前的 Rust 侧折叠）、用 `Z3_substitute` 一次替换多个、复用 `Z3_update_term`、按定义的“深度”分级（浅层在 Rust 侧折叠，深层才进 Z3）……
5. 可读代码、跑短实验（30–120 秒，`-T 64`；新工作树 `.worktree/isla-carbon-simp-20261125`：`git -C isla worktree add ../.worktree/isla-carbon-simp-20261125 -b perf/carbon-simp-20261125 isarch`）：量化首次读绑定的输入表达式的形状分布（节点数、运算种类、是否含常量子式、能被 Rust 侧规则化简到常量或原子的比例），估算“Rust 侧规则集”能挡掉多少调用。不改产品源码做最终实现；不 git 提交；输出放 /data1。

## 交付：`carbon-first-read-simplify-1.md`（中文，先结论后细节）
根因分析（消费者分类表）、规则集与数据结构设计、预期能挡掉的比例（带实测形状分布）、最小例子、风险与不变量、实现范围与顺序、不值得做的方向。
