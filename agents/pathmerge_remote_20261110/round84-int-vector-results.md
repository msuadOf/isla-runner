# 第84轮整数向量结果

**最新：已在原语新基线上合并并接纳。30/30目标均≤2h完整结束，888旧输入全部接纳且后态一致，主确认314/347。仅新增WMVVTYPE；本线全部退出。最终合并版逐项数据与诊断见文末“合并到原语新基线”。**

以下为原始独立第84轮的历史结果，适用当时v1／v2与各自IR；其313/347及“未并入”描述已由文末接纳记录更新。

**原16项目标已全部完成。** 第84轮只重跑15个未确认项，全部在7200秒内完整结束；VVCMPTYPE沿用第83轮成功记录。累计确认313/347：本线新增15项，另有并行线新增12项。第84轮15项共2486条结果，最终执行错误、执行／SMT超时、未完成、遗漏、pending与sampled计数全部为0；无panic、Poison或unknown_extern。所有本轮阶段、driver和记录器均已退出，预约0、未决任务0，两个远端均无本轮残留进程。

内存主因是进位位转整数时产生了大量不能合并的分叉。等价模型改写后，6项全部以29.103–339.955秒、采样RSS1.443–3.621GiB完成，未提高32GiB上限。VVTYPE／VVMTYPE旧停写是统计环境缺失造成的保护终止，恢复环境后均完成。WVVTYPE旧v1的真实宽乘法SMT超时另行修复；历史失败与最终通过分开记录。

## 逐项最终结果

RSS为原生5秒进度事件的**采样峰值**，不是内核高水位；耗时从真实任务启动计，不含节点owner等待。v1为DFS及诊断候选，v2另复用通用乘法降宽。每项的job、原生命令、最后进展、summary、scope与完整日志扫描索引见[结构化汇总](../../.worktree/int-vector-r84/run/round84-summary.json)。

| clause | 结果 | 秒 | 采样峰值RSS GiB | 结果条数 | 节点 | 版本／IR | 慢SMT位置 |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| VVTYPE | 完成 | 5754.406 | 14.027 | 718 | 4090 | v1／原IR | 6次合并拒绝，回退完成 |
| VVMTYPE | 完成 | 339.955 | 3.536 | 36 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VXMTYPE | 完成 | 198.055 | 3.621 | 36 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VIMTYPE | 完成 | 294.176 | 1.999 | 18 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VIMSTYPE | 完成 | 29.103 | 1.443 | 18 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VVMSTYPE | 完成 | 73.599 | 3.280 | 36 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VXMSTYPE | 完成 | 40.806 | 3.019 | 36 | preston | v1／carry IR | 完整日志无慢SMT记录 |
| VVCMPTYPE | 完成 | 1505.564 | 13.109 | 204 | 本机（第83轮） | R9／原IR | 无；沿用第83轮 |
| VXCMPTYPE | 完成 | 919.929 | 13.405 | 272 | preston | v1／原IR | 完整日志无慢SMT记录 |
| VICMPTYPE | 完成 | 662.201 | 11.367 | 204 | preston | v1／原IR | 完整日志无慢SMT记录 |
| WVVTYPE | 完成 | 90.153 | 5.817 | 140 | preston | v2／原IR | v2无；旧v1在1766行超时 |
| WVXTYPE | 完成 | 76.758 | 5.696 | 140 | preston | v2／原IR | 完整日志无慢SMT记录 |
| WMVXTYPE | 完成 | 47.850 | 4.231 | 80 | preston | v2／原IR | 完整日志无慢SMT记录 |
| MVVTYPE | 完成 | 931.680 | 10.139 | 408 | preston | v2／原IR | 完整日志无慢SMT记录 |
| RIVVTYPE | 完成 | 217.500 | 8.853 | 56 | preston | v1／原IR | 完整日志无慢SMT记录 |
| RMVVTYPE | 完成 | 1022.023 | 21.957 | 288 | preston | v1／原IR | 完整日志无慢SMT记录 |

VVTYPE另有2条既有Sail断言过滤，未改断言或输入域；它们不是未完成或遗漏。全局313是按各实际版本累计的确认数（292项finished＋21项RV64D下not-applicable），**未把本候选视作全347回归**。VXTYPE与WMVVTYPE本轮均未运行，浮点、密码／位运算、访存与MVVCOMPRESS也未加入本线队列。

## 根因与修复

1. **内存：机器整数分叉。** 第83轮真正RSS超过32GiB的是VXMTYPE、VIMTYPE、VIMSTYPE、VXMSTYPE四项；VVMSTYPE当时RSS27.723GiB，是节点20GiB保护终止，不应混称五项都越过任务32GiB。旧IR把`if vm_val[i] == 0b1 then 1 else 0`编译成两臂分别写0／1的`%i64`临时量；不同I64常量按Isla严格规则不能合并，循环逐元素积累路径与驻留状态。私有模型10处改为`unsigned(vm_val[i])`，覆盖上表6个carry项。完整单比特域不等式UNSAT，严格Sail编译75秒通过；2056函数均保留，规范化局部名后只有execute发生实质变化、少10个jump。mask、异常、舍入、运算、溢出与架构写回均保持。证据：[模型补丁](../../.worktree/int-vector-r84/run/carry-model-v1.patch)、[等价证明](../../.worktree/int-vector-r84/run/carry-bit-equivalence.smt2)、[证明结果](../../.worktree/int-vector-r84/run/carry-bit-equivalence.log)、[IR范围](../../.worktree/int-vector-r84/run/carry-ir-scope-normalized.json)、[生成命令与版本](../../.worktree/int-vector-r84/ir-carry-v1/generation.json)。
2. **通用队列与诊断。** Isla候选把待执行队列`pop_front`改为`pop_back`，不裁剪执行；增加提交／完成／队列峰值和终态／合并记录驻留计数。6层分叉回归完整保留64赋值，无遗漏／重复；FIFO单线程队列峰23，DFS单线程6、四线程14。但实际6个carry项最后队列峰均0，**不能把它们的收益归功于DFS**；旧轮与新轮也不是严格单因素A/B。证据：[自有增量](../../.worktree/int-vector-r84/run/round84-depth-first.patch)、[回归日志](../../.worktree/int-vector-r84/run/queue-green.log)。
3. **宽乘法：复用已审查的通用降宽。** WVVTYPE的v1在`vext_arith_insts.sail:1766:49–1766:88`实际失败后，复用[WMVV专线修复](wmvv-results.md)，在独立Isla树合入其生产增量`smt.rs`、`smt/arithmetic.rs`及乘法测试。识别严格匹配的符号／零扩展来源，在n+m位计算完整乘积再扩回原宽度，不丢溢出位、不依赖路径假设、不读取模型函数名。v2让WVVTYPE、WVXTYPE、WMVXTYPE、MVVTYPE全部完成。本线实际运行4乘法测试、5原除法回归、fmt及release构建，均通过；没有重跑专线906整库测试。证据：[复用补丁](../../.worktree/int-vector-r84/run/borrowed-wmvv-mul.patch)、[完整命令／结果／来源](../../.worktree/int-vector-r84/run/mul-v2-validation.json)。

