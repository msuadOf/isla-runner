# Path Merge 实施前审查清单

基线为 Isla `e900dacf`，以下源码行号相对 Isla 工作树。验收分开计算正常出口组、普通任务和错误终态。以关闭合并的逐输入结果为参照，包括错误、寄存器和有序事件。

## A　限制和准入

|位置|现状与分类|改法、不变量及验证|
|---|---|---|
|executor/region_merge.rs:400、413、1185、2144、2305，executor/task.rs:116，config/path_merge.rs:140，specs/isarch-cli.md:114|③ 步数默认无限，有限值产生 StepBudget，共用或逐轮续配，也触发循环分段|去掉扣费、续配、以余量选择交付的路径及 TOML/CLI 入口。检查有限值和 -1 都报错，有限循环各输入返回相同|
|executor/region_engine.rs:345，executor/region_merge.rs:597、1195，config/path_merge.rs:126|③ 根与子事务共用片段余额，默认无限，先扩展的子树能耗尽其他子树额度|删除共享计数及所有扣费。互不兼容的两个子组都回父层，再比较正反就绪顺序|
|config/region_options.rs:89，executor/region_merge.rs:799、2405|③ 普通区域与具体值消费者各有深度准入，默认无限|删除两个入口和配置，保留真实保存点深度统计。用旧深度夹具核对两层以上结果|
|executor/region_merge.rs:548–570、739，executor/symbolic_length.rs:917，config/path_merge.rs:284|③ 显式 fork、深度、回跳、采样、PC 限额会改变区域拆分；普通执行遇限额会截断或具体化。默认无限|普通执行的显式处置影响可达集合，跳过该处置会改变样本及错误契约。保留普通路径的计数语义，需要在父区域精确模拟该计数或在配置解析时拒绝冲突组合。用同一限额比较普通与合并的保留输入|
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
|ExitUnsat、SymbolicAssertion|根正常域空／存在违反延后断言的输入；失败可以带着根回滚|能证明空域时只消去相应正常叶；有错误见证时需要保留其错误类型与守卫。根义务未归属到具体臂前不可直接交付。测试正常臂加错误臂|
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
|region_merge/delivery.rs:82–143|根组发布后已有 Fork 事件、任务检查点和可观察输出；两个独立根日后可以遇到同一 PC|跨已发布任务的强制撤回需新发布契约，列为待决定。现有契约下不能修改已经被观察的输出。离线去重只适用于收集完的有限输入|
|region_merge.rs:658，region_engine.rs:359|未来可达性没有通用在线算法|对任意程序 P，一条分支立即到 J，另一条模拟 P 后到 J。在无界语义中，判定第二个到达是否存在即可判停机；在有限时间／内存里只能对已闭合的到达集给保证。乘积还要求各组合可达且互不相容；内外层共用布尔条件时只有两种可达组合，机械计算 2×2 会引入假输入。验证独立条件及相关条件|
