# 嵌套层局部化的行为核查（只读 review，astra，2026-11-24；会话为只读，正文由 Claude 从其最终回复原样落盘）

**内层退化后，外层可以重新判断并成功合并，但只覆盖部分拒绝原因。外层会跨臂分组，未保证路径数最少。** 当前源码下，三个到达项就能构成反例：同一批状态可以合成一组，现有算法会留下两组。

审查版本为 Isla `e7c88a402514ed731a4664b812a3d61b80c4e2d3`，与父仓固定版本一致。本次只读源码和测试，未运行 cargo、isarch 或后台进程。**结果文件未落盘**：会话的文件系统权限为全盘只读，指定的 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nested-localization-review.md` 也受此限制。完整报告如下。

## 1. 内层退化后，外层能否继续合并

| 核查项 | 判定 | 当前行为与边界 |
|---|---|---|
| 内层在共同出口遇到状态不兼容 | **已实现，有条件** | 可局部保留的原因有五种：`incompatible_state`、`union_payload`、`register_sequence`、`relaxed_register`、`loop_history_mismatch`。在允许分组的 Adaptive 嵌套汇合中，已走到出口的片段保留各自状态，恢复父区域上下文，继续向外层出口执行。子事务的成功结果留在父事务里。相同标签若产生在臂执行中，则不能仅凭标签进入这条路径。[region_engine.rs:289](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:289) · [region_engine.rs:336](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:336) · [region_merge.rs:834](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:834) |
| 内层分支遇到未判定或 Z3 限额 | **部分** | 有两个入口。① 查询分支真假时，若当前已在祖先区域内，且原因命中开关，保留当前臂事务，直接从目标 PC 和落空 PC 建立两个片段。② 若已经进入子区域，只有子事务确已回滚、且传出的原因命中开关，才从原内层分支的两个后继重走。重走后仍可能再次拒绝。简报中的函数在当前 HEAD 名为 `separate_nested_branch`。[executor.rs:2515](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:2515) · [region_merge.rs:562](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:562) · [region_merge.rs:882](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:882) |
| 外层把两个片段当作普通到达项重新判断 | **已实现** | 父组织者用 `ReadyFragments` 接住片段。每个片段在自己的完整守卫和逻辑臂下运行，活片段按逻辑分支下标收齐，再按 `(外层臂号, 片段号)` 交给同一个 `JoinPlan`。`prepare_state` 重新检查当前出口、函数及调用延续、内存版本、执行限制、活跃槽、寄存器和访问次序。内层曾经冲突的值，到外层时若已被覆盖或可安全丢弃，外层就可能合成一条。[region_merge.rs:1231](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1231) · [region_merge.rs:1415](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1415) · [region_engine.rs:696](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:696) |
| 任意结构、效应、预算拒绝都可在内层退化 | **未实现** | `no_join`、不支持的 `has_back_edge`、`exception_check`、静态效应或缓存拒绝，以及准入时的 `nesting_limit`，均不满足“本层事务已回滚”的条件。执行中逃出区域或栈、步数或片段配额耗尽、禁止的状态效应、未处理的重试，以及汇合时的 `depth_mismatch`、`sampling_state`，也没有通用的局部出口。未被专门路径处理的错误逐层上传，已打开的 Adaptive 根事务回滚，通常由原根分支普通重放。根准入拒绝发生在开事务之前。Force 的未处理拒绝走强制失败。[region_merge.rs:342](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:342) · [region_merge.rs:664](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:664) · [region_merge.rs:994](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:994) |
| 外层仍有不兼容项时保留已成功的组 | **部分** | 普通 Adaptive 根有三个以上到达项时，可以保留多组，按各组守卫及逻辑臂投影发布。普通根只有两项且互不兼容时，通常整根回退。消费者拆分另有保留入口。每次保留多组都要扣片段配额，配额不足仍会拒绝。[region_engine.rs:336](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:336) · [join_groups.rs:261](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:261) · [region_merge.rs:1077](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1077) |

**开关范围。** 五个开关均默认关闭，逐项对应如下。`path_timeout` 是整条路径活动墙钟到限，与单次 Z3 查询超时分别处理。`exit_unsat`、符号断言、状态冲突、结构与效应拒绝也都不命中这些开关。对已归属到单条路径的原始 Z3 失败，还可能先按运行策略丢弃该路径或 panic，因此不能从日志里的原因名直接推出发生了整根回滚或局部重走。[speculation.rs:77](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/speculation.rs:77) · [path_merge.rs:156](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config/path_merge.rs:156) · [region_merge.rs:244](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:244) · [solver_failures.rs:62](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/stats/solver_failures.rs:62)

| 原因 | 对应开关 |
|---|---|
| `unknown_finite_domain`，有限域候选不足 | `partial_commit_finite_domain` |
| `unknown_z3`，Z3 未判定 | `partial_commit_unknown_z3` |
| `z3_timeout`，Z3 查询超时 | `partial_commit_z3_timeout` |
| `z3_resource_exhausted`，Z3 资源耗尽 | `partial_commit_z3_resource_exhausted` |
| `unknown_deferred_mode`，延后或无 SMT 模式限制 | `partial_commit_deferred_mode` |

**守卫、义务和错误叶如何保留。** 设进入内层时的守卫为 `G`，分支条件为 `c`。重建的片段分别携带 `G ∧ c`、`G ∧ ¬c`，各有一个挂在原父臂下的新逻辑臂。父组织者为每个片段开带守卫的保存点。折叠两个到达项时用左项守卫选择状态，用两项守卫的析取表示合并后的到达域，并关联两个来源逻辑臂。[region_engine.rs:25](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:25) · [region_merge.rs:1240](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1240) · [join_groups.rs:31](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:31) · [region_engine.rs:553](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:553)

子事务回滚会恢复声明，截断本层新增的延后义务、输入事实和分支事件，保留父保存点之前的内容；全局枚举类型定义有明确的保留规则。本层缓冲的错误叶在重建时丢弃，由重走重新产生。成功的子层才向父层移交错误叶。错误叶按独立快照和完整守卫处理，不进入正常到达项分组。延后模式下，最外层先查义务，再按需查正常出口。根认证拒绝仍可撤销所有正常组；正常域为 UNSAT 且有待发错误叶时，代码另有保留错误叶的分支。[transaction.rs:309](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/transaction.rs:309) · [region_merge.rs:782](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:782) · [region_merge.rs:900](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:900) · [region_merge.rs:1017](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1017)

## 2. 外层能否得到最少路径数

| 核查项 | 判定 | 源码结论 |
|---|---|---|
| 跨内层片段、跨外层臂合并 | **已实现** | 三项以上直接进入 `partition`，每个新成员都可以尝试已有组。来源臂号决定规范顺序，不限制组成员必须同侧。[join_groups.rs:191](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:191) · [join_groups.rs:248](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:248) |
| 相同到达集合和来源坐标得到稳定顺序 | **已实现** | 先按来源坐标排序。严格模式再优先处理 `vars`、`lets` 中**顶层**符号整数槽较多的帧，同分沿用规范顺序。单纯改变栈或 FIFO 弹出次序不会改变固定来源树的排序。[join_groups.rs:193](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:193) · [region_merge.rs:1283](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:1283) |
| 得到全局最少组数 | **未实现** | 算法依次试“已有组的合并状态＋新成员”，第一次成功就停止。如果全部失败则新建组。此后没有旧组之间的再次试合，也没有回溯或最优性检查。分到多个组本身不会漏输入，但会增加后续需要分别执行的路径。[join_groups.rs:209](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:209) |

**当前 HEAD 的最小反例。** 关闭 `merge_concrete_values`。同一外层出口有三个守卫互斥的正常到达项，其他状态、读写历史及限制状态均相同。一个仍活跃的结构体只有字段 `k`。按来源坐标，三项的 `k` 依次为 `I64(3)`、`I64(7)`、符号整数 `x`，其中 `x` 的 SMT 表示为 BV64。把整数放在结构体内很重要：当前优先排序只识别顶层 `Val::Symbolic`，三个结构体的优先级相同。历史报告里的裸整数 `3,7,x` 已受当前排序优化，不能直接用作反例。[join_groups.rs:195](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:195) · [region_engine.rs:881](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs:881)

| 折叠顺序 | 结果 |
|---|---|
| 当前顺序 `3, 7, x` | `3` 和 `7` 是不同具体 I64，试合失败，建立两组。`x` 加入第一组，字段变成符号条件值。第二组不再被尝试，最终 **2 组**。 |
| 可行顺序 `x, 3, 7` | `x` 与 `3` 先合成 BV64 条件值，结果仍可与 `7` 合并，最终 **1 组**。 |

结构体字段递归使用同一套严格合并规则；同宽的符号整数与具体整数可以生成 ITE，两个不同的具体 I64 则拒绝。这个例子只需改变折叠顺序，不需改变值表示或放宽状态检查。两个到达项只有一对，三个是这种“先建两组、后来有成员能把两组连起来”的最小规模。这里是源码推导，未运行夹具。[primop_util.rs:999](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/primop_util.rs:999) · [primop_util.rs:1039](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/primop_util.rs:1039) · [primop_util.rs:527](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/primop_util.rs:527)

**最坏路径数。** 对一次允许保留多组、配额充足的汇合，`n` 个正常到达项最多留下 **`n` 条正常路径**。严格模式下 `n` 个不同具体 I64 就能达到；两两试合全部失败时共有 `n(n−1)/2` 次尝试。还可以让多余路径随 `n` 增长：把反例扩成 `n−1` 个互异具体字段值，最后放一个符号字段，当前算法留下 **`n−1` 组**，符号字段先折叠则只需 **1 组**。这两个界都只计算本次出口，错误叶和后续分叉另计。[join_groups.rs:209](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine/join_groups.rs:209)

## 已有测试与缺口

以下是当前测试源码中的断言，本次未复跑。

| 已有测试 | 已覆盖的行为 |
|---|---|
| 嵌套 LOAD 形状、三层嵌套、跨调用、两类状态拒绝 | 比较普通分叉与合并后的路径语义。LOAD 形状要求 16→1，三层形状要求 5→1，并核对内层拒绝与祖先提交。字符串状态冲突和 union 载荷冲突都有独立断言。[nested_merge_failure_tests.rs:198](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:198) · [同文件:255](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:255) · [同文件:312](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:312) |
| 有无祖先、立即检查与延后检查 | 独立根失败时保留两条完成路径；套一层祖先后要求外层成功。两种出口检查模式各有夹具。[nested_merge_failure_tests.rs:390](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:390) · [同文件:420](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:420) |
| 局部 `unknown_z3`、根出口失败与开关映射 | 嵌套分支查询注入未判定后，开关开启的夹具要求两个组织者均为 3→1，并保留根记录。另有路径丢弃、panic、根义务未判定后重放、根 `exit_unsat` 恢复入口的测试。配置测试逐项检查五个开关独立生效。[nested_merge_failure_tests.rs:461](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:461) · [同文件:515](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:515) · [同文件:562](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs:562) · [region_merge_tests.rs:5952](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_merge_tests.rs:5952) · [config.rs:2755](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config.rs:2755) |
| 分组守卫、寄存器轨迹、义务与错误叶 | 四个叶子按值分别要求 4→1、4→2、4→4，比较守卫和寄存器轨迹。另有先前义务在后续死臂关闭后仍生效、错误叶按完整守卫认证和祖先回滚的夹具。[region_merge_tests.rs:391](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_merge_tests.rs:391) · [同文件:481](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_merge_tests.rs:481) · [region_engine_tests.rs:27](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_engine_tests.rs:27) · [region_merge_tests.rs:6081](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_merge_tests.rs:6081) |
| 固定来源树的排列测试 | 裸整数、union 和五个字符串的夹具打乱到达顺序，但保留每个叶子的来源坐标，检查分组稳定且可实际构造。这能验证调度顺序稳定，不能验证组数最优。[region_join_plan_tests.rs:17](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_join_plan_tests.rs:17) · [同文件:93](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/tests/region_join_plan_tests.rs:93) |

## 补齐建议

1. **先补“子事务已经执行过，再回滚重走”的端到端用例。** 目前最直接的 `unknown_z3` 正例注入在分支查询处。另一个入口应在子层已经产生读事件、延后义务和待发错误叶后注入拒绝，核对重走后每项只出现一次、仍归属正确守卫、祖先记录仍可提交。其余四个开关可复用同一夹具，增加一个 `fragment_limit` 反向对照。配置映射测试无法替代这项验证。
2. **扩展结构拒绝时，先限于能在祖先事务内完整重走的分支。** 可先选一个内层没有独立共同出口、但两个后继都能受祖先区域约束并到达外层出口的例子，沿用现有双守卫、逻辑臂和片段配额。遇到不可回滚效应、栈逃逸或原路径预算耗尽，应保留已有处理。根出口认证失败涉及整根义务和错误域，不能只发布已有正常组。
3. **分组值得改进，首选小范围重试。** 先把上述结构体三项加入 `region_join_plan_tests`。当新成员使某个组从具体值变成能容纳更多值的符号表示时，以固定顺序重试该组与旧组，复用现有纯计划和 `prepare_state`，只构造最终批准的折叠。这就能修复 `n−1` 对 1 的例子。按状态等价类分桶适合已有证明的等价关系；这里 `3` 可与 `x` 合并、`x` 可与 `7` 合并、`3` 与 `7` 直接冲突，兼容性不传递。若以后把“严格最少”列为验收条件，建议先用小规模穷举所有合法折叠顺序作为测试对照，明确启发式仍会多留哪些路径。
