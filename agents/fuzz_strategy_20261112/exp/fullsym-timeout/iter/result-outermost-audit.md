# 最外层区域与事务深度审计

基线为独立 Isla 工作树 `e7c88a40`。外层区域、最外保存点、实际调用层和诊断根分别承担不同职责。最需要相对化的是区域产物交给哪个组织者、远端臂导入导出的事务所有权，以及由谁认证延后义务。确实改写主求解器、已发布迹或向普通调度器发任务的边界，仍需独立检查发布前提。

下表行号均取自 `e7c88a40`，文件路径相对于 Isla 仓库的 `isla-lib/src/`。检索了 `nested`、`!nested`、`nested ||`、深度和 0／1 的比较、`transaction_depth`、`grouped_root`、`最外层`、`outermost`、`[root]`、`savepoints.as_slice`，并补查父状态、逻辑臂、提交和检查点入口。原始命中见指定工作树 `.worktree/isla-stage1b-pe-poison-20261123/artifacts/audit/` 的 `baseline-outermost-grep.txt`、`baseline-relative-context-grep.txt`、`baseline-full-rust-grep.txt`、`baseline-publication-calls-grep.txt`。以下为基线静态核查，工作树的相同词项复查见 `candidate-outermost-grep.txt`。

## 区域组织、汇合和退出

