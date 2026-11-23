# 给 agy carbon：从“逐点修复”转向通用机制（只读设计，不改源码）

用户担心：这两天的改动多是针对具体卡点的绕过式优化，而不是增强 path merge 的通用能力。请你独立评估并设计。

## 先读
- agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/ 下的 result-fd-project.md、result-fd-project2.md、result-ones-shift.md、result-zero-extend.md、result-within-clint.md、result-errleaf-replay.md、result-load-1800.md、result-review-capability.md、result-review-pmp.md，以及 STATUS.md 的 T1 一节。
- 源码：isla/isla-lib/src/smt/finite_domain.rs 及 finite_domain/、isla/isla-lib/src/executor/symbolic_length.rs、primop.rs（zeros/ones/zero_extend/read_mem_byte_count 的符号长度处理）、executor/region_merge.rs。

## 事实
过去几天依次出现的热点：pmp 的 signed 比较、project_finite_values、切片边界 finite_domain、zeros@0、zeros(shift)@sail_ones、zero_extend@0、within_clint@17 宽度转换、read_mem_byte_count 的联合有限域。几乎每一处都是“符号位宽/长度需要有限候选集，Isla 的有限域推导太宽或太慢”，每次靠针对该原语的候选收紧或缓存解决，随后下一处又冒出来。

## 请回答并设计（先结论后细节，中文）
1. 这些修复里哪些已是通用机制（可复用于任意 Sail 模型），哪些是针对具体原语/模型函数的个案？列表给出。
2. 抽象出共同的缺失机制：例如“有限域作为随臂携带的单调事实”（区域入口、分支、断言时增量更新，而不是每次查询从全部断言重推）、“长度类符号的统一入口：对任意需要具体长度的原语，由守卫条件自动剪掉不可达候选”、“联合推导的增量缓存与失效规则”。给出数据结构、核心步骤、不变量、与 region 合并/回滚/并行臂（SymRemap/RemoteArrival 导入）的交互、复杂度、边界和反例风险、迁移路径（旧个案修复可以被它替代的清单）。
3. 同时评估 path merge 本身能力的缺口（例如整根拒绝回滚、循环形状、嵌套并行），指出哪些比继续修有限域热点更值得先做。
4. 给出一个分阶段落地顺序和每阶段的可验证指标（用 LOAD/STORE 长根的墙钟与热点家族占比）。

## 约束
不加步数/嵌套/片段/域大小限制；Unknown 与超时默认 panic/拒绝；不改 Sail 模型；Isla 通用（对 Sail 模型不特化，不硬编码 PTE/MMU/CSR/函数名）；配置走 TOML/CLI；默认关开关先行；不运行 cargo，不修改任何源码。

## 输出
只写 agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md（唯一允许写的文件）。
