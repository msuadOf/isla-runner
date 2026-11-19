# 全符号 LOAD／STORE 平台阶梯实测

**brief指定的78a2f132基础配置下，LOAD／STORE均未在两小时内完整完成。** 两项分别7323.804／7325.243秒，由122分钟外限结束，退出124，均无manifest或完整DAG；RSS采样峰值7.808／9.121GiB，OOM事件0。

**仅打开非对齐就已出现失败：** LOAD／STORE分别在5133.626／2503.394秒，因终态CheckSat单次60秒超时触发Isla的panic，退出134。本批最大的新增求解热点是PMP检查：PMP阶梯的 `pmpCheck@76` 占LOAD／STORE已统计根成本的76.31%／59.49%，以局部 `step_budget` 拒绝成本为主；非对齐则已单独触发终态求解失败并推高RSS。

**全部12项探索均已结束：2项complete、8项外限124、2项panic134；16个探索／导出／judge作用域均已退出。** [最终检查](raw/final-check.json)

**版本限定：本批固定78a2f132及低端PMA=hole。** 运行期间T1提交a9c1181a／1205968e，把低端PMA改为MMIO并调整配置编码位置；本报告不作为新版PMA的验收。原配置快照和实际差异见 [输入](raw/inputs/riscv64_xiangshan_fullsym.toml)、[外部变更](raw/external-source-change.json)。已有样本的有效性仍由具体语义检查决定。

## 逐项结果

本报告只统计metrics.json列出的12个lowercase任务及其四项导出／judge；同目录V*是另一路记录，保留但不归并。阶梯为累计增加：旧fullsym → 非对齐 → PMP → 九段PMA → CLINT。除每步指定项外，相邻配置值保持；[逐键差异](raw/inputs/config-deltas.json)保存核对。

| 配置／clause | 秒数 | 退出 | manifest／2h内完整 | RSS采样峰值GiB | 正常／模型异常终态 |
| --- | ---: | ---: | --- | ---: | --- |
| 基础配置 LOAD | 7323.804 | 124 | absent／否 | 7.808 | 167／6（已收集） |
| 基础配置 STORE | 7325.243 | 124 | absent／否 | 9.121 | 175／5（已收集） |
| 旧fullsym LOAD | 6018.568 | 0 | complete／是 | 5.161 | 3193／342 |
| 旧fullsym STORE | 3271.145 | 0 | complete／是 | 4.540 | 2059／152 |
| +非对齐 LOAD | 5133.626 | 134 | absent／否 | 11.882 | 1018／55（已收集） |
| +非对齐 STORE | 2503.394 | 134 | absent／否 | 8.818 | 914／94（已收集） |
| +PMP 64/32/10 LOAD | 7322.664 | 124 | absent／否 | 9.047 | 375／38（已收集） |
| +PMP 64/32/10 STORE | 7325.252 | 124 | absent／否 | 7.602 | 399／49（已收集） |
| +九段PMA LOAD | 7324.381 | 124 | absent／否 | 9.635 | 459／33（已收集） |
| +九段PMA STORE | 7326.774 | 124 | absent／否 | 7.827 | 312／34（已收集） |
| +CLINT迁址 LOAD | 7321.911 | 124 | absent／否 | 11.030 | 525／62（已收集） |
| +CLINT迁址 STORE | 7322.138 | 124 | absent／否 | 10.996 | 484／53（已收集） |

无manifest项的终态只是已完整写入日志的记录，不能当最终路径总数。normal终态包含模型正常返回的架构异常结果，不等于全部访存成功；模型内部异常只计数，不作归因分析。RSS是约5秒采样的scope进程RSS之和，是峰值下界；进程HWM、cgroup峰值另在 [指标CSV](raw/metrics.csv)，cgroup内存含页缓存。

非对齐两项的失败点按冻结源码定位于 `src/isarch/exec.rs:2010`：终态查询对非Sat／Unsat结果直接panic。此前过程记录中的“expect”称呼不准确，已核对更正。[LOAD失败](raw/ladder1-load/failure.json)、[STORE失败](raw/ladder1-store/failure.json)保留单次查询墙钟和位置。未提高SMT预算、未重跑、未修源码。

## 与3d基线对照

| 场景 | 3d的3c完整秒数／节点 | 本轮旧fullsym秒数／节点 | 两轮正常＋模型异常 | 两轮区域尝试／成功／拒绝 | RSS采样GiB（3d／本轮） |
| --- | --- | --- | --- | --- | --- |
| LOAD | 2759.081／4090 | 6018.568／本机 | 3193＋342 | 135291／125312／9979 | 4.984／5.161 |
| STORE | 1028.869／preston | 3271.145／本机 | 2059＋152 | 68439／63172／5267 | 4.499／4.540 |