Isla受测基线为`31a36d2f`加只读复制的集成dirty基线，**不是干净HEAD**。独立实验树为`.worktree/int-vector-r84/`和`.worktree/isla-int-vector-r84/`；继承改动与本线增量分开保存，没有提交他人文件、push、改gitlink或切换主CURRENT。来源见[source-baseline.json](../../.worktree/int-vector-r84/run/source-baseline.json)、[继承补丁](../../.worktree/int-vector-r84/run/integration-baseline.patch)、[自有范围](../../.worktree/int-vector-r84/run/scope-check.json)。本轮修复仍在独立候选，未并入主基线。

## 慢SMT与历史求解错误

- **最终VVTYPE：6次底层操作观测，16条嵌套合并拒绝日志。** 位置为`get_fixed_rounding_incr`（`vext_utils_insts.sail:634–639`）及VSMUL调用处（`vext_arith_insts.sail:131–136`）；底层还记录工具内部`file=-1,line1047／1048`与Sail632／636行。operation wall为60.142–60.622秒。同一个查询被嵌套调用重复打印，16行不能算16次查询。拒绝合并后回退完整执行，最终`errors=0,smt-timeouts=0,unfinished-paths=0`。
- **历史WVVTYPE v1：1个失败clause、2次真实执行SMT超时。** 整项76.050秒、采样RSS4.109GiB、scope OOM0；两次operation wall为60.227019863与60.207715053秒，均在上述1766行。其余三项当时尚未实际派发，未取消其他正在执行的clause。保留原失败及dump后，只用v2接续四项未确认项，四项最终完整日志均无SMT错误。
- 其余最终成功项完整日志无慢SMT、panic、Poison或unknown_extern事件。成功SMT未逐次计时，不编造最长成功查询。以上包含1912行之外的新位置；本轮没有运行WMVVTYPE。

[全部16个成功／失败job的完整日志扫描](../../.worktree/int-vector-r84/run/round84-full-log-evidence.json)、[最终去重统计](../../.worktree/int-vector-r84/run/round84-smt-summary.json)、[known-slow最终记录](../../.worktree/int-vector-r84/run/known-slow-round84.json)。大产物留在节点，没有为收尾拉取缓存或二进制。

## 环境、调度与退出

使用已提交scheduler `fdfbf6ca9cc85efaba96b1ad984d02296addfc9c`的原样副本；本线**未修改scheduler源码**。正式验收统一为atomic Z3、原生default、path-merging、T32、每项外限7200秒、默认单次SMT60秒，单任务32GiB systemd scope、MemorySwapMax=0。该版本旧20GiB字段只诊断，不再触发整批停止。没有workaround、ordered重试、固定x1、PPN绕过或执行次数限制；本机仅编译和小型库／等价测试，未新启本机临时isarch。

旧R83的VVTYPE／VVMTYPE最终启动环境缺ISLA_STATS，CPU仍活动却没有周期统计，误触1800秒停写。R84准备阶段再次确认hot queue覆盖proxy环境：原R9的VXCMPTYPE在1809.377秒保护退出，执行error_count=0、日志934字节；此为环境问题，不计2h外限或SMT失败。后续先暂停派发，热配置恢复ISLA_STATS，核对applied与最终双manifest后放行。v2准备阶段保持暂停，完成测试／冻结后才热替换4项binary并放行，实际manifest全部为v2，没有执行准备时的v1。v1取得两个节点活动atomic Z3映射与scope证据；v2仅核对实际manifest、统计、loader依赖和scope结果，未取得其活动maps，不外推此项证据。

节点owner竞争造成长排队。7个新旧正式stage的审计事件合计5822条：preflight_retry 5792、node_recovered 4、cpu_fallback 26，包含其他controller持锁等待，**不是5822次基础设施任务失败**。本线发生过1次统计环境保护终止；旧辅助启动截止未实际运行模型，已修正。三组等待队列均确认elapsed=null、无执行证据后才取消换节点，实际执行0，不计求解／外限超时；STOP均归档保留。新旧stage索引见[active-stages.json](../../.worktree/int-vector-r84/run/active-stages.json)。

本轮按最新“长任务不轮询”要求，用本地结果／进度文件事件常驻；未新建每5分钟terra轮询，也未改旧monitor或round79。最终15个成功任务均execution_confirmed，scope OOM计数0；7个stage有ended及记录器结束证据，全部预约0、无UNKNOWN／LOST／未决任务。最终只读检查本线明确PID及远端attempt工作目录，无本线driver／observer／recorder或远端残留，未触碰其他controller／isarch。原生progress可能保留退出前active=1的最后采样，最终以ended、status、结果与进程审计为准。[最终退出及资源审计](../../.worktree/int-vector-r84/run/round84-final-cleanup-audit.json)。

## 过程记录（历史原文，当前结论以本文开头为准）

