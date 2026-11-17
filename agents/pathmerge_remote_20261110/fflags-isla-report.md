# 汇合点通用条件延迟合并实验

> **当前结论（2026-11-14，R10）：714/714旧输入全过，五目标尚未验收，不并入。** 六项回归均完整finished、无错误/超时/未完成/遗漏，全部旧样本接纳且后态一致。五目标遵照最新规则交现有daemon；实际仅RFWVVTYPE在4090启动，最后观测约695秒、RSS至少40.9GiB、未见执行SMT错误，随后SSH banner超时，结束状态UNKNOWN。另四目标确认未启动。daemon按基础设施策略自行结束本轮，不是本线调用stop；4090旧进程是否已退出尚不能确认，不能重放。详细数据与原始证据见文末“R10手工714”及“R10首目标失联收尾”。

最新接续入口：[RESUME-current.md](../../.worktree/isla-fflagscond-20261112/RESUME-current.md)。历史共享队列记录如下，不能当作当前进行状态。

> **历史：2026-11-14 R7共享队列阶段**：主协调已建立67项共用队列，其中11项为相同冻结R7/原IR的714回归与五目标。已在实际执行0项时受控结束本线重复等待入口b，接续共享结果，避免重复。另18项目前使用“原语＋整数向量”当前基线复测，不能冒签为R7结果；本线跟踪后再决定R7/合并版附测。当前基线权威为integer-vector-baseline.json、源码isla-int-vector-integrated-r84，已在独立副本重新三方准备16文件，零文本冲突，兼容补充独审无致命问题；真实基线/CURRENT未改。当前首项VCPOP完整34路径/34条、34旧样本全部通过；其余回归与五目标仍待完成。

源码与待续验入口见[最新状态](../../.worktree/isla-fflagscond-20261112/round7/resume.md)；资源等待不算clause实际耗时。

**初版历史结论（不适用于接续R3）：候选不能并入，既未达到性能目标，也存在未关闭的 P1。** 五目标0/5完整完成：四条仍在 `fdext_regs.sail:523` 报60秒SMT错误，VFUNARY0触7200秒外限。另有VCPOP_V候选触32GiB保护。新增隔离TDD证明：不可满足前缀经过纯菱形后，候选会执行汇合点之后的不可达Poison；旧模式在Jump处返回Dead。此前区域内Poison修复及有限独审未覆盖该后继边界，不能据此签收整体语义保持。

所有计划运行已收齐：16项有效实验，另保留1次统计环境问题导致的基础设施终止。候选有656份旧样本完整接纳且后态一致，但这些有限样本没有覆盖新反例。集成树、冻结运行目录、模型、共享Z3和正式二进制均未修改；集成仍保持R9。本轮到此停止采用该候选，不把未实施的修法写为PASS。

候选与原始证据：[isla-fflagscond-20261112](../../.worktree/isla-fflagscond-20261112/)。生产源码在 `isla/`，冻结二进制在 `bin/isarch-fflagscond`；新反例仅加入其 `repro-postjoin-poison/isla/` 隔离测试副本，未改冻结生产源码或二进制。使用R9原IR `pathmerge-ir-20261110-round2/rv64d.ir`，没有使用fpexc IR或R8 General候选。

## 1. 原查询何时发生、结果用于什么

以下原流程行号指本轮只读的R9集成基线。

| 层次 | 文件行 | 查询与用途 |
| --- | --- | --- |
| 比较原语 | `isla-lib/src/primop.rs:136`、`:1019`、`:1033` | eq_bits/neq_bits调用try_concretize_bool_exp。先查P且非C，UNSAT时具体化为true；否则再查P且C，UNSAT时具体化为false。尚不能证明恒定时保留符号值；真实超时报错。它发生在进入if/Jump之前。 |
| Jump | `isla-lib/src/executor.rs:2037`、`:2133` | 先求条件值，再分别查真/假臂可行性，用于剪枝、单臂继续、fork或尝试区域合并。原流程通常在两臂均可行后才try_region。 |
| 推演 | `isla-lib/src/executor/region_merge.rs:127`、`:320`、`:542`、`:625` | feasible处理三值结果；两臂带完整守卫推演，到汇合点时再查SAT，只有UNSAT才能删死臂。错误或Unknown不能当成不可达。 |
| 最终收集 | `src/isarch/exec.rs:1899`、`:1932` | 正常返回值有最终SAT/模型检查，但Poison会在该检查之前被报告为unfinished/sail-poison。因此不能把所有错误后继都交给最终SAT过滤。 |

R9已有部分完整前提的普通快照查询（`smt.rs:2953`、`smt/query.rs`）。错误枚举名CheckSatAssuming不单独证明底层实际用了非空assumptions。本轮研究省略哪些查询，不再更换后端或提高预算。只改Jump仍可能在前面的比较原语处超时；只省入口检查也可能把热点移到臂收尾。

## 2. 实现及其限定正确性

实验开关为 `[execution_limits] lazy_region_conditions=true`，默认false；不自动启用path-merging。使用既有CFG、效应分析、事务、M2寄存器足迹与共享8192步推演预算，只有Adaptive无环候选可启用。回边、递归callee、Force、采样后状态、回放、内存和不透明效应均拒绝。超推演预算只拒绝合并，不截断普通执行。

候选在准入范围内延迟比较恒定性证明，提前尝试区域合并，省去两臂入口和收尾SAT，保留C/非C守卫以及完整ITE。`accrue_fflags` 与条件性的dirty更新没有改为无条件更新。

设进入条件为P，两臂安全变换为T/F，则 `P && v'=ite(C,T(v),F(v))` 与两臂守卫关系的并等价。**这只证明状态关系，不能证明让不可达执行继续触发错误也无害。** 后者正是本轮新增P1。

| 变体 | 本轮结论 |
| --- | --- |
| 只延迟比较原语 | Jump及臂收尾仍会查询，不能覆盖共同热点。 |
| Jump先合并，仍查两臂SAT | 仍可能重复求解巨大flags条件。 |
| 安全区域全部免查，仅靠最终collector | 当前原型；区域内部已有保护，但汇合后的后继缺少可行性边界，不能采用。 |
| 离开安全范围前延迟检查完整P | 推荐下一变体；尚未实现或测量，不能承诺五目标完成。 |

区域内部使用封闭的通用原语/操作数安全门，Pure不等于总函数；未列出的部分运算在调用前拒绝，Exp::Op同样检查。assume、乐观/悲观assert仅具体true允许继续，其他情况整体回滚。Poison在值写入和臂提交前递归排除；三类操作数重试在进入模型枚举前拒绝。不捕获或吞掉内部panic。这些已关闭先前两P1和一P2，但不足以保护安全区外后继。

judge和样本导出仍使用完整前提及同一最终模型；路径分组、fork和生成数可以改变，不能以数量相同替代语义检查，也不能以656份样本通过代替新反例。

## 3. 新P1：汇合后的不可达Poison

隔离测试使用显式字符串返回帧、Unit/Bool临时槽，结构等价于：

```text
assume(false)
x = if symbolic_condition then true else false
return undefined_string(())     // 位于汇合点之后
```

旧模式在Jump处发现两臂均不可行，返回Dead；lazy模式能合并两臂，退出安全推演后执行undefined_string，返回Finished(Poison)。生产collector会在最终SAT之前报错。

实际证据：[类型化反例日志](../../.worktree/isla-fflagscond-20261112/repro-postjoin-poison/red-typed-return.log)、[隔离测试](../../.worktree/isla-fflagscond-20261112/repro-postjoin-poison/isla/isla-lib/src/executor/tests/region_lazy_condition_tests.rs)。新增单测已编译并运行，0通过、1失败；同一测试先跑lazy=false并通过Dead断言，再在lazy=true观察到Poison而失败。该测试没有先用辅助函数过滤最终SAT。最初helper默认Unit返回的版本另保留 `red.log`，改用显式String返回后仍复现，排除了这个类型证据限制。

冻结源码在 `region_merge.rs:812` 省去臂SAT，`:973` 起恢复父上下文、`:991` 写回合并帧；`executor.rs:2172` 随即继续普通执行，期间没有完整前缀SAT。区域内检查看不到共同后继的Poison。

[gpt-6.1-sol high补充独审](../../.worktree/isla-fflagscond-20261112/review-v2-postjoin.md)确认P1，并明确此前有限审查遗漏此情形。后继部分原语在collector之前panic也是源码推导风险；本轮只实际运行了Poison反例，不把除零后继写为已复现。

## 4. 五目标数据

R9原IR、原生default、path-merging、T32、默认单次SMT60秒、7200秒外限；使用私有已验收atomic库，不改共享安装。五条均无完整summary及完整用例/路径总数；“未完成”不等于生成0条。

