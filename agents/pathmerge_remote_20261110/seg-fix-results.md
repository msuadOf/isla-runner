# seg／整寄存器修复结果（2026-11-14，尚未达标）

> 最新（2026-11-14 20:47:39 +0800）：目标仍未达标。R21 VSRE实际60秒SMT错误；其余四个R21—R23原次被共享control显式取消，未满2h、不作性能判断。R24直接坐标模型严格IR78.642秒／MRET8.165秒通过且旧4 MRET一致，只提交新的VSRE代表及旧4 VSRE终态检查；预算保持。

**目标未达成：保留的统一候选R15九项全部完整给满2h后仍未完成，0/9 PASS。** R16放宽单次推演预算的VSRE代表也满2h未完成，已恢复R15默认值。只有历史R8的VSRETYPE在5108.277秒完成3194条、全部错误／超时／未完成0；该结果不改署新版。

## R15逐项当前结果（2026-11-14）

耗时含监督开销，命令外限均为7200秒。

R15已结束9/9项，均完整给满2h后未完成，0/9通过（error_count均0、无完整summary）。本任务主控／等待器已退出，预约0。R16单VSRE对照外限未完成／7200.205秒，工作默认值已恢复8192；保留R15源码，性能目标未达成，未合入。

<!-- SEG_R15_TABLE_BEGIN -->
| R15 clause | 当前结果 | 秒 | error_count |
| --- | --- | ---: | ---: |
| VLSEGTYPE | 外限未完成 | 7200.571 | 0 |
| VLSEGFFTYPE | 外限未完成 | 7200.744 | 0 |
| VLSSEGTYPE | 外限未完成 | 7200.576 | 0 |
| VLXSEGTYPE | 外限未完成 | 7201.069 | 0 |
| VSSEGTYPE | 外限未完成 | 7200.253 | 0 |
| VSSSEGTYPE | 外限未完成 | 7200.240 | 0 |
| VSXSEGTYPE | 外限未完成 | 7200.565 | 0 |
| VLRETYPE | 外限未完成 | 7200.714 | 0 |
| VSRETYPE | 外限未完成 | 7200.376 | 0 |
<!-- SEG_R15_TABLE_END -->


## 已实施的修改

| 修改 | 原问题与处理 | 验证边界 |
| --- | --- | --- |
| 通用原语效应分类 | 当前打印／睡眠实现只返回Unit，不输出或访问状态，按实际实现归Pure。消除PMA／HTIF中的打印拒绝；真实IO、设备和其他外效保持拒绝 | API、函数地址碰撞、返回值及无trace变化的debug／release检查通过；不按模型函数名匹配 |
| 通用有符号幂除法／余数 | 将可证明为零或单置位的除数改为等价位运算，支持低位截取／零扩展；不放行负数符号扩展 | 小位宽全域与128位零／MIN／符号边界通过；不读取路径前提 |
| 两处等价模型改写 | get_sew_bytes改为2^(p-3)，原保留编码检查保持；整寄存器对齐改5位r & (nf-1)==0，nf类型仍为1／2／4／8 | 合法字节域及完整32×4=128组对齐参数相等；严格R12 IR生成502.677秒，新IR无该宽余数 |
| 标签域表示 | 联合类型合法标签按连续段编码无符号闭区间，保留全部值、重复／缺口／边界语义 | 旧700连续标签2801节点的红灯转绿；32位符号域新旧集合不等式UNSAT，含跨符号位及u32最大端 |
| 函数出口死亡局部槽 | 仅在虚拟出口或直接End处删除既有活跃性分析证明死亡、未取地址的旧局部槽，保留RETURN／let／寄存器和普通join规则 | 四种小IR结构返回／覆盖等价，取地址与活跃旧值保护通过；冻结真实IR确认147→254 End及zz419死亡。R15实际VLX的union_payload拒绝已消失 |
| 条件RAM写和读取条件共享 | WritesMemory仅由显式完整状态契约的回调放行；SeqMemory合并当前数组。读写事件保存guard，样本／缓存／JSON只保留执行事件；不同读取guard通过已有SMT定义共享 | 条件写、写后读、兄弟帧隔离、错误后态拒绝、缓存往返及终值过滤通过；不增加check_sat。该能力的整体性能收益未签收 |

R15完整库**919通过／9忽略**，附带、缓存和文档测试通过；真实IR静态检查1通过，fmt／完整补丁apply-check／本次致命问题自审通过。条件RAM的原受测阶段另有实际数组35项和终值过滤1项通过。组件验证不能替代九项2h验收。

## 实际结果与剩余问题

R15 VSRE在2h末次有3980次step_budget拒绝；VLX的union_payload拒绝已消失，仍有step_budget320、掩码初始化state_effect64及参数retry_operand64。步骤预算只决定一次合并尝试是否回退普通执行，不截断普通路径。拒绝／fork计数不是墙钟占比，不能据此签收加速或完整覆盖。

R16独立把一次推演预算8192放宽65536，其他参数不变。其VSRE在同一preston用7200.205秒外限未完成，error_count0、无summary；末次544次拒绝全部step_budget、fork1054，仍未达标。920库／9忽略、release及MRET2.713秒／旧4输入全接纳且后态一致只说明组件通过。工作源码已精确恢复R15／8192默认，R16产物完整保留，未采用该默认值改动。

R11／R12曾出现实际60秒SMT错误，R13／R14三个代表各已完整给满2h仍未结束；这些历史版本结果与无效夹具失败保留在[阶段记录](seg-fix-history.md)，不静默改成当前PASS。当前查询错误虽未在R15已结束项中重现，完整九项性能仍未解决。名称转换等纯计算的重复工作及掩码合并边界尚待优化；没有确认它们各自占多少墙钟时间。