本轮旧fullsym两项均complete，全部执行错误、SMT超时、执行超时、未完成、遗漏、pending均0；关键工作量与 [3d](../fullsym-diag/impl-3d-result.md)一致。不同机器、时段、共享负载和诊断版本使墙钟不可作为纯配置／版本速度比；本机记录过约158～307的load average，实际观察见 [资源记录](raw/resource-observations.jsonl)、[逐次观察](raw/observations.jsonl)。

## 区域尝试与全部拒绝类别

| 配置／clause | 快照／触发 | 尝试／成功／拒绝 | 各类拒绝（未发生项不列） |
| --- | --- | --- | --- |
| 基础配置 LOAD | 449／periodic | 38576／37413／1054 | incompatible_state=20；region_escaped=26；retry_operand=3；smt_error=428；state_effect=84；step_budget=367；timeout=119；union_payload=7 |
| 基础配置 STORE | 447／periodic | 34812／33648／1075 | incompatible_state=16；region_escaped=15；register_sequence=8；smt_error=493；state_effect=128；step_budget=310；timeout=92；union_payload=13 |
| 旧fullsym LOAD | 379／final | 135291／125312／9979 | incompatible_state=81；region_escaped=3402；state_effect=1753；step_budget=3321；union_payload=1422 |
| 旧fullsym STORE | 205／final | 68439／63172／5267 | incompatible_state=36；region_escaped=1512；register_sequence=448；state_effect=1163；step_budget=1476；union_payload=632 |
| +非对齐 LOAD | 316／periodic | 53935／49864／3962 | incompatible_state=29；region_escaped=289；retry_operand=9；smt_error=1089；state_effect=549；step_budget=1214；union_payload=783 |
| +非对齐 STORE | 149／periodic | 35004／32018／2859 | incompatible_state=25；region_escaped=953；register_sequence=18；smt_error=87；state_effect=610；step_budget=855；union_payload=311 |
| +PMP 64/32/10 LOAD | 454／periodic | 56693／55408／1194 | incompatible_state=14；region_escaped=209；retry_operand=12；smt_error=96；state_effect=198；step_budget=508；timeout=66；union_payload=91 |
| +PMP 64/32/10 STORE | 452／periodic | 59807／58223／1485 | incompatible_state=13；region_escaped=282；register_sequence=3；smt_error=80；state_effect=263；step_budget=718；timeout=117；union_payload=9 |
| +九段PMA LOAD | 465／periodic | 99235／97219／1917 | incompatible_state=11；region_escaped=203；retry_operand=5；smt_error=72；state_effect=246；step_budget=1236；timeout=122；union_payload=22 |
| +九段PMA STORE | 460／periodic | 64659／63077／1487 | incompatible_state=13；region_escaped=191；smt_error=94；state_effect=175；step_budget=848；timeout=143；union_payload=23 |
| +CLINT迁址 LOAD | 465／periodic | 110262／107831／2314 | incompatible_state=17；region_escaped=432；retry_operand=3；smt_error=82；state_effect=264；step_budget=1289；timeout=144；union_payload=83 |
| +CLINT迁址 STORE | 465／periodic | 110888／108451／2334 | incompatible_state=13；region_escaped=334；smt_error=48；state_effect=354；step_budget=1459；timeout=109；union_payload=17 |

完整退出项取final；无manifest项统一取最后完整periodic组，要求直接槽组、计时组及随后三条原生统计都齐全。signal组保留在原日志，不与periodic拼接。各统计行仍不是原子截面，未完成项有在途尝试；区域拒绝含传播，不能与直接槽根因相加。完整表见 [rejections.csv](raw/rejections.csv)。

## 耗时落点

下表为已结束根区域的累计线程墙钟秒，包含其内部子区域，不是进程运行秒数或CPU占比。`step_budget` 是引擎既有的局部推演保护；本轮未加载探索workaround。未完成项尚在途的尝试和查询不计入，因此其成本为下界。