结果事件：VXCMPTYPE，error，None条，1809.3772764811292秒，节点public-4090server；累计确认286/347。来源`.worktree/int-vector-r84/run/safe-comparison-20261112-232752`。

## 阶段调查：排队驻留与统计环境

小型真实执行回归包含6层布尔分叉、64个可达赋值。FIFO单线程保留全部结果但队列峰值23；只改pop_front为pop_back后，单线程峰值6、四线程峰值14，两者都完整64结果、无重复。新增诊断字段记录提交／完成／队列峰值与缓存保留的终态／合并记录数，不限制任何执行路径。正式内存收益仍待远端实测。

原R9比较类阶段中，VXCMPTYPE运行1809.377秒因30分钟停写保护退出143，error_count0；VICMPTYPE尚未派。发现热队列sync_queue_job将原生proxy环境覆盖为空，最终manifest及remote_manifest都缺ISLA_STATS，日志只有934字节。此为新的队列环境覆盖问题，不能归为SMT错误或真实卡死。启动前漏查最终manifest导致本次无效终止；后续先暂停派发，通过本轮run热配置恢复并核对环境再放行，不改scheduler。原始证据保留于`.worktree/int-vector-r84/run/safe-comparison-20261112-232752`，详情`.worktree/int-vector-r84/run/native-queue-environment-diagnosis.json`。

## 接续核对（2026-11-13 03:50）

两个bootstrap、run_remote、controller与结果观察器均存活，WAITING各1，reserved均0，尚无候选模型执行。4090可用内存约42GiB、磁盘4.2TiB；preston约42GiB、磁盘392GiB。owner冲突属于排队事件，不计求解错误，不删除owner锁。bootstrap使用本地文件事件等待；controller在暂停时仍执行owner预检及资源报告，解除暂停条件没有资源自锁。所有条目queue-policy已恢复ISLA_STATS=1；首任务启动后还须核对最终manifest及远端manifest。

派发辅助修订：仅替换本线两个等待bootstrap，保留原run_remote PID1061479／1061481、controller和队列。移除了bootstrap额外的240秒CPU准入截止，防止节点释放后因他人负载仍高而无故取消；模型外限仍从真实启动计7200秒。新辅助PID及身份记于`run/resume-launchers.json`。未修改scheduler或运行中的模型。

## 进位／借位分叉线索及等价模型候选（2026-11-13）

第83轮五项拒绝热点精确对应vext_vm_insts.sail第186、320、445、583、707行的单比特到整数转换`if vm_val[i] == 0b1 then 1 else 0`；同文件VVMTYPE有同式。每个元素重复这个数据选择，拒绝合并后会保留更多独立路径。此为源码与已有fork／热点证据支持的候选原因，尚无新候选整项性能结论。

在私有模型副本中将10处该表达式改为`unsigned(vm_val[i])`，涉及VVMTYPE、VXMTYPE、VIMTYPE、VVMSTYPE、VXMSTYPE、VIMSTYPE。进位0／1与原式对所有单比特输入完全一致；加减、截断、溢出比较、mask激活和架构状态写回均未改。官方Z3检查两式不等为UNSAT，严格Sail编译75.0秒退出0；2056个函数均保留，仅执行函数发生实质变化（10个jump消失），其余函数仅有生成局部名重编号。此非执行次数限制，不加入模型专名到Isla。

证据：`run/carry-bit-equivalence.smt2`／`.log`、`run/carry-model-v1.patch`、`run/carry-ir-scope-normalized.json`、`ir-carry-v1/generation.json`。旧模型／IR未改。6项在实际启动前，通过原生queue-policy热配置切换到新IR，主控已applied；driver PID1061479保持，batch-before-carry及queue-policy-before-carry保留旧来源。其余9项仍用原IR；所有15项使用dfs-v1二进制。模型候选与队列候选的实际收益需在逐项结果中分别标明，不能混成单一因素对照。

补充已核实的拒绝原因：旧IR把进位0／1选择的结果存入`%i64`临时变量（例如旧IR第326930行附近），在两臂分别写0和1，再转回Sail整数。Isla `merge_states`仅对帧内I128另行允许ITE；机器整数仍交给`merge_val`，不同I64常量会返回IncompatibleMerge。这正好对应历史incompatible_state热点。模型等价改写直接避免这类机器整数分叉；没有放宽Isla对长度／索引／位宽载荷的严格合并规则。

首次实际执行（2026-11-13 05:32）：preston已运行VXCMPTYPE，最终双manifest均ISLA_STATS=1，dfs-v1／原IR／atomic Z3映射核对通过；单任务scope memory.max=34359738368、memory.swap.max=0，memory.events OOM均0。新增runtime统计已输出；启动时样本队列峰28、终态52、记录905，不能据此代表最终峰值或完成。证据见preston stage的active-runtime-audit.json、native-environment-accepted.json及progress-evidence.json。4090仍等待其他controller。

结果事件：VXCMPTYPE，finished，272条，919.9288602389861秒，节点preston；累计确认299/347。来源`.worktree/int-vector-r84/run/dfs1-compare-preston-20261113-025024`。

已完成VXCMPTYPE：preston／dfs-v1／原IR，919.928860秒，272条，采样峰值RSS13.405308GiB；summary全部错误／超时／未完成／遗漏／待处理／抽样字段均0。任务272个全部完成，队列峰28，保留终态272、合并记录18640；scope无OOM。当前全局确认299/347，本线新增1项，其他并行线贡献单列，不将全局增长全部归给本轮。VICMPTYPE已自动接续。

结果事件：VICMPTYPE，finished，204条，662.2008520378731秒，节点preston；累计确认300/347。来源`.worktree/int-vector-r84/run/dfs1-compare-preston-20261113-025024`。

已完成VICMPTYPE：preston／dfs-v1／原IR，662.200852秒，204条，采样峰值RSS11.367134GiB；完整性字段全部0，完整日志慢SMT／panic／Poison／unknown_extern事件0。runtime={"submitted_tasks": 204, "completed_tasks": 204, "queued_tasks": 0, "queued_tasks_peak": 19, "retained_terminal_paths": 204, "retained_merge_records": 14808}。本线2/15确认，全局300/347（含并行线）。

