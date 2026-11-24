# Path Merge 能保住哪些外层合并，能把路径减到多少

**想法 1 部分实现。** 内层有两条正常路径走到同一出口、状态却合不起来时，Adaptive 模式能把它们都交给父区域。父区域继续执行，到自己的出口重新判断。已有夹具中，最内层的两个字符串不能合并，外层用完字符串后仍成功汇合，普通执行的 5 条路径最后合成 1 条。内层若耗尽共享片段预算，或外层无法证明一项安全义务，已经做完的子合并仍可能随根事务回滚。[嵌套夹具][nested] · [片段预算与汇合][arrive] · [根出口与回滚][cert]

**想法 2 部分实现，其中同一出口的正常到达项已能精确分组。** 对同一批已到达的片段，只要按现有规则能逐个折叠成一组，规划器就会把这种折叠顺序纳入考虑。两侧各有三个分支、同名的三对状态分别兼容时，6 个到达项可合为 3 组。真实 Sail 夹具也有只合掉一对的结果，4 条变成 3 条。已经从不同根发布的任务、未来才出现的分支和独立错误叶没有一起参加此次规划，整条指令的 Test 数没有最小性保证。[规划器][plan] · [实测 I3、I4][min] · [组交付][delivery] · [终态计数][manifest]

审查版本为父仓固定的 Isla `f0a1a6e8`。本文把 Test 按简报解释为路径／DAG 终态，数值例子另注明是否只算正常终态。当前行为以源码为准；运行数字取已有夹具和冻结日志，版本、窗口随表列出。本轮选择只读核查，没有启动新实验。[审查简报](brief-merge-ideas-review.md) · [缓存规格][cache-spec]

## 1. 内层出问题时，哪一层接手

以 Sail I1 为例，外层有一侧再分两路，严格值模式下内层的不同字符串使 `prop@30` 无法合为一项。两条正常臂各带祖先条件、分支条件和逻辑臂编号回到父组织者，和外层另一侧走到父出口后再分组。关闭合并得到 3 条，递归和平铺模式都得到 2 条。I2 把冲突放到四层结构的中间，结果为 5／2／2。“任意层”指这套处理可以发生在不同深度，能否保住外层还取决于失败发生在哪里。[I1–I5 实测][stage1b-scenes] · [完整守卫][arm] · [父层推进][ready] · [出口分组][arrive]

六类 `ReasonCategory` 用于统计。决定能否恢复的是**具体原因、拒绝位置、手里还有什么状态**。下表前缀指失败指令之前已经完成的工作。现行推演枚举比最初六类报告多了 `ImpureMemoryRead`。五个查询开关、操作数开关、前缀总开关及结构／效应／控制开关均缺省关闭；普通 Adaptive 出口分组不依赖这些开关。[现行枚举与路由][reason] · [默认配置][defaults] · [六类报告](result-reason-category.md)

