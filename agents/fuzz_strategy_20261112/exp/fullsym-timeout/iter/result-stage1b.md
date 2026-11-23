# 阶段 1b 区域拒绝后的继续执行与构造子内 Poison

**600 秒 LOAD 中，基线和两个候选在五个 `pt_walk` 位置的执行次数逐一相同，`SpeculativeRejectReason::UnionPayload` 局部拆片由 126 次降至 0 次。** 修复后的候选无论开启或关闭前缀固化，都完成了这 147 次区域汇合。三组的整根回滚和前缀固化均为 0。这个窗口验证了 Poison 的拆片收益；前缀固化的收益由下面的失败注入单独验证。[三组累计诊断](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/comparison.json)

三层失败注入中，基线执行同一前缀 4 次，留下 3 个终态。候选在中间层完成子合并后遇到同一拒绝，仅执行前缀 1 次，并由外层合到 1 个终态。逐输入的返回、寄存器、访存和事件关系通过普通执行对照。默认关闭的 `partial_commit_prefix` 控制这项改变。[任意层对照](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/any-depth/report.md)

## LOAD 对照

程序限时 600 秒，scheduler 外限 660 秒，`public-Super-Server`，`-T 64`，RSS 限额 64 GiB。600 秒指探针控制器允许 LOAD 运行的窗口，内部 `solve-state --timeout 3600s` 沿用冻结的参考命令，不在 600 秒处更改逐路径求解规则。基线在 `pt_walk` 五处累计拒绝 126 次，整根回滚 0 次。[原始参数](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline/argv.txt) · [基线累计快照](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline/counts.json)

| LOAD 末次完整快照 | 基线 | 候选，切点关 | 候选，切点开 |
| --- | ---: | ---: | ---: |
| 五处载荷拒绝拆片 | 126 | 0 | 0 |
| 整根事务回滚 | 0 | 0 | 0 |
| 已认证前缀固化 | 0 | 0 | 0 |
| 根尝试启动／成功结束／在途 | 38／31／7 | 45／41／4 | 48／43／5 |
| 已记录路径终态 | 0 | 0 | 0 |
| 峰值 RSS（GiB） | 7.04 | 9.30 | 9.29 |
| 含收尾的程序实耗（秒） | 601.47 | 602.32 | 602.32 |

| `pt_walk` 分叉 PC | 基线拆片／总次数 | 候选关拆片／总次数 | 候选开拆片／总次数 |
| ---: | ---: | ---: | ---: |
| 167 | 28／35 | 0／35 | 0／35 |
| 220 | 28／35 | 0／35 | 0／35 |
| 236 | 28／35 | 0／35 | 0／35 |
| 269 | 14／14 | 0／14 | 0／14 |
| 363 | 28／28 | 0／28 | 0／28 |

两组候选由 scheduler 在同一节点并行派出，相隔 10 秒启动，均在程序窗口结束后正常收尾，各完成 19 次采样。根尝试的结束只表示一次区域事务结束。三个窗口均未产出完整 LOAD DAG；运行之间的并发负载不同，根完成数与 RSS 仅作实测记录。调度器状态库在本机临时目录运行，规避数据盘同步写入造成的控制器启动超时；探针原始输出直接写入数据盘，结束后将调度记录一并归档。两个子进程及各自进程组均已回收。[调度汇总](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/final-run/summary.json) · [关闭组累计](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/verified-off/counts.json) · [开启组累计](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/verified-on/counts.json) · [进程回收](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/final-observe.log)

历史 CLINT 的 task 276、279 各在 `set_X@31` 拒绝。以对应的 `set_X@16` 事务计，两次只回滚 3.51、3.78 毫秒；前面的地址翻译已经提交。这个例子不足以支持 carbon 关于切点可节省数百秒的估计。[历史事务诊断](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/historical-within-clint.json)

旧候选在关闭切点的 LOAD 上于 189.82 秒栈溢出。该运行单列为失败样本。修复改为到达切点后才在堆上分配指令帧快照。release 中同一递归调用链上两个解释器函数每层预留的本地栈由基线的 5,104 字节增至旧候选的 11,888 字节，修复后为 5,488 字节。线程栈设置沿用基线。[失败样本](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/candidate/exit.json) · [release 栈帧测量](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/stack-regression.md)