| Clause | 历史R9对照 | 候选秒 | 峰值RSS GiB | 候选结果 |
| --- | --- | ---: | ---: | --- |
| VFUNARY1 | R78本机288.065秒后523处SMT错误 | 576.682 | 11.637 | 523:2–527:3 SMT错误 |
| RFWVVTYPE | R77本机91.520秒后523处SMT错误 | 730.420 | 9.740 | 523范围及523:6–23 SMT错误 |
| FVVTYPE | 缺完整同配置R9对照 | 337.830 | 10.176 | 523:6–23 SMT错误 |
| FWVVTYPE | 缺完整同配置R9对照 | 237.170 | 7.237 | 523:6–23 SMT错误 |
| VFUNARY0 | R77取消，无完整R9对照 | 7201.735 | 28.701 | 7200秒外限退出124，无记录SMT错误 |

前两条为新远端规则前已启动的本机任务，接续收尾且未重复；后三条在preston。新规则后所有新isarch运行仅在4090/preston。远端峰值为监督器子进程ru_maxrss，本机为GNU time。各项命令、三类最后快照和退出证据保存在 `runs/<id>/`；完整远端日志、dump和缓存留在结果记录的节点目录。

本机原始return_code为15，远端SMT错误通常由监督器取消得到143；分类依据真实SMT错误，不混为纯人工取消或外限。最后fork/merge快照仅表示已执行前缀，不冒充完整路径数，也不按嵌套错误日志条数计算唯一查询。

历史基线见 `evidence/r9-historical-targets.json`。R75的FVV/FW/VF0虽有1145秒外限历史，但受测二进制早于R9，不能冒充同版本7200秒对照。节点、负载及退出工作量不同，不计算提速倍数。

## 5. 回归与旧样本

另补三条R9同配置浮点基线，防止把更早版本的登记数冒充R9实测；候选已完成项没有重跑。

| Clause | 本轮R9基线 | 候选 | 候选旧样本检查 |
| --- | --- | --- | --- |
| F_BIN_RM_TYPE_S | preston，46.565秒，24条；24旧样本通过 | 4090，289.285秒，523行SMT错误 | 未完成，24份未验证 |
| F_UN_RM_FF_TYPE_D | 4090，184.336秒，18条 | 4090，167.659秒，523行SMT错误 | 未提供旧typed样本；生成未完成 |
| FLI_S | 4090，11.043秒，16条；8旧样本通过 | 4090，83.110秒，32条，RSS3.535GiB | 8/8接纳，后态一致 |
| VMTYPE | 4090，312.627秒，645条，导出645样本 | preston，820.204秒，1600条，RSS9.509GiB | 645/645接纳，后态一致 |
| VCPOP_V | preston，532.785秒，34条，导出34样本 | preston，439.102秒，RSS32.339GiB触保护 | 未完成，34份未验证 |
| VSETVLI | 历史登记3条，未补同配置R9生成基线 | preston，23.620秒，13条，RSS1.946GiB | 3/3接纳，后态一致 |

候选完整检查656份（645+8+3），未接纳列表和后态不一致列表均为空。计划714份中余下58份（F_BIN24、VCPOP34）因候选未完成，没有check-samples结论，不写成拒绝或PASS。F_UN另无旧typed输入。R9基线的样本通过只证明基线，不能替代候选检查。

候选VMTYPE含645份检查工作，R9生成基线不含该检查；节点/负载也不同，所以耗时列不是严格的纯生成性能对照。FLI和VMTYPE的生成分组确实变化，完整样本验证与分组数量分别记录。已完成输出不代表对所有输入的语义证明，新P1仍然成立。

## 6. 为什么仍未解决523热点

**准入覆盖不足。** RFW完整log两次记录 `accrue_fflags` / branch_pc=19的 `eligible=false`，资格分析墙钟分别58.991733、59.583581秒，证实这些调用没有进入免查询模式。计时可能包含锁/缓存等待，缺CPU采样，不能把它全部归为分析计算，更不能计入SMT时间。处理记录见 `evidence/lazy-analysis-observed.json`。

原IR调用链为accrue_fflags→dirty_fd_context_if_present→hartSupports；hartSupports完整函数体有自调用。候选 `region_merge.rs:419` 起扫描整个callee，并拒绝递归，不按本次具体参数仅扫描实际可达分支；因此具体Ext_F可直接返回也可能被静态门挡住。原IR行号见 `evidence/fflags-static-call-chain.json`。没有逐门拒绝日志，不能把每次false唯一归因于这一项；VF没有该函数的慢分析条目也不证明其准入成功，因为日志只记录≥100ms的分析。

**拒绝后没有恢复所有R9合并机会。** `executor.rs:2155` 先尝试lazy推演，Rejected后恢复可行性检查；`:2201` 的 `!attempted_lazy` 却阻止该Jump再尝试原R9普通区域合并，随后直接按普通分叉继续。它可能增加fork、公式组织及生成分组，是性能限制，不是已证明的状态值错误。不能仅据这段源码断言FLI翻倍或FP超时的唯一原因；简单删除该门还可能重复同一次失败lazy推演。

因此本轮否定的是当前候选，不能推出“完整守卫ITE必然无效”；更不能把没有进入目标安全区域的运行当作该思路已成功覆盖523的证明。

## 7. TDD、测试及独审范围

| 验证 | 结果与证据 |
| --- | --- |
| 原始TDD | `logs/tdd-red-confirmed.log` 真实4项失败；后续green及10项限定测试通过，含恒定条件、嵌套dirty、调用、断言、Poison、最终UNSAT过滤及回边门。查询计数独立于可回滚的路径统计。 |
| 原区域内安全修复 | `logs/review-red.log` 真实复现不可行部分原语与Poison问题；修复后green。没有验证区域后继，所以未关闭新P1。 |
| v2格式及库 | fmt通过；`logs/library-v2-final.log` 为916通过、0失败、7忽略。生产源码之后保持冻结。 |
| 顶层 | `logs/top-lib-resumed.log` 为234通过，仅原缺IR七项失败；会话中断的旧日志不是最终结果。 |
| 新隔离反例 | `repro-postjoin-poison/red-typed-return.log`：1项失败，显式String返回，实际观察lazy=true的后继Poison。未修复，未写green。 |
| 独审 | `review.md` 闭合先前两P1和P2；`review-v2-analysis.md` 限定核对晚期缓存/Exit调整。`review-v2-postjoin.md` 新确认P1，取代将前两份“未发现阻断”扩大为整体安全的解释。评审者未亲跑clause。 |

原916项旧套通过不覆盖新红例，整体正确性验收不通过。新反例只在隔离副本测试，不把原生产库的旧PASS改署为修复后PASS。

## 8. 运行接续、基础设施与收尾

首个r9-VCPOP_V导出attempt的请求层有ISLA_STATS=1，但队列环境重载后manifest及远端真实进程只剩ISLA_EXPORT_SAMPLES。它1808.172秒被日志30分钟保护终止，errors为空；不是SMT超时或7200秒外限。实际环境证据在 `evidence/r9-vcpop-stats-environment.json`。

只在私有 `remote-supervisor/solve_process.py` 为之后任务补回ISLA_STATS=1，保留导出环境；Python假子进程red/green证明这项观测修复，未在本机启动isarch。没有修改根scheduler、保护阈值、求解判定或二进制。已完成r9-VMTYPE仍有效，没有因缺统计重跑。旧VCPOP确认退出后以r9-VCPOP_V-stats新attempt接续，完整完成；旧失败记录保留。

队列依4090优先100、忙则preston；owner均忙时等待，不抢锁、不转本机。所有新任务T32、启动可用内存≥40GiB、运行底线20GiB，并保留32GiB任务RSS保护。VCPOP候选的资源终止单列，不冒充SMT或语义错误；所有未完成项均未签PASS。

v1另有约940秒人为中止的启动诊断，仅留 `runs-v1/`，不计完整验收。perf/ptrace权限不足，未拿到用户栈，不能声称精确定位到CFG；v2复用了R9区域分析缓存后重新冻结测量。

最终处理数据：[final-metrics.json](../../.worktree/isla-fflagscond-20261112/evidence/final-metrics.json)。每项raw result保持原样。17次attempt已收齐，调度器active/pending均为空；terra按约5分钟只读复核并追加monitor.log，最终审计后写结束标记，已确认监控自行退出。未触碰主队列STOP、progress或driver。

## 9. 初版提出的下一变体条件（历史；实现见后续R2/R3）

1. **安全区出口检查完整前缀。** 在恢复任何未经保护的普通后继之前查询合并后的完整P；SAT才继续，UNSAT返回Dead，Unknown/超时保持原错误语义。无需分别证明C/非C，但不能仅在collector后补查。嵌套lazy返回非lazy父区也需要此边界，错误回滚必须保持帧与solver配对。
2. **lazy拒绝后恢复普通R9合并。** 显式禁用lazy再走原推演，而非重复失败lazy或直接丢掉合并机会；补针对该路径的TDD。
3. **先证实覆盖523，再跑整项。** 增加资格拒绝原因/命中记录，评估按具体参数选择可达callee片段，保留运行时总函数门、完整回滚和既有预算；不写模型或函数特例。分析墙钟还需区分计算与锁等待。

