# seg／整寄存器修复：阶段记录归档

本文保留截至2026-11-14的阶段报告原文；其中“当前”“在途”仅指各阶段当时状态。最新结论和验收表见[修复结果](seg-fix-results.md)。原文件同目录迁移，证据链接保持有效。

# seg／整寄存器修复结果（2026-11-14，验证进行中）

**尚未全部达标。只有旧版R8 VSRETYPE完整PASS；当前统一版本尚无目标PASS。**

## 当前候选R15（2026-11-13，已冻结／待派发）

R15已补齐直接End的死亡旧槽处理，库919通过／9忽略、附带／缓存／文档通过；冻结R12 IR的单函数正式解析／CFG检查1通过：147号分支汇合到254号End，zz419已判死，RETURN保持。release67.263秒、fmt／完整自有补丁forward apply --check与本次致命自审通过。先前两项旧测试只要求保守保留死亡基态槽，现补入join后的真实读取来继续验证活跃槽保留；相关失败日志保留，不列PASS。

完整自有补丁26文件，二进制isarch-seg-r15-final、源码source-r15与模型严格IR ir-r12单独冻结。两份closed热队列含九项及MRET旧4输入检查，按节点释放事件等待；T16／default／path-merging、内外2h、不限执行次数，所有禁止绕过均未使用。R14 VLRE也已满7201.459秒外限未完成／error0／无summary，VSRE已满7200.615秒外限未完成／error0／无summary；R15 VSRE验证中remote-r15-store-available-1（controller846474）待启动确认；其余，未派发余项已撤下。R15尚无目标PASS。

[完整补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r15.patch)、[相对R14增量](../../.worktree/seg-fix-20261112/seg-evidence/seg-r15-over-r14.patch)、[库检查](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r15-final.log)、[真实IR边界检查](../../.worktree/seg-fix-20261112/seg-evidence/r15-real-ir-shared-end.log)、[来源及配置](../../.worktree/seg-fix-20261112/seg-evidence/provenance-r15.json)。

R15 load已提交remote-r15-load-available-1（controller2140927）待确认启动，VSRETYPE在preston原次继续。R14当前实跑三项VLX／VLRE／VSRE全部满2h外限未完成，均error_count0且无summary。

## R15实际验证（未达标，继续其余目标）

VSRETYPE在preston完整给满7200.376秒后外限结束，error_count0、problem空、无summary。末次187041次尝试／183034成功，3980次拒绝全部为step_budget；未见实际执行错误，不能将拒绝预算等同于执行次数限制。未据此放大预算。store队列接续剩余三项，load已实际完成MRET8.535秒／2条、旧4输入全接纳后态一致，VLXSEGTYPE在途。R15九项当前0项PASS，不以组件验证代签整项。

[实际结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r15-store-available-1/results.jsonl)。

R15 VLXSEGTYPE也已完整给满7201.069秒外限未完成，error_count0、problem空、无summary。末次23562次尝试／23075成功／448拒绝，**union_payload拒绝已消失**；余下step_budget320、state_effect64、retry_operand64，fork633。实际数据证明修复了该拒绝类别，不能证明整体2h达标，也不能把相同外限下fork较少直接解释为加速。队列继续其余目标，二进制／IR／参数冻结。

R15 VSSEGTYPE在preston也已满7200.253秒外限未完成，error_count0、problem空、无summary；store继续VSSSEG／VSXSEG。当前三项实际结果均未达标，继续剩余六项，未改二进制、IR或预算。

## R16独立预算对照（2026-11-14，验证中）

R15 VSRE末次3980次拒绝全step_budget，VLX仍有320次同类拒绝。现有8192步只限制一次合并推演，达到后回退普通执行，不限制普通执行次数或丢弃路径。R16独立将该优化预算放宽至65536，保留共享／嵌套预算协议及16层保护；SMT／2h期限、输入、路径和32GiB资源保护不变。

两臂各5000条纯IR赋值的小回归在旧默认下真实红灯（普通2条、合并仍2条），并核对返回关系与全输入覆盖；新版完整库920通过／9忽略及附带、缓存、文档通过；release71.364秒、fmt／完整27文件补丁apply-check及本轮自审通过。已将R16 MRET旧4输入检查及VSRE一个代表追加在已有所有R15 store项之后，priority=-1，独立binary／ID／cwd，原生scheduler热队列；不取消R15、不提前重排其余八项，不承诺加速。R16已在原store队列的所有R15项之后实际开始：MRET2.713秒完整2条，旧4输入全部接纳且后态一致；VSRETYPE已接续原次2h。结果由同一store主控落盘，并按R16 ID单独汇总，不改署R15。