| 类别 | 哪里能局部处理 | 哪里还会向外传播 |
| --- | --- | --- |
| 未判定 `Indeterminate` | 有限域不足、Z3 未判定、延后查询受阻各有独立开关。内层分叉在建子事务前遇到可恢复的拒绝，可留住父臂；子事务已经打开时，先撤销子事务，再用原分支两侧的完整守卫重走。 | 需要候选认证的切点若仍无法判定，或拥有义务的根出口未判定，仍可回滚。已经归属到普通探索路径的真实 Z3 失败受 `on_unknown` 处置。[分支查询][feas] · [子事务回滚与重走][rollback] · [出口][cert] |
| 限额 `Limit` | 单次 Z3 超时、资源耗尽分别有开关；处理的是能归到嵌套查询的拒绝。嵌套深度上限在完整的 Jump 准入点可按结构策略拆片。 | 中断式原生错误在子事务重走入口有专门排除。路径墙钟、共享步数、共享片段耗尽，以及实际采样或截断，都不能靠重建两个片段重置。父区域也可能失去此次合并。[子事务判定][rollback] · [预算与准入路由][reason] · [共享配额][arrive] |
| 需要具体化 `NeedsConcretization` | `partial_commit_retry_operand` 可在具备互补候选和可重试操作数时留在父区，从同一 PC 分开继续。配合前缀总开关还能从已认证的边界重试表达式、整数转换等。 | 候选不足、缺少可重试指令、或 `AnnouncePc` 等未列入路由时，不能直接复制帧；必需查询还可能另报有限域未判定。[操作数重试][retry] · [消费者回滚][consumer-entry] · [路由][reason] |
| 状态不兼容 `StateIncompatible` | 在共同出口，`IncompatibleState`、`UnionPayload`、`RegisterSequence`、`RelaxedRegister`、`LoopHistoryMismatch`、`DepthMismatch`、`SamplingState` 七种可保留多组，包括只有两个不兼容到达项的 Adaptive 根。部分静态效应可在准入处分片。 | 同一原因出现在臂内、已采样的入口、或要求严格事件次序的前缀认证处，处理不同。设备回调等效应可能必须把前缀送到普通执行；父区得到前缀也可能失去原出口汇合。[七种出口原因][arrive] · [切点认证][prefix-cert] · [普通前沿][frontier] |
| 结构不支持 `Unsupported` | `NoJoin`、`HasBackEdge`、`ExceptionCheck`、准入处的 `RegionEscaped` 在开关、父边界和分叉限额允许时可走互补后继。 | 已动态越过边界或退过调用栈时，原 Jump 的完整状态可能已不存在；`StackEscaped`、`SymbolicJump` 等没有通用切点。未知外部调用按效应路由，只可在适当边界交回普通执行。[准入白名单][reason] · [执行边界][bounds] · [准入拆片][rollback] |
| 语义与策略 `SemanticPolicy` | `PolicyOff` 可随开启的控制切点交给父组织者；`Assert`、`Exit`、`Interrupt` 等可在认证前缀后回到普通执行。符合条件的实际断言／原语错误还可单独保存为错误叶。 | 延后义务有可达反例是 `SymbolicAssertion`，普通出口不可满足通常为 `ExitUnsat`。二者都不走普通指令切点；正常域为空且有待发布错误叶等情况有单独处理。[路由][reason] · [义务与正常出口][cert] · [错误臂][error-arm] |

**前缀保住了多少工作，可以与外层是否汇合分开查。** `partial_commit_prefix` 需要已有存活的子合并、可回滚的指令前帧、适用的 Adaptive 配置和认证能力。失败时撤销该指令，检查本保存点新增的延后义务，再逐组检查完整守卫。可在父区恢复的，从原函数、原 PC、原调用深度继续；必须普通执行的，连同互补前沿逐层向外交付。I5 的旧版和候选都是 3→2，候选省掉的是从 `prop@29` 重做，不能记为少了一条 Test。1b 当时的 51 种原因注入中，全部类别开启时 33 种能在该安全切点固化，18 种维持原拒绝；这个数只描述该版本、该注入位置。[切点准入][cut] · [指令保存点][cut-start] · [认证][prefix-cert] · [父层恢复][resume] · [I5 与注入记录][stage1b-scenes]

