# 循环入口按控制量拆分的实施方案

**方向可行。推荐在普通 IR 调用传参前、函数内循环的入口以及计数被重新定义后的首次使用处拆分。** 在 `ir/regions.rs` 识别哪个定义决定这一次循环的展开，在执行器当场读取它的值。每个可行值交给已有的区域臂执行，片内继续使用原 IR。独立循环函数在返回调用者后汇合，已经进入 STORE／LOAD 读写根的片段在原根出口汇合。只在 `execute_loop_region` 或符号 Jump 里加逻辑会漏掉真实入口。例如 L5 的内层调用在进入区域前已经传了符号实参，L10 首轮改写后的符号判断也发生在区域外。

**固定 SD (4,2) 的逐段成本要单独修。** 旧探针在进入写根前就把段数和段宽具体化为 4、2。首段成功臂在执行下一轮之前仍持有含失败选择的 RAM 版本。入口拆分能去掉混合段数造成的工作，这个固定输入还需要修成功臂的状态选边，并处理真实可达性条件的增长。[固定根如何约束返回对](result-split-by-segments.md) · [四段写侧 PMP](result-segment-growth.md) · [首段原始记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24722)

以下生产代码行号相对简报指定的 Isla 基点 `77c628e2`。调查期间主线已合入出口义务依赖锥重放（`6926a0e0`），实施时沿用其认证接口。本文的性能数据仍署原受测版本。L 组的 CFG 观察器与夹具来自 `cb566775`，已有预集成分支 `da2fb7df` 包含该基点。本文只核对源码、归档 IR 和已有结果，未实施候选，也未启动测试。文中的 PASS 预期供实施时核验。[能力定义](loop-capability/capability.md) · [回归评审](loop-capability/review-astra.md) · [旧矩阵](result-loop-capability.md)

## 1. 从 IR 找到该拆的定义