## R16实际结果（2026-11-14，未采用放宽默认值）

R16 VSRETYPE在同一preston完整给满7200.205秒外限未完成，error_count0、problem空、无summary，未达标。末次260274次尝试／259700成功／544拒绝（全部step_budget）、fork1054；比R15拒绝／fork少仍不足以证明2h完成或独立加速。MRET2.713秒及旧4输入全接纳／后态一致只签组件，不签VSRE。

工作树源码已精确恢复冻结R15，默认推演预算8192；R16完整补丁、二进制、source-r16、验证和失败证据保留，不并入默认值。恢复后fmt／R15完整补丁reverse apply --check通过，复用与冻结源码完全一致的919库验证，未重复跑库。普通执行、模型与IR均未改。原store主控已结束并释放preston，最后R15 VLSSEG仍在4090原次2h。

## R15逐项当前结果（2026-11-14）

R15已实跑8/9，0 PASS；余1项按原队列完整验证。已结束项的详细状态／错误及未完成数见报告，不能用error0替代完整summary。共享End死亡槽修复已在真实VLX消除union_payload拒绝，整体目标仍未达标。R16单VSRE对照timeout／7200.205秒，结果不改署R15；未合入。

<!-- SEG_R15_TABLE_BEGIN -->
| R15 clause | 当前结果 | 秒 | error_count |
| --- | --- | ---: | ---: |
| VLSEGTYPE | 外限未完成 | 7200.571 | 0 |
| VLSEGFFTYPE | 外限未完成 | 7200.744 | 0 |
| VLSSEGTYPE | 待结果 | — | — |
| VLXSEGTYPE | 外限未完成 | 7201.069 | 0 |
| VSSEGTYPE | 外限未完成 | 7200.253 | 0 |
| VSSSEGTYPE | 外限未完成 | 7200.240 | 0 |
| VSXSEGTYPE | 外限未完成 | 7200.565 | 0 |
| VLRETYPE | 外限未完成 | 7200.714 | 0 |
| VSRETYPE | 外限未完成 | 7200.376 | 0 |
<!-- SEG_R15_TABLE_END -->


## R12实际失败与R13准备（2026-11-13）

R12 VSRETYPE在1372.306秒实际CheckSatAssuming超时，error_count=1、无完整summary；其余三项store未派发。R12 MRET用9.349秒完整2条，旧4份输入全部接纳且后态一致；VLRETYPE在4090已完整给满2h、7201.459秒外限未完成，error_count0、problem空、无summary，其余load未派发项已撤下。R13已将内部类型标签的逐项等式改为完整集合的无符号闭区间：失败公式70组标签域的5754个等式可精确表示为140个界比较，所有合法值和缺口保持。红灯已确认旧700连续标签需2801节点，新实现及等价验证已通过；暂不宣称整项提速。

[R12 store结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r12-store-available-1/results.jsonl)、[R12 load结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r12-load-available-1/results.jsonl)、[失败标签域统计](../../.worktree/seg-fix-20261112/seg-evidence/r12-tag-domain-shapes.json)、[R13红灯](../../.worktree/seg-fix-20261112/seg-evidence/r13-tag-domain-red.log)。引擎正在准备R13，复用严格R12 IR；不增加输入限制、查询或执行预算，不改tactic。

## R13组件验证（已实现，整项待验）

共用helper已接入初始符号值及路径合并的两个标签域约束入口。连续段至少3个编号用无符号上下界，单点／两点保持等式；排序、去重和checked_add保持全部合法值及缺口，也不会在u32最大值处回绕。未增加变量、查询、执行限制或模型专用名称。

有效库验证917通过／0失败／8忽略，附带、缓存、文档测试通过；数组内存35、条件访存终值1通过，fmt、补丁forward apply --check及本次致命问题自审通过。旧700个连续标签为2801表达式节点，新编码不超过16节点；新旧完整集合谓词不等式在32位符号域求解为UNSAT，覆盖空集、重复、缺口、跨符号位、u32最大端及700个连续标签。首次测试参考公式的线性OR树造成测试线程栈溢出，失败日志保留；将参考OR改为平衡树后完整验证通过，生产helper未因此修改。

