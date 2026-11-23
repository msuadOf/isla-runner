# 区域拒绝的回滚粒度与部分提交可行性（只读调查）

## 结论

当前实现不会在一般拒绝点提交区域前缀。最外层 `try_region` 为整个根区域建立一个
SMT 事务。区域内任意不可局部化的拒绝都会回滚该事务，丢弃该根中已建立的定义、约束、
事件、合并记录和缓冲的错误叶，然后从根分支按普通分叉重放。

例外只有两类，且都不是“在任意失败点提交前缀”。局部状态合并不兼容时，五种指定原因会
保留抵达共同出口的多个完整片段。可分段的根循环会先提交已完成的退出前沿，并把回边前沿
作为普通任务继续。这两种机制都要求已知的共同出口、完整守卫及成功的根出口认证。

因此，angr 式部分提交不能只把 `rollback_transaction` 改成 `commit_transaction`。它必须把
失败臂之前的合并状态变成普通执行状态，并显式发布其读取、写入、守卫、SMT 定义和记录。
第一步应只研究 `solver_unknown`，且仅在没有未认证延后义务时启用。区域内 `timeout` 不应
进入第一版：它来自逐路径 `--timeout`，保留原预算会立即再次超时，重置预算会改变用户定义
的逐路径上限。

本报告只读取源码与既有日志。未运行 cargo、isarch 或 scheduler，未计算哈希，未修改源码、
配置或已有文件。

## 1. 当前拒绝回滚到哪里

### 总体边界

普通符号 `Jump` 在 `executor.rs` 调用 `try_region`。`try_region` 在
`region_merge.rs` 创建根 SMT 事务，并在成功时才提交或发布片段。失败分支统一执行
`solver.rollback_transaction(tx)`。最外层把失败映射为 `RegionResult::Rejected`；
`executor.rs` 随即在原始分支点建立普通 fork。因此回放起点是**根区域入口的原分支**，
不是发生拒绝的 PC。

嵌套区域不单独降级为普通执行。嵌套拒绝沿 `advance_arm` 返回给父区域，父区域再把它
视为臂失败，直至最外层根事务回滚。因此“只丢最内层区域”不是当前一般行为。

下面的表按实际处理方式列出 `SpeculativeRejectReason` 的全部取值。表中“根回滚”均指
已运行的根会撤销；若原因发生在区域识别或预检阶段，尚未创建事务，因而没有前缀可丢。