## 如何保住当前层的工作

- 在已有闭合子合并的帧上，为可能拒绝的指令保存执行前的帧和求解器保存点。失败时先撤销这条指令，认证本层新增的延后义务，并逐个求解当前组的完整守卫。已知不可达的正常组剔除，独立的错误叶按自己的快照验证并发布。路径墙钟在认证前后和逐组检查，不重新起算。[切点实现](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/region_merge/prefix_commit.rs) · [义务检查](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/smt/deferred_assertions.rs)
- 父区域可承接的普通分支和具体化候选保留逻辑臂、祖先守卫、调用帧与剩余预算，从失败 PC 继续。需要在普通执行中触发的状态效应随已认证前沿交给父层，直到能够真实执行。没有可固化前缀且具备完整互补守卫时，按类别和预算分成两个片段。[单指令恢复](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/region_engine/prefix_resume.rs) · [认证后交付](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/region_merge/delivery.rs)
- 两个正常到达项即使不能合并也可保留各自片段，父区仍能在自己的汇合点规划。循环分段也把继续和退出前沿交给实际的父区。远端臂导入、导出按当前保存点的后缀和逻辑臂处理，父层可以撤销整段。向主迹写入和建立普通任务检查点需要保存点栈已关闭。[层级审计](result-outermost-audit.md) · [远端与事务](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/report.md)
- 开关位于 `[execution_limits.path_merge]`。切点需要 `partial_commit_prefix = true` 和对应类别同时启用。五种查询类别独立，另外提供 `partial_commit_structure`、`partial_commit_state_effect`、`partial_commit_control`、`partial_commit_retry_operand`。收尾保留启用切点时的未判定原因与位置。[配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/config/path_merge.rs) · [CLI](../../../../../.worktree/isla-stage1b-pe-poison-20261123/specs/isarch-cli.md)

### 固化与交付的边界

保存点复用 `start_transaction`、`rollback_transaction` 和 `commit_transaction`。指令成功就关闭自己的保存点；拒绝时先撤销该指令，再认证此前保留的前沿。这样不需要在已执行的事务缓冲中猜一个偏移量，也没有手工复制或拼接事件。多组交付所需的接口改在 `commit_region_groups`：父保存点存在时保留带守卫的效果给父层；实际发布时才生成各组的独立迹和检查点。先前已写入的寄存器事件若只能在末尾补发，而配置要求严格事件次序，则拒绝固化，按原路径保留顺序。[事务](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/smt/transaction.rs) · [前缀的四个边界用例](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/frozen-root.log)

当前指令切点要求本层持有串行、可回滚的完整前沿。已有远端臂在途时，本机快照缺少另一求解器尚未交付的状态和义务；调用者异常捕获跨越当前函数的返回点，另有一套在实际捕获点认证的双臂协议；有回边的组织者持有栈上待展开轮次与已累积出口。这三种情形不能直接将一个指令前帧视为完整区域。循环按轮次在已证明退出域与继续域互补时分段，捕获按父动态调用边界延续，远端按保存点后缀交付。逐路径墙钟、Force、实际采样、无 SMT 认证能力、缺少可重试指令或已经发生不可回滚效应，均保留各自原有处理。[切点准入](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/region_merge.rs) · [远端交付](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/relative-remote/report.md)

三、四层嵌套循环的最终夹具以 44 步共享预算验证，父臂提前写 RAM，内层仍然分段，父层最终汇成一条。普通执行、候选和注入父回滚后的每个输入均有相同的返回关系及读写次数。差分时初始 RAM 数组也作为共享输入。32 步夹具在四层时得到两条返回等价路径，单路径断言不适用于已耗尽共享步数的运行。独立的被调函数用自己的 IR 判定最后一次使用，不拿它的 PC 索引父函数。嵌套异常捕获夹具从基线的两组收敛到一组，越过父边界的负控仍被拒绝。[循环](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/loop-layer/ram-green.log) · [被调方的红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/consumer-depth/red.log) · [被调方的绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/consumer-depth/green-final.log) · [异常捕获](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/audit/catcher-green.log)

### Poison 载荷