## 版本、命令与交付

独立Isla工作树为`.worktree/seg-fix-20261112/`，分支`fix/seg-20261112`，基于31a36d2f＋round9继承dirty。模型为`.worktree/seg-model-20261112/`，cbb4766f＋round2冻结源码及上述两处改写；原八份IEEE接线保持。继承内容与本次增量单独记录，不提交别人的内容。未合入主源码、推送、提交或改gitlink；主scheduler及其他任务／队列／锁未改。

全部真实isarch只在远端执行，本机仅编译、库测试和静态检查。使用本任务冻结的原生scheduler副本`run_remote.py --watch-queue`，4090负责五load、preston负责四store；同一版本／目标只在所属节点一次。T16、default、path-merging、内外120m、不限执行次数；无workaround、ordered_symbolic_retries、PPN绕过或固定x1。等待使用文件事件，不轮询远端任务。保留32GiB／可用20GiB资源保护；本轮已结束R15／R16目标均为外限，非资源终止。

- [R15完整自有补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-r15.patch)、[模型补丁](../../.worktree/seg-fix-20261112/seg-evidence/seg-model-r12.patch)、[自审](../../.worktree/seg-fix-20261112/agents/seg_fix_20261112/review.md)。
- [R15库检查](../../.worktree/seg-fix-20261112/seg-evidence/library-tests-r15-final.log)、[真实IR出口检查](../../.worktree/seg-fix-20261112/seg-evidence/r15-real-ir-shared-end.log)、[来源及参数](../../.worktree/seg-fix-20261112/seg-evidence/provenance-r15.json)、[IR生成](../../.worktree/seg-fix-20261112/seg-evidence/ir-r12/generation.json)。
- [R15逐项汇总](../../.worktree/seg-fix-20261112/seg-evidence/summary-r15.json)、[load原始结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r15-load-available-1/results.jsonl)、[store及R16原始结果](../../.worktree/seg-fix-20261112/seg-evidence/remote-r15-store-available-1/results.jsonl)。
- [R16独立结果](../../.worktree/seg-fix-20261112/seg-evidence/summary-r16.json)、[R16相对R15增量](../../.worktree/seg-fix-20261112/seg-evidence/seg-r16-over-r15.patch)、[恢复R15工作源码记录](../../.worktree/seg-fix-20261112/seg-evidence/working-source-restored-r15.json)。

本任务两组主控、等待器和观察器均已退出，两节点预约均0，所有实际进程组清理完毕，未记录owner_release_pending；不清理或修改其他任务的owner。最后VLSSEGTYPE用7200.576秒外限结束，error_count0、无完整summary。工作源码与`source-r15`一致，复用对应919库验证，没有重复测试；`target/release`中的历史构建仍属R16，实际运行按上述明确冻结二进制区分版本。

[最终退出及来源核对](../../.worktree/seg-fix-20261112/seg-evidence/final-audit-r15.json)确认12个实际条目各只有一份执行结果（R15九目标＋MRET、R16单目标＋MRET），R15九目标均外限结束且无完整summary，工作源码与冻结R15一致。


## R17：CPU与Sail行成本采样（2026-11-14，准备中）

按用户后续指示，先对VLSEGTYPE、VSSEGTYPE、VLRETYPE各实际采样一次，再决定优化；不再放宽任何预算。R15九项0/9及R16失败结论保持。独立观测版只在R15上增加默认关闭、不会随路径回滚的SMT调用点累计，不改变执行、模型或求解策略。

使用现有三节点共用热队列及当前scheduler资源保护，与fflags／浮点线排队。CPU窗口与完整路径／RSS曲线分别记录；原生CPU栈的包含占比可以重叠，不相加，不将逻辑路径累计时间当整体CPU比例。三代表已按优先级90原子追加共享队列，原67项逐条保持，共70项；等待fflags在途和既有目标结束，不另开controller。不宣称瓶颈已证实。

观测回归1项通过（先确认缺实现红灯）；独立release133.977秒、fmt检查通过。采样夹具用普通C程序验证CPU开关、非零PT_LOAD地址换算、scheduler cache符号链接映射及资源曲线；49个CPU样本、30个资源点通过，不是isarch性能结果。开发期曾发现异步文件关闭／文件名和子进程报告等待问题，均已在派发前修复，未启动真实clause。perf试探被本机paranoid=4拒绝，未改系统权限，采用T2已经验证的gperftools。

- [三项来源和预算](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/source.json)、[观测增量](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observe-over-r15.patch)、[队列追加证据](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/submitted.json)。
- [采样脚本](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/driver.py)、[地址解析](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/cpu_report.py)、[夹具结果](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/sampler-check.json)。


### VLSEGTYPE首个CPU窗口：瓶颈已直接量出

本机由共享scheduler正常准入，T16；未手动指定节点。120→240秒的CPU窗口共136513个样本，实际求解仍继续原次7200秒。

| 观测 | 样本占比 | 含义 |
| --- | ---: | --- |
| Z3在SMT调用中的CPU | 98.792% | 主要是求解，不是仅凭计数猜测 |
| Z3在SMT调用外的CPU | 0.869% | 包括AST等库内工作，不混作求解 |
| try_region包含栈 | 99.157% | 与SMT占比重叠，不相加 |
| 合并区域内、SMT之外 | 0.125% | 该窗口解释／复制等开销占比很小 |