[完整自有补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r13.patch)、[相对R12增量](../../.worktree/seg-fix-20261112/seg-evidence/seg-r13-over-r12.patch)、[库验证](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r13-final.log)、[自审](../../.worktree/seg-fix-20261112/agents/seg_fix_20261112/review.md)。Release成功（88.947秒），冻结为isarch-seg-r13-final；新实验复用严格R12 IR，九项真实性能尚未签收。R13 store首次提交（remote-r13-store-available-1，controller328112）在预检遇owner竞争，return125、所有job CANCELLED且node为空，已确认未执行后回到节点释放等待；不计为目标失败或重复运行。load已在remote-r13-load-available-1（controller608349）实际启动：MRET13.206秒完整2条，旧4输入全接纳且后态一致；随后VLXSEGTYPE在途，保持原次完整2h。原生scheduler热队列：4090五项load＋MRET旧4输入检查，preston四项store；T16、default、path-merging、内外7200秒、执行次数不限。preston等待器首次SSH主机别名无法解析，在派发前失败，已按节点配置地址重启；不记为clause执行失败或重跑。

## R13实际结果与R14准备

R13 VLXSEGTYPE在4090完整给满7201.049秒后外限结束，error_count0、problem空、无summary，未达标。末次25166次合并尝试／23992成功／1152拒绝，1023次拒绝为union_payload，集中在vmem_read_addr153行。拒绝计数不能代表墙钟占比，仍未量出标签域编码的整项收益。R13 VLRE也已满7201.458秒外限未完成、error_count0、problem空、无summary；未派发的其他load已撤下。R13 store第二次提交remote-r13-store-available-2（controller2023589）已实际给满VSRETYPE7200.566秒外限未完成、error_count0、problem空、无summary；余下未派发store已撤下。

当前IR在分支前声明动态位向量联合类型临时槽，错误臂直接返回、成功臂赋值后返回；现有合并仍处理这些出口后不再读取的旧槽。未初始化臂的符号联合值含不可表示的Poison载荷，和成功臂实际位向量不兼容。R14已由小IR回归验证该结构，只在函数出口释放既有活跃性分析证明死亡、未取地址的已声明槽，保留RETURN、let、寄存器及普通join规则。不会放宽union载荷类型／位宽限制。R14库919通过／8忽略及全部附带／缓存／文档通过，fmt／补丁检查／本次自审通过，release成功（62.606秒）。冻结isarch-seg-r14-final／seg-r14.patch／source-r14；R14 load在remote-r14-load-available-1（controller3286396）实际通过MRET11.192秒／2条及旧4输入全接纳且后态一致，VLXSEGTYPE在途；store在remote-r14-store-available-1（controller3427772）实际运行VSRETYPE，T16、同一严格R12 IR、default／path-merging、内外2h且不限执行次数。该改进是否足够仍须实际运行。

[R13完整结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r13-load-available-1/results.jsonl)。

## R14实际结果与R15共享End修订

R14 VLXSEGTYPE完整7201.283秒外限未完成，error_count0、problem空、无summary；仍有888次union_payload拒绝集中在153行。R14只识别虚拟FunctionExit；实际IR的两臂跳到同一个254号End，所以该出口形式未被优化。不能把R14的小IR通过解释为真实拒绝已经消失，也未证明整项加速。R14 VLRE也已满7201.459秒外限未完成／error0／无summary，VSRE已满7200.615秒外限未完成／error0／无summary；R15 VSRE验证中remote-r15-store-available-1（controller846474）待启动确认；其余2h，未派发余项已撤下。

R15仅将直接End指令识别为同样的函数返回边界。共用End小IR在R14下真实红灯（仍2条而非1条）；新增冻结IR单函数静态检查，直接确认147号分支的join与zz419活跃性。实现与完整验证进行中；RETURN／let／寄存器／取地址和后续读取保护、普通join及严格载荷类型规则不变。

## R11失败与R12修订（2026-11-13）

R11 VSRETYPE在preston／T16运行2216.922秒后，`Ok(true)`匹配处（vext_mem_insts.sail615:11–15）实际CheckSatAssuming达到原60秒期限，error_count=1、无完整summary。驱动随后143退出，余三项store未启动；R11 load也在scheduler派发前撤回。不能当作2h超时，也不能签收R11。

