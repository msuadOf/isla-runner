# STATUS.md 历史归档

2026-11-18 为恢复当前看板的可读性而归档。STATUS.md 已收敛，本文件是整理前的完整内容。正文保留原有路径与链接，仓库相对路径以当时的仓库根目录为基准。

# STATUS — 仓库当前待办与状态（只保留最新）

**T1 现行口径（2026-11-15）**：用户要求 prestate 必须保持符号化，仅允许 bitfield 级扩展启停；此前所有配置都带整寄存器钉值或与扩展无关的约束，见 T1 段"前态全符号化整改"与[彻查报告](agents/pathmerge_remote_20261110/prestate-concretization-audit.md)。用新版 4c3557c4 重排33项的任务已全部取消作废（FVVTYPE等四项因新版拒绝旧配置里的lazy_region_conditions，一秒失败；其余被取消时未跑完），其结果不计入；旧的 seg 任务和对应 Codex 会话已一并停掉，等配置整改后再重跑。

本文件是"现在要做什么、做到哪、谁在做"的唯一实时看板，可由多个 AI agent 和人共同维护，随 Git 提交，用来表示仓库当前状态并支持随时恢复。规则见文末"维护规则"。长期目标看 [specs/GOAL.md](specs/GOAL.md)；逐次验证结果看 [docs/RESULTS.md](docs/RESULTS.md)；历史过程看各议题 `agents/<topic>/status.md` 和 [specs/TODOs.md](specs/TODOs.md)。

最后更新：2026-11-18 凌晨（补充分段去重线开关迁移收尾；其他议题状态保留）

## 话题总览

| 话题 | 目的 | 状态 | 负责人 |
| --- | --- | --- | --- |
| T1 全 clause path merge 符号执行 | 347 个 clause 全部在 2h 内无错误、无 panic、无未完成路径地跑完，不用 execution limit | 主确认314/347（名单与来源见 [docs/baseline-314.md](docs/baseline-314.md)），但这314项均在带前态具体化的配置下得出，需按全符号配置复验；前态全符号化整改进行中，33项重跑暂停等配置 | Claude（调度）+ Codex 会话 |
| T2 fuzzing 策略探索 | 基于已跑完的符号执行结果，探索 fuzzing 怎么做、策略是什么 | 修复版 emu 就绪；E1/E2 实验进行中；campaign 四场景 4000 例已完成（[状态](agents/fuzz_strategy_20261112/status.md)） | Claude（讨论）+ agy／Codex 辅助 |
| T3 testcase 生成与差分执行迁到 Rust | 去掉 Rust 拉起 Python worker 的长管线，汇编生成、编译、emu 运行、三方判定都在 isarch 内 | L1 完成未提交；L2/L3 进行中，做完再统一 review 合并（[状态](agents/rust_testcase_20261112/status.md)） | Claude（设计）+ Codex（实现） |

话题之间目的不同、互不依赖；每个话题只改自己的段落。新增话题按下面的段落格式追加到总览表和正文。

## T1 全 clause path merge 符号执行

**进展指标重定（2026-11-18，已收尾）**：30 个五分钟请求均超时，PMP2 无 SMT 基线 1202.03 秒仍有 7527 项。折叠在完整 PMP 降低积压，两个候选均未证明完成提速。终态／分钟移出性能门，无本轮在途。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#进展指标重定)。

**PMA查询搜索成本拆解（2026-11-18，离线完成）**：五份真实导出用通用数据ITE相等判断展开＋掩码恒等式，43次有效差异证明UNSAT，组合check2.261–3.340秒；同前缀互斥目标复用收益依赖顺序，跨前缀无稳定收益。未实施在线、不跑isarch、不改源码／配置，无Git写操作，全部收尾；完整DAG／judge待后续。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解)。

**基线回归核对（2026-11-18，已收尾）**：同条件LOAD的fe2c9e08/fc7cc763均32次PMP64提交，未复现归零；旧平铺递归实验逐路径仅30秒，不与120秒采样等价。两项均退出、OOM0，不做提交二分；完整DAG/STORE仍未验。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基线回归核对)。

**区域默认值语义签收（2026-11-18，已完成）**：d9491ef9新默认与16/8192对照均通过PMP2两输入有限签收，全部状态字段及99个按序守卫同参照；3025/1567路径、scope峰4.940/3.952GiB、OOM0。两侧最大区域12、预算回退0，越过旧边界路径/完整DAG/全域未验证；4请求全退，无遗留，未改源码、未提交Git。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域默认值语义签收)。

**平铺合并第二轮（2026-11-18，候选不合入）**：76235a36完成新配置迁移和预算内循环支持；限定区域137通过/5忽略。PMP64 12项30/120秒对照均124，循环入口仍死臂拒绝；两模式PMP2 judge各900秒仍探索、0判定输出，未签语义。14请求全退/OOM0，无在途。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第二轮)。

**区域合并利用率第二轮（2026-11-18，已收尾）**：任务分支d9491ef9合入新基线并迁字段；无SMT/T32/本机八项120秒四组合已全退出。不限深度消除每项576次深度回退，但不兼容集中同一构造子解包、正常候选吞吐未提高；最大区域/采样事务深度34/66、RSS峰4.206GiB，无栈溢出/OOM/遗留。按数据够判断停2分钟，未修解包、未合回isarch/未push；完整DAG与长档仍未验。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)。

**无SMT与终态共享历史候选（2026-11-18，已适配新配置，待主线合入）**：任务分支`perf/nosmt-memory-20261118@fc7cc763`合入固定isarch@ae8db4b3，四字段归solver；限定回归、默认48,945字节一致及30秒零check探针完成。LOAD72个异常候选全为uncertified，限时124、无manifest／完整DAG；三请求全退出，不push、不动主线。合并前6ff879d5的PMP=2有限签收保留，新版本未重验。[本轮报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-与内存修复并入新配置结构)。

**当前基线欠账验证（2026-11-18，已完成）**：PMP=2两输入及4090／62GiB以内judge均通过有限语义签收；scope峰本机5.112GiB、4090 4.706GiB，OOM0。探索仍partial，完整DAG／全域未验收；本轮两项均退出，共享controller服务另路任务。[证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)。