| 原因 | 主要触发位置 | 当前保留／丢弃 |
| --- | --- | --- |
| `solver_unknown` | `region_merge::feasible`、出口义务／出口认证；`region_engine::close_arm`；`symbolic_length` | 根回滚。已合并子区域、其 ITE、事务事件和未发布错误叶均丢弃。 |
| `symbolic_assertion` | 延后义务失败、悲观断言、重放入口 | 根回滚；最外层还设置 `region_replay`，使重放到共同出口前关闭自适应合并。 |
| `smt_error`、`timeout` | 执行臂或状态合并返回 `ExecError::Smt`／`ExecError::Timeout` | 根回滚。`timeout` 是路径执行错误，不是区域专属预算。 |
| `no_join`、`has_back_edge`、`exception_check`、`region_escaped` | `region()` 的静态区域识别，或 `step`／`close_arm` 发现离开共同区域 | 入口拒绝时没有前缀；运行中发生时根回滚。 |
| `stack_escaped`、`step_budget`、`nesting_limit`、`fragment_limit` | `step` 的栈／区域步数检查；`try_region` 深度门；局部片段增长计数 | 根回滚。步数预算只限制一次合并尝试，不保存已走前缀。 |
| `state_effect`、`unknown_extern`、`recursive_effect`、`callee_state_write` | `preflight`、函数效果摘要、区域内全局状态写入检查 | 根回滚；外部或不可回滚效应不会被提交。 |
| `register_read_after_write`、`repeated_register_write`、`register_read_write` | `AccessLog::record_read`、`record_write` 的严格事件规则 | 根回滚。读取／写入顺序未被降级为普通事件。 |
| `register_sequence`、`relaxed_register`、`incompatible_state`、`union_payload`、`loop_history_mismatch` | `prepare_state` 的状态、寄存器顺序、载荷与循环历史合并 | 在共同出口的局部 join 可变成 `Separate`：保留每个已到出口的片段和已成功的子合并；否则根回滚。 |
| `depth_mismatch`、`sampling_state` | `prepare_state` 的执行限制状态与采样寄存器检查 | 根回滚。 |
| `policy_off` | 嵌套区域遇到 `MergeMode::Off` | 根回滚；`Force` 模式直接强制失败。 |
| `symbolic_jump`、`monomorphize`、`expression_retry`、`unary_retry`、`binary_retry`、`variadic_retry`、`special_call_retry` | `branch_decision`：区域内需要普通 fork 或原语重试 | 根回滚，再由普通执行完成原先的 fork／重试。 |
| `integer_conversion`、`retry_condition`、`symbolic_value_enumeration`、`retry_operand` | `symbolic_length.rs` 与 `concrete_values.rs` 的具体化、枚举和候选重试 | 根回滚；外层普通执行承担枚举或重试。 |
| `announce_pc`、`interrupt`、`zero_instruction`、`limit_sampling`、`limit_truncation` | `executor.rs` 的通知、interrupt、零指令和执行限制分支 | 根回滚；普通路径随后按原限制策略处理。 |
| `assume`、`assert`、`arbitrary`、`exit` | `executor.rs` 中不能在推演内直接完成的 IR 控制动作 | 根回滚；普通执行保留原有控制语义。 |

`incompatible_state`、`union_payload`、`register_sequence`、`relaxed_register` 和
`loop_history_mismatch` 是唯一由 `is_join_rejection` 认可的局部 join 拒绝。`finish_arrivals`
经 `join_groups` 把已经到达同一出口的臂分组。每组保留自己的守卫、逻辑臂和合并历史；
根随后由 `publish_join_groups` 在这些守卫下提交并派发普通任务。它不适用于
`solver_unknown`、`timeout` 或尚未抵达共同出口的失败臂。

失败臂中的 `ArmErrorSink` 也不会越过祖先拒绝。它只在根事务成功、且出口认证完成后才
由 `publish_arm_errors` 发布。故一般根回滚同时撤销该区域尚未发布的错误叶。

## 2. 已有的提前／部分提交机制

现有机制覆盖的是边界已知的片段，不覆盖任意错误点。

| 机制 | 代码与条件 | 已覆盖的情形 | 不覆盖的情形 |
| --- | --- | --- | --- |
| 局部 join 分组 | `region_engine::finish_arrivals`、`join_groups`、`publish_join_groups` | 多个到达同一共同出口的片段无法彼此合并时，保留可合并组和独立组。 | 臂在到达出口前的 `solver_unknown`／`timeout`。 |
| 循环分段 | `region_merge::execute_loop_region` 的 `can_segment`、`loop_segment`、`GuardedExits` | 最外层、自适应、无控制流限制的有环函数出口区域；已完成退出前缀经认证后提交，继续前沿作为普通任务。 | 无环区域、嵌套区域、任意失败 PC、未认证义务。 |
| 迭代前缀折叠 | 同一循环中的 `finish_region`、`compact_region_query_prefix` | 一轮的退出与继续边界已知时，压缩守卫前缀并继续区域合并。 | 失败时保留任意中间状态。 |
| 延后义务 | `defer_range_proofs`、`defer_ctor_checks` 与 `check_deferred_assertions` | 把可表达的范围／构造子安全检查延后到根出口认证。 | 把 Unknown 当成已证明，或在义务未核验时提交。 |
| 错误叶 | `advance_arm`、`publish_arm_errors` | 配置允许时，保存带完整到达守卫的执行错误叶。 | 求解器 Unknown、timeout 和一般区域拒绝的前缀提交。 |