实际失败查询295038字节，无select／store或除法，尚有**一处128位bvsrem_i**。它来自`valid_whole_register`的5位向量寄存器号对nf取余，而非615行单独的表达式。nf在Sail中的类型`nfields_pow2`只允许1／2／4／8，查询完整保留四值约束，但AST中的nf仍是一般64位变量再符号扩展。

R12只在该模型函数将`unsigned(r) % nf == 0`等价改成5位`r & (nf-1) == 0`，保留类型及原非法判断，未加数据分支或限制输入。32个寄存器号×4个nf的完整128组合核对相等；严格新IR已用502.677秒生成，Sail插件及生成配置与R6一致，静态IR确认该函数已改为5位and／eq且无mod调用。引擎仍为R11的已验证二进制，未重复编译、测试或更改求解策略／60秒期限。整项性能必须由新IR实跑确认。

[实际失败结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r11-store-available-1/results.jsonl)、[失败查询](../../.worktree/seg-fix-20261112/seg-evidence/r11-failed-smt/)、[完整域等价数据](../../.worktree/seg-fix-20261112/seg-evidence/whole-alignment-equivalence-r12.json)、[模型增量](../../.worktree/seg-fix-20261112/seg-evidence/seg-model-r12.patch)。原R8整项PASS保留其版本；R11组件PASS不等于实际目标PASS。

## 新确认的整项结果（2026-11-13）

| clause／版本 | 节点／线程 | 状态 | 秒 | 结果条数 | 错误／超时／未完成 |
| --- | --- | --- | ---: | ---: | --- |
| VSRETYPE／R8 | preston／T16 | **finished，PASS** | 5108.277 | 3194 | 全部0，完整summary，return_code=0 |

[实际结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r8-store-available-1/results.jsonl)。该PASS仅签收冻结R8，不改署R11；R11保持对应项复验。R8 controller已完整退出／释放节点，R11 store批次已接续，包含VSRETYPE、VSSEGTYPE、VSSSEGTYPE、VSXSEGTYPE。R9 VLXSEGTYPE仍保留原次完整2h。

## R11实现与组件验证（历史版本，整项失败见上）

R11保留R8的调用入口真实副作用边界，新增以下通用能力；没有重新采用R7的宽泛延后。

1. `MemoryCallbacks`显式声明完整路径状态可合并，默认关闭。SeqMemory只将两臂当前数组以ITE合并；初始数组、索引位宽、区域布局及具体字节必须相容。非纯读取回调、Custom／Constrained、标签、同步、屏障及其他真实外效仍在执行前拒绝。写原语独立归WritesMemory，不归Pure，不含模型函数名判据。
2. ReadMem／WriteMem均记录完整guard与主迹访存序号；样本导出、成员检查、缓存JSON／二进制及旧JSON终值输出都过滤未执行事件。历史字段`memory_reads`保留名称，现包含全部条件访存。两臂写后读、原内存隔离、不同写值、错误后态拒绝和缓存往返均有回归。
3. 相同读取条件保持幂等；不同条件的Or通过已有`solver.define_const`共享为布尔符号，避免Rust记录反复深复制共同前缀。不增加check_sat，不改guard公式；沿用原事务回滚、checkpoint与定义依赖。

R11完整库**915通过／0失败／8忽略**，附带、缓存及文档测试通过；实际数组内存模块35项、终值过滤1项通过；fmt、release、完整补丁forward apply --check及本次增量自审通过。真实R6 IR的静态检查1项通过：PMA／HTIF无拒绝，vmem读写函数剩余拒绝均为MemoryWrite，可由显式适配的数组回调处理。静态解析保留原有未注册原语告警，本检查没有执行clause，不能据此签收目标。

版本仍为31a36d2f＋round9继承状态＋独立补丁，模型cbb4766f＋round2冻结源码及一处字节指数等价改写，复用严格R6 IR。smt-thread-interrupt、atomic Z3 5.4、T16、default／path-merging、内外120m保持。执行次数不限，无workaround／ordered_symbolic_retries／PPN绕过／固定x1。

