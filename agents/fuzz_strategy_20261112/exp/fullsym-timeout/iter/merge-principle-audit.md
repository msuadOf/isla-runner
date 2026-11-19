# “能合并就合并”原则审计

**优先修两处。第一，把长度、索引等具体消费者的分叉留在当前指令内，算完就汇合。第二，让一个 union 标签能携带不同位宽的负载。** 在指定 LOAD 的快照 366 中，前者对应的 `retry_operand` 是已结束根尝试中累计耗时最大的拒绝标签（27,398 线程秒），后者对应最多的值错误（2,432 次位宽差异）。例如两臂都返回 `Ok`，一个装 32 位，另一个装 64 位。调用者只检查是否成功时，今天仍可能把后续计算执行两遍。

**按用户裁决，`merge_concrete_values` 应缺省开启，普通寄存器读写顺序应继续缺省忽略。** 单开前者解决不了不同位宽，也覆盖不到普通寄存器最后写入的合并。入口处最值得放宽的是普通函数的传递效应摘要。快照中 400 次根 `state_effect` 有 201 次在 `translateAddr@13`。预检本身很便宜，它的代价是让本有机会一起执行的臂分开，日志未计出这个后续代价。

**合并的判据应放在下一步要执行什么、以及按输入能否还原原行为上。** 同一调用延续上的良类型值、寄存器后态、可回滚内存都可以按原分支守卫选择。异常、循环继续和不可回滚的外部动作各有自己的执行条件，不能把它们当成普通返回。保留这些条件后，正常的兄弟臂仍可合并。当前代码已支持部分循环续配、多组根发布和条件事件，缺口在它们的组合和覆盖范围。

## 1. LOAD 中实际发生了什么

开始审计时 Isla 子模块与父仓 gitlink 均为 `adfd96bc`。交付前二者推进到 `36188bb2`；复核两版差异仅新增 path-merge 场景和测试索引，本文引用的执行器、配置和 SMT 代码相同。日志来自较早的 `4bb6a77b`、原 RV64D IR、LOAD、T32、PMP count 64/usable 32、no-SMT。该次运行显式开启有限域枚举、延迟出口检查、两类模型异常过滤和 match failure 过滤，步数和嵌套深度不限；未启用具体值合并。选固定快照 174 对齐既有审查，另取 366 排序，两者是同一次运行的累计读数。366 还有 89 次区域尝试在途。以下为源码审计及旧日志复算，没有当前版本的整条 LOAD 用时或运行验收。[运行参数](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/argv.txt) · [配置](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/scenario.toml) · [原始日志](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log)

### 按根尝试实际耗时排序

以 `merge_timing_site` 的 `key.outcome` 汇加同一快照的 `root.count` 和 `root.wall_seconds.sum`。根计时含其全部内层工作，已经归给根的时间不能再加内层时间。记录局部拒绝后成功交付多个组也可以按原拒绝标签收尾，所以一条计时记录不等于一次普通分叉。

| 快照 366 的结束标签 | 所有层次数 | 其中根次数 | 根累计线程秒（约） | 解释 |
| --- | ---: | ---: | ---: | --- |
| retry_operand | 559 | 223 | 27,398 | 区域内需要按候选重试，两侧均保留时容易退回入口。223 次根均在 clint_load@38 |
| union_payload | 1,579 | 166 | 22,611 | 共享标签下负载无法合并，含完整汇合后保留片段的情况 |
| smt_error | 47 | 30 | 9,703 | 根均为 checked_mem_read@13，另外 17 次在 PC 6。结束标签没有给出这 47 次的逐次底层错误，不能都归因为超时或某一长度操作 |
| incompatible_state | 278 | 226 | 159 | 根中 200 次在 vmem_read_addr@222。其具体 I64 冲突有明细 |
| state_effect | 400 | 400 | 3.71 | 其余站点包括 vmem_read_addr@137（49）、translateAddr@102（36）、translate_TLB_miss@79/103（各 32）、execute 三站（各 15）、translate@3（5） |
| success（参照） | 458,222 | 3,702 | 91,012 | 完成一次区域尝试；该数字不代表终态数 |