这些机制说明当前系统已有“已认证边界后发布多个普通前沿”的基础设施，但没有“任意拒绝
点的前缀封口”接口。特别是 `publish_join_groups` 的前提是根事务已经通过出口认证，不能
直接复用来发布 Unknown 之前的半个区域。

## 3. 部分提交需要的改动与不变量

### 需要固化的状态

在切点提交的不是单个 `LocalFrame`。至少需要同时固化以下对象：

1. 切点前的 `LocalFrame`：PC、变量、寄存器、内存版本、调用栈、路径签名和执行限制状态。
2. 到达守卫：根分支守卫和所有已合并的内层守卫必须继续约束普通后继。
3. SMT 前缀：已定义符号、断言、逻辑臂及可回滚内存事件必须从根事务转为普通检查点。
4. `AccessLog`：读足迹、读守卫、初值、写集合、写顺序和全局状态模式。现有根提交才会发布的
   读写事件，不能在切点静默丢失。
5. 延后义务与错误叶：义务要么在切点证明，要么作为普通路径可再次认证的对象保存；缓冲错误叶
   只能在其守卫和检查点可验证时发布。
6. `region_merge_records` 与逻辑臂：需要有“部分区域封口”记录，或明确记录为普通前缀；不能
   伪造一个未发生的 `Fork`／`Merge`，也不能让 cache、DAG 或 judge 看到悬空父记录。

### 建议的最小范围

第一版只研究以下严格子集：

- 原因只允许 `solver_unknown`。
- 仅最外层根区域，且失败臂已有可冻结的普通执行帧。
- 切点前没有待认证的延后义务、未发布的错误叶或未能投影的读取／写入事件。
- 不处理内存写、外部效应、循环分段和嵌套区域；这些条件任一不满足时保留现有整根回滚。

这不是说 `solver_unknown` 已经可以安全提交。它只是最小、可回退的研究面。当前
`solver_unknown` 常出现在分支可行性或范围检查；若检查本身是切点唯一的可行性证据，
部分提交还必须让后续普通执行按原 `on_unknown` 策略重新处理，而不能把 Unknown 当作 SAT。

### 预计热点

| 热点 | 需要增加的职责 |
| --- | --- |
| `executor/region_engine.rs::advance_arm` 与 `close_arm` | 区分可切开的 `solver_unknown` 和普通错误；返回携带失败帧、逻辑臂和切点信息的内部结果，而不是立刻把它变成根错误。 |
| `executor/region_merge.rs::try_region` | 在根事务回滚前接收该结果；把仍未开始的兄弟臂和失败臂转换为普通前沿。不能继续返回简单的 `Rejected`。 |
| 新的 `commit_partial_prefix` 边界 | 把切点前事务效果、读取／写入、守卫、路径统计及记录变成可恢复检查点；复用已认证组发布的顺序，但不伪造完整区域合并。 |
| `AccessLog` 与事件发布 | 增加按单一前缀守卫发布读写事件的接口。现有 `publish_register_writes` 只处理写；读取和内存记录也必须保留。 |
| `smt/deferred_assertions.rs` 与事务接口 | 在提交前检查义务是否为空或可证明；不能把区域专用延后查询留在普通执行中而失去认证入口。 |
| `region_merge_records`、DAG／缓存输出 | 明确部分封口的记录形状及父子关系；拒绝把半段记录标成完整 `Merge`。 |
| `config/path_merge.rs`、`execution_limits.rs` 与 CLI | 增加默认关闭的明确开关，例如 `partial_commit_solver_unknown`；没有旧字段兼容和环境变量。 |

### 必须保持的不变量与风险