最常见的Isla求解调用栈是`check_sat_with_for_bool`，Z3自身热点集中在`ctx_simplify_tactic::imp::simplify_app`、`ctx_propagate_assertions::simplify`及SMT传播。到242.801秒，物理累计78221次受保护Z3调用、0超时、3585.998线程累计墙钟秒；它跨16线程重叠，不能当成整项墙钟。Sail热点为`core/range_util.sail:22`（range_subset的无符号比较与合取）及`sys/pma.sail:112`（PMA区域匹配条件）。这是大量正常SMT调用累积的成本，没有本窗口单次60秒错误。

250秒资源快照：RSS2.048GiB、fork201、解释完成但尚未保证最终模型成功的路径50、合并尝试6847／成功6674。完整2h增长曲线仍在记录，不能从这4分钟外推通过或峰值。另两代表仍按同一冻结R17等待独立采样，不用此项冒签其CPU占比。

[CPU原始解析](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLSEGTYPE/midway/cpu-report.json)、[Sail行与资源分析](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLSEGTYPE/midway/analysis.json)、[增长数据](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLSEGTYPE/midway/growth.csv)。

### R18实现中：仅移植完整查询前缀复用

依据上述直接CPU证据，在独立候选源码移植T2的选择性RegionQuery；冻结R17二进制、其余两项采样输入及在途任务保持。仅在事务内、default、原本会新建完整快照的昂贵查询中共用第二solver，按共同AST前缀撤销变化后缀；原路径／全部缓冲／活动臂／目标约束都保留。普通小查询与显式增量保持原策略，不放宽预算、不移植T2的异常格式或模型补丁。强化前缀回归已经在旧实现下红灯；组件及性能结果待实测，未宣称优化通过。


进一步核对实际ELF调用点：122112／136513＝89.451%的CPU样本，其Rust返回地址`0x75ae57`紧跟`call Z3_solver_check`，另5956个样本的`0x75ae45`紧跟带假设的`Z3_solver_check_assumptions`。这里来自`check_sat_with_strategy`的目标条件列表原本非空；转为空列表只发生在独立快照路由，因此已确认主要CPU确实花在R18拟复用的昂贵查询路径上，而不是仅看`check_sat_with_for_bool`名字作推断。[实际二进制反汇编](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLSEGTYPE/midway/check-disassembly.txt)。

R18组件已通过：完整查询回归17项；受影响库921通过／9忽略，含事务、缓存模型和超时边界；fmt通过。独立release74.878秒完成，未使用组件结果代替实际加速或完整clause通过。

R18已追加同一个共享队列：`SEG_R18_MRET`（旧4份输入回归、优先级89）及依赖其完整通过的`SEG_R18_VLSEGTYPE`（完整7200秒、优先级88）。三项诊断优先级90，因此两项候选排在它们之后。原70项逐条保持，共72项；没有另开controller、改资源保护或覆盖在途版本。[候选来源](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/source.json)、[最小增量](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/prefix-over-r17.patch)、[致命问题自审](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/review.md)、[入队证据](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/submitted.json)。尚无候选性能结果，不提前启动其余八项。


### 等待期间的自动推进与记录

三项诊断的CPU、Sail成本及完整增长记录，均由本地文件事件触发后处理并追加本报告。R18只有在旧4输入和VLSEG代表均真实完整通过时，才会向同一共享队列追加其余八项；缺summary、错误／未完成／超时或旧输入未接纳均不会放行。放行门的隔离夹具验证17种不完整结果全部拒绝、原他人条目保留、八项目标参数保持且恢复时不重复派发；夹具未启动scheduler或isarch。

三个管理观察器已经明确脱离交互会话，输出写自有日志；旧交互观察器退出143仅属管理脚本接续，未停止、重启或重复任何isarch／scheduler实验。原共享controller继续管理任务，不建私有controller；该流程不自动切换主基线或gitlink。

[自动放行脚本](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/finish_campaign.py)、[隔离门验证](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/campaign-check.json)、[CPU／增长发布](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/publish_profiles.py)、[管理进程记录](../../.worktree/seg-fix-20261112/seg-evidence/detached-observers.json)。所有真实结果仍待原生共享队列实际执行，未据此预签九项PASS。


首VLSEG按Sail起始行合并各比较子表达式后：`core/range_util.sail:22` 1193.203线程秒、占已记录SMT线程墙钟33.27%；`sys/pma.sail:112` 297.371线程秒、占已记录SMT线程墙钟8.29%；`sys/platform.sail:30` 183.694线程秒、占已记录SMT线程墙钟5.12%。这些调用只各计一次，子位置合计不重复计算；该比例是SMT调用墙钟分布，与前述CPU百分比分开解释。


## 2026-11-14规则切换：已运行任务保留，新任务使用daemon

旧共享R17 VLSEG已自然7200.284秒超时，error_count=0、无完整summary；实际节点经进程／状态核实为本机，原preston登记只用于保护该项，结束后才释放。两小时1440次左右的资源记录中采样峰值RSS3.193GiB、末次3.143GiB；末次fork2425、解释完成938、合并137110次／成功134530。不是内存爆炸导致停止，仍未完整通过。[完整增长数据](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLSEGTYPE/ended/growth.csv)。

后两项按过渡期手工规则各启动一次、未重放。CPU开关由本回合手工发信号；实际窗口均168.1秒（VSSEG从约309.5秒开始、VLRE从249.8秒开始），不把它们写成120秒窗口，计算预算仍严格120m。

| 代表 | CPU样本 | SMT调用内Z3占样本 | 全部SMT／Z3栈占样本 | try_region包含栈 |
| --- | ---: | ---: | ---: | ---: |
| VLSEGTYPE | 136513 | 98.792% | 99.736% | 99.157% |
| VSSEGTYPE | 187733 | 95.867% | 98.518% | 92.941% |
| VLRETYPE | 46449 | 90.773% | 98.831% | 89.276% |