结果事件：RIVVTYPE，finished，56条，217.49984199204482秒，节点preston；累计确认301/347。来源`.worktree/int-vector-r84/run/dfs1-compare-preston-20261113-025024`。

已完成RIVVTYPE：preston／dfs-v1／原IR，217.499842秒，56条，采样峰值RSS8.852959GiB；完整性字段全部0，完整日志事件0。本线3/15，全局301/347。

结果事件：RMVVTYPE，finished，288条，1022.0229894339573秒，节点preston；累计确认302/347。来源`.worktree/int-vector-r84/run/dfs1-compare-preston-20261113-025024`。

已完成RMVVTYPE：preston／dfs-v1／原IR，1022.022989秒，288条，采样峰值RSS21.957458GiB；完整性字段全部0，完整日志事件0。preston初组4/4完整，本线4/15，全局302/347。

结果事件：VIMSTYPE，interrupted，None条，None秒，节点None；累计确认302/347。来源`.worktree/int-vector-r84/run/dfs1-heavy4090-20261113-025024`。

结果事件：VIMSTYPE，finished，18条，29.102908664150164秒，节点preston；累计确认303/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

## 未启动队列转节点（2026-11-13 06:23）

preston原组4/4完成并正常退出。原4090组仍WAITING1／pending10、无progress／模型证据；先终止本线等待辅助、暂停热配置并确认applied，再停止该等待stage。结果仅1条排队取消（VIMSTYPE，elapsed=null、无evidence），实际模型执行0；不是SMT／资源／7200秒超时。停止文件归档为原stage的`STOP-before-round84-rebalance-20261113-062320`，未删证据。审计见原stage的unstarted-handoff-audit.json与unstarted-handoff-ended.json。

新互斥分配：preston只跑6个进位／借位项VIMSTYPE、VXMSTYPE、VVMSTYPE、VVMTYPE、VXMTYPE、VIMTYPE（全部新IR）；4090只跑VVTYPE、WVVTYPE、WVXTYPE、WMVXTYPE、MVVTYPE（原IR）。二进制／参数／单任务32GiB scope不变，已确认4项不再派发。源码版本派发前再次核对仍fdfbf6ca。preston原组结束后，另一controller随即取得该节点；截至新队列建立，两组均等owner，未启动模型。未干预其他批次。

新stage为`dfs1-carry-preston-20261113-062358`与`dfs1-rest4090-20261113-062358`；driver PID4032489／4032490，bootstrap4032484／4032485。完整身份见split-launchers.json及各stage/launch.json，全部stage索引见active-stages.json。launch_stage只增加实验用逐clause IR映射与启动前本地进度记录器；未改scheduler源码。所有记录仍按真实执行归属、同一实验只在一个节点实际执行一次。

结果事件：VXMSTYPE，finished，36条，40.80644488008693秒，节点preston；累计确认304/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

结果事件：VVMSTYPE，finished，36条，73.59942648001015秒，节点preston；累计确认305/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

新IR已完成VIMSTYPE：preston／dfs-v1／carry-v1 IR，29.102909秒，18条，采样峰值RSS1.442959GiB；完整性字段全0，完整日志慢SMT／内部错误事件0。最后runtime快照={"submitted_tasks": 18, "completed_tasks": 15, "queued_tasks": 0, "queued_tasks_peak": 0, "retained_terminal_paths": 15, "retained_merge_records": 542}，快照可能早于最终退出，不把最后completed_tasks与最终完整性混淆。

新IR已完成VXMSTYPE：preston／dfs-v1／carry-v1 IR，40.806445秒，36条，采样峰值RSS3.019478GiB；完整性字段全0，完整日志慢SMT／内部错误事件0。最后runtime快照={"submitted_tasks": 36, "completed_tasks": 33, "queued_tasks": 0, "queued_tasks_peak": 0, "retained_terminal_paths": 33, "retained_merge_records": 1107}，快照可能早于最终退出，不把最后completed_tasks与最终完整性混淆。

新IR已完成VVMSTYPE：preston／dfs-v1／carry-v1 IR，73.599426秒，36条，采样峰值RSS3.279709GiB；完整性字段全0，完整日志慢SMT／内部错误事件0。最后runtime快照={"submitted_tasks": 36, "completed_tasks": 35, "queued_tasks": 0, "queued_tasks_peak": 0, "retained_terminal_paths": 35, "retained_merge_records": 1584}，快照可能早于最终退出，不把最后completed_tasks与最终完整性混淆。

结果事件：VVMTYPE，finished，36条，339.9547559078783秒，节点preston；累计确认306/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

新IR完成VVMTYPE：36条／339.954756秒／采样峰值RSS3.535576GiB，完整性字段全部0，完整日志慢SMT／内部错误事件0，没有提高32GiB单任务上限。

结果事件：VXMTYPE，finished，36条，198.05494893691503秒，节点preston；累计确认307/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

结果事件：VIMTYPE，finished，18条，294.17637293809094秒，节点preston；累计确认308/347。来源`.worktree/int-vector-r84/run/dfs1-carry-preston-20261113-062358`。

新IR完成VXMTYPE：36条／198.054949秒／采样峰值RSS3.621021GiB，完整性字段全部0，完整日志慢SMT／内部错误事件0，32GiB上限不变。

新IR完成VIMTYPE：18条／294.176373秒／采样峰值RSS1.999245GiB，完整性字段全部0，完整日志慢SMT／内部错误事件0，32GiB上限不变。

结果事件：VVTYPE，interrupted，None条，None秒，节点None；累计确认308/347。来源`.worktree/int-vector-r84/run/dfs1-rest4090-20261113-062358`。

## 6个进位／借位项全部完成，最后5项接续