嵌套联合的每一层都累积实际构造子的活动守卫。对于 `pt_walk` 的局部槽 `$15`，一臂尚未初始化联合，若直接实例化，新鲜标签既可能为 `Ok` 也可能为 `Err`。只有汇合后的控制流证明旧槽在读取前被覆盖或直接退出，才保留未初始化表示。子构造子仍可能活动且可读时，原来的 Poison 错误域保留。小夹具中 `UnionPayload` 从 1 次降至 0 次，两条普通路径合为一条。[递归处理](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/region_engine/poison_slots.rs) · [失败夹具](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/poison/red.log) · [集成验证](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-scenarios/poison-integrated.log)

## 拒绝原因逐项处理

同一已完成子合并的安全指令边界逐项注入 51 个枚举。总开关关时 51 项回到原入口；开启全部类别时 33 项固化，18 项维持原拒绝。负对照中关闭功能却要求固化，首个 `SpeculativeRejectReason::UnknownFiniteDomain` 即报错。该夹具验证路由，真实的预算、访问副作用和结构准入另有下表中的测试。[路由红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/reason-routing-red.log) · [路由绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/prefix/reason-routing-green.log)

下表按实际拒绝位置说明每个枚举变体。配置矩阵逐一检查类别映射；共用入口用端到端代表例验证，表中标出仅有源码或配置证据的情形。