包含栈重叠，不能相加；不同节点计时采样率可能不同，不把样本总数当CPU秒作跨节点速度比较。三项Sail热点均集中`range_util.sail:22`、`pma.sail:112`；在该次读取时VSSEG／VLRE物理Z3超时均0。后两项原次继续2h以收完整增长记录，不用中途样本冒签PASS。[VSSEG分析](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VSSEGTYPE/midway/analysis.json)、[VLRE分析](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/observations/SEG_R17_PROFILE_VLRETYPE/midway/analysis.json)。

R18 MRET手工实测12.285秒完整退出0，旧4输入全部接纳、后态一致，summary的错误／超时／未完成／遗漏／pending／sampled均0。[实测](../../.worktree/seg-fix-20261112/seg-evidence/manual-20261114/R18-MRET-result.json)。据此启动VLSEG代表，尚无其完整性能结果。

| 当前手工任务 | 节点 | isarch PID | 最迟结束时间 | 完整日志 |
| --- | --- | ---: | --- | --- |
| R17 VSSEGTYPE | public-Super-Server | 1124151 | 2026-11-14 13:49:26 +08:00 | `.worktree/seg-fix-20261112/seg-evidence/r17-profile/cases/VSSEGTYPE/raw-manual.log` |
| R17 VLRETYPE | preston | 590445 | 2026-11-14 13:50:26 +08:00 | `/home/baiyifan/isla-runner/seg-manual-20261114/r17/VLRETYPE/raw-manual.log` |
| R18 VLSEGTYPE | public-Super-Server | 3038928 | 2026-11-14 14:18:44 +08:00 | `.worktree/seg-fix-20261112/seg-evidence/r18-prefix/cases/VLSEGTYPE/raw-manual.log` |

上述进程保持，不杀、不重放。节点登记已迁移为manual-claims中的seg专属JSON，只作信息登记，不互斥；不覆盖他人info.json。内存停止线为该节点available低于2GiB，已核实本机约206GiB、preston约52.7GiB，磁盘分别约73.5／361GiB。旧自动追加器、自写等待器均已停，只停止了seg管理进程；以后由人工ssh/ps/status轮询和一次性结果处理推进，不使用cron／自写等待脚本。

最新6adba182 daemon已核实常驻。之后新增实验优先用append_queue.py追加全局唯一ID，使用现有daemon的动态核数／冷却，不新起controller、不停daemon。旧手工任务继续原次完成，不迁移或重复提交。所有执行／SMT／推演预算保持；旧规则及上方旧自动化说明仅适用于切换前历史。


### 最新常驻daemon与非互斥登记（6adba182）

用户新规则取消每节点互斥，manual-claims现在只记录任务；三个在途手工进程均经ps核实，保持原样，不杀、不重放。各自登记为节点目录下`seg-r17-vssegtype-1124151.json`、`seg-r17-vlretype-590445.json`、`seg-r18-vlsegtype-3038928.json`，只迁移／删除seg自己的旧info.json，未覆盖别人登记。

常驻daemon已用sched_ctl核实运行；未起新controller或停止daemon。R18余八项完整argv／cwd／timeout120m的描述已准备于[daemon-batch-rest8.json](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/daemon-batch-rest8.json)，尚未提交，先等现有VLSEG代表完整通过。之后只调用append_queue.py，不重放已有手工任务。三个进程、日志、最迟结束时间见[ACTIVE.json](../../.worktree/seg-fix-20261112/seg-evidence/manual-20261114/ACTIVE.json)。


### daemon状态变化（只读取证，未操作启停）

之后一次sched_ctl状态读取显示PID2981475已不存在，exit.json的return_code=130，队列22项取消／1项结束。seg没有向daemon提交新任务，也没有执行stop／restart或启动controller；三个手工进程均仍存活、error0。待R18代表结论后再核实daemon是否可用，不把上述调度退出记成seg性能失败。[后续八项描述](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/daemon-batch-rest8.json)仍未提交。


### R17三项完整收尾及R18结论（2026-11-14）

三项R17均自然跑满原次2h，退出124、error0、没有完整summary。三份CPU证据齐，正常SMT调用累积为主要开销；全部物理SMT timeout观测为0。完整增长中内存持续缓慢增长，没有内存停止线触发。

| clause | 节点 | 实际秒 | 采样峰值RSS GiB | 末次资源采样解释完成／fork | 最终日志解释完成／fork |
| --- | --- | ---: | ---: | --- | --- |
| VLSEGTYPE | 本机 | 7200.284 | 3.193 | 938／2425 | 938／2425 |
| VSSEGTYPE | 本机 | 7200.975 | 4.137 | 3293／7896 | 3321／7972 |
| VLRETYPE | preston | 7200.172 | 7.113 | 2670／5377 | 2699／5430 |

[三项实际增长曲线](../../.worktree/seg-fix-20261112/seg-evidence/r17-profile/growth-r17-three.png)；后两项手工资源采样较疏，连线仅作趋势提示；路径计数早于最终模型，不能当PASS。

R18 VLSEG原次自然7201.156秒退出124，error0、无完整summary；未杀、未重放。前缀复用还不足以达标，不提交其余八项。最后一次在途采样RSS约5.29GiB，已收尾后的日志fork4315；中途未启用完成路径日志，不能把未知数写0。[评分](../../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/cases/VLSEGTYPE/manual-result.json)。只删除已核实结束的seg专属登记，现无seg在途实验。

常驻daemon最近状态再次为absent、return_code130、18项cancelled，seg只读核实、未操作启停。最新用户规则优先已有daemon，不另起controller；不可用时沿已授权手工规则核实节点再放。下一步R19仅移植T2有效模型见证和无上下文化简，减少重复布尔查询；[方案](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/plan.md)。预算保持8192／深度16／T16／default／120m，不预签性能。