| 基线位置 | 守护的不变量 | 结论与处理依据 |
| --- | --- | --- |
| `executor/region_merge.rs:601–629`，`try_region` | 已有挂起片段须先由所属组织者消费。同一实际调用层、同一汇合点和模式、节点包含关系同时满足时，循环分叉可在当前显式工作栈继续。 | 保留相对关系。区域层数无法证明两个分叉属于同一次循环展开。 |
| `executor/region_merge.rs:609,643–645,649–658,724–733`，`try_region` | 逻辑区域深度用于配置上限和诊断，规则可继承父区域。诊断同时采集实际调用深度和求解器深度。 | 保留区域深度预算。发布、认证和转移资格各自核对实际所有权。 |
| `executor/region_merge.rs:735–754,873–876,958–970`，`try_region` | 根尝试探针关联执行、义务、认证和提交阶段；拒绝日志用 `nested` 描述区域上下文。 | 纯诊断可保留，保持与历史根统计可比。 |
| `executor/region_merge.rs:782–831`，`try_region`；`smt/deferred_assertions.rs:102–137,171–196,277–336` | 义务冻结有序前提，先于正常出口认证，避免后续正常断言掩盖先前错误。父层接续须保留完整守卫与义务。 | `!nested` 是基线代理。由拥有延后作用域且将真实发布的组织者认证，或显式承接给仍能认证的逻辑父级。局部认证若使用独立求解器，须携带本段入口与活动父守卫并保留父回滚。 |
| `executor/region_merge.rs:834–884`，`try_region` | 父层成功路径仍可撤销；普通接续使用已认证的轨迹。多组／分段共用已认证 SMT 前缀，各组选取自身非 SMT 事件。 | `grouped_root` 混合了结果形状与交付方式。向逻辑父层交付用嵌套提交和带守卫片段；普通任务发布才调用组发布。 |
| `executor/region_merge.rs:562–579,891–931`，`separate_nested_branch`、`try_region` | 互补片段须挂到具体父逻辑臂。只在本层已执行并回滚且原因允许时重建；已撤销义务、定义和错误叶不能跨越回滚。 | 以父臂及片段接收能力表达。保留已执行后回滚、原因开关、片段预算。 |
| `executor/region_merge.rs:934–956,994–1010`，`try_region` | 父组织者回收尚未发布的 `Separate`。普通执行收到已发布继续帧，或用原前缀普通分叉回放。严格求解错误与 Force 有独立契约。 | 结果映射和重放依赖实际接收者。根多组有合并才计一次成功，调整结果路由时应保持统计含义。 |
| `executor/region_merge.rs:1016–1058`，`publish_arm_errors` | 错误叶用各自冻结前缀认证；送调度器时才分配 fork ID、更新路径签名和执行份额。 | 父层只收待认证错误叶，父回滚统一丢弃。基线组发布分支先发布错误叶再提交组事务。若调整顺序，需保存错误与继续组共享的分叉记账。 |
| `executor/region_merge.rs:1211–1294`，`advance_region_arm` | 父工作栈接收未完成片段，以其完整守卫和逻辑臂逐个续跑。临时保存点关闭时，未完成片段仍受父级回滚约束。 | 保留子片段顺序、活动父臂及保存点作用域。子级的终止或死臂仅影响其覆盖域。 |
| `executor/region_merge.rs:1064–1128`，`publish_join_groups` | 投影逻辑臂迹和周期、清理父臂、按守卫发普通任务，最后一组就地运行。 | 真实普通发布要确认没有可撤销这些效果的活动父保存点并完成认证。向逻辑父层交付时由父工作栈消费原片段。 |
| `executor/region_engine.rs:314–382`，`finish_arrivals` | 规划先准备再构造；消费者可分组。普通 Adaptive 两片段最外汇合基线可拒绝并回放；内层或多片段允许部分汇合。普通接续的单片段需要条件内存读取记录。 | `nested \|\| count > 2` 合并了历史合同和结果路由。以调用方的留片段能力表达，同时把普通两臂是否允许保留两个独立片段列为一项明确的行为选择，并保留 Force 对本层汇合结果的要求。记录补齐属于真实接续端。 |
| `executor/region_engine.rs:204–237,387–445,486–516,553–567`，`publish_committed_records`、`record_projected_arrival`、`record_single_arrival`、`finish_prepared_region` | 记录树的父子连接由前缀和记录 ID 决定；合并后恢复父执行状态和逻辑臂，将子臂来源交给父投影。普通接续提交最终寄存器写，已发布记录读取对应迹和快照。 | 父状态恢复使用实际接收者；寄存器写、已发布记录使用真实发布资格。记录字段 `arm: "root"` 表示尚未连接的记录树根，可出现在任何区域深度。 |
| `executor/region_engine.rs:44–104,125–200`，`advance_arm`、`close_arm` | 臂只有在没有未交付片段时关闭保存点；出错臂先冻结错误叶和守卫，再从正常域排除。 | 合理。逻辑接收者由臂的工作栈与错误缓冲决定。冻结帧清空区域状态是独立错误叶协议，发布时仍需认证。 |
| `executor/region_merge.rs:2247–2390`，`concrete_consumer`；`executor/concrete_values.rs:91–150`，`retry_region`、`retry` | 具体值及有限域重试另起事务，分组、回滚、错误叶转发和普通发布有独立分支。拒绝消费者推演时，普通执行可沿原入口重试。 | 第二套出口须同样按交付所有权核对。此入口不建立独立延后查询作用域，普通消费者沿即时查询；在已有父延后作用域中执行时由其承接义务。新出口若改走延后路径，须保留对应认证。 |
| `executor/region_merge/consumer_continuation.rs:20–25,37–80,89–146`，`try_join_after_last_use` | 同一操作数递归枚举先把所有候选交给该生产指令的组织者。跨过临时槽最后一次使用只能沿同次调用的可推演直线，且留在父范围内。 | 保留相对限制。基线生产者匹配只比较 PC；若支持跨调用的相同 PC，应同时核对动态作用域。子续段用保存点试推，成功转发错误叶、失败恢复原到达帧。 |
| `executor/region_merge/exception_continuation.rs:12–65,87–155`，`find_catcher`、`finish_catch` | 捕获延续跨到实际调用者，在同一清除异常的捕获点汇合；活动父区域拥有自己的出口。 | 基线拒绝所有有父区域的捕获延续。候选根据实际调用记录和父区域入口深度核对作用域。在父区域入口函数内，捕获节点须处于其范围，而且不能执行已到达的父出口；捕获可以恰好停在父出口并交还父组织者。在更深调用内只需保持父层调用点和真实回调续接。 |
| `executor/region_merge.rs:328–418,1132–1207`，`policy`、`step`、`prepare_region_base` | 继承父策略、取消标志、写入作用域、区域／片段预算；实际调用深度和节点集用于区域逃逸检测。 | 保留相对父状态和资源限制。子循环能按轮独立记账，总路径限时仍有效。 |

## 循环、求解器提交和检查点