这些条件不是已验证修法，也不保证完整P查询足够便宜。当前未实现新变体、未做其green或性能验证；不能提高预算、降低正确性检查或无条件dirty来使其通过。集成树保持R9，不建议切换本候选。


## 接续第二轮 R2（2026-11-13）

P1的显式String后继Poison红例已转绿。补完整前缀SAT、恢复失败lazy后的普通R9推演、callee改沿实际路径准入；13定向及919库测试通过，顶层仅原缺IR七项失败，fmt/release和有限致命审查通过（round2/review.md）。没有提高SMT预算。

714样本阶段实际先完成F_BIN_RM_TYPE_S：315.909秒、44条、24旧样本全部接纳且后态一致。F_UN_RM_FF_TYPE_D随后141.759秒，在fdext_regs.sail523:2–527:3报60秒CheckSatAssuming错误；样本阶段停止，余下690份未验证，五目标未启动。第一轮派发因全部owner占用而无执行节点/远端manifest，仅分配逻辑attempt ID，单列基础设施事件；remote02才是实际运行，同一版本没有跨节点重复。

真实ARM快照记录accrue_fflags被dirty_fd_context_if_present的pc18以StateEffect拒绝30次，位置unknown。R9原IR该函数长15条，assert在pc7；solve-state在isarch_main.rs:591调用assertions_to_jumps，追加15号检查、16号失败出口、17号写Unit、18号Goto(8)。它是无环的断言续接，原lazy_instruction按target<=pc将它误判为回边，拒绝后仍恢复昂贵的flags分支查询。

下一版本只去除这个按编号判断的误拒；真正region.has_back_edge检查和共享推演预算保持。用生产assertions_to_jumps转换构造TDD，不含任何模型函数名特例。


## 接续第三轮 R3（2026-11-13，已收尾）

断言续接误拒已用生产assertions_to_jumps转换TDD复现：修前4查询（退回两臂检查）而非预期1，修后保留完整前缀SAT且不再误拒。仅删除按字节码编号判循环的一行，根region.has_back_edge检查及callee共享预算保持。库920通过/0失败/7忽略，顶层失败集合仍恰为原缺IR七项，fmt/release通过；round3/review.md只审此次致命风险，未发现阻断。二进制为round3/bin/isarch-fflagscond-r3。

remote01在同一4090节点按事件驱动执行714样本阶段，全部通过才追加五目标；数据未收齐前不签整项PASS。旧R2同一IR下的失败记录不重签为R3结果。

R3已收完成事件：F_BIN_RM_TYPE_S 314.638秒／44条，24旧样本全通过；F_UN_RM_FF_TYPE_D 433.107秒／34条且无错误（R2曾在523处失败）；FLI_S 85.109秒／31条，8旧样本全通过。其余回归与目标仍在同一冻结版本、同一4090队列中等待，不重复派发。

R3的P1出口位于`round3/isla/isla-lib/src/executor.rs:2177`：在事务提交且帧与solver已配对后检查完整前缀P，SAT才继续普通后继；UNSAT返回Dead，Unknown/Error保持原错误传播。返回lazy父区时仍受父区安全门保护，离开最外安全范围再检查。动态callee逐条准入见`executor/region_merge.rs:258`，真正CFG回边门见`:365`，断言编号续接修正见`:403`；不以删除后者替代回边分析。


## 接续第四轮 R4（2026-11-13，进行中）

R3的F_UN完整finished不代表523处已成功使用lazy：其最终快照仍有30次accrue_fflags准入拒绝，目标已从dirty_fd_context_if_present pc18移至csr_name_map_backwards pc7。R9 IR该指令为eq_string；通用封闭原语集合漏列这一全函数。另有1次smt_error是合并推演拒绝，普通执行最终完成，不能将其写成执行SMT错误或声称所有推演查询都已消失。F_BIN同类拒绝仍40次；R2/R3的完整/部分工作量不同，不用合并总数差异算加速。处理数据见round3/completed-merge-comparison.json。

R4独立副本仅新增eq_string(Val::String,Val::String)准入，保留符号值、Poison及错误类型拒绝。新TDD先真实失败（4查询而预期1），再修复；涵盖空串、不同字符串、Unicode及反向错误操作数。库通过、有限gpt-6.1-sol high独审未发现致命问题；顶层/release与远端仍待结果。R3冻结源码、二进制和正在运行的队列未改，不将旧结果重签为R4。

R4本地最终：fmt/release退出0，库922通过/0失败/7忽略，顶层恰原缺IR七失败，独审见round4/review.md。仅本轮两个文件相对R3的差异为round4/delta.patch；累计差异另存source.patch，不能混署。

R3停止前已证实目标入口仍被通用字符串准入缺失挡住，为避免继续验证已知覆盖不足版本，主动停止自有剩余队列。VMTYPE在3205.868秒取消，峰值9.362GiB，errors为空、无完整summary/样本检查；不是7200秒超时或性能PASS。VCPOP/VSET及五目标未启动。原驱动、scheduler及只读事件订阅均退出，预约0；final-status的return_code=0只表示调度收尾，all_finished=false。完成三项RSS分别6.877/5.518/3.428GiB。数据见round3/remote01/metrics.json及intentional-stop.json。

R4 remote01固定同一4090，R9原IR及原配置，T32/default/单次60秒/外限7200秒；先714份旧样本，全部语义检查通过后原生热队列自动追加五目标。没有同版本跨节点重复、未覆盖R3二进制。当前等待完成事件，不作进度轮询。

R4已收三项完成事件：F_BIN_RM_TYPE_S 216.590秒／44条／24旧样本通过；F_UN_RM_FF_TYPE_D 207.526秒／33条；FLI_S 87.218秒／31条／8旧样本通过。三项错误、执行/SMT超时、未完成、遗漏与pending均0。R4目前32/714旧样本通过，其余682份及五目标待验，不签整体PASS。

F_BIN/F_UN的最后ARM快照位置数与top列表长度分别22/22、20/20，完整列出的快照中均无accrue_fflags拒绝；F_BIN state_effect从R3快照414降至374，F_UN从175降至145，移除了此前40/30次字符串准入误拒。F_UN也未再记录R3那1次合并smt_error。它们是该执行前缀/最后快照的定位证据，不冒称五目标已完成、所有同类函数均命中或稳定提速倍数。节点与负载、生成工作量不同；F_UN生成34→33单列，未提供其旧typed样本。处理数据见round4/completed-prefix-evidence.json。


## R5备选准备（未采用、未实测）

已完成数据中另见通用成本：R4 F_BIN总216.590秒，其中路径缓存fast_facts 125.071秒（分析124.216、Z3重放0.827），不能全归为SMT。R3取消的VM尾部仍在编码匹配函数进行每次3–4秒的lazy资格分析，尚未出现cache阶段；不能把其3205秒全归为缓存或SMT。源码defer_current_condition在已具体条件上也调用候选CFG分析。

R5独立备选仅对已有局部/let值与字面量可证明具体的条件省去无用资格分析；未知/未初始化/Poison保留原流程，已有lazy区域保护不变，具体性不缓存为静态资格。测试证明同一pc从具体变符号仍会准入。真实red转green，923库通过/7忽略、顶层仍原缺IR七、fmt/release和有限独审通过。新增测试曾发生CFG缓存混用与SMT初始化遗漏，已隔离/显式初始化后重验通过，失败日志保留；没有改生产缓存或吞panic。

R5没有任何isarch实验，不能宣称提速或五目标通过。R4仍是唯一当前远端版本；备选源码/binary只保存在round5，不覆盖R4、集成或旧二进制。根据R4真实结果决定是否需要启用，不能混用两版PASS。


## R5实际接续（2026-11-13，进行中）

为避免继续把资源花在已由源码/TDD定位的具体条件无用分析上，R4剩余验证主动停止：VMTYPE2433.969秒取消、RSS9.110GiB、无完整summary/样本；不是2h超时，不声称其最终一定失败。R4三项完成数据及32旧样本结果保留，另外682样本与五目标没有结论。R4驱动/scheduler已退出、预约0；取消理由和metrics.json保留。

R5本地全部验证完成后，改为本轮唯一冻结验收版本。两轮新增测试自身的初始化/CFG隔离问题已同轮修正，923库通过/7忽略，顶层失败集合恰原缺IR七，fmt/release及有限独审通过。R5已向同一4090提交，等待owner释放后以相同R9 IR和原配置跑714样本及五目标。T32/default/SMT默认60秒/外限7200秒；不混署R4结果，不再因小性能点提前换版本，实际完成/真错误/时间上限决定后续。


R5资源接续：4090持续被其他活跃owner占用，一次性检查其续租年龄5.6秒/宽限240秒，未清锁或干预。为遵守4090忙则preston且不轮询，增加只读preston锁释放通知；收到可用53.43GiB的释放事件后，精确终止自有4090 admission helper并确认driver已退出且无queue/process/scheduler/实际isarch，再以remote02选择preston。只读通知已退出，4090从未实际执行R5，不计程序失败/超时或跨节点重复。preston当前尚未报告准入通过，实际714样本/五目标仍待运行；资源等待不能冒称源码性能失败。当前唯一exec73069，数据目录round5/remote02。