| 原因 | 实际拒绝点与局部化方式 | 定向证据 |
| --- | --- | --- |
| `SpeculativeRejectReason::UnknownFiniteDomain` | 延后区域无法从当前断言推导有限候选。已保存指令时，回滚该指令并启用普通必需查询。无保存点时仍用既有的有限域类别策略 | `symbolic_finite_domain_unknown_reports_error_and_does_not_certify`、`region_finite_domain_read_size_unknown_preserves_error` 经过实际消费者。策略门控见 `verified_prefix_requires_master_and_the_specific_reason_category` |
| `SpeculativeRejectReason::UnknownDeferredMode` | 延后求解时的必需查询返回未判定。认证后同一 PC 按普通查询恢复。全局无 SMT 时无求解器认证能力，不能固化 | `verified_prefix_rolls_back_only_the_rejected_instruction`、`middle_level_failure_keeps_inner_prefix_and_outer_merge` |
| `SpeculativeRejectReason::UnknownZ3` | 可行性查询接收原生 Z3 未判定标签。允许局部化时保留两侧完整守卫并继续原前沿 | `any_depth_single_failure_stays_local` 注入真实分支查询入口并检查命中位置、终态覆盖和零 solver drop |
| `SpeculativeRejectReason::Z3ResourceExhausted`、`SpeculativeRejectReason::Z3Timeout` | 原生资源耗尽或 timeout 与 `UnknownZ3` 走同一带类型分派，各有开关。受线程中断的原始致命 SMT 错误仍走路径错误策略 | `native_query_failures_keep_complementary_branches_and_original_reasons` 对两个查询方向分别注入原生原因文本，经过 `z3_query_error`，检查各自唯一原因、零 solver drop 和根汇合。未验证 Z3 实际耗时或消耗达到阈值 |
| `SpeculativeRejectReason::Monomorphize`、`SpeculativeRejectReason::ExpressionRetry`、`SpeculativeRejectReason::UnaryRetry`、`SpeculativeRejectReason::BinaryRetry`、`SpeculativeRejectReason::VariadicRetry`、`SpeculativeRejectReason::SpecialCallRetry`、`SpeculativeRejectReason::IntegerConversion`、`SpeculativeRejectReason::RetryCondition`、`SpeculativeRejectReason::SymbolicValueEnumeration`、`SpeculativeRejectReason::RetryOperand` | 全部采用 `partial_commit_retry_operand`。表达式、一元、二元、多元与特殊调用的专用标签由无区域推演入口抛出，活跃区域转入通用操作数具体化，按具体项、完整范围以及互补守卫执行 | `speculation_ir_rejects_all_branch_sources_before_side_effects` 检查各普通分叉入口的拒绝；`partial_commit_nested_retry_operand_keeps_root` 检查通用操作数路线；嵌套具体化真实入口另见 `middle_level_failure_keeps_inner_prefix_and_outer_merge` |
| `SpeculativeRejectReason::NoJoin`、`SpeculativeRejectReason::HasBackEdge` | 静态 CFG 无法建立可独立提交的子候选。若当前 Jump 有两个可行后继，父组织者可接收互补后继。仍按父边界、循环和共享预算检查 | 二者分别由 `regions_nonreturning_arm_and_irreducible_loop_are_rejected` 触发。与真实 `ExceptionCheck` 的准入机器路径相同，未单独测终态 |
| `SpeculativeRejectReason::ExceptionCheck` | 区域分析排除异常检查分叉。首次静态拒绝与热负缓存拒绝都从当前 Jump 的两侧继续 | 端到端 `structural_rejection_and_its_negative_cache_hit_keep_both_parent_branches`，旧版 4 条终态，候选 1 条，缓存命中 1 次，原 PC 的拒绝计数 2 |
| `SpeculativeRejectReason::NestingLimit` | 子保存点尚未创建，父臂保留原步数与片段预算 | 端到端 `nesting_limit_splits_the_inner_branch_before_a_child_savepoint`，旧版 2 条终态，候选 1 条，父前缀只执行 1 次 |
| `SpeculativeRejectReason::RegionEscaped` | 准入失败时可从原 Jump 拆分，执行前发现未过滤的非返回调用时可交给普通终态。运行中已经越过区域的帧由 `step` 先拒绝，当次指令还未建立保存点 | `explicit_exit_and_unfiltered_nonreturning_call_keep_their_terminal_frontier` 覆盖调用前拒绝及普通终止，运行中越界仅核对调用顺序 |
| `SpeculativeRejectReason::StateEffect` | 静态摘要拒绝可拆互补后继；动态外部效应只允许在父链认证完成后由普通执行触发。内层读到带回调的内存时，`preflight` 在回调发生前拒绝 | `dynamic_state_effect_runs_outside_ancestor_transactions_without_replaying_prefix`，候选回调在事务深度 0 执行一次，前缀由旧 3 次降至 1 次，保留 RAM 读和周期事件 |
| `SpeculativeRejectReason::CalleeStateWrite` | 静态查到被调函数写状态时保留当前跳转的互补后继，写入前访问记录的动态拒绝可回滚失败指令并升到普通执行 | `region_merge_callee_have_exception_write_rejects`、`region_callee_register_write_uses_the_arm_guard` 为真实位置验证，已认证前缀的行为继承 StateEffect 夹具，未单独测 |
| `SpeculativeRejectReason::UnknownExtern` | `run_special_primop` 已排除已注册原语、构造子、函数及其他内建，确认未绑定后拒绝。普通执行同一指令会返回 `NoFunction`，不会生成正常叶 | `region_merge_f4_unreachable_unknown_extern` 和策略门控，未单独测前缀上的 `NoFunction` 终态 |
| `SpeculativeRejectReason::RegisterReadAfterWrite`、`SpeculativeRejectReason::RepeatedRegisterWrite`、`SpeculativeRejectReason::RegisterReadWrite` | 访问记录无法合并相应事件顺序。失败指令回滚后，把已有事件与守卫经认证固化，接续普通指令的事件顺序 | 访问记录源码和策略门控，`region_merge_grouped_arrivals_keep_guards_and_register_traces` 覆盖各组事件。三类前缀恢复未分别测试 |
| `SpeculativeRejectReason::PolicyOff` | 当前显式 Off 阻止尝试子合并。无保存点时按当前 Jump 的两侧守卫分片；Force 仍产生致命诊断；采样或 fork 有限时保持原拒绝 | `explicit_off_splits_without_attempting_to_merge_the_child`，旧版 3 条终态，候选 1 条，合并尝试数 1 |
| `SpeculativeRejectReason::Exit`、`SpeculativeRejectReason::Arbitrary` | 当前指令产生普通终止或异常返回。保存点回滚后从同一指令恢复，并由普通接收者保留终态 | `explicit_exit_and_unfiltered_nonreturning_call_keep_their_terminal_frontier` 覆盖显式 `Exit`。`Arbitrary` 仅核对调用位置和配置矩阵 |
| `SpeculativeRejectReason::Assume`、`SpeculativeRejectReason::Assert` | 专用标签仅在区域之外的强制推演入口产生。活跃区域走守卫化 assume 或独立的断言义务与 `SymbolicAssertion` 处理 | `speculation_rejects_assumptions_assertions_and_terminals_before_execution` 检查专用标签。区域路径没有该类型的前缀端到端用例 |
| `SpeculativeRejectReason::AnnouncePc`、`SpeculativeRejectReason::Interrupt`、`SpeculativeRejectReason::ZeroInstruction` | 公告/中断内建在进入真正区域时由 `instruction_effect` 事前报 `StateEffect`。`AnnouncePc` 另依赖 PC 计数，合并前沿不能用一个计数覆盖两种历史 | `speculation_ir_rejects_all_branch_sources_before_side_effects` 检查原始标签。区域内实际可覆盖的类型是 `StateEffect` |
| `SpeculativeRejectReason::SymbolicJump`、`SpeculativeRejectReason::RecursiveEffect` | `SymbolicJump` 的拒绝点要求没有活跃区域。`RecursiveEffect` 没有生产发射点，递归函数的效果仍由调用图摘要传播 | 源码与配置矩阵，无活跃区域的真实触发路径 |
| `SpeculativeRejectReason::ExitUnsat`、`SpeculativeRejectReason::SymbolicAssertion` | 出口不可行，或安全义务未通过。特别是悲观断言面对已合并的可真可假输入时，不能把整组作为一条通过/失败的原路径，要保留旧回放和认证 | `partial_commit_default_keeps_root_exit_rollback` 和前缀义务拒绝测试 |
| `SpeculativeRejectReason::PathTimeout`、`SpeculativeRejectReason::StepBudget`、`SpeculativeRejectReason::FragmentLimit` | 路径存活时间或父级共享预算已经用尽。继续沿原拒绝/回放路径。子片段要先从同一个剩余额度收费 | `PathTimeout`/前缀失败用例、`region_four_way_top_merge_honors_explicit_fragment_limit`、`region_crossing_loop_budget_rejection_preserves_complete_execution` |
| `SpeculativeRejectReason::StackEscaped` | `step` 观察到调用深度已小于区域入口，调用返回已经发生。此处还没有指令保存点，不能重造栈或重放旧 PC | 检查 `step` 与 `Instruction::start` 顺序，策略矩阵明确排除 |
| `SpeculativeRejectReason::RegisterSequence`、`SpeculativeRejectReason::RelaxedRegister`、`SpeculativeRejectReason::IncompatibleState`、`SpeculativeRejectReason::UnionPayload`、`SpeculativeRejectReason::LoopHistoryMismatch` | 汇合点不能构造单一语义等价状态。现有 `JoinPlan` 以原到达状态和守卫交付不同组 | `nested_inner_failure_reasons`、`nested_failure_is_local_to_its_join`，不是逐指令切点 |
| `SpeculativeRejectReason::DepthMismatch`、`SpeculativeRejectReason::SamplingState` | 汇合处步数或受限 PC 不兼容时分别保留实际到达帧及各自计数。准入处如果当前路径已经过采样，则维持已有采样决定。 | 汇合规划共用的拒绝分类和路径限额测试。 |
| `SpeculativeRejectReason::LimitSampling`、`SpeculativeRejectReason::LimitTruncation` | 已由执行限额处理器给出采样或截断决定。保存点不能重新申请预算，准入补片也不能绕过普通 fork 限制 | `speculation_ir_rejects_all_branch_sources_before_side_effects` 和策略门控。分叉限额保持旧路由 |