| 配置／clause | 全部根区域线程秒 | 区域外SMT线程秒 | pmpCheck根成本／占根成本 | 最大根位置／结果／线程秒 |
| --- | ---: | ---: | --- | --- |
| 基础配置 LOAD | 221861.229 | 4851.285 | 107032.629／48.24% | `pmpCheck@76`／smt_error／60287.097 |
| 基础配置 STORE | 216097.372 | 10002.556 | 105493.355／48.82% | `pmpCheck@76`／smt_error／69242.414 |
| 旧fullsym LOAD | 152247.362 | 11099.421 | 0.000／0.00% | `pt_walk@157`／step_budget／26287.968 |
| 旧fullsym STORE | 76367.881 | 9041.140 | 0.000／0.00% | `pt_walk@157`／step_budget／11831.463 |
| +非对齐 LOAD | 115817.182 | 40108.940 | 0.000／0.00% | `pt_walk@157`／step_budget／13819.638 |
| +非对齐 STORE | 61155.489 | 10643.623 | 0.000／0.00% | `pt_walk@157`／step_budget／10004.457 |
| +PMP 64/32/10 LOAD | 223314.603 | 4210.771 | 170418.834／76.31% | `pmpCheck@76`／step_budget／149773.684 |
| +PMP 64/32/10 STORE | 225506.789 | 3553.002 | 134144.814／59.49% | `pmpCheck@76`／step_budget／118601.169 |
| +九段PMA LOAD | 228361.129 | 2822.571 | 135069.190／59.15% | `pmpCheck@76`／step_budget／127022.928 |
| +九段PMA STORE | 229638.246 | 1748.109 | 120076.836／52.29% | `pmpCheck@76`／step_budget／109013.864 |
| +CLINT迁址 LOAD | 227539.566 | 3416.428 | 132172.442／58.09% | `pmpCheck@76`／step_budget／131447.512 |
| +CLINT迁址 STORE | 226794.129 | 4284.053 | 119877.656／52.86% | `pmpCheck@76`／step_budget／115761.437 |

归因边界：仅非对齐已使两项在终态求解处失败，LOAD的采样RSS也明显高于旧完整基线。PMP加入后，`pmpCheck` 的长区域推演成为突出的已统计开销，反复 `step_budget` 拒绝会丢弃该根推演的工作。PMA／CLINT各步均未完整，完整总耗时增量未测得；表中只报告截止时已发生的成本与工作量。超时或panic的运行时长是截断观察，不能相减当完整耗时增量。

计时的总和、均值、最大值、真实查询及模型取值次数见 [timing-outcomes.csv](raw/timing-outcomes.csv)，根位置见 [timing-root-sites.csv](raw/timing-root-sites.csv)。inclusive含嵌套不能跨层相加，exclusive扣子区域，root按最外尝试归属。原生mean按尝试或操作数取均值；单次真实求解均值应以SMT秒数除真实queries.sum计算。

## 直接槽根因top

| 配置／clause | 位置／槽／字段 | 根因 | 次数 |
| --- | --- | --- | ---: |
| 基础配置 LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 12 |
| 基础配置 LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 7 |
| 基础配置 LOAD | `split_misaligned@11/return.tuple#%i_%i0` | concrete_required | 2 |
| 基础配置 STORE | `satp_mode_width_forwards@11/return` | concrete_required | 10 |
| 基础配置 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 8 |
| 基础配置 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 3 |
| 旧fullsym LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 504 |
| 旧fullsym LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 54 |
| 旧fullsym STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 224 |
| 旧fullsym STORE | `satp_mode_width_forwards@11/return` | concrete_required | 24 |
| +非对齐 LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 204 |
| +非对齐 LOAD | `clint_load@128/return<Ok<b,UExceptionType>>` | width_mismatch | 66 |
| +非对齐 LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 18 |
| +非对齐 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 101 |
| +非对齐 STORE | `satp_mode_width_forwards@11/return` | concrete_required | 16 |
| +非对齐 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 15 |
| +PMP 64/32/10 LOAD | `clint_load@128/return<Ok<b,UExceptionType>>` | width_mismatch | 23 |
| +PMP 64/32/10 LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 8 |
| +PMP 64/32/10 LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 8 |
| +PMP 64/32/10 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 9 |
| +PMP 64/32/10 STORE | `satp_mode_width_forwards@11/return` | concrete_required | 8 |
| +PMP 64/32/10 STORE | `split_misaligned@11/return.tuple#%i_%i0` | concrete_required | 1 |
| +九段PMA LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 22 |
| +九段PMA LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 6 |
| +九段PMA LOAD | `split_misaligned@11/return.tuple#%i_%i0` | concrete_required | 2 |
| +九段PMA STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 23 |
| +九段PMA STORE | `satp_mode_width_forwards@11/return` | concrete_required | 8 |
| +九段PMA STORE | `split_misaligned@11/return.tuple#%i_%i0` | concrete_required | 1 |
| +CLINT迁址 LOAD | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 17 |
| +CLINT迁址 LOAD | `clint_load@128/return<Ok<b,UExceptionType>>` | width_mismatch | 15 |
| +CLINT迁址 LOAD | `satp_mode_width_forwards@11/return` | concrete_required | 10 |
| +CLINT迁址 STORE | `pt_walk@345/$13<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn` | init_mismatch | 17 |
| +CLINT迁址 STORE | `satp_mode_width_forwards@11/return` | concrete_required | 8 |
| +CLINT迁址 STORE | `split_misaligned@11/return.tuple#%i_%i0` | concrete_required | 1 |