## R5当前源码与正确性边界

以下均指冻结的`round5/isla`，不是历史R9行号。

- `isla-lib/src/primop.rs:138`在安全范围内把比较保留为完整符号表达式，省去恒定性证明；未删除表达式或改变其布尔值。Jump在`executor.rs:2158`先尝试带完整守卫的两臂推演，成功时以ITE合并。闭集总函数/操作数门位于`primop/lazy_conditions.rs`，真实callee逐步准入位于`executor/region_merge.rs:255`。
- `executor.rs:2177`在离开最外安全范围后、执行任何普通后继前检查完整前缀P。UNSAT返回Dead，Unknown/Error传播；仍在lazy父区时继续受父区保护，到其出口再查。它关闭了初版依赖最终collector而误报后继Poison的P1，绝非把异常吞掉。具体字符串比较仅在`primop/lazy_conditions.rs:55`按两个Val::String准入，没有模型名/调用点特例。
- R5的`executor/region_merge.rs:453`只读取已有值判断是否具体，`:466`只在非lazy父区、开关启用且指令确实会生成分支条件时省去无用资格分析。未初始化、Undefined、Poison与未知表达式保留原流程；同一pc后来变符号仍正常分析，不能把一次具体值缓存成静态资格false。已有lazy区在短路之前直接维持保护。此处是优化入口选择，不是SAT结论或执行次数限制。

设P为完整进入条件，C为未具体化条件，T/F为安全两臂的状态变换，则带守卫关系的并与`P且新状态=ite(C,T(旧状态),F(旧状态))`等价。保留两臂并不丢可达状态；不可行臂仅在永假守卫下存在。这个论证依赖两臂能安全构造值且无未追踪外部效应，故Poison、部分原语、未知断言等仍必须拒绝推演并完整回滚；也必须在普通后继之前证明P可满足，不能只依赖最终样本收集。

尚未验证的是R5的714份旧样本与五目标整项数据；有限单测/独审不能代替它们。生成条目、合并统计和输入域覆盖不是同一指标；沿用最终完整模型与`--check-samples`核对旧具体行为。即使省去C查询，完整P、数值结果构造或路径缓存分析仍可能慢，当前不承诺整项时限已满足。默认60秒SMT、7200秒外限和回滚/推演预算均未放宽，旧行为开关默认关闭，集成树未修改。


R5 remote02已获preston准入并实际完成前三项：F_BIN_RM_TYPE_S 72.312秒、44条、RSS3.687GiB、24旧样本全过；F_UN_RM_FF_TYPE_D 58.469秒、33条、RSS3.828GiB；FLI_S 25.188秒、31条、RSS3.465GiB、8旧样本全过。三项summary的错误、执行/SMT/模型查询超时、未完成、遗漏与pending均0。F_BIN/F_UN的完整最后ARM位置列表仍无fflags拒绝；生成数与R4一致。R5当前32/714通过，其余682及五目标待验。R5在preston、R4在4090，不能把这些时间比值当作单独源码改动的稳定加速倍数。已处理数据在round5/remote02/completed-prefix-evidence.json。

R5的VMTYPE已完整finished：1373.019秒、2334条、峰值RSS9.880GiB，645旧样本全部接纳且后态一致；summary错误、超时、未完成、遗漏及pending均0。累计677/714样本通过，剩VCPOP34+VSET3。生成数与R9的645、初版的1600不同，不能写数量一致；本轮包含645旧样本检查，R9生成基线不含该工作，节点/版本不同，也不能由总时间简单算性能退化或加速。R3/R4的主动取消记录不是其2h失败，不做时间比值。当前继续同一队列，无重派。数据见round5/remote02/completed-vm-evidence.json。


## R5最终结果与R6接续

R5实际仅在preston的remote02执行，六项结果已收齐：F_BIN72.312秒/44条/24样本，F_UN58.469秒/33条，FLI25.188秒/31条/8样本，VM1373.019秒/2334条/645样本，VSET26.221秒/6条/3样本均finished。累计680份全部接纳、后态一致，无执行错误、超时、未完成或遗漏；数量变化与语义检查分别记录，不能写“数量一致”。

VCPOP在1785.504秒被现有RSS32GiB保护终止，峰值32.153GiB，return143、errors为空、没有完整summary/34份样本结果；不是SMT错误或2h超时。队列因此不追加五目标。driver返回0只表示调度收尾，all_finished=false；五目标本版是未测，不与初版0/5失败混算。R5控制器退出、预约0，数据见round5/remote02/metrics.json。

真实快照：633522次尝试/288126成功，339832 state_effect、5555 symbolic_assertion，fork28958；主要313878次拒绝在逐位循环的plain_vector_access，位判断mask[i]==1等仍反复发起新推演。R9同项完整34条、532.785秒，最后快照16407尝试/16403成功、fork137。既有普通执行可以收敛，问题不宜靠提高资源或扩大部分原语白名单解决。

R6复用已有BooleanProof的Z3 DAG成本遍历，只将FP依赖/大公式作为延迟候选；普通单比特等于字面量的判断保留原流程，避免大数据选择树让廉价位判断也扩大状态。候选与已活动安全区分开：活动父区不能因子条件简单而恢复查询。内部阈值只选优化，不限制执行或SMT时间；旧小公式安全反例用测试阈值0强制命中，不能靠不选中而假绿。真实cheap-red为旧候选1查询对R9的6失败，19项定向已过；默认FP父区/简单子区仅出口1查，并用UNSAT证明结果等于C且D。新成本单测曾因Z3拍平100乘数而达不到256成本，已改200独立叶节点；这修的是测试规模，生产阈值不改。完整验证与独审尚待收齐，不签R6性能PASS。

R6本地最终：926库通过/7忽略，顶层234通过且原缺IR七项失败，fmt/release与有限独审通过（round6/review.md）。普通位判断采用原查询/合并，不放宽部分原语门；已活动父区仍保持全体保护。R6已在preston remote02获得准入，先验证VCPOP的34份，再完成其余680份，全部通过后才追加五目标。4090的remote01仅受控结束等待，未创建任何原生scheduler/isarch；没有跨节点重复执行。当前唯一exec84334，无性能PASS。


## R6实际收尾及R7定位

R6仅preston实际执行VCPOP_V；接续单次核对时已运行2293.766秒，361565尝试/167245成功/194309拒绝（state_effect191525、symbolic_assertion2784）、fork13501，其中mask外层12174；仍在plain_vector_access拒绝。远端MemAvailable9498746880字节，低于用户20GiB底线，触发本线受控停止，而不是调整保护。最终2323.685秒主动取消、峰值RSS16.631GiB，errors空、无完整summary/样本结果；非7200秒超时、非SMT错误、不计PASS。其余五回归与五目标未启动，控制器退出、预约0。证据round6/remote02/intentional-stop.json及metrics.json。

R6的单比特语法门仍不足：DefineConst会对AST执行Z3 simplify，`ite(...,#b1,#b0)==#b1`可能变为大布尔选择树，Jump重新分类后失去单比特原形；原DAG成本把节点多也当作困难。另有Candidate状态在eval_exp/assign中被enabled当作Active，对普通父区域应用未检查臂专用门。后者源码可构造独立反例；不把二者都断言为实测VCPOP唯一原因，须经TDD和新整项验证。

R7准备两项最小通用收窄：只让当前条件依赖FP时进入免查询，原BooleanProof查询路由保持既有256成本；只有Active才应用部分原语/Poison安全门，Candidate仍只选择布尔证明。既有lazy父区始终Active、P1完整前缀检查不变。不按模型/函数名筛选，不提高内存、执行或SMT预算。新版本验证结果待补，不能改署旧714或五目标。


R7本地结果：两条red均为实际断言失败，选择树被选为true；普通嵌套区域结果等价但路径由1变2。修后20项region_lazy定向及22项相关条件测试通过，928库通过/7忽略，顶层234通过且失败集合仍原缺IR七，fmt/release成功。gpt-6.1-sol high只审R7增量，无新增致命问题，见round7/review.md。源码及新bin/isarch-fflagscond-r7冻结，未覆盖任何旧二进制。

R7使用私有监督脚本维持本线40GiB准入/20GiB运行底线：根scheduler新策略已将节点可用内存字段改为仅诊断，不静默假定旧保护仍执行。私有脚本模拟39GiB确认未Popen，模拟运行中19GiB只停止本任务timeout/sleep进程组，证据memory-guard-test.json；没有在本机运行isarch，也未修改共享scheduler。每5秒资源检查在既有监督循环内，不另建进度轮询或terra任务。外限7200/SMT60/32GiB RSS保持。