[各原因的测试与命令](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/reasons.md) · [准入及真实效应的红测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/red.log) · [终态与准入绿测](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/final-admission.log) · [原生求解器原因注入](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/causes/native.log)

## 对照测试与草稿修订

| Sail B64 场景 | off | recursive | flat | 验收事实 |
| --- | ---: | ---: | ---: | --- |
| I1 两层 | 3 | 2 | 2 | 不同字符串在内层 `prop@30` 引起状态不兼容，父区仍合并 |
| I2 四层 | 5 | 2 | 2 | 中间层 `prop@49` 不兼容，内外其余合并保留 |
| I3 相同标签 | 4 | 2 | 2 | 两对相同状态按守卫归组 |
| I4 不同标签 | 4 | 3 | 3 | 三类有效状态保留 |
| I5 中途必需查询 | 3 | 2 | 2 | 两种候选均在 `prop@41` 固化 1 条记录 |

I1–I4 在基线已得到表中路径数，`merge_concrete_values = false` 写在执行限额设置中。I5 用 Sail `bits_str(a)` 触发 `SpeculativeRejectReason::UnknownDeferredMode`，取代草稿的占位原语。基线路径数相同，但会在 `prop@29` 重做。候选仅从 `prop@15` 开始一次根尝试。验收同时检查守卫、返回、寄存器、拒绝点和是否重做。[基线](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-scenarios/baseline/scenarios.md) · [I5 基线机制](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-scenarios/baseline-i5/control-check.log) · [候选](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/stage1b-scenarios/stack-final/scenarios.md)