| 不变量 | 失败后果 | 最小防线 |
| --- | --- | --- |
| 每个普通后继保留原到达守卫和 SMT 前缀。 | 可达集合扩大或丢失。 | 在切点检查点上重放普通 fork，与完全普通执行逐终态比较。 |
| 所有延后义务在发布前已证明，或仍有等价认证入口。 | 把未证明安全条件当作真。 | 第一版要求义务为空或认证通过；Unknown 时回退整根。 |
| 读足迹、读守卫、寄存器写和内存事件完整且顺序正确。 | judge 观察到错误前态依赖或错误状态。 | 比较事件序列、前后态及单臂读取夹具。 |
| 合并记录形成闭合 DAG。 | cache／诊断引用悬空记录，或把普通分叉误写成合并。 | 新增部分封口记录类型和 DAG 完整性测试。 |
| 路径预算不重置。 | 同一 `--timeout` 的语义被改变，吞吐数字不可比较。 | v1 不处理 `timeout`。 |
| 局部事务只在所有可见效果可发布时提交。 | 未发布错误叶或内存效应丢失。 | v1 拒绝错误叶、内存写和嵌套区域。 |

最小第一步应是先增加不改变默认行为的“可切点审计”：在 `solver_unknown` 到达
`advance_arm` 时记录义务数、读写足迹、内存写、嵌套深度、缓冲错误叶和候选 PC。再用一个
只覆盖无义务、无内存写、最外层的单元测试固定可提交子集。完成该分类后，才实现
`commit_partial_prefix` 与普通前沿发布。这样可以避免把现有循环分段机制误用于不具备
完整出口认证的中间状态。

## 4. `pt_walk` 的四组 timeout

`result-full1h-attr.md` 的 353 个 timeout 臂拒绝中，`pt_walk` 四个站点各出现 82 次。
它们属于同一批 14 个 `timeout_region` 根内部的臂拒绝，不是 328 个独立最终路径。该场
最终有 28 条 `timeout_final`，它们是 14 个根在 `translateAddrWithPBMT:14` 和 `:16` 的
两个后继投影。

这四组 timeout 是**逐路径活动时间预算**，不是 `region_step_budget`，也不是区域专属
wall-clock。证据链如下：

- `isarch_main.rs` 将 `--timeout 3600s` 解析为秒数；执行器以它创建 `PathTimeout`。
- `PathTimeout::timed_out_with` 比较该路径的 `active_wall` 与同一个 duration。
- `run_loop_inner` 在每条 IR 指令前检查该值；若帧仍有 `region_execution`，诊断事件名为
  `timeout_region`，随后返回 `ExecError::Timeout`。
- `try_region`、`execute_region` 和 `execute_loop_region` 只是透传同一个 `PathTimeout`；
  `path_merge` 配置中不存在独立的区域 wall-clock timeout。`step_budget` 是另一项可选的
  IR 步数限制。

区域内触发时，`close_arm`／`advance_arm` 回滚当前臂事务并向外返回 `Timeout`；根
`try_region` 随后回滚根事务。故这确实是报告中 99.75% 已走 IR 步被回滚的直接代码机制。
不过它不是“SMT 单次 timeout”：该场 28 条最终路径的 SMT 总占比只有 0.25%，而路径预算
在解释器、合并和求解器设置的累计工作后耗尽。

它也是第一版不处理 `timeout` 的原因。若部分提交保留原 `PathTimeout`，普通后继在下一个
安全点仍会到限；若从切点新建 3,600 秒预算，则一条原路径可无限串接新预算，改变现有
`--timeout` 的含义。要支持 timeout，必须先单独定义并验收“区域片段预算”的产品语义，不能
把它混入 `solver_unknown` 的局部回退。

## 依据与范围

- 当前源码：`isla-lib/src/executor/region_merge.rs`、`region_engine.rs`、`symbolic_length.rs`、
  `executor.rs`、`executor/path_timing.rs`、`executor/speculation.rs`、
  `config/path_merge.rs`。
- 运行证据：`result-full1h-attr.md`，其中受测运行使用 Isla `584bc535`、T32、
  `--timeout 3600s`。本次只读源码工作树与该运行版本可能不同；上述日志数字只用于说明
  timeout 的现象和口径，不用来声称当前源码已实现部分提交。
- 未运行探针，因此用户补充的 `-T 64` 要求不适用。