单次准入检查4090和preston均有他人owner；4090可用38.07GiB，preston10.16GiB。选择优先4090，remote01阻塞等owner释放事件，释放后再核对40GiB才启动原生队列。旧样本全部语义通过才自动热追加五目标。当前没有整项新结果，资源等待不计执行时间/源码失败。

R7最新资源事件：4090已先释放owner且40GiB准入通过，原生热队列开始，首项VCPOP。备用preston只读等待由精确代码匹配+pidfd受控终止，原观察器已退出、无isarch/预约，未跨节点重复。后续只等4090完成事件。


R7 remote01基础设施收尾：SH观察到锁释放不等于已取得原生EX owner。之后另一controller持锁，所有原生preflight均报“节点被其他controller占用”，180秒宽限后入口125；VCPOP逻辑条目为interrupted、实际elapsed/attempt/summary/evidence为空。远端检查确认该job/attempt目录不存在，没有启动isarch；原始execution_confirmed=true是本地取消层字段，不能据此写“已实际运行”。结束预约0。详细证据round7/remote01/infra-before-isarch.json、infrastructure-events.jsonl及ended.json。前述“队列开始”仅指提交原生入口，按此修正。

4090确实忙，遵循备用策略改preston remote02阻塞等待释放，唯一exec9931；源码/二进制完全不变，未在两节点重复执行同一版本。714样本/五目标仍未测，资源等待不是源码超时。不会删除他人锁或改主队列。

资源阻塞补记（2026-11-13T06:28:33.340626+00:00）：preston admission建立至今约109.0分钟，无R7实际clause数据。长期等待后单次核对确认4090为其他专线VLXSEGTYPE、preston为MVVTYPE，owner均正常续租；完整argv检查才识别loader包裹的isarch，首次仅看前三项的空列表未作为空闲结论。证据round7/blocked-owner-audit-once.json。未干预他人任务/锁，仍由常驻exec9931与只读4090通知exec31069等待释放事件，不周期轮询进度。714与五目标未验证；没有资源证据支持签PASS或并入。

R7新资源事件：preston已释放owner且通过40GiB准入，remote02提交原生热队列。尚无clause完成事件；admission不等于实际Popen，继续等待真实结果，不把此前排队记为执行耗时。


R7 remote02与remote01相同，原生预检被他人EX owner拒绝；远端实际attempt不存在，入口125/预约0，无isarch执行。继续只在SH释放后冷启动入口容易错过交接。本线改为直接提交标准原生入口，私有nodes-wait.conf让调度器对忙节点等待7200秒（native.resilience.grace_seconds）；不改SMT60秒、单项timeout7200秒、T32、推演/执行预算、RSS32GiB或40/20GiB门，不改共享scheduler。仅调度/断联等待宽限增加；主控失联时原生租约可能更久，独立单项timeout和私有内存监督仍生效，正常结束立即释放owner。该配置不进入源码补丁。

当前remote03固定优先4090，唯一exec6056；两个只读观察器已受控结束，原R7两个入口均收尾。没有实际跨节点重复。等真实完成事件，不周期轮询；此前约两小时排队不记clause运行耗时。


## R7本次收尾：可审查修复已就绪，远端验收被资源阻塞

remote03用标准原生预检持续等待7200秒后仍报“节点被其他controller占用”，入口125。远端实际attempt不存在、实际elapsed/summary/样本/evidence均空；entry的execution_confirmed字段不能替代实际Popen证据。remote01/02也是同类未启动事件，三个入口合计没有任何R7 isarch实际运行，不是重跑三个clause，更不是三个SMT错误。

最后单次资源核对：4090 owner忙、续租年龄约0.03秒、可用23.38GiB；preston owner忙、续租年龄约10.25秒、可用52.20GiB。前者还未到40GiB准入，后者仍没有取得独占预约。没有删除锁、干预其他专线或转到本机。证据round7/admission-after-native-wait.json及三个remote*/infra-before-isarch.json。第三入口ended125、预约0、infrastructure.unresolved_attempts为空；自有等待/控制器/只读观察器均结束。按用户“卡住40分钟停下汇报”规则，对持续数小时的资源阻塞收尾；没有据此判定优化路线无效。

| R7验收项 | 当前结果 |
| --- | --- |
| 新增两条TDD | 真实断言red，修后green |
| 库／顶层／格式／release | 928通过、7忽略；234通过、恰原缺IR七失败；fmt/release成功 |
| 独立审查 | gpt-6.1-sol high，只审R7增量，无致命问题 |
| 714份旧样本 | 未运行；不能把R5的680份改署R7 |
| RFWVVTYPE、VFUNARY1、FVVTYPE、FWVVTYPE、VFUNARY0 | 五项均未启动，没有耗时、RSS、生成数或完整路径数数据 |
| 是否建议并入 | 暂不能签收：缺少旧样本和五目标实际验收；不是性能否定结论 |

下一步需要远端释放预约，在同一冻结R7二进制上以新目录继续714和五目标。源码、IR、配置未再变化，不重复本地测试或编译。没有实际失败数据支持再改模型算法或另换Isla路线，因此本轮不凭资源等待做架构改动。不改集成、主队列、共享Z3或既有二进制，不git写操作。接续命令及边界见round7/resume.md；候选二进制仍为round7/bin/isarch-fflagscond-r7。


## 2026-11-14：按新资源规则恢复R7验收

本次覆盖旧“临时isarch不在本机”和40/20GiB内存门：使用现行scheduler/nodes.conf的三节点、reserved_cores/动态空闲/max_jobs、单任务RSS/scope上限及10GiB磁盘全停。没有改共享配置/其他主控。监督器使用旧公共实验版本，只补ISLA_STATS和记录ru_maxrss，未使用R7带40/20GiB门的私有版本。SMT默认60秒、外限7200秒、T32、原生default和R9原IR不变。旧PASS保留适用版本，不重测已通过的928库/原缺IR七/fmt/release/独审。

热队列实现round7/accept_20261114.py：初始6项回归（34+24+8+645+3=714，F_UN额外完整生成）与RFWVVTYPE/VFUNARY1/FVVTYPE/FWVVTYPE/VFUNARY0；全714语义通过后热追加18浮点。每项一个节点一次。纯外层超时可继续收其他项；真实错误按标准scheduler停止，不隐藏错误。等待完成stdout事件，无周期进度/PID轮询。

首入口acceptance-20261114a仍在三节点原生owner预检失败；8条logical取消，无实际node/attempt/elapsed/summary，不能写为8个实跑或旧行为失败。三个owner对应他人正在运行的controller，本线没有抢锁或接入其队列。b私有配置仅把调度/断联等待宽限延长至7200秒，让标准预检保持就绪等交接；现行CPU预留、max_jobs、RSS/scope、10GiB磁盘与SMT/外限全保留。两入口不构成实际重复运行。

18项来自unconfirmed-list.md：其中标量F_BIN_RM_TYPE_D、VFNUNARY0、VFWUNARY0、VFNCVTBF16_F_F_W执行块直接调用accrue_fflags，其余通过fp_add/div/muladd/compare或bf16_to_f32_set_flags共享此入口。静态执行块及helper清单在acceptance-20261114b/additional-fp-applicability.json；只据此安排附测，不宣称相同热点或性能PASS。

集成准备：从冻结v2逆补丁重建R9参照，生成R7累计16文件差异；与当前真实集成源码在独立integration-preparation-20261114/candidate三方合并，无文本冲突。未改真实集成、未编译未验收此准备副本；若R7通过，采用前重新对齐最新集成改动并做必要检查，不能覆盖他人后续改动。


### 2026-11-14转共享队列，避免重复实验与基线来源修订

本次启动后发现主协调已建立`.worktree/t1-shared-20261114/queue.json`，67条包含fflags-regression六项与fflags-target五项。逐项核对binary、R9原IR、714样本路径相同，两份fflags配置经TOML语义比较相同。共享producer先验714再放行五目标，用单项原生队列隔离真实错误，不影响其他clause；本线不再另建controller。独立b在WAITING8、progress jobs空、实际0项时受控停止；ended130/controller0、三节点预约0，未取消共享任务。a、b都不是一次R7实跑。

共享18项`float-baseline-*`的binary/IR是已接纳的原语＋整数向量版本，不是R7，结果必须分别归属。它们可直接补主基线证据；R7额外适用范围将根据这些真实数据与五目标结果评估，不把基线PASS改署R7。观察器`round7/observe_shared.py`只读inotify完成/结束事件，记录到shared-observer-20261114，未修改共享driver或节点，不轮询进度。首次Conda解释器缺os.pidfd_open，尚未形成观察器，改系统Python后正常常驻；不是isarch错误或重复运行。

来源修订：CURRENT登记早已由冻结R9转到`.worktree/isla-int-vector-integrated-r84`（3779c1b2＋继承dirty＋整数向量/通用乘法，模型12ce9bba）。前面的integration-preparation-20261114只对历史R9树，不能称当前基线验证。已重新在current-baseline-preparation-20261114与真正当前源码三方准备，保留原语、DFS、队列统计、算术／乘法和慢SMT接口，无文本冲突；gpt-6.1-sol high补充审查未发现致命兼容问题。没有编译／验证或修改真实当前基线；采用前刷新后续改动。共享driver校验baseline_links，运行中不得擅自切换CURRENT而污染旧来源确认；通过后先完成独立合并版产物与必要验证，再协调共享队列收尾后的登记。