上表每项取top3，全部top10及实际不足10类的完整记录见 [direct-top10.csv](raw/direct-top10.csv)；所有直接槽键保留于各项parsed.json。直接槽统计不是独立SMT调用数，也不是模型异常终态数。

## 有限语义抽查

| 完整DAG | 有界导出记录 | 新正常终态代表 | 完整judge秒数／退出 | 结果 |
| --- | ---: | ---: | --- | --- |
| 旧fullsym LOAD | 11 | 6 | 1009.589/0 | 6/6通过 |
| 旧fullsym STORE | 14 | 6 | 631.414/0 | 6/6通过 |

两次旧fullsym导出使用既有Rust缓存枚举，class_cap=1、path_cap=1、单线程、5分钟外限，退出124，仅为有界部分导出。所选六份输入均由新DAG实际生成，没有补造寄存器或改期望。随后使用同一新DAG的完整 `--check-samples` judge；逐项要求唯一接纳且一致、guard_unique／post_unique均true，并严格比较terminal、完整result、前后寄存器、前后内存、isa_state；ret_val显示文本单列，本轮差异0。这里只认证选中的具体输入，不证明全域等价或全部守卫类覆盖；没有DAG的项不签语义PASS。

## 执行条件、版本和墙钟

- 测试二进制：主线78a2f132独立release，`.tmp/fullsym-plat/target`；构建4分16秒，启用smt-thread-interrupt，实际链接Z3 5.4。构建／工具／IR来源见 [provenance.json](raw/provenance.json)、[build.log](raw/build.log)。IR沿用3d，未生成；当前Sail检出版本不替代IR生成版本。
- 每项探索：本机T32、default、path merging、DAG-only、双格式、`--merge-diagnostics summary`，程序120m／外限122m／TERM后30秒清理；独立systemd user scope，MemoryMax=24G、MemorySwapMax=0，最多四项并行。未调到34G；已结束项均未触发OOM。
- 主运行直接读当时的基础配置完整原值；无override、固定指令／x1、额外前态约束、ordered_symbolic_retries、workaround或PPN绕过。原路径运行期间发生外部修改，复现本轮须使用保存的78配置快照。精确argv、环境、RSS及退出证据见每项command.json／rss.jsonl／execution.json。
- 旧fullsym累计四组平台项后仍与基础配置有合法域、符号声明、平台身份和部分常量入口差异，见config-deltas.json的residual。它量出阶梯内的增量，不能将最后一级当成与主基础配置完全相同。
- 不改Sail、IR、Isla源码，不动T1资产和其他工作树，不提交。本批78版本的终态查询panic及PMP推演成本涉及Isla层，修改不属本轮；本轮只列问题，不实施，也不转署后续源码的修复状态。

记录墙钟从首次构建日志创建时刻 2026-11-15T04:53:49+00:00 至本次报告更新 2026-11-15T11:29:12.440341+00:00，累计 6.590 小时，包括构建、并行探索、采样导出／judge、整理和收尾；不含此前阅读准备。 单项实际运行秒数独立列于结果表，含其初始化、执行、写出及监督收尾；不含排队。并行任务秒数不能相加当实验墙钟。

## T1可引用摘要

本轮按brief冻结Isla 78a2f132、原低端PMA=hole及完整基础配置，本机T32/default/path merging/DAG-only/both/summary，LOAD／STORE均未在两小时内完整，分别7323.804／7325.243秒由122分钟外限退出124，无manifest；RSS采样峰值7.808／9.121GiB、OOM0。旧fullsym LOAD／STORE完整6018.568／3271.145秒，3193＋342／2059＋152终态，区域计数与3d一致，各六份新正常终态代表完整judge通过。仅开非对齐已分别因终态查询60s超时panic（5133.626／2503.394秒、134）；PMP加入后的主要已统计根推演热点为pmpCheck@76。全12项已结束，除旧fullsym外均未完整；8项外限124、2项终态查询panic134。完整阶梯及计时分布见本报告各表。 本轮不转署T1后续低端PMA=MMIO的新配置，也不将有限抽查作为全域证明。