配置上，五个查询原因分别读取 `partial_commit_finite_domain`、`partial_commit_unknown_z3`、`partial_commit_deferred_mode`、`partial_commit_z3_timeout`、`partial_commit_z3_resource_exhausted`。它们控制嵌套查询拆片时可独立使用；用于已完成前缀时另需 `partial_commit_prefix`。`partial_commit_structure`、`partial_commit_state_effect`、`partial_commit_control` 也经前缀总开关判定，`partial_commit_retry_operand` 另有独立的操作数拆分入口。日志的一类开关为真，只表示该类至少一种原因允许恢复。例如只开 Z3 查询超时就会显示 `Limit=true`，路径墙钟仍照常到限。[开关汇总](../../../../../isla/isla-lib/src/config/region_options.rs#L172) · [原因与开关映射](../../../../../isla/isla-lib/src/executor/speculation.rs#L129)

若以上路径都接不住，`try_region` 撤销已开的事务，嵌套调用继续返回错误。普通 Adaptive 根返回 `Rejected` 后才进入普通 Jump 的 fork。Force、真正求解失败、路径到限和过滤策略有各自的处置，因此“回退不丢路径”只描述合并优化自身让位于普通执行的那一步。[错误向根传递][propagate] · [普通分叉][fork] · [逐路径失败策略][policy]

## 2. 一次汇合怎样把六项变成三组

假设外层是二选一，两侧的内层都有三个可达分支。严格值模式下，左右两侧各留下 `a、b、c` 三种后面还要读取的字符串。其余活跃状态、控制位置和可观察事件逐对兼容，末尾直接正常返回。下表是按当前源码走读这个例子的结果。[严格模式实物夹具][i3] · [状态兼容检查][state] · [分组入口][arrive]

| 位置 | 数量 | 执行器做什么 |
| --- | ---: | --- |
| 关闭合并 | 6 条正常路径 | 两侧各走 3 路，六个组合都可行。 |
| 开启合并，抵达外层出口 | 6 个到达项 | `finish_arrivals` 收集两侧全部 `(外层侧号, 片段号)`。坐标保留来源，允许跨侧配对。 |
| 外层规划并提交 | 3 组，最终 3 个正常叶 | 同标签的左右项各合一组。以 `a` 为例，新守卫是两项完整守卫的“或”，用左项守卫选择不同的可合并值；`b`、`c` 同理。三个严格字符串给出 3 组的下界。 |

因此这个例子的乘法是**外层剩 1 类 × 内层剩 3 类 = 3**。如果外层还留下两种必须区分的活跃状态，并且每一种都能与三个内层情况独立组合，才是 2×3=6。一般情形要数可达且兼容的组合；守卫相关、提前退出、值在父出口前已用完，都会改变结果。比如 I3 的两臂各给出 `p,q`，实测 4→2；I4 两臂分别给出 `p,q` 和 `q,s`，只合并两个 `q`，实测 4→3。这就是多路 match 部分合并所需的能力，前提是这些项被送到同一个出口。严格值模式是本例条件；缺省允许的带守卫具体值还能表达更多组合。[组守卫构造][fold] · [I4 源码][i4] · [路径数与逐输入验证][min] · [三路 match 夹具][match] · [默认值][defaults]

**“最少”的边界是这批到达项和现有状态表示。** 两项直接试合，超过两项先做贪心；得到一组或达到已证明的下界就结束。否则枚举可逐项左折叠的顺序，用记忆化搜索选择互不相交且覆盖全部到达项的最少块。旧评审所举结构体内 `3、7、x` 的反例已修复；另有四项反例，贪心分 3 组、精确划分得到 2 组。45 个小集合的独立穷举和实现得到相同组数。这一保证适用于成功完成规划的出口，既不跨已发布任务重新分组，也不预知未来哪个值会变死。缓存逐条写入已收集终态，另存共用的迹段，分别计正常、模型异常和执行错误；共享一个迹段不会自动消去两个路径条目。[旧审查](result-nested-localization-review.md) · [精确搜索][plan] · [回归与穷举][min] · [任务发布][delivery] · [缓存计数][manifest]

## 3. LOAD、STORE 的拒绝与实际路径增长

`MERGE_STATS_SNAPSHOT.failure_reasons` 记录拒绝事件，`category_counts` 按具体原因求和。局部出口保留多组、切点被捕获、错误沿祖先传递，都可能登记；`failures` 另由区域结束处理更新。下表取单场累计快照或逐根首发统计，各行给出分母。快照不可跨时刻累加，也不能用某类拒绝次数乘分支因子推算最终叶数。[统计入口][stats] · [类别求和][cat] · [局部登记][local-stat] · [出口登记][arrive]

| 冻结数据 | 次数与占比 | 能归因到什么 |
| --- | --- | --- |
| 还原 IR，五开关、120 秒，访存调用内的根拒绝 | LOAD 的 `translateDataAddr@53 / union_payload` 为 42/142（29.58%）。STORE 同站点为 24/115（20.87%），`clint_store@92 / register_sequence` 为 12/115（10.43%），两项共 31.30%。 | 逐根首发确认这些是从后代**汇合处**传上的失败，最贴近想法 1。现行分组能承接这两种原因，Poison 另可在证明旧载荷不可读时消除冲突。另一组 120 秒 Poison 开关对照中，pc 53 首发 LOAD 42→0、STORE 24→0（这组包含根自身），仍有其他拒绝且两场都未完成；上述百分比只指原样本中的候选机会。[逐根首发](result.md#L5820) · [Poison 对照](result.md#L6241) |
| Isla `4e0ad168`，无 SMT，LOAD 约 7203 秒、STORE 约 105 秒 | LOAD 含嵌套拒绝 6,595 次，其中 `union_payload` 3,830（58.07%）、`smt_error` 2,063（31.28%）、`incompatible_state` 702（10.64%）。STORE 的 264 次中，`smt_error` 176（66.67%）、`incompatible_state` 76（28.79%）、`state_effect` 12（4.55%）。独立看根拒绝分别为 1,324、180。 | LOAD 的 `mmio_read@2` 和六个 `clint_load` 站点各 535 次载荷拒绝。STORE 的 `translateAddr@102` 占旧 `smt_error` 124/176，`get_satp@31` 占不兼容 44/76。状态不兼容值得按到达阶段复查；旧 `smt_error` 在零实际 SMT 查询下也出现，无法仅凭标签追分到今天的六类。真实设备效应还要保留执行次序。[历史结果与版本](result.md#L13148) · [逐站计数][old-stats] |
| 阶段 1b，LOAD 600 秒，同五个 `pt_walk` 出口 | 基线 147 次中 126 次因 `UnionPayload` 局部拆片（85.71%），候选开／关前缀固化均降至 0/147；三场整根回滚和前缀固化均为 0。 | 已实证可避免的是这 126 次**局部拆片**。原因是能证明未初始化载荷在读取前已失活，省下的最终叶数未知。单独换最少分组器的另一场 LOAD 对照，普通分叉 7→7、局部拆片 126→126。[阶段 1b](result-stage1b.md) · [最少分组对照][min] |
| Isla `f3f3da2e`，有 SMT，LOAD T48、7200 秒，B-retry 十项部分提交开关均开 | 末份合并快照在 125,956 次尝试中记 `UnknownDeferredMode: 4`；`category_counts={Indeterminate: 4}`，占所记原因 100%。`set_X@31` 为实际拒绝点，按发起位置 `execute@807`、`set_X@16` 各 2 次。 | 根结束记录是 47 次成功、2 次部分提交；两次根切点均在 `execute@807`。到限有 6 个正常终态、5 个访存长根仍在途，无已发布 DAG。四条登记不能读成四次整根回放或四个多余 Test。[实际开关](../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scenario-B-retry.toml#L289) · [合并快照][load-log] · [位置与切点][load-sites] · [整场结果](result-load-2h-relaxed.md) |
| 阶段 3 关闭组，4090 T32，LOAD 600 秒／STORE 400 秒 | 最后一份合并快照分别为 53,535／30,600 次尝试，二者 `failure_reasons={}`、`category_counts={}`，所记拒绝均为 0。 | 零分母没有各类拒绝占比。STORE 仍有四个翻译长根在途，这个窗口的未完成无法归因于拒绝后的乘法展开。[LOAD 快照][paired-load] · [STORE 快照][paired-store] · [版本与进度](result-stage3-choicedag-coi.md) |

**能直接数出的分叉放大**出现在 `584bc535` 的 LOAD：14 个已经耗尽逐路径预算的根在普通执行中各走两个后继，产生 28 条最终到限记录。这个样本可核实 14×2；共享墙钟已经耗尽，局部拆片不能恢复预算。反过来，无 SMT 的另一场 LOAD 在零区域拒绝时队列仍到 2,944，保留的 276 项均是未认证错误候选。已有数据能定位拒绝和个别倍增，不能给出 LOAD 或 STORE **最终叶数中有多少比例可避免**。要得到该比例，需要相同输入配置下的完整终态、根与后继的对应以及等价检查。[14 个根的后继](result-full1h-attr.md) · [对回滚步数的后续订正](result-partial-commit-impl.md) · [无 SMT 对照](result-nosmt-load-probe.md)

## 4. 哪些机制还会把影响带到更大范围

| 机制 | 当前结论与仍在的边界 |
| --- | --- |
| 共享的拒绝缓存 | 同一 TaskState 按 `(函数, PC)` 复用区域准入的 CFG／静态效应拒绝，所以同站点的不同输入都可能跳过尝试。写入点排除已有采样和断言回放；臂执行中的超时、当前值的 Poison 和出口分组失败不在该写入路径。防止了动态失败污染别的输入，保守的静态准入仍可能挡住本次未实际执行的效应。[缓存读写][negative] · [历史首发位置](result.md#L5767) |
| 祖先守卫和有限域缓存 | 子臂携带父守卫与当前条件的合取，合组取完整守卫的析取。保存点回滚截断本层守卫和义务；有限域索引随守卫变化清理活动事实和依赖它的推导，避免把左臂的排除带给右臂。无法排除的候选保留，必需的具体化仍可能增加分支或拒绝；五个 LOAD 读长的 65→4 是证明候选上界收窄，并非四个长度都可达。[臂守卫][arm] · [折叠][fold] · [回滚][tx] · [有限域求值][fd] · [索引失效][scope] · [守卫替换与回滚回归](../../../../../isla/isla-lib/src/smt/finite_domain/tests.rs#L426) · [读长证据](result-stage1.md) |
| 父子事务、远端臂和错误叶 | 子层成功后，事件与逻辑臂留在父保存点，父回滚可以撤销；到普通根才按组发布独立任务。远端臂关闭自己的指令切点，不能交付完整结果时由本地组织者接手。消费者、显式开启 `arm_error_leaf` 或观察断言的相应路径可冻结错误臂的完整守卫和快照，正常臂继续。普通区域的错误叶开关缺省关闭，求解失败和控制信号也不属于可隔离的原语错误。一旦整根需要回放，未发布的子结果要重建。[跨层交付][delivery] · [远端臂][remote] · [错误叶白名单][error-arm] · [错误叶规格][err-spec] |
| 循环、调用与异常捕获 | 普通指令切点要求本层能交付完整前沿。有回边时由循环组织者保存各轮退出与继续的守卫；试合两个退出失败时可保留两项，但仍扣共享片段预算。异常捕获按实际调用边界延续。1b 的四层循环在 44 步预算下最终合一条，32 步时留下两条；调用者异常捕获跨过父边界的负对照仍拒绝。[循环试合](../../../../../isla/isla-lib/src/executor/region_engine.rs#L297) · [切点准入][cut] · [循环与捕获对照](result-stage1b.md#L46) |
| 出口分组与后续消费者 | `finish_arrivals` 先规划，再检查新增组的片段配额，最后才发布。折叠试探失败可撤销临时定义；整个计划若超出片段限额仍会失败。异宽消费者可在同一动态调用内跟到临时值最后一次使用，删除已无用的槽后再合；可选定长延续也有自己的事务，推演拒绝时撤销这次尝试。跨任意控制流或已发布任务再汇合仍有缺口。[规划与计费][arrive] · [直线延续][continuation] · [定长延续][width] |
| 延后义务与根认证 | 义务记录原前缀及反例条件，拥有该作用域的区域批量验证。切点缩小到当前保存点新增的义务；逐组守卫已证不可达可筛除。只要一个反例可达、一个守卫未判定、或补发寄存器写会改变严格事件顺序，本次认证就可整体失败。根正常出口有独立认证。这是仍会牵连其他正常组的具体位置。[义务合查][ob] · [切点逐组认证][prefix-cert] · [根出口][cert] |

## 5. 改动优先级

1. **先量真正多出的叶和重做。** 复用现有根尝试、局部拒绝、切点及组守卫记录，对同一动态根串起“首发拒绝 → 父区结果 → 普通后继 → 正常／错误终态”，另计未完成后继。先用 I4 的 4→3、I5 叶数相同但少重做、以及 LOAD 的两次 `set_X` 切点核准计数口径。这样可以判断下一个站点值得减少叶数，还是只值得减少推演时间。[I 组实测][stage1b-scenes] · [LOAD 结果](result-load-2h-relaxed.md) · [计数定义][stats]
2. **优先处理已定位的跨层失败。** 对查明由某一组引起的出口义务失败，先在原保存点验证能否按完整守卫划分义务、事件和错误域，再让已认证组提交、待判组仅从自己的最早安全边界重走。验收须逐输入对齐返回、读写顺序、错误叶和共享预算；无法证明域完整时沿用原回放。在真实热点先区分 `UnionPayload` 已消除、`RegisterSequence` 必须保持次序、以及没有拒绝但求解仍慢的三种情况。[认证边界][prefix-cert] · [已查明的根首发](result.md#L5820) · [STORE 零拒绝复测](result-store-600-retest.md)
3. **跨出口合并按实际收益推进。** 只有追踪显示已发布的多个正常组在后续同一调用位置重新兼容且造成明显重复时，才扩展现有消费者延续，先验证一个可界定的共同出口。保留现行出口的精确分组；其额外搜索最坏可达阶乘，已有 LOAD 对照中分叉数持平。任何更广的方案都应同时核对完整 DAG 叶数、可达输入、事件和耗时，再决定是否扩大范围。[消费者延续][continuation] · [规划成本及真实对照][min]

[arm]: ../../../../../isla/isla-lib/src/executor/region_engine.rs#L25
[arrive]: ../../../../../isla/isla-lib/src/executor/region_engine.rs#L330
[bounds]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L376
[cache-spec]: ../../../../../isla/specs/isarch-cli.md#L403
[cat]: ../../../../../isla/isla-lib/src/executor/speculation.rs#L235
[cert]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L873
[consumer-entry]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L2444
[continuation]: ../../../../../isla/isla-lib/src/executor/region_merge/consumer_continuation.rs#L60
[cut]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L1370
[cut-start]: ../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L43
[defaults]: ../../../../../isla/isla-lib/src/config/path_merge.rs#L211
[delivery]: ../../../../../isla/isla-lib/src/executor/region_merge/delivery.rs#L66
[err-spec]: ../../../../../isla/specs/isarch-cli.md#L575
[error-arm]: ../../../../../isla/isla-lib/src/executor/region_engine.rs#L71
[fd]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L739
[feas]: ../../../../../isla/isla-lib/src/executor.rs#L2626
[fold]: ../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L36
[fork]: ../../../../../isla/isla-lib/src/executor.rs#L2705
[frontier]: ../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L123
[i3]: ../../../../../isla/test/path-merge/scenarios/I3-fewest-paths-equivalent-fragments.sail#L3
[i4]: ../../../../../isla/test/path-merge/scenarios/I4-no-over-merge-distinct-labels.sail#L3
[load-log]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log#L342416
[load-sites]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log#L342418
[local-stat]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L616
[manifest]: ../../../../../isla/src/isarch/path_cache/publish.rs#L222
[match]: ../../../../../isla/test/path-merge/scenarios/B4-three-match.sail#L3
[min]: result-min-paths.md
[negative]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L735
[nested]: ../../../../../isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs#L220
[ob]: ../../../../../isla/isla-lib/src/smt/deferred_assertions.rs#L315
[old-stats]: ../../../../../.worktree/isla-nosmt-long3-20261119/artifacts/comparison.md#L15
[paired-load]: ../../../../../.worktree/isla-stage3-20261124/artifacts/load-600-off/raw.log#L139836
[paired-store]: ../../../../../.worktree/isla-stage3-20261124/artifacts/store-400-off/raw.log#L78902
[plan]: ../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L301
[policy]: ../../../../../isla/specs/isarch-cli.md#L543
[prefix-cert]: ../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L157
[propagate]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L1089
[ready]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L1259
[reason]: ../../../../../isla/isla-lib/src/executor/speculation.rs#L53
[remote]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L1408
[resume]: ../../../../../isla/isla-lib/src/executor/region_engine/prefix_resume.rs#L15
[retry]: ../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L839
[rollback]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L968
[scope]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L361
[stage1b-scenes]: result-stage1b.md#L54
[state]: ../../../../../isla/isla-lib/src/executor/region_engine.rs#L754
[stats]: ../../../../../isla/isla-lib/src/executor/stats.rs#L318
[tx]: ../../../../../isla/isla-lib/src/smt/transaction.rs#L319
[width]: ../../../../../isla/isla-lib/src/executor/region_merge/consumer_continuation/width_closed.rs#L425