### R7首项实跑：普通位循环恢复R9结构

共享fflags-regression-VCPOP_V在public-Super-Server完整finished，1208.694秒，采样峰值RSS6.006GiB；生成34条、完整缓存路径34（退出后完整PATH_CACHE_STAGE exploration/cache_capture/cache_write分别确认），34/34旧样本接纳、后态一致。summary错误、执行/SMT/模型超时、未完成、遗漏、pending、sampled均0，完整日志没有SMT超时/panic/Poison/unknown_extern事件。累计34/714通过，不签剩余680或五目标。

最后合并16407尝试/16403成功/4拒绝（state_effect2、retry_operand2）、fork137，与本线R9实跑的完整结构数一致。R5/6在未完成前已分别有633522/361565次尝试与28958/13501次fork，R7这项已消除此前普通位循环膨胀。不同节点/负载，且R7包含旧样本检查，不用1208.694对532.785秒算源码速度比。分段为探索1166.711秒、fast_facts31.632秒（Z3 replay31.245）、缓存写4.723秒；没有SMT总计时，不能把探索全说成SMT。证据shared-observer-20261114/first-vcpop-evidence.json及共享原始collected.json。


### R7真实验收：714全过，首目标仍失败，转R8定位

共享队列已完成六回归，均在本机public-Super-Server、T32，冻结R7二进制/R9原IR/default/atomic Z3，默认SMT60秒、外限7200秒。

| clause | 总秒数 | 生成条目 | 旧样本 |
| --- | ---: | ---: | --- |
| VCPOP_V | 1208.694 | 34 | 34全接纳、后态一致 |
| F_BIN_RM_TYPE_S | 125.572 | 28 | 24全过 |
| F_UN_RM_FF_TYPE_D | 99.042 | 20 | 无旧样本，完整生成 |
| FLI_S | 52.837 | 16 | 8全过 |
| VMTYPE | 540.044 | 645 | 645全过 |
| VSETVLI | 50.698 | 3 | 3全过 |

累计714/714，六项错误/超时/未完成/遗漏/pending/sampled均0。VCPOP合并16407尝试/16403成功/4拒绝、fork137与R9结构相同，PATH_CACHE_STAGE确认34完整路径；不能把fork数写作路径数，不能由跨节点总时间计算源码加速比。

首目标RFWVVTYPE398.151秒、采样峰值16.470GiB后真实错误；监督器143是错误收尾，非外限或主动取消。位置core/ieee_fp_exceptions.sail336:2–350:61，CheckSatAssuming枚举、60.029秒。**该dump实际尾部为check-sat**，不据枚举推断实际assumption。完整查询32325字节保存至`.worktree/isla-fflagscond-20261112/round8/rfw-r7-timeout.smt2`，原始来源记录同目录query-source.txt。官方Z3 d6c9b4fbb，单线程`-memory:8192 -T:60`冷普通check **SAT，6.67秒，CPU6.09秒，RSS289640KiB**。不是公式本身必然需要60秒的证据。

最后快照attempts5834/successes4354/failures1463（有进行中尝试，不能按差值硬算）；state_effect1459、retry_operand4。主要安全门拒绝float_decompose pc5（587次）、ieee_add64_exceptions pc55（92次），原IR显示分别为类型假设中的机器整数比较和舍入模式常量。其余四目标继续原共享队列，无重复派发。R7不能采用，但不能止于不采用：新round8独立源码将先TDD核实并补这些合法全函数的准入；保持P1完整前缀SAT、Poison/部分函数拒绝、原编码/预算，不改模型或General入口。

真实结果文件：`round7/shared-observer-20261114/results.json`（相对本线独立目录）；R7源码/二进制保持冻结。


### R7第二目标与R8最小候选

VFUNARY1于1722.175秒真实SMT错误，采样RSS13572112384字节（12.640GiB），位置仍fdext_regs523–527。完整dump保存为独立`round8/vfunary1-r7-timeout.smt2`（约1.4MiB），尾部同样是普通check-sat；官方单线程Z3 default、8GiB上限、60秒分析外限冷重放 **0.60秒SAT，CPU0.51秒，RSS123312KiB**，见vfunary1-cold.log。ARM最后快照4591个state_effect中，FP16 sqrt所在区域1769次、从execute传播885次，另FP32/64到IEEE位串等直接挡住；523有4次smt_error拒绝。不能把冷重放与执行中的差值全归因为assumption字面量，因为dump实际已用普通check，原Context累积状态仍是相关因素。

R8仅修实际准入缺口，不改数值算法/SMT算子、P1出口、普通General入口或预算。现有浮点宏同时生成函数指针与操作数类型准入，复用fp_arg/rm_arg/bv_arg；undefined、Poison、格式不匹配、参数数目错误仍拒绝。具体I64相等可用于恒真类型假设；宽符号extract/concat、已知合法bit索引沿用原编码。宽更新不放行，因为它仍有既有范围查询；切片I64边界拒绝，原实现只处理I128。FP→BV/ToIEEE未指定域保持原SMT函数项，DefineConst只存表达式、不对输入额外加断言，故死臂多构造函数项不限制存活路径。

TDD：机器整数比较真实4查询对1的red、宽切片和concat准入red；FP四项准入断言red后14个浮点定向全过。首版23个区域定向、935库通过/7忽略、顶层恰原缺IR七、fmt/release通过。独立gpt-6.1-sol high审查无新增致命问题（round8/review.md）；同轮按建议只扩宽extract、不扩宽update，最终本地复验/新构建中。**此处尚未有R8整项性能数据，不改署R7的714 PASS，也未采用。**

R8自有29条队列已准备：6回归（714）通过才放行五目标及18附测；目标优先、各项失败隔离，不因某目标失败掩盖其他项数据。入口`round8/acceptance-20261114/driver.py`复用标准run_remote.py --watch-queue及已提交资源保护，所有状态仅写自有目录；原共享67队列、主进度及CURRENT均不写。保持版本每clause单节点仅一次，无抢锁或私有轮询等待。尚未启动，先等最终二进制完成。


R8最终本地复验已完成：fmt、23区域定向、22条件定向、库935通过/7忽略（72.09秒）、顶层234通过且失败集合恰原缺IR七（33.27秒）、release成功。限定独审无新增致命问题，宽update已按建议收窄。新binary为`round8/bin/isarch-fflagscond-r8`，与R7分开冻结。自有热队列已提交，当前逻辑首项VCPOP；**提交不等于isarch已实际启动**，实际节点/attempt以调度器结果为准。长任务仅等完成事件，节点按原配置自动让路。


R7第三目标FVVTYPE自然外限收尾：7203.152秒、采样峰值24323350528字节（22.654GiB），outcome=timeout、complete=false、无最终summary/用例数，不计PASS。完整处理数据保存round8/r7-fvv-timeout-evidence.json。随后R8首项VCPOP_V已取得真实运行进度（约20秒、RSS1.78GB、errors0），**由调度器自然接单，未手动释放/修改任何owner或control**。之前对闲置preston的核对只读，标准graceful释放尚未执行即已有自然接单。R8的714与五目标仍待实际结束，不改署R7结果。


R8首项实跑通过：VCPOP_V在preston 567.652秒、采样峰值6666756096字节（6.209GiB），完整34生成/34旧输入接纳、后态一致；summary所有错误、超时、未完成、遗漏、pending/sampled均0。最后合并16407/16403/4、fork137，与R7/R9结构相同；不把跨节点R7时间或不含旧样本检查的R9时间直接算成源码加速比。数据round8/first-complete-evidence.json。R8累计34/714，F_BIN_RM_TYPE_S已接续提交；不能由逻辑START认定其实际运行，继续等结束事件。


R8又三项在preston完整通过：F_BIN_RM_TYPE_S 41.945秒/24生成/24旧样本全过；F_UN_RM_FF_TYPE_D 37.405秒/18生成（无旧样本）；FLI_S 23.313秒/16生成/8旧样本全过。四项完整summary均无错误、超时、未完成或遗漏，累计66/714。F_BIN、F_UN生成数分别与R7的28、20不同，不能写“生成数不变”；旧输入接纳及后态一致分别有报告。VMTYPE已接续，剩645+3旧输入，见round8/regression-prefix-evidence.json。

R7 FVV最后快照242483尝试/197797成功/44670拒绝、fork33133；主要44643 state_effect，其中F16乘/除/加/减与FP32/64到IEEE位串占主体（F16Mul18636次直接拒绝、9322次从execute传播）。这些是R8新增通用FP类型准入的实际覆盖目标，不用某个局部Jump变少或冷查询快来预判整项完成。