R10库915及组件验证通过，但未派发，由R11在等待阶段替代；未伪造clause结果。R11分配4090的五个load及旧MRET检查、preston的四个store；各实验只在所属节点一次。两份队列均closed=true。R8 VSRETYPE已完整finished，R9 VLXSEGTYPE继续原次完整2h；其余未启动项已从旧热队列删除，不改其他任务／队列／锁。

[最终完整补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r11.patch)、[R11相对R10增量](../../.worktree/seg-fix-20261112/seg-evidence/seg-r11-over-r10.patch)、[模型补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-model-r6.patch)、[完整库检查](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r11-final.log)、[数组检查](../../.worktree/seg-fix-20261112/seg-evidence/r11-memory-all-final.log)、[终值检查](../../.worktree/seg-fix-20261112/seg-evidence/r11-events-final.log)、[真实IR静态检查](../../.worktree/seg-fix-20261112/seg-evidence/r11-real-ir-effects.log)、[release](../../.worktree/seg-fix-20261112/seg-evidence/release-r11-final.log)、[等待器身份](../../.worktree/seg-fix-20261112/seg-evidence/waiting-r11-launch.json)。源码source-r11、二进制与旧候选均独立冻结。整体结果由上述R11失败修订，不以组件验证签收。

## R8／R9准备记录（历史阶段，当前队列见上）

R8恢复调用入口真实外部效应摘要拒绝，保留R7算术和R6打印分类，库911通过／8忽略、附带及文档测试通过、feature一致的release成功。VSRETYPE刚在preston启动，保持该次完整运行；其余尚未执行。R8的load等待已在未派发时取消，store热队列只保留在途VSRETYPE，其余未派发项由R9接替。不能把未执行的R8条目算作clause失败。

等待期间确认新通用问题：`region_merge.rs`的三处读取条件并集会将同一前缀G合成G∨G。连续12轮继承相同前缀会保留4096份子树；独立回归在旧实现失败。R9对结构相同的读取条件保持原式，不同条件仍保留Or，不读路径假设、不改变执行次数。保持R8的静态真实副作用边界，未重新放开R7的宽泛延后。

R9库912通过／0失败／8忽略，附带与文档测试通过；fmt、release及补丁forward apply --check通过。版本启用与R7一致的smt-thread-interrupt，链接同一atomic Z3 5.4，复用R6严格IR。最初环境误连系统4.13和未启用feature的日志保留，均未派发，不列为有效版本通过；修正后的日志以final为准。

[最终候选补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r9.patch)、[R9库检查](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r9-final.log)、[R9编译](../../.worktree/seg-fix-20261112/seg-evidence/release-r9-final.log)、[R8在途批次](../../.worktree/seg-fix-20261112/seg-evidence/remote-r8-store-available-1/)、[R9等待器](../../.worktree/seg-fix-20261112/seg-evidence/waiting-r9-launch.json)。R8二进制、补丁及自有源码source-r8单独冻结；R9的资源与完整2h收益尚待实际结果。

## R7实际运行（2026-11-13补记）

| clause | T16节点／秒 | T4节点／秒 | 结果 |
| --- | --- | --- | --- |
| VLSEGTYPE | 4090／174.443 | 未测 | RSS32GiB终止 |
| VLSEGFFTYPE | 4090／174.326 | 未测 | RSS32GiB终止 |
| VLSSEGTYPE | 4090／164.881 | 未测 | RSS32GiB终止 |
| VLRETYPE | 4090／189.961 | 未测 | RSS32GiB终止 |
| VLXSEGTYPE | preston／76.646 | preston／96.972 | 两次均RSS32GiB终止 |
| VSXSEGTYPE | preston／102.087 | preston／96.311 | 两次均RSS32GiB终止 |
| VSSEGTYPE | preston／25.844 | preston／25.893 | 两次均RSS32GiB终止 |
| VSRETYPE | preston／27.049 | preston／26.653 | 两次均RSS32GiB终止 |
| VSSSEGTYPE | preston／25.844 | preston／25.946 | 两次均RSS32GiB终止 |

上述各项均error_count=0、没有完整summary，属于资源终止，不能记为2h超时或PASS。scheduler整批exit0表示已处理各项终止，不代表目标完成。T4仅降低并发线程数，输入、路径及执行次数保持不限，未跨节点重复相同实验。MRET／R7分别以T16在2.864秒、T4在2.662秒完整2条，旧四份输入全部接纳且后态一致。