Rust 草稿修正了跳转目标、API 签名和注入序号，使每种注入都实际到达一次查询。2–5 层的 60 个单点注入检查路径覆盖和上界；30 个深度、切点、组织方式和待办顺序组合检查前缀是否重做。调用链补足为三次真实调用，38 条普通路径与 1 个候选终态等价。不同标签和到达顺序的反例保留。原草稿五项在冻结基线 4 绿 1 红。独立分支 `perf/min-paths-20261124` 承担通用最少路径数验收，本树未改 `join_groups.rs` 或 `region_join_plan_tests.rs`。[修订与日志](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/any-depth/report.md) · [改动前的局部化审查](result-nested-localization-review.md)

基于 Isla `e7c88a402514ed731a4664b812a3d61b80c4e2d3` 的独立工作树 `perf/stage1b-pe-poison-20261123`。按简报保留未提交改动。与阶段 1 共享的 `symbolic_length.rs` 仅在操作数已有候选和守卫时接入嵌套分片，本次改动位于约第 707 和 950 行。[调用位置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/isla-lib/src/executor/symbolic_length.rs)

## 版本、命令与证据

冻结基线与候选使用同一份 RV64D IR 和官方 Z3 `d6c9b4fbb`。LOAD 的两次候选运行采用同一份剥除调试信息的 `isarch`；开关关、开配置逐字对比仅有一行差异。原基线使用当时的 B-retry 配置；候选两组都显式开启九个原因类别，故基线与关闭组的整条 LOAD 变化包含其余候选改动。I 组的 Sail 测试用 B64。[输入来源](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/input-origin.txt) · [源码基线](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/base.txt) · [冻结补丁](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/source.patch) · [修复前含测试的补丁](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/source-with-tests.patch) · [修复后完整补丁](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/final-source.patch) · [关闭组配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/verified-off/scenario-B-retry.toml) · [开启组配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/verified-on/scenario-B-retry.toml)

在 Isla 工作树内，把 `LIBRARY_PATH`、`LD_LIBRARY_PATH` 指向官方 Z3 的 `lib`，把其 `bin` 加入 `PATH` 后执行：

```sh
cargo fmt --all -- --check
git diff --check
cargo test --locked -j 8 -p isla-lib --lib -- region_any_depth_tests region_merge_tests region_arm smt::transaction_tests:: verified_prefix_requires_master region_options_toml_accepts_switches_and_limits region_merge_poison_slots finite_domain_prefix_follows_trace_compaction_and_group_selection partial_commit_nested_retry_operand --test-threads=1
cargo test --locked -j 8 -p isla --lib -- region_options::tests samples_f4_array_reads_keep_constraints_under_arm_guard --test-threads=1
cargo build --locked -j 8 --release --bin isarch --bin isla-property
python3 test/path-merge/run_scenarios.py --path-merge-filter '^I' --bitvector 64 --plugin ../../isla/isla-sail/plugin.cmxs --property-bin-dir target/release --output-dir output/stage1b-scenarios/stack-final/runs --markdown output/stage1b-scenarios/stack-final/scenarios.md
```

修复后的 Rust 集成筛选 310 项通过、21 项按既有标记忽略。前缀专项 5 项通过。CLI 与样本守卫筛选 7 项通过；release 构建通过。Sail 共 15 项通过。此次没有给未跑的全库测试、完整 LOAD DAG 或全局最少组数记 PASS。碰到改动前只验证“整根回退”的旧 Poison 断言，改成检查各片段独立记录、真实守卫与可观察错误。两种行为均有日志。[Rust](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/rust-lazy.log) · [CLI 与样本](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/cli-final.log) · [release](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/release-lazy.log) · [Sail](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/integration/sail-lazy.log)

## 合并 isarch 后的整库测试

