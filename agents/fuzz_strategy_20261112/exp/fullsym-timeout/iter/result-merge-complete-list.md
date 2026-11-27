# Path Merge 实施前审查清单

基线为 Isla `e900dacf`，以下源码行号相对 Isla 工作树。验收分开计算正常出口组、普通任务和错误终态。以关闭合并的逐输入结果为参照，包括错误、寄存器和有序事件。

**最终复审暂缓合入 `53618b88`。** 普通限额、侧出口、严格写迹、四成员循环以及部分前缀模式下的回调次数已有逐输入回归。600 秒内 STORE 成功根 30→27，LOAD 31→39。STORE 一个写根已通过准入并进入认证，LOAD 两个读根均在途。后续仍须验证 STORE 长窗译址重入与 243:9 的查询、LOAD 的 `finish_arrivals` 重写及已发布任务的契约边界。下文各轮数据保留其版本口径。[最终提交与验收](result-merge-complete.md#最终提交-53618b88-的验收) · [逐项修复](result-merge-complete.md#独立复审后的修复与验收)

## 第一轮收口清单（2b4fa7ad）

|项目|已交付与验证|保留的后续项及原因|
|---|---|---|
|预算与普通策略|区域的步数、片段、嵌套预算已移除。普通 Assume 按原语执行，内层 Off 有正常兄弟时仍可汇合。单独深度上限保留原 PC、步数和错误；全部到达均截断时保留普通回调次数。|通用采样／混合限额依赖每条原始路径的签名、分叉序号、计数。当前合成帧不能恢复所有成员历史。Interrupt 和 ZeroInstruction 仍待处理触发寄存器、PC 记账与原操作数。|
|STORE 拒绝与侧出口|固定布尔实参的负缓存、间接引用、可回滚的新鲜符号分别测试。真实可达的无版本普通写在指令前保存并认证；普通 5 叶到两组，翻译 2→1 次。不透明设备回调和严格有序重复写走逐成员恢复，相关准入测试 8 项通过。|完整两小时窗口的 task 273 启动数及 243:9 的查询时间仍待实测。任意外部写回调可以观察输入是具体值还是 ITE，在缺少成员快照时保留重放。真实 STORE 的默认数组内存由原版本化路径处理。|
|Carbon 1、10，出口规划|固定表示、原始成员齐全的当前前沿使用下界或有序二叉森林穷尽证明。10／64 成员实测 9／63 次试合，严格最少 2 组。可用原有调试通道查看证书。|已丢失的历史组合、未来分支、不可撤回的 collector 交付不在证书域内。|
|Carbon 2、4，波前与正常延续|真实 helper 穿过六个连续菱形，两种策略逐输入 65→1 叶，公共观测 126→6 次、历史 64→7 条。提前 End 夹具共享尾块 2→1 次。|同一动态调用帧、局部无环域和可表示状态才可合。提前异常、远端臂、路径签名不同或状态一直互不兼容时仍可能分开；不能保证任意程序避开指数级真实状态。|
|Carbon 3、7，侧出口与义务|义务保留原守卫与逻辑臂所有者，独立认证出口组，可证空的组单独消去。显式退出、顶层／深层 Arbitrary 保留普通终态。悲观断言的单一普通成员夹具 3→2 终态，8 个输入逐一一致。I9 为 4/1/1 条正常叶，退出 3 按 property 原契约表示 incomplete。|已汇合后又依赖原始路径划分的断言，仍需保留原始检查点与成员域。全空根、Force 退出、无 SMT 及未知按原处置。旧 VerifiedPrefix 的所有原因尚未统一。|
|Carbon 5、6，任务与惰性值|提交前的纯局部续行解决 I7（2/1/1）、I8（4/2/2）和 I3（4/1/1）。单次公共 collector 仍逐输入还原字符串；严格迹和写足迹不同的组保留。|任意已发布 Task 的终态重组、通用虚拟根、通用惰性值仍待做。恢复共享符号前缀、样本签名及旧缓存投影是跨任务前提，已发生的回调无法撤回。|
|Carbon 8，访问顺序|普通 API 与缓存沿用可无损恢复的有序读取；原有支持读守卫的使用者可用偏序汇合。独立读／写夹具 3→1，真实逆序仍 2，schema 7 往返验证。|现有缓存不保存寄存器读取守卫；需要这种守卫才能重建顺序的组在缓存入口保持分组。|
|Carbon 9 与循环报告 6，差量和闭合|共同 let 表的 16 轮夹具槽访问 8576→320，约 26.8 倍。最后一轮和已累计出口在闭合处统一规划。|四个原始成员的早折可产生 3 组、全量重划可得 2。保留所有原臂的试作破坏常量前沿和历史回归，已撤回，红测留 `artifacts/region-loop-original-members-repro.rs`。任意被改动的 vars/lets 仍按原规则扫描。|
|循环报告 4、5，继续守卫及重写|保留完整路径守卫；复用已存在的有限域稀疏代入和具有前缀证明的上界缓存。|五个 LOAD 长根尚未完成；增量锚点索引和跨轮重写的来源／回滚验证仍属后续。本次没有用出口规划计数替代 `Rewrites::narrow` 的耗时验证。|

完整命令、提交与短测口径见[收口报告](result-merge-complete.md)。下方 A–D、初次“最终复验”及设计表保留为实施前与中间版本的记录，以本表为现状。

## 两小时长跑确定的 PM 优先级（第二轮追加）

对照版本为 `4a98d3ce`。STORE 是本机 T64，LOAD 是 4090 节点 T48。两者都不是下列实现候选的两小时验收。[第二轮报告与原始产物](result-long-1125b.md)

|优先项|原始证据|本项验收|
|---|---|---|
|STORE 的写根准入与普通路径重入|根事件中 `vmem_write_addr@106` 七次、`@218` 两次，全部在 admission 以 StateEffect 指向 `@135`，每次 0.57–2.84 ms。两轮共有 14 次同址拒绝。第二轮 task 273 的三次额外翻译仍存在，各用 190.0、195.1、178.6 秒。|先验证本次实参下两个入口都到不了 135，再验证真正到达的写臂从写前断点继续，最后分别计根拒绝、翻译启动和写根成功／在途。|
|STORE 的带假设查询|查询汇总第一项是 `sys/vmem_utils.sail:243:9` 的 CheckSatAssuming，14 次累计 25,195.03 秒，最长 6,925.64 秒，记录中 timed_out=0。累计按各线程相加，包含停止时才返回的查询；与 246:21 的毫秒级准入分别计量。|保留求解语义，独立记录该位置的次数、累计和最大耗时。消除 @135 的拒绝后仍须看长查询是否出现；600 秒窗口无法覆盖最长一笔。|
|LOAD 的出口汇合与有限域重写|五个在途 `vmem_read_addr@149` 根停在约 68.6 万步，最后进度均为 `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`。6600 秒采样的五个执行线程都在 Rewrites::narrow，其中四个在 Z3_simplify，另一个在子图代入；全部 93 条 Rust 栈中 50 条经过 Z3_simplify。|把 Carbon 循环报告点子 5 的依赖锥和重写缓存列为 LOAD 首要性能项。以相同根、相同阶段的 narrow 次数、原生化简时间、五个长根是否完成并发布缓存作验证；规划器折叠数和短根数不能替代。|

## A　限制和准入

|位置|现状与分类|改法、不变量及验证|
|---|---|---|
|executor/region_merge.rs:400、413、1185、2144、2305，executor/task.rs:116，config/path_merge.rs:140，specs/isarch-cli.md:114|③ 步数默认无限，有限值产生 StepBudget，共用或逐轮续配，也触发循环分段|去掉扣费、续配、以余量选择交付的路径及 TOML/CLI 入口。检查有限值和 -1 都报错，有限循环各输入返回相同|
|executor/region_engine.rs:345，executor/region_merge.rs:597、1195，config/path_merge.rs:126|③ 根与子事务共用片段余额，默认无限，先扩展的子树能耗尽其他子树额度|删除共享计数及所有扣费。互不兼容的两个子组都回父层，再比较正反就绪顺序|
|config/region_options.rs:89，executor/region_merge.rs:799、2405|③ 普通区域与具体值消费者各有深度准入，默认无限|删除两个入口和配置，保留真实保存点深度统计。用旧深度夹具核对两层以上结果|
|executor/region_merge.rs:548–570、739，executor/symbolic_length.rs:917，config/path_merge.rs:284|③ 显式 fork、深度、回跳、采样、PC 限额会改变区域拆分；普通执行遇限额会截断或具体化。默认无限|普通执行的显式处置影响可达集合，跳过该处置会改变样本及错误契约。保留普通路径的计数语义，将触发指令送到持有原限额计数的局部执行器。用同一限额比较普通与合并的保留输入|
|executor/region_merge/parallel_arms.rs:69，config/path_merge.rs:72–108|② 最小指令数32、入口成本比200、根错误叶并发门槛 isize::MAX、认证批64，影响移交或换求解器|保留，核对串行／并行出口、错误叶和轨迹|
|executor/region_merge/prefix_commit.rs:164，config/path_merge.rs:44，config/region_options.rs:67|① 路径墙钟和原生求解时限；可选布尔证明资源默认0，影响是否取得证明；无通用事务字节准入|保留真实终止。资源不足只说明尚未证明，不能认证守卫；进程实际内存不足后无法承诺继续执行。测试根超时及未判定|
|executor/symbolic_length.rs:337、555，config/region_options.rs:154，specs/isarch-cli.md:591|原语索引、位宽、u32 范围是语义；诊断最多两个站点，输出枚举 cap 不控制出口规划|保留。对窄化边界和失败索引做逐输入对照|
|executor/region_engine/organizer.rs:13，region_engine/join_groups.rs:119、302|② 队列与栈改变次序，覆盖搜索没有显式搜索预算|保留；穷举小规模分组且倒序验证|

## B、C　拒绝原因、传播位置及表示条件

每行的名称逐个对应 executor/speculation.rs:53–106。具体路由见同文件 129–232、region_merge.rs:976–1005、1094、region_merge/prefix_commit.rs:127–150、158–212。拒绝到根时 Adaptive 重走，Force 有独立错误语义。测试须同时观察内层是否拆分、父根是否汇合、原路径是否有同一返回值或错误。

|原因|最小触发例与现状|目标、恢复位置与风险／测试|
|---|---|---|
|UnknownFiniteDomain、UnknownZ3、UnknownDeferredMode|缺少可枚举操作数／查询返回 UNDEF／延后模式不做必需查询。子事务回滚后由各开关选择是否重走；根认证失败仍撤销|父分支入口完整时两条互补守卫留父层。不得用未知代替 SAT，测试不可达输入及祖先守卫|
|Z3Timeout、Z3ResourceExhausted、PathTimeout|单查询超时或耗尽资源可按开关重走；中断有单独排除；整条路径墙钟在认证处也会退出|拆开可恢复查询与真实中断。保留 on_unknown/on_path_timeout；注入时验证原错误|
|StepBudget、NestingLimit、FragmentLimit|第 N+1 步／层／片段拒绝，片段额度甚至在局部重试处再次拒绝|按 A 删除触发点；保留历史原因名称供旧记录读取，验证深层、跨臂|
|LimitSampling、LimitTruncation|真实 fork 遇显式限额，选择或截断一个方向|普通 fork 处处置并保存计数；擅自恢复两臂会添加已截掉的输入。验证带限额签名|
|ExitUnsat、SymbolicAssertion|根正常域空／存在违反延后断言的输入；现行失败会带着根回滚，目标见下表|能证明空域时只消去相应正常叶；有错误见证时需要保留其错误类型与守卫。根义务未归属到具体臂前不可直接交付。测试正常臂加错误臂|
|PolicyOff、Interrupt、ZeroInstruction、Assume、Assert、Arbitrary、Exit|内层显式 off，或遇一次控制指令；部分可在认证前缀后普通重走，默认开关关闭|off 的内部两臂可在父的 Jump 拆分；需真实普通执行的控制交给原语处理。测试终止、副作用恰好一次|
|NoJoin、HasBackEdge、ExceptionCheck、RegionEscaped、StackEscaped、SymbolicJump|无后支配点、有回边、异常检查、动态越界、退栈、符号跳转；准入与运行中的同一标签所持帧不同|入口仍完整时拆互补后继；动态越界要携带自己的 PC、栈和父边界，不能当作正常到达。验证越界和有限循环|
|UnknownExtern、RecursiveEffect、StateEffect、ImpureMemoryRead、CalleeStateWrite|未知外部调用、递归效应、两种循环前沿、设备读、被调函数写状态；部分切点必须普通重走|外部不透明副作用需要在拥有正确状态的执行器上只执行一次；对设备读的顺序和次数作对照。递归摘要可改进|
|RegisterReadAfterWrite、RepeatedRegisterWrite、RegisterReadWrite、RegisterSequence、RelaxedRegister|写后读／重复写／读写冲突／顺序冲突／relaxed 状态，最后两类在正常出口可分组|保留两组至状态或顺序重新兼容；有序模式不能丢弃读写，验证迹及寄存器值|
|IncompatibleState、UnionPayload、DepthMismatch、LoopHistoryMismatch、SamplingState|字符串、联合载荷、调用／执行深度、循环或采样历史不同；七类出口拒绝见 region_engine.rs:329；臂内同名拒绝仍可导致回滚|用守卫值及已证不可观察槽；不兼容历史留多组。验证部分匹配及后续用完冲突变量时重合|
|Monomorphize、ExpressionRetry、UnaryRetry、BinaryRetry、VariadicRetry、SpecialCallRetry、IntegerConversion、RetryCondition、SymbolicValueEnumeration、RetryOperand、AnnouncePc|各自的指令／表达式／不同元数原语／特殊调用／整数转换／条件／有限域枚举／操作数／PC 需要具体值；有互补候选时可在原 PC 重试，AnnouncePc 无通用前缀路由|复用 consumer_continuation.rs 和 prefix_resume.rs。缺完整域时需要普通求值，不得拿一个代表覆盖其余输入。测试有限两值、失败值及 PC 事件|

辅助文件核对范围为 region_engine/{dependencies,join_terms,poison_slots,prefix_resume}.rs（依赖、临时定义、不可观察槽及重试）、region_merge/{consumer_continuation,consumer_continuation/width_closed,exception_continuation,loop_fold,parallel_arms,parallel_errors,prefix_commit,delivery}.rs。以上处理的可表示性须与具体消费者、事件和真正出口一起判断。

## D　最小叶数与契约决定

|位置|范围与缺口|改法、不变量及验证|
|---|---|---|
|region_engine/join_groups.rs:237、302、410|同批正常到达项，先贪心，再枚举可逐项折叠的块并求不相交覆盖；严格模式有可证明下界|保留独立分区与排列穷举对照。证明只覆盖当前折叠关系；允许任意二叉表示是更大的问题|
|region_engine.rs:284，region_merge.rs:2144|循环出口只试上一组；早期提交可能丢掉后续重分组的备选表示|前沿闭合后才能在同一基准上规划。验证 A/B/A 次序以及早期选错搭档的情况|
|region_merge/delivery.rs:82–143|根组发布后已有 Fork 事件、任务检查点和可观察输出；两个独立根日后可以遇到同一 PC|在根内缓冲待运行 Task；已排队但尚未交付外部的终态从共同检查点重新命名并分组。对已调用外部 collector 的任务见下文契约边界|
|region_merge.rs:658，region_engine.rs:359|未来可达性没有通用在线算法|对任意程序 P，一条分支立即到 J，另一条模拟 P 后到 J。在无界语义中，判定第二个到达是否存在即可判停机；在有限时间／内存里只能对已闭合的到达集给保证。乘积还要求各组合可达且互不相容；内外层共用布尔条件时只有两种可达组合，机械计算 2×2 会引入假输入。验证独立条件及相关条件|


## 内层 Limit 与 SemanticPolicy 的逐臂处置

本节给出实现要求。以下 G 表示从事务根到当前指令的完整输入域，包括祖先选择、局部前缀约束、已采用的采样和已认证的假设。侧出口携带触发 PC、调用栈、局部帧、守卫、求解器检查点和路径计数。每个侧出口先记入当前保存点，子提交只移交给父；根提交后才可向调度器或 collector 交付一次。回滚丢弃该保存点以后的记录。只有在侧出口定义及守卫能够从共同检查点重建后，才可从正常域排除 G。未证明的域保留其普通处置。每个夹具另设两条可合的正常兄弟臂，检查父层仍汇为一组，并逐输入比较返回值、原始错误、访存及事件顺序。

|原因与指令位置（Isla 工作树）|当前臂如何继续或结束|针对该臂的验收|
|---|---|---|
|LimitSampling，executor.rs:2563、2740|在作出采样决定的 Jump/fork 保存已求值条件、采样状态及控制流计数。在 G 下执行普通 handler 选出的方向，提交一次 sample，追加所选条件，实际正常后继可重新入队。未被选中方向按原策略删除。若帧已汇合且原始成员计数或采样历史不同，按成员分别决定。|对照采样下标、所选输入和不可行的循环退出方向；重走不得再次递增计数。|
|LimitTruncation，executor.rs:2554、2590、2733、2852、3155、3757|在触发 Jump、Goto、调用或具体化处只终结 G。保留普通 execution_limit_error 的原因、函数、PC、记录与原错误处置；其余成员继续。|比较截断签名、位置、路径数和计数，与正常兄弟的汇合一同断言。|
|PolicyOff，region_merge.rs 的内层准入|只在该站点禁用子区域。沿 G∧c、G∧¬c 推进两个普通后继，继承当前父区域与真实 fork 处置；回到同一父出口即可再分组。|off 夹具还需覆盖带显式 fork 限额和 Force 的模式。|
|Interrupt，executor.rs:3243|对模型中断保留已求值的触发寄存器及操作数，按普通 handler 的触发／未触发守卫，从原调用 PC 继续。原生求解器中断按 query_failure() 载荷交原处置，与模型中断分别处理。|比较中断寄存器的读取次数、两条返回、原生中断错误和全局取消。|
|ZeroInstruction，executor.rs:3280|保留 announce 操作数；在 G∧(编码为零) 域执行原零指令终止，在其余域执行一次 announce 后继续。|零与非零输入分别验证终态和 announce 次数。|
|Assume，executor.rs:2908|在保存的操作数上执行原 assume；可继续的 G∧条件回前沿，普通语义判死的域从该臂移除。查询未知走该臂的原生策略。|真、假、未知三种输入；检查原语与读取各执行一次。|
|Assert，executor.rs:2974|分别调用实际的 optimistic / pessimistic 处置，保留消息、位置及各自对符号条件的语义。需原生处理时在指令前保存，只在 G 上执行，将正常延续送回前沿，原错误单独交付。|两种原语各对照真、假、符号和查询失败。|
|Arbitrary，executor.rs:3817|在 G 下执行原退栈：顶层保留返回 Poison；有调用者时将 Poison 交给原 continuation，将得到的 PC、栈与状态交回就绪队列。|分别比较顶层返回和被调函数返回后的副作用。|
|Exit，executor.rs:3839–3866|在 G 下按原 cause 缓冲 Explicit Exit、MatchFailure、AssertionFailure 或已配置的过滤结果。交付时使用原类型、原位置和错误叶守卫，不从父入口重放。|I9 同时记录正常叶和显式退出；property 退出码另验。|
|ExitUnsat，region_merge.rs:858，prefix_commit.rs 的逐组检查|先检查组，再定位到原始成员。只有 UNSAT 的成员被消去。所有正常臂为空时仍提交可达侧出口；未知成员走普通原处置。|一臂空、全空但有错误叶、查询未判定，分别对照。|
|SymbolicAssertion，region_merge.rs:836|每条延后义务保存引入位置、逻辑臂、原始帧和完整守卫。查询 G∧¬断言；证空则该臂通过；有见证则在保存点按原断言语义处理坏域，G∧断言继续；未知部分按原求解策略处理。不能用一个见证代表所有坏输入。|正常、反例和未知共存；检查错误消息及位置、各守卫投影和父层剩余组数。|

原生策略存在可观测差异。工作树 artifacts/red-native_query_failures_keep.log 中，on_unknown=dead 的丢弃计数为 1，无条件保留两臂的期望为 0。Force 的合并失败与默认 panic 同样属于错误契约。局部处置需保留这些策略；整个进程因原策略或硬资源界限而终止时，无法同时保证兄弟在该进程里继续运行。另有 src/isarch/samples.rs:330 用 partial_commit_prefix 选择主迹访存守卫投影。移除选项后无条件补录会改变已有样本。该投影的迁移先停在原契约；实际交付路径须另存来源。

## Carbon 设计对照

顺序为 1、2、3、8，随后 4、5、7，最后 6、10。9 的循环问题纳入有限前沿处理。下表的性能和站点数取自 Carbon 工作树 artifacts/rust_probes.json、carbon_pm_probes.rs 和 sail-scenarios.md；它们是原型记录。当前候选的独立复跑在最终报告中另列。[设计与复现命令](../agy/carbon-pathmerge-design-1.md)

|点子与取舍|源码、证据、实施及验收|
|---|---|
|1 部分采纳，使用可证明的收缩或下界|region_engine/join_groups.rs:204、234。10 项为 8 个 Ok 位向量及两个不同 Err 字符串，最少 **2** 组。原型 3,616,835→19 次，6,263.14→1.38 ms。frame_skeleton 主要读取 vars，遗漏寄存器、事件、调用／采样历史。先用完整 prepare_state 得到可行上界，再用同构造子同载荷位置的永久冲突给出下界；相等即可停止。无法证实时保留原始成员，搜索包括左右均为合成组的二叉森林。候选另有四项反例，旧左折叠为 2，穷举为 1。|
|2 采纳同 PC 波前|region_engine/organizer.rs:7 的栈／队列按到达次序取单项。按无环 CFG 的逆后序调度，在同一事务、调用实例、PC、循环轮次和可重建检查点汇集后运行实际规划器。循环按 SCC 内轮次分隔；守卫和已有成员均保留。k=6 实测 65 次到达、1,959 步；约 160 步是预测。后继均可合的顺序菱形才有线性步数保证；k 个独立、一直可观察且不兼容的输出需要区分全部组合。|
|3 采纳事务内侧出口|region_merge/prefix_commit.rs、region_merge.rs 的 VerifiedPrefix、region_merge/delivery.rs:48。按上一表保存 G 和快照；普通侧的断言、读、写、外部调用只执行一次。验证 I9 的 1 正常＋1 退出；Carbon 的 I9 property 三种模式均退出 3，不能作为正确性通过。|
|8 采纳真实事件偏序|region_merge.rs:108 与 region_engine.rs 的读序合并。每个事件保留身份、执行守卫以及同一路径真实先后边；并集拓扑排序仅用于发布。内层分别读 R1、R2，外层另一臂读 R2→R1 应可一组；相反的两条真实顺序若无法用公共迹投影表示则分组。逐输入检查事件内容、次数、顺序，包括重复访问和写事件。|
|4 采纳正常延续后支配点|ir/regions.rs:412、709。静态 25,517 个 Jump 中 9,799 个以函数出口汇合，其中 4,140 个有共享内部延续，是候选数。只把已识别并能交付的终止边接到侧出口，验证剩余所有正常路径均经选定汇合点；未证明的边保留。验证提前 return、正常退栈、异常与循环。|
|5 部分采纳虚拟根及跨 Task 终态规划|region_merge/delivery.rs:48，executor.rs:3881 的外部 collector，smt.rs:100 的 SymRemap。任务入队与向外部交付分开计。对可缓冲的同一指令创建共同根，保留共享输入符号，仅重命名各 Task 的私有后缀（含守卫、状态、事件和义务），待有限前沿闭合统一分组。I7 的 2→1 与 I8 的 4→2 是验收目标。外部 collector 可在每条路径上立即产生不可撤销副作用，已经调用两次以后无法使观察者只看到一次；把任意 collector 改成批量回调需改变契约，停在该边界。|
|7 采纳按逻辑臂认证|region_merge.rs:836–891，smt/deferred_assertions.rs，prefix_commit.rs:158。义务绑定保存点和域，正常组与错误组分别查询；关闭 SMT 时不得启动原生认证，未知域普通求解也不可执行时按原错误交付。测 SAT／UNSAT／未知和兄弟臂，不以整组并域 SAT 代替逐组检查。|
|6 部分采纳内部惰性值|primop_util.rs 的 merge_val_mode、executor/concrete_values.rs 和 consumer_continuation。先把备选值及守卫保存在执行器私有槽；赋值覆盖时可直接丢弃旧备选；首次可观察消费前按守卫重放原消费者。公开 Val、样本、缓存和迹出口必须收束为原类型。若需要让外部消费者识别新变体，停在该接口。验收死字符串、实际消费字符串、不同位宽及含副作用的消费者。|
|9 部分采纳循环出口，暂不改帧容器|region_engine.rs:281 的 append_loop_exit 只折叠最后一组，region_merge.rs 的 Separate 会拼接旧前缀。有限循环先保留原始出口到闭合，用 A/B/A 与提前选错配对检查最终分组。全局更换 LocalFrame 容器缺少本候选的复制开销对照，且不解决上述组合缺口。|
|10 采纳可核查的边界和证书|join_groups.rs:204、234。对闭合、已认证、表示规则固定的原始成员集记录下界 L、实际可构造组数 U 及冲突见证；L=U 或穷尽全部二叉森林才可报最优。L<U 报实际间隙，上界无逐输入验证时不能作为证书。记录限于内部诊断；外部格式变更须停在接口。未来可达性的停机归约只适用于无界语义；有限机器可穷举但不保证硬时限内完成。I7/I8、A/B/A 及偏序夹具均是可验证的有限反例，需逐一解决。|

### 已复现的契约停点

在现有 release 测试二进制上单独执行 `ISLA_F2_ERROR_CHILD=assertion ISLA_F2_FORCE=1 ISLA_STATS=1 … --exact executor::tests::region_merge_tests::region_merge_f2_force_and_adaptive_errors --nocapture`，得到 `SymbolicAssertion=1`、普通 fork 0 次、退出 86。测试在 collector 内显式断言 Force 不会调用它，父测试核对退出码和拒绝原因。若把这个注入错误交付为普通错误叶并让兄弟继续到 collector，会破坏已有契约。保留 Force 退出，在此处停止扩展；Adaptive 的正常兄弟仍属于实施范围。证据为工作树 `artifacts/contract-force.log` 和 `isla-lib/src/executor/tests/region_merge_tests.rs` 的 `region_merge_f2_force_and_adaptive_errors`。单线程公共入口也会在取下一个任务之前调用 collector，见 `executor.rs` 的 `start_single_with_timeout`。未来的内部批处理可以减少尚未交付的任务；对已发生的外部副作用无法撤销。

用本工作树第一版 release 的 isla-property、Carbon 的 B64 IR 及 recursive 配置复跑，I7 期望 1 实得 2（退出 2），I8 期望 2 实得 4（退出 2），I9 期望 1 实得 2 条正常路径且有未完成路径（退出 3）。见工作树 `artifacts/I{7,8,9}-before.log`。


### 最终复验回填

- 点子 1 的可证明下界已接入真实规划器。n=10 的 release 夹具是 9 次折叠、70 μs、严格最少两组；n=64 是 63 次、457 μs。四成员左右合成反例为一组。搜索检查真实墙钟与远端取消。
- 点子 6 的即时覆盖子集解决了 I7。两种位宽普通／递归／平铺均为 2/1/1，逐输入通过。I8 在 B64 仍有 4 条正常叶，I9 递归及平铺仍有 2 条正常叶并以 3 退出。
- 逐项实施状态、尚未完成的有限反例、release 全库、场景及 LOAD／STORE 数据见[最终报告](result-merge-complete.md)。

## STORE 专项与 Carbon 循环报告对照（11 月 25 日追加）

长跑的五条记录都在建根保存点前结束。四次入口为 `vmem_write_addr@106`，一次为 `@218`，首个拒绝位置都是 `@135`。在本次使用的 rv64d.ir 第 58862、58868 行，`jump zres` 控制 `match_reservation`；普通 STORE 第 292359 行传 false，SC 第 293815 行传 true。场景第 61 行把该原语配置为 `undefined : %bool`。加载路径为 `config.rs:1343,1364 → ir.rs:1462 → primop/effects.rs:337 → executor/region_summary.rs:313`。准入扫描 `region_merge.rs:735` 才把生成新鲜布尔的闭包归为 StateEffect。五次拒绝时尚未执行后面的内存写或设备回调。task 273 首次进入翻译后，又在 4511、5142、5427 秒进入同一根，三次根墙钟累计 5502.37 秒，执行时段相互重叠，task 编号不能区分动态调用或虚拟地址。[长跑时间线](result-long-1125.md) · [Carbon 循环分析](../agy/carbon-repeat-rounds-1.md)

|建议和取舍|实施条件与验收|
|---|---|
|点子 6A，采纳新鲜符号的事务分类|把配置产生的可回滚新声明与任意 Reset 闭包区分。保留每次调用的独立性、类型及联合体判别值约束，核对枚举的全局定义事件。测试普通 STORE 不执行 reservation、可达调用的返回值独立、回滚不泄漏声明，以及真实写状态的原语仍受准入控制。|
|点子 6B，采纳按当前实参裁剪准入|遇原本会拒绝的指令，核对它是否能从当前入口到达。只利用帧内已经初始化、在区域内无写入且地址未逃逸的布尔形参，循环回边也遵守该条件。未知值保留两条边。结构缓存可共享，依赖实参的拒绝不能污染同站点的另一次调用。用假／真／符号实参及区内重赋值夹具验证。|
|真实写臂，采纳局部侧出口|实际到达不可推演写时保留写前 PC、完整守卫和翻译后的帧，随保存点缓冲，根获证后发布。STORE 形状夹具逐输入比较写地址、值、次数、正常兄弟的汇合及翻译执行次数。真实样本的验收分别数准入 @135 拒绝和 task 273 的翻译根启动。|
|点子 6 的循环差量，部分采纳|现有 region_engine.rs:841 扫两侧全部 vars/lets；frame.rs:498、567 暴露可变绑定。差量须相对于同一基帧且包含删除、惰性初始化、调用恢复与汇合产生的槽；End 处原有清理也要执行。用全量汇合做语义对照。Carbon 的 1.58 秒来自缩小 LOAD 的一轮，不能折算为 STORE 的收益。|
|点子 4，部分采纳继续守卫下推|region_engine.rs 的 branch_arm 和 region_merge.rs 的循环继续臂已传递完整守卫；smt/no_smt.rs 有结构化蕴含与有限域判定。在 PM 内可使用已证明的守卫事实。锥切片过近似查出 UNSAT 才能剪枝，SAT 或 UNKNOWN 保留路径；节点数和查询时间只能控制可选证明。|
|点子 5，部分采纳有限域重写|smt/finite_domain/arithmetic.rs:695、817 已按依赖锚点稀疏代入；rewrites.rs:58、176 已有断言与事务臂缓存，scalar.rs:574 有前缀认证的标量上界。PM 复用这些机制。新增跨轮索引需跟踪定义身份、断言与守卫的来源和回滚世代，避免在兄弟臂复用无效等式；全局 SMT 索引另属求解器层。|

先验证假拒绝和真实写臂，再用相同 IR、配置、线程数在本机对比追加修改之前的 final-STORE。命令内单路径限时 3600 秒，整程序窗口 600 秒，收尾 20 秒。以根启动事件的 origin 和 task 计数，分别给出含首次的总次数与额外重入。长跑三次额外启动都晚于短测窗口，600 秒内看见一次不能证明两小时也只有一次。