R8第五回归VMTYPE/preston完整：409.156秒、645生成、645旧输入全部接纳且后态一致；采样峰值9451757568字节（8.803GiB），完整summary错误/超时/未完成/遗漏/pending/sampled全0。累计711/714。VSETVLI仅逻辑提交，单次状态核对为WAITING1/三offline/预约0，三个节点其他controller占用，**并未实际执行**；五目标与18附测因此仍未放行。没有改owner/节点配置或人为释放闲置资源。


R8六回归全部完成／714全部接纳且后态一致：最后VSETVLI由4090自然接单，81.887秒、3生成／3旧输入全过，采样峰值963620864字节（0.897GiB）。其余五项在preston。完整证据round8/regression-complete-evidence.json；全部summary错误/超时/未完成/遗漏/pending/sampled为0。没有为了切换脚本取消任务或修改任何共享资源；RFWVVTYPE等五目标与18附测已通过旧producer的714依赖门，当前首目标RFW仅有逻辑START，实际状态另按native证据。

本线另准备了持续controller的标准热队列脚本（run_persistent.py），先TDD并经限定独审修分类顺序，不改scheduler/Isla二进制/实验参数，只避免每成功项释放再争取controller。**尚未启用**；若旧入口有实际运行，不得停止，只会在自有WAITING/零实际attempt状态下受控handoff，前缀全部保留，不重跑714。


### fflags R8收尾与R9接续（未并入）

R8六回归完整，714/714全部接纳且后态一致。首目标RFWVVTYPE在4090 413.994秒后真实SMT错误，采样峰值12289863680字节（11.446GiB）；错误core/ieee_fp_exceptions145–159，60秒预算、operation wall67.176秒。最后4919尝试/3925成功/982拒绝，state_effect977、retry_operand4、smt_error1，fork357。真实拒绝已前移：具体长度zeros（sail_ones pc1）573次直接＋198传播；原生FP ite在f32/f64 rounded helper pc19分别114/84次。完整处理数据round8/rfw-new-rejections.json。R8未完成五目标，不建议采用。其余四目标及18附测未实跑，不写0/5完整实测。

旧producer第一次仅结束待接单VFUNARY1后继续提交了下一待接单FVVTYPE；随后给本线尚未运行项追加依赖已失败的RFW，停止后续提交，再按原生控制收尾。两次都先暂停本线producer及派发，核对完整SQLite历史只含PREPARING/WAITING、无实际worker attempt/节点/预约，才停止自己的WAITING实例；**两个逻辑取消均实际isarch为0**。旧producer最终正常退出、9个旧native均ended且预约0，已实际完成7项的证据完整保留。没有停止、迁移任何实际isarch，没有写共享队列、主progress/STOP、节点配置或owner锁。退役前29项原队列保留在acceptance/queue-before-r9-transition.json，退役依赖只用于不再派发已失败候选的剩余实验，不是模型执行限制。

fflags R9由冻结R8复制，仅补两类通用操作数准入：具体I128长度0..B::MAX_WIDTH的zeros/ones，及合法同型标量的原生ITE（含FP/RM）。不改原算子、数学、模型、General、P1或预算。TDD实际red为合法zeros/FP ITE的4查询对1及ITE拒绝；修后26区域定向通过，FP16/32/64/128/RM均只查一次完整前缀且结果不等式UNSAT。最终938库通过/7忽略（79.63秒）、顶层234通过且恰原缺IR七（33.86秒）、fmt/release及gpt-6.1-sol high限定独审通过。源/测试/命令见round9/tdd.md、build-results.json、review.md。

新binary round9/bin/isarch-fflagscond-r9。R9使用已评审的持续controller热队列核心，新的源码版本从空前缀重新验证714；不会冒署R8 PASS。命令仍标准run_remote.py --watch-queue --queue-depth1 --threads32，原IR/default/atomic/SMT60秒/7200秒和现行资源保护不变，成功项间热追加、不释放controller。自有run为round9/persistent-20261114，共29项。首次入口在读新版本已移除的旧handoff字段时退出，尚未创建native或运行isarch；修复成空前缀后已提交唯一入口，详见startup-events.jsonl。当前没有R9整项结束结果，不签性能PASS，不改CURRENT或当前集成源码。


### 同一调用链闭包补齐：fflags R10（实测前）

在R9等待节点、尚未运行任何isarch时，静态核对同一原IR发现FP ITE之后直接执行`eq_anything<RoundingMode>`。R9闭集仍漏掉两个Symbolic RM/FP的通用相等，会再次拒绝同一计算区。R9按原生控制退役：先冻结自有producer的调度动作、暂停派发，确认唯一任务历史只有PREPARING/WAITING、无实际节点/worker attempt、预约0，再收尾；controller0/外层130均为受控取消，实际isarch=0，不能写作性能失败。完整证据round9/retired-before-execution.json。未停止任何已运行任务或修改共享资源。

fflags R10仅复用现有标量sort匹配，补`eq_anything/op_eq/op_neq`同sort符号标量准入；保留原SMT通用Eq/Neq，而非IEEE fp.eq，NaN的区别不变。没有模型名/函数名特例、没有修改数学、Sail、General或P1。TDD实际red为26过2失败：合法RM准入false、区域4查询对1；修后28项定向通过，FP/RM的单出口检查与结果UNSAT等价、NaN通用Eq=true而IEEE fp.eq=false均验证。完整库940过/7忽略（74.80秒），顶层恰原缺IR七，fmt及限定gpt-6.1-sol high独审通过；release完成情况以round10/build-results.json为准。

R8的4090超时查询已从原attempt只读取回，60849字节，保存round8/rfw-after-fp-timeout.smt2。冷官方Z3单线程default、8GiB/60秒上限为SAT，18.63秒、CPU17.10秒、RSS347176KiB；见rfw-after-fp-cold.log。它与R7的query内容/执行位置不同，不能据二者耗时算源码加速或退化。此证据仍说明该失败不能仅按原Context的60秒超时推定公式冷求解也超过60秒。

R10将从空前缀重验全部714，再五目标和18附测，持续热队列成功项间不释放controller；R8的714只保留其原版本证据，不改署新版本。R10完整实测尚未启动，不推荐提前并入当前基线。


R10最终release已成功，全部本地检查940库/原缺IR七/fmt/release/独审通过。唯一持续producer已提交（round10/persistent-20261114，PID与命令见launch.json），29项新版本空前缀；首项VCPOP尚在待节点，未写任何R10性能PASS。首次节点核对为三offline/其他controller占用，不是脚本resume门死锁。

共享R7第四目标FWVVTYPE已自然外限结束：7201.846秒、采样峰值13345280000字节（12.429GiB），无完整summary/生成数，未完成不计PASS；剩VFUNARY0保持原共享队列。没有为R10停止共享旧任务。


### 当前资源阻塞核对（R10尚无性能结果）

单次只读身份核对：三节点由主共享同一controller85720持有，入口t1-shared-20261114/items/SEG_R17_PROFILE_VLSEGTYPE/scheduler。实际仅本机T16运行VLSEGTYPE profiling（核对时约542秒/RSS2.406GB/errors0）；4090与preston虽preflight ready/online，但reserved=0、没有实际任务。R10首项WAITING1/三offline/预约0；未见R8/R9活controller，已退役入口不是阻塞来源。没有SSH或任何写入/释放/取锁。

只读核对共享接口：queue当前70项、updated_by=seg-r17-profile-20261114，有67→70协调追加记录；driver每项结束重读queue，没有67项执行上限，67仅残留在进度统计。未发现专题agent自助提交约定或requests入口。共享source.json及driver仍采用“仅一个实际任务”，每项单元素native队列和唯一结果断言；直接向正在运行native加项会破坏其不变量。故本线不自行追加或修改共享队列，保持自有标准持续热队列等自然资源释放。此段是资源事实，不把等待记作候选超时，也不签源性能PASS。


### 手工执行接续（2026-11-14，新规则）

用户取消旧scheduler等待项并要求直接SSH运行。本线R10旧任务实际启动0，原产物保留；R7的714与五目标失败基线不重跑。复用本线4090原子占位，按新内存停止线available<2GiB执行。4090启动前48核/5分钟load约9.7，可用内存44GiB，磁盘4.2TiB；T32留余量，preston他人占位未动。

R10首项VCPOP_V已在public-4090server启动，监督PID3564744，输出`~/isla-runner/fflags-r10-manual-20261114/cases/r10-fflags-regression-VCPOP_V/stdout.log`；UTC开始时间见`round10/manual-20261114/cases/.../launch.json`，最迟开始后7230秒收尾。完整argv在同目录command.json；原IR/配置/样本与atomic Z3不变，附带匹配glibc，外层timeout120m、默认SMT60秒，无scheduler/controller。仍从R10空前缀重验714，暂未签PASS。

本机启动前128核、5分钟load76.9、available208GiB、数据盘79GiB，T32留约19核余量后原子占位，单独实跑VMTYPE（与4090不同实验）。监督PID263566，输出`round10/manual-20261114/local/r10-fflags-regression-VMTYPE/stdout.log`，开始与预计最迟收尾见launch.json。两个节点均只运行本线一项，未碰seg在途任务；本机显式LD_LIBRARY_PATH指向原atomic库。

