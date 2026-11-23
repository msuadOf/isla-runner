# 简报 阶段 1b：运行中拒绝的局部化（P-E）+ 构造子内 Poison 槽位合并

## 背景（必读并对照源码核实）
- 审查缺口 1：result-review-capability.md 第 65 行附近；carbon 设计 agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md 第 3 节 P1（其中 126 次 union_payload 与 398.9s 数字未核实，先自己统计）。
- 现状：partial_commit_{finite_domain,z3_timeout,z3_resource_exhausted,unknown_z3,deferred_mode} 只在嵌套层、默认关；retry_operand、symbolic_value_enumeration、动态暴露的 state_effect、最外层根的 unknown_deferred_mode（LOAD 后继 task 276/279 在 set_X@31 被拒，见 result-within-clint.md 第 54 行）仍 `solver.rollback_transaction` 整根回滚，丢掉数百秒已算工作。
- Poison：pt_walk 内成功构造子的嵌套字段一臂为未初始化 Poison、另一臂为符号值，union_payload 合并拒绝产生 Separate 多片段，后续工作量乘以片段数（merge_poison_slots 默认已开，但嵌套载荷未递归消解）。

## 要做的事
1. 局部化拒绝：把尚未产生不可回滚外部效应前的 retry_operand / unknown_deferred_mode / unknown_finite_domain 等拒绝，统一走“回滚该子层保存点，在父臂拆为互补双片段并在局部具体化分叉”，不炸毁祖先事务；最外层根在已完成若干子合并、当前无未决延后安全义务（或先在切点执行一次 check_deferred_assertions 通过）时，提供 commit_verified_prefix：把切点前已合并帧与事件固化为普通检查点，从失败 PC 按普通分叉继续，不退回根入口重算。逐路径 path_timeout 严禁走此切点重置预算。unknown 类原因仍须在最终结果里报告（保留错误叶或诊断），不得当成功。开关默认关，按类别可配（沿用已有 partial_commit_* 命名风格）。
2. Poison 载荷递归合并：单侧有效初始化时取已初始化侧（受对应构造子活跃域约束），递归处理嵌套结构体字段；红测试用小夹具复现 pt_walk 的 ppn 字段形状。
3. 测试：红测试先行，等价对照（与关闭合并的返回/寄存器/RAM/事件关系，用 equivalent_paths）；失败注入（构造一个未覆盖原语触发 unknown_deferred_mode，断言只局部化而非整根归零）；回滚后事件/事务一致。
4. 验证：定向测试 + cargo fmt + release；LOAD 600 秒 `-T 64`（scheduler，public-Super-Server，RSS 64 GiB，外限只多收尾）：统计 union_payload 局部拒绝次数、整根回滚次数前后对比。

## 约束
不加限制；Unknown/超时默认 panic/拒绝；不改 Sail 模型；中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果；结果写 result-stage1b.md（先结论后例子）。
分支 perf/stage1b-pe-poison-20261123，工作树 .worktree/isla-stage1b-pe-poison-20261123，基于 isarch 当前 HEAD。并行的阶段 1 统一入口任务改 smt/finite_domain*、primop*.rs、symbolic_length.rs；你改 region_merge.rs、region_engine*、merge 的 Poison 合并相关，共享文件最小改动并列出行号。