[四项load结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-load-available-1/results.jsonl)、[五项store／indexed结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store-available-1/results.jsonl)、[T4结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store-t4-available-1/results.jsonl)。T4热队列已关闭，controller完整退出。

R7延后被调函数StateEffect拒绝虽通过语义回归，但这组实际资源结果不支持采用。R8恢复调用入口的真实副作用摘要拒绝，仍保留R6打印空操作分类及R7跨位宽幂识别；需另行运行验证，暂不把内存问题归因量化为单一源码改动。

## 已确认结果

| clause／版本 | 节点／线程 | 结果 | 耗时 | 错误／资源问题 |
| --- | --- | --- | ---: | --- |
| VSSSEGTYPE／R2 | public-4090server／T16 | 外部2h超时，未生成完整summary | 7201.208秒（含监督开销） | error_count=0，problem为空；不能据此补记完整路径统计 |
| VLXSEGTYPE／R1（已撤回） | public-4090server／T32 | 可用内存20GiB保护终止 | 170.269秒 | 资源问题；不是2h超时，也未确认内存上涨的独立归因 |
| MRET／R2 | preston／T16 | 完整finished／2条 | 2.512秒 | 错误、超时、未完成均0；旧4份输入全部接纳且后态一致（类型修正后） |

R2四个已跑目标均已完整跑满2h未结束：VSSSEGTYPE7201.208、VLXSEGTYPE7200.364、VSXSEGTYPE7200.473、VLSEGTYPE7201.067秒，均error_count0、problem空；未获得完整summary。4090释放后，尚未提交的四个load目标及MRET旧行为检查从preston队列移至4090；转移前核对requests，未在原节点启动。VSXSEGTYPE、VSSEGTYPE、VSRETYPE仍由preston接续。每个目标同次实验只启动一次。

旧MRET输入第一次从展示JSON转换时丢失CSR结构包装，触发检查器panic，R4后续load未启动。该输入已作无效夹具保留；改用既有`legacy_samples.value`和typed模板恢复类型，未改变原前后态数值。R5检查完整完成，四份旧输入全部接纳且后态一致，生成仍为2条。

## R7准备（历史，实际结果见上）

R6静态检查又确认：PMA／HTIF打印拒绝消失后，读函数的保守调用图仍包含真实写原语。R7允许先进入被调函数，仍在实际原语执行前拒绝外部效应。不能回滚的宿主Atomic计数回调测试验证：未到达时可以合并，到达时推演不调用回调，普通执行只调用一次。RAM写和设备未放行。另补入截取低位／零扩展后的二次幂识别，避免类型转换让对齐余数退回宽除法；不凭路径假设放行符号扩展。

R7最终库911通过／0失败／8忽略、附带及文档测试通过，release已完成；不能回滚的回调测试与跨位宽幂识别／负数保护均通过。两批只提交了请求，未进入isarch执行：预检报告两个节点均被其他controller占用，180秒宽限后退出125；当前job均CANCELLED且node为空。不是clause执行错误或2h超时。

已核实占用来自其他浮点／原语批次。只读owner-session文件事件等待器已建立，观察到释放后再通过原生scheduler提交；不占锁、不修改其他队列、不轮询长任务。待执行目标固定为4090四个load、preston五个indexed／store及旧MRET检查，各项只在所属节点运行一次。当前九目标仍无PASS。

[等待器身份](../../.worktree/seg-fix-20261112/seg-evidence/waiting-launch.json)、[load预检](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-load/preflight.json)、[store预检](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store/preflight.json)。R2在途均已给满2h结束。R6未实际派发，只保留组件测试及严格IR。

## R6组件验证（历史）

R2的VLXSEGTYPE也已满7200.364秒外限未完成，error_count0、problem为空。末次快照49443次尝试／46414次合并／3003次拒绝；2546次state_effect全部指向htif_store中的打印，另384次get_sew_bytes匹配的状态不兼容。PMA原拒绝已消除，仍不能据此签收整条。

R6按实际原语实现，把仅返回Unit、没有输出或状态／事件访问的打印和同实现睡眠空操作归Pure。保留函数地址碰撞时的保守最大分类，不按模型函数名匹配。真实设备、RAM写、屏障、标签写继续拒绝。不再保留R2的加载期常量传播；模型改为等价的`2 ^ (get_sew_pow() - 3)`，保留原检查并去掉纯数据match。旧在途版本保持冻结，未派发项等待R6。

