# 给 agy carbon：符号长度“输入输出定长、中间过程变长”的通用解法（只读设计，不改源码）

## 用户的观察（2026-11-23）
合并路径后，页表遍历里的 level 变成符号，由它算出的位宽（如 shift = level*9；mask = ones(shift)；wide = zero_extend(mask, sv_width - 12)）也成符号。用户的看法：这类似一个算术问题——从这一块的输入输出看，它其实是定长操作（输入是定长位向量、输出是定长位向量），只是计算过程中出现了变长操作。请想一想是否有通用解法，不靠“枚举每个可能长度、逐个走分支”。

## 要你回答并设计（先结论后细节，中文）
1. 通用思路：例如把变长位向量表示成“最大宽度的定长位向量 + 符号长度 + 掩码”，让 zeros/ones/zero_extend/sign_extend/truncate/移位/subrange/append/read_mem 字节数等原语在 SMT 层以算术方式表达（ITE、位掩码、移位），长度仍为符号，不必具体化；仅在长度真正流入无法表示的地方（例如 IR 要求具体宽度的声明、内存访问的字节数）才具体化，并且那时用有限域/守卫剪枝。评估这样做的可行性、正确性（位宽语义：高位清零、符号扩展、截断）、与 Isla 现有 IR 类型（Ty::Bits(n) 必须是具体数）的冲突点以及怎么在不改 Sail 模型的前提下接入。
2. 退一步的方案：不改表示，但做“长度类符号的统一入口”——由当前臂守卫剪掉不可达候选，并且推导增量、随臂携带。比较两条路线的复杂度、风险、收益。
3. 从最终输入输出定长出发：是否可以在区域级别做“摘要”——把含变长中间量的子计算（例如 add_to_TLB 里 levelMask 构造）视为对定长输入输出的函数，用 ITE 汇合各候选（每个长度只算一次），而不是让每个候选各自展开后续执行？说明何时可行、何时不行（例如长度流入内存访问、循环次数）。
4. 给出分阶段落地：第一阶段能最快消除 LOAD/STORE 长根里 unknown_finite_domain 与联合有限域热点的做法；之后的通用化路径。每阶段给可验证指标。

## 材料
- agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/ 下 result-zero-extend.md、result-ones-shift.md、result-within-clint.md、result-fd-project2.md、result-stall2-sample.md。
- 源码：isla/isla-lib/src/primop.rs、executor/symbolic_length.rs、smt/finite_domain.rs 与 finite_domain/、smt/no_smt.rs；模型 sail-riscv 的 pt_walk / translateAddrWithPBMT / add_to_TLB（只读）。

## 约束
不加步数/嵌套/片段/域大小限制；Unknown 与超时默认 panic/拒绝；不改 Sail 模型；Isla 对 Sail 模型通用，不硬编码函数名；配置走 TOML/CLI，开关默认关；不运行 cargo，不修改任何源码。
## 输出
只写 agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-fixedwidth-1.md（唯一允许写的文件）。