在 `isla-lib/src/ir/regions.rs:483` 的 `FunctionAnalysis` 旁缓存静态结果。建议把新增分析放在同目录的 `regions/loop_control.rs`。复用集成分支 `RegionCfg::natural_loops` 的前向支配关系及前驱遍历，以及基点 `instruction_operands:507`、`FunctionRegions::analysis:590` 的完整 CFG、地址逃逸信息。按运行时加载后的指令和该函数既有分析键查询。统计用 `LoopLayout` 可以给出待查边界，不能作为控制量分析的结果。尤其要处理先给 `finished` 赋值、随后才测试它的菱形。[区域分析](../../isla/isla-lib/src/ir/regions.rs#L483) · [自然循环](../../.worktree/isla-loop-capability-20261128/isla-lib/src/ir/regions.rs#L296)

建议的静态记录 `LoopControlSite` 保存函数、循环头、回边集合、计数比较点、源位置、动作触发 PC 和正常汇合点。源操作数记录为形参序号或局部槽及必要的字段路径，并带到达定义位置。动作区分调用实参、入口局部值、体内更新后读值。只缓存站点和证明所用的指令，不缓存可行值或选择器。构造步骤如下。

1. 按“循环头支配回边源”识别单入口自然循环，收集所有回边和退出边，内层优先。沿正常回边上的判断向前查定义。对 `finished` 这类布尔槽，跟踪初始化、置真以及控制置真的比较。把提前返回、抛异常、断言失败各自保留为出口。不可约环、存在绕开已识别更新的回边时，保留可证部分，报告未判定的部分。
2. 对比较两侧反查定义，穿过局部 copy、字段投影、已知语义的整数转换、比较、加减固定步长以及分支汇合。一个操作数为循环不变量，另一个为带初值和进度更新的归纳变量，或剩余量本身有递减更新时，登记其控制用途。校验类型、符号性、步长方向及回绕。例如从 0 以 2 为步长直到等于 3，有限的界限值并不能证明循环终止。foreach 的上界计算可以在头之前，while 的头可以是“算比较”的第一条指令。只在证明成立的地方报告轮数，其他地方仍按真实比较逐轮执行。 固定宽度单步无符号减至零有有限上界。直接从位宽生成全部取值会把域分析本身变成瓶颈。只消费已有证据导出的显式候选，无需枚举整个位宽。
3. 在分支写同一槽的位置合并到达定义集合。L10 的 `remaining` 首次是 3，两臂给它减 1 或 2，汇合后得到新值。登记下一次比较之前读取这个新定义的点。决定“减多少”的输入 `x` 保持到执行首轮时才读。对来自本轮 RAM 读、寄存器读或有副作用调用的退出条件，保持其动态求值，即使条件是只有两种值的布尔量。别名写、未知调用、取地址、部分字段写无法证明时终止该条反查。使用 `executor/region_summary.rs:67` 的函数效应摘要判断屏障，再单独证明返回字段依赖。函数无写效应本身不足以推出返回值如何依赖实参。
4. 将循环边界直接取自形参的摘要映射回调用点的对应实参。只有当这个调用必经有关入口、提前移动不会越过副作用或分开本可公共执行的前缀时，才提升到调用前。另可给局部纯辅助函数建“返回字段由哪些实参、只读配置及纯运算定义”的摘要，沿实际调用解析，按调用图处理，递归环停止传播。实现中按已解码的 IR 操作或既有 primop 身份识别，不写函数名、Sail 行号、固定寄存器或 PC 白名单。

| 已读到的形状 | 应生成的动作 |
| --- | --- |
| L2／L4 的 `split` 返回 `(n,bytes)`，调用者取出字段后调用 `write_segments(n,bytes,data)`。体内先测 `i == n-1` 再置 `finished` | 在真实调用前只按参数 0 的 1、2、4 分组。同为 4 的不同输入合用一次调用。参数 1 依赖段数时可随片简化，参数 2 的数据差异继续参与合并。 |
| L5 外层每轮计算本轮的 `m`，L12 的同一个 `n` 依次传给两个循环函数和一个普通函数 | L5 每次调用都重新定域。L12 在第一个循环调用返回后就汇合，公共 `write_middle(n)` 只执行一次并接收合并数据，第二个循环调用重新拆。 |
| 真实写根的 `$18=n`、`$19=bytes` 来自 `split_misaligned`，`misaligned_order(n)` 派生 `first,last,step`，轮尾比较当前下标与 `last` 后置 `finished`。读根结构相同 | 在段数已可用、尚未派生循环控制槽时选 `n`，让原指令在片内生成有正确关联的三个槽。也可在已进入根的首个安全点用当前已求出的控制槽恢复等价分组。若这些槽已建，必须在片内验证并还原所有用于比较和更新的当前值。给旧 `n` 槽赋常量不会改写已算好的 `last`。从中途进入时保留当前下标、已发生的写入和余下轮次。 |

固定配置下 `misaligned_order` 可给出 `(0,n-1,+1)` 或 `(n-1,0,-1)`。反向时仅按 `last=0` 拆会漏掉结构差异。若方向也是自由配置，须保留起点、终点与步长的关联，可在片内沿原方向分支执行。没有证明就不能宣称判断已具体。写根 `@106` 是第一轮译址结果的分支，循环头在它之前（回边 `292→72`），读根的 repeat 回到 `115`。在 `vmem_*_addr` 调用前按地址拆，既过早也可能把多个等价地址分开。[L2 实际 IR](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/l-final/results/L2-split-count-then-remerge/model.ir#L255) · [L10 实际 IR](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/l-final/results/L10-reassigned-loop-control/model.ir#L44) · [读根](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/rv64d.ir#L58511) · [写根](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/rv64d.ir#L58772) · [顺序定义](../../sail-riscv/model/sys/vmem_utils.sail#L94)

## 2. 运行时拆片和汇合

**先定域，再改帧。** 在 `executor.rs:3508` 的正常 IR Call 读取实参，给这种调用补上重试时使用已求值参数的入口。可复用 `symbolic_length.rs:74 eval_operands_before_concrete_choice` 读取冻结的 `Val::Vector` 参数，避免提早强制解析普通数据参数。把拆片放在真实调用计数、推栈和参数绑定（`:3604–3679`）之前。调用探针、trace_call、深度计数和可能读寄存器的实参表达式要分别做到每次真实调用或每次原指令只记一次。Stop、函数假设和特殊调用保留既有优先级。函数内站点在 `run_loop_inner:2486` 经区域停止点、预检、超时及指令保存点后、执行第一条消费指令之前处理。若在 Jump 才发现问题，要能找到未求值的计数操作数。已经缓存了符号布尔条件时，应恢复到已保存的纯比较输入重算，不能给 Jump 的真假两臂改名为“轮数片”。[调用和传参](../../isla/isla-lib/src/executor.rs#L3508) · [Jump 重试](../../isla/isla-lib/src/executor.rs#L2628)

建议在 `executor/region_merge/loop_control.rs` 放入口事务和类型化候选处理。帧中最多保留一次待消费的 `LoopControlRetry`，内容为本站、这次调用作用域、受控的原值与 IR 类型、已求值实参或目标局部槽、剩余候选。优先复用 `pending_retry_operand` 的操作数快照。Jump 已用这个槽保存布尔符号，不在同一槽叠加第二种含义。同一 PC 重试直接消费当前片的候选。执行越过该指令、定义被覆盖、退出作用域或回滚时清除或恢复。 具体化后的槽由后续真实赋值正常覆盖。对 L10 应在两臂写回 `remaining` 后的第一个共同位置，最迟在头部把它复制给比较临时量之前，读取合并后的新槽并拆。若在各写入指令之后立即处理，两侧当时都是具体值，随后仍会被汇合成符号值。片内改实参的副本或当前局部绑定，避免把调用者仍要读的原始 `n` 改成最后一个片的值。该状态必须随帧冻结、克隆和远端重命名，不能依赖只在打开诊断时才更新的 `call_instance`。

| 当前控制值 | 定域和片内表示 |
| --- | --- |
| 具体 `I64/I128/Bits` | 原地执行，无须拆片。仍沿原比较执行零轮或必做首轮。 |
| `Val::Guarded(g,(a,b))` | 遍历这个标量的选择树，保存叶所需的守卫，将数值相同且 IR 类型相同的叶条件取并。每个数值的谓词等价于 `bound == v`。机器整数已有 `primop_util.rs:927 guarded_integer_expr` 可编码为同宽 ITE 再比较。也可直接从叶构造谓词。不要逐个选择器调用 `concrete_values::retry`，否则相同值可能触发多次调用。走共享子树时按节点缓存值到条件的映射。 |
| `Val::Symbolic(s)` | 使用 `smt/finite_domain.rs:603 finite_domain` 的前缀缓存或 `finite_domain/scalar.rs:552 resolve_scalar`。无索引且当前策略允许时，复用 `with_finite_domain:454` 的临时作用域。`Known` 用其穷尽值集。`Bounded` 给出覆盖全部可行值的上界。普通模式在当前完整前提下认证每个相等式，保留 SAT，去掉 UNSAT。任一未决就放弃这次优化。延后模式仅用在当前策略下可认证的域，例如已有确定选择、已认证候选或无需查询的结构证明。单次求解模型只能给一个见证。 |
| 单值、空集、未知 | 已证明单值才可将该次使用换成具体 `Val`。只有当前臂本身已证不可达才关闭空集。未认证的空集、未知或不支持的类型均交回原执行。按声明类型还原机器整数、有符号扩展和 BV 宽度，包括负步长。不得统一转为主机 `usize`。 |

对 `Guarded` 也区分“树的叶覆盖全部值”和“每个叶在当前完整前提下可行”。可复用结构已定的选择剪除矛盾项。有剩余相关约束时，按上表的 `Bounded` 处理。延后模式允许互补分区保留未证活的臂做既有推演，但这种臂不能计为已认证入口。本方案优先在无法确认可行值时沿原执行，以免把不可达候选当成 L 组的真实调用。启用读写合并时仍需能从普通 BV 的常量 ITE 提取候选，不能假设普通位向量和机器整数有同一种 `Val` 表示。[有限域的三种返回](../../isla/isla-lib/src/smt/finite_domain.rs#L22) · [标量认证入口](../../isla/isla-lib/src/smt/finite_domain/scalar.rs#L341) · [机器整数编码](../../isla/isla-lib/src/primop_util.rs#L927)

**片的交付沿用已有区域机制。** `concrete_values.rs:173` 的完整路径会做分支可行性查询，还可能退到普通 fork。`symbolic_length.rs:881 retry_partition` 处理操作数和余集。真正创建两个片的是 `region_merge.rs:640 separate_nested_fragments`，调用时要求已有父区域和逻辑臂，在修改前收取一个新增片段的预算，给两个子臂分别编号。`region_engine.rs:26 branch_arm` 拼成完整守卫。建议按下面两个入口复用同一段推进和汇合代码。[拆片原语](../../isla/isla-lib/src/executor/region_merge.rs#L640) · [操作数重试](../../isla/isla-lib/src/executor/symbolic_length.rs#L881)

1. **有能覆盖循环的活动区域。** 设母臂守卫为 `P`。对已确认的去重值依固定顺序做二分 `E = (bound == v)`、`!E`。两个片各从当前相同 PC 出发，前者持类型正确的具体值，后者持缩短的余集，在同一 PC 继续分。最后一个值由穷尽性及余集前提推出。于是各片的有效守卫为 `P ∧ (bound == v)`，两两互斥且并为 `P`。不要把多个断言依次加进同一个父求解器。每次成功二分调用一次 `separate_nested_fragments`，设好返回帧的重试数据，返回 `Run::Suspended`。它是正常分区，不记录 `RetryOperand` 拒绝。预算不足沿原事务处理。多步拆分失败不能交付半个域。
2. **没有活动区域，或需要在更近的出口汇合。** L2 的生产者可以先在 `split` 内汇合，返回后到达 `write_segments` 时已经没有父臂。以当前调用作消费者建立临时区域，正常汇合位置是调用者的 `pc+1`。执行完整 Call，返回时闭包恢复相同的调用者栈，再交付返回槽、RAM 和事件。不要试图在两次调用各自新建的 `stack_call` 闭包上直接合帧。L5、L12 即使有更大的父区域也用这个短边界，避免后一轮或中间写重复执行。对函数内局部站点，选择支配分析已核实的循环后公共位置。有提前返回时可用本函数的 `FunctionExit`，由父区域继续处理真实的异常或不兼容出口。现有活动区域若恰好在循环头汇合，先让其交付，再从交付后的帧建这个局部区域。若目标比父区域更远，不得偷偷越过父边界。在父边界恢复后重新识别，无法合法建立所有者时走原执行并报告。
3. **不要伪造 IR 分支。** 复用 `concrete_consumer:2503` 的同 PC 双臂和调用后汇合、`prepare_region_base:1271`、`advance_region_arm:1352`、`finish_arrivals`、`delivery::finish`。需要给已有执行入口增加一种“控制值分区”的臂初值和指定的汇合点，与普通 `Choice/Operand` 重试区分。根层第一次拆分由同 PC 双臂事务承担，再在余集臂中调用上述二分原语。现有 `concrete_consumer` 对非 Jump 默认 `pc+1`，对有回边的 Jump 拒绝。局部控制槽若止于下一条指令会立即合回。其区域须覆盖到所选循环出口。单独区分“区域内有环”和“用真实的 Jump 起动循环推演”，因为 `execute_region:1482` 会把 `has_back_edge` 入口导向需要真实 `condition,target` 的 `execute_loop_region:1959`，不能把 `bound==v` 作为该 Jump，也不能为复用接口伪称区域无环。以分区方式起动两臂，片中实际遇到的有环 Jump 再走原循环逻辑。外层存在时保留其原出口和 `pending_branch` 归属。
4. **片内执行与片间汇合。** 让原来的 i、step、访存、异常及数据分支逐指令执行。不能因段数具体就跳过重复写、跨轮读或退出检查。片内数据分支仍可早合。只隔开尚在使用不同控制值的片。在所选出口走 `region_engine.rs:377 finish_arrivals` 与 `join_groups.rs:167 Planner::pair`，同 PC／函数／调用栈且状态兼容才汇合。折叠同侧多个到达时用各自的完整守卫，不能用第一片的 `E` 代替其余片的选择。单臂存活继承该帧及可达域。失败、异常及断言保留各自的有序前缀。L12 出口继续用计数作数据，结果依原输入约束读取。[片段推进](../../isla/isla-lib/src/executor/region_merge.rs#L1352) · [区域消费者](../../isla/isla-lib/src/executor/region_merge.rs#L2503) · [汇合一致性](../../isla/isla-lib/src/executor/region_engine.rs#L779)

### 执行契约

| 场合 | sol 实施时须保持的行为 |
| --- | --- |
| 延后查询与出口义务 | `region_merge.rs:899–1001` 将义务交给开启延后作用域的所有者。临时根复用这个事务外壳，子区域借用父作用域。域穷尽、候选可行、执行安全、最终交付是四个不同判断。`feasible:296` 的延后返回可继续推演，不能证明 SAT。不得用假设 `bound∈D` 自证覆盖，或用当前较窄臂的事实去证明兄弟臂／祖先义务。必要的覆盖反例应是冻结前缀下的 `P ∧ bound∉D`。只有 UNSAT 可缩域。在候选值执行前必须认证的前提遇到禁查、unknown 或超时，保持完整原域。 |
| 部分提交与恢复 | 复用 `prefix_commit.rs:56 Instruction::start`、`:108 restore`、`:179 prepare_frontiers`、`:214 certify_groups`。完整前缀只缓冲一次。切点同时保存到达片及未跑的余集，认证后才交付。嵌套切点交回父层。已有 `prefix_resume.rs:21 active` 时，让原失败指令按既有恢复语义执行，或复用 `:33 split_operand` 恢复已冻结的互补操作数。不能在同一失败指令重开同一控制事务。撤销候选应一并撤销事件、事实和候选帧。 |
| 远端臂 | `parallel_arms.rs:53 entry` 已排除有回边区域等不适合移交的入口。第一版控制分区可用当前所有者本地推进，片内合法的普通区域仍可远端执行。已有远端臂内遇到控制分区也走同套逻辑。若允许带重试状态跨线程，须在 `frame.rs:383 remap_symbols`、`region_arm.rs:314`、`parallel_arms.rs:515 receive` 中随包重命名守卫、参数、当前 RAM 及余集符号。原生 AST 属各自 Context，只能就地重建。取消或导入拒绝沿现有回滚／本地重试流程，每个事件与义务只交付一次。 |
| 限制与超时 | `region_engine.rs:364 charge_fragment_growth`、`region_merge.rs:396 step`、`:1271 prepare_region_base` 继续拥有共享预算。k 个初始值逻辑上增长 k−1，每次增长在创建相应片前扣一次。分区不重置步数、回边计数、路径预算或墙钟。真实 Jump 的深度与签名只计一次，开启采样／限定 fork 时沿用原限制或不启用该优化。`can_split_nested_branch:619` 有明确准入条件。不得仅因控制片多而丢弃余集。中断、程序停止或硬限原样上报。Force 的拒绝位置和 Off 的普通语义均保留。 |
| R9／R15 | 无法确证有限可行值时，输出函数、循环头与比较 PC、Sail 文件和行、定义位置、形参／槽／SMT 依赖和原因，按站点和依赖去重，沿原入口执行。已证有限但过大的 BV 倒计时、存在无限执行见证的 `spin(true)`、未知进度分别分类。L9 复用 `src/property/loop_report.rs:18` 的可证子类。运行时未判界仍须可见。R15 的递归调用拥有不同的栈帧。自然循环分析不覆盖调用图的递减深度。沿用原调用语义，L14 的长跑崩溃由独立集成任务验证，不能据本方案判为修复。 |

本次交付不引入开关、环境变量、枚举截断、模型专用配置或 Sail 改动。沿用既有执行限制只决定这次优化能否合法完成。程序中止要传播到上层，不能记成不可达。[前缀认证](../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L214) · [出口义务](../../isla/isla-lib/src/executor/region_merge.rs#L969) · [远端入口](../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L53) · [L14 独立任务](brief-loop-tests-integrate.md)

## 3. R6 与 R7 的修复点

### R6 已定位到首段的继续帧

在验收探针 `70ca16fd` 的**同一份**日志里，可以从定义直接推出首段成功时应选哪个数组。令 `A` 为选择器 52734，`B` 为 52741，`M₀` 为原 RAM，`W` 为实际完成首段写的 52760。原始定义如下。[定义及成功比较](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24729)

```text
52761 = ite(B, M₀, W)
52765 = ite(A, 52761, M₀)
52762 = ite(B, 2288, 2289)
52767 = ite(!A, 2288, 52762)
52779 = (52767 != 2288)
```

取 52779 为真即得 `A ∧ !B`，可以依次把 52765 选成 52761、52760。取假只能得到 `!A ∨ B`，不能分别给 A、B 赋值。真实顺序是先在 `checked_mem_write@13/@6` 构造两个 RAM 版本，后在 `vmem_write_addr@218` 取比较。紧接着臂 173 在 `@234` 以 `45939 ∧ 52779` 继续，RAM **已经是 52765**，同臂在 `@291` 仍是它。两点之间没有新的 RAM 合并记录，下一段首次 PTE 读也从它出发。因而第一次可见的失配发生在成功侧恢复至首段后半部时。这个序列足以排除“直到下一轮汇合才首次把 W 合回去”。路径守卫携带是另一个同时存在的成本。[创建两层版本](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24722) · [成功臂及回边](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L24733) · [第二段读取](../../.worktree/isla-s1-effect-defer-20261128/artifacts/merge-cond-specialize/accept-root/raw.log#L27944)

源码中 `branch_arm:35` 保存本次取的条件，`executor.rs:2289` 在实际运行子臂时消费。`start_transaction_with_guard:172` 会先翻译守卫。`smt/join_selection.rs:36` 用当前原生 AST 匹配登记过的选择器，`:79 select_join_symbol` 还要求当前子绑定等于当初捕获的操作数。`specialize.rs:31–37` 在未推出选择器、有版本但无 `ram_join` 标记、输出未登记为 join、或绑定核对未命中时，都可能不换 RAM。探针只在**实际替换**时记 `merge_cond_selected`。现场没有这个事件，历史输出没有记录上述各门的判定值。可以确定继续帧没有得到有效替换。单凭这份日志无法进一步把一次具体的 AST 比对认作现场唯一根因。[分支取边](../../isla/isla-lib/src/executor/region_engine.rs#L26) · [恢复帧](../../isla/isla-lib/src/executor.rs#L2289) · [选边条件](../../isla/isla-lib/src/smt/join_selection.rs#L36) · [绑定首次读取](../../isla/isla-lib/src/smt/const_binding.rs#L34)

**推荐把修复落到“实际继续帧＋定义时的选择关系”。** 先在已有 detail 诊断或测试观察点记录 `function/pc/arm`、本次消费的守卫、RAM 前后版本、两个选择器是否推出、输出绑定是否有 join 属性和子绑定是否仍匹配。对照 `@218` 成功臂第一条指令、`@234` 与下一次 `Select`，加一个经真实汇合、标签解包及保存点恢复的小回归。只有这一步显示哪一门失效，才修改对应分支。下列两处足以分别处理“没选中”和“随后又引入选择”。

- 在 `smt/join_selection.rs:36,79,122` 保留现有快速判断。原生匹配失败时，沿守卫**定义时**的 `Var/Not/And/Or/Eq/Neq/Ite` 关系做有方向的局部反查，比较同宽标签常量。真合取、假析取可分别取两项。对标签 ITE 只有一个子项能满足所取比较时才推出对应选择器并继续。用 `(绑定身份, 极性或比较目标)` 去重，截在不支持、两侧都可能、重绑不可辨的节点，不能扫描整份 PMP 定义图。可先用 `finite_domain/prefix_index.rs:621,656 PathConditions::new/definition` 的**无重绑定**前缀恢复原式。若生产现场不能取这个索引，在发表相关 join、标签比较／转发时保留所需的不可变绑定关系，并随定义撤销、重放或重命名。不把裸 `Sym` 当作跨重绑的值身份。原生 AST 首次化简后可能等价但不同形，直接去掉冻结绑定核对会选错重绑值。
- 在 `executor/region_merge/specialize.rs:25` 对当前帧执行替换，并在下次读前用同一个选择结果核对当前 RAM。优先沿求解器已登记的 join 链，`RamJoin` 目前只存一项且这里只检查 `is_some()`。若输出绑定已有可信的 join 元数据，应能从该输出开始追两层。检查计划发布 `region_engine/join_terms.rs:21` 与直达 `region_engine.rs:600 → primop_util/merge_terms.rs:71` 两条构造通路，其中前者使用 `add_join_definition`，后者直接 `define_const/define_bitvector`，直接通路生成的 ITE 并不自动有 join 属性。只为真实汇合的定义补齐相同来源，不给任意数据 ITE 加标记。普通标量、`Val::Guarded`、`SymbolicCtor` 的标签／载荷、寄存器、返回槽、调用者栈和重试参数都按其类型处理。派生表达式若只在内部引用已定选择，按需从冻结定义重建该次新读所需的值。已发布的 SMT 绑定、旧读等式和发生过的事件继续指向当时的版本。[状态选边](../../isla/isla-lib/src/executor/region_merge/specialize.rs#L25) · [计划发布](../../isla/isla-lib/src/executor/region_engine/join_terms.rs#L21) · [直接定义](../../isla/isla-lib/src/primop_util/merge_terms.rs#L71)
- 在 `region_engine.rs:779 prepare_state` 合并后续到达时，以两条到达帧的**当前**数组和槽位为输入。两个成功片已经同为 W 就直接共享 W。其中一个成功片又写了数据，则允许在两种真实写后值之间构造新 ITE。在确实汇入成功和失败出口的函数出口也要重新表达条件后态。若汇合后还要在共同成功域内执行，只继承两侧共同推出且绑定仍有效的选择。不同方向离开该作用域立即失效。可用共有前提在新值首次消费前再选一次。严禁把一侧的选择表复制到公共帧，或在两个独立成功数据中任选一个。[当前 RAM 的汇合](../../isla/isla-lib/src/executor/region_engine.rs#L807) · [汇合后恢复父作用域](../../isla/isla-lib/src/executor/region_engine.rs#L630)

同理，入口片内仍需维护 `n` 和 `bytes` 的关联。例如在 L2，`n=4` 时，`bytes` 的原守卫树只能取 1。若证明该片的等值守卫推出相应的选择器，把**已证明**的方向交给片内 `concrete_choices/select_known`。同一个数值由多种选择产生时只传播它们共有的方向。独立载荷和不唯一的段宽用原表示，等有真实消费者时再处理。这样既避免对同一已定选择重复拆分，也能保存 L4 的两种写入数据。

按 n 分片会自然消除“本轮是否因 *另一种* n 而存在”的混合选择。每片内部的地址转换、PMP 权限、写成功／失败及两种可行写入数据仍存在。R6 的正例是只收回前两层成败选择，保留真实写入及仍可变的数据。选回 W 以后，若下一段 PTE 地址与上一段写地址重叠，仍必须能从 W 读到该字节。

### R7 要保留早先成功的条件

预集成实测已经把两项工作分开。只读核对 `da2fb7df` 的 `LOOP_TESTS_ISARCH_PRE_L` 原始 `pre-l/results/results.json`，B64／B129、recursive／flat 的采样结果一致。L6 的读时已定引用从 1 变成 **0**（1 个有效读样本）。L7 从 5 变成 **0**（4 个有效读样本）。L7 四轮守卫缺省为 **1、13、27、45**，长跑配置为 **1、13、53、91**。运行器因旧 XFAIL 元数据给 L6、L7 都标 XPASS。L7 的 `capability_failures.max_round_guard_ratio` 仍在。此预集成结果独立于 SD 探针，也早于集成任务最终签收。[集成任务及输入](../../.worktree/isla-loop-tests-isarch-evidence-20261128/pre-l/task.json) · [本批结果目录定位](../../.worktree/isla-loop-tests-isarch-evidence-20261128/fast-root.txt) · [旧版逐项结果](result-loop-capability.md)

在 L7，到达第四轮要求前三轮均成功。现行观察器统计原生断言、臂入口前提、事务条件及缓冲断言，包含新读等式。首轮空集计 1。因此首轮仍为 1 时，**1.5 倍门槛要求后轮也只有 1 个节点**。仅去掉 RAM 里的已定 ITE 无法保证这一点。在 SD 中，候选第二段 PTE 载荷自身仅 338 个原生节点，但沿读等式可追到 123,712 个定义图节点。即使把 RAM 读切作叶子，写侧路径守卫还是 **105,325→228,484**。两种采样口径要分别比较。[L7 语义](loop-capability/L7-round-guard-no-growth.sail) · [守卫统计范围](../../.worktree/isla-loop-capability-20261128/isla-lib/src/smt/loop_observations.rs#L34) · [SD 第二段写侧](result-merge-cond-specialize.md)

先在同一轮入口分别列出父进入条件、本轮权限决策、读等式的根和共享子图，原验收统计照常输出。先对同一个完整输入守卫去掉重复合取，利用子区域共同前提把**值选择**从 `ite(P ∧ q, a, b)` 化为域 P 内的 `ite(q,a,b)`。精确条件是两个到达守卫确为 `P∧q` 和 `P∧!q`，或有等价证明。`PreparedFold::prepare` 当前使用左臂的完整守卫作为选择器，适合在此核对共享前提。局部值若跨出 P 的作用域，外层先以 P 保护它再与其他到达合并。两臂的并集、已调度前沿的完整守卫、事件发布守卫及出口义务仍用绝对条件。相邻层使用相同前提时优先共享已有定义，在已经安装 P 的事务内只安装新增条件。在分离片恢复、远端重放和独立认证时恢复 P。用当前前缀逐输入核验 `P ⇒ (旧值=新值)`，并对每个失败输入核验写入止于失败前。[折叠时的选择器](../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L36) · [事务加守卫](../../isla/isla-lib/src/smt/transaction.rs#L165) · [顺序 RAM 的读等式](../../isla/isla-lib/src/memory/sequential.rs#L123)

若分账剩下独立必要条件或可观察的读等式，保留 R7 未达及实数。固定四轮程序可另行验证在同一外部前缀下推演下一轮、以仍在执行的守卫保护该轮的全部效果与提前返回，再在出口还原逐输入的有序读写。这个替代方案涉及断言、异常、未初始化读和调用的可见性。在证明暂停输入不会产生任何效果或失败之前，不作为入口拆分的一部分。引入一个新名字把长守卫藏在定义里、漏算根、抬高首轮分母或丢掉前三轮成功事实都不能用于验收。

## 4. 实施顺序与验收

| 顺序 | 可改位置与独立交付 | 验收内容 |
| --- | --- | --- |
| 1 | `ir/regions/loop_control.rs` 及 `ir/regions.rs` 加静态站点，用已有夹具的实际 IR 写识别单测 | 覆盖 finished 菱形、前测／后测、两端含端点、正反步长、嵌套与重复定义。PTE 叶、前轮写后读、不可约环、取地址或未知副作用给出保守结果。检测写根、读根的段数来源时允许固定配置两个方向。函数换名／PC 移动仍能识别。 |
| 2 | `executor.rs`、`region_merge/loop_control.rs`、`region_merge.rs`、`frame.rs` 与必要的有限域类型转换 | 先跑混合 1／2／4，重复 4 的两个守卫、同 n 两种数据、父前缀排除一个候选、单值、不可证上界、合法负步长、不同 BV 宽度。核对互斥、穷尽及片内实际参数。有余集时停止／重试不漏输入。Call 求值若包含可观察的寄存器读，只允许原指令的一次读。 |
| 3 | 同一执行入口接上局部重定义、作用域和既有事务交付。按需修改 `region_merge/prefix_commit.rs`、`region_arm.rs`、`parallel_arms.rs` | 加 L10 首轮公共写、更新后 1／2、可写成 0 的立即退出例。测试母区域不存在／覆盖整个循环／在头前刚交付、嵌套调用各自建片、回滚后同 PC 的新定义、前缀切在余集中、根出口反例及 unknown、片预算不足、超时取消。对照本地和可移交臂，重命名后对同一输入比较后态、事件顺序和义务。 |
| 4 | `region_merge/specialize.rs`、`smt/join_selection.rs` 以及经定向红测确认需要的定义发布点。守卫公因子另作一项修改 | 以真实数组和标签结构复现 `A∧!B`、取反与未定方向，检查首个新读的 Select 直接用 W、下一次局部汇合继续用 W、失败写前缀及仍自由的载荷。覆盖标签解包、寄存器、调用者返回槽、重绑、远端与事务恢复。再验证同址读回改变下一段地址。后轮必要条件仍能排除失败输入。记录选边增加的原生查询，结构规则应为 0。 |

**L 组的目标按能力逐项签收。** 针对各有限输入，核对独立规格和 off 的返回值、后态、读写地址／宽度／值／顺序、退出或异常及守卫表示的输入集合。另查正常出口确实回到指定 PC 和公共调用，避免只在最后一次性汇合却漏掉轮内工作。全程不以成功根、路径、终态或叶的数量作判据。

| 场景 | 实施后的预期及观察点 |
| --- | --- |
| L2、L4、L5 | R3 预期转 PASS。L2、L4 的入口实际收到 1、2、4 各一次，L4 按 8 个输入验写入。L5 的两次外层迭代各产生 1、2，合计 `[1,1,2,2]`，也按各自调用归属检查。计数判断 `symbolic_loop_decisions=0`。 |
| L10、L12、L13 | R11、R13、R14 预期转 PASS。L10 的初始调用仍传符号 x，只在控制量重写后拆。L12 两次循环各接收 1、2，公共写接收符号值一次，最终仍输出输入对应的 n。L13 两处入口各接收 0、2。n=0 的 while 无写，repeat 有首写。n=2 时两者各写两次。 |
| L6、L7 | 维持 L6 已实测的 R6 读时零残留，预期集成更新期望后 L6 为 PASS。L7 也要保持有有效样本的零残留。R7 仍待守卫改动后实测。入口拆分不会给固定四轮带来可分的新计数。 |
| L1、L3、L8、L9、L11、L14 | L1 保持逐轮数据汇合，L3 相同控制的不同数据共用一次入口。L8、L11 按每轮实际读出的数据决定提前退出。L9 核对分类、源码位置、依赖与诊断完成。保留 64 位递减反例。L14 对照每层调用／写入和回程值，长跑崩溃按独立集成任务的受测版本列结果。 |

**命令和真实指令。** 实施者在独立 Isla 工作树先跑新加的定向 Rust 单测（例如 `cargo test --locked -p isla-lib loop_control`、`cargo test --locked -p isla-lib merge_cond_specialize`，名称随测试落点确定）。再从对应上层运行 `make -C isla test-path-merge PATH_MERGE_FILTER='^L'`、`make -C isla test-path-merge`。覆盖 B64／B129、default／long、off／recursive／flat 及运行器既有的逆序对照。以当时集成基点逐格比语义、实际入口、读时引用、守卫和错误。原有 XFAIL／TODO 和工具未完成项单列，不降低期望。[矩阵入口](../../isla/Makefile#L22)

真实验收分两次。先用**未固定段数**的 SD 检查原根前缀的分片并集，预期 `n=1,2,4,8`，按当前模型保留各自 `bytes` 和数据相关性。对 LOAD 检查相同段数入口及按段组装的读取结果。再用**已固定**的 SD (4,2) 在每段同一写侧 `pmpCheck@0` 量单次耗时、扫描轮数、入口守卫和地址，跟踪第二段第一次 PTE 的选用数组。历史四段在各 64 轮时为 **4.00、16.59、30.07、45.52 秒**。只加入口拆分，最保守预期是固定档仍有该增长。选边与守卫修复的目标是后面每段 ≤ **同一轮实验首段 × 1.5**。若首段为 4.00 秒，就是每段 ≤ 6.00 秒，不能用历史首段给新机器定绝对线。SD (8,1) 同样逐段核验。节点共享带来墙钟波动，记录各段实数与未到达的采样点。[逐段数据](result-segment-growth.md) · [对照输入与节点](result-merge-cond-specialize.md)

以上为后续实施验收，设计任务没有安排新的服务器作业。定位实验先用 30 秒到 1–2 分钟的短窗（如程序 120 秒、外限 150 秒），不足时逐步放宽。固定根前缀本身可超过短窗，记录是否进入根及有效根内时长。对照保持同一 IR、配置、输入、线程数与采样点。远端优先 4090，短探针 `-T 32`。选择本机则基线和候选均 `-T 64`。最后才做 STORE／LOAD 各 7200 秒程序限时、略长的收尾外限，核对完整 DAG、无未完成执行及导出样本通过 `--check-samples`／judge。若固定档尚未取得四段或八段的完整数据，逐段性能及 R10 继续列为未验。