carry-v1 IR的6项全部在preston完整finished，29.102909–339.954756秒，采样峰值RSS1.442959–3.621021GiB，均无错误、超时、未完成或遗漏，完整日志SMT／panic／Poison／unknown_extern事件0；单任务32GiB始终未提高。其最后队列峰值均0，不支持把这一组收益归给FIFO→LIFO换序；数据选择改写避免了原来的机器整数合并拒绝。与第83轮并非严格单因素A/B，二进制来源及继承基线另见下述来源记录。

4090剩5项依旧WAITING且实际执行0，故按同样的暂停→applied→未启动审计→停止→归档流程转preston；原stage停止文件为`STOP-before-round84-final5-20261113-064654`。最后5项均保留原IR，不改参数；新stage `dfs1-final5-preston-20261113-064654`，bootstrap417818、driver417836、observer418046、进度记录器418047。preston在原组结束后又被其他controller取得，现等待owner；没有重启任何已运行的模型任务，没有重复实际执行。新身份与记录见final5-launcher.json及stage/launch.json，后续用active-stages.json查现行入口。

结果事件：VVTYPE，interrupted，None条，None秒，节点None；累计确认308/347。来源`.worktree/int-vector-r84/run/dfs1-final5-preston-20261113-064654`。

## 最后5项改用现有双节点白名单（2026-11-13 08:52）

preston单节点队列持续被其他controller阻挡，实际模型执行仍0。先暂停并确认applied、审计WAITING和无progress，再取消该等待stage，STOP归档为`STOP-before-round84-remote-pool-20261113-085256`；旧证据完整保留。新stage `dfs1-final5-remote-pool-20261113-085257`使用run_remote现有可重复`--node`参数，同时允许4090和preston，原生priority仍4090=100、preston=10；单一队列、queue-depth1，一次只实际执行一个clause，本机不在白名单。最初取得可派发节点后将用现有节点热配置移除闲置节点并释放其owner，后续继续固定选中节点。未改调度器源码或恢复参数，只给实验launch辅助增加透传额外node参数。所有二进制／IR／配置／T32／7200秒／32GiB scope不变。

新bootstrap1925037、driver1925039、observer1925184、进度记录器1925187；完整命令／启动身份在final5-pool-launcher.json和新stage/launch.json。两节点目前仍由其他批次持有，reserved均0，尚未实际启动最后5项。已完成10项不重跑。

最终5项已于08:57在4090实际启动VVTYPE。原生白名单按既有priority选择4090；随后通过本轮nodes.conf热配置只保留选中节点，applied已核对，preston为draining=true／drained=true／reserved=0，未触碰其其他controller。实际isarch不重启；后续5项固定4090，单一队列且queue-depth1。selected-node.json保留旧配置／接受事件／释放状态，active-runtime-audit.json确认原IR／dfs-v1／atomic Z3实际映射、32GiB scope和ISLA_STATS=1。

VVTYPE启动约357.83秒时日志143451字节、最近输出间隔5.05秒，runtime完成102个任务并保留102终态；当时RSS6.397GiB、队列峰67，仅为运行中样本，不计整项完成。与第83轮缺ISLA_STATS导致30分钟误停区别已记录；新的整项预算仍待真实结束。证据vvtype-startup-progress.json。

VVTYPE越过旧误停窗口核对：运行3269.743561秒时仍有新进展，日志1434873字节、最近输出间隔0.000593秒，最后完成426任务／保留424终态，RSS11.616135GiB，error_count0／problem=null。证据vvtype-after-old-stall-window.json。该运行仍未结束，不提前计确认；现已证明恢复统计环境后不会在原1800秒停写点被误杀。

VVTYPE慢SMT观测：3269秒快照中有13条嵌套smt_error拒绝记录（不是13次独立query）。调用位置为vext_utils_insts.sail634–639行的get_fixed_rounding_incr、vext_arith_insts.sail131–136行VSMUL；底层CheckSatAssuming内部SourceLoc file=-1、line1047／1048，已见operation wall约60.14–60.16秒。同一底层查询会被嵌套get_fixed_rounding_incr／外层execute重复记行；本地stream有配额，最终以完整日志去重扫描为准。当前error_count0／problem=null，按合并拒绝规则继续，未全停、未修改SMT或外限。记录见run/known-slow-round84.json，deferred=false。

结果事件：VVTYPE，finished，718条，5754.40632797312秒，节点public-4090server；累计确认309/347。来源`.worktree/int-vector-r84/run/dfs1-final5-remote-pool-20261113-085257`。

结果事件：WVVTYPE，error，None条，76.05026855831966秒，节点public-4090server；累计确认309/347。来源`.worktree/int-vector-r84/run/dfs1-final5-remote-pool-20261113-085257`。

完整日志核账VVTYPE：finished，5754.406328秒，采样峰值RSS14.026680GiB，原始SMT／内部错误事件行16（含嵌套重复，须去重）；summary={"sampled-paths": 0, "errors": 0, "execution-timeouts": 0, "smt-timeouts": 0, "unfinished-paths": 0, "assertion-filtered-paths": 2, "omitted-cases": 0, "model-query-timeouts": 0, "encoding-filtered-paths": 0, "pending-batches": 0, "applicable-batches": 1, "inapplicable-batches": 0, "status": "finished", "model-coverage": "not-measured", "target-clause": "zVVTYPE"}。

完整日志核账WVVTYPE：error，76.050269秒，采样峰值RSS4.109104GiB，原始SMT／内部错误事件行2（含嵌套重复，须去重）；summary=null。

结果事件：WVVTYPE，finished，140条，90.15335297491401秒，节点preston；累计确认310/347。来源`.worktree/int-vector-r84/run/mul-v2-unconfirmed4-20261113-104753`。

结果事件：WVXTYPE，finished，140条，76.75807112990879秒，节点preston；累计确认311/347。来源`.worktree/int-vector-r84/run/mul-v2-unconfirmed4-20261113-104753`。

结果事件：WMVXTYPE，finished，80条，47.849754985189065秒，节点preston；累计确认312/347。来源`.worktree/int-vector-r84/run/mul-v2-unconfirmed4-20261113-104753`。