线程秒是并行工作线程在这些尝试内的墙钟时间之和。按根次数排序则为 state_effect、incompatible_state、retry_operand、union_payload、smt_error。两种排序回答不同问题，均无法换算为修复后的加速比。归因入口见 [try_region](../../../../../isla/isla-lib/src/executor/region_merge.rs#L801) 与 [计时口径](../../../../../isla/isla-lib/src/executor/stats/merge_timing.rs#L189)。

### 从汇总键追到槽和叶值

同一快照按 `merge_value_summary_key.key.stage/at.function/at.pc/difference` 分组累加 `count`。表中“值错误”只取 `merge_states`，“局部标记”只取 `local_join_rejected`。括号为快照 174 的数；行号为 raw.log 的物理行。

| 位置 | 值错误 366（174） | 局部标记 366（174） | 明细中的实际差异 |
| --- | ---: | ---: | --- |
| clint_load@38/56/74/92/110/128 | 1,751（878） | 1,020（516） | 行 4283，RETURN 的 Ok 负载 BV64/BV32 |
| checked_mem_read@6/13、mmio_read@2 | 351+330（201+162） | 234+165（134+81） | 行 4378、4307，Ok 的字段或负载 BV32/BV64 |
| pt_walk@157/210/226/345 | 634（482） | 160（116） | 行 6507 的局部槽生成初值后 Ok.ppn 为 Poison/BV22，初始形态错误 406（296）。行 6512 的 Ok.level 为 I64 0/1，具体值错误 228（186） |
| satp_mode_width_forwards@1/6/11 | 312（204） | 78（51） | 行 3729–3734，同一返回槽出现 57、48、39 |
| vmem_read_addr@222 | 200（121） | 0（0） | 行 4404，局部槽 $35 为 I64 0/1，整次拒绝 |
| 合计 | **3,578（2,048）** | **1,657（898）** | 366 的值错误含 2,432 次位宽、740 次具体值、406 次初始化差异 |

快照 174 的总表在行 41435，366 在行 82613。366 有 44 个键、5,235 条诊断，打印 132 条明细，抑制 5,103 条；`concrete_values.created/forks/consumer_regions/rejected_consumers` 都是 0。快照 174 独立按日志顺序匹配 `(task,attempt,at.function,at.pc)`，在同站点局部标记之后找到 **37 次**桶内值失败、23 个组合，其中普通具体值 4、union 具体值 9、union 位宽 12、union 初始化 12。按既有审查的无回边站点口径，从 2,048 个值错误扣 1,019 个完整汇合首错，重建约 **1,029 次**桶内失败（153+362+148+366）。37 已包含其中。366 以同口径得 3,578−(1,657+200)=1,721，仅为站点重建。全桶尝试分母未记录；这三类数字均不能作为少走了多少条路径的依据。[分组审查及扣除方法](groupmerge-review.md#同桶失败有多少) · [诊断限流](../../../../../isla/isla-lib/src/executor/stats/merge_diagnostics.rs#L676)

## 2. 缺口、影响面与优先级

位置以 `isla/isla-lib/src/` 为基准。表中 `region_merge`、`region_engine`、`region_summary`、`symbolic_length`、`concrete_values` 指 `executor/` 下的同名 Rust 文件。P0 涉及可观察语义或上述主要重复工作，P1 涉及多个执行入口，P2 为较窄的策略或辅助接口。“未单列”表示日志没有适用的独立计数。

| 缺口 | 文件、函数、行 | 拒绝证据 | 原则判断 | 建议与影响面 | 优先级 |
| --- | --- | --- | --- | --- | --- |
| 具体操作数有多个候选，退出整个区域 | symbolic_length::fork_symbolic_value:459、fork_retry_operand:652；executor.rs::run_loop_inner:3276 | retry_operand 559，根耗时最高 | 强烈违背，可在当前消费者后重合 | 把已求值参数、候选与补集交给本地臂；按原 PC 执行一次再汇合。涉及长度、转换、索引、单态化及错误出口 | P0 |
| 同标签的不同位宽 | primop_util.rs::merge_val_inner_mode:879、build_ite_with_inner:381；region_engine::merge_states:806 | 位宽 2,432，全在 union | 强烈违背，限制来自单一 SMT sort | 保留标签域内的原位宽和值；只在要求固定宽度的操作处按宽度求值，覆盖局部、返回和寄存器 | P0 |
| 具体 I64、字符串及复合值 | primop_util.rs::concrete_kind:837、merge_val_inner_mode:864；region_engine::merge_states:779、859；concrete_values::resolve_value:31 | 740 个具体值错误，采到的叶是 I64；A3 字符串有历史 XFAIL | 强烈违背 | 默认开已有 Guarded，补齐寄存器和按字段消费，避免读另一个字段就拆开全部负载 | P0 |
| Uninit、活跃缺槽、Poison | region_engine::merge_states:688–778；region_engine/poison_slots.rs::prepare_local:65 | pt_walk 406；缺槽无独立计数 | 活跃槽可合，覆盖前不读的槽已有局部优化 | 保留每一臂的存在性、同一初值身份、活动标签和原操作的 Poison 行为；涉及 vars/lets/返回、缓存 | P0 |
| 多臂合并依赖到达形态与顺序 | region_engine::finish_arrivals:297；region_engine/join_groups.rs::merge_compatible:32；region_merge::publish_join_groups:889 | 局部标记 1,657，不能全算成多余组；174 约 1,029 次桶内值失败 | 同一延续可构造时违背 | 先收齐按延续规划，值域一次构造；两路、多路、两个组织者共用，避免重复试事务 | P0 |
| 兄弟组的读取去重早于组投影 | region_merge::AccessLog::record_read:78、promote_initials:1239；smt/transaction.rs::project_logical_arm:475 | 四叶反例为源码推导，LOAD 未单列 | 可影响语义，分组改造先修 | 读事件记所有消费臂及其守卫，按组保留一次共享前缀与每个分支独有的读；涉及前态导出、缓存和 judge | P0 |
| 可能有副作用的被调函数堵住整个入口 | region_merge::try_region:529、preflight:300；region_summary::instruction_effect:273 | 根 state_effect 400，translateAddr@13 占 201 | 把“可能”当成“已执行”违背 | 普通调用延后检查；直接指令也应移到活动域，真正执行前交付带守卫的效应请求。影响所有跨调用区域 | P1（入口优先） |
| 直接内存写、任意设备、地址写 | primop/effects.rs::effect:278；region_merge::preflight:330；executor.rs::assign_with_accessor:957；memory.rs::Memory::read:566、write:954 | 共用 state_effect，未按内存种类分账 | RAM 和可判定目标可合；不透明外部动作有边界 | RAM 用带守卫的写集合/数组和别名读回，设备用事务状态及单次提交；引用解引用与总线写分别处理 | P1 |
| 有序寄存器、松弛历史、条件读取 | region_engine::merge_states:821、891、936；register.rs::merge_relaxed:335 | 严格次序未单列；默认无序已能合普通后态 | 无序基线符合；要求一个全局总序会少合 | 在臂内保持数据依赖，必要时投影原事件偏序和可选旧写；影响读足迹、事件读者与松弛读 | P1 |
| 循环的继续臂、多组根出口、异常出口不能自由组合 | region_merge::execute_loop_region:1426、1527、1623、1744；region_engine::append_loop_exit:231 | 代码分流，未单列；现有 D2 仍 TODO | 部分已做，合并被单一出口和单份续配限制 | 按“继续位置/正常返回/错误/效应”各收一组，根与内层共用批次；只让同一延续共用帧 | P1 |
| 深度、循环计数、采样及预算 | region_engine::merge_states:663、charge_fragment_growth:284；region_merge::step:245、try_region:513 | 366 未列相应计时标签，运行不限步数、深度 | 不带历史硬合会改变显式策略；整区退出可改善 | 按守卫保留策略历史，资源上限切段并交付在途片段。涉及带限额的用户 | P2 |
| 静态单一汇合、跨帧返回、辅助 ITE | ir/regions.rs::compute_region:693；executor.rs::run_loop_inner:3041、3118；primop_util.rs::ite_phi:708、merge_val_nary:961 | 上述 RETURN 实例；独立调用返回与辅助函数无计数 | 共享真实调用延续可合；按相同 PC 合会出错 | 记录动态调用者、目的槽、父区域和公共约束，复用值构造器；独立根须有共同输入/前缀证明 | P1 |

### 值与寄存器的准确边界

- 同宽 Bits、同型 Bool/enum 和可表示的符号标量已有 ITE。不同标签的 ctor 可组成 `SymbolicCtor`，只对**重叠标签**递归合并负载，嵌套失败常被折成 `UnionPayload`。同宽也不是充分条件，例如严格路径上的不同具体 I64；不同 MixedBits 分段也未普遍归一。固定宽类型真的收到错宽输入应保留类型错误，可变宽类型必须保留长度。不能直接补零来消掉日志中的 BV32/BV64 差异。[值合并](../../../../../isla/isla-lib/src/primop_util.rs#L864)
- struct 在严格合并中检查字段数及键并逐字段递归；同一合法结构内一个字段失败可阻断整帧。等长 vector 已逐元素合，不同长度直接失败；不同 list 或 Ref 没有通用选择表示。应对变长值保留长度/下标可达域，对引用保留目标及别名；真正缺声明字段的结构仍报告错误。帧内两个 I128 具体值有专门 ITE，嵌套负载和寄存器没有同一特例。不同字符串、I64 在开关启用时可在 vars/lets 及受支持的复合负载内合成 Guarded，消费者仍可能递归扫描整个值。详细值类型方案沿用[全函数值合并设计](total-merge-design.md)。
- 两臂都到 End 的非 RETURN 局部具体 I64 可剔除，静态确认可丢弃的区域新局部也可剔除。余下 Uninit/Init 会尝试按声明生成初值，再做真实值合并；同一个 Uninit 不能在重复读取时生成两个互不相关的值。可选 Poison 优化仅处理满足读取条件的局部槽，不能把活动的 Poison 当“随意选另一边”。[状态合并](../../../../../isla/isla-lib/src/executor/region_engine.rs#L646)
- 普通寄存器无序模式按寄存器与完整字段路径记录前态读足迹。写后读取当前臂最新值，最终写按寄存器归并；仅一侧写须保留另一侧的原值，一侧独有读取记守卫。严格模式另核对共享读序列、写偏序，部分组合还对第一次读建偏序。顺序要求与寄存器值依赖应分开。松弛寄存器在无序模式已有最后写、旧写和既有读选择的合并；仅保留最后写会缩小可读值集合。[读取与写入](../../../../../isla/isla-lib/src/executor/region_merge.rs#L78) · [松弛寄存器](../../../../../isla/isla-lib/src/register.rs#L335)
- 一个具体的投影缺口是四个独立叶都读 R，共享前缀没有读 R。第一个叶发布 ReadReg，随后兄弟继承 published_reads，虽实际读 R 却抑制同名事件；最终分属不同组时，兄弟看不到第一个叶的私有事件。根只补发最终写。条件内存读已有另一条通路，按投影后读写事件序号登记读和原守卫，目前未提供对称的条件写记录。下游若需要每次访问，必须按输入投影事件及先后关系；单看最终寄存器值检不出漏读。[分组反例](groupmerge-review.md#路径守卫和状态实际保留到哪里) · [内存读取登记](../../../../../isla/isla-lib/src/executor/region_engine.rs#L190)

## 3. 拒绝标签逐项对照

`SpeculativeRejectReason` 有 47 个变体。`is_join_rejection` 只选下表前五个供普通出口局部保留，循环退出折叠还单独接纳 `StateEffect`。`branch_decision` 是旧推演的分叉屏障，仅在 `SpeculationMode::On` 时报告标签，普通执行 Off 放行。许多调用点另外要求 `region_execution.is_none()`；不能从枚举名推断今天每个 region 都会拒绝该操作。计数沿用第 1 节，其余标签在 366 的已结束站点计时中未单列，不能据此宣称不可达。下表的“层”同时给出修改影响面。[标签定义](../../../../../isla/isla-lib/src/executor/speculation.rs#L21) · [局部保留名单](../../../../../isla/isla-lib/src/executor/region_engine.rs#L273) · [分叉屏障](../../../../../isla/isla-lib/src/executor.rs#L1988)

| 标签 | 位置（函数及触发代码行） | 何时拒绝或保留独立路径 | 判断、应改行为及优先级 |
| --- | --- | --- | --- |
| IncompatibleState | region_engine::merge_states:660、744、806、885；close_arm:178；region_merge::try_region:842 | 活跃槽缺失或值无规则等；未单独分类的臂执行错误也能映射到它 | P0，值应合；错误应保留原类型及守卫，不能全部送进值分组 |
| UnionPayload | region_engine::merge_states:806、836、885；primop_util.rs::merge_val_inner_mode:909 | 合 ctor 时，同标签下递归值构造失败；不同标签可独立存负载。SMT 错误和超时单独传播 | P0，给同标签负载保存类型和各自有效域 |
| RegisterSequence | region_engine::merge_states:905、919、966 | 有序时共享读序列不匹配，或合两臂写/读偏序形成环 | P1，默认忽略顺序；要求事件的读者按守卫投影，而非强定同一总序 |
| RelaxedRegister | region_engine::merge_states:821；register.rs::merge_relaxed:335 | 有序且碰到松弛寄存器或旧写即拒绝；无序有专门历史合并 | P1，保存每臂可读的旧写、最后读及其条件，检查两臂所有可选结果 |
| LoopHistoryMismatch | region_engine::merge_states:670 | 设了每循环回跳上限，两侧计数表不等；属于可局部保留类 | P2，按守卫保留循环计数；下一次回跳只截到限成员 |
| DepthMismatch | region_engine::merge_states:664 | 设了路径深度上限且控制流步数不等，向外传播；这里的深度是步数 | P2，带守卫的剩余步数；不能随意取最小或最大值代表两臂 |
| SamplingState | region_merge::try_region:513；region_engine::merge_states:675 | 入口已有被采样分支，或启用 PC 限制且两侧任一写目标 PC | P2，保留选择来源、路径签名、PC 及相应计数；不能恢复已被用户排除的域 |
| StepBudget | region_merge::step:274；executor.rs::run_loop_inner:2148 | 实际步骤耗尽共享预算；部分回边可续配，另有机制处理结束边界 | P2，限额本身合理；在切点交付已完成组与剩余工作，避免从入口重做 |
| NestingLimit | region_merge::try_region:572；concrete_consumer:1867 | 区域嵌套超过显式上限，具体消费者开子区域也检查 | P2，显式上限仍生效，用就绪队列或切段续执行；区分调用栈深度 |
| FragmentLimit | region_engine::charge_fragment_growth:284、finish_arrivals:370、append_loop_exit:257 | 局部保留需额外片段时，根共享的剩余额度不够；普通分组按 k−1 扣 | P2，先合相同延续，溢出时按守卫交批；不应把额度当成值不兼容 |
| NoJoin | ir/regions.rs::immediate_postdominator:413、compute_region:702/712；region_merge::region:390 | 找不到公共后支配点，或某尾部无到正常出口的支配信息且不属于受支持失败尾 | P1，给返回、错误、循环继续各设出口。无退出证明的循环保留未完成前沿 |
| HasBackEdge | ir/regions.rs::compute_region:722；region_merge::region:391、concrete_consumer:1872 | 普通闭包验环且未启用有环分析，或消费者的 Jump 使用无环候选。启用时只放行闭包检查中单独的回边拒绝 | P1，在同一循环头合继续成员，形成可执行下一轮的状态 |
| ExceptionCheck | ir/regions.rs::compute_region:699；region_merge::region:392 | 被 CFG 标成异常检查的 Jump 不立普通区域 | P1，正常/抛出分别记守卫，在同一处理点汇合携带的异常值 |
| RegionEscaped | region_merge::step:269、preflight:313、region:393；region_engine::close_arm:182 | 实际离开节点集、静态出边越界、未获许可的不返回调用，或臂意外结束于非挂起出口 | P1，给真实出口建标签与到达记录；控制流元数据损坏须单报 |
| StackEscaped | region_merge::step:257 | 实际调用栈退到区域入口层以下 | P1，返回后按动态调用延续对齐；仍在不同调用者的帧不可直接混用 |
| StateEffect | region_summary::instruction_effect:273；region_merge::preflight:330、fold_loop_exit:1306、execute_loop_region:1744；executor.rs::assign_with_accessor:957 | 直接效应或调用摘要、特殊内存读、全局模式间接引用写、不能折的循环出口或已积累退出前缀遇到不支持的继续形态，共用标签 | P1，给诊断分来源，RAM/寄存器状态用条件更新；推迟不可回滚动作至明确提交点 |
| UnknownExtern | executor.rs::run_special_primop:1724；region_summary::instruction_effect:306 | Unknown 在静态入口可过，真正到达无实现的 extern 才拒绝推演，普通执行仍报错 | 语义边界，P1。只暂停该守卫；有精确模型或效应契约时恢复 |
| RecursiveEffect | region_summary::function_effect_summaries:67、255；speculation.rs:37 | 当前无生产代码构造此标签。调用图强连通分量对实际效应求不动点，不因递归本身拒绝 | 已符合，无需开关；递归仍受真实效应、步数和终止性约束 |
| CalleeStateWrite | region_summary::function_effect_summaries:229；region_merge::record_write:207 | 严格模式被调函数写寄存器/全局 let，或摘要识别到间接目标。普通全局写在 global_state 下已可记账；defer 只跳过传递 StateEffect | P1，按可解析引用目标记录同一份条件写集，未知目标按守卫延后 |
| RegisterReadAfterWrite | region_merge::AccessLog::record_read:94 | 严格、非 global_state 下已有任一寄存器写又读 | P1，使用臂内当前值并区分前态依赖，无须为了顺序分路径 |
| RepeatedRegisterWrite | region_merge::record_write:215 | 严格、非 global_state 下重复写同一寄存器 | P1，后态取最后写；需要逐写迹时另存条件写事件 |
| RegisterReadWrite | region_merge::record_write:218 | 同模式已读某寄存器后再写该寄存器 | P1，保留原读所引用的版本及最终写 |
| PolicyOff | region_merge::policy:231；executor.rs::run_loop_inner:2335 | 两侧可行，嵌套位置策略为 Off，不能在父推演里直接普通派活；断言回放也暂关 Adaptive | P2，尊重显式 Off，允许父级接回其结果；断言只回放有关的域 |
| SymbolicJump | executor.rs::run_loop_inner:2320 | 普通推演、无区域时遇符号 Jump；当前区域有独立的可行性和嵌套处理 | P1，具有共同延续的普通推演交给同一组织者；没有推演的普通 fork 仍可作参照 |
| Monomorphize | executor.rs::run_loop_inner:3185、3276 | 指令需取具体值，模型取值以外仍有可行余集时会触及分叉屏障；no-SMT 只在结构上能取单值时直接前进 | P0，保留当前值与余集，按实际消费者和后继合回，余集不得漏掉 |
| ExpressionRetry、UnaryRetry、BinaryRetry、VariadicRetry、SpecialCallRetry | executor.rs::run_loop:2090；run_loop_inner:2556、2638、2680、2898 | 分别为表达式、一元、二元、多元及特殊调用的已求值操作数需长度、转换或条件重试。上述五个上层标签均在无 region 的推演处拦截 | P0，共用局部重试出口；不重复求值带读事件的参数，不因换了入口再造一套分叉 |
| IntegerConversion、RetryCondition | symbolic_length::retry_symbolic_length:103、109、115 | 无 region 推演的底层入口分别遇转换范围、重试布尔谓词；有 region 则传正反条件给 fork_retry_operand | P0，分别保留转换成功/原错误域、条件真假域；按指令结果合回 |
| SymbolicValueEnumeration | symbolic_length::fork_symbolic_value:479 | 无 region 的推演进入枚举屏障；正常执行还可走有限域或求模型 | P0，用有来源的候选域，不为每个具体候选复制后续程序 |
| RetryOperand | symbolic_length::fork_symbolic_value:509、fork_retry_operand:668；concrete_values::retry:81、108 | region 遇 Known 多值直接拒绝；其他重试的两侧都可行或未排除时也拒绝，只有一侧可行则能就地重试。Guarded 消费者已有独立子区域通道 | P0，推广子区域通道到有限域与补集，携带原前缀；区别 Known、Bounded、Unknown |
| AnnouncePc、Interrupt、ZeroInstruction | executor.rs::run_loop_inner:2756、2807、2837 | 分别为 PC 限制下 announce 的符号 PC、可触发也可不触发的中断、启用零编码退出且零和非零都可行。直接效应预检也可能先挡住 | P1，按守卫记录通告、设备状态和停止出口；只合有相同后继的成员 |
| LimitSampling、LimitTruncation | executor.rs::run_loop_inner:2260、2269、2296、2382、2493、2730、3299 | 限制处理器要求采样/具体化或截断时遇推演屏障；涉及 Jump、回跳、调用或单态化的相应限制 | P2，显式策略作用于各自守卫，把被截域作为带原因的出口；不把未探索域算作完整合并 |
| Assume、Assert | executor.rs::run_loop_inner:2529、2583；region_summary::instruction_effect:282 | 无 region 推演遇 assume 或乐观/悲观 assert；region 已豁免这些直接原语，部分符号断言另有动态拒绝 | P1，assume 加带守卫的约束；按原断言语义表示失败域并保留证明义务 |
| SymbolicAssertion | executor.rs::run_loop_inner:2597、2628；region_engine::close_arm:153；region_merge::try_region:512、628、650、876 | 悲观符号断言、非整臂可删的失败、根义务有反例或失败快照可达，均可触发；回放中也挡重入 | P1，分开失败域与继续域，验证冻结的义务。可达失败不可当作整臂死 |
| Arbitrary、Exit | executor.rs::run_loop_inner:3355、3374–3398 | Arbitrary 在普通语义下以 Poison 返回（有调用者会恢复）；Exit 有显式终止、匹配失败、断言失败。过滤的 match 可先成为死臂，部分断言由 close_arm 处理 | P1，按返回/终止种类交付；入口过滤须有用户配置，真正的错误叶保留来源 |
| SolverUnknown | region_merge::feasible:164、try_region:633、676；region_engine::close_arm:137；symbolic_length::fork_symbolic_value:567 | 真实查询未知、延后义务不确定等；根候选退出 UNSAT 也借此标签回退，因为可能另有继续臂 | 认证边界，P1。分开 Unknown、已证退出不可达、继续域待查；仅删已证死域 |
| SmtError、Timeout | region_merge::try_region:839、860；region_engine::close_arm:171 | SMT 错误或执行超时分别分类。no-SMT 缺必要操作也可产生 SmtError；求解失败按配置传播/弃路，Force 还有失败契约 | 边界，P1。冻结未认证工作与已结束兄弟；绝不以错误/超时证明不可达或成功。47 个 smt_error 无逐条原因拆账 |

## 4. 哪些缺省值该改

区分库入口、完整符号 DAG 入口、实验 TOML。库的 `ExecutionLimits::default` 不开合并；`isarch` 的符号 DAG 入口通过 `for_symbolic_dag` 缺省开启，并联动 global_state 和 loop_analysis。两种组织策略共用状态与收尾规则。配置 DTO 的缺省值见 [PathMergeConfig](../../../../../isla/isla-lib/src/config/path_merge.rs#L58)、[RegionOptions::from_config](../../../../../isla/isla-lib/src/config/region_options.rs#L71)、[执行策略构造](../../../../../isla/isla-lib/src/executor/execution_limits.rs#L150)、[isarch 入口](../../../../../isla/src/isarch/exec.rs#L1295)。

| 开关/候选 | 当前缺省 | 建议缺省及依据 |
| --- | --- | --- |
| merge_concrete_values | false | **开**，用户已裁决。对现有可表示的字符串/I64 保留原值和守卫。补齐普通寄存器、缓存和按需消费者；开启既有范围与扩大类型支持分开验收 |
| prune_constant_branches | false | **开**。在 Jump 的执行限制决策前，只消去已知恒真/恒假侧；未知继续走原规则。当前 structural_bool 也能询问已启用的有限域前缀，证明仅在其有效域内使用。需按实际可达输入比较覆盖，允许少一条恒值分支记录 |
| arm_error_leaf | false，仅在区域查询延后时捕获白名单执行错误 | **以保留错误叶为缺省目标**。已有实现冻结错误、守卫、事件和读序号；根在可认证模式发现可达失败仍会拒绝/回放，无查询时可交付未认证错误。先支持正常与失败同时交付，再让即时和延后模式共用；单改此 bool 无法达到目标 |
| defer_call_effect_checks | false，TOML 候选 | **开**。对普通调用只延后传递的 StateEffect，直接原语执行前仍检查；它不会解除直接节点扫描、CalleeStateWrite 或未实现 extern。开关解决一部分“只因可能调用就分叉” |
| filter_model_exceptions | 空列表；命令行指定名字可覆盖配置 | **保留空**。按构造子过滤会改变要报告的终态。默认保留带守卫异常叶；用户指定排除域后才可删。LOAD 明确排除了两类，不能据其路径更少而推广 |
| filter_match_failures | false | **保留关**。匹配失败可能是可达的模型错误。应默认能把它与正常结果一起表示，只有显式要求才丢弃 |
| finite_domain_enumeration | false | **开精确有限域识别**。Known 可直接复用，Bounded 是包含所有可能值的上界，每一项仍须受原前缀约束；Unknown 保留原模型/未认证出口。只在消费者需要具体值时枚举，禁止以枚举前若干项代替余集 |
| ordered_events | TOML 缺省 None，运行时 false | **保留 false**，按用户要求忽略普通寄存器读写次序，两臂内部数据依赖照常执行。显式精确事件需求以带守卫原序列满足；外设、原子访问和依赖事件保留相应可观察顺序 |
| merge_poison_slots | false | 对已有静态证明覆盖的局部消除**开**。其余活跃槽用带守卫初始化状态；关掉证明条件会改变可见读取 |
| path_merge.enabled、strategy、global_state、loop_analysis | 完整 DAG 开、库通用入口关；strategy 默认 Recursive，Flat 可选；完整 DAG 的后两项随 enabled | 完整求解默认继续开；保留明确选 Off 的参照。递归或平铺只是就绪片段组织方式，均须做到同一组输入同一语义和可合程度。已有普通全局写和循环能力不要重复开发 |
| max_merge_depth、max_fragments、step_budget | 省略均不限，显式 -1 也不限 | 保持。显式资源限额仍可切段，不能拿短测的最优片段/深度数作通用阈值 |
| defer_exit_check、defer_ctor_checks、defer_range_proofs | 均 false；no-SMT 也会进入延后区域路径 | 前者属认证时点，可保留显式调优；后二者在完整守卫、错误出口和根义务都可恢复时默认延后有意义。缺证明时保留原认证行为。条件标签/越界的失败可观察，不能把义务直接删掉 |
| lazy_z3_scope、witness_eval、prefix_compact、影子与计时诊断 | 均 false | 不改变可合的定义域，保留可选；完整前提见证只能证明相应存在性。skip_branch_checks、skip_bool_proofs、no_smt 等也不因合并原则缺省开启 |
| path_merge.enumeration | 完整探索的一般配置默认不启用结果枚举；特定 isarch 调用方可开启 | 这是从已合路径导出守卫类和样本，独立于执行中 finite_domain_enumeration。按输出需求开启；类数/输出配额不能反过来拆散执行帧 |

执行中恒值检查见 [Jump](../../../../../isla/isla-lib/src/executor.rs#L2221) 与 [structural_bool](../../../../../isla/isla-lib/src/smt/no_smt.rs#L63)。错误叶及过滤见 [advance_arm](../../../../../isla/isla-lib/src/executor/region_engine.rs#L35)、[根验证](../../../../../isla/isla-lib/src/executor/region_merge.rs#L623)、[模型异常](../../../../../isla/isla-lib/src/executor/model_exception.rs#L16)、[过滤配置](../../../../../isla/isla-lib/src/config.rs#L1602)。[有限域识别](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L249) · [执行后枚举](../../../../../isla/isla-lib/src/executor/merge_enumeration.rs#L294)

## 5. 区域准入、汇合时机及区域外的机会

**入口只能决定是否尝试，不能替出口判断哪些值能合。** `try_region` 先处理同层同出口的循环挂起、回放/采样状态，再按函数和分支 PC 查负缓存；未命中时计算 CFG 区域，扫描所有候选节点的直接/摘要效应。除动态采样、断言回放等，被拒的静态候选可缓存。执行期间 `step` 每步看实际栈深、节点和预算，`preflight` 再查实际指令。建议只缓存依赖固定代码与策略的事实（例如某处有设备操作），路径守卫、地址可达性、具体调用实例只在其有效域内复用。现有 `validate_force_regions` 预检结构，明确放过 ExceptionCheck 留待执行处理，不能当作值或效应可合的承诺。[候选与缓存](../../../../../isla/isla-lib/src/executor/region_merge.rs#L508) · [CFG](../../../../../isla/isla-lib/src/ir/regions.rs#L693) · [Force 预检](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1183)

| 准入对象 | 现有能力和过宽的拒绝 | 可以消除的限制及实际边界 |
| --- | --- | --- |
| 函数调用 | 按调用图强连通分量传播可达指令效应，剪掉部分常量分支和终止尾部；普通调用仍可能把深层某个效应带回祖先。原 IR 的 translateAddr@13 在 PC154 看到 translate 的摘要，追到 htif_store@400 的 print | 先用已有 defer；进一步在实际到达指令前暂停该臂。普通调用者的其余路径可以汇合并提交。读取摘要中保存的源码坐标不等于该动作已经发生。[原 IR 调查](raw/state-effect-20261119/investigation.md#调用效应) |
| 内存读与设备 I/O | 普通读可推演；只要内存映射中存在任一 Custom/Constrained，遇直接多元 ReadsMemory 就拒，未先分辨本次访问地址。Custom 有 clone_dyn，Constrained 是任意闭包；克隆调用方帧不能撤销宿主动作 | 先按完整访问范围分出普通 RAM、跨界、设备及排除区，保留符号地址重叠条件。只对命中域调用有事务契约的实现，对真正外部读保留效应请求，避免两臂预读同一设备。[读取前检查](../../../../../isla/isla-lib/src/executor/region_merge.rs#L330) · [内存接口](../../../../../isla/isla-lib/src/memory.rs#L63) |
| 直接内存写与间接引用写 | 直接写内存原语在效应表归类后不获准入；`Loc::Addr` 是通过引用赋值，global_state 下单列拦截，不能和 RAM 总线写混为一类 | 普通内存用版本化字节/SMT 数组，顺序处理重叠写、读回、字节宽度和访问异常；条件存储、tag、原子/独占须同时表示模型的成功条件与事件。可解析的 Ref 用目标和别名条件更新原绑定。[写原语分类](../../../../../isla/isla-lib/src/primop/effects.rs#L286) · [赋值](../../../../../isla/isla-lib/src/executor.rs#L957) |
| 非返回调用、异常出口 | preflight 对摘要为 non_returning 的函数要求全部终止于已配置过滤出口；否则可一起拒。未实现 extern 另在真正到达时报错 | 给正常返回、抛出、显式终止分别配延续；异常处理器也是汇合点。打印等可缓冲的效应延迟，未知代码没有模型时只暂停命中域。[终止证明](../../../../../isla/isla-lib/src/executor/region_summary.rs#L336) |
| 回边与深度 | 完整符号入口允许有环区域。region 深度限额与函数调用深度是两套量；没有一条“超过固定调用深度必拒”规则。进入更深调用后仍逐步预检，严格模式更改写许可；低于入口调用层、同层越出节点集分别拒 | 单一后支配点可扩展成多类出口；对正常返回在恢复调用者后重合，对回跳只要求下一指令和调用延续相同。递归不是不透明效应；未终止的计算无最终返回可发布 |

**完整汇合失败之后。** `finish_arrivals` 先在同侧左折叠，再以原分支条件合左右两侧。仅当父级（如果存在）和本区都允许 Adaptive，且“嵌套或片段数大于 2”时，才留原片段并开保存点。五种出口拒绝触发局部撤销；其他错误按类型向外传播，根 Adaptive 通常退回普通执行，Force 对失败报告规则/位置并终止。不能把一次外层失败描述为内层结果总能保留。根有两个片段时若失败会从分叉重放；嵌套有两个时则直接把两片交还父级。它们都已作过二元尝试，在完全相同的表示下马上重试没有收益。漏掉的机会是换成能表达两值的计划，或不重跑共同前缀就把已到达帧交付给后继。[收尾](../../../../../isla/isla-lib/src/executor/region_engine.rs#L297) · [失败分流](../../../../../isla/isla-lib/src/executor/region_merge.rs#L838)

超过两片才按活跃的具体字符串分桶（开启具体值合并时键为空），桶内逐个用当前组代表试合。严格 I64 的 `3,x,7` 与 `3,7,x` 分别可构成一组与两组，x 是同型符号整数。普通递归/平铺会按逻辑臂顺序收齐，不能把这个排列反例说成两种调度已经实测不一致。一次按延续构造多路值可消掉这个差别；只把首次适配改成固定顺序仍会遗漏可构造组合。Force 应复用相同的构造能力，同时保留显式“本站必须完整汇合”的失败契约。[分组实现](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L32) · [反例](groupmerge-review.md#三片段最小反例与两种组织者)

**三个调度缺口的现状及目标**

| 能力 | 当前能到哪里 | 缺口与拟议交付 |
| --- | --- | --- |
| loop continuation arms（循环继续臂） | 同层、同出口且节点被包含的回边分叉可挂起；子片段按是否含 pending_branch 分流。take_loop_continuation 逐个取继续臂，已有按轮折叠与单继续前沿预算切段 | 多个片段指向同一循环头仍可各自展开下一轮；不同头不能共用一次取指。按循环实例、下一 PC、调用延续收齐可用片段，合循环携带的值、内存与受限计数，再走下一轮。允许新到达增量接续；不得为等永不返回的臂阻塞出口。[继续队列](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1623) |
| root multi-fragment delivery（根交付多个片段） | 已可在根交付 k 个组。每组选择事务投影、守卫和最终寄存器写；k−1 个进队，最后一个本地继续。嵌套向父交片段。当前根多组要求无预算续配，执行循环中 Separate 与 continuation 共存会拒 | 让一次根提交携带多个目标 PC 的继续组、正常出口、错误和预算剩余工作。按每组守卫与来源取检查点、份额及签名，每成员交付一次。k 个守卫都能共用一个延续时应先合为一组。[根发布](../../../../../isla/isla-lib/src/executor/region_merge.rs#L889) · [互斥分流](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1527) |
| guarded exits（带守卫的出口） | loop_exit_guard 已对实际退出条件取并，append_loop_exit 先试最后两个，失败可保留原片段；根能发布条件读，延迟模式能冻结部分错误。按轮快捷路径限制为 Adaptive、指定的 End/函数出口、无相应采样限制、单一退出链及无写等。它不是通用 break/continue/throw 协议 | 用实际到达守卫分别累计正常、异常、不同 break 目标、继续和未决域。禁止在有死臂/错误臂时直接以继续域的补集充当正常域；在共同父延续重新汇合。guarded exits 不要求把异常和正常帧交给同一条普通指令。[按轮准入](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1426) · [按轮折叠](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1654) |

**区域以外。** 普通调用保存调用者 vars、返回目的槽与调用栈，End 调闭包恢复执行，顶层直接返回 Finished；路径若已是独立任务，单靠返回到同一源码 PC 不会触发通用汇合。区域内虚拟 FunctionExit 则已可在真正返回前合 RETURN。建议在同一动态调用、同一父延续的返回边收齐有共同来源的成员，也允许早返回/异常在各自处理点合；调用者读不到的局部不应进入组键。两个独立启动检查点即使函数名与 PC 完全相同，也不能丢弃各自前缀约束。[调用者恢复](../../../../../isla/isla-lib/src/executor.rs#L3040) · [End](../../../../../isla/isla-lib/src/executor.rs#L3085)

有限域发现、执行消费者、本次执行后的枚举是三步。`finite_domain` 可沿定义、前缀和候选代入得到 Known/Bounded/Unknown；Bounded 目前仅对满足最低原宽等条件的扩展消费者有专门入口。单值可免分叉，多值仍受 region 的 RetryOperand 约束。应把具体值投影为局部指令输入，检查候选及余集，在结果处合回。后端 `enumerate_merges` 根据已提交的守卫记录取样/计数，不能恢复执行中已丢的域，也不应被当作一次额外的执行分叉。[有限域](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L249) · [多候选](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L459)

`merge_val` 是在 primop_util 中使用 SMT 构造值的辅助函数。`ite/ite_phi` 遇到符号条件走 `build_ite`；`ite_choice` 还会引入新的自由选择，只适用于本来就允许非确定选择的语义。`merge_val_nary` 有字段特例，其余主要是严格二元折叠；`merge_bindings_nary` 拒缺键或初始化混合，`merge_register_bindings_nary` 多帧时拒松弛/旧写或无已初始化值。现 region 主路径直接用 merge_states，不能给这些辅助函数记上 LOAD 的拒绝次数。寄存器向量动态索引也会先试 build_vector_ite，类型形状不支持时可能退到索引具体化。应让这些入口共用有类型的值选择，保留原分支守卫；不能用新自由布尔量替代两个已有输入域。[ITE 系列](../../../../../isla/isla-lib/src/primop_util.rs#L678) · [多路值与绑定](../../../../../isla/isla-lib/src/primop_util.rs#L961) · [向量寄存器访问](../../../../../isla/isla-lib/src/executor.rs#L452)

## 6. 优先修复的十项及验收例

顺序综合根耗时、后续重复执行和语义依赖。第 5 项是第 6 项扩展分组前的正确性条件。A/B/C/D 沿用现有场景目录的值、嵌套控制流、效应和多片段分组；以下均为建议测试。收尾合入的测试索引中，D2 仍是占位，D7/D8 已提供可运行的五叶分组及次序置换；D6 已有四叶源码，仍因运行器缺逐组 ReadReg 观测而标 TODO。应沿用这些场景并补足观测。所有案例都应逐输入比较关闭合并时的返回、规定可见的状态/事件和错误，再查同一延续有几个帧。无 SMT 产物保留未认证标记。[现有场景](../../../../../isla/test/path-merge/scenarios) · [历史结果](../../../../path_merge_scenarios_20261119/result.md)

1. **在同一条指令内完成候选重试（A/B）。** 复用 concrete_consumer 的参数快照和臂事务，让 Known 多值及一般的“候选/补集”走同一通道。构造 bytes∈{4,8} 的扩展、索引、未知余集及一个非法候选；断言覆盖所有有效域、参数读取恰一次、失败只属于非法候选、处理后公共尾部执行一次。对 47 个 smt_error 增补底层 reason 的分类，再决定哪些可从此机制获益。
2. **合并不同位宽的 union 负载（A）。** 同标签下保存按守卫区分的原生宽度；Kind 只读标签，length 选择真实宽度，只有需要固定 sort 的操作才分别求值。扩充 A9/A17 为 Ok(BV32)/Ok(BV64)/Err，分别观察标签、长度和拼接；相同位模式仍要能区分 32/64 两类，读标签后只需一个继续帧。
3. **默认合并已有的具体值，贯通读者（A/C）。** 先让缺省配置走现有 String/I64 Guarded，再推广到返回、寄存器最后写与嵌套字段。以 A3、57/48/39 返回、写 R=0/1、只读 struct 另一字段为例；检查显式关仍能复现严格行为，默认开时直到需要具体叶才拆分，导出和重放取得原值。
4. **保留初始化状态与活跃 Poison（A/B）。** 按动态声明区分入口共享初值和新局部，保存缺槽/未初始化/已初始化及标签域；死值裁剪继续使用现有证明。复现 pt_walk 的 Ok.ppn 与 level，分别执行只看标签、覆盖后读、真正读取 Poison；校验重复读同一初值一致、真实错误仍可达。
5. **按消费臂保存读取事件（C/D）。** 让复用的 ReadReg 保有所有实际消费者，在每组投影中保留真实读点和定义依赖。先给 D6 增加逐组 ReadReg 导出；用四叶各读 R 并强制分不同组、只有公共前缀读 R、共享字段只在单臂读三例，逐组查前态导出、首次读次序、条件内存读序号和后态。去重既不能漏组，也不能让共享前缀读四次。
6. **所有到达按同一延续一次汇合（B/D）。** 二路与多路使用同一计划，稳定枚举成员、取完整守卫并；在值表示齐备后，普通数值/字符串不作为执行分组键。用 D3 的 `3,x,7` 补全排列，复用 D1 四片、D7/D8 五叶与两层不对称菱形。严格配置继续核对旧分组，默认值合并时另核对共同延续缩成一帧。比较递归与平铺的组和成员覆盖，逐输入只进一个目标组。Force 继续检查显式完整汇合约定。
7. **放宽传递摘要与直接节点预检（B/C）。** 默认延后普通调用效应，遇实际不可推演指令才暂停该域，保留源坐标和兄弟进展。造深层函数仅在 x 时 print、普通全局寄存器写及无实现 extern；x 为假时可汇合，x 为真时只在正确输入发一次效应或报告原错误。测准入拒绝和普通后继任务数，不能用 state_effect 下降单独验收。
8. **让内存和访问次序也能按守卫选择（C）。** 接入可回滚 RAM 版本、符号地址别名、设备状态契约及按输入可投影的事件；无序寄存器只比较最终状态，松弛寄存器比较允许读取的值集合。造两臂相反寄存器写序、一次单臂写后读、两个部分重叠的内存写、普通 RAM 与设备共存。检查单臂未写时保留初值，命中设备前没有宿主副作用。
9. **把循环继续、根多组与带守卫出口接通（B/D）。** 一个区域事务可交多个带目标的出口，下一循环头收同一实例的继续组，已返回成员不等未终止成员。从 B10 的不同轮数扩展到两继续臂、一 break、一 throw、跨轮寄存器写，再用显式小预算触发续配；检查唯一交付、写入和错误投影，并核对 k 个继续帧对应 k−1 个入队任务。
10. **按结果类型交付调用返回、错误及未决前沿（B/D）。** 从 arm_error_leaf 的快照扩展到可验证的错误/正常并存，在已恢复的父延续合返回。沿用 B6/B11/B12 的返回、断言、捕获异常，再加两个调用点调用同一函数、递归实例、不可达错误、Unknown 和显式路径限额；确认不同返回目的槽未混用、可达错误未被过滤、未决没有变成 SAT/UNSAT，限额只截中相应成员。

## 7. 需要裁定的语义边界

| 情形 | 为什么当前不能直接用一个普通帧继续 | 建议裁定 |
| --- | --- | --- |
| 不可撤销的宿主输入输出、无契约闭包、未实现 extern | 在互斥的两臂提前打印、读设备或调用宿主代码，可能重复动作或改变下一次读取；SMT 保存点只回滚模型内状态 | 默认允许正常兄弟合并，将该动作连同守卫、先后依赖挂起。可模拟设备用私有可版本化状态；真实外部交互只有选定输入且能保证单次提交时执行。无实现者保留原错误 |
| 互斥的控制结果或不同动态调用者 | 一个当前 PC 和一个返回目的槽不能同时表达“继续循环”“已抛出”“返回给另一调用者”。无限循环也未必提供任何返回值 | 默认按执行延续分组；以守卫携带下一 PC、动态栈、返回/异常目标或待处理工作。到达相同目标再合 |
| 活跃宽度、初始化和非确定历史 | 一个无标记的 BV64、一个任取的具体值或一个最后写，都可能改变原长度、异常、可读旧写集合 | 对良类型差异允许有类型的带守卫值；真正类型错误保留错误域。松弛历史及别名写带守卫；固定输入比较所有允许结果 |
| 需要精确访问事件的观察者 | 两臂可分别要求先写 R 和先写 S，不存在一条无条件线性迹满足两者。条件内存读并集也不能直接当作每个输入的实际访问列表 | 普通寄存器次序缺省忽略；精确观察接口按输入从有条件的事件和依赖关系还原。不能无条件调换设备、原子或有依赖的操作 |
| 可达错误、未知可行性、预算用尽 | 一臂的反例是真结果，超时/Unknown 没有证明，显式截断改变了探索域；将任一视为死臂会丢结果 | 以独立的错误、未认证、截断状态分别交付，可和正常成员共享公共前缀。只有已证不可达，或用户明确选择过滤的域才从目标结果中移除 |
| 缺共同来源、守卫重叠而状态不一致 | 直接用第一个为真的守卫覆盖后面的状态会丢失结果；同一个源码 PC 不能证明输入身份、初值或调用实例相同 | 先建立共同输入命名和约束前缀，证明互斥或重叠处等价；若原语义本来非确定，显式保留原选择及相关性。缺少这些事实时保留独立成员 |

本次只生成此报告。拒绝频率、根耗时和站点归因来自指定旧日志；覆盖判断来自当前源码。测试列表用于后续实现验收，当前版本的完整 LOAD 收益及跨组漏读是否影响了已有样本均未验证。