**resident分批恢复候选（2026-11-18）**：本机4260路径、solver峰32、scope峰7.355GiB；接纳及后态同历史，但守卫记录编号导致严格历史字节检查FAIL，保留候选、待同批真实路径对照；4090未测，无在途，不提交。[证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#resident-judge-分批恢复)。

**分段去重线开关迁移（2026-11-18）**：16项TOML／CLI迁移、默认样本逐字节对照及限定回归完成；本机T32／64GiB的PMP=2 judge到310秒仍在探索、未获语义结果，已退出无在途。工作目录已整合dbfc6e70，正式Git merge／commit依brief留给Claude；当前不签整体合入PASS。[本轮交付](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#分段去重线环境变量改配置)。

**目标与约束**：347个clause在path merge下2h内正常结束；不加execution limit、workaround、ordered_symbolic_retries或已禁PPN绕过，不固定x1，不改模型标准行为。第84轮不新启本机isarch，4090优先、preston补位；使用已提交scheduler的单任务scope／RSS保护，不因旧20GiB节点底线全停。磁盘／缓存与真实基础设施保护保留，单项求解错误按本批授权记录后接续其他未跑项。

**前态全符号化整改（2026-11-15，进行中）**：用户原则：prestate 保持全符号，仅 bitfield 级扩展启停可指定，平台物理参数照香山取值，测不到的功能靠关闭对应扩展而不是钉值。彻查结论（[报告](agents/pathmerge_remote_20261110/prestate-concretization-audit.md)）：全部配置都含具体化——satp/mcountinhibit/mcyclecfg/minstretcfg/mtimecmp/stimecmp整寄存器钉0、misa整值、vtype/vl/vstart约束、SXL/UXL/MPP约束、cur_privilege限三档、reservation恒匹配、CLINT区间预置零、menvcfg/mseccfg/senvcfg与12个stateen由模型初始化为0；mstatus配置整值会被Rust重新符号化覆盖。314项=293 finished+21不适用，来自不同轮次/配置/二进制，不能解释为全符号下的314项通过，但不判已有样例无效。已定方向：satp、计数/定时器CSR、环境/stateen寄存器、cur_privilege、reservation改符号；misa只对低26位扩展位设掩码；mstatus只要求FS/VS非Off；MPP仍用位域约束限定U/S/M，其余位不加约束；平台参数（PMP数、PMA、地址位宽、VLEN、A/D更新等）对照香山取值。待核实：CLINT（Sail有Spike式MMIO建模，香山核外设？决定禁用还是保留）、vtype/vl约束是否为指令构造不出的硬件不变量（倾向保留）、Sail TLB与香山TLB差异及能否靠参数逼近（Codex只读调查中；基线先保持TLB为空，TLB非空预热作后续独立实验）。用户已定（2026-11-15）：①satp放开接受代价，靠后续超时攻坚解决；②全局一份基础配置，个别clause可附加一份个性化override配置（是否需isarch支持多配置叠加待Codex核实）；③CLINT保留Sail设备行为，物理内存分布/PMA一律用香山的内存分布配置作config；④先攻坚仍超时的clause，已在时限内的暂不复验，攻坚结束后再全量重跑并重点对比此前结果；⑤TLB基线为空，非空TLB用于后续生成有趣testcase的独立实验。

**当前进度**：主确认314/347。整数向量候选已在原语新基线上合并并接纳；16个整数向量＋13个原语＋WMVVTYPE共30目标全部≤7200秒完整完成，7组888旧输入全部接纳且后态一致。37任务为36 finished、C_FLW按RV64D不适用，最终错误／超时／未完成／遗漏均0；仅新增WMVVTYPE，其他为复验。最长VVTYPE1473.662秒，最大采样RSS为RMVVTYPE21.386GiB；本线全部退出、预约0、远端残留0。[最终追加报告](agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**VISG与未确认浮点复测（2026-11-14，新daemon已提交）**：float18共18项已用append_queue追加常驻daemon，id为float18-CLAUSE-r1，timeout120m／T32／当前基线，初始queued18。标准command_task携带原glibc/atomic Z3，实际summary再验收；不动fflags/seg手工任务和占位。主确认314/347，旧R7不能并入，VISG未测。[证据](agents/pathmerge_remote_20261110/unconfirmed-list.md)。

**整数向量合并验收（2026-11-13，已接纳本地基线）**：Isla为3779c1b2原语父版＋保留的实际dirty＋本线5件生产文件增量；534件原语源码不变，模型自有12ce9bba叠于bc5aa9a2，乘法降宽仅一份。10项定向测试、fmt／release、严格IR及37任务全部通过。CURRENT三入口现指向isarch-int-vector-integrated-v1／合并严格IR／12ce9bba模型；原语binary、R5 IR、源树与冻结R9保留。主登记integer-vector-baseline.json，旧确认按语义继承、未全347重跑；未push或改gitlink。

**第79轮探针结论**：两项均未完成。RFWVVTYPE本机跑满2h外限，采样峰值RSS107.07GiB；VFUNARY1在4090运行1909.141秒后内部600秒SMT超时，6条超时记录均在fdext_regs.sail523行，最长601.807秒，峰值RSS15.52GiB。未触发资源保护，主确认未增加，未修改默认值。探针结束后另一会话已启动并收尾第80轮，保留其新STOP。[探针与证据](agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。

**本批执行方式**：30目标与7组888旧输入均使用同一合并二进制／严格IR／原语配置，atomic Z3／原生default／path-merging／T32／外限7200秒／默认SMT60秒／32GiB单任务scope。scheduler fdfbf6ca默认抗波动，未改其源码；4090优先但持锁，实际37任务全部preston、各一个attempt。短暂RPC超时均恢复至原attempt；完整日志0合并拒绝／0超时。事件常驻已结束，未新启本机isarch或远端轮询；旧证据／monitor保留。

**循环合并版本（历史冻结参照）**：当前本地入口已采用上述合并版；以下保留R9与第83轮当时的来源／资源口径。冻结临时工作树（已不保证存在）（第七轮源码＋第九轮通用除法降宽补丁，已独审）；不采用第八轮General入口。第83轮仅VVMTYPE本机96GiB，其余本批32GiB；单项RSS触线不全停是用户本批例外，不改scheduler通用资源默认。[交付与独审](临时工作树（已不保证存在）)。

**terra监控**：第83轮共50次gpt-6.1-terra只读复核（准备9、实际41），追加monitor-20261112b.log；最终复核18:05:35完成，driver、监控和资源守护均已退出。9项完整日志无SMT超时／panic／Poison／unknown_extern记录，未确认旧attempt为0。实际段65条基础设施审计事件含正常重试／恢复／资源停止，不能当65次任务失败。

**seg／整寄存器修复（2026-11-14，R24单代表在本机原次运行）**：R20两代表均自然2h未完成；R21 VSRE在4623.301秒实际SMT错误、error1。R21 load／R22 load／R23两项被共享control取消，均未满2h，不作性能判断、不重放。R24整寄存器直接坐标模型3825组关系、严格IR78.642秒、MRET8.165秒通过；仅新的VSRE已由daemon派到本机原次运行，旧4 VSRE后态仍待检查。预算不变，无新九项PASS。[报告](agents/pathmerge_remote_20261110/seg-fix-results.md)。

**原语方案（2026-11-13，已接纳本地基线）**：KF1修复后完整29.849秒／6条／0.627GiB；stable_pack的MVVCOMPRESS完整9.363秒／18条／0.876GiB。合并后11目标全部复验，25项按预期结束、888旧输入全部接纳且后态一致；主确认286→298/347（新增12，KF1不重复计数）。该轮采用入口为isarch-primop-abc-v1／严格R5／模型bc5aa9a2，原语内容现已保留在上述整数向量合并版中，Isla本地3779c1b2；冻结R9及他人候选保留，未push或改gitlink，未全347复测。本线controller退出、预约0。[逐项耗时、瓶颈与证据](agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**WMVVTYPE 专线（专线验收完成，已随整数向量并入）**：原独立候选4090完整117.351秒／60条，906库测试通过，定位1912行宽乘法范围证明。其通用补丁已与第84轮重复内容去重，在原语新基线合并后preston复验39.939秒／60条完整；本次新增主确认1。默认SMT60秒、模型标准行为与冻结R9保持，未重复906测试。[专线证据](agents/pathmerge_remote_20261110/wmvv-results.md)；[合并验收](agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**浮点异常候选（验收完成，未并入）**：独立模型0082b1bf仅改IEEE异常文件，sqrt/add/sub/mul/div数学及源码独审、严格新IR、35/327/8860 helper通过；两版五向量均SMT失败。R2七旧FP均完成、32旧样本全部接纳且后态一致，F_BIN_RM_TYPE_S因一次合并拒绝生成24→25条；继承框架失败未改。不建议累计补丁整体并入，集成R9保持不变。[数据、范围与建议](agents/pathmerge_remote_20261110/fpexc-results.md)。

**汇合点条件候选（fflags R10旧输入714全过，首目标失联，未并入）**：六回归完整、714全部接纳且后态一致；TDD28/库940/原缺IR七/fmt/release/独审过。五目标交现有daemon后仅RFW/4090实际启动，末次约695秒无SMT错误、RSS至少40.9GiB，之后SSH失联，结束UNKNOWN；本线单job取消，daemon按基础设施策略自行退出，另四目标未启动。旧监督3786614/isarch3786618是否退出未确认，不重放、不自行起controller；五目标与18附测未验收，不改CURRENT。[报告](agents/pathmerge_remote_20261110/fflags-isla-report.md)。

**延迟Z3作用域PMP=2补验（2026-11-17，已收尾）**：原30秒逐路径预算下需放宽墙钟才能进入resident；关闭侧两输入判定完成，开启侧在resident触发32GiB scope OOM。已按停止条件停，不升档、不改源码；双方后态一致仍未验证，后续先处理resident内存。6项全退出，无本路在途。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域-pmp2-judge)。

**待办**

- [ ] 全符号基础配置已合入（Isla 78a2f132/a9c1181a/T2的56bae3f2，说明[fullsym-base-config.md](agents/pathmerge_remote_20261110/fullsym-base-config.md)）。33项重跑：1过/19超时/13错（[结果](agents/pathmerge_remote_20261110/fullsym-rerun33-results.md)，热点 fdext_regs.sail:523、softfloat_symbolic.sail:27）。T2实测基础配置下LOAD/STORE也超时（PMP检查pmpCheck占根成本59–76%，非对齐终态CheckSat单次60s超时触发panic，见 agents/fuzz_strategy_20261112/exp/fullsym-plat/result.md），超时攻坚优先处理PMP检查与非对齐终态求解。
- [ ] 前态全符号化（香山参数已查，见 agents/pathmerge_remote_20261110/xiangshan-platform-params.md）：取得（含内存分布/PMA）与CLINT/vl/TLB调查结果→Codex做全局基础配置＋clause级override机制→先试跑一两个简单clause验证配置可用→重跑未确认33项（新版 4c3557c4 二进制已在数据盘稳定目录，经 append_queue 进常驻daemon）→超时攻坚→攻坚结束后全量重跑347项并重点对比此前结果→更新 docs/baseline-314.md。
- [ ] 常驻daemon（PID见 sched_ctl status）：用户已注释掉preston max_jobs，改动未提交；queue-status.json 把执行出错的任务误标为 cancelled，需修；T2 的 fullsym3e/fullsym4 任务与T1共用该daemon，取消时别误伤。
- [ ] 全符号 LOAD/STORE 超时攻坚（T2 于 2026-11-16 移交本话题，[移交说明](agents/fuzz_strategy_20261112/exp/fullsym-timeout/handover-to-main.md)）：**目标是前态全符号下 LOAD、STORE 都在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG**，不关特性、不减条目、不改模型写法，只靠 Isla 通用机制。两路成果已决定合成一条线（用户 2026-11-16）：分段合并＋出口活跃性修补＋查询去重＋可关闭诊断，开发分支 `fix/fullsym-segment-dedup-20261116`（e37858ba，之前说的“纯分段/叠加”两个版本只是同一条线的前后两步，不再分开评估）。进行中：Codex（同一会话续接）先把 `isarch`（含去重与内存分账）合进该分支并解冲突，使其成为 isarch 的严格超集，随后按短测阶梯接着优化——查清 STORE 分段后合并/终态偏低与 RSS 斜率升高的原因，扩展非 End 汇合点和嵌套区域，直到 LOAD/STORE 能收敛并长跑、judge 抽查。简报见 [brief-merge-iterate.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-merge-iterate.md)，结果追加在 [iter/result.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。其余 8 个失败候选（undo、A–E 等）的工作树保留待逐个取舍；共享 daemon 必须带 --continue-on-timeout --continue-on-error，提交队列项前确认输入齐全。
  - **2026-11-17 最新进展**：按真实每clause≤2h目标量现有最佳组合（26f76c97见证快路，其他实验关），放弃2分钟64轮代理门槛。T32 STORE5/10m到26/32轮、LOAD10m到33轮，未观察完整64收尾；单调用64轮SMT外推约90–172分钟，非实测且未含其他调用，不能签2h达标。单成功架构路径PMP1–18次，完整clause路径／重算因子未闭合。3项已退出、无新优化／源码变更；详见[当前状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。
  - **PMP 开启样本的验证**（原先全是 PMP 关闭输入）：全 64 项探索跑不完，故用测试专用小配置（PMP 数量缩小、条目仍符号）做差分。合并侧已接纳 5 份 PMP 开启样本（L=1→访问异常，L=0→成功），一份 SB 样本局部双向逐字段一致；完整差分与分段路径尚未覆盖（步数预算入口已加，提交 `ae69da1c`，默认不变）。结果 [pmp-small-diff-result.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmp-small-diff-result.md)。
  - 开发线：`fix/fullsym-segment-dedup-20261116`（当前 1d0f0f62，含默认关闭的见证／局部诊断／布尔证明预算、分段＋去重＋诊断＋逐轮收敛＋配置化寄存器事件过滤）；PMP 验证线 `fix/pmp-judge-samples-20261117`（ae69da1c）。均未合入 isarch、未 push。
- [ ] 超时攻坚（触发条件：T2 的 fullsym4-load-opt 相关分支合入主线）：开 Codex，对仍超时的 clause 分组分类，查清每组超时的具体位置和原因；在 Codex 独立工作树里跑、改、再跑，迭代到都能在规定时间内完成。若理论上有问题或极难压进时限，Codex 向用户陈述原因并说明改不了／实现不了，由用户决定。需在全符号配置下进行，避免为旧具体化配置优化。
- [ ] 清理：旧整数向量验收与集成运行的临时工作树（含基线二进制与IR、约17GiB进度数据）在确认无任务引用后删除；/data1已约98%，需持续留意。
- [ ] 等T2通知：通用path merge（4c3557c4）跨版本全域等价抽检（3e）结论，发现语义问题要重跑。
- [ ] fflags五目标（RFWVVTYPE曾在4090 UNKNOWN且内存限制被覆盖为256GiB、原因未知；旧远端进程是否退出未确认）与seg九项、VISG：全部按全符号配置重新排，不沿用旧手工任务。
- [ ] 依据[异常算法候选结果](agents/pathmerge_remote_20261110/fpexc-results.md)决定后续：R2最终VF超时已从VSQRT移到VREC7，归约仍难解；五向量均未完成，不建议累计补丁整体并入。候选未改集成／冻结二进制，默认SMT60秒不变。
- [ ] IR 与模型：softfloat 函数体（来自 sail-riscv d79d8b32）、`get_16_random_bits` 改模型侧 `$ifdef SYMBOLIC`、LOAD_FP 的 `word_width` 约束（isla-sail），已在 IR 重新生成中落地的部分与未落地的部分待核对后写在这里。
- [ ] 提交整理：集成树 临时工作树（已不保证存在） 的未提交改动（延迟解析工具链、查询分流、无用格式化删除等）经 review 后分块提交；根仓 scheduler 与 `remote-run` skill 改动同样待提交。合并到 master 和子模块 gitlink 先问用户。
- [ ] 全部完成后：更新 `specs/TODOs.md`、`docs/RESULTS.md`、`agents/findings.md`，向用户出最终报告。

**进行中的会话**（会话结束要在这里更新或删除）

| 会话 | 做什么 | 可写范围 |
| --- | --- | --- |

**待用户决定**：第79轮单次SMT默认值是否推广仍由Claude与用户决定。第83轮未完成整数向量已由第84轮全部补齐；旧STOP及资源／环境失败证据保留。

**2026-11-17 区域预算候选收尾**：96549e16独立树完成TOML/CLI，默认8192、-1关闭；118区域/14去重义务等有限验证通过。LOAD/PMP=0短档与2分钟均未触发StepBudget，真实热点收益/完整DAG未验收；8请求执行退出确认，无在途，不提交/合并/push。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域预算可配置-1-关闭)。

## T2 fuzzing 策略探索

独立分支 `2edce019` 已完成限定验收，尚未合入。六处 P1 和显式 SEW P2 已还原，`assert_nfields` 因四条段访存的负长度 panic 保留。最终 IR 的五个目标共 9 组样本逐字段一致，3 项原生单测及严格 VVTYPE 绑定通过。LOAD/STORE 自由符号短窗仍退化，无 SMT 早退。107 个执行已确认退出，另 3 个在启动前取消。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原)

**字段权重候选待统一审查／合并（2026-11-18）**：TOML字段权重与可选均匀子集完成，旧默认兼容；6＋14项与release通过，六组短测894有效例未显示替换默认的覆盖优势。所有本轮任务退出，按brief未提交。[交付](agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md)。

**每轮耗时归因（2026-11-17，已收尾）**：STORE 30秒同二进制/T32/4090，native scope占增长65%（尾段53%）；CPU样本定位Z3 push的内部化/位爆破，非check。分账残余11%，保存点克隆增长3%；达到停止门槛，不追加LOAD/2分钟、不实施方案。2项全退出，诊断未提交。[证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#每轮耗时归因)。

**死臂候选2分钟对照（2026-11-17，已收尾）**：同二进制4项T32/4090、2m/130s/3m全部退出；候选LOAD/STORE均52轮，目标出口/完整64轮提交0。零查询单轮成本随轮号增长，RSS约8GiB；未到出口，目标下游未知，不升5/10分钟。默认关闭日志未提交，未干预条目数诊断/C原型。[证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2-分钟对照)。

**常量假断言死臂（2026-11-17，已按停止条件收尾）**：默认关闭候选完成T1–T4及111/14项回归；完整配置30秒仍无64轮提交，不升级。pmp2候选judge未完成，语义门与目标下游查询分布尚未验证；9项任务全退出、无本路在途，未提交/合并/push。[当前状态](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。

**scheduler 指定节点（2026-11-16，代码已合入）**：`a14ed548` 支持队列项 `nodes:["preston"]`，白名单无余量时等待、不外派；13项新测试及相关回归共74项通过，临时工作树和分支已删，未push。共享daemon已于2026-11-16重启，功能已生效。[交付记录](agents/fuzz_strategy_20261112/exp/sched-nodepin/result.md)。

**PMA 第1、2步（2026-11-15，已合入）**：Isla `isarch@1205968e`，只保留 `[[pma_regions]]`，atomic／backing 为同表可选元数据；解析、编码和符号 size 初始化已归 RISC-V target。旧九段编码逐字段一致，44项定向、fmt、独立release及真实配置启动通过；审查修正通用枚举夹具的模型名残留及过时注释，无未关闭的合入阻塞。PMA 工作树已删除，其他工作树保留；第3–6步禁区与Sail模型缺口未实施，不push。[合入报告](agents/fuzz_strategy_20261112/exp/pma-target/impl-merge-1-result.md)。

**第4块计时诊断（2026-11-15，已合入）**：Isla `isarch@2542b1f5`，父gitlink随本轮更新。计时2项、诊断6项及诊断模块5项（重叠，共8项不同测试）、fmt和独立release通过；本轮未发现新阻塞问题，无新增源码修复。区域外求解是最大共同成本，区域内最大浪费为 `step_budget`；通用查询复用实验负收益已撤回，只合入诊断。计时工作树已在保存小证据后删除，消融及其他工作树保留；不push。[合入报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-4-result.md)。以下第3步版本与未提交说明保留其历史范围。

**T1 基础配置实测（2026-11-15，进行中）**：直接用 `isla/configs/riscv64_xiangshan_fullsym.toml`，LOAD／STORE 两小时内都没跑完（外限 122 分钟，约 7324 秒，退出 124，无完整 DAG，RSS 峰值 7.8／9.1 GiB，无 OOM）；旧简化平台 STORE 3271 秒完整。逐项归因（非对齐／PMP／CLINT 等）和 CLINT 禁区对照进行中，最终数字出来后通知 T1。[实时报告](agents/fuzz_strategy_20261112/exp/fullsym-plat/result.md)。

**原子相关特性（2026-11-15，A/B 已实施，待用户 review）**：独立分支 `feat/atomic-20261115`（父仓库 `c0eb94d5`，sail-riscv `f84f95a6`，isla `d0ff6033`；工作树 `.worktree/atomic-20261115`），**不合主线、不 push，由用户手工 review**；子模块提交仅在本地。A 块（AMO 按区域 atomic 级别报 cause 7、SC 写回保留类型）与 B 块（reservation 符号化：有效位+地址，香山按 64 字节块比较，`ISLA_RESERVATION=true` 选用，默认不变）已完成并重新生成严格 IR；单指令 SC 三类前态与 10 份新样本 judge 通过。**C 块（testcase 前置 `lr`）未做**，只有缺口说明；旧分页 corpus 回归 90 秒未跑完（不算通过），C++ 模拟器、emu、RV32 未验。详见 `.worktree/atomic-20261115/agents/fuzz_strategy_20261112/exp/pma-target/impl-atomic-result.md`。非对齐相关（拆分前区域检查、PBMT 传播）按用户 2026-11-15 决定并入全符号主线，不在此分支。

**消融实验（2026-11-16，v3正式运行中）**：共同硬件输入域已实现；两探针各128/128 judge及L1通过，两子句／两初值四臂小跑64有效例完成，四组首请求逐字段一致（40三方一致、24差分不一致，无新重放签名候选，R-XS-001为case0）。正式32000例已冻结并提交，每任务12h；节点：LOAD/42在4090、LOAD/314159在preston运行，两个STORE排队且都钉4090（用户要求少放preston）；Codex会话已因内容过滤误报停止，实验靠scheduler继续，跑完再取数据；结果待完成。旧数据不混入，不提交／合并。[状态与证据](agents/fuzz_strategy_20261112/exp/ablation/status.md)。

**目标**：在 T1 已跑完的符号执行结果（corpus entry 的来源）上，探索 fuzzing 的做法和策略。术语遵循 [AGENTS.md](AGENTS.md) 的 corpus / corpus entry。

**已定（2026-11-12 用户）**：变异的本质是在符号执行解空间里取点，不是“挑字段改”；用 MPRV+MPP／MRET 设置符号特权级是实现手段，不是要放宽的限制；多指令序列支持搁置；ground truth 清单等 campaign 结果出来再议；先解决会阻塞实验的已知问题，汇报从简。

**现状**：
- 通用合并四块及v13已审查合入Isla `isarch@4c3557c4`，父gitlink随本轮文档更新；111项定向测试、fmt和release通过。第3d冻结候选LOAD45.98分钟／STORE17.15分钟均complete且各3/3 judge通过；3a LOAD触发32GiB RSS保护，跨节点不算纯加速比，基线STORE交叉judge未完成。3e仍用原二进制，工作树保留，不push。此前各块“未提交”及短预算未完成记录只代表当时状态。[合并报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-3-result.md)。
- **全符号 LOAD/STORE 缓存生成（2026-11-14）**：超时根因是 path merge 大量失败（80% 为 incompatible_state）造成重复求解，路径数本身并无证据说明真有那么多。Isla 通用改动（不含任何 RISC-V 名字）在工作树 `.worktree/isla-genmerge-20261114`：合并诊断（`--merge-diagnostics`，默认关）、符号下标 union 向量更新不再逐下标拆路径、活跃性改用常量剪枝图（3b）、读条件改共享定义（3c）。3d 实测：3c 全符号 LOAD 46 分钟、STORE 17 分钟，各 3/3 抽查 judge 通过；3a LOAD 触发 32GiB 内存保护，STORE 84 分钟；节点不同，不作纯加速比。[3d 报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3d-result.md)。方案见 [plan-generic.md](agents/fuzz_strategy_20261112/exp/fullsym-diag/plan-generic.md)。
- 上述改动的 review+合并由 Codex 进行中（简报 [brief-merge-3.md](agents/fuzz_strategy_20261112/exp/fullsym-diag/brief-merge-3.md)）；3c 对 3a 的等价性人工抽检（≥30 份样本、反向 judge、读 3b/3c diff、专查 3a 记录缺 `mip` 是记录差异还是语义问题）进行中（[brief-impl-3e.md](agents/fuzz_strategy_20261112/exp/fullsym-diag/brief-impl-3e.md)）。
- 此前第2块 E-cfg LOAD 语义补验已完成（旧 582/582 被新 DAG 接纳、新 71/71 双向 judge 通过；146 条路径口径已作废）：[报告](agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-result.md)。
- cache-fuzz E-cfg限定缓存检查完成：LOAD582类／STORE584类现场、缓存和judge身份一致，初始corpus全部认证，各50/50 mutant认证；4090复用corpus加载／认证完成。两缓存保留来源68条排除区错误、均partial，全开方向不再重跑。未Git提交。[报告](agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)。
- 原 `cache/` 轮次收尾：两份快照各 148 条路径、errors=68、partial；LOAD 本机／4090 的 12 个检查输入一致，STORE 现场／缓存均因路径身份变化认证失败。全类一致性未验证，未改 Rust，不作为 v2 全符号验收。[报告](agents/fuzz_strategy_20261112/exp/cache/result.md)。
- 缓存 v2 在准备阶段按 brief 停止：已有双格式读写与跳过探索，但读后只能认证已有 corpus，缺少从缓存独立枚举初始 corpus 的入口；需要改 Rust，本轮未实现、未启动 LOAD/STORE 探索或远端验证。[报告与最小方案](agents/fuzz_strategy_20261112/exp/cache-v2/result.md)。
- 求解时给没约束的值取随机（Z3 `sat.phase=random` 加 Isla 对完全无约束变量填值，种子可复现，不传选项行为不变）：Codex 已做完，在 临时工作树（已不保证存在），未审查未提交；Sv39 LOAD/STORE 数据寄存器非零率 0%→100%，judge 接纳 100%。
- XiangShan 本地已更新到 511ca530d 并打上 #6903 的移植（用户 fork `msuadOf/XiangShan` 分支 `fix-tlb-pf-over-ppn-af`，提交 3f20ac89e），clang 构建 `EMU_THREADS=4`；已知问题 R-XS-001 不再触发（12 个样本修复版 12/12 通过，基线版 12/12 分歧）。基线版与旧版 emu 已备份在 `difftest-xiangshan/emu-*`。
- agy carbon 反馈信号研究报告已出（[报告](agents/fuzz_strategy_20261112/ideas/out-carbon-feedback.md)）：`[PERF ]` 22,593 个计数器和 27 类 Difftest 探针不重编即可用；它认为 X3 的“类内无区分”是样本偏差，待验证。
- 实验 E1 已完成（[结果](agents/fuzz_strategy_20261112/exp/e1/result.md)）：4KB 叶页类的页表计数器 100% 非零，重复 40/40 一致，排除总周期混杂后 59% 的同类输入组仍有页表事件分化（样本 x1 固定、94% 为异常用例，只限这批样本）；E2（放开 x1 取点对比，Codex）进行中；E3（双指令）因缺序列支持搁置。
- 大规模 campaign 已完成：Sv39 LOAD/STORE 与 Sv48 LOAD 各 1000 agree；Sv48 STORE 998 agree、2 次远端超时，本机独立重放 2/2 agree。正式分歧及 R-XS-001 均为 0；冒烟各 50/50、public-4090server 等价性 20/20。配置修正、历史失败、并发偏差与模型探索 partial 均见 [报告](agents/rust_testcase_20261112/campaign-20261112/report.md)。

**待办**

- [ ] 3e 抽检结果出来后向用户汇报，其中 `mip` 缺失须明确归类为正确性问题或记录差异；若发现语义问题先修再合。
- [ ] review+合并完成后：通知主 agent（T1）停掉当前在跑的任务，用更新后的 path merge 把未确认能在 2h 内跑完的 clause 重跑，优先从没跑过的（用户 2026-11-14 指令）。
- [ ] 依据逐区域计时决定后续通用优化：优先区域外求解和 `step_budget`；保护性拒绝不放宽，已撤回的查询实验不重复推广。
- [ ] 物理内存真实分布核对（`exp/physmap`，进行中）：用户要求求解出的物理地址符合香山真实内存分布、CLINT 纳入；据结果定 Sail pma_regions 并同步 T1。TLB 初态非空（构造 testcase 近似还原）非优先项，全符号化差不多后再做。
- [ ] 原子特性独立分支 `feat/atomic-20261115`（Codex 实施中，简报 [brief-atomic.md](agents/fuzz_strategy_20261112/exp/pma-target/brief-atomic.md)）：Sail AMO 权限＋SC 修复、reservation 符号化、testcase 前置 LR；不合主线，完成后交用户手工 review。
- [ ] CLINT 禁区及相关措施（excluded 内存区域加 `plat_clint_size=0`、testcase 层过滤 MMIO／空洞物理地址）：用户 2026-11-15 决定在全符号化完工并合入主线之后再另作安排。
- [ ] 3e 结束后清理 `.worktree/isla-genmerge-20261114/`。
- [ ] 用全符号缓存导出初始 corpus，做反馈引导 fuzz 的消融（B0/B1/B2/T 各臂）；MMU 计数器响应弱，转向找 LSU/DCache 层信号。
- [ ] E1、E2 出结果后，决定反馈信号怎么用。
- [ ] X2 动态部分（其他 GPR 哨兵检查）重做（Codex 连续断流，可能自己跑）。
- [ ] 随机填值改动的审查与合并：等 T3 的 L2/L3 做完一起 review。


## T3 testcase 生成与差分执行迁到 Rust

**目标**：fuzz 主线只在 Rust isarch 内；现在差分一步由 Rust 拉起 Python worker（`isla/src/isarch/fuzz/difftest.rs`、`isla/tools/fuzz/paging_worker.py`），要把汇编生成、编译、emu 运行、三方判定迁到 Rust（2026-11-12 用户决定）。参考 isla-testgen 的 Rust 写法。

**现状**：L1（Rust 生成汇编、链接脚本并编译，含出口布局检查）已完成并通过 20 个真实样本的金标准、12 项新增测试和 8 组新旧 ELF 实机对照，在 临时工作树（已不保证存在），未审查未提交。步骤 0 结论：高地址（如 0x501e4000000）不能由 ELF 装载（boot 只装载连续紧凑的内存，高地址是启动后写入的 RAM），内存与寄存器初值用“数据表加循环”。L2、L3 进行中。

**待办**

- [ ] L2：Rust 直接启动 emu、超时与进程组清理、日志分类，去掉 Python worker。
- [ ] L3：三方判定与已知问题规则迁到 Rust。
- [ ] L1、L2、L3 和随机填值做完后统一 review，再合并。

## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。

## scheduler 网络恢复候选

独立副本已完成并通过148项测试；增量补丁根仓 --check 通过，根 scheduler 与第82轮未替换。待 Claude 在第82轮结束后合入并复验。详见[报告](agents/pathmerge_remote_20261110/scheduler-resilience-report.md)。


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](agents/pathmerge_remote_20261110/scheduler-hotreload-report.md)。


## scheduler 单任务内存保护

2026-11-13已提交master fdfbf6ca：新run不再因节点20GiB底线全停，RSS／scope OOM仅结束本任务；真实错误及磁盘等规则保留。两远端scope已验证并启用，现有历史run不追溯改写。[报告](agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。






## scheduler 分派跳过不可达节点

2026-11-15已提交master：默认分派前某节点连不上则跳过并记事件，全节点不可达时持续等待；在途失联规则不变。30项测试通过，未真实远端断网；常驻 daemon 未重启，下次重启后生效。[状态](agents/sched_skip_unreachable/status.md)。





<!-- pma-semantics-current -->
**2026-11-15 原子／非对齐调查已交付（未实施）**：标准／香山／Sail差异、AMO与SC补全方案及九段配置建议见[报告](agents/fuzz_strategy_20261112/exp/pma-target/semantics.md)；六个本机探针完成，一个MMIO LD有DUT5／NEMU4差异，后两项未跑；不改生产、不提交，无在途任务。

**全符号LOAD／STORE性能仍待解决**：本轮分支11bc6c2b已修终态查询panic与缓存失效边界，55项定向测试及6份定向输入judge通过；冻结候选LOAD／STORE分别在6556.210／3984.245秒触32GiB资源保护，无DAG。最终审查修补后整Clause未复验；下步定位PMP长区域和内存组成。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/result.md)。



## 普通非对齐访问（2026-11-15，已合入本地主线）

Sail `bddb0d29`／Isla `8799be8e`，逆序提前翻译已修复；新严格 IR、32/32 judge 与策略单测通过。原子分支不合入，T1／超时攻坚采用新模型需重生成 IR，消融第一阶段仍冻结旧缓存。既有全符号目录查询问题未修，不push。[合入与影响](agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-merge-result.md)。

**待办（2026-11-16，用户定）**：清理 git 历史里的 IR 中间文件（父仓库、isla 历史中仍有大量 .ir，每份约 15MB）。现在不动；等所有后台任务和 scheduler 队列结束后统一重写历史一次（会改全部提交哈希，做前先向用户确认；保留测试夹具 `ir_cache_assumption.ir`）。


- 2026-11-16 全符号超时：内存分账已提交独立分支9b182bdd，9＋6项定向及release通过；最终64GiB复验待本机准入，LOAD排队30分钟取消且未执行，STORE未投，无遗留进程。[任务状态](agents/fuzz_strategy_20261112/exp/fullsym-timeout/status.md)。

**T2 进展（2026-11-16）**：
- 非对齐（拆分前区域策略＋PBMT 传播）已合入主线（父 `1451b51b`、Sail `bddb0d29`、Isla `8799be8e`）；T1 与采用新模型的超时攻坚需用新 Sail 重新生成 IR，新 IR 在 `output/misalign-merge-20261115/ir-merge/generated/rv64d.ir`，未替换任何冻结输入。
- scheduler 队列项支持 `"nodes":[...]` 指定节点，已合入 master（`a14ed548`）；共享 daemon 未重启，下次重启后才生效。
- 超时攻坚：`fix/fullsym-timeout-20261115@9b182bdd` 未合并；用户已停止约9小时的本机64GiB复验，末次热点及内存数据已只读补取。undo双T16短探针已在约13分钟收尾，预算失败仍约93—95%；不重跑基线，不签性能接纳。[最新结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。
  - **全符号 LOAD/STORE 超时攻坚现状（2026-11-17 晚；逐条历史见 [status-history-20261117.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status-history-20261117.md)，各实验数据见 [iter/result.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）**：
    - 目标未变：前态全符号，LOAD/STORE 每个 ≤2h、无 error/panic/未完成路径，不用 workaround；Isla 保持模型通用。所有候选均默认关闭、未合主线、未 push。
    - **已确立**：①NA4 断言失败路径普通模式本来就丢弃，defer 里常量假断言按死臂（带完整到达守卫的否定）处理；②sys_pmp_grain=10 对照香山 PlatformGrain=12/PMPOffBits=2 成立；③1 分钟 SMT 上限在长测里未执行（实验二进制无 smt-thread-interrupt、命令无 --smt-timeout），按需启用；④defer+死臂零查询展开到第 52 轮/2 分钟，单轮耗时仍线性增长（约 0.04+0.085×轮号 秒），64 轮提交仍 0；⑤PMP 条目 0/2/4：无 clause 完整完成，pt_walk@157/@210、get_X、split_misaligned 是独立阻塞；⑥每轮耗时增长约 65% 来自 Z3_solver_push 触发的内部化/位爆破（无 check 也发生），Frame 克隆/读集合并约 23%，保存点整表克隆约 3%；⑦约束切片离线无收益；⑧C（纯函数摘要）原型在合成 IR 通过，真实 64 轮未做；F 备选。
    - **延迟 Z3 作用域已出结果**（isla 分支 `fix/fullsym-lazy-z3-scope-20261117`@本次提交，开关 `ISLA_REGION_LAZY_Z3_SCOPE=1`，默认关闭，需同时开 defer；[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「延迟 Z3 作用域」）：T1–T5、区域 116、查询/义务 14 通过；30 秒单轮墙钟斜率 STORE/LOAD 下降 43.5%/42.0%，推演内 native scope 降为 0；**2 分钟档首次出现完整 64 轮目标提交 STORE 30 次/LOAD 29 次（关闭侧 0）**，出口检查中位约 24 ms、提交约 150 ms。未解决：①目标提交后下游已返回查询 22–26 秒（STORE），LOAD 无样本；②RSS 峰约 10.4–10.5 GiB（关闭侧 8.8–8.9）；③2 分钟候选剩余增长约 62% 在 Frame 克隆与 state_merge；④PMP=2 两份具体输入开/关两侧都没进 judge，语义未签收；⑤事务测试 `smt_savepoint_restores_model_and_check_state` 在原基线 a286b00c 上同样失败（transaction_tests.rs:189），非本次引入。整 clause 完成、≤2h、DAG 均未达成。
    - **在做（2026-11-17 晚，两个 Codex 并行）**：①PMP=2 judge 语义门（[brief-lazy-pmp2-judge.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-lazy-pmp2-judge.md)，工作树 `.worktree/isla-lazy-z3-scope-20261117`，先查为什么没进 judge，不提交）；②保留值只读调查（[brief-reserved-behavior-solvable.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-reserved-behavior-solvable.md)，会话 `01a1e9d1-f0ed-7160-ae93-233ad180cafd`，报告 reserved-behavior-solvable.md）：reserved_behavior 9 处逐处查手册规定/配置选项/前态与后态能否求出/能否构造 testcase；用户追加（已 steer）：WARL 写入保留值的建模是否与标准一致、LOAD/STORE 相关 internal_error 逐处归类。用户原则：手册明确非法指令→表现为非法指令（可发现硬件漏检），未定义→assert。③整条 clause 运行（[brief-whole-clause-runs.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-whole-clause-runs.md)，用户 2026-11-17 定）：复杂的一条（暂定 STORE）直接跑 2 小时并开全部调试数据；简单的一条（暂定 LOAD）10→30→60 分钟逐级；只回答"PMP 通过后整条 clause 下一个卡哪、占多少"；④三阻塞只读调查（[brief-three-blockers.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-three-blockers.md)，报告 three-blockers.md）：提交后下游慢查询 22–26 秒、pt_walk（sail-riscv/model/sys/vmem.sail:72）预算失败、get_X（core/regs.sail:276-283）/split_misaligned 必需查询被拒，各按"问题/原因/解法"讲清。用户问（待答，见报告）：延迟 Z3 作用域是否对所有区域通用、出口物化成本。
    - **已完成待汇报决定**：保留值/NA4 只读核查 [reserved-values-audit.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/reserved-values-audit.md)。
    - **待用户决定（2026-11-17）**：(1)模型内部异常终态的过滤策略：建议过滤 `Error_internal_error` 与 `Error_reserved_behavior`（后者即手册"保留/未定义"，对应用户原则"未定义→assert 去掉"），保留 `Error_not_implemented` 并报告；做成通用配置 `model_exception_policy`，按异常构造子匹配、不写模型名；现状是 exec.rs:1926-1941/2025-2044 把任何带异常状态的完成路径存为 SailException 进 DAG，只有 ExecError::AssertionFailure 被丢弃（exec.rs:2778）。(2)NA4：G=10 时 Sail 写 A=NA4 得 OFF，香山得 NAPOT（`A==2?3:A`），均合法 WARL，不是 Sail 缺标准行为；若要精确复现香山，让 pmpWriteCfg 可配置成 NAPOT（平台对齐，会影响 PMP 相关结果）。(3)satp 保留值（MODE=1/2）：手册规定写入不支持 MODE 整次无效，真实状态到不了；4 份 DAG 终态来自 `raw/pmp-small-count-20261117` 的 PMP=2 STORE 基线不完整 DAG。
    - **用户原则（2026-11-17）**：手册明确的行为都用 Sail 描述（正常行为、允许的异常如页错误/访问错误都要有）；保留值——手册明确为非法指令的表现为非法指令；手册说未定义的去掉并用 assert 处理。
    - **想法暂存**：①位爆破优化（用户说要考虑）：少触发（即延迟作用域）、让内部化公式更小、Z3 位向量策略/参数调优（未试，无数据）；②每次 Z3 查询前精简约束项（切片离线无收益，晚轮未验证）；③`--smt-timeout` 按需启用需重编 `--features smt-thread-interrupt`；④真实 64 轮单函数 C 摘要先补写入通知、30 秒起步；⑤satp 前态域外状态与同类寄存器字段（mstatus.MPP/SXL/UXL、mtvec.MODE、pmpcfg.A、TLB PTE）见 reserved-values-audit.md A4 清单；⑥未做：satp 终态为何进 DAG 的逐路径回放（只静态读码核对）。
    - **用户要求（2026-11-17）**：Isla 的功能/实验开关不用环境变量，改 TOML 配置或 CLI flag（Makefile 里写 flag 可以）。现有实验开关 `ISLA_REGION_LAZY_Z3_SCOPE`、`ISLA_REGION_DEFER_EXIT_CHECK`、`ISLA_PROBE_ROUND_COST`、`ISLA_PROBE_QUERY_TIMINGS` 等合入前都要改掉；新开关直接做 flag/TOML。
    - **保留值调查结论（[reserved-behavior-solvable.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/reserved-behavior-solvable.md)）**：reserved_behavior 实际 6 处调用（非 9），当前冻结 IR 的六项策略都不是 Fatal，基本不触发；Fatal 终态保存的是抛出点中间状态，不是陷阱后态，不能当"应触发非法指令"的期望。动态 FRM 保留值应保留 Illegal（香山即非法指令）。发现 Sail WARL 缺口：medeleg 位 16 未屏蔽、无 S 时 SPELP 可写、无 F 无 S 时 FS 可写。satp 保留值终态应丢弃（域外）；实现方式（改 Sail 为 assert，或 isarch 按异常构造子配置过滤并分站点统计）待用户定。
    - **2026-11-17 晚 三项结果**：①PMP=2 judge（result.md「延迟 Z3 作用域 PMP=2 judge」）：上次没进 judge 是 `--timeout` 为逐路径预算、judge 要等探索队列清空；关闭侧完成（sample0 未接纳，sample1 接纳一次，147 后态寄存器+内存与历史模型结果逐字段一致），**开启侧在 judge 阶段 OOM（32 GiB，28 GiB 采样），成对语义门未通过**；②三阻塞调查（[three-blockers.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/three-blockers.md)）：提交后慢查询=PMA 范围比较 `core/range_util.sail:22`（调用 `sys/pma.sail:108-114`），PMP=0 旧基线同位置也慢；pt_walk 预算失败=区域 8192 步额度被多层页表+PMA 检查用尽，作废占已结束根区域线程时间 LOAD 18.7%/STORE 16.8%（IR@157/@210/@226=`sys/vmem.sail:104/116/124`）；必需查询被拒=`get_X`（`core/regs.sail:283`）/`split_misaligned`（`sys/vmem_utils.sail:87`），仅约 1% 作废成本；③整条 clause 运行（[result.md「整条 clause 运行」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）：STORE/LOAD 各完成 32 次 PMP 64 轮提交，**下一个主瓶颈是 PMP 之后的 PMA `range_subset` 真实查询（STORE 31 次中位 65.6 秒最大 117 秒，LOAD 27 次中位 47.5 秒），已返回查询的墙钟并集占窗口 49–55%**；STORE 226 秒触 32 GiB OOM（RSS 约 13 GiB/2 分钟线性增），LOAD 178 秒数据够取消；正常终态 0，无完整 DAG。
    - **在做**：PMA 范围查询重放（[brief-pma-query-replay.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-pma-query-replay.md)，工作树 `.worktree/isla-pma-query-20261117`，分支 `fix/fullsym-pma-query-20261117`，基于 lazy-z3-scope@96549e16）：导出慢查询、离线重放拆开内部化/搜索/PMP 前缀贡献。**待解**：开启侧 judge OOM（RSS 内存增长，STORE 2h 目标的首要风险）；pt_walk 预算失败；satp 保留值丢弃方案待用户定。
    - **2026-11-17 深夜 用户新决定与新派任务（并行，均后台 Codex）**：①PMP=0 时 PMA 慢查询（`range_subset`）要查清那 20 多秒来自哪（已 steer 进 PMA 查询重放任务，必须同时取 PMP=0 的导出）；②模型异常终态过滤（[brief-model-exc-filter.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-model-exc-filter.md)，工作树 `.worktree/isla-model-exc-filter-20261117`，分支 `fix/model-exception-filter-20261117`，基于 isarch@96c41a82，独立于实验分支）：用户选方案一——TOML/flag 开关，开启后 `Error_internal_error` 与 `Error_reserved_behavior`（含保留值/保留行为）全部过滤，按出处统计，不用环境变量；`not_implemented` 默认保留；③Sail 分级修改（[brief-sail-reserved-classify.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-sail-reserved-classify.md)，工作树 `.worktree/sail-reserved-classify-20261117`，分支 `fix/sail-reserved-classify-20261117`，基于 sail-riscv@bddb0d29）：用户选方案二作为并行线——A 非法指令/B assert/C WARL/D 未实现 分级，先落 satp.MODE 的 assert、medeleg 位16、SPELP 等无争议项，其余出清单；不重生成 IR；④STORE 64 GiB 本机已收尾（[本机报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#store-64gib-整条运行本机)）：T32／程序7200s／外限7500s，实际一次在scope181.767s OOM、scheduler188.841s退出；32次PMP64提交、正常0／异常9、无DAG，无本路在途，未改源码／基础配置、不提交；⑤Angr 式"以基本块为单位合并"与"不用 SMT 的纯符号执行构造 DAG"可行性只读评估（[brief-angr-solverfree-eval.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-angr-solverfree-eval.md)，用户想法：块内指令不计预算、到汇合点直接合并；循环有界所以不开求解器也能完成）。
    - **2026-11-17 深夜 结果**：①Angr/无求解器评估（[angr-solverfree-eval.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/angr-solverfree-eval.md)）：Isla 已有最近汇合点/嵌套/内层先合并，改按基本块计预算不能自然解决 pt_walk 作废（一次外层尝试跨多层递归共享 8192 步，外层失败撤销内层成果；缺的是能保留已完成工作的提交边界）；无求解器思路对有限展开程序成立，但不能直接关 Z3（安全窄化 get_X/split_misaligned、乐观断言错误域、见证与 judge 仍需求解；创建表达式本身仍用 Z3 AST）；建议顺序：保留延迟作用域→弄清 PMA 两类查询→**先试关闭可选布尔恒值证明（range_subset 即此类）**→通用范围推理→局部可提交分段→纯函数摘要 C；最小实验需新增两个通用 flag/TOML（关分支可行性检查、关可选恒值证明）；②STORE 64 GiB（本机 public-Super-Server，247 GiB 物理内存；4090 仅 62.46 GiB 放不下 64 GiB，上次预检即停）：**约 125 秒触 64 GiB、182 秒 OOM**，PMP 64 轮提交 32 次，正常终态 0、无完整 DAG；RSS 在 PMA 查询阶段加速增长（75–95 秒约 75 GiB/分钟），`--memory-stats` 的活动帧+checkpoint+solver 容器等逻辑类别合计仅约 3 GiB，主体内存疑为 Z3 内部（未被分账，推测：首次真实 check 把 64 轮 PMP 前缀一次性内部化/位爆破，32 线程各一份；待 PMA 查询重放验证）。**结论：内存是比时间更早的硬阻塞，放大上限不解决问题。**
    - **2026-11-17 深夜 用户新决定**：①8192 步区域预算做成可配置，**-1 关闭**（[brief-no-budget.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-no-budget.md)，工作树 `.worktree/isla-no-budget-20261117`，分支 `fix/fullsym-no-budget-20261117`，基于 lazy-z3-scope@96549e16，Codex 在做）；②"每个汇合点立即自底向上合并"同意去试，**等预算 -1 完成后**从 no-budget 分支再派生分支实现（尚未开始）；③**无 SMT 生成 DAG**（用户觉得有意思，要做）：全局开关（TOML/flag，不用环境变量）+ 阶段 1 两个单变量开关（关分支可行性检查、关可选布尔恒值证明），产物标记 uncertified，不当验收（[brief-no-smt.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-no-smt.md)，工作树 `.worktree/isla-no-smt-20261117`，分支 `fix/fullsym-no-smt-20261117`，基于 lazy-z3-scope@96549e16，与 no-budget 为兄弟分支，Codex 在做，实验用本机 64 GiB scope）；④**Sail 分级修改工作树 `.worktree/sail-reserved-classify-20261117`（分支 fix/sail-reserved-classify-20261117）：先留在工作树，不要合并，等用户审核**；⑤大内存实验只能在本机（`public-Super-Server`，247 GiB），4090 仅 62.46 GiB。
    - **Sail 分级修改已完成待用户审核**（分支 `fix/sail-reserved-classify-20261117`@1b0d520e，工作树 `.worktree/sail-reserved-classify-20261117`，**不合并**；[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/sail-reserved-classify.md)）：分类清单定稿（A 非法指令/B assert/C WARL/D 未实现，约 30 处）；已落四项：`sys/vmem.sail:214` satp 保留 MODE 的 internal_error→`assert(false)`、`medeleg` 位 16 只读零、`SPELP` 无 S 时只读零、无 F 无 S 时 FS 只读零；Sail 编译、7 项单测、14 项定向检查通过；**未重生成 IR、未跑 isarch**。其余（六处 reserved_behavior、H 扩展 internal_error→not_implemented、Bare 且其余字段非零的 UNSPECIFIED 等）只出清单待确认。注意：模型改动后 Isla 用的 IR 需重新生成才生效。
    - **模型异常终态过滤已完成**（**已于 2026-11-17 快进合入 isla `isarch`@dbfc6e70，父仓库 gitlink ddc7c712，未 push，工作树与分支已删**；[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「模型异常终态过滤」）：默认关闭；TOML `[execution_limits] filter_model_exceptions = ["Error_internal_error","Error_reserved_behavior"]` 或 CLI `--filter-model-exception <构造子>`（可多次，CLI 覆盖 TOML），按完整构造子名匹配，`Error_not_implemented` 仅显式列入才过滤；被排除终态不进 DAG/样本/judge；summary 与 `[MODEL_EXCEPTION_FILTER]` 输出按"构造子+完整消息"计数；缓存读回同样过滤（旧 schema=3 可读）。合成 IR 五场景、真实 PMP=2 缓存读回通过（4 份 satp 终态全过滤，`sys/vmem.sail:214` 计数 4，41 条执行超时保留）。
    - **合并准则（用户 2026-11-17）**：只因"开关仍是环境变量"而没合并、且无其他异议的分支，把环境变量改成 flag/TOML 后合并。符合者：分段＋去重＋defer/死臂线（`fix/fullsym-segment-dedup-20261116`@a286b00c）→ 正在做（[brief-segdedup-flags-merge.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-segdedup-flags-merge.md)，工作树 `.worktree/isla-segdedup-flags-20261117`，分支 `merge/segdedup-flags-20261117`；先合 isarch、清点本分支新增环境变量、转 TOML/flag、默认行为不变、回归+小配置 judge；通过后由 Claude 快进合入 isarch 并更新 gitlink）。不符合：延迟 Z3 作用域线（开启侧 judge OOM，语义未签收）及其派生分支，将来集成时再转开关。已合入：模型异常终态过滤（isarch@dbfc6e70）。
    - **步数预算 -1 已完成**（分支 `fix/fullsym-no-budget-20261117`@本次提交，未合入；[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「区域预算可配置（-1 关闭）」）：TOML `[execution_limits] region_step_budget = -1` / `--region-step-budget=-1`，默认 8192 不变，0/其它负数报错；-1 同时关闭共享预算和逐轮独立预算；合成 IR 验证长区域默认拒绝、-1 合并且与逐路径枚举等价；区域 118、去重/义务 14 通过。**真实 LOAD 30 秒/2 分钟（延迟作用域候选）均未出现 StepBudget 耗尽，无法证实性能收益**（旧基线上 pt_walk@157 的预算失败在 defer 候选窗口里没有重现）；因此"每个汇合点立即合并"实验的动机（预算作废）在当前候选下被弱化，待用户定是否仍做。
    - **PMA 查询重放已完成**（分支 `fix/fullsym-pma-query-20261117`@ef1fc4e1，未合入；[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「PMA 范围查询重放」）：新增默认关闭的慢查询导出（`--slow-query-dump-dir/--slow-query-threshold/--slow-query-dump-limit`）；47 份导出。**PMP 开**：PMA 比较的完整离线 check 约 10–13 秒，CPU 采样 84–86% 在搜索、10–12% 内部化/位爆破；删掉 65 条 PMP 来源断言后降到 0.013 秒；变量连通分量切片只快约 2 倍（83→66 条）；Z3 参数（bv.solver/phase_selection）无收益。**PMP=0**：同位置查询仍带页表转换/PTE/内存读/PMA 前缀（56–59 条断言，PMP 依赖 0），**原进程 34.054/10.838 秒，干净进程重放仅 0.48/0.27 秒（约 70 倍差距，未归因）**。派出"原进程与离线差距"诊断（[brief-pma-inprocess-gap.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-pma-inprocess-gap.md)：线程 CPU 时间对照、32 线程并发/内存压力/分配器/solver 增量状态重放）。
    - **汇合点立即合并（2026-11-18 用户同意去试，Codex 新开）**：[brief-eager-join.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-eager-join.md)，工作树 `.worktree/isla-eager-join-20261118`，分支 `fix/fullsym-eager-join-20261118`，基于 no-budget@8c2aef57。动机改为"区域被拒/回滚时内层已完成合并成果被一并撤销"（已结束根区域里 solver_unknown 35、region_escaped 81 等），不再只盯步数预算；先只读设计（大范围重构则停下等用户），再 TDD 默认关闭开关，LOAD/STORE 开关对照与 PMP=2 judge。
    - **可合并性盘点（2026-11-18）**：isarch 已含模型异常过滤。现无可立即合并的分支：no-budget（8c2aef57）与 pma-query（ef1fc4e1）都叠在延迟作用域线上（lazy 开关仍是环境变量、开启侧 judge OOM），要等分段去重线（`merge/segdedup-flags-20261117`，环境变量改 flag/TOML 中）合入 isarch 后，把 no-budget 与 pma-query 各自的提交 cherry-pick/rebase 到新 isarch 再合；Sail 分级（1b0d520e）等用户审核；`fix/pmp-judge-samples-20261117`@ae69da1c 含"配置区域推演步数预算"，**与 no-budget 的 region_step_budget 功能重叠，合并时要二选一/对齐**。
    - **延迟作用域语义签收（2026-11-18，第二次完成）**：[15分钟窗口结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收第二次15-分钟窗口)：原冻结96549e16、本机T32/96GiB单次403.234s完成judge，sample0未接纳、sample1唯一接纳，147后态寄存器及内存/返回同关闭侧与历史模型，guard_unique/post_unique为真；有限两输入签收PASS，scope峰68.816GiB/OOM0。本任务已退出无残留；探索仍partial/394路径超时，完整DAG/全域等价未验证，首次报告保留。lazy开关转flag/TOML及合并另做，本轮无源码或Git写操作。
    - **2026-11-18 合并进展**：①分段＋去重＋defer/死臂线**已合入 isla `isarch`@4ad4cc2f**（16 项环境变量迁移为 `[execution_limits.region_options]` TOML＋CLI；默认输出逐字节一致；区域 111、去重/义务 14 通过，exec 7 项缺 `rv64d.ir` 既有失败不变；父仓库 gitlink b826f68d，未 push）。**遗留**：该分支上 PMP=2 judge 复验在 310 秒窗口内仍在探索（本机多任务争用），未进入 judge——合并是机械迁移＋默认行为一致，judge 复验另排；工作树 `.worktree/isla-segdedup-flags-20261117` 与分支 `merge/segdedup-flags-20261117` 暂留（延迟作用域等派生分支以 `fix/fullsym-segment-dedup-20261116`@a286b00c 为基线，将来要 rebase 到新 isarch）。②汇合点立即合并：Codex 做完只读设计即停——保留内层成果需要新增"已验证片段＋前沿集合"的提交/恢复契约（改事务语义），触发简报停止条件，**未实施**，等用户定是否授权（[result.md「汇合点立即合并」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）。③预算 -1 与慢查询导出移植到新 isarch（`cherry-pick` 在 config.rs/测试/isarch_main.rs 冲突）：Codex 在 `.worktree/isla-budget-slowdump-20261118`（分支 `merge/budget-slowdump-20261118`，基于 isarch@4ad4cc2f）做，并对齐与 `ae69da1c` 重叠的预算配置（[brief-port-budget-slowdump.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-port-budget-slowdump.md)）。
    - **预算 -1 与慢查询导出已合入 isarch**（2026-11-18，isarch@e2a2fe08，两个干净提交 448f6416、e2a2fe08；父仓库 gitlink b4b4ddd1，未 push；[移植报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「预算与慢查询导出移植到 isarch」）：区域 113 通过/5 忽略、去重/义务 14、转储 7；默认输出逐字节一致；未带延迟作用域。对外预算配置项只有 `[execution_limits] region_step_budget`（缺省 8192，-1 关闭，0/其它负数报错）。**与 `fix/pmp-judge-samples-20261117`@ae69da1c 的差异**：该分支 DTO 为 `Option<usize>`、0 合法/-1 非法、无 CLI、无关闭语义；合并时依赖配置 0 的测试需改用内部测试接口，不能直接合入其类型/零值规则（未合入）。工作树 `isla-bsd-clean/budget-slowdump/segdedup-flags` 与分支 `merge/*` 已删。注意：`fix/fullsym-no-budget-20261117`、`fix/fullsym-pma-query-20261117`、`fix/fullsym-lazy-z3-scope-20261117`、`fix/fullsym-no-smt-20261117`、`fix/fullsym-eager-join-20261118` 仍基于旧 segment-dedup@a286b00c 线，其中预算/慢查询提交已被 isarch 的移植版取代，后续 rebase 时丢弃重复。
    - **延迟作用域语义签收 PASS（有限范围，2026-11-18）**（[result.md「延迟作用域语义签收（第二次，15 分钟窗口）」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）：本机 96 GiB scope、15 分钟窗口，开启侧 sample0 未接纳、sample1 唯一接纳，148 前态/147 后态寄存器、内存、终态、返回结果与关闭侧及历史模型逐字段一致；范围仅限本窗口完成探索的 2810 条路径，探索仍 partial（394 条逐路径超时、3 条模型异常），**不签全域等价/完整 DAG**。**judge 阶段本机内存峰值 68.8 GiB（4090 仅 62.46 GiB 放不下）**，探索 332.6 秒、恢复 17.8 秒、判定 25.5 秒；上次 310 秒窗口没进 judge 是本机争用 CPU，不是 OOM。已派移植任务：把 96549e16 移植到新 isarch 并把 `ISLA_REGION_LAZY_Z3_SCOPE` 改成 `[execution_limits.region_options]` TOML＋CLI（[brief-port-lazy-scope.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-port-lazy-scope.md)，工作树 `.worktree/isla-lazy-scope-port-20261118`，分支 `merge/lazy-scope-20261118`，基于 isarch@e2a2fe08），默认关闭、文档写明内存代价。
    - **延迟 Z3 作用域已合入 isarch**（2026-11-18，isarch 最新，父仓库 gitlink 见 git log；未 push；[移植报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)「延迟作用域移植到 isarch」）：TOML `[execution_limits.region_options] lazy_z3_scope = true` / `--region-lazy-z3-scope=true/false`，默认关闭，**未开 defer 时单独开 lazy 静默无效**；区域 118/5 忽略、去重/义务 14、转储 7、配置 59、CLI 3、isarch bin 27 通过；默认样本逐字节一致；本机探针 native scope 为 0。文档写明内存代价（STORE 2 分钟 RSS 峰约 10.4 GiB 对 8.9 GiB；PMP=2 judge 本机峰 68.8 GiB）。基于旧线的 `fix/fullsym-lazy-z3-scope-20261117` 与其派生分支（no-budget/pma-query/no-smt/eager-join）仍存在，将来 rebase 到新 isarch 时丢弃重复的预算、慢查询、延迟作用域提交。
    - **无 SMT 生成 DAG 结果**（分支 `fix/fullsym-no-smt-20261117`，已提交、未合入，基于旧线；[result.md「无 SMT 生成 DAG」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）：CLI `--skip-branch-checks`(a)、`--skip-bool-proofs`(b)、`--no-smt`、`--no-smt-keep-bool-proofs`(第三种)，产物标 uncertified；**全关真实 check 为 0**，30 秒终态/分钟 LOAD 142（基线 11.7）、STORE 194（基线 68），但**无完整 DAG**；**LOAD 2 分钟在 115.5 秒触 64 GiB OOM（RSS 斜率约 42 GiB/分钟，基线约 15）——内存暴涨不是求解造成的**；仅 a 降查询数无正常终态改善，仅 b 的 STORE 有 5 个正常终态；a+b 因缺 SMT 符号声明 panic（未修）；**第三种（保留恒值证明）更慢**（LOAD 30 秒真实查询 449.5 线程秒对基线 14.0，最远只到 15 轮）——说明耗时集中在恒值证明；STORE 全关有 24 条"无法继续"终止（`sys/vmem_utils.sail:224:30` 需要具体切片形状）；不可行比例未估（离线抽样工具未做）。内存归因已完成（[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因)）：91.63s采样确认Rust31.002GiB／Z3约0.579GiB，主要是合并历史及读取载荷深复制；返回前沿记录二次增长，共享历史修正仅描述、未实施。4请求全退出；未取得64GiB时刻精确堆快照。
    - **内存主因定位（2026-11-18，[result.md「无 SMT 内存归因」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）**：无 SMT LOAD 91.6 秒快照 RSS 32.96 GiB，Rust 存活堆 31.0 GiB、Z3 仅 0.58 GiB；**24.57 GiB（74.5%）来自 `RegionMergeRecord::clone`（其中 24.37 GiB 经 `GuardedRegisterRead::clone`）**；返回前沿记录条目数 `10r²−6r+21`（r=63 时 39333，二次，R²=1），64 轮结束后下游区域继续复制已膨胀历史（81→92 秒增量 83% 来自记录复制）；活动任务/队列/保留终态数基本不变；Z3 与分配器保留都不是主因。**修正方向：合并历史前缀改不可变共享，帧/前沿/臂只持前缀引用＋本臂后缀；仅 Arc 包整个 Vec 不够**。已派实现（[brief-shared-merge-history.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-shared-merge-history.md)，工作树 `.worktree/isla-shared-merge-history-20261118`，分支 `perf/shared-merge-history-20261118`，基于 isarch@caa1b084；通用内存表示优化，不是开关；需大改事务语义则停下等用户）；语义门：PMP=2 judge 与已签收结果逐字段一致。
    - **PMA 慢查询的 70 倍差距定位（2026-11-18，[result.md「PMA 查询原进程与离线差距」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)；分支 `fix/fullsym-pma-query-20261117`@960d0d14 未合入）**：**官方 Z3 5.4.0 的进程级内存统计锁（`memory::get_allocation_size`）被 32 线程争用**：n0 查询单进程 32 线程各自 Context 时 96/96 次 30 秒仍 Unknown，拆成独立进程只慢 1.8–2.1 倍，换 atomic getter 候选库恢复 0.803/0.535 秒（160/160 SAT）；原进程补采 59 份慢 PMA 查询线程 CPU 的 83.2% 在内核态，010 采样 86.3% 栈经过该 getter；不是旧 solver 状态（独立 solver 在同一 API Context 新建、不继承内部化/lemma）、不是分配器（arena/jemalloc/tcmalloc 无通用收益）、外部内存压力非必要条件。**PMP 开启的复杂查询另有真实计算成本**（单进程 10.2 秒；atomic 也只 7/96 SAT，约 30 秒/查询），不能同比消除；PMA 限流 `--smt-check-concurrency 1` 无整条收益（默认关闭，未合入）。**近期全符号整条运行用的都是官方未补丁 libz3，带着这个争用**；已派 atomic Z3 库整条 clause 对照（[brief-atomic-z3-whole-clause.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-atomic-z3-whole-clause.md)，4090，LOAD/STORE 各 120 秒起步，isarch 主线 release，detached 工作树 `.worktree/isla-isarch-bench-20261118`）。
    - **无 SMT 2 小时长测计划（用户 2026-11-18 要求：z3 全关的几个实验跑 2 小时看能否跑完）**：现在直接跑会在约 2 分钟因合并历史深复制 OOM（LOAD 115 秒触 64 GiB），所以顺序是：①无 SMT 开关移植到新 isarch（TOML＋CLI，Codex，[brief-port-no-smt.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-port-no-smt.md)，工作树 `.worktree/isla-no-smt-port-20261118`，分支 `merge/no-smt-20261118`）；②共享合并历史修复完成并通过 judge 语义门（`perf/shared-merge-history-20261118` 进行中）；③合并①②后，在本机（247 GiB）开两路 2 小时长测：LOAD 与 STORE 的 `--no-smt`，各 110 GiB scope、T32，打开全部诊断，数据够判断就提前取消；第三种（保留恒值证明）和 a/b 视结果再排。
    - **共享合并历史实现完成，语义门未过（2026-11-18，分支 `perf/shared-merge-history-20261118`，已提交，未合入；[result.md「合并历史共享」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）**：`MergeHistory`（Arc 叶段/连接/区间）使历史克隆 O(1)、读取载荷共享；回归全部不退化（区域 118/5 忽略、去重 14、转储 7、配置 59、CLI 3、新共享测试 4）；**LOAD 100 秒 RSS 11.08→7.85 GiB（降 29%），末约 30 秒斜率 11.2→0.04 GiB/min，记录载荷 clone 栈消失**；64 轮提交提前到 35.6–52.0 秒（基线 73.3–89.9），已结束根 `range_subset` 成功 2→24。**PMP=2 judge 在 96 GiB 触 OOM**（探索 407.6 秒保存 3683 条路径、恢复 31.3 秒后判定阶段迅速增长，484.8 秒 oom-kill，`judged.jsonl` 0 行）：resident judge 把全部保存路径的求解器常驻，内存随路径数线性，探索越快路径越多越撞线。两条并行跟进：①用 190 GiB 重跑 judge 做语义签收（[brief-judge-signoff-shared.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-judge-signoff-shared.md)）；②实现 resident judge **分批恢复、判完释放**（[brief-resident-batch-restore.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-resident-batch-restore.md)，工作树 `.worktree/isla-resident-batch-20261118`，分支 `perf/resident-batch-restore-20261118`，基于 isarch@caa1b084；目标 judge 不再依赖大内存节点，可在 4090 的 62 GiB 内完成）。共享历史通过语义门后才合入。
    - **atomic Z3 整条 clause 对照：无整体收益，不采用为标准库（2026-11-18，[result.md「atomic Z3 整条 clause 对照」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）**：isarch@caa1b084 release，同二进制同配置只换 libz3（官方 d6c9b4fbb vs atomic getter 补丁版，819 个导出 C API 相同），4090，LOAD/STORE 各 120 秒：`range_subset:22` 中位 LOAD 37.65/37.56 秒、STORE 27.42/28.40 秒（官方/atomic，无差别）；`matching_pma_bits_range:112` 四项均无已返回查询；四项均 32 次 64 轮提交、全部到墙钟退出、无完整 DAG；atomic 侧正常终态 LOAD 5/STORE 2（官方 0/0）但 RSS 峰更高（13.1/14.9 vs 12.2/13.4 GiB）；**整进程内核 CPU 仅约 1.6%**，与 n0 诊断的 83.2% 不同——**完整 PMP 配置下的 PMA 慢查询主要是真实求解，不是锁争用**（PMP=0 的 n0 查询才是锁争用，未验证它在整条 clause 里的占比）。不升 5 分钟。逐查询内核 CPU 占比未验证（指定主线无该字段）。
    - **PMA 查询（PMP 开）的后续线索（未派任务）**：此前离线重放：删掉 65 条 PMP 来源断言后 check 降到 0.013 秒（结果 SAT）；`range_subset` 的完整查询原生结果多为 SAT（既是分支可行性检查）。用子集断言做可选证明在 UNSAT 方向是保守可靠的（子集 UNSAT ⇒ 全集 UNSAT），在 SAT 方向不可靠；可选恒值证明可先用小子集/资源上限尝试，证明不了就保留符号表达式——与 `--skip-bool-proofs` 实验结果（b：STORE 5 个正常终态，吞吐未显著改善）及"第三种更慢"互相印证，待共享历史与 judge 分批恢复合入后再评估。
    - **共享合并历史已合入 isarch**（2026-11-18，isarch@bd10b9de，父仓库 gitlink 见 git log，未 push，工作树与分支已删；[result.md「共享合并历史语义签收」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）：PMP=2 两输入 judge 在本机 190 GiB 下通过有限语义签收（sample0 未接纳，sample1 唯一接纳，148 前态/147 后态寄存器、内存、终态、返回结果与关闭侧、历史模型、前次 lazy 签收逐字段一致）；探索 386.9 秒保存 3935 条路径、恢复 37.8 秒、判定 59.8 秒；**scope 峰值 111.5 GiB**（judge 阶段内存仍随路径数线性，分批恢复任务进行中）；探索 partial（222 条逐路径超时、3 条模型异常），不签全域等价/完整 DAG。无 SMT 2 小时长测的前置条件②已满足。
    - **无 SMT 开关已移植（分支 `merge/no-smt-20261118`@ae0b582d，已并入 isarch@bd10b9de 的共享历史，未合入 isarch；[result.md「无 SMT 开关移植到 isarch」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)）**：`[execution_limits.region_options]` 的 `skip_branch_checks/skip_bool_proofs/no_smt/no_smt_keep_bool_proofs`＋同名 CLI，默认关闭；区域 120/5 忽略、去重/义务 18、no_smt 定向 10；默认样本逐字节一致；TOML 全关 LOAD 30 秒零真实 check、100 个未认证候选、约 163 终态/分钟、峰值 6.3 GiB；a+b panic 根因已记录未修。**无 SMT 2 小时长测已启动（用户 2026-11-18 要求）**：[brief-nosmt-2h.md](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-nosmt-2h.md)，本机两路（LOAD、STORE）各 80 GiB scope、T32、程序 7200 秒/外限 7500 秒，RSS≥70 GiB 先取消，数据够判断提前取消；跑完则做离线抽样认证估不可行比例；产物 uncertified，不当验收。
    - **无 SMT 2 小时长测结果（2026-11-18，[result.md「无 SMT 两小时长测」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-两小时长测)）：两路均未跑完**。LOAD 50.0 分钟、STORE 28.2 分钟触 RSS 70 GiB 停止线被主动取消（不是 2 小时耗尽，无 OOM）；队列未清空（LOAD 约 3000、STORE 约 1300，且仍在增长），未发布缓存、无完整 DAG；候选终态 LOAD 5491／STORE 6850，全标 uncertified，真实 check 0；末 5 分钟 RSS 仍 +1.3／+2.6 GiB/分钟（共享历史后已越过 115 秒旧 OOM 点，但内存仍持续增长，剩余增长未归因）；区域回退主要是 incompatible_state、nesting_limit；执行错误 LOAD 801／STORE 952（多为 core/types.sail 的 No possible value for constructor）；离线抽样未执行（探索未结束）。
    - **欠账验证完成（2026-11-18，isarch@fe2c9e08，[result.md「欠账验证」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)）**：PMP=2 两输入 judge 在本机与 4090 各通过有限语义签收（sample0 未接纳、sample1 唯一接纳、前后态/返回值/终态与已签收结果一致）；**4090 judge scope 峰值 4.706 GiB（上限 60 GiB，OOM=0）**，补齐 62 GiB 内 judge；探索仍 partial，不签完整 DAG/全域等价。进行中：区域合并利用率（`perf/region-utilization-20261118`，含默认无限嵌套深度/预算默认关/defer 放宽调查）、无 SMT 内存归因长测（`perf/nosmt-memory-20261118`）。
    - **配置统一迁移已合入 isarch（2026-11-18，isla@ae8db4b3，父仓库 54167c46，未 push；[result.md「配置统一迁移」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移)）**：旧 `path_merging`/`region_step_budget`/`region_options`/`regions`/`merge_policy`/`merge_enumeration` 等一律报错（不兼容）；新结构 `[execution_limits.path_merge]`（enabled、step_budget、defer_exit_check、lazy_z3_scope、witness_eval、prefix_compact、`regions` 带 kind、`enumeration`）、`.diagnostics`、`[execution_limits.solver]`；CLI flag 名不变；78 份 sail-riscv 配置（子模块提交 d877550e）、scheduler、difftest-xiangshan/smoke/isarch-fuzz 两份已同步；默认样本 48,945 字节逐字节一致；exec 整组短测未完成。**其余进行中分支（flat-merge、on-demand、nosmt-memory、region-utilization）合并前需先并入新 isarch 并把新增字段迁到新结构。** 历史 agents/** 冻结配置失效（归档不改）。
    - **按需求解第一轮完成：保留为实验模式，不推广、不合并**（[result.md「按需求解」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#按需求解)，分支 `exp/on-demand-solve-20261118`）：`solver_mode = on_demand`（TOML/CLI，默认 incremental），路径不持 native solver、真实 check 才建临时 solver＋最多 16 项完整约束集合缓存；LOAD 30 秒（关 lazy）push 43,554 次/321.8 线程秒→0；但 120 秒 defer＋lazy 对照：LOAD scope 峰 4.03→3.49 GiB，**STORE 3.75→5.67 GiB，正常终态 23.5→19.0/分钟**，缓存命中约 25–27% 抵不掉重复内部化；PMP64 成功提交两侧均 0；纠正前提：冻结帧本身不持 native solver，旧'每路径一个冻结 solver'只指旧 resident 恢复。完整 DAG/真实 resident 两输入未验收。
    - **区域合并利用率第一轮（2026-11-18，[result.md「区域合并利用率」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率)，分支 `perf/region-utilization-20261118`，已提交未合入）**：嵌套深度默认不限（`--region-max-merge-depth`，-1/缺省不限）、步数预算默认关（-1）、深度分布与必答查询诊断、范围证明延后/构造子检查延后两个候选（默认关）；**有 SMT 短测里 nesting_limit=0、最大区域深度 6，没复现历史 38% 的嵌套回退，所以无法评估放宽深度的收益**；incompatible_state 历史快照（无 SMT）细分：LOAD 4557 叶子中 execute_arm 4528（具体机器整数 15、union 宽度 14），主要位置 `exceptionType_bits_forwards/exceptionType_to_str`（Sail `core/types.sail:265/299` 构造子解包），不是寄存器/内存/事件合并问题；范围证明延后：solver_unknown 23→9，但 RSS 2.2→3.3 GiB、查询 P95 0.07→2.1 秒，不推荐；无 PMP=2 judge。
    - **无 SMT 内存主因找到并修复（2026-11-18，[result.md「无 SMT 内存归因（长测）」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因长测)，分支 `perf/nosmt-memory-20261118`@6ff879d5，未合入）**：保存终态时 `region_merge_records().to_vec()` 把已共享的合并历史又复制成完整数组，15 分钟占存活堆 83.4%（23.4 GiB）；改为共享历史后 LOAD 5 分钟 RSS 峰值 9.38→3.63 GiB、斜率 +1.99→−0.03 GiB/分钟、终态/分钟 232→217；保存复制 CPU 占比仅 0.15%（内存主因、不是 CPU 主因）；STORE 5 分钟峰值 3.60 GiB。**语义签收（PMP=2 judge）进行中**，通过后与无 SMT 开关一并合入；完整 DAG/80 GiB 内跑完未验证。
    - **无 SMT 开关与终态保存共享历史已合入 isarch（2026-11-18，PMP=2 两输入 judge 有限语义签收通过：sample0 未接纳、sample1 唯一接纳、前后态逐字段一致、2911 路径 scope 峰 4.763 GiB；缓存往返 1→1）**：`[execution_limits.solver]` 的 `no_smt`/`skip_branch_checks`/`skip_bool_proofs`/`no_smt_keep_bool_proofs`（CLI 同名，默认关，产物标 uncertified）；LOAD 30 秒零真实 check；默认样本 48,945 字节逐字节一致；工作树与分支已删。
    - **区域合并利用率第二轮（无 SMT＋内存修复基线，2 分钟档，[result.md「区域合并利用率第二轮」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)，分支 `perf/region-utilization-20261118`@d9491ef9 已并入 fc7cc763，未合入 isarch）**：16 层深度回退复现（LOAD/STORE 均 nesting_limit=576，最大区域深度 17，全部来自 `exceptionType_to_str`（`core/types.sail:277–296`）18 个准入点）；取消上限后 nesting_limit 576→0，**但 incompatible_state 512→1088（回退转移到更深处的构造子解包），根成功率与正常终态没有提高**（LOAD 正常候选 1→0），RSS 3.92→4.15 GiB；步数预算回退全 0，关预算无收益；结论：单放宽深度无益，构造子解包才是真阻塞（构造子解包调查已收尾，80份现场UNSAT；候选默认关闭，最终v2性能待复验，见[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退)）。该分支默认值（深度不限、预算关）暂不合入。
    - **构造子解包回退调查完成（[result.md「构造子解包回退」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退)，分支 `perf/ctor-unpack-20261118`@a201c1c7，未合入）**：原假设成立——80 份真实现场用普通 SMT 回放全部 UNSAT（该 match 臂本不可行），defer/无 SMT 不做可行性检查继续执行不可能臂，到 pc79 解包不存在的载荷（`core/types.sail:261/262/265/295/296/299`，E_Extension 与 E_Breakpoint 载荷）而使区域作废；无 SMT 关闭侧最深叶 LOAD 98.9%/STORE 100% 是此类；候选 `defer_ctor_unpacks`（默认关）把此类变死臂＋出口义务：incompatible_state LOAD 12652→5423、区域成功率 58.1→71.6%，**但 5 分钟 LOAD 正常终态 978→594（总终态/分钟 −20.6%）、RSS 4.2→5.4 GiB；STORE 总终态/分钟 +10.6%、正常 986→863**，未过性能门；候选 v1 被发现把可行守卫误判为假，v2 已修但性能未复验；真实运行根出口死臂证明 0 次，无语义签收。开启后剩余限制：`exceptionType_to_str` pc64 的 String/String concrete_required。追问中：条件是具体假值时 defer 区域为何仍执行该臂（可能是更简单的通用剪枝缺口）。
    - **平铺合并第二轮（[result.md「平铺合并第二轮」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第二轮)，分支 `exp/flat-merge-20261118`@76235a36 已并入 fc7cc763，未合入）**：配置迁到 `path_merge.strategy/ordered_events`；**循环区域已支持**（遇回边不再拒绝，按调用作用域/函数/深度/PC/出口/轮次匹配）；区域回归 137 通过/5 忽略；30 秒/2 分钟 12 项对照：LOAD 120 秒正常终态 平铺 350–375 vs 递归 85，但真实查询线程秒 3342 vs 154（约 22 倍），终态均为'合并成功＋普通恢复执行'混合；**flat_dead_arm 拒绝很多（LOAD 120 秒 894–1069 次）——平铺不支持死臂（具体失败/不可行臂）合并，是下一个缺口**；PMP64 提交 0（递归 0，与旧基线 32 次不一致，**已派基线回归核对任务**）；PMP=2 judge 两种事件模式跑满 900 秒仍在探索，签收未完成；不建议合入。
    - **基线回归核对：没有回归（[result.md「基线回归核对」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基线回归核对)）**：LOAD 120 秒同条件下 `fe2c9e08` 与 `fc7cc763` 均成功提交 32 次 PMP64 循环、最远轮号 64（首/末次提交 49–66 秒）；平铺第二轮报告里递归 PMP64 提交 0 的原因是该批任务传给 isarch 的逐路径 `--timeout` 固定为 30 秒（旧采样 120 秒），而 `range_subset` 单次 40–70 秒，路径被超时截断；**因此平铺第二轮（及之前 30 秒档）的对照受 30 秒路径超时影响，后续对照逐路径超时须 ≥120 秒**。
    - **区域默认值已合入 isarch（2026-11-18，isla@220d30c1（并入 d9491ef9 与 guides 准则提交），PMP=2 两输入有限语义签收通过；[result.md「区域默认值语义签收」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域默认值语义签收)）**：`[execution_limits.path_merge] max_merge_depth`（缺省/-1 不限）、`step_budget` 缺省关闭（-1）、深度分布与必答查询诊断、`defer_range_proofs`/`defer_ctor_checks` 两个候选（默认关）；新默认与显式旧默认（16/8192）均通过 sample0 未接纳、sample1 唯一接纳、前后态与守卫赋值逐字段一致；**两侧最大区域深度均为 12，未触发 16 层/8192 步边界，未验证越过旧边界的路径**；分支与工作树已删。
    - **PMA 查询搜索成本拆解（离线，[result.md「PMA 查询搜索成本拆解」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解)）：找到有效的通用等价改写**：慢的不是 65 条独立约束，而是 PMP 断言携带的累积匹配条件（LOAD-001 最后一条 PMP 断言 3045 个节点，含 315 个枚举数据 ITE、380 个 128 位有符号比较、63 个 64 位 XOR 等）；两条改写——数据 ITE 相等判断展开（`ite(c,a,b)==k`→`ite(c,a==k,b==k)`）与位掩码恒等式（`~(~a|(a^b))==a&b`）——合用后 5 份真实查询 check 降到 2.26–3.34 秒（原式同期 4.6–15.7 秒），冷重放 3.0/3.3 秒，43 次差异证明均 UNSAT；换 Z3 参数无稳定收益（`smt.bv.solver=2`、`phase_selection=5` 无益，`elim-term-ite+bit-blast+sat` tactic 8.9–13.6 秒）；增量复用同一前缀对互斥目标有条件有效（第二项 0.1 秒级，反向弱，跨路径统一 solver 无稳定收益）；在线收益未验证。**已派在线实现任务**（`perf/smt-rewrite-20261118`，`[execution_limits.solver] bv_rewrite`，默认关，先 A/B 与 PMP=2 judge）。
    - **条件恒值折叠（分支 `perf/fold-const-cond-20261118`，默认关，未合入；[result.md「条件恒值折叠」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠)）**：Jump 对 `Val::Symbolic` 先用 `structural_bool` 读背后恒值，Some 按具体布尔只取一臂；无 SMT 5 分钟同二进制对照：LOAD 解包死臂 1679→0、incompatible_state 14211→90、区域成功率 67.6→97.7%，**但总终态 1304→386、正常终态/分钟 136→25（−81%）**，按旧'终态/分钟门'判不通过——**怀疑该门本身错误（合并成功时一个终态代表更多路径）**，已派'进展指标重定'任务（有界 PMP=2/4/8/16 跑到完成的完成时间＋PMP=64 队列收敛趋势＋终态来源分解）重判折叠/构造子候选；STORE 开启后 RSS 峰 8.5 GiB 需关注。**有/无 Z3 逻辑统一（已合入 isarch@ef5e571b，2026-11-18，分支与工作树已删；合并时适配两处测试夹具为 Option<SmtResult>；区域测试串行 124 通过，并行时 `merge_diagnostics_execution_is_observational` 因全局计数器冒红（已知并行问题），去重 22、共享历史 5、配置 55 通过；[result.md「有/无 Z3 逻辑统一」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一)）**：审计 105 个匹配点（生产 79：判定 16、认证/诊断 4、配置 37、主流程分叉 D 21、模块声明 1），20 处 D 下沉到查询层（`Option<SmtResult>`：None=未查询/未认证，Some(Unknown)=真实不确定），保留 1 处 D（候选帧复制，涉及帧所有权）；默认样本 48,945 字节逐字节一致；无 SMT 30 秒零 check、全部 uncertified；有 SMT 120 秒 PMP64 提交 32；普遍结构剪枝未实施（会改变无 SMT 现有行为）。
    - **进行中（2026-11-18 晚）**：①调度器热交接补完与验收（父仓库 `feat/sched-handover-20261116`：真实 SSH/systemd cgroup 验收、部署步骤文档，独立 run 目录只用假任务，不碰运行中的 scheduler；完成后合入 master，运行中 daemon 使用冻结代码不受影响，新能力需等旧批次空闲后重启才生效）；②未合入分支清单见本日对话汇报（待用户逐项决定，旧分支是否被取代待核）。`perf/ast-simplify-20261118` 已删（评估无收益、无源码改动）。
    - **调度器热交接已合入 master（2026-11-18，`62408cf5`，快进合并，未 push；[result.md「调度器热交接补完与验收」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#调度器热交接补完与验收)）**：在途任务换 controller/driver/daemon 不打断；热恢复由 `--durable` 显式开启，默认行为不变；验收：4090 真实 SSH（`sleep 30` 经计划交接与 controller/driver 崩溃恢复，attempt/owner session/worker/监督器不变，旧代次被拒，结果只登记一次）、本机真实 systemd cgroup（跨 controller/driver 退出任务继续，恢复后取消可清空 scope）；全套 316 项通过＋198 子用例；**首次部署须等旧批次空闲后重启 daemon 才生效，运行中的 daemon 使用启动时冻结的代码，不受本次合入影响；生产部署与 systemd 安装/自启未验证**；分支与工作树已删。
    - **内层合并失败不影响外层的能力测试已合入 isarch（isla@ddddefc8，[result.md「内层合并失败不影响外层：能力测试」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#内层合并失败不影响外层能力测试)）**：`nested_merge_failure_tests.rs` 6 项能力测试（LOAD 形 4 臂顶层＋内层必然合并失败、三层嵌套、被调函数区域失败、失败原因含 `union_payload`、defer/即时）**预期为红、标 `#[ignore]`**（现有代码 `region_merge.rs:735` 内层拒绝上抛，LOAD 四臂用例留下 8 条路径，预期 1 条），另有 6 项控制变量测试与 1 项独立汇合点边界测试现为绿；既有区域 124 项通过；**验收标准：共享区域核心（flat-merge3）取消这 6 项 ignore 并全部通过，`strategies()` 加入平铺组织者覆盖两种组织者**。
    - **整 clause 合并（合并限制全关）第一轮（分支 `exp/merge-all-candidates-20261118`@5b1b4d56，整合折叠恒值/错误叶子/具体值，默认关，未合入；[result.md「合并限制全关后的整 clause 合并」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并限制全关后的整-clause-合并)）**：LOAD/STORE 仍未整条合并——本机无 SMT、T32、PMP=64、120 秒，根（`execute` 首个 width 分支：LOAD pc804→`base_insts.sail:291:2`，STORE pc976→`333:2`）成功 0/24、0/4；**首发阻塞链**：①根自身准入 `state_effect`（LOAD：`htif_store` 的 `print`→`platform.sail:321:18` 占 85.7%；STORE：`vmem_write_addr` 的 `match_reservation`→`vmem_utils.sail:208:21`）——新增 `defer_call_effect_checks`（默认关）把传递静态副作用检查延后到实际指令后，②随后 100% 首发于第 7 层 `privLevel_bits_forwards` pc133 的 `internal_error`（`core/types.sail:78:22`）：无 SMT 推演没用前态有限域（MPP∈{00,01,11}）排除无效臂；**首发于后代合并阶段的失败为 0 次**（合并阶段失败被前面的臂执行阻塞遮住，还没暴露，局部化是否有效待复测）；还原宽度的试验 IR 无 SMT 下 LOAD 卡在 `zeros` 需要具体长度（`prelude.sail:93:21`）、STORE 卡在 `subrange_internal` 需要具体范围（`base_insts.sail:322:13`）——需要有限域枚举；已把这两条证据转给有限域任务；区域串行测试 134 通过。
    - **有限域符号量枚举完成（分支 `perf/finite-domain-enum-20261118`@bb0f4448，基于 966486b7，默认关，未合入；[result.md「有限域符号量枚举」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有限域符号量枚举)）**：`[execution_limits.path_merge] finite_domain_enumeration`（CLI `--finite-domain-enumeration`）＋`finite_domain_max`（默认 64）；结构层从路径已发布断言/缓冲断言/活动守卫识别 `x==c`、or/and/not/ite/别名得到已知有限域（回滚安全，重绑退出）；需要具体值的消费者按域枚举（无 SMT 也零 SMT check），条件与穷尽 match 兜底臂按域剪枝；**还原宽度写法的试验 IR 在无 SMT 下：LOAD `zeros`（`prelude.sail:93:21`）7 次、STORE `subrange_internal`（`base_insts.sail:322:13`）4 次具体化，不再提前退出（退出码 1→124），产出 18/26 条正常终态候选，实际 SMT check 0——验证了'输入取值域已知 ⇒ 无需手工展开 width'**；默认 IR 上 MPP 兜底条件判不可达 LOAD 64 次、STORE 25 次；8 项定向＋区域 125/去重 22/共享历史 5/配置 56 通过；默认关闭小样本逐字节一致（41,513 字节）；有 SMT 窗口未进入枚举，**尚未观察到真实查询下降或整体加速**。已派整合分支并入它并重测根区域（第二轮）。
    - **Sail 模型符号写法还原完成，未合入、等你审核（Sail 分支 `fix/sail-revert-symbolic-patterns-20261118`@2edce019，基于 d877550e；[result.md「Sail 模型符号写法还原」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原)，最终 IR `raw/sail-revert-20261118/final/rv64d.ir`）**：还原 P1 六处泛型访存（LOAD/STORE、LOADRES/STORECON、AMO、STORE_FP）与 P2 两类有编码守卫覆盖的 SEW 分派（向量加密复用现有 SEW 守卫）；**保留 `assert_nfields`**（编码阶段仍可接受非法符号 nf，移除后四个段访存 clause 触发负长度 panic，已复现并回滚该提交）；P3 原语/查表、P4 标准行为修改一律保留；语义：最终 IR 五个 clause 共 9 组同前态样本后态逐字段一致、Sail 原生单测 3 项通过、VVTYPE 严格绑定检查通过；**有 SMT：每个编码启动检查点已把 width 固定为唯一值（`LOAD` 7 个检查点、STORE 4 个），未触发 `fork_symbolic_value`；全符号短窗反而更慢（LOAD 30 秒档 8.8→35 秒，60 秒档仍有 3 条路径超时；STORE 2 条），原因未归因（含共享主机负载）**；无 SMT 还原版 LOAD 卡 `zzzeros`、STORE 卡 `subrange_internal`（正是有限域枚举要解的）；**建议等有限域枚举并入后用 final IR 在无 SMT 重测再决定是否合入**。
    - **共享区域核心：内层合并失败局部化已实现并通过验收（**已合入 isarch（2026-11-18，isla@0bc1af75，快进合并，缺省 `merge_strategy=recursive`，平铺为显式开启的实验策略）**；合入前核对：默认 ITYPE 48,948 字节与基线逐字节一致、**递归默认 PMP=2 两输入 judge 通过**（样本 0 未接纳、样本 1 唯一接纳、前后态逐字段一致）、8 线程区域测试 148 通过、新增代码无 `no_smt` 执行分叉；PMP64 120 秒提交数：历史配方（witness_eval＋step_budget=8192）候选 LOAD/STORE 均 32 次，**默认参数（见证关、预算关）下基线 ddddefc8 自己也只有 LOAD 0/STORE 5，候选 LOAD 0/STORE 1，非回归（单次定时对照）**；**工作树 `.worktree/isla-flat-merge-20261118` 保留**（scheduler 队列里还有引用其冻结二进制的已完成条目，删除会拖垮队列重载，待条目清理后再删）；[result.md「平铺合并第三轮：续测与签收」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第三轮续测与签收)）**：失败的汇合点保留已到达片段与原守卫各自继续，祖先在自己的汇合点对到达的所有片段做 n 路合并；`nested_merge_failure_tests.rs` 6 项能力测试取消 ignore，13 项验收在递归/平铺有序/平铺无序全通过（对称四路用例：内层字符串合不上，顶层仍合成一条路径，返回值与覆盖与普通分叉等价）；区域 148 通过/5 忽略；PMP64 六项短测均 32 次提交（平铺首提交晚 8–21 秒）；**同位置真实查询公式规模：递归 83 断言/3,687 共享节点 vs 平铺 82/3,564，无扩张——'平铺查询变慢来自共享 solver 公式变大'的猜想未得到支持**；平铺 PMP=2 两输入 judge（有序/无序）有限签收通过（样本 0 未接纳、样本 1 唯一接纳，前后态逐字段一致；3062/2911 路径）；`flat_dead_arm` 已无；**仍有策略差异（准入、活跃槽、虚拟出口、访问偏序、预算切段、循环资格/出口认证）故 Codex 暂不建议整条合入**；已派续跑：对 0bc1af75 做**递归默认行为**核对（默认样本逐字节、LOAD/STORE 120 秒 PMP64=32、递归默认 PMP=2 judge、并行测试）、差异清单、no_smt 分叉审计，通过则合入 isarch（`merge_strategy` 缺省 recursive，平铺作显式实验策略）。
    - **用户决定（2026-11-18，三令五申）：探索限制一律默认不限制；默认忽略寄存器/变量读写次序**：区域步数预算、嵌套深度、片段数、`max_forks_per_branch`/`max_forks_per_path`/`max_backjumps_per_loop`/`max_path_depth`/`max_fork_pct_*`、`on_limit_reached`、有限域大小上限、workaround 目录里的执行限制条目等全部缺省不设/关闭/注释（只留时间、内存外层硬限制）；`ordered_events` 缺省 `false`＝忽略读写次序（递归、平铺都生效，TOML `[execution_limits.path_merge] ordered_events`/`--ordered-events`）。已写入 `isla/agents/guides.md`。**进行中**：①10 个只读审计（范围：区域引擎、执行器核心、配置解析、SMT 层、isarch、workaround 配置、父仓库脚本/Makefile、其它二进制、全仓写死常量、文档与测试），报告在 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/`，汇总后统一去除；②统一完成（`merge_strategy` 只选组织者，同一套测试跑两种组织者并断言结果相同；续跑平铺合并第三轮 `flat-merge3i`）。
    - **workaround 目录已删除并合入（2026-11-18；Sail `8b454ed1`、Isla `bebb68fd`、父仓库 `3a801f71`，未 push；[result.md「workaround 目录删除」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#workaround-目录删除)）**：`sail-riscv/configs/isla/workarounds/` 78 份 TOML（284 项执行限制、156 个来源字段）整体删除，无需迁移的非限制配置；`isla/scripts/run.mk` 的 77 条默认绑定移除（其中 1 条原指向缺失文件），`make solve-*` 默认使用 `-C` 的设置，仍可显式加载独立 TOML；父仓库引用清理（README/GIT/scheduler 文档/specs）；`AGENTS.md`、`specs/TODOs.md` 的补丁已应用到工作区但**未提交**（与你的未提交改动同文件，由你一并提交）；历史归档 `agents/**` 冻结记录不改（引用旧路径的失效类别见报告）。进行中：去除限制 A1（枚举/样本输出）、A2（执行核心）、B（父仓库残留）三个实现任务，之后派全面复核。**另：用户新决定——Z3 单次操作超时（缺省 60 秒）保留时间限制，但发生超时/Unknown 时该路径直接 dead 杀掉，不让区域拒绝。**
    - **进展指标重定完成（[result.md「进展指标重定」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#进展指标重定)）：终态/分钟退出合并性能门**。30 个 5 分钟请求，全部到限、队列未排空；PMP=2 无 SMT **基线跑到 1,202 秒仍有 7,527 项待处理**（完整探索规模远大于 20 分钟）；恒值折叠：PMP=64 末队列 2,334→941（开启侧仍在增长）、PMP=2 根成功率 6.3%→53.8% 但末队列 3,796→6,139——局部合并改善，整条提速未证实；构造子 v2：PMP=2 末队列较小但已结束根更少，PMP=64 末队列 1,164→1,215 无收敛优势；平铺第二轮终态全部'合并记录＋根拒绝后恢复'混合，终态增长无法证明合并提速。**新的性能门**：主门=队列排空并写出结束摘要的墙钟时间；限时内排不空时，联合比较末段队列趋势、已结束根数、根成功率；不再用终态/分钟。（此轮固定了 8,192 步预算，现已缺省不限。）
    - **整 clause 合并第二轮（并入有限域枚举；分支 `exp/merge-all-candidates-20261118`@aac06dcc，默认关，未合入；[result.md「第二轮：并入有限域枚举」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#第二轮并入有限域枚举)）**：**原 IR（4 路 width）根仍 0/15、0/4**：有限域枚举越过 MPP 兜底臂→XLEN 无效编码（新增默认关的 `finite_domain_masked_slices` 掩码切片推导排除，`architecture_bits_backwards` `core/types.sail:61:20`）→ 现首发阻塞 `translationMode` pc63 → `sys/vmem.sail:214:17`（`satpMode_of_bits` 得 `None()` 的模型 `internal_error`；受测前态 SATP 全符号，**要排除需约束 satp.MODE 合法域，会改变输入口径，待用户决策**）；**还原宽度写法的 IR**（访存调用内区域）：根成功 LOAD 310/394、STORE 187/291；**后代合并阶段失败向上传播已在真实模型上出现**：LOAD 28/84、STORE 27/104 的根拒绝首发于后代状态合并——`translateDataAddr` pc53 → `sys/vmem_utils.sail:138:10` 的 `union_payload`（一臂已初始化 `Ok` 载荷、另一臂对应槽位 `Poison`，合并在符号 BV64 与 Poison 之间拒绝，LOAD 占根拒绝 33%）与 `clint_store` pc92 → `sys/platform.sail:162:9` 的 `register_sequence`（STORE 10.6%）；若全部局部化，调用内成功率上界 LOAD 85.8%、STORE 73.5%；已派任务 `perf/merge-poison-slots-20261118`（未激活联合体槽与已初始化值合并，`merge_poison_slots` 默认关；`register_sequence` 只做分析给方案）。
    - **臂内执行错误叶子完成（分支 `perf/arm-error-leaf-20261118`@07aa32fa 已并入 isarch@ef5e571b，默认关，未合入；[result.md「臂内执行错误叶子」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)）**：`path_merge.arm_error_leaf`/`--arm-error-leaf`，有/无 SMT 共用结构判死＋守卫冻结＋存活臂合并；无 SMT 发布带守卫的 `uncertified` 错误叶子，有 SMT 出口义务 UNSAT 丢、SAT/Unknown 拒绝；5 分钟对照（本机无 SMT，合并前 v2）：`incompatible_state` LOAD 11561→7049、STORE 14144→5825；正常终态/分钟 LOAD 11.3→93.7（升）、STORE 281→212（降 24.5%），120 秒档 LOAD 方向相反，吞吐方向不稳；结构判死集中在 `exceptionType_to_str`/`bits_forwards`（`core/types.sail:261/262/295/296`，缺构造子载荷）；4090 有 SMT 新增错误叶子为零；首轮因缺 Fork 元数据 panic 已修；PMP=2 judge 未做（旧性能门未过）；是否合入待'进展指标重定'确定新门。
    - **区域测试并行隔离已验证，待 Claude 提交和合并**（`fix/test-global-isolation-20261118`，基于 `ef5e571b`）。两项开启诊断的测试在单用例子进程运行，八线程连续五轮和单线程一轮各通过 124 项。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域测试并行隔离)。
    - **表达式化简与共享评估完成：不实施**（[result.md「表达式化简与共享」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#表达式化简与共享)）：5 份真实 PMA 范围查询展开树约 572 万节点、实际共享 DAG 仅约 3690 节点（重复 99.935%，Isla 已对定义/发布断言/目标调用 Z3_simplify，Z3 已结构共享）；再化简只少 65 个树节点出现，内部化子句数完全不变，完整重放无稳定加速；**慢的是 SAT 搜索（每查询 30–55 秒），不是内部化（首次 push 仅 0.36–0.56 秒）**。分支 `perf/ast-simplify-20261118` 无源码改动，可删。
    - **resident judge 分批恢复已合入 isarch**（2026-11-18，[result.md「resident judge 分批恢复」](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)，未 push，工作树与分支已删）：`--judge-resident-batch-size N` / `[execution_limits].judge_resident_batch_size`（正整数，默认 = `-T`），批内并行恢复→逐输入判定→释放 solver/Context，**所有路径都扫描、全局唯一性计数不变**；PMP=2 两输入 judge 扫描 4260 条路径分 134 批，**峰值在驻 solver 32，scope 峰值 7.355 GiB（历史 68.8 GiB）**，sample0 未接纳、sample1 唯一接纳且 guard_unique/post_unique 为真，接纳与全部前后态字段与历史一致；唯一字面差异是两次探索的守卫记录编号（不同次探索的编号本来不同，未改输出追平）。恢复累计 44.0 秒、判定累计 30.3 秒、resident 总 84.2 秒；保存路径及其事件仍占内存（只限制恢复出的 solver 数）。合并共享历史后测试夹具类型不匹配，已修（`Arc` 化的 `single_arm_reads/memory_reads`），resident 3、区域 118/5 忽略复验通过。**4090 未测**（简报目标：62 GiB 内完成 judge，待验）。语义签收不再依赖 100 GiB 以上节点。
    - **分支图（isla 子仓库）**：
      ```
      isarch ... 1d0f0f62 (区域布尔证明预算，已停止)
        └ fix/fullsym-segment-dedup-20261116  [.worktree/isla-timeout-iter-segment-dedup]
            516b4608 死臂候选 + 查询计时诊断
            ├ exp/pure-summary-20261117  [.worktree/isla-summary-reuse-20261117]
            │    3ed85282 纯函数摘要原型（旁支）
            └ f3cf4715 每轮耗时/断言节点诊断
                a286b00c 每轮成本分账诊断
                └ fix/fullsym-lazy-z3-scope-20261117@96549e16  [.worktree/isla-lazy-z3-scope-20261117]
                    ├ fix/fullsym-pma-query-20261117  [.worktree/isla-pma-query-20261117]  ← 在做
                    ├ fix/fullsym-no-budget-20261117  [.worktree/isla-no-budget-20261117]  ← 在做（预算 -1）
                    │    └ fix/fullsym-eager-join-20261118  [.worktree/isla-eager-join-20261118]  ← 在做（汇合点立即合并）
                    └ fix/fullsym-no-smt-20261117  [.worktree/isla-no-smt-20261117]  ← 在做（无 SMT）
      ```
      规则：实验改动沿"依赖它的分支"开新分支和工作树，旁支从共同祖先分出；合并时 a09fff93/33b85a89（槽位删除修复）单独带，不带 defer 实验代码；删工作树前先确认 scheduler 队列未引用。
    - 其他未了：pmp2 judge 对死臂候选未完成；PMP 验证线 `fix/pmp-judge-samples-20261117`（ae69da1c）待 cherry-pick；父仓库未提交项（AGENTS.md 改动、scheduler/nodes.conf、agents/findings.md、iter 未跟踪文档）要按具体路径提交；不再使用 Fable，二次意见用 advisor。
- 消融：v3两探针及64例四臂门槛已通过，正式32000例已冻结并提交，每任务12h；用户直接改为seed42限定4090、seed314159限定preston，禁止改nodes或重复提交，本回合等结果，不提交／合并。旧数据独立保留。[最新结论](agents/fuzz_strategy_20261112/exp/ablation/result.md)。
- Codex 插件已改为固定单个 broker 并接入托管 app-server，补丁见 `tools/codex-plugin-patch/`。


- 2026-11-16 全符号短探针接续收尾：仅undo LOAD／STORE，T16／程序15m／外限20m；约13分钟取消并确认。12分钟预算失败占比93.29→92.59%／92.88→94.98%；STORE后段RSS增长加快。下一步建议失败入口短预算试探，不实施／提交，未作judge或长跑，无遗留进程。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-16 预算与证明候选收尾：A／B／C／D均未整体过合并比例门，全部退出确认，不judge、不提交。D43项有限验证／release通过，但LOAD比例下降，STORE仅优于undo；不延长。后续12→30→60→至多120分钟，数据有希望才升级，含停止宽限的总外限≤2h。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-16 全符号配置二分已完成：同9b/旧IR的9项STORE T16短测全部退出，实际外限20m、每批≤3；PMP启用组能独立重现约97%预算失败，非对齐放大内存/收敛成本。双关588.621s complete；PMA misaligned字段未见改善证据。70项差异及数据见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 顶部；不改源码、不提交，缓存A/B/C/D暂停。
- 2026-11-16 全符号超时现状：64GiB复验9小时+未完成已停（RSS峰值LOAD 20GB／STORE 36GB，耗时才是主矛盾）；undo、A–E共6个候选（缓存复用／缩预算／延迟查询）均未过门，不再做同类变体。配置二分：符号PMP是主因、非对齐放大（仅诊断，用户明确不能砍目标，只能靠path merging等通用机制）。最新诊断：pmpCheck 64轮循环在8192步预算内只走完13轮，一次失败约985次查询。Codex改做结构性方案（循环按迭代边界合并），并交Fable子代理评审（[汇总](agents/fuzz_strategy_20261112/exp/fullsym-timeout/advice-brief.md)）。定位问题的实验：30秒或1—2分钟起步，缺数据再5/10分钟，已证有效才长跑、最长2小时（见AGENTS.md「实验规矩」）。[议题状态](agents/fuzz_strategy_20261112/status.md)。
- 2026-11-16 scheduler在途任务热切换：阶段1–4已实现，隔离测试17/17、14/14、回归47/47通过，提交`4e7718af`在`feat/sched-handover-20261116`，未合入待评审；首次部署需等旧批次结束。Codex工具改为仓库自带`tools/codex-companion/`（官方插件已卸载）。
- 2026-11-16 分工调整（用户定）：**全符号 LOAD/STORE 的生成与超时攻坚移交主 Agent（T1 话题）**，在跑的两个 Codex（分段合并、查询去重）一并移交，现状与控制方法见[移交说明](agents/fuzz_strategy_20261112/exp/fullsym-timeout/handover-to-main.md)；T2 话题回到**消融实验（v3 正式 4 个任务，因 daemon 缺 `--continue-on-error` 被连带取消后已重新提交）和 loop 相关探索**。共享 daemon 必须带 `--continue-on-timeout --continue-on-error`，否则单个任务启动失败会全局停止。


- 2026-11-16 通用查询去重保留为独立提交53a83324：16项有限回归、关闭合并诊断6/6 judge通过，985→800查询；未合主线，待分段稳定后整合及非退化／叠加复验。旧5m LOAD比例下降、版本前置和共享调度事故均保留；本路11项已全收尾。[交付](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter-dedup-result.md)。（2026-11-16 更新：去重已合入 isarch 96c41a82；与分段的整合见上面“超时攻坚”条。）


- 2026-11-16 通用分段＋去重已交付独立提交（纯分段6c22584f、叠加e37858ba，共同9b基线）：15／32项定向回归及各6/6完整judge通过；同T32、2m程序／3m外限短测确认STORE21次热点成功分段、代表查询900→732，但STORE合并/终态和RSS未过非退化。能力和提交保留，不自动合生产主线；新增11项全退出确认，无遗留、不push。最新结果取代此前“分段/叠加待验”状态，详见[状态](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。 （2026-11-16 更新：用户决定两版合成一条线继续优化，不再分别评估。）

- 2026-11-17 全符号合并话题最新：69a12005仅加同Context诊断，短测确认原区域solver增量/搜索状态是主要放大器（同AST第8轮2.72→0.65秒），一律fresh仍有慢反例。6项回归/fmt/release通过，7项探针退出；未改生产策略，完整DAG目标仍在。[状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。

- 2026-11-17 全符号合并话题：a8051515仅保留默认关闭的迭代前缀固化；LOAD同第9轮约少44%累计SMT秒，STORE未改善。10项回归/fmt/release及6/6旧PMP OFF judge通过，11项短任务收尾；未改生产策略，完整DAG和通用非退化待验。[当前状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


2026-11-17 出口统一验证：独立26f候选保持默认关闭，T32同二进制30秒LOAD/STORE吞吐48→16／32→14，查询回退区域外，无完整轮次改善；6/6旧judge通过，但PMP五份短测未完成，语义门未过。区域回归仅复现基线同3失败，未新增失败；7任务已退出，不提交、不合入，clause≤2h仍待解决。 [证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 断言义务收尾：修好本分支3项回归（96c41a82均通过），最终区域107/107、查询去重11项及6份旧judge通过；T32短测推进到64轮展开但未完成出口提交，五份PMP输入仍未完成验证。12项任务已退出，保留默认关闭候选；未push/合入，后续选项见报告。 [证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 义务域修订停止：4份补采检查在入口/前序/类型域下cfg=0x10、A=NA4反例仍SAT，固定模型复核通过；加回自身成功条件才UNSAT。按停止条件停STORE30秒，T32终态/分钟32→14，目标完整提交0；107区域/14查询义务/2诊断回归通过，2探针均退出，默认关闭未提交。 [证据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 纯函数摘要原型按简报收尾：指定独立树基于 Isla `516b4608`，通用分析器确认真实闭包五项读集；2–4 轮合成摘要完整返回／正常域／读取守卫等价及失效通过。24 项定向、真实 IR 1 项、区域 111 项（5 忽略）、查询义务 14 项通过；默认关闭、未提交、无在途。真实 64 轮仅留下一步方案，未做构造／性能／judge。[结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#纯函数摘要原型)。


<!-- pmp-small-count-20261117 -->
- 2026-11-17 PMP小条目诊断已收尾：仅诊断count=0/2/4，24项30s/120s探索均未完整；count=0仍有pt_walk预算失败，64条目目标未达。部分DAG读回成功，resident因缺字段/截断未完成成对核对。29项全退出、OOM0，未改源码/模型/基础配置、不提交。[诊断结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)、[当前状态](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


### 延迟 Z3 作用域候选待办（2026-11-17）

- 补齐PMP=2两份输入的judge接纳/过滤及后态一致认证；当前两侧均未进入判定阶段。
- 核对64轮提交后的慢查询、固定工作量RSS与完整DAG；候选默认关闭，不提交/合并/push，本路10项已退出无在途。[本轮边界](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域)。


<!-- whole-clause-20261117-current -->
2026-11-17 整条clause运行已收尾（更新上文第③项）：两线各32次PMP64轮提交，后续明确卡在PMA范围查询（中位STORE65.6s/LOAD47.5s）；STORE226s触32GiB scope OOM，LOAD数据足够后取消。正常终态均0、无完整DAG；2项全退出、无本路在途，不升档、不提交。剩余PMA查询及内存优化、完整clause验收。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#整条-clause-运行)。


<!-- no-smt-current -->
无 SMT 路线的后续阻塞：LOAD 内存归因已完成，bf1ef7a2 冻结程序本机 T32 采样在 91.63s 的 RSS 32.959GiB 中，Rust 存活堆约31.002GiB、Z3约0.579GiB，合并记录载荷深复制24.569GiB；返回前沿历史随轮数二次增长，下游继续复制。下一步共享不可变历史／载荷（本轮仅描述，未实施）；未取64GiB时刻快照，STORE形状终止、a+b缺声明、完整DAG仍待解决。4请求全退出，无在途，不改源码／不做Git写操作。[内存归因](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因)。


## 合并历史共享候选（2026-11-18，最新）

共享候选已在指定caa1b084独立树完成；LOAD100秒末次RSS11.082→7.852GiB，限定回归通过。关键PMP=2 judge触96GiB scope OOM、0输出，语义门未过；8请求全退出，不提交／合并。后续先处理resident按路径／有界批次恢复判完释放，再复验，完整DAG目标仍开放。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并历史共享)。此前归因条目的“下一步共享”只指该历史回合。


<!-- ast-simplify-20261118-current -->
表达式化简与共享评估已收尾：5份PMA公式已有约99.935%重复出现共享，额外化简未减内部化规模、完整重放无稳定收益，按brief不实施、不合并。本路6项全退出、OOM0；未化简事务assumptions及完整DAG仍未验证。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#表达式化简与共享)。


<!-- config-layout-20261118 -->
**配置统一迁移候选（2026-11-18）**：实现和限定回归完成，默认ITYPE样本逐字节相同。树外scheduler与78份Sail配置仅提供迁移补丁，待Claude应用后整合，当前不切换现用二进制；全exec短测未完成。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移)。


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮（授权选项 B 前的历史阶段）：复用审计和共享核心方案已交付；仅合入固定上游为f0f916bf，未重构／补死臂。19去重、5历史、56配置及fmt通过，区域两次栈溢出、集成夹具编译失败；新性能／judge未执行，请求0。不合回isarch、不push。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第三轮)。

<!-- unify-smt-nosmt-20261118 -->


**有/无Z3统一独立候选（2026-11-18收尾）**：105处审计、20处D判定下沉，保留1处帧所有权D及普遍结构剪枝；默认字节对照、无SMT零check/全未认证和SMT32次PMP64提交的有限门通过，5执行退出/OOM0。未提交/合入，无本任务在途；全量准则、完整DAG/STORE/PMP2仍未签收。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一)。


<!-- fold-const-20261118 -->
2026-11-18 条件恒值折叠收尾：fc7cc763独立候选，共用Jump结构判定与单臂执行，默认关闭。有限回归/release通过；16项全退出，解包叶子开启侧归零但五分钟正常候选速率LOAD -81.3%、STORE -70.2%，不改默认、按简报跳过judge，不提交/合入。[报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠)。


<!-- flat-merge3-option-b-current -->
平铺第三轮合入前核对已完成。候选 `0bc1af75` 对 `ddddefc8` 的默认 ITYPE 逐字节一致，默认递归 PMP=2 两输入有限签收及 8 线程区域 148 项通过。PMP64 120 秒默认＋defer／lazy 的候选 LOAD／STORE 为 0／1 次，基线 0／5 次，历史配方候选 32／32 次。当前默认参数门槛未过，暂不建议合入。9 项请求确认退出，OOM 0。 [合入前核对](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-merge-ready)。
<!-- /flat-merge3-option-b-current -->

<!-- arm-error-leaf-20261118 -->
2026-11-18 臂内执行错误叶子收尾。候选默认关闭，WIP `847ed6a1` 已在指定分支合并 `isarch@ef5e571b` 至 `07aa32fa`，合并后限定回归和 release 通过。合并前五分钟 STORE 正常终态 281.21→212.31/分钟，性能门未过，未调度 PMP=2 judge。24 个请求退出确认，候选未并回主线。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)。