**四项原失败均已通过。** 其中一项暴露投影片段被标为成功汇合的记录错误，另三项需要显式区分单结果回滚与多片段交付。用户调整的诊断路径数已通过普通执行等价对照。

受测分支在阶段 1b 提交 `62f2e4ac` 上合入 `isarch@2ca0bb04`，合并提交为 `4300e48f`。合并后原测试程序复现四项失败，诊断开关对照单独通过。以下判定区分实际汇合、单结果探针与允许交付多片段的普通执行。[四项原始失败](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/red.log)

| 测试 | 判定和最小例子 |
| --- | --- |
| `nested_failure_is_local_to_its_join_without_ancestor` | **记录语义回归。** PC 1 的两臂保留不同活跃字符串，普通执行有 3 条路径，保留 PC 2 的子合并后有 2 条。修复前 PC 1 的两个单片段及 PC 2 的子合并都输出 `merged`。修复把承载各片段守卫和事件的记录标为 `Projected`，只有实际完成的存活汇合标为 `Merged`，前缀认证也按此判定。保留“失败的汇合点不得提交”和“正常的子区域必须仍能合并”两个断言。 |
| `current_review_register_order` | **夹具前提变化。** 两臂分别按 A、B 和 B、A 写寄存器。普通 Adaptive 执行可以交付两个组，各自保留写序。旧测试直接调用普通区域入口，又要求只交付一个结果。单结果回滚用例显式设片段上限为 1，保留队列为空、份额不变和不能合并的断言。 |
| `review10_different_register_read_order_rejects_merge` | **同一夹具前提变化。** A、B 和 B、A 两种读序各自可执行。单结果用例继续检查真正拒绝后的主迹没有读事件。普通多组对照逐路径比较原始读写事件顺序、返回值与最终寄存器。真实的 `SpeculationMode::On` 在解释器的符号跳转入口先拒绝；本轮也让该入口测试打开路径合并，检查没有提交任务。 |
| `union_vector_rejected_region_restores_frame_trace_and_solver` | **触发回滚的条件变化。** 布尔返回与字符串返回互不兼容。普通执行可交付两组，一组保留原向量，另一组只更新符号下标选中的元素。单片段配额构成真实拒绝，继续检查原 PC、向量、求解器迹、事务深度和全部四种“分支×下标”的可满足性。另以原配置核对两组互补守卫、两个合法下标及各元素的构造子和载荷。 |
| `merge_diagnostics_execution_is_observational` | **用户调整的 (1, 1) 符合语义。** 内层两臂向局部槽写 0 或 1，外层汇合后该槽已死，三条普通路径均返回 false。保留“诊断开／关各 1 条”、局部拒绝计数大于零和传播计数为零的断言，另与关闭路径合并的三条普通路径作 SMT 等价对照。 |

复核三个策略的记录输出时，失败的 PC 1 共出现六条 `projected`，PC 2 的三个子合并均为 `merged`。旧缓存的 JSON 与二进制记录仍可读，原有类型的编码保持兼容；新投影片段在缓存往返后保留角色和归属。 [修复前记录](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/before-records.jsonl) · [修复后记录](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/after-records.jsonl) · [缓存对照](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/cache-golden.log)

在该工作树以官方 Z3、`CARGO_TARGET_DIR=../unknown-taxonomy-artifacts/target-merge`、`RUST_TEST_THREADS=16` 运行以下两个 release 整库命令，均无测试过滤。第一次编译暴露测试夹具直接构造了含私有字段的限额配置，已改为沿用默认构造后设置两个公开配置项。

- `cargo test --locked -j 16 --release -p isla-lib --lib` 共 1,362 项通过、24 项按既有标记忽略、1 项失败。唯一失败是已知的 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，在 `isarch` 对照程序上复现相同有限域断言。 [整库日志](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/isla-lib.log) · [对照版本的已知失败](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/known-isarch.log) · [原四项在对照版本通过](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/isarch-control.log)
- `cargo test --locked -j 16 --release -p isla --lib` 共 300 项通过。首跑有 7 项在加载工作树根目录的 `rv64d.ir` 时因文件缺失退出。复跑临时链接阶段 1b 探针的同份 IR，使用工作树自带的 PMA 配置，7 项均通过。 [整库日志](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/isla.log) · [首次缺失输入](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/isla-missing-ir.log) · [IR 来源](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/ir-source.txt)