v2完成WVVTYPE：preston／原IR／复用通用乘法降宽，140条、90.153353秒、采样峰值RSS5.816513GiB，全部完整性字段0，完整日志慢SMT／内部错误事件0。

v2完成WVXTYPE：preston／原IR／复用通用乘法降宽，140条、76.758071秒、采样峰值RSS5.695808GiB，全部完整性字段0，完整日志慢SMT／内部错误事件0。

v2完成WMVXTYPE：preston／原IR／复用通用乘法降宽，80条、47.849755秒、采样峰值RSS4.231224GiB，全部完整性字段0，完整日志慢SMT／内部错误事件0。

结果事件：MVVTYPE，finished，408条，931.6803858019412秒，节点preston；累计确认313/347。来源`.worktree/int-vector-r84/run/mul-v2-unconfirmed4-20261113-104753`。

## WVVTYPE真实错误及已有通用修复的复用

VVTYPE已完成718条／5754.406328秒／采样峰值RSS14.026680GiB；执行错误、执行／SMT超时、未完成、遗漏、待处理均0。原有Sail断言过滤2条，未修改断言或输入域。完整日志16条慢SMT行去重为6个底层操作观测，属于合并拒绝；同一查询的嵌套日志不按多次查询计数。位置为get_fixed_rounding_incr（Sail634–639及调用处VSMUL131–136），内部SourceLoc file=-1 line1047／1048，详见round84-smt-summary.json。

随后WVVTYPE v1运行76.050269秒因两次执行SMT超时失败（60.227020／60.207715秒），都在vext_arith_insts.sail1766:49–1766:88的有符号宽乘法，采样RSS4.109104GiB、scope OOM0。此为1个clause的真实执行错误，不归为资源或墙钟超时。该stage默认停止，其他3项尚未实际派发，没有取消其他正在执行的clause；本线随即只接续4个未确认项，保留原失败及dump。

复用[WMVVTYPE专线已验证的通用乘法降宽](wmvv-results.md)：来源`.worktree/wmvv-20261112/wmvv-evidence/wmvv.patch`，本线副本run/borrowed-wmvv-mul.patch。补丁可直接应用于本线独立源码；仅识别严格相等的符号／零扩展来源，在n+m位计算完整乘积再扩回原宽度，不截溢出位、不加路径前提、不读取模型函数名。默认策略、原IR、默认单次SMT60秒、T32及7200秒外限均不变。旧v1缺此修复，不能把之前v1描述成已含该修复。

本线运行4个乘法测试、5个原除法回归及格式检查全部通过，release构建成功；未重复专线的906项整库测试，不把其测试算成本线执行。新二进制bin/isarch-round84-dfs-mul-v2已冻结，来源与完整命令在mul-v2-validation.json。准备stage时先保持dispatch_paused并等待gate；测试／冻结完成后热替换所有4项的binary参数，applied确认后才放行，旧v1在此stage未执行。batch-before-mul-v2、queue-policy-before-mul-v2及mul-v2-publish.json保留替换证据。

新stage为mul-v2-unconfirmed4-20261113-104753，允许两个远端后实际选中preston；现已热删除未用4090并drain释放，不碰其他controller。WVVTYPE／WVXTYPE／WMVXTYPE已完整完成140／140／80条，用时90.153353／76.758071／47.849755秒，采样RSS5.816513／5.695808／4.231224GiB，全部完整性字段0、三份完整日志慢SMT及内部错误事件0；MVVTYPE接续。已确认前11项不重跑，阶段版本不混算。


## 原语新基线上的合并验收（2026-11-13，准备中）

用户授权将本线与WMVV重复修复去重并入原语新基线。已另建独立树，Isla父版3779c1b2并保留其实际dirty；模型父版bc5aa9a2，只加10处进位转换，形成自有提交12ce9bba。所有补丁直接应用，无内容冲突；乘法降宽仅保留一份。正在构建同一候选及严格IR，尚未签收合并版整项结果。计划30个目标＋7组888旧样本；主基线CURRENT在验收前保持原语版本。详见integration-v1/source.json及后续追加。

合并准备完成：534件原语源码逐字节不变，仅5件既定生产文件叠加整数向量增量、另2件测试；原语IR的2047函数全部保留。队列1／乘法4／除法5回归及fmt／release通过，严格新IR98.958秒通过。初次测试链接系统旧Z3的失败留证，修正显式native库路径后通过，冻结产物NEEDED为libz3.so.5.4。初次队列因环境参数入口限制在创建scheduler前退出、实际启动0；已保存unstarted目录，按原先暂停→policy环境applied→resume流程接续，不改scheduler。当前37任务仅一份有效队列，driver277787，等待4090／preston owner释放。原语CURRENT保持。


## 合并到原语新基线：最终验收与本地接纳（2026-11-13）

**整数向量与WMVV修复已在原语新基线上合并并接纳。30/30个目标全部在7200秒内完整完成，7组888旧输入全部接纳且后态一致。主progress由313增至314/347，仅新增WMVVTYPE，其余为复验，不重复计数。** 37任务全部正常结束（36 finished，RV64D下C_FLW为not-applicable），执行错误、执行／SMT超时、未完成、遗漏、pending、sampled均0；完整日志无panic、Poison、unknown_extern或合并SMT拒绝。

本轮30目标共3048条结果，最长VVTYPE1473.662秒，最大采样RSS为RMVVTYPE21.386GiB，未提高32GiB单任务上限。所有本线driver、controller、记录器与文件事件观察器均退出，预约0、未决attempt0、远端残留0；37个任务各只有一个attempt，全部在preston实际执行，4090因其他controller持锁而未执行本线任务。

### 合并边界与实际版本