| 基线位置 | 守护的不变量 | 结论与处理依据 |
| --- | --- | --- |
| `executor/region_merge.rs:524–542,1724–1753`，`can_segment`、`can_fold_iterations`、`execute_loop_region` | 有环函数出口或到 End 的区域可按轮折叠。分段需 Adaptive、没有显式控制流采样限制，并保存退出和继续互补前沿。 | 逐轮折叠已允许在父层中进行。`can_segment` 的绝对根条件把局部切段与全局发任务绑在一起；子分段可交给父工作栈，采样和预算前提仍有意义。 |
| `executor/region_merge.rs:1700–1721,1840–1893`，`take_loop_continuation`、`execute_loop_region` | 内部展开按本工作栈父槽收回；退出与继续前沿保留各自守卫和逻辑臂。基线分段返回时清空 `region_execution` 并产生 `GuardedExits`。 | 子分段须恢复实际父 `region_execution`、模式和逻辑关系，确保结果交回父工作栈。普通接续才清空父执行状态和发布。 |
| `executor/region_merge.rs:1895–1907,1988–2014,2121–2141,2190–2206`，`execute_loop_region` | 累计退出前沿在多组返回时一并交付；仅普通接续为前缀出口补投影记录。继续臂在存下完整互补域后才能折叠已返回臂。 | 前缀补记录按实际接续方式安排；工作栈拓扑、退出／继续互补守卫和片段预算可以保留。日志的保存点深度仅采样。 |
| `executor/region_merge.rs:1563–1588,2021–2030,2162–2174`，`fold_loop_exit`、`execute_loop_region` | 循环折叠检查实际返回点、寄存器顺序和内存版本。基线扫描整根待提交缓冲，祖先已有的写也可能挡住子循环。 | 仅查询本段后缀仍需确认各前沿自共同父版本分叉，写序和版本检查完整。该条件约束执行效应，和输出诊断深度无关。 |
| `executor/region_merge/loop_fold.rs:43–75`，前沿整理、`sample_frontiers` | 只整理当前循环拥有的逻辑臂尾部，更新各前沿的 ID；保存点深度采样只在测试编译。 | 保留尾部起点和引用完整性。测试计数无生产影响。 |
| `smt.rs:3236–3254,3402–3443,3510–3534`，`add_internal`、`tracks_declarations`、`mark_bitvector`、`add_event` | 活动保存点用缓冲和撤销日志；没有保存点才断言到主求解器、向主迹追加。定义属性改写仅限当前保存点拥有的缓冲范围。 | 保留真实求解器边界与当前保存点所有权。把后缀的父级改绑越过当前保存点会破坏回滚。 |
| `smt/transaction.rs:115–152,176–200,288–355,391–414`，`transaction_depth`、`with_incremental_checks`、`start_transaction_with_guard`、`rollback_transaction`、`with_transaction_condition` | 栈顶 token 和入口深度防止退出错误层、遗留保存点；最外创建或回滚重置主发布相关的缓存。 | 保存点平衡使用捕获的入口深度；数组空判定用于真实全局缓冲寿命，有明确语义。 |
| `smt/transaction.rs:446–528,773–793`，`commit_transaction`、`commit_dead_transaction` | 内层提交把臂效果按守卫包装，父回滚仍有效；退出最后保存点才刷新主求解器、已发布迹和逻辑臂表。死臂只能发布已证明的否定守卫。 | 保留。绝对事务边界决定真实发布，和区域逻辑深度、调用深度无必然对应。 |
| `smt/transaction.rs:530–569,756–770`，`commit_region_groups`、`project_logical_arm`、`visit_logical_arm`、`select_region_group`、`region_group_checkpoint` | `[root]` 保证全局投影后消费最后保存点并重写迹。投影以整个冻结前缀的起始周期和逻辑臂归属为基础。 | 保留组发布的无父保存点条件；如需只投影当前片段，另用保存点事件界限、所有权和对应周期起点。调用 `select_region_group`／`region_group_checkpoint` 以前序真实发布为契约。 |
| `smt/transaction.rs:696–753`，`invalidate_error_snapshot`、`arm_error_snapshot`；`smt/logical_arm.rs:108,136–145` | 冻结可回放完整迹、当前臂守卫、选中非 SMT 事件和已发布前缀；投影缓存随源码事件撤销和改写而失效。逻辑臂建立和删除必须处于活动事务中。 | `first()` 对完整冻结视图合理，逻辑臂活动要求仍有意义。冻结不提交主求解器或主迹，可在嵌套里使用。 |
| `smt.rs:864–875`，`Trace::record_event_guards` | 主迹的每事件守卫用于访存及开启诊断的寄存器读取。周期仍有逻辑臂投影和周期数，但主迹无逐 Cycle 守卫。 | 组发布必须保留既有事件与计数合同。逐输入验证时，应以确实持久化守卫的事件检查投影。 |
| `smt.rs:2920–2924,4125–4129`，`arm_entry_checkpoint`、`checkpoint` | 普通检查点清理最近提交快照，并在已发布主迹上切段；携带未提交逻辑臂会漏掉其守卫和缓冲约束。 | 保留普通 `checkpoint()` 深度零要求。远端重放可以用纯数据冻结接口，基线活动父臂已用 `arm_error_snapshot`。 |
| `smt/transaction.rs:873–901`，`order_transaction_register_reads`；`executor/merge_record.rs:49–55` | 测试专用兼容接口只整理当前／最近真实发布的事务切片；合并记录在获取最终提交快照后填写自由输入与条件访存。 | `tx.depth != 1` 在 `#[cfg(test)]` 路径，保留其旧发布测试意义。合并记录的字段应描述实际发布者及投影范围。 |

