# 简报 阶段 1：符号长度统一具体化入口 + 随臂增量有限域（通用机制，替代逐原语补丁）

## 背景与依据（必读，并对照源码核实，不照搬）
- 用户要求（2026-11-23）：不要再逐个原语修；符号长度的有限候选必须做成一等机制，同类原语一次性全部接入。
- 两份 carbon 设计：agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md（第 1–2 节 ArmFactStore / SymbolicScalarResolver / IncrementalChoiceDag，第 2.7 节可下线的个案清单）、carbon-fixedwidth-1.md（路线 B 第 2 节、阶段 1 第 172 行起）。其中数字与行号未全部核实，以源码为准。
- 已做的个案修复（要被统一入口吸收，行为不变）：zeros@0（01849c22 守卫投影 project_order_guard）、sail_ones/OperandBound、zero_extend@0（只看 transaction_conditions.last()）、CLINT 宽度转换（SignExtend(64,_) 形状特判）、read_mem_byte_count 联合推导。报告：result-zero-extend.md、result-ones-shift.md、result-within-clint.md、result-read-mem-bytes.md。最新阻塞：sail_mem_read@78 读长范围证明（65 个候选宽度中 36 个超出 RAM 范围，被 unknown_finite_domain 拒绝）。

## 要做的事
1. 盘点（只读，先做，写进 result-stage1.md）：所有“长度/位宽/下标/移位量/字节数是符号时需具体化”的原语与调用点（primop.rs、executor/symbolic_length.rs、primop_util.rs 的 length_bits->u32、memory 读写字节数、smt/finite_domain*），列表：原语→哪个参数→现在怎么求候选→是否按当前臂守卫剪枝→是否复用上界。
2. 统一入口 `SymbolicScalarResolver`（名字可调整）：固定四级管线：O(1) 结构化区间判界（structural_fits_i64 一类，必须排在全迹有限域之前；修正 integer_conversion_in_range 现在的快慢倒置，primop.rs 约 434–453 行）→ 当前臂已收窄的有限域（按完整 transaction_conditions 栈而非只看 last()）→ 延后区域按候选互补拆分或登记安全义务 → 即时模式模型查询；消费者（zero_extend 目标宽度≥源宽、read_mem 范围、subrange 端点等）把自己的约束作为参数传入。返回 Known/Bounded/Unknown（Unknown 带上一轮已合入的原因分类）。所有同类原语一次性接入，已有个案改走它，删除个案特判；Isla 对 Sail 模型通用，不得按函数名、PTE/MMU/CSR 特判。
3. 随臂增量有限域事实（ArmFactStore 的第一版）：普通断言基底缓存与事务守卫切换解耦（prefix_index.rs 约 180–186 行每次切换守卫全量清空 ProjectionCache 要改掉）；定义/分支守卫/断言推入时增量维护符号的区间与有限值集，随 SolverSavepoint 撤销；死臂提交向父层传播取反守卫；为 combined_values 预筛锚点相关断言；同源指令之间继承 OperandBound。区域合并与 RemoteArrival/SymRemap 跨线程导入时传递摘要。
4. 先解 sail_mem_read@78：由统一入口 + 消费者范围约束一并解决 36 个越界候选（当前臂守卫应能排除或拆分），不得以放宽 RAM 范围或忽略越界候选绕过。
5. TDD：为每类原语一个红测试，共用夹具生成器（长度由 level 经 ITE/乘法得出）；新旧结果等价对照（返回值、可达性、候选集不得变宽）；撤销/回滚/跨线程导入后事实不泄漏（死分支的值如 -9 不得回流）。开关：新机制先默认关（TOML/CLI），等价验证后评估默认开。
6. 验证：定向测试 + cargo fmt + release；LOAD 600 秒 `-T 64`（scheduler，public-Super-Server，RSS 64 GiB，外限只多收尾）：看 unknown_finite_domain 拒绝是否清零、FD 家族栈占比；然后 LOAD 1800 秒看是否出现完整 DAG（出现则 STORE 同样跑）。

## 约束
不加步数/嵌套/片段/域大小限制；Unknown/超时默认 panic/拒绝，不得当不可行；不改 Sail 模型；配置走 TOML/CLI 不用环境变量；中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果；结果写 result-stage1.md（先结论后例子）。
分支 perf/stage1-resolver-20261123，工作树 .worktree/isla-stage1-resolver-20261123，基于 isarch 当前 HEAD。并行的 P-E/Poison 任务改 region_merge/region_engine 一侧，你只改 smt/finite_domain*、primop*.rs、executor/symbolic_length.rs；确需碰共享文件时最小改动并列出行号。
