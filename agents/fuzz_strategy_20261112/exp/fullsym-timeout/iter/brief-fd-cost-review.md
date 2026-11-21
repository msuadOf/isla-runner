# 简报（astra，只读）：有限域枚举与指令内候选汇合在**带 SMT** 时的开销审查

只读：不改源码、不跑 cargo/isarch、不写 git、不开后台进程、不派二级子代理。产出 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/fd-cost-review.md`（中文，先结论后例子）。

## 背景
用户问：此前为了解决"无 SMT 下需要具体整数的地方枚举不出来"而做的一系列修复（`slice-endpoints`、`read-size`、`consumer-no-split`、`union-width`、有限域增量前缀索引 `fd-prefix`，均已合入 isla `isarch`，见 `result.md` 对应章节），会不会**增加开销、拖慢求解**？后续做**带 SMT**的符号求解时，求解时间/效率有没有这样的风险？要求直接看代码和已有数据回答，不要凭印象。

## 要查清的问题
1. **枚举的触发与代价（带 SMT）**：`isla-lib/src/smt/finite_domain.rs`（`Known`/`Bounded`/`Unknown`、结构识别、共享定义图、笛卡尔像、前缀索引）、`executor/symbolic_length.rs`、`executor/concrete_values.rs`（指令级候选汇合）、`executor/merge_enumeration/*`：在 **SMT 开启**时，识别/枚举是纯结构（零 Z3 查询）还是会发 Z3 check（例如候选逐个 `check` 可行性、`Bounded` 上界的逐项验证、见证/模型取值、`structural_bool` 之外的回退）？每个候选的代价（子帧复制、增量上下文 push/pop、断言重放、`DefineConst` 翻译与化简）。逐项列出每个环节的复杂度（候选数 N、前缀长度、定义链长度）。
2. **候选数的膨胀**：笛卡尔像（如 `(level+1)*size-1`：4×2，两个端点共享输入）在多个独立有限输入下会乘积增长（`slice-endpoints` 测试里出现 81 种结果的组合用例）。真实模型里有哪些位置会触发多少候选（引用 `translate-stats.md`、`result.md` 的统计、LOAD/STORE 日志里的 `symbolic_value_enumeration_summary` 的 calls/structural_candidates/model_candidates）？不加上限的前提下，什么情况会爆炸，现有共享/去重/惰性展开能否避免？候选汇合后"同结果合回"能否抵消每个候选的后续执行成本？
3. **带 SMT 时的具体风险**：(a) 每个候选作为一臂，臂条件进入 Z3 作用域，增量求解的 push/pop 与断言累积对 Z3 性能的影响（学习子句、`lazy_z3_scope`、`region_query` 辅助 solver）；(b) 候选守卫的析取/ITE 使后续 SMT 公式变大（`OR(g_i)`、选择树）是否拖慢 `check`；(c) 有限域识别需要读完整前缀事件，`fd-prefix` 增量索引是否带来额外内存；(d) `bv_rewrite` 与枚举的交互；(e) 与"Z3 超时 → 路径 dead + 退出码 66"语义的交互；(f) 无 SMT 与有 SMT 的行为差异是否可能导致"无 SMT 通过、有 SMT 变慢/超时"。
4. **数据**：已有的带 SMT 数据——`result.md` 的"按需求解重测"章节（`incremental` 下 LOAD 120/300/600 秒、STORE 120 秒的 Z3 check 次数/累计秒、PMA/PMP 查询中位数）、`merge-principle-audit.md` 的拒绝分布、`pmpcheck-cost.md` 的分账。用它们估计：枚举相关的额外 Z3 check 占比、候选带来的查询放大倍数；对比 `translateAddr@13` 在带/不带枚举时的行为。若数据不足，明确指出缺哪些测量以及怎么测（给出可执行的测量方案：计数器位置、日志字段）。
5. **结论与建议**：是否存在会随规模恶化的开销（给出最坏情形的复杂度和触发条件）；哪些是常数开销可接受；若有风险，给出**不引入探索限额**前提下的缓解方案（共享表示、惰性、缓存候选集、批量验证、按需化简等），并按优先级排序；需要实测验证的点列清单，供之后的带 SMT 长跑（任务 `smt-long`）对照。

## 规矩
单步 30 分钟无进展就停下写报告。汇报先结论后例子。