- 从原语Isla `3779c1b2`及其实际继承dirty另建分支`codex/int-vector-integrated-r84`，源树`.worktree/isla-int-vector-integrated-r84/`。534件原语源码逐字节保留，仅`executor.rs`、`executor/stats.rs`、`smt.rs`、`smt/arithmetic.rs`、`src/isarch/exec.rs`叠加既定增量，另两件测试；没有覆盖原语源树或提交继承dirty。
- 原语模型父版`bc5aa9a2`上仅合入10处进位0／1到整数的等价数据转换；本地分支`codex/int-vector-integrated-model-r84`自有提交`12ce9bba40a8ff186738a91fe26f50fde13108c9`，模型树`.worktree/model-int-vector-integrated-r84/`。Rcon精确查表、stable_pack及此前数学原语全部保留。
- WMVV专线与第84轮重复的通用乘法降宽只应用一份，即原有`borrowed-wmvv-mul.patch`；没有重复实现或叠加另一份WMVV特例。生产逻辑仍只按BV扩展结构降宽，不识别模型函数名／CSR／PTE。DFS及驻留诊断沿用`round84-depth-first.patch`。
- 同一冻结二进制`integration-v1/isarch-int-vector-integrated-v1`与严格新IR `integration-v1/ir/rv64d.ir`用于全部37任务；每个最终双manifest核对了binary、IR、ISLA_STATS。严格生成98.958秒，原语R5的2047个函数均保留；复用相同Sail、插件和配置，不将原R5 IR覆盖为新文件。
- 本轮实际执行队列1、乘法4、除法5共10项定向测试、fmt及release，均通过；没有重跑旧专线906或原语925全库。初次测试误链系统Z3 4.13.3，由版本检查拒绝；显式native库路径修正后全部通过，旧失败日志保留。实际产物NEEDED为libz3.so.5.4，preston活动VVTYPE进程maps核对为指定atomic库缓存对象。

证据：[来源与继承范围](../../.worktree/int-vector-r84/integration-v1/source.json)、[继承dirty补丁](../../.worktree/int-vector-r84/integration-v1/primitive-inherited-dirty.patch)、[逐文件范围核对](../../.worktree/int-vector-r84/integration-v1/merge-scope.json)、[测试／构建命令](../../.worktree/int-vector-r84/integration-v1/build.json)、[严格IR生成](../../.worktree/int-vector-r84/integration-v1/ir/generation.json)、[活动库映射](../../.worktree/int-vector-r84/integration-v1/active-runtime-audit-v2.json)。

### 30目标逐项结果

RSS为5秒进度事件的采样峰值，**不是内核高水位**；VCPOP_M等极短项可能只采到启动／退出附近的值，0.006GiB不代表实际只需6MiB。慢SMT一列为完整日志中所见最长SLOW_SMT操作及位置，均成功、未超时；“—”表示没有该类日志，不表示未进行SMT求解。`file=-1`为工具内部位置。

| 组 | clause | 结果 | 秒 | 采样RSS GiB | 结果条数 | 最长所见慢SMT秒／位置 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 整数向量 | VVTYPE | 完成 | 1473.662 | 15.016 | 712 | 21.250 @ vext_utils_insts.sail:632 |
| 整数向量 | VVMTYPE | 完成 | 313.527 | 3.296 | 36 | 2.405 @ vext_vm_insts.sail:55 |
| 整数向量 | VXMTYPE | 完成 | 169.116 | 3.360 | 36 | 3.862 @ vext_utils_insts.sail:504 |
| 整数向量 | VIMTYPE | 完成 | 269.786 | 1.655 | 18 | 1.214 @ file=-1:1047 |
| 整数向量 | VIMSTYPE | 完成 | 28.602 | 1.468 | 18 | — |
| 整数向量 | VVMSTYPE | 完成 | 75.875 | 3.220 | 36 | 6.935 @ vext_vm_insts.sail:184 |
| 整数向量 | VXMSTYPE | 完成 | 42.325 | 2.819 | 36 | 1.184 @ vext_control.sail:249 |
| 整数向量 | VVCMPTYPE | 完成 | 622.788 | 11.300 | 204 | 26.667 @ vext_vm_insts.sail:250 |
| 整数向量 | VXCMPTYPE | 完成 | 932.931 | 12.486 | 272 | 16.226 @ vext_vm_insts.sail:507 |
| 整数向量 | VICMPTYPE | 完成 | 658.726 | 10.832 | 204 | 12.562 @ vext_vm_insts.sail:767 |
| 整数向量 | WVVTYPE | 完成 | 82.782 | 5.949 | 140 | 4.702 @ vext_utils_insts.sail:393 |
| 整数向量 | WVXTYPE | 完成 | 72.447 | 5.788 | 140 | 3.727 @ vext_utils_insts.sail:393 |
| 整数向量 | WMVXTYPE | 完成 | 45.832 | 4.407 | 80 | 4.211 @ vext_utils_insts.sail:393 |
| 整数向量 | MVVTYPE | 完成 | 1009.675 | 10.227 | 408 | 5.821 @ vext_arith_insts.sail:1602 |
| 整数向量 | RIVVTYPE | 完成 | 225.905 | 8.760 | 56 | 22.070 @ vext_utils_insts.sail:441 |
| 整数向量 | RMVVTYPE | 完成 | 1339.203 | 21.386 | 288 | 46.726 @ vext_utils_insts.sail:441 |
| WMVV | WMVVTYPE | 完成 | 39.939 | 3.513 | 60 | 4.287 @ vext_utils_insts.sail:393 |
| 原语 | VAESKF1_VI | 完成 | 30.881 | 0.650 | 6 | — |
| 原语 | MVVCOMPRESS | 完成 | 10.515 | 0.465 | 18 | — |
| 原语 | VCPOP_M | 完成 | 3.572 | 0.006 | 4 | — |
| 原语 | VBREV_V | 完成 | 37.607 | 2.544 | 34 | 1.893 @ vext_control.sail:139 |
| 原语 | VAESDF | 完成 | 135.350 | 3.764 | 33 | — |
| 原语 | VAESDM | 完成 | 214.670 | 4.977 | 48 | — |
| 原语 | VAESEF | 完成 | 136.222 | 3.523 | 33 | — |
| 原语 | VAESEM | 完成 | 164.871 | 4.190 | 39 | — |
| 原语 | VSM4K_VI | 完成 | 137.677 | 0.732 | 9 | — |
| 原语 | ZVKSM4RTYPE | 完成 | 455.570 | 2.939 | 33 | — |
| 原语 | VIOTA_M | 完成 | 31.032 | 2.546 | 34 | 2.540 @ vext_control.sail:139 |
| 原语 | VGMUL_VV | 完成 | 122.739 | 0.614 | 6 | — |
| 原语 | VGHSH_VV | 完成 | 156.504 | 0.795 | 7 | — |