### R19已冻结／真实代表在途

只移植有效SAT模型见证与无上下文化简，完整前提、相反条件UNSAT证明及错误传播保持。新增3项先红后绿，最终受影响库924通过／9忽略，fmt通过，release110.504秒。首轮4个旧测试因缓存命中／恒假省查询／模型求值计数变化失败，已在同轮修订为检查真正求解的目标，并单独限制实际求解次数；未改变任何执行预算。[增量](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/witness-over-r18.patch)、[自审](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/review.md)、[受测来源](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/source.json)。

已有daemon仍absent，未新起controller、未动他人队列。4090启动前5分钟load8.37／48核，available44GiB，磁盘4.2TiB。该节点未有seg自有同步目录，本轮只同步一次R19二进制、原IR／配置／旧4输入和运行库，后续病例共用同一runtime，不重复同步。MRET真实8.169秒完整退出0，旧4输入全部接纳、后态一致，所有bad计数0；[评分](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/MRET-result.json)。此项只作功能回归，不作seg性能PASS。

R19 VLSEGTYPE只在public-4090server启动一次，isarch PID3898144、timeout PID3898143、launcher PID3898142，最迟2026-11-14T16:43:05.802252+08:00结束；日志`/home/baiyifan/isla-runner/seg-manual-20261114/r19/cases/VLSEGTYPE/raw-manual.log`，产物同目录。登记`manual-claims/public-4090server.d/seg-r19-vlsegtype-3898144.json`只作信息，不互斥。T16／default／path-merging／120m／单次SMT60秒／推演8192／深度16保持，不限执行次数、无workaround。完整结果待原次自然结束，余八项未放；本回合用单次ssh检查持续收结果，无等待脚本／cron。


### R19在途期间：循环边界证据与独立模型候选准备

保持R19唯一原次不动，未提前签收或停止。用已编译库的正式DefParser与FunctionRegions接口只读解析原IR（不是isarch求解）：VLSEG pc110／284均join End337、VSSEG pc76／179／184均join End226、VLRE pc82／191均join End244，且都含回边。[完整边界表](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/cfg-boundaries.csv)。这确认热点区域会包含后续循环；与R18的4644次step_budget拒绝结合，是优化边界的直接结构依据，计数仍不冒充CPU比例。

已建另一独立模型树`.worktree/seg-model-loop-20261114`、分支`fix/seg-model-loop-20261114`，继承R12输入并单独记录继承内容；只改九个process函数所在的vext_mem_insts.sail。候选保存首次需返回的故障并跳过后续循环架构操作，成功时照旧清vstart；前置早退、访存／回调顺序和Ok(false)内部错误保留。FOF后续元素截短与当前字段行为完整保留。Isla继续冻结R19，所有执行预算与输入不变，候选尚未运行任何isarch。

通用控制流差分关系UNSAT，漏保护／覆盖首故障／故障后清vstart／改变FOF返回策略四个负例均SAT；完整语义理由和验证范围见[自审](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/semantic-review.md)。这不是完整Sail证明或性能验收。严格SYMBOLIC／strict-var／strict-bitvector／strict-exponentials的IR生成正在本机进行，完整输出后再核实每轮／字段的实际汇合点。另备每字段分布预览，避免单次合并包住全部nf字段；未替换编译中的源码，不改受测版本。


首版R20严格IR生成已完整退出0，用时1479.892秒，只见既有常规警告；源码与IR来源保留于[首版manifest](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/ir/generation.json)。同一正式CFG接口确认：VLSEG原mask分支全函数End变成同一元素继续点，内层故障分支变成35节点无回边区域；VSSEG／VLRE也出现本轮内的局部汇合，[逐点数据](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/cfg-v1.csv)。这只签收严格生成与结构变化，不签整体加速。

首版mask区域仍包住nf字段循环，因此在正式实跑前做每字段分布：六个普通seg保持每个元素活动时只set_vstart一次，统一j循环内分别执行原活动／跳过操作；FOF固定was_trimmed为本元素入口值，保留原剩余字段及后续尾部行为。两个whole-reg沿首版。首版生成结束后才应用预览，正在单独ir-fields目录严格生成；旧版IR／源码／补丁不覆盖，不引入新执行限制。最终增量见[field-loop-over-r12.patch](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/field-loop-over-r12.patch)。尚无新isarch实验，R19原次继续。


### R19完整结论与R20正式队列（2026-11-14）

R19 VLSEG在4090原次自然7201.058秒退出124、error_count0、没有完整summary；未杀、未重放。32个资源点采样峰值RSS4.344GiB，最后有进程点在7161.084秒、累计进程CPU96026.61秒；最终fork2232，中途完成路径数未启用日志，保持未知。后段与恢复的daemon任务共享节点，不把路径吞吐差异解释为严格单因素加速比。[最终评分](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/VLSEGTYPE-result.json)、[资源增长](../../.worktree/seg-fix-20261112/seg-evidence/r19-witness/VLSEGTYPE-resources.jsonl)。只删除已结束的seg专属手工登记，现无手工seg进程。

R20每字段最终版严格IR223.447秒退出0，复用Sail有效查询缓存，全部严格选项保持。正式CFG确认VLSEG活动判断pc157／故障pc278、VSSEG活动pc123／故障pc196等均为无回边局部join；VLRE访存故障也局部汇合。[最终CFG表](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/cfg-fields.csv)。源码核对九函数以外字节不变，九函数架构调用的名字／实参多重集与原来相同；原／新IR函数名集合相同。完整语义理由、归纳不变量、通用关系检查及局限保留；不称完整Sail证明或性能通过。