R10首项结束：本机VMTYPE 630.428秒、645条，645旧样本全接纳且后态一致；完整summary finished、错误/执行及SMT超时/未完成/遗漏/pending/sampled均0，监督退出0、无残留组。wait4峰值8919888KiB（8.507GiB）。已释放本机占位，随后seg取得该占位，本线不覆盖或追加任务。累计645/714；其余回归尚无结果。完整证据`round10/manual-20261114/local/r10-fflags-regression-VMTYPE/`。

R10第二项结束：4090 VCPOP_V 1896.997秒、34条；34旧样本全接纳且后态一致。summary finished且错误/超时/未完成/遗漏/pending/sampled均0，峰值6571180KiB（6.267GiB），合并16407/16403、fork137与R7/R8结构一致。本轮机器不同、不据耗时比宣称加速。累计679/714。完整缓存仍留原4090目录，本地只取回关键output、stdout、launch与command，不重复整个缓存同步。随后原子释放并重取自有4090占位，F_BIN_RM_TYPE_S监督PID3733954开始1794629336.8，目录`round10/manual-20261114/cases/r10-fflags-regression-F_BIN_RM_TYPE_S`与同名远端case，外限120m。

F_BIN_RM_TYPE_S 134.687秒／24条，24旧样本全接纳且后态一致，峰值3037412KiB；F_UN_RM_FF_TYPE_D 117.297秒／18条，峰值2245088KiB。两者summary finished、错误/超时/未完成/遗漏/pending/sampled均0，监督退出0。F_UN没有旧样本，不计入714分母。F_UN监督3747953原次结束；4090当前FLI_S监督3759187，开始1794629842.4、最迟+7230秒，日志同远端根`cases/r10-fflags-regression-FLI_S/stdout.log`，占位已更新；没有并发重复。


### R10：714旧样本全过，五目标接续daemon

本轮六回归均完整finished、退出0；错误/执行及SMT超时/未完成/遗漏/pending/sampled均0。714旧输入全部接纳且后态一致，F_UN额外完整生成，不冒署R7/R8的PASS。

| clause | 节点 | 秒 | 生成条数 | 旧样本通过 | wait4峰值GiB |
|---|---|---:|---:|---:|---:|
| VMTYPE | public-Super-Server | 630.428 | 645 | 645 | 8.507 |
| VCPOP_V | public-4090server | 1896.997 | 34 | 34 | 6.267 |
| F_BIN_RM_TYPE_S | public-4090server | 134.687 | 24 | 24 | 2.897 |
| F_UN_RM_FF_TYPE_D | public-4090server | 117.297 | 18 | 无旧样本 | 2.141 |
| FLI_S | public-4090server | 75.559 | 16 | 8 | 2.052 |
| VSETVLI | public-4090server | 70.572 | 3 | 3 | 0.928 |

完整证据`round10/manual-20261114/regression-complete-evidence.json`及各case的process/summary/sample-report。VSETVLI监督3769533已自然结束，自己的4090登记已删除，未碰seg登记。

用户再次更新规则：登记不互斥，新任务只append到现有daemon，不起controller。已提交5个唯一ID`fflags_r10_target_<clause>_20261114`，定义`round10/daemon-20261114/targets-batch.json`，原argv仅将输入路径映射到冻结bundle；采用文档支持的command_task显式携带原atomic Z3及匹配glibc，避免daemon默认ELF解析换成官方库。默认SMT60秒、T32/default/path-merging/原IR/120m外限全部保留。command_task的finished不能代替isarch完整summary，本线另核对原始结果。仅本线5个job资源覆盖RSS=0、available2GiB诊断，遵循用户最新可用内存停止线；未改公共默认或他人job。当前仅确认入队，实际节点/PID以daemon证据为准，尚未签五目标PASS。18项旧基线已有另一提交方入队，不重复冒署R10；先看本线五目标实测再续本候选适用项。

#### daemon入队后核对：实际尚未启动

本线5个任务schema验证全部通过；共享driver因另一组float18任务的argv首项`./lib/ld-linux-x86-64.so.2`不是绝对或~/路径，整体拒绝23项队列。证据daemon/run/reload-events.jsonl中driver rejected；5目标仍queued、无node/worker/预约，不记耗时或失败。本线没有改写别人任务或停daemon。

资源配置更正：本线最初RSS=0被controller的全组合正数校验拒绝（尚无任务运行），随后仅本线5个job改为256GiB并已applied，该值高于三节点物理内存，仅兼容调度器正数要求，实际仍按用户available<2GiB停止。公共默认与别人job均保留。前文“RSS=0”只适用于首次被拒提交，不能当成实际生效配置。

队列格式阻塞已由提交方自然修好，driver接受修订，本线未改其文件。RFWVVTYPE已由daemon在4090实际启动：job a483580c2df8410faa70c437c9b7cf38／attempt106acb2138ce46d488f7ac77d2b21cb9，监督PID3786614，开始1794630669.3，最迟+7230秒。完整日志`~/isla-runner/scheduler/runtime/native/jobs/<job>/attempt-<attempt>/work/stdout.log`；registry独立文件`manual-claims/public-4090server.d/fflags-r10-RFWVVTYPE.json`。约292秒快照RSS19.955GiB、available24.19GiB，error_count0；只是进行中，不签性能PASS。另4项仍WAITING，尚未实际启动。


### R10首目标失联收尾：未达到五目标验收

**当前结果是714旧输入全部通过、五目标完整验收0/5：1项真实启动后UNKNOWN，4项实际0次启动。** 没有把UNKNOWN算作SMT错误、2h超时或模型执行成功。源码/IR/数学没有新改动，未并入任何集成基线，CURRENT/冻结run/共享Z3/主模型/gitlink未动。

RFWVVTYPE的最后daemon进度约695.254秒，error_count=0；最后可读合并快照4168尝试／4114成功／12拒绝（state_effect8、retry_operand4），尚无完整summary或生成条数。进程实际RSS观测42888592KiB（40.902GiB），daemon最后RSS43771445248字节（40.765GiB）。这是采样值，**不是结束时真实峰值**。最后直接可用内存2951MiB（2.882GiB），随后实时SSH内存复核超过20秒无回应，daemon也记录banner exchange超时；本线请求只取消RFW以避免内存继续失控，不能声称已实际观测到available<2GiB或已确认OOM。原始只读复核请求仍未取得远端响应。

本次资源观测显示R10并未在早期同类位置重现60秒SMT错误，但内存已成为实际风险；不能据此宣称已经解决RFW或得到加速倍数。与R7/R8不同运行终点的内存也不能直接当作峰值退化比。

controller将该job记为return125／execution_confirmed=false／outcome=unknown；基础设施策略结束本轮，自动取消22个尚未运行项（本线四目标与另一提交方18项）。本线只发送单job cancel，没有pause/stop/restart daemon、也没有取消其他提交方的job；daemon实际自行退出130、controller0。summary中的unresolved_attempts空数组不能推导UNKNOWN进程已经结束。当前不能安全重放同一实验，也不擅自新起controller。

证据：`round10/daemon-20261114/rfw-observed-result.json`、`scheduler-results.json`、`resource-samples.jsonl`、`memory-threshold-events.jsonl`及`rfw-infrastructure-evidence/`中的job state/result/progress/stream和基础设施事件。远端仍须核对的进程为监督3786614／isarch3786618；job a483580c2df8410faa70c437c9b7cf38／attempt106acb2138ce46d488f7ac77d2b21cb9，日志目录见registry，外限开始1794630669.278后7200秒、kill-after30秒。保留独立登记`manual-claims/public-4090server.d/fflags-r10-RFWVVTYPE.json`，不能未确认退出就删除。

后续必须先恢复4090只读取证，确认旧进程和attempt实际退出，再按daemon所有者的恢复流程继续；不能把失联重新排成同实验并发。另一个明确的资源事实：现有worker的`min_available_memory_bytes`只记录诊断，不自动终止；本轮依赖SSH观察，在内存压力下SSH本身失去响应。后续宽FP实测需要节点本地的单任务止损能执行用户2GiB底线，避免依赖新建SSH才能发送取消；这是基础设施保护要求，不能靠放宽SMT或执行次数代替。五目标及R10适用18项、当前集成兼容复验均仍未完成，不写PASS。

收尾只读核对：SQLite完整历史确认只有RFW经历RESERVED/STAGING/STARTING/RUNNING；四项均仅PREPARING→WAITING→CANCELLED、node=null，实际启动0。保存`execution-history-evidence.json`。terra末次把排队取消返回的execution_confirmed=true误读成已启动，已在monitor.log追加更正；这里的确认只表示没有在途子进程，不是曾经启动。最后一次有界SSH仍banner超时，未知进程登记继续保留；挂起只读SSH客户端已定向收尾，不代表远端isarch结束。