## 远端臂与生产接续入口

| 基线位置 | 守护的不变量 | 结论与处理依据 |
| --- | --- | --- |
| `executor/region_merge/parallel_arms.rs:62–91`，`entry`；`executor/region_arm.rs:210–215,259–265`，`transferable_entry`、`capture_arm_entry_checkpoint` | 活动事务中的远端入口须属于当前逻辑臂。远端任务需要可回放的纯数据，不接收活动求解器，且不得携带未消费的片段和重试状态。 | 按实际逻辑臂和保存点有效性准入。没有活动保存点时普通检查点仍要求深度为零；有活动父臂时用只读冻结视图。 |
| `executor/region_merge/parallel_arms.rs:112–134,165–205,225–235,248–260`，`run_b`、`transferable_nested_suffix` | B 在自己求解器内打开本段保存点，只有返回真实汇合点的完整单帧可交付。有环、未结束项、未完成重试、内存写、不可移交枚举等仍受单独限制。 | `execution_depth > 1` 是后缀重放局限的代理。按 B 新增后缀、符号定义顺序、守卫依赖与 A 的导入作用域判断可交付性。一般 `Assert` 仅在能保留原有语义与延后义务时放行；保留真实不支持项。 |
| `smt/transaction.rs:578–632,800–803`，`import_arm_suffix`、`export_arm_suffix`、`transaction_has_memory_writes`；`executor/region_merge/parallel_arms.rs:527–575`，`receive` | 导出对应 B 本段的纯 Rust 事件序列。A 确定性重命名并把事件、读取和周期记到新逻辑子臂；A 的兄弟臂与更早事件保持原归属。 | 深度恰为 1 只符合第一版协议。导出用本段保存点的事件界限，导入检查目标 token/逻辑父臂与进场时一致；直接登记已包装守卫，避免通过 `with_transaction_condition` 再包一遍。是否有内存写应检查待转移的后缀；只有确实在评估整根效果时才扫全缓冲。 |
| `executor/region_merge/parallel_arms.rs:262–323,325–384,540–563`，`transferable_error`、`replay_events`、`import_error`、`receive`；`smt/deferred_assertions.rs:28–98`，`DeferredArmAssertions`、`import_arm_assertions` | 错误叶冻结 A 实际 B 入口前缀及远端本段，后续正常断言不得掩盖错误。延后义务要补 A 已存在而 B 未看到的有序约束。死臂仍按真实否定守卫处理。 | 以调用方保存点、已有前缀和逻辑臂为界。冻结错误叶与成功后缀是不同协议，成功后缀守卫已包装时不能直接套用错误叶的重放方法。 |
| `executor/frame.rs:283–326,367–376,603,731`，`LocalFrame::clone`、`freeze_frame`、`remap_symbols`、`write_ram`、`new_call` | 挂起片段只有一个所有者；普通冻结帧不能溢出未交付片段。区域内 RAM 写需要可推演并受模型内存版本控制。 | 保留所有权和效应约束。远端纯数据及真实逻辑父层的局部片段交付不能经普通冻结入口。 |
| `executor.rs:2126–2155,2161–2266,2275–2303,2496–2656`，`branch_decision`、`run_loop`、`run_loop_inner` | 子片段需停止当前逐指令循环。两个分支查询的可局部化拒绝发生在子保存点建立之前；普通分叉才调用检查点并发布 fork。显式 Off 在 Force 中立刻失败。 | 分支处以当前拥有片段的父级和原因分类决定走哪一出口。保留普通检查点和显式策略的契约。 |
| `executor.rs:2746–2805,2804–2947,3144–3164`，`run_loop_inner` 的 Assume、Assert 与原语／特殊调用重试 | 普通推演需要拦住放弃当前候选的微分叉；区域内用消费者或守卫处理。悲观断言的存在性失败不能当作整个臂死亡。 | 以推演能力和能否保留互补路径决定分叉。保留断言错误路径，不能因在任一层而默认死臂。 |
| `executor.rs:3313–3322,3442–3445,3480–3482,3533–3536,3608–3658`，`run_loop_inner` 的返回范围、具体化、Arbitrary、Exit | 返回恢复真实调用作用域；具体化多值需要普通检查点或局部交付；异常特殊返回只在对应捕获层合法。 | 保留相对调用深度、异常与检查点不变量。未知或尚未枚举的剩余域不可裁掉。 |
| `executor.rs:3757–3789,4072,4162,4204,4259,4315`，`start_single_with_timeout`、`all_unsat_collector`、`trace_collector`、`trace_value_collector`、`trace_result_collector`、`footprint_collector` | 普通任务从检查点恢复，收集器不负责区域待交付片段。基线各收集器对 `Suspended` 的处理有独立合同。 | 任何新子层停顿须在不经过普通任务或收集器的情况下由相应工作栈回收。 |
| `executor/concrete_values.rs:152–221`，`retry`；`executor/symbolic_length.rs:99–125,539–553,630–739,780–824,898–950`，`retry_symbolic_length`、`fork_symbolic_value`、重试分区、`fork_retry_operand` | 两个候选域须覆盖原前态。普通路径可发真实任务，区域内先试消费者局部接续。所需唯一值、可证明边界和求解未判定彼此不同。 | 保留候选完备性、既有上界和原操作数的缓存。仅在两个互补片段可由父层接续时扩充局部出口。只有普通发布可经过普通检查点。 |