R6库908／0失败／7忽略及附带／文档测试通过；空操作的返回值、无trace变化、API及函数地址分类在debug和release下均通过。最初单测初始化和保留旧mtime引起的无效／陈旧产物失败已保留，不列为通过；强制重编后的针对性检查通过。严格IR生成553.576秒，独立verified release已完成。尚未取得R6整项结果。

[新版补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r6.patch)、[新版模型补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-model-r6.patch)、[release原语检查](../../.worktree/seg-fix-20261112/seg-evidence/noops-release-r6.log)。

## R2候选（历史，适用上述已跑版本）

- Isla在加载IR时传播无副作用常量返回函数的布尔结果，只折叠已经证明的跳转，保留原始PC。分析在未知调用／原语后清空旧事实，在交汇处取一致事实。真实IR验证PMA的关闭打印不再形成拒绝，可达打印仍拒绝。不按模型函数名匹配，也未放行真实设备操作或内存写入。
- 通用有符号除法优化适用于除数为零或单置位的位模式，改用绝对值、二分求对数与移位，保留MIN、符号和除零语义。不依赖路径前提。小位宽1／4／7／8全域原生等价及128位关键边界通过；耗时的128位全域符号证明已停止，未记通过。
- 模型只将get_sew_bytes的“幂再除8”等价改为1／2／4／8，仍执行get_sew_pow的保留编码检查。完整合法域3..6核对相等。round2冻结源码原有8份未提交IEEE接线全部继承；严格新IR生成568.663秒。
- R1广泛延后外部效应拒绝的改动已撤回。当前保留静态外部效应边界。

## 验证与来源

R2库909通过、0失败、8忽略，附带测试及文档测试通过；真实IR检查1通过；独立release成功。增量自审未发现致命语义问题，三份独立补丁均通过`git apply --check`。没有主张整条性能改善已经验证。

实验根目录为`.worktree/seg-fix-20261112/`，Isla基于31a36d2f加集成round9未提交状态，继承补丁单独保存。模型位于`.worktree/seg-model-20261112/`，基于cbb4766f加round2完整冻结源码及本次一处改写。未提交、推送、修改gitlink或合入生产。

- [本次Isla补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r2.patch)、[模型补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-model.patch)、[自审](../../.worktree/seg-fix-20261112/agents/seg_fix_20261112/review.md)。
- [库测试](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r2.log)、[真实IR检查](../../.worktree/seg-fix-20261112/seg-evidence/real-ir-effects-r2.log)、[严格IR来源](../../.worktree/seg-fix-20261112/seg-evidence/ir-r1/generation.json)。
- [4090的VSSSEG结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r2/results.jsonl)、[preston队列](../../.worktree/seg-fix-20261112/seg-evidence/queue-r3.json)、[4090新队列](../../.worktree/seg-fix-20261112/seg-evidence/queue-r5.json)、[MRET旧输入语义报告](../../.worktree/seg-fix-20261112/seg-evidence/MRET-old-four-fixed-report.json)。

## 运行边界与调度环境修复

全部真实目标仅在远端执行，本机只编译／库测试／静态IR检查。使用原生`run_remote.py --watch-queue`，R2及后续T16，default／path-merging，内外120m，不限执行次数，不使用workaround、ordered_symbolic_retries、PPN绕过或固定x1。

独立副本修复scheduler热重载在WAITING阶段把driver环境覆盖为空的问题：保留ISLA_STATS及回溯环境，同时允许队列删除旧样本导出设置。7项针对性测试通过；18项相关测试17通过，1项既有资源配置测试失败，未扩大修复。真实preston进程已核实ISLA_STATS=1及atomic Z3映射。根scheduler保持原样。

已在途的VSSSEGTYPE缺少统计环境，保持原次完整运行，通过热重载仅关闭日志停写误杀；RSS32GiB／可用20GiB／OOM保护及2h外限保持。其余未启动项转入修正环境后的批次。长任务用inotify等待结束事件，不轮询。

[scheduler修复补丁](../../.worktree/seg-fix-20261112/seg-evidence/scheduler-statistics-environment.patch)、[运行环境核验](../../.worktree/seg-fix-20261112/seg-evidence/runtime-verification-r3.json)、[原诊断与历史适用范围](seg-diagnosis-report.md)。