用同一工作树重新构建 release `isla-property`，再运行 `run_scenarios.py --path-merge-filter '^[HI]' --bitvector 64`。7 个场景的 off／recursive／flat 共 21 项全部通过。H1、H2 均为 2／1／1 条，I1–I5 分别为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2 条。临时 IR 链接已移除，三次 scheduler 调用的进程组均已回收。`cargo fmt --all -- --check` 与 `git diff --check` 通过。本轮修复留在 `4300e48f` 工作树，未提交。[Sail 逐项结果](../../../../../.worktree/isla-stage1b-pe-poison-20261123/output/post-isarch-hi/scenarios.md) · [release 构建](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/property.log) · [进程回收](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/cleanup.json)

## 合入阶段 1 后

**五个冲突均已解决并暂存，两库整测未出现新的失败。** 工作树仍处于合并进行中，`HEAD=03614770`，`MERGE_HEAD=7167dd05`（阶段 1 的 `isarch`），没有创建合并提交。`git ls-files -u` 为空，已跟踪文件无未暂存差异，`cargo fmt --all -- --check` 和 `git diff --cached --check` 均通过。

| 同一工作树、release 验收 | 结果 |
| --- | --- |
| `cargo test --locked -j 16 --release -p isla-lib --lib` | 1,373 通过、24 忽略，唯一失败为已知 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。仍是 `finite_domain(previous_level)` 未得到 `Known` 的原断言。[整库日志](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/isla-lib-final.log) · [合并前对照](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/known-isarch.log) |
| `cargo test --locked -j 16 --release -p isla --lib` | 300 项全部通过，含配置解析与真实 RV64D IR 用例。[整库日志](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/isla.log) |
| `cargo build --locked -j 16 --release --bin isarch` | 构建通过；另用同树构建 `isla-property` 运行 Sail。[isarch](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/isarch.log) · [isla-property](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/property.log) |
| Sail B64 I1–I5 | off／recursive／flat 共 15 项全部通过，路径数依次为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2。[逐场景结果](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/sail.log) |

在 `advance_arm` 中，经认证的前缀从失败 PC 恢复时沿用 1b 的普通查询作用域；开启 `symbolic_scalar_resolver` 时，同一次解释器调用也使用阶段 1 的按需栈扩展。以 I5 为例，在标准递归配置上额外打开标量解析器，四种输入的返回值、寄存器和可观察事件与普通执行一致，仍由 3 条路径合为 2 条。`prop@41` 的 `SpeculativeRejectReason::UnknownDeferredMode` 固化一次，保留一条前缀记录。[双开关配置](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/i5-combined/combined.toml) · [校验结果](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/i5-combined/result.json)

远端臂的事件和断言后缀沿用 1b 按当前保存点和逻辑臂导入的接口，每份只交付一次。存活臂随后导入阶段 1 的标量布局，布局与事件共用符号重命名。首轮整库编译还识别了一处文本自动合并没有发现的接口差异：阶段 1 的新测试仍借用后缀，1b 的接口接收后缀所有权。修正该调用后，原有关于重命名目标的有限域、另一符号的可达性和父区回滚的断言全部通过。[首次编译诊断](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/isla-lib.log) · [修复后整库](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/isla-lib-final.log)

两边的测试期望均保留。诊断夹具让内层分别写 0 和 1：外层初值为未初始化 I64 时，三条普通路径与一条合并路径等价；初值为具体 0 时，与两条合并路径等价。两组都要求诊断开关前后路径数相同、局部拒绝计数大于零、传播计数为零。嵌套远端臂的重复读测试只按可达输入输出对齐终态，仍逐条比较各终态内部事件。两个冲突测试文件的测试名集合均等于两边并集，CLI 的 32 个布尔选项也保留两边的完整映射。README 和 CLI 规格已同时列明标量解析器、切点与相关类别选项。[集合核对](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/coverage.json)

两个整库使用指定的 `../unknown-taxonomy-artifacts/target-merge`、官方 Z3 和 16 个测试线程。临时 `rv64d.ir` 链接沿用上一轮输入，收尾时已移除。本轮 scheduler 作业及进程组均已退出。[步骤记录](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/steps.jsonl) · [IR 来源](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/ir-source.txt) · [进程回收](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/merge-stage1/cleanup.json)