## 查询预算、诊断和其他深度

| 基线位置 | 判定与理由 |
| --- | --- |
| `smt.rs:3725–3729,3787–3790`，`check_sat_with_strategy`；`smt/query.rs:215–232,891–914`，`query_solver` 和 `compact_region_query_prefix` | 区域内可选证明预算、活动事务内的辅助求解器复用及按轮改进。基础前提是活动保存点存在及完整公式可重建；无真实发布。 |
| `smt/witness_shadow.rs:442,494–514,639`，影子见证和 AST 检查；`smt/dump.rs:81–98,632`，`checkpoint_snapshot` 和表达式统计 | 见证快路径限定在活动事务中，并重验全部假设。`checkpoint_snapshot` 冻结已发布及缓冲前提做诊断或复验，不写主迹。AST 遍历的 `root` 和递归深度无关。 |
| `executor/stats/merge_diagnostics.rs:525–568,589–632,649–669,711–715,740,775`，`AttemptGuard::{start, finish_rejected, drop}`、`record_depth`、`filtered_path`、`root_attempt`；`executor/stats/region_progress.rs:245,367`，`step`、`loop_return`；`executor.rs:2329–2349`，`run_loop_inner` | 诊断父级来自线程上层尝试或远端父 ID；深度指标、滤除局部拒绝、路径／臂标签及根耗时区间用于统计。整条路径实际到限仍是独立的运行时约束。 |
| `executor/merge_enumeration.rs:356`，`enumerate_merges_partition`；`executor/merge_parallel.rs:58`，`enumerate`；`executor/sample_dag.rs:41`，`export_dag`；`executor/sample_fast.rs:130,283`，`analyze`、`classify`；`executor/sample_mutation.rs:244`，`generate_inner`；`executor/samples.rs:531,579`，`judge`、`check` | 这些生产入口在普通路径完成后运行，须以已发布迹求解。深度零约束属于终态和产物导出合同。 |
| `executor/merge_predict.rs:423,493–511` 的预测测试；`executor/samples.rs:1059,1159,1201,1232,1267,1272` 的 judge 测试；`smt.rs:4487`、`smt/query.rs:705–708` | 测试确认事务结束、探测前后保存点深度相同或主动构造嵌套保存点，均非生产的绝对深度门。 |
| `executor/path_timing.rs:23`、`executor/stats/memory_stats.rs:170`、`executor.rs:1261`、`dprint.rs:560–748`、`ir/ssa.rs:464`、`tracetool/itrace.rs:258–264` | 分别是调用计时继承、内存诊断数据结构、普通入口 Function 事件、打印器括号、SSA 作用域和迹解析深度。各自的数字或根标签无区域发布意义。`isla-axiomatic/src/page_table/setup.rs:88,716,1185` 与 `isla-mml/src/memory_model.rs:497` 的嵌套则分别属于页表描述和 Sail 值访问。 |
| `config/path_merge.rs:98`、`executor/execution_limits.rs:125` | 远端臂开关注释仍写“最外层两臂”；基线入口已能冻结活动父臂。注释应在相对转移协议定稿后和实际准入同步。 |