R20只使用冻结R19引擎，未再改Isla源码；模型最终来源见[source.json](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/source.json)、[源核对](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/source-audit.json)、[最终生成](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/ir-fields/generation.json)。所有T16／default／path-merging／内外120m／SMT60秒／推演8192／深度16及不限执行次数保持；无workaround、PPN绕过或钉值。

已有daemon恢复为PID3989016后，全部新任务改用官方append_queue；未起或停controller、未手工抢节点。显式command_task沿已验证入口携带原glibc／atomic Z3；MRET优先级45，其余40，低于既有float队列50，让原队列先走。MRET实际在4090完整23.742秒退出0、2条，summary所有bad计数0，旧4输入各接纳1条且后态一致；[实测评分](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-runs/MRET/score.json)。这是新模型／引擎的功能回归，不是九项性能PASS。

随后只提交两个不同用途代表：`SEG_T1_R20_20261114_VLSEGTYPE`验证掩码×字段边界，`SEG_T1_R20_20261114_VSRETYPE`同时检查四个R8实际旧输入；其余七项尚未提交。旧VSRE四样本覆盖写入120字节成功、vstart>=evl早退、非零vstart首访存故障、74次写入后故障；按实际IR构造器布局保类型转写，schema及11个值名字严格校验通过，**后态尚待新模型重新确认**。初版展示名字有两处不等于真实IR名字，已修正，未用于运行、未算语义PASS。[旧样本来源](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/old-vsre-source.json)、[实际格式核对](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/sample-shape-check-final.log)。

一次性score_daemon.py只读取本线已完成任务的实际完整JSON／检查报告，不等待、不调度、不触发新任务；不会用daemon退出0代替T1。两个代表结果待现有daemon资源派发与原次结束。[入队描述](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-batch-representatives.json)。


### R20控制流证据修订与R21候选冻结（2026-11-14）

**修订：此前“store热点也已局部join”的结论撤回。** cfg-v1.csv／cfg-fields.csv使用terminal_calls=[]，遗漏真实执行的函数终止摘要。补齐实际配置、insert_primops和25个不返回调用后，load的局部join成立，store仍是FunctionExit并包含后续循环；权威改为[cfg-fields-configured.csv](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/cfg-fields-configured.csv)和[修订记录](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/cfg-scope-correction.json)。旧文件保留，正在跑的R20冻结版本不变。

R20 VSRE第一次只发生启动失败127／0.556秒：本机command_task不自动stage inputs，缺loader链接，isarch没有启动。同轮给本线任务补齐输入链接后，以新目录／唯一ID SEG_T1_R20_20261114_VSRETYPE_STARTFIX提交一次；该原次仍在本机跑，不重放。VLSEG仍是4090唯一原次。中途VLSEG attempts88411／success86538／fork1505，拒绝state_effect32、register_sequence1540、incompatible_state248、retry_operand20，step_budget0；VSRE attempts128871／success125785／fork3620，拒绝step_budget3059。快照异步，不能要求总数即时相加；register_sequence共用读／写标签，不断言全部为读环。两项尚无完整summary，无新性能PASS。

R21仅在Isla独立实验树追加两个通用改动：正常区域图将已证明不返回的调用作为死端，运行时沿已有preflight在调用任何效应前拒绝、回滚后普通执行；完整活跃性图仍保留后继，保护可能的处理读取。GlobalState的普通寄存器前态读足迹允许相反次序，以稳定并集发布，实际指令／guard／后态不重排；写偏序环、非GlobalState和外部效应规则保持。无模型函数名／PTE／CSR硬编码。

三个静态回归及读环关系检查先红后绿，M2组22通过；完整受影响库927通过／10忽略，37.78秒；fmt与release84.843秒通过。真实配置CFG确认store故障分支及活动判断已为无回边局部join，这仅是结构证据。[最小增量](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/generic-over-r20.patch)、[冻结来源](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/source.json)、[自审](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/review.md)、[真实CFG](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/cfg-configured.csv)。冻结R21未用于在途R20；任务描述和本机输入链接已备妥，尚未提交，先收R20完整结果再定。全部执行／SMT预算保持。


### R20 VLSEG原次满2h未完成，R21功能回归入队

R20 VLSEGTYPE在4090原次自然7201.750秒退出124，error_count0，无完整summary、无最终输出JSON；ps确认原isarch PID1718978已退出，不杀不重放。[最终评分](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-runs/VLSEGTYPE/score.json)、[最终合并统计](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-runs/VLSEGTYPE/final-stats.json)。VLSEG末次7182秒资源快照RSS11.118GiB；这只是已采样点，不冒称完整峰值。模型改写单独尚未达到两小时目标，R20其余七项不放。

据已确认代表结果，将R21推进次序调整为先做MRET功能回归；R20 VSRE-STARTFIX仍保留唯一原次直到终态。只调用已有daemon的append_queue.py提交SEG_T1_R21_20261114_MRET，没有起停controller、没有改在途源码／输入／预算。[入队描述](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/daemon-batch-mret.json)。旧四MRET输入与新模型后态仍须本次实际确认，不能用组件通过替代。


R21 MRET在4090实际8.324秒完整退出0、2条；summary所有错误／超时／未完成／遗漏／pending／sampled均0，旧4输入每份accepted1／consistent1／inconsistent0。[评分](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/daemon-runs/MRET/score.json)。只作为功能回归。