VVTYPE仍有2条既有Sail断言过滤，未改断言或输入域。独立第84轮的718代表在合并版变为712：原16条`smt_error`合并拒绝统计消失，其他state_effect／retry_operand仍各42，提交／完成任务从720变为714；两版的执行错误、未完成、遗漏均0。此为合并表现变化，未用执行次数限制裁剪。旧版4090、新版preston及多项增量并存，不据此作单因素速度归因。[前后结构化对照](../../.worktree/int-vector-r84/integration-v1/vvtype-comparison.json)。

### 888旧输入的语义回归

| 组 | 新生成结果条数 | 旧输入份数 | 检查结果 | 总秒 |
| --- | ---: | ---: | --- | ---: |
| CSRReg | 847 | 858 | 接纳且后态一致 | 166.436 |
| RTYPE | 10 | 10 | 接纳且后态一致 | 2.820 |
| C_LD | 8 | 8 | 接纳且后态一致 | 3.270 |
| JALR | 1 | 1 | 接纳且后态一致 | 3.672 |
| C_FLW | 0 | 0 | 接纳且后态一致 | 0.605 |
| FLI_S | 16 | 8 | 接纳且后态一致 | 3.395 |
| VSETVLI | 3 | 3 | 接纳且后态一致 | 3.423 |

CSRReg847个代表接纳全部858旧输入；其余六组30份，共888份。`unaccepted_sample_ids`与`inconsistent`全部为空。C_FLW在RV64D下不适用且旧文件为空，不把它记成执行了0份以外的验证；其scope未采到memory.events也另记未观测。这里认证的是旧输入及后态，不靠二进制／IR哈希作为语义准入条件。

### 慢SMT、基础设施与资源

全部37个已退出job的完整远端stdout／stderr扫描共17105条SLOW_SMT日志，`timed_out`全部false，0条REGION_SMT_REJECT，0条其他错误事件。日志所见最长46.726010499秒，在RMVVTYPE的`vext_utils_insts.sail:441:14–441:32`；其余逐项最大值与完整SourceLoc见[慢SMT汇总](../../.worktree/int-vector-r84/integration-v1/slow-smt-summary.json)。WVV旧1766行与WMVV旧1912行均无执行超时。此处统计日志记录，不把嵌套记录当独立查询数，也不外推未计时调用的全局最大值。[完整处理后日志证据](../../.worktree/int-vector-r84/integration-v1/full-log-evidence.json)。

调度沿用scheduler `fdfbf6ca`及其默认抗波动参数，未改scheduler源码；原生default、atomic Z3、path-merging、T32、单项外限7200秒、默认SMT60秒、32GiB systemd scope／MemorySwapMax=0，无workaround、ordered重试、PPN绕过、固定x1或执行次数限制。本机只编译／库测试，实际isarch全部远端执行。等待owner与结果均由本地文件事件接续，没有额外远端轮询或5分钟terra任务。

基础设施审计共1946事件：preflight_retry1761、node_recovered11、cpu_fallback115、node_unavailable10、attempt_disconnected3、attempt_reconnected10、resource_retry13、resource_recovered11、attempt_recovered3、attempt_retry9。这些是等待、恢复和采样事件，**不是1946次任务失败**。VVTYPE／MVVTYPE各1次断开／恢复，RMVVTYPE有多次observe15秒超时后重连，全部沿用各自原attempt；无LOST或重派，37任务各实际执行一次。纯求解失败0、实际基础设施任务失败0、任务资源终止0。

WVXTYPE另留1条scope退出时`memory.events`的ENOENT诊断：worker的exists/read之间cgroup正常消失，已有计数OOM均0、systemd Result=success，监督器退出0、无信号／剩余组清理；保留原`memory_guard.error`，不删证据或重跑。C_FLW仅0.605秒，未采到memory.events，不伪造0计数；其正常退出／scope success证据齐全。其余36任务记录的OOM计数均0，37任务均无scope OOM判定。[退出、scope、attempt与进程审计](../../.worktree/int-vector-r84/integration-v1/closure-audit.json)。

初次队列环境参数被入口拒绝时尚未创建scheduler，实际执行0，证据留在`integration-v1/acceptance-unstarted-initial-env/`。后续按暂停→queue-policy恢复统计环境→applied→resume执行唯一有效队列；未修改运行中的binary／IR或重启任务。原始失败、STOP归档、其他专线与round79证据保持。

### 本地基线登记与结束

已先备份原语CURRENT链接及progress／final-status／known-slow等，再接纳新入口：`isarch-current`→本次合并二进制，`ir-current`→本次严格IR，`model-current`→12ce9bba模型树。原语binary／R5 IR／bc5aa9a2源树、冻结R9、旧候选和他人工作树全部保留；没有push、改gitlink或提交别人的文件。登记前后的37个job及主数据以[接纳记录](../../.worktree/int-vector-r84/integration-v1/adoption.json)、[主基线记录](../../.worktree/integration-run-20261110/integer-vector-baseline.json)、[完整实测汇总](../../.worktree/int-vector-r84/integration-v1/acceptance-summary.json)为准。

当前累计314/347＝293 finished＋21 RV64D下not-applicable；本次只新增WMVVTYPE，重验不重复计数。旧确认按数学等价与旧输入认证继承，本次复验范围为30目标及7组旧输入，不是全347新版本重跑。本线已全部收尾退出。