## 各类拒绝能否在本层保留前缀

这里的“保留”指已有可验证的工作仍在父事务内，剩下的工作由可回滚的片段继续。保留已构造前缀，需要能重建完整守卫、符号定义、内存版本、访问顺序及待验证义务。判断使用拒绝发生的阶段和实际状态。同一原因名可能在准入、臂内或汇合时出现。已有路径与反例详见 [嵌套层局部化核查](result-nested-localization-review.md)。

| 拒绝原因或状态 | 基线与前缀 | 可否保留及前提 |
| --- | --- | --- |
| `NoJoin` | CFG 准入找不到子区域的独立共同出口，尚无子事务可提交。 | 可以从分叉保留已执行的父前缀，条件是两个后继仍受同一父组织者约束并可受控地完成。无父接收者则走普通分叉；不能制造子层汇合点。 |
| `HasBackEdge` | 不支持的环在准入被拒，或消费者受限于无环区。已支持循环另有按轮折叠和分段。 | 有界轮次已完成时可保存返回／继续前沿。未验证的环形状不可当成已有合并，可以从该分叉拆成普通片段，交给有能力收纳回边的现有父组织者，且保留路径时间和配置预算。 |
| `ExceptionCheck` | 可能来自区域结构准入，或实际捕获延续尚未清除异常。 | 只有退出路径、捕获位置与异常状态均可表达为真实的分开片段才可保留。跨动态调用的结构、未清除异常不能凭普通汇合消化。 |
| 静态缓存拒绝、`StateEffect` | 缓存是对同一位置的结构或效应检查结果，通常在开保存点前重现；`StateEffect` 也可能表示循环前沿无法收敛。 | 缓存命中本身没有候选可固化。可回滚状态差异可在确实完成的前沿保留，仍需核对效应；禁止的外部效应仍需撤销到发生前。 |
| `UnknownExtern`、`RecursiveEffect`、`CalleeStateWrite`、`RegisterReadAfterWrite`、`RepeatedRegisterWrite`、`RegisterReadWrite` | 过程、回滚或读写投影能力不足。 | 已有纯前缀可以充当重新执行的起点；只在效应尚未发生，或可随帧与事务精确回滚且记录顺序可恢复时可局部接续。限制针对不可撤销效应，不能只放宽错误标签。 |
| `NestingLimit` | 准入时阻止额外的逻辑区域，未进入超预算层的事务。 | 可以在现有深度用普通片段接续的前提是现有父区域能够接收，且用户的片段、深度限制与 Force 合同仍生效。不能重建一个同等深度的区域来绕过限制。 |
| `RegionEscaped`、`StackEscaped` | 当前位置或调用栈已越出当前组织者所有的区域。 | 只有到达已由父组织者声明、且状态与整个调用续接匹配的边界时，才可显式交回父层。越出父范围和无法恢复的调用栈继续拒绝。 |
| `StepBudget`、`FragmentLimit` | 此层步骤或各子层共享的片段配额耗尽。路径墙钟预算仍单独适用。 | 可复用已闭合且已计费的部分，且仅用原契约允许的分段和剩余预算。不可增加未获配额的片段、重置共享预算或继续执行已超时路径。 |
| `PathTimeout`、`LimitSampling`、`LimitTruncation` | 路径实际活动墙钟到限，或用户选择了采样、截断策略。 | 不通过局部化续跑或扩大已明确裁掉的域。若能发布此前已闭合部分，也要按其原始覆盖与路径计数记录。 |
| 五类未判定 | 分支前置查询可在父臂内建立互补片段；有子事务时，只在确实回滚后命中对应 `partial_commit_*` 开关才从该子入口重走。 | `UnknownFiniteDomain`、`UnknownZ3`、`Z3Timeout`、`Z3ResourceExhausted`、`UnknownDeferredMode` 应继续分开。可保留的是经过确认的父前缀；未知结果不充作死亡或已认证，必要查询仍可能再次拒绝。 |
| `ExitUnsat`、`SymbolicAssertion` | 前者是正常出口认证结果，后者可能是某条延后义务存在反例或悲观断言可能失败。正常域、错误叶、分段继续域可以不同。 | 对已认证可行域可保留；只知道合并后的正常域 UNSAT 时不能裁掉错误或继续域。符号断言须保留真实错误域或回到原前缀；不能用后续正常约束反证此前失败。 |
| `ExpressionRetry`、`UnaryRetry`、`BinaryRetry`、`VariadicRetry`、`SpecialCallRetry`、`IntegerConversion`、`RetryCondition`、`SymbolicValueEnumeration`、`RetryOperand`、`Monomorphize` | 当前指令需要已求值操作数、候选定义或真实模型。消费者入口只覆盖部分重试方案。 | 若保留原操作数且能表达全部剩余候选，可把片段交给父层并继续，同一操作数的候选保持生产指令归属。缺失查询、值域或双侧时不能猜测具体值。 |
| `IncompatibleState`、`UnionPayload`、`RegisterSequence`、`RelaxedRegister`、`LoopHistoryMismatch` | 在共同出口，允许分组时这五种可留下实际到达片段。臂执行时报同名不满足该前提。 | 保留各自守卫与效果，在父出口重新规划，不要求父重复内层已拒绝的同一次汇合。兼容关系未必传递，确定性分组也无法保证路径数最少。 |
| `DepthMismatch`、`SamplingState` | 逻辑调用续接或采样状态不匹配。后者也可发生在准入。 | 同一组织者必须确实可接管每个调用续接并保存独立采样状态，才可把到达项分别移交。不能直接合并深度、采样计数、路径签名不相容的帧。上层无法接管时保留拒绝。 |
| `PolicyOff`、`SymbolicJump`、`AnnouncePc`、`Interrupt`、`ZeroInstruction`、`Assume`、`Assert`、`Arbitrary`、`Exit` | 这些类别标记策略边界、普通推演遇到的不支持动作或真实执行终止。 | 可回退到该动作前已验证的前缀后，按相应策略真实执行。终止、外部动作与异常返回保持原协议。Force 已承诺拒绝或强制退出时，不用局部片段静默改变该行为。 |