随后仅追加R21两个代表SEG_T1_R21_20261114_VLSEGTYPE／SEG_T1_R21_20261114_VSRETYPE（后者带R8旧四样本终态检查）；与R20不同冻结引擎，均新ID／新目录，同一实验只提交一次。R20 VSRE唯一原次仍继续，R21两项由daemon自行让路派发，未手工抢核；余七项暂不放。[两代表描述](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/daemon-batch-representatives.json)。


### R20两个代表最终均未达标；R21原次继续

R20 VSRE-STARTFIX在本机原次自然7201.910秒退出124、error_count0，无完整summary／最终输出／旧四样本终态报告；ps确认PID340663已退出。与VLSEG共同构成0/2代表通过，余七项没有提交。不能将MRET旧四一致写成VSRE旧四一致。[VSRE最终评分](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-runs/VSRETYPE-startfix/score.json)、[最终统计](../../.worktree/seg-fix-20261112/seg-evidence/r20-loop-boundary/daemon-runs/VSRETYPE-startfix/final-stats.json)。两个原次均完整给满2h后才判未完成，没有主动停止或重放。

R21两代表在4090／本机唯一原次继续，预计约21:01结束。R21读足迹循环不再拒绝GlobalState合并，因此该模式剩余register_sequence只能来自写偏序图；VLSEG约331秒时已164次。现有完整状态接口只发布各普通寄存器的最终SMT值且每寄存器一次，并不承诺逐条精确事件序列。R22候选仅在GlobalState的写序成环时稳定发布已执行的终值，普通指令和RAM事件不重排，有共同拓扑序仍沿旧规则；relaxed／历史写／外部效应和非GlobalState保持。

R22跨寄存器值依赖及原写环两回归先红后绿，关闭GlobalState仍拒绝；M2组24通过，完整受影响库929通过／10忽略（50.30秒），fmt通过，release编译中。[方案](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/plan.md)。仅准备下个通用候选，未替换在途R21、未提交R22 isarch，性能未验收。


### R22冻结／MRET通过，VLSEG单代表入daemon

R22 release86.421秒退出0，冻结二进制与来源、相对R21的最小增量已保存；致命问题自审未发现阻止代表实跑的问题。[最小增量](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/poststate-over-r21.patch)、[来源](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/source.json)、[自审及终值更新交换理由](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/review.md)。

为直接验证已确认的写序障碍，调整推进次序：R21两项仍保留完整原次，不据中途判断其失败；R22先做MRET再仅放VLSEG，未放R22 VSRE／其他七项。R22 MRET在4090实际11.417秒完整退出0、2条，所有bad计数0，旧4输入各accepted1／consistent1／inconsistent0；[评分](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/daemon-runs/MRET/score.json)。随后append_queue唯一提交SEG_T1_R22_20261114_VLSEGTYPE，daemon自主让路派发；单项仍T16／default／path-merging／120m／SMT60秒／8192步／深度16／不限次数，[描述](../../.worktree/seg-fix-20261112/seg-evidence/r22-register-poststate/daemon-batch-vlseg.json)。没有更换或杀掉R21在途进程，当前九项仍无新性能PASS。


当前在途仅下表三个不同冻结实验，均由现有daemon派发，未重放。预计结束按真实进程运行时长计算，实际以最终timeout证据为准。

| ID | 节点 | isarch PID | 预计到限 |
| --- | --- | ---: | --- |
| SEG_T1_R21_20261114_VLSEGTYPE | public-4090server | 4184288 | 2026-11-14T21:01:09.166828+08:00 |
| SEG_T1_R21_20261114_VSRETYPE | public-Super-Server | 882319 | 2026-11-14T21:01:08.428605+08:00 |
| SEG_T1_R22_20261114_VLSEGTYPE | public-4090server | 295582 | 2026-11-14T21:18:33.845635+08:00 |

[节点日志／cwd／预计到限登记](../../.worktree/seg-fix-20261112/seg-evidence/seg-daemon-active.json)。manual-claims不新增互斥占位；没有seg手工任务。observe_daemon.py只做单次取数后退出，不等待／调度／重试，资源点写各病例resource-observations.jsonl。


### R23准备：完整前提复用与临时查询目标分离

保持R21／R22三个原次不动。R17三代表SMT占主导，R18／R19完整2h未达标；继续沿用户允许的增量复用方向检查到：旧RegionQuery将主断言、事务缓冲和单次目标都作为scope断言，换目标需撤销末层。R23只让完整前提进入可复用prefix，临时目标改走已有check_assumptions；P∧T的查询关系保持，未切片或删除任何前提。事务外冷快照、小查询主solver、显式增量路径、seed／Context／tactic／SMT60秒与deadline均保持。

新回归先红后绿，覆盖矛盾目标、正反目标、有效模型、完整主前提／缓冲／活动臂及回滚；既有直接solver测试现在显式传入临时假设。初轮查询组18过／2失败均因旧接口计数断言0，已在同轮将两测试的3处事务内计数修为1，数值／边界／后态断言未弱化。最终完整受影响库930通过／10忽略，53.05秒；fmt通过，release编译中。[方案](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/plan.md)、[最小增量](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/target-over-r22.patch)、[自审](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/review.md)。尚未跑R23 isarch，不能预签性能收益。


R23 release97.983秒退出0，冻结来源见[source.json](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/source.json)。MRET在4090实际15.343秒完整退出0、2条，summary所有bad计数0，旧4输入各accepted1／consistent1／inconsistent0；[评分](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/daemon-runs/MRET/score.json)。这只作功能回归，不签seg性能。

随后仅用现有append_queue追加SEG_T1_R23_20261114_VLSEGTYPE／SEG_T1_R23_20261114_VSRETYPE，后者带R8四旧样本终态检查；R23余7项未放。[两代表描述](../../.worktree/seg-fix-20261112/seg-evidence/r23-query-target/daemon-batch-representatives.json)。与R21／R22均为不同冻结引擎，各自单项7200秒、同一实验只执行一次，已有三个在途不杀、不替换、不重放。共享节点上的版本耗时不解释为严格单因素加速比，T1仍逐项看完整summary。