对应源码为 `executor/speculation.rs:21–98,210–255`，`executor/region_engine.rs:289–309`，`executor/region_merge.rs:502–522,664–739,882–931,994–1010`，以及 `executor/region_engine/join_groups.rs:191–261`。五个未判定开关各自控制有限域不足、Z3 未判定、Z3 查询超时、Z3 资源耗尽、延后或无 SMT 模式限制，均与 `PathTimeout` 分开。

## 实施对照的核对口径

基线的普通根两分组策略记录在上表。此次选择让 Adaptive 的普通根也可交付两个不兼容片段，原因是每个实际到达项都可独立继续，省去为得到同一批片段而重跑已完成的区域。Force 针对自己主持的汇合，明确要求合并的区域仍须遵守其拒绝合同。此行为选择的代码和验证与下方实施状态绑定。

| 范围 | 工作树实施状态 | 能用于确认的证据 |
| --- | --- | --- |
| 普通组发布与父层交付 | 已有候选。`region_merge/delivery.rs` 汇集普通分叉与具体消费者的交付，`commit_region_groups` 按保存点是否有父层决定保留逻辑臂或投影真实迹。实际重写已发布迹和创建普通任务检查点仍要求空栈。 | 隔离事务和远端用例已运行，整合状态见下方。 |
| 远端臂 | 工作树改为按当前保存点的事件起点导出，导入已带守卫的纯数据事件、读取归属和周期。移除按区域深度套用的单独后缀限制，完善嵌套远端义务的祖先守卫和前序。 | 隔离候选的远端臂过滤组 28 通过、0 失败、1 忽略，事务过滤组 44 通过、0 失败。基线红测记录 5 处预期失败。同一工作树的远端和事务定向组合复测合计 72 通过、0 失败、1 忽略。 [远端绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/green-isolated-arm.log) · [事务绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/green-isolated-transaction.log) · [红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/red.log) · [整合定向复测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/green-integrated.log) |
| 捕获延续 | 候选用实际 `Call`、动态回调、父层入口深度、父节点与汇合点约束捕获范围，并保留父写入深度。捕获中的例外状态写入仍受原有全局状态权限约束。 | 同一组夹具在冻结基线为 2 通过、1 失败，失败项在普通执行 3 条时仅收敛到 2 条。候选 3 项均通过，深层收敛为 1 条并保留父子记录，越界仍被阻止。 [基线](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/audit/catcher-red.log) · [候选](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/audit/catcher-green.log) |
| 循环分段 | 候选去掉仅普通根可切段的准入。切段后在两前沿恢复实际父区域和推演模式，在父区内新增片段时扣父配额，保存继续前沿的完整守卫。 | 基线专项 1 项失败，中间候选分段专项 3 项通过，普通根两片回归 1 项通过。最近一次较广回归仍出现嵌套分段失败，更新后待复测。 [红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/loop-layer/red.log) · [分段专项](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/loop-layer/green.log) · [根两片](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/loop-layer/groups-green.log) · [较广回归](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/loop-layer/final.log) |
| 准入、局部接续与前缀固化 | 候选允许经配置准入的无子事务分叉交给父区。启用前缀固化时，识别已闭合的存活子记录，逐条指令保存回滚边界，按实际父接续能力选择恢复方式，逐组认证完整守卫。 | 基线准入专项 2 项失败。冻结候选前缀专项 4 项通过；任意层专项 5 项通过，单项日志记录深度 2–5 的切点和前缀执行次数。准入、缓存、显式 Off 与动态效应专项 4 项通过，开关映射 1 项通过。 [准入红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/red.log) · [准入与效应](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/green.log) · [开关映射](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/policy.log) · [冻结前缀专项](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/verification.md) · [任意层专项](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/any-depth/green.log) · [切点详情](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/any-depth/green-middle.log) · [上一轮撤回边界](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/withdrawal.md) |