R23原次实际启动核实：

| ID | 节点 | isarch PID | 预计到限 |
| --- | --- | ---: | --- |
| SEG_T1_R23_20261114_VLSEGTYPE | public-4090server | 904733 | 2026-11-14T22:10:08.500795+08:00 |
| SEG_T1_R23_20261114_VSRETYPE | public-Super-Server | 1919551 | 2026-11-14T22:10:08.046289+08:00 |

两次均由已有daemon自主派发，public同时承载R21／R22／R23三个T16 load，本机承载两个T16 store；未人为改节点或抢核，不跨节点重放。最近public available29.8GiB、本机199.5GiB，磁盘分别约4.17TiB／43.0GiB，均安全。共享CPU造成的吞吐变化须与补丁收益分开，不把跨时段路径吞吐当单因素速度比。


### R21 VSRE真实执行SMT错误与R24坐标候选

R21 VSRE在本机4623.301秒时发生实际执行CheckSatAssuming超时（60.001395秒），位置vext_mem_insts.sail:696的not(faulted)分支；daemon按快速错误规则单项取消，return_code143、error_count1。不是2h外限，不是本agent停止；其余四个不同版本实验继续原次。[最终失败评分](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/daemon-runs/VSRETYPE/score.json)。旧四VSRE后态仍未检查，不能用MRET回归替代。单次评分脚本已支持有退出证据的cancelled负例，仍须cancelled=false等全部条件才签PASS。

实际失败查询70,829字节／930行、39个声明、2个assert、883 let、413 ite、460 bvadd、147 bvule，**select/store均0**；存在128位常数与运算，声明的位向量宽度只有5／64，不能把声明宽度当所有运算宽度。[查询形状](../../.worktree/seg-fix-20261112/seg-evidence/r21-generic-boundaries/daemon-runs/VSRETYPE/timeout-query-shapes.json)。此错误不能归因于符号RAM数组；不冷启动重放该查询冒充原调用耗时。

源码有明确可消除的条件地址来源：R20整寄存器两循环在not(faulted)内递增cur_elem，合并后位置本身累积ITE。R24新独立模型树只把两函数当前位置改为当前字段×elem_per_reg+i，删除跨迭代可变cur_elem；保留所有循环条件、架构操作与首次故障语义。两函数之外源码相同，未改在途源／IR；Isla沿冻结R23通用引擎，没有模型函数名判断。[最小模型增量](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/counter-over-r20.patch)、[源码范围](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/source-audit.json)。

3825组／930325元素坐标全部相等，首／中／末／无故障前缀和vstart关系相等，三种错误变体都有反例；完整归纳理由与边界见[语义自审](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/semantic-review.md)、[坐标检查](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/coordinate-check.json)。这不是完整Sail形式证明，也不预签性能。当前严格生成新IR中，全部严格选项和预算保持，成功后仅MRET及VSRE代表，不盲放其余目标。


### 共享控制取消的四个原次：只记中断，不记2h失败

共享control.json在reload CLI的cancel列表中明确列出四个ID，daemon据此结束相应原次。操作人未由现有证据识别；本agent未调用cancel／reload，也未恢复这些ID。各项均退出143、error_count0、没有完整summary，不能据此签性能失败或PASS：

| 原次 | 实际秒 | 结论 |
| --- | ---: | --- |
| R21 VLSEGTYPE | 5714.117 | 外部共享控制取消，未满2h |
| R22 VLSEGTYPE | 4669.191 | 外部共享控制取消，未满2h |
| R23 VLSEGTYPE | 1574.312 | 外部共享控制取消，未满2h |
| R23 VSRETYPE | 1570.313 | 外部共享控制取消，未满2h |

[共享控制证据副本](../../.worktree/seg-fix-20261112/seg-evidence/cancel-control-20261114.json)；逐项完整退出证据保存在各版本daemon-runs/*/daemon-result.json与score.json。R21 VSRE此前实际SMT错误是独立的失败，不能与这四项无错误中断混为一谈。旧样本VSRE后态仍未验证。

R24严格IR78.642秒退出0，函数数仍2056且名字集合相同；[来源](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/source.json)、[完整生成](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/ir/generation.json)。复用冻结R23，未重复930库测试。R24 MRET在4090实际8.165秒完整退出0、2条，全部bad计数0，旧4输入各accepted1／consistent1／inconsistent0；[评分](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/daemon-runs/MRET/score.json)。这是功能回归，不能代替VSRE后态或九项性能。

随后只用append_queue新提交SEG_T1_R24_20261114_VSRETYPE，新的直接坐标模型、原R23引擎与全部原预算；附带四个R8实际旧VSRE输入的终态检查。没有重放被取消的R21／R22／R23实验，也没有停止／重启daemon。[单代表描述](../../.worktree/seg-fix-20261112/seg-evidence/r24-direct-counter/daemon-batch-vsre.json)。新结果仍待现有daemon派发与原次结束。


R24 VSRE已由现有daemon派至本机（public-Super-Server），实际isarch PID2577861，预计2026-11-15T00:31:53.463611+08:00到原120m上限。日志和cwd见[当前登记](../../.worktree/seg-fix-20261112/seg-evidence/seg-daemon-active.json)。排队等待不计入执行预算；未重放、未手工抢核、未改优先级。首次资源记录available 201.09GiB、磁盘36.27GiB，均安全。完整summary及旧4 VSRE终态仍待原次结束。