Sail B64 的 I1–I5 在普通执行、递归和平铺三种模式共 15 项通过。I1、I2 证明内层状态不兼容后保留预期的外层片段。I5 的原版会重新执行同一内层位置，候选在真实 `UnknownDeferredMode` 处固化此前的一条子合并记录，继续取得同样的守卫和返回关系。 [Sail 场景](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-scenarios/final/scenarios.md)

### 原因在候选中的接线

- `partial_commit_prefix` 与原因开关都启用，且已有闭合的存活子记录时，才尝试认证已执行前缀。五类未判定、带互补守卫的重试及显式 `PolicyOff` 可以在具有对应恢复能力的父区接续。依赖普通执行的结构、效应和控制动作仍回到普通任务入口，动态外部效应须在祖先事务全部关闭后执行。
- 没有子保存点的准入拒绝有单独入口。`NoJoin`、`HasBackEdge`、`ExceptionCheck`、`NestingLimit`、`StateEffect`、`CalleeStateWrite` 及准入阶段的 `RegionEscaped` 按相应开关在 Adaptive 父臂内保留互补片段。运行中已越过区域的 `RegionEscaped` 与 `StackEscaped` 仍走原拒绝。这里使用父臂剩余配额，不增加区域嵌套深度。
- 安全失败、预算和采样限制、动态栈逃逸，以及没有可重试指令的汇合失败保留原处理。Force 的显式 Off 冲突仍走原失败出口。原有五类未判定分支分片遵循原开关，不因启用前缀总开关而把未认证域变为已完成。

### 分组范围

允许根层独立交付两片或父层继续检查各片，解决的是已计算片段的接续。分组仍调用既有贪心 `JoinPlan`，它不保证组数全局最少。工作组在隔离基线复现三条结构体到达项的例子，原顺序留下两组，预期的可行折叠顺序只需一组。该候选改进已撤回，此处不把等价片段定向合并作为一般最优性证明。 [隔离反例](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-groups/red-baseline.log)

### 仍按实际发布和运行条件设门的入口

- `smt::checkpoint` 与 `Solver::region_group_checkpoint` 面向普通任务。未提交的父约束仍留在缓冲时，二者无法单独重放当前片段。`Solver::arm_error_snapshot` 则可以在活动逻辑臂内获取可回放视图。
- `commit_transaction` 和 `select_region_group` 的发布边界仍负责主求解器断言、轨迹、缓存更新和组效果切换。候选代码以父保存点存在性替代凭深度为 1 识别组发布；普通检查点仍要等保存点全部关闭。
- 普通延后区域仍由最后发布者统一检查正常出口和全部义务。`VerifiedPrefix` 新增局部认证，只验证当前保存点新增的义务和每个候选的完整守卫。向父层接续时仍保留整段回滚权。
- 远端仍受真实不可传输条件约束，包括未消费片段、未完成重试、首见枚举 sort、内存写、未到相对汇合点，以及无调度资源。对普通 remote B 后缀中已包装的一般断言，入口不再按执行深度单独拒绝。
- 异常捕获延续仍检查实际父节点和汇合边界，普通终态路径采集、预算限制与 Force 处理也各有独立条件。开关决定适用原因与实际接续资格，不会让一条已到限路径继续运行。
