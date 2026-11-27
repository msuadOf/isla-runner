# T2 fuzzing 策略：状态摘要

**2026-11-26 STORE 的三个长写根仍未进入出口认证。** 私有提交 `96c9722a` 与基线同窗，STORE 完成 81／32 个独立根，LOAD 完成 33／33 个。STORE 的 30 对、LOAD 的 33 对共有成功根均为 1／1 叶，LOAD 的两个共有前缀均为 2／2 叶。两个 LOAD 读根根内耗时从约 11 秒升至 122、128 秒，候选触及发布外限。两个读根各有 7 个根内采样在求具体位长。 [第二轮逐根验收](exp/fullsym-timeout/iter/result-merge-complete.md#2026-11-26-非写根第二轮)

**2026-11-25 枚举解包守卫复用（`a73e2dcb`，已合入 isarch）。** STORE 第 243 行带假设检查 8→0，整窗成功根 41→63，两侧均留下 4 项未完成。 [验证报告](exp/fullsym-timeout/iter/result-unwrap-reuse.md)

**2026-11-25 首次读绑定化简。** 三层候选完成功能回归，同窗总数 739,003 次，超过 203,938 次上限。首次读占剩余 72,842 次。 [结果](exp/fullsym-timeout/iter/result-first-read-simplify.md)

**2026-11-25 合入版两小时长测已收尾。** Isla `4a98d3ce`。本机 T64 STORE 到限后约 28 秒发布 partial，保留 13 条正常终态，3 份样本后态核对通过，读回静态事实重算到限。4090 T48 LOAD 自动重跑满两小时，6 条正常终态、5 个读根在途，7800 秒外限内无缓存。 [报告](exp/fullsym-timeout/iter/result-long-1125b.md)

**原生增量重写已合入本地 isarch `4a98d3ce`。** 合并版的标量上界及可达错误叶回归通过。本机 T64／600 秒 LOAD 结束 49 个根。 [合并验证](exp/fullsym-timeout/iter/result-incremental-rewrite.md#合入-isarch)

**2026-11-25 独立工作树仅保留 LOAD 共享访存入口。** 两对 LOAD 各用一个入口，页故障和成功写回均保留两个原编码。完整前态的代价已在第二轮量化，地址分片已移除。 [验收记录](exp/fullsym-timeout/iter/result-entry-split.md#最终保留共享访存入口)

**2026-11-25 PMP／PTE 必死错误叶候选已完成性能对照。** Isla `e900dacf` 的隔离候选将本机 T64 的 LOAD／STORE 首轮翻译根提交中位从 54.06／56.02 秒降到约 0.87 秒，两项观测到的 NA4 和 PTE 认证叶均归零。两项仍未生成完整 DAG。 [报告](exp/fullsym-timeout/iter/result-errleaf-pmp.md)

**2026-11-25 T1 整场停止能保存已完成路径。** 非空 LOAD 的 bin 读回、静态事实重算与抽样通过；最终本机 300 秒 LOAD 在到限后 52.30 秒发布，超过目标 32.30 秒。 [计时与样本](exp/fullsym-timeout/iter/result-graceful-stop.md)

**2026-11-25 顶层区域入口免查已停止。** 候选会改变单边可达输入的寄存器读迹和强制合并错误，已撤回。 [报告](exp/fullsym-timeout/iter/result-skip-entry-check.md)

**2026-11-25 顶层分支已验证见证复用。** 同一条 Sv39 STORE 的入口双侧至少提速 139 倍，原死臂读迹和 Force 夹具通过；完整 LOAD／STORE 未在短窗内发布 DAG。 [报告](exp/fullsym-timeout/iter/result-skip-entry-check.md#保持契约的提速)

**2026-11-25 T1 标量上界短测有局部收益，整配置对照停在读长求域。** 两轮夹具和短测第二轮枚举均由 1→0。整配置两组各五次第二轮求域到限未返回。原生实现已在 `isarch`，增量重写合并后夹具复验通过。 [报告](exp/fullsym-timeout/iter/result-scalar-domain-persist.md)

**两小时 LOAD 的五个慢根均已完成末次登记的元数据汇合。** 第二轮 `checked_mem_read@13` 仍在途。第 6600 秒采到表达式化简、引用释放和代入，待在合入版对第二次 RAM 读长成对计时。 [逐根诊断](exp/fullsym-timeout/iter/result-late-roots-diagnosis.md)

**4090 两小时 LOAD 仍未生成 DAG。** Isla `f3f3da2e`／T48，逐路径限时放宽到 7200 秒后，`translateDataAddr@6` 的 7 个根全部成功，`vmem_read_addr@149` 剩 5 个长根到限仍在途。已记录 6 条正常终态、0 条错误叶，未发布缓存。 [报告](exp/fullsym-timeout/iter/result-load-2h-relaxed.md)

**P-G B 臂入口候选已基于 `32028a56` 复验。** 合入 isarch `32028a56` 后，候选 `727f2544` 的同线程热入口中位为 0.318 ms，同批大冷入口改善 2.19 倍。T64／600 秒关闭和缺省开启各 47 个成功根，CPU 和峰值 RSS 为关闭的 1.019、1.278 倍。门槛 150 认领 227 次但少 1 个翻译根，沿用 200。 [结果](exp/fullsym-timeout/iter/result-pg-entry-1ms.md#合入-isarch-32028a56-后复验)

**SymBits 原生候选已收束抽象事件并移除开关。** 同机 LOAD／T64／600 秒成功根 46 → 47，CPU 4406.36 → 4197.79 秒，峰值 RSS 9.57 → 10.75 GiB。候选保留在指定工作树。 [实现与验证](exp/fullsym-timeout/iter/result-symbits-native.md#修补与原生化)

**SymBits 原型已验证，缺省关闭。** Sail `levelMask` 从 4 条路径减到 1 条。LOAD 本机 T64／600 秒成功根 45 → 46，两个目标位置提前约 164 秒，CPU 时间增加 3.6%，峰值 RSS 增加 7.8%。候选保留在独立工作树。 [报告](exp/fullsym-timeout/iter/result-symbits.md)

**2026-11-24 T1 已查清 Z3 化简与代入的增量边界。** C API 无跨调用结果缓存。LOAD／T32 七个地址翻译根内，联合候选代入同根重复 90.25%，相邻输入的新节点占 2.10%。已定位稀疏代入及化简结果复用的位置。 [报告](exp/fullsym-timeout/iter/result-simplify-incremental.md)

**P-G 开销随 B 远端认领增加。** 本机 LOAD T64，A 自取使用原求解器，原版名额 64 时 CPU 为关闭组的 1.995 倍。 [逐项评审](exp/fullsym-timeout/iter/result-pg-expected-model-review.md)

**阶段 2 定长汇合候选已验证，性能目标未达。** 4090／T32／600 秒 LOAD 两侧各汇合 33 个根，其中各有 2 个翻译根。开启侧在 `pt_walk` 记录 21 次定长汇合，守卫值创建数下降 0.50%。两侧均未到达 `vmem_read_addr@149`。开关缺省关闭，候选未提交。 [报告](exp/fullsym-timeout/iter/result-stage2-consumer-continuation.md)

**有限域候选直接求值的 4090 复测已完成。** T64 LOAD 四场各结束 33 个根，两个共同完成的翻译根中位耗时 +1.45%，与复测波动处于同一量级。STORE 四场各结束 22 个根，翻译根仍在途。 [报告](exp/fullsym-timeout/iter/result-fd-eval-remeasure.md)

**阶段 3 选择图与出口约束切片已完成四场对照。** 4090／T32 下，LOAD 600 秒完成根 33 → 34，STORE 400 秒两组均为 22。两种负载的原生分支检查次数下降，累计耗时增加。两个开关缺省关闭。 [报告](exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md)

**有状态内存读回调候选通过验收。** 串行与远程臂在有状态读取前统一返回 `ImpureMemoryRead`。4090 T32／600 秒两组各完成 33 个根，其中各有 2 个翻译根。候选未提交。 [报告](exp/fullsym-timeout/iter/result-memory-callback-state.md)

**有限域候选直接求值已验证。** 本机 T64 的 LOAD 600 秒结束根数 47 → 40，STORE 400 秒两组均结束 28 个根。LOAD 未达到升至 1800 秒采样的条件。 [报告](exp/fullsym-timeout/iter/result-fd-ground-eval.md)

**P-G 候选已在独立工作树解完与 isarch 的合并冲突。** 候选 `00d88aa6` 合入 `f3f3da2e` 的内容，等待提交。阶段 3 双开与 P-G 的交叉回归、Rust 两库（已知旧失败除外）、Sail I1–I6 两组和 MRET 均通过。P-G 总开关缺省关闭，根错误叶缺省串行。 [合并回归](exp/fullsym-timeout/iter/result-pg-merge.md) · [缺省值依据](exp/fullsym-timeout/iter/result-pg-finish.md)

**2026-11-24 T1 LOAD 化简与代入调用方已定位。** 联合候选改写是第三窗最大的一项，分支候选排除占末窗 83.45%。 [离线分析](exp/fullsym-timeout/iter/result-z3-simplify-callers.md)

**2026-11-24 符号标量统一入口与 P-F 缺省开启候选已验收。** 本机 T64 的 STORE／LOAD 分别在 400／600 秒汇合 4／7 个翻译根，完整 DAG 未发布。 [报告](exp/fullsym-timeout/iter/result-defaults-on-1124.md)

**2026-11-24 供 fuzz loop 的全符号 LOAD 缓存未发布。** Isla `0d6431cc` 的 64 MiB 进程栈复跑约 33 分钟时再次因线程栈溢出退出。日志保留 6 条已检查正常终态，读回与抽样 judge 缺少本轮 bincode。 [两次报告](exp/fullsym-timeout/iter/result-load-2h-bincode.md#第二次)

**2026-11-23 晚，T1 仍缺完整 LOAD／STORE DAG。** 1800 秒 LOAD 探针的七个原始长根已汇合，保留 11 条已认证正常终态。四个复杂 RAM 请求已完成首次推导，三个后继在 `sail_mem_read@78` 报 `unknown_finite_domain`，65 个上界候选含 36 个越界值。另两个后继根在 `set_X@31` 因 `unknown_deferred_mode` 整根回滚。上轮 STORE 四个原始长根 550 秒内均汇合，末窗 17／21 条活跃栈位于原生 Z3 检查。早期 LOAD 在 750 秒后也观察到原生分支查询增多，当前版本待按同窗核实。 [详细状态](exp/fullsym-timeout/iter/status.md) · [T1 排期](../../STATUS.md#t1-全-clause-path-merge-符号执行)

**2026-11-24 JSON 拒绝原因改用完整标识符。** 独立候选通过定向验证，缓存摘要原样读回三种名称。 [结果](exp/fullsym-timeout/iter/result-json-reason-names.md)

**阶段 1 和 1b 合入前的验证。** `perf/stage1-resolver-20261123` 的统一入口和随臂有限域通过 106 项库定向测试。五个真实 LOAD 读长收至 4 个，原始前缀均排除其余值；1800 秒保留 11 条已认证正常终态，完整 DAG 尚未发布。`perf/stage1b-pe-poison-20261123` 已通过局部化失败注入、I1–I5 和 600 秒 LOAD 对照，载荷拆片从 126 次降至 0 次。拒绝细分将超时和资源耗尽归入执行限额。Carbon 设计的部分数字待核实。 [阶段 1 实测](exp/fullsym-timeout/iter/result-stage1.md) · [阶段 1b 对照](exp/fullsym-timeout/iter/result-stage1b.md) · [设计与排期](../../specs/TODOs.md#剩余待办)

**已合入。** 父仓 `ddc95c13`、`a6d26f64`、`f885c787`、`9d7f34e3`、`762c83ff` 依次固定切片边界、`zeros(shift)`、`zero_extend`、CLINT 宽度转换和 RAM 读长推导改动。`f4eab5a8` 的增量回放减少 98.31% SMT 回放事件。`a5919a5c`、`830d71ed` 拆分拒绝原因及部分提交开关，旧组合开关报错。P-F `fa45863f` 与 P-G `8756340a` 的开关默认关闭，长根性能待实测。 [逐次结果](../../docs/RESULTS.md)

**2026-11-23 LOAD 1800 秒历史基线（Isla `8893fa65`）**。七个原始翻译长根均通过出口验证，1800 秒均在提交阶段，尚未汇合。600 秒后主要耗时在错误叶认证的检查点回放。 [结果](exp/fullsym-timeout/iter/result-load-1800.md)

**2026-11-23 TLB 零扩展复测**。七个 LOAD 原始长根全部到达调用后的 `add_to_TLB@61`。两根通过各自 163 项出口义务的验证。600 秒内七根仍在途，峰值 RSS 7.46 GiB。 [工作树报告](../../.worktree/isla-zero-extend-20261123/result-zero-extend.md)

**2026-11-23 TLB 掩码复测**。七个 LOAD 原始长根都通过 `sail_ones@1`，在 353.87–405.87 秒之间到达 `add_to_TLB@37`，随后首个未判定均为 `zero_extend@0`。 [工作树报告](../../.worktree/isla-ones-shift-20261123/result-ones-shift.md)

**2026-11-23 超级页切片复测**。原始七根的 462 次 `pt_walk@516` 最慢 1.95 秒，随后七根均在 TLB 填充的 `sail_ones@1` 被拒绝。该轮已合入 Isla `456d6dcd`。 [报告](../../.worktree/isla-fd-project2-20261123/result-fd-project2.md)

**2026-11-23 第五次 PMP 后停顿定位（已收尾）**。主 Isla `ec45fa52` 的 T64 LOAD 采得 217 条活跃栈，93 条落在单锚点候选断言化简，55 条落在联合切片边界证明。历史 LOAD／STORE 后段原生 check 增量均为 0，采样进程已退出。 [报告](exp/fullsym-timeout/iter/result-stall2-sample.md)

**2026-11-23 合入后综合探针（已收尾）**。主 Isla `ec45fa52` 的 T64 LOAD／STORE 第五次 PMP 首条折叠分别在 106.60／101.98 秒。600 秒时仍有 7／4 个长根在途，均未见第六次折叠或完整 DAG。各自止于首档，scheduler 已确认退出。 [报告](exp/fullsym-timeout/iter/result-combined-probe.md)

**2026-11-23 错误叶事务内分段共享**。独立候选已通过定向回归。52,429 个已结束区域处的 LOAD 存活堆从 55.77 降至 3.55 GiB，600 秒峰值 RSS 下降 81.3%。 [工作树报告](../../.worktree/isla-errleaf-mem2-20261123/result-errleaf-mem2.md)

**2026-11-23 STORE 复测与 LOAD RSS 归因**。Isla `9d19f35c` 的 T64 STORE 四个长根各出现五次 PMP 扫描，根完成数仍为 22。LOAD 的主要内存开销是存活的错误叶快照。580 秒 glibc 的空闲块只占分配器取得容量的 0.64%。完整 DAG 待验。 [报告](exp/fullsym-timeout/iter/result-store-rss.md)

**2026-11-23 单锚点值投影复测**。LOAD 的第五次 PMP 首折叠提前到 170.15 秒。七个原始长根均在第五次后结束，拒绝 7、成功汇合 0；298.37 秒达到 64.25 GiB 内存保护。七根都结束后的 60 条栈中，有 25 条在原生 Z3 可满足性检查。 [第三轮报告](../../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-related)

**2026-11-23 分支有限域复测**。七个 LOAD 长根在 596.95 秒前全部留下第五次扫描折叠。600 秒最后快照有 48,268 个已结束区域，完成根 31，完整 DAG 待验。 [第二轮报告](../../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-branch)

**2026-11-23 有限域投影候选**。七个 LOAD 长根均在 400 秒内进入第四次 PMP 扫描，首条折叠提前约 279 秒。峰值 RSS 为 32.73 GiB，完整 DAG 待验。 [结果](../../.worktree/isla-fd-project-20261123/result-fd-project.md)

**2026-11-23 `pt_walk:73` 长根栈采样**。T64 LOAD 的 210 条活跃线程栈中，189 条指向有限域单锚点投影，多在逐候选对路径断言代入或化简。scheduler 已确认退出，完整 DAG 待验。 [结果](exp/fullsym-timeout/iter/result-stall-sample.md)

**2026-11-23 `pt_walk` 上界修复后探针**。T64 LOAD／STORE 各 600 秒，父链 `@535` 组数均最多 1，但仍有 7／4 个翻译长根未结束。LOAD 后段完成速率衰减，未提交 30 分钟档。两项 scheduler 已确认退出，完整 DAG 待验。 [结果](exp/fullsym-timeout/iter/result-ptwalk-probe.md)

**2026-11-23 上界修复前的全符号主线**。父仓 `f95a4cbc` 指向 Isla `41adcf45`。NA4 前态约束、有限域 `%i→%i64` 精确跳过、保守端点／`get_X` 出口义务、样本缺前态字段修复和嵌套 `solver_unknown` 局部化已合入。`prefix_compact`、`root_cert_split`、`arms_as_tasks` 当时均已合入并缺省关闭。LOAD／STORE 仍无完整 DAG。后续 Isla `c5fcb93a` 因错误域可能遗漏撤回 `root_cert_split`。 [汇总](../../docs/RESULTS.md)

**长根与 long11**。long11 的 82 条 LOAD 最终逐路径到限中，页表切片为 51 条、PMP/PMA 重查为 20 条。T64 窗口的 LOAD 7 根、STORE 4 根都由 `translateAddrWithPBMT@13` 进入 `pt_walk`／`pmpCheck` 嵌套区域；不是独立卡点。 [long11](exp/fullsym-timeout/iter/result-attr-long11.md) · [长根](exp/fullsym-timeout/iter/result-long-roots.md)

**`prefix_compact`**。T64 LOAD／600 秒的记录数 127,832／122,697 → 511／511，峰值 RSS 21.13 → 19.03 GiB；STORE／300 秒记录数 120,832／82,781 → 384／384，RSS 10.18 → 10.10 GiB。未降低活跃区域或事务深度，未做 judge，保持关闭。 [结果](exp/fullsym-timeout/iter/result-pmp-loop.md)

**P4 第一版（历史）**。`arms_as_tasks` 固定 A 为唯一汇合者。T64／180 秒 LOAD 有 7 次 worker 领取并成功导入 B 后缀，整程加速未得到验证。B 臂内部的递归并行已在后续 P-G 实现中合入。 [初版](../../.worktree/isla-arms-tasks-20261123/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-tasks-impl.md) · [P-G](../../.worktree/isla-nested-parallel-20261123/result-nested-parallel.md)

**long11 `mip` 配对回放**。从同一 LOAD 缓存导出的样本在保留和省略前态 `mip` 时均接纳同一路径，守卫一致。省略侧的 `mip` 后态与预期不同，完整后态一致性未通过。范围义务基线测试更新后 1 项通过，修复 `5fa4bf65` 已合入。 [结果](exp/fullsym-timeout/iter/result-mip-verify.md)

**翻译归因 v2**。`other` 占 99.8445%，主要为 `split_misaligned@pc=11`，缺少结构相等命中证据。 [归因](exp/fullsym-timeout/iter/result-translate-cache.md)

2026-11-12：文献调研、多 agent 点子发散和 4 个小实验完成；方案为草案，待用户确认；没有改任何实现、没有提交 Git。

## 已完成

- 读论文：Drive 概览（81 篇）与 69 篇 PDF 副本（`papers/`，不入 Git）；两篇 SoK、Encarsia、CPCRFuzz、FCovFuzz、DRVFuzz 等做了关键章节核对。
- 评审与点子（`review/`、`ideas/`）：agy carbon（带 argon 子 agent）与 codex gpt-6-astra（带 gpt-6.1-sol 子 agent）各给出 11 和 10 个点子；另有两轮评审意见。
- 小实验（`exp/`，每个实验的 `result.md` 为准）：X4 离线审计完成；X1 批跑完成；X3 DUT 信号探针部分完成；X2 动态部分三轮因 Codex 连接中断未完成。

## 实验要点（限所测样本与版本）

- 缓存 v2 已按 brief 停止：实际核查六个程序，R9 和最新原语 deps 均有双格式读写且源码确认读后跳过探索，但没有从缓存独立枚举初始 corpus 的入口；两次有效 CLI 负例都要求已有 corpus。补齐需改 Rust，本轮未实现、未启动探索或远端验证。[报告与最小方案](exp/cache-v2/result.md)。与下述旧 `cache/` 轮次分别记录。

- LOAD / STORE 双格式缓存已生成，但各为 148 条路径、68 个错误的 partial；LOAD 本机／4090 的 12 个检查输入一致，STORE 在现场和缓存两侧均因路径身份变化认证失败。全类总数与身份全集未验证；按 brief 停止实现，最小方案见 [报告](exp/cache/result.md)。

- STORE 数据严重偏零，Sv48 LOAD corpus 取值集中；形态 A 很少改数据（X4）。
- 批跑约 3×（k=16），每槽边际约 0.86 s，不支持 ≥15×（X1）。
- HPM 可读且可复现，但类内无区分（样本每类最多 3 个）（X3）。
- 刀锋对 20/20 可解、几十毫秒，未验证价值（X4）。
- 分页回放已检 cause/tval/内存，通用 fault 入口只验 mepc（X2 静态）。

## 文件导航

- 方案草案：[plan.md](plan.md)
- 论文索引：[papers/README.md](papers/README.md)
- 评审：`review/out-astra.md`、`review/out-sol-verify.md`、`review/out-carbon.md`、`review/out-argon-table.md`
- 点子：`ideas/out-carbon-ideas.md`、`ideas/out-astra-ideas.md`
- 实验：`exp/common.md`（规则）、`exp/x1`–`exp/x4/result.md`

## 待用户决定

1. 第一阶段做什么：A 取值质量与刀锋对（便宜）、B 输入域与序列、还是并行。
2. X2 动态部分是否值得重跑（连接问题未解决）。
3. 是否把 Codex 允许开子 agent 这一做法写进 `AGENTS.md`（本次任务的临时放开，未改规则文件）。

## 缓存独立启动 fuzz（2026-11-13，限定缓存检查完成）

独立 `.worktree/isla-cachefuzz-20261112` 已实现缓存独立生成并认证初始corpus，24项相关测试完成，未Git提交。用户指定E-cfg／IR、class_cap=1／path_cap=4；LOAD／STORE双缓存各148路径、582／584类，探索903.652／535.402秒，均在2h内。现场／缓存／judge身份完全一致，初始corpus全部认证，各50/50 mutant接纳且完整认证，缓存执行退出0、无新探索。

4090复用已认证corpus完成一次LOAD加载／完整judge／1个认证mutant，717.895秒、582类一致、退出0；主控已退出、预约0。此前冗余bootstrap主动取消5464.637秒／143，保留输入／日志／部分输出，不计超时或PASS。远端所有文件留在用户批准目录，无在途任务。

两缓存均保留来源68条排除内容区错误、manifest partial，仅验收已捕获路径及导出的类。首次串行corpus生成成本、PMP／satp固定范围、全开7.5小时未收敛及2h超时均明确保留为局限，不再沿全开方向运行。见[最终报告](exp/cache-fuzz/result.md)、[状态](exp/cache-fuzz/status.md)、[结构化汇总](exp/cache-fuzz/inputs/ecfg-final-summary.json)与[全开历史](exp/cache-fuzz/result-full-open.md)。


2026-11-14 第2块语义补验已按限定判据通过：旧582/582份 corpus entry 被新DAG接纳且后态一致，新71/71类代表双向judge通过；78个命中类中8类各承载64个旧代表，另7类未被path_cap=4导出但仍在DAG内。未证明全输入域／未补跑全符号；程序只读、全部退出、未提交。[报告](exp/fullsym-diag/impl-2b-result.md)。


<!-- impl-3c-current -->
2026-11-14 第3c块限定验收完成：读取条件指数复制已修复，E-cfg完整、旧582份／新67份双向具体语义一致；全符号LOAD／STORE各一次均外限124、无完整DAG，已探索部分missing_arm均0，整体性能未证明。全部进程退出，不提交。[报告](exp/fullsym-diag/impl-3c-result.md)。

<!-- impl-3d-current -->
**第3d块（完成，限定结论）**：3c LOAD 45.98分钟／4090、STORE 17.15分钟／preston均complete且各3/3新代表judge通过；3a LOAD因32GiB RSS保护退出、无DAG，STORE 83.75分钟完整。3a STORE交叉抽查25分钟外限未完成，不签收跨版本一致性；不同节点不算纯版本加速比。所有本轮请求退出已确认，不改源码、不提交。[报告](exp/fullsym-diag/impl-3d-result.md)。


<!-- impl-4-current -->
**全符号第4块（完成，未接纳提速）**：通用计时诊断与8项定向回归完成；诊断LOAD／STORE分别1970.572／1215.574秒complete，最大共同成本为区域外求解。查询策略实验LOAD外限124、STORE负收益，改动已撤回；最终只保留诊断。每场景6新＋3旧代表完整judge全部通过，限这18份输入。8项请求全部最终退出、优先级始终0、未取消、不提交。[报告](exp/fullsym-diag/impl-4-result.md)。


<!-- ablation-20261114-preflight -->
**2026-11-14 消融实验（停在范围决定点）**：独立工作树已建立；原3d全符号缓存含模型内部错误及当前Rust testcase无法直接恢复的输入。六份旧judge完整样本经冻结L1预检均因新terminal协议拒绝，未启动emu。完整corpus与四臂均未运行，无反馈效果或已知问题检出结论。需在“复用缓存并明确硬件可执行交集”与“按硬件平台／非对齐设置重建缓存”（推荐）间决定，并明确Rust前置改动整合范围；无本轮scheduler任务，未提交。[证据与选项](exp/ablation/result.md)。


**2026-11-15 消融续行**：用户已明确保留3c全符号缓存、非对齐关闭，Rust显式过滤硬件子集、逐条记录原因，补齐L1合法宽度并只读整合前置实现。完整corpus两个导出已交共享daemon运行；此前范围暂停解除，四臂尚未取得正式结果。[实时状态](exp/ablation/status.md)。

<!-- fullsym-plat-current -->
**2026-11-15 全符号香山平台 LOAD／STORE（已完成实验，结果未达主预算）**：冻结78a2f132／低端PMA=hole，12项探索全部退出：旧fullsym两项complete并各6/6新代表judge通过；主两项外限124、无DAG（7323.804／7325.243秒），非对齐两项终态查询60s超时panic134，PMP／PMA／CLINT六项均外限124。PMP为主要新增求解热点，全部OOM0。16个scope已退出，不改源码、未作Git写操作；不转署T1后续MMIO配置。[最终报告](exp/fullsym-plat/result.md)。

<!-- fullsym-plat-other-variants -->
**另一路V1–V4记录（独立范围）**：原2542b1f5四变体摘要及raw/V*证据不属于本轮78a2f132的12项任务，均保留。本轮不取消或修改另一路计算，也不将其结果混入本轮统计；接手时的旧计划见[原稿](exp/fullsym-plat/raw/inherited-plan.md)。


**2026-11-15 物理地址分布调查完成**：当前修复版emu与bundled NEMU共同普通RAM为 `[0x80000000,0x80000000000)`（8190GiB），43地址主矩阵及4个刷新／别名补测完成。19个MMIO地址虽GOOD但目标指令全部skip，独立NEMU暴露设备差异／两次flash STORE宿主断言；CLINT mtime在DUT只读。T1 DRAM值正确，低端PMA“全禁”须纠正为RW不可执行；本轮只给建议、不改生产、不提交，进程全退出。[逐地址证据与配置建议](exp/physmap/result.md)。

<!-- pma-target-design-current -->
**2026-11-15 PMA 与 CLINT 禁区设计完成（未实施）**：建议将 PMA 解析／Sail 编码集中到 RISC-V target，完整记录 R/W/X、cacheable、atomic、非对齐等属性；九段权限、设备接线和测试范围分开。CLINT 按本轮要求不纳入求解／corpus／变异，推荐物理访问处约束＋导出和变异复核，默认保留 Sail 设备分支；size=0 仅列可选性能对照。Sail AMO／uncache 能力缺口、缓存迁移、六步 TDD 及待拍板项见 [设计](exp/pma-target/design.md)。仅静态及文档检查，不改生产、不动 T1／其他工作树、不提交。

补充核对：现有 excluded 能覆盖到达 RAM 后端的 PTE 读写，但漏掉设备分派和 PMA/PMP 提前 fault；完整排除需新增通用调用前置条件入口，由 RISC-V target 注册模型绑定。禁区间接限制 PPN／页表指针的可选值，不改写 PTE；schema 3 的旧缓存不会自动继承新增策略。九段 TOML、区间连续性和相对链接已检查，未做动态验证。

2026-11-15：PMA 第1、2步候选已在指定独立树完成，九段旧编码一致、新 namespace／元数据及通用接口接通，44项定向测试、fmt、编译／release和两次启动通过，未提交、待 Claude review，禁区未实施（[交付](exp/pma-target/impl-1-result.md)）。


<!-- pma-semantics-current -->
**2026-11-15 原子／非对齐语义调查完成（未实施）**：Sail应补AMO区域支持，并修通SC权限／原始对齐检查；香山普通非对齐DRAM可完成、MMIO报5／7、PBMT=NC报4／6，单改PMA配置会遇到拆分绕过；本机六个探针完成、一个MMIO LD因DUT5／NEMU4分歧中止，后两项未跑，无在途进程，不改生产、不提交，见[报告与证据](exp/pma-target/semantics.md)。

2026-11-15 用户后续决定已落实：同一PMA工作树只保留 `[[pma_regions]]`，`atomic`／`backing` 为同表可选字段，44项定向、fmt、一次release及未改动真实配置启动复验通过，旧编码一致；后续禁区复用已有内存数组约束与配套配置、不再增加调用前置条件接口，本轮不实现，未提交、不push（[更新交付](exp/pma-target/impl-1-result.md)）。

**2026-11-15 PMA 第1、2步已合入**：`isarch@1205968e`，单一 `[[pma_regions]]` 与同表可选atomic／backing，PMA解析／编码归RISC-V target；旧九段逐字段一致，44项、fmt、release和真实启动通过。审查清理通用枚举夹具的模型名与过时注释；PMA工作树已删除，后续禁区和Sail缺口未实施，不push。此前候选待review说明仅指合入前，见[本轮报告](exp/pma-target/impl-merge-1-result.md)。

## 普通非对齐候选（2026-11-15，限定验收完成）

父仓库 `775031d4`、Sail `1c44b505`、Isla `83b66fd8`；严格IR、30/30 judge及策略单测通过。未合并、不push，无本轮在途任务；边界见[交付](exp/pma-target/impl-misalign-result.md)。


**普通非对齐（2026-11-15，已合入）**：Sail bddb0d29／Isla 8799be8e，逆序提前翻译已修，32/32 judge；原子分支独立，旧冻结实验不改。[合入与IR影响](exp/pma-target/impl-misalign-merge-result.md)。

**2026-11-16 消融接续**：通用取点修复与实际四臂首请求一致性已通过。当前修复完整认证中通用路径前态检查顺序（3项红绿、相关37项通过），重新认证抽样corpus后继续四臂；正式结果未取得。见[当前结果](exp/ablation/result.md)。

**2026-11-16 消融实际运行**：LOAD四臂小跑16/16三方一致且首请求相同；STORE631份认证后保留438份，正式两随机初值已交scheduler。初始已知问题均记case0，LOAD完整认证继续，暂不推反馈有效性。[当前记录](exp/ablation/result.md)。

- 2026-11-16 全符号超时接续：内存统计已提交独立分支9b182bdd，9＋6项有限测试与release通过；最终64GiB复验待本机准入，LOAD排队30分钟取消、未执行，STORE未投，无RSS／分账实测或遗留进程。旧11bc6c2b及32GiB结果仅作历史证据，不合并／push。[本轮记录](exp/fullsym-timeout/mem-run-result.md)。

**2026-11-16 消融调度调整**：用户经Claude要求全符号化完成前每节点仅一项消融。本机STORE314159、preston STORE42继续；旧LOAD两项取消确认，LOAD42 r3／314159 r4同输入排队，旧进度不计正式数据。32000例目标尚未完成。[说明](exp/ablation/raw/scheduler-move-20261116.md)。

- 2026-11-16 [undo双短探针实测收尾](exp/fullsym-timeout/iter/result.md)：仅候选T16、程序15m／外限20m，约13分钟取消确认。预算失败仍93—95%；LOAD RSS后段趋平，STORE后段更快，旧T32及负载差异不作版本归因。下一步建议失败入口短预算试探，未实施／提交，无遗留。


**2026-11-16 消融长跑收尾（覆盖此前运行／排队状态）**：通用取点修复及四臂小跑首请求一致已通过；两项正式STORE均满12h外限124并确认退出，本轮无运行或排队计算请求。B0 seed42满2000，B1 seed42仅911次完整硬件观察（原始913，末尾2次基础设施失败），B0 seed314159完成636；其余正式无数据，32000例未完成，无反馈效果排名。已补留出覆盖／corpus曲线、共同636例的B0初值方差8；R-XS-001均case0，无新增重放签名候选。低接纳率需在加大旧定义资源与通用接口加入共同硬件输入域（推荐）间决定，未自行改协议或提交。[结果与选项](exp/ablation/result.md)。

- 证明复用续轮收尾：A／B／C／D均未整体过门，任务全退；D43项有限检查通过，12分钟LOAD合并比例仍低，STORE仅优于undo，不judge／延长／提交。后续12→30→60→≤120分钟，含停止宽限总外限≤2h，有希望才升级。[结果](exp/fullsym-timeout/iter/result.md)。

**2026-11-16 v3共同硬件输入域（执行中，覆盖上文待决定状态）**：已按brief-v3实现通用接口及Rust适配配置，4090 LOAD／STORE探针各128/128通过完整目标路径judge及L1并确认退出取回；两初值四臂小跑在4090进行中。正式32000例待首请求一致门槛后提交，nodes仅4090、每任务12h；旧部分数据不混入，不提交／合并。[本轮状态](exp/ablation/status.md)。

**2026-11-16 v3门槛通过／正式提交**：两探针各128/128目标路径judge及L1通过，两子句／两初值四臂64有效例完成，四组首请求逐字段一致。正式32000例已冻结并提交，仅4090、每任务12h；本回合等待结果，不提交／合并。小跑40三方一致、24差分不一致，无新重放签名候选，不能判断反馈效果；旧数据不混入。[本轮结果](exp/ablation/result.md)。

**2026-11-16 v3用户改节点（最新）**：用户已直接将排队的LOAD314159／STORE314159钉到preston，两个42仍限定4090；两LOAD已分别运行、两STORE排队。不得再改nodes或重复提交。仅记录并继续等待，初值与节点绑定的局限另列，不用跨节点墙钟推反馈收益。[节点变更](exp/ablation/raw/v3/user-node-steer.json)。

- 2026-11-16 配置二分收尾：9项STORE短探针全部退出确认；PMP组为主要预算失败诱因，非对齐继续放大；双关约9.8m完整，PMA字段不是已测主因。缓存方向暂停，不改源码、不提交。[差异、数据与模型建议](exp/fullsym-timeout/iter/result.md)。

## 2026-11-16 Claude 汇总（最新，覆盖上文的待办／状态描述）

- **全符号 LOAD/STORE 仍超时**：64GiB 直接复验跑 9 小时+未完成，已停（峰值 RSS LOAD 20GB、STORE 36GB，数据在 [raw/mem64-direct](exp/fullsym-timeout/raw/mem64-direct/)）；直接跑漏了外层 timeout，此后一律套外限。内存不是主矛盾，耗时才是。
- **候选全部未过门**：undo、A（失败记忆）、B（短预算）、C（证明复用）、D（合取包含）、E（延迟可行性）都是“缓存复用／缩预算／延迟查询”同一思路，成功合并／终态未达标，不再做同类变体。
- **配置二分（诊断，不作解决手段）**：12 分钟 STORE 单测，旧配置 1999 终态，现配置 73；符号 PMP 是主因、非对齐放大，PMA 字段不是主因。[结果](exp/fullsym-timeout/iter/result.md)。
- **用户纠正方向**：全符号化是目标，不能砍；只能靠 Isla path merging 等通用机制降低合并拒绝率、降低每次尝试成本，“模型侧建议”作废（已写入 [brief-iter.md](exp/fullsym-timeout/brief-iter.md)“目标约束”）。
- **最新诊断**：pmpCheck 是 64 轮循环，8192 步预算只走完前 13 轮（每轮约 626 步、75 次查询），一次失败约 985 次查询、355 次是分支可行性检查；问题是整个循环摊成一个区域装不下。已让 Codex 改做结构性方案（循环按迭代边界合并）；并整理 [advice-brief.md](exp/fullsym-timeout/advice-brief.md) 交 Fable 子代理评审，意见待回。
- **定位问题的实验规矩**：30秒或1—2分钟起步，缺数据再5/10分钟，已证有效才长跑、最长2小时，数据够就提前取消（已写入 AGENTS.md「实验规矩」）。
- **消融（v3 正式 32000 例）**：节点按用户新规矩改为多放 4090：LOAD/42 在 4090、LOAD/314159 在 preston 运行，两个 STORE 排队且都钉 4090；Codex 会话因内容过滤误报停止，实验靠 scheduler 继续，跑完再开窄任务取数。
- **scheduler**：节点白名单 `nodes` 已随 daemon 重启生效；在途任务热切换（阶段 1–4）实现并通过隔离测试，提交 `4e7718af` 在 `feat/sched-handover-20261116`，未合入、待评审，首次部署需等旧批次结束。
- **Codex 工具**：改为仓库自带 `tools/codex-companion/`（官方插件已卸载），连托管 app-server，新增 steer／无人值守／误报续跑；说明见 USE_CODEX.md。


- 2026-11-16 查询去重生产提交53a83324已保留：16项有限回归、关闭合并诊断6/6 judge，代表985→800；不改模型／配置，未合主线。分段原型仍有64轮回归待修，真实组合效果待稳定后验证；本路所有11项已退出，旧窗口和事故详见[交付](exp/fullsym-timeout/iter-dedup-result.md)。


- 2026-11-16 分段与去重实际叠加收尾：纯分段6c22584f／组合e37858ba，15／32项定向回归、各6/6完整judge通过；T32、程序2m／外限3m，STORE21次热点成功分段，代表7512步900→732查询；STORE合并比例/RSS仍未过非退化，提交保留、不合主线。11项新增任务全退出确认，详见[当前状态](exp/fullsym-timeout/iter/status.md)。前条“分段回归待修/叠加待验”限此前版本。

<!-- judge-cost-current -->
**2026-11-16 judge 成本优化有限验收完成**：同基点64＋32完整认证输出相等，4回归通过；初始8.81×、固定mutant批18.21×。真实25.6分钟76个硬件观察（70 agree、6分歧），20取消失败排除，10任务全退；不提交、不合并、不作反馈排名。[结果与遗留](exp/ablation/raw/judge-cost/result.md)。

- 2026-11-17 全符号合并单线：独立fef41037，30秒T32曲线显示翻译仅占0.262%、Z3主导，不做A；整函数重复性前缀不足，不做B。通用事件过滤配置化及诊断保留，10项定向/fmt/release、6/6 judge通过；基础配置未改，无在途，完整DAG目标未达。[结果](exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 求解器定位任务1收尾：独立62de535c修复dump枚举名字冲突并加有界导出，5项回放/fmt/release通过；T32/30秒捕获第2/4/6/8轮，离线每批≤1分钟。公式增长与进程状态共同影响，收窄/切片/命名前缀/策略均未压平，未改生产策略，无本路在途；完整慢因及完整DAG仍未解决。PMP开启judge由另一会话负责。[证据](exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 进程内差距定位：独立69a12005，T1/4/8/32短测＋10项同Context配对确认原RegionQuery增量/搜索状态可放大约4倍，但fresh有慢反例，不改生产策略；6项回归/fmt/release通过，7项均退出。完整DAG及13倍精确分摊仍未完成。[当前状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 fresh A/B收尾：独立a8051515，native全量fresh未改善，改做迭代边界前缀固化（默认关闭）；10项定向/fmt/release、6/6 PMP OFF judge通过。LOAD同第9轮34.76→19.54秒，STORE仍退化，未默认启用或签全域非退化；11项已退出，性能最长1分钟，无本路在途。[状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 见证求值：独立26f76c97默认关闭；影子6–9轮成本覆盖均≥80%、误报SAT为0。限定回归/fmt/release与6份PMP OFF完整judge通过；5份PMP ON已接纳输入期望后态一致，但两项探索Timeout，非完整差分。T32/30秒同二进制根成功合并／终态未降，2分钟LOAD19／STORE20轮、完整64轮仍0，性能门槛未过；不默认启用。16项已退出、无本路在途，未合主线/未push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 局部补全诊断：独立c9aa36f6默认关闭；原生SAT本已刷新见证。T32/30秒STORE两个热点490个SAT全部固定旧赋值冲突，A=0、未知0，停止“固定旧值只补新变量”方向，未做执行快路及无候选的1分钟A/B。14/11/10项套件、fmt/release、6份PMP OFF完整judge通过；5份PMP ON有限后态一致，整体探索仍Timeout。4项已退出、无本路在途，未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 可选布尔证明预算：独立1d0f0f62默认关闭；首版分支类型复用范围错误已由红测修补，BranchFeasibility不继承预算，r1排除。修补版T32/30秒同二进制额度1048576：LOAD12→12轮、STORE15→12，第10轮下游分支查询约2.4→7–8次、总SMT更高，停止不升1分钟。有限回归及6份PMP OFF judge通过，5份PMP ON期望后态一致但探索Timeout；11项已退出。未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 最佳组合阶梯：源码不变1d0f0f62，冻结26f76c97仅见证快路开，T32。STORE5/10分钟最大26/32轮，LOAD10分钟33轮，未观察完整64收尾；RSS峰值4.11/4.97/5.43GiB。单调用64轮SMT外推线性约STORE107/LOAD90min、幂律169/172min，非实测；单成功路径PMP1–18次，完整clause路径与重试因子未闭合。不能签clause≤2h，放弃2分钟代理门槛。3项已退出，无新优化／源码提交／push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 出口统一验证：独立26f候选保持默认关闭，T32同二进制30秒LOAD/STORE吞吐48→16／32→14，查询回退区域外，无完整轮次改善；6/6旧judge通过，但PMP五份短测未完成，语义门未过。区域回归仅复现基线同3失败，未新增失败；7任务已退出，不提交、不合入，clause≤2h仍待解决。 [证据](exp/fullsym-timeout/iter/result.md)。


2026-11-17 断言义务收尾：修好本分支3项回归（96c41a82均通过），最终区域107/107、查询去重11项及6份旧judge通过；T32短测推进到64轮展开但未完成出口提交，五份PMP输入仍未完成验证。12项任务已退出，保留默认关闭候选；未push/合入，后续选项见报告。 [证据](exp/fullsym-timeout/iter/result.md)。


2026-11-17 义务域修订停止：4份补采检查在入口/前序/类型域下cfg=0x10、A=NA4反例仍SAT，固定模型复核通过；加回自身成功条件才UNSAT。按停止条件停STORE30秒，T32终态/分钟32→14，目标完整提交0；107区域/14查询义务/2诊断回归通过，2探针均退出，默认关闭未提交。 [证据](exp/fullsym-timeout/iter/result.md)。


2026-11-17 常量假断言死臂收尾：指定segment-dedup树HEAD1d0f0f62+未提交前置/修补，两处复用带完整守卫的死臂事务；T1–T4、111区域（5忽略）/14查询义务/fmt/release通过。30秒T32/4090的STORE吞吐24→48、LOAD48→72个终态/分钟，但完整64轮提交均0、RSS上涨，按简报不升级；pmp2开启侧judge未完成，双方后态一致及目标下游耗时未验证。9任务已退出，无本路在途，不提交/合并/push。 [证据](exp/fullsym-timeout/iter/status.md)。


2026-11-17 [纯函数摘要原型](exp/fullsym-timeout/iter/status.md)：通用分析器确认实际闭包读集，2–4 轮合成摘要的完整返回关系／正常域／读取守卫差异 UNSAT，写后失效与形状验证通过。24 定向、真实 IR 1、区域 111（5 忽略）、查询义务 14 通过；指定 516b4608 工作树默认关闭、未提交、无在途。真实 64 轮仅有下一步方案，尚未验证生产复用或性能。


2026-11-17 PMP小条目诊断收尾：仅诊断count=0/2/4，24项至120s均未完整，count=0独立复现pt_walk预算失败；部分缓存读回成功，resident因缺字段/截断未完成成对核对。29项全退出、OOM0，无源码/模型/基础配置修改、不提交。完整64条目及完成曲线仍未验证。[结果](exp/fullsym-timeout/iter/result.md)、[本轮状态](exp/fullsym-timeout/iter/status.md)。


2026-11-17 死臂候选2分钟对照收尾：516b4608仅加默认关闭诊断，1项只读/111区域（5忽略）/14去重义务/fmt/release通过。四项T32/4090、程序2m/包装130s/scheduler3m全退出；候选STORE/LOAD均52轮、完整64轮提交与出口开始均0，限时截在展开。单轮中位约0.43→3.8秒且check0；RSS约8GiB、末段约3.2GiB/min增长。目标下游无样本，不升5/10分钟；未提交，未动他路。 [证据](exp/fullsym-timeout/iter/status.md)。


2026-11-17 每轮耗时归因收尾：f3cf4715仅默认关闭诊断，同二进制T32/4090的STORE关/开30s各一次；1项分账/111区域（5忽略）/14去重义务/fmt/release通过。native push/pop/assert占增长65.27%（16–25轮53.03%），CPU样本约73.2%循环栈经过Z3_solver_push→内部化/位爆破；保存点克隆仅3.19%，未归因时间10.95%。已按>=50%停止，不升档、不跑LOAD、不实施方案；2项退出、无OOM，不提交，未动他路。 [证据](exp/fullsym-timeout/iter/status.md)。


<!-- lazy-pmp2-judge-current -->
2026-11-17 延迟Z3作用域PMP=2补验：96549e16/原冻结程序，--timeout为逐路径预算；放宽墙钟至5分钟后双方均进入resident。关闭侧sample0未接纳、sample1接纳一次，147个后态寄存器及内存/返回与历史普通模型一致；开启侧恢复1923路径后32GiB scope OOM，成对语义未验收，按停止条件不升10分钟。6项全退出/无在途，源码与基础配置未改、无Git写操作。[证据](exp/fullsym-timeout/iter/result.md#延迟-z3-作用域-pmp2-judge)。


2026-11-18 延迟作用域语义签收未完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧仅一次T32本机96GiB；逐路径30s/包装310s/外限360s，实际311.451s返回124，仍在探索、2853条已保留路径，0份judge。scope峰5.340GiB、采样RSS峰5.307GiB、OOM0；未进入resident，不能证明大内存解决历史OOM。只读确认全部恢复solver同时保留，已描述按路径/有界批次判完释放方案，未实施。已退出无遗留，不改源码/基础配置，无Git写操作。 [证据](exp/fullsym-timeout/iter/result.md#延迟作用域语义签收)。


## 2026-11-18 无 SMT 候选构造

2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。[结果](exp/fullsym-timeout/iter/result.md#无-smt-生成-dag)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](exp/fullsym-timeout/iter/result.md#无-smt-内存归因)。


## 合并历史共享（2026-11-18）

指定caa1b084候选完成，LOAD内存下降，限定回归通过；PMP=2关键judge触96GiB OOM，0输出、语义未签收，按brief停止。8请求均已退出，无遗留、不合入。下一步为resident按路径／有界批次恢复判完释放后复验。[报告](exp/fullsym-timeout/iter/result.md#合并历史共享)。


## resident judge 分批恢复（2026-11-18）

2026-11-18 resident judge 分批恢复候选收尾：指定 caa1b084 独立树，默认批大小=T、flag/TOML；3新TDD、118区域／14去重义务／7转储／60配置／3 CLI、release/fmt通过，exec原76＋7缺IR失败保持。本机T32／96GiB，4260路径134批、8520次bind，solver峰32、scope峰7.355GiB（历史68.816）；接纳报告及全部Sample字段同历史。守卫记录编号不同导致历史整行字节FAIL，按最保守停止，不签整体严格验收、不投4090；1项实际模型执行已退出无残留，不提交／合并／push。 [结果与证据](exp/fullsym-timeout/iter/result.md#resident-judge-分批恢复)。


## 欠账验证（isarch@fe2c9e08）

2026-11-18，当前fe2c9e08的PMP=2两输入与4090／62GiB以内judge均通过有限语义签收：本机3618路径、scope峰5.112GiB；4090 2847路径、scope峰4.706GiB，solver峰均32、OOM均0。sample0未接纳、sample1唯一接纳且前后状态／内存／返回同参照。两项均已退出；探索仍partial，完整DAG／全域未验收，不改源码或Git。共享controller继续服务另一会话任务。 [结果与证据](exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)。


## 表达式化简与共享（2026-11-18）

2026-11-18 表达式化简与共享评估完成：fe2c9e08／T32／4090，LOAD和STORE各120秒取得8份PMA慢查询，选5份离线；约572万展开节点已共享为3683–3696个DAG节点。三种通用化简均仅少65次树节点出现、DAG反增2，内部化计数完全相同；完整重放无稳定收益，按brief不实施生产开关、不做候选在线A/B或合并签收。6项实际请求全退出、OOM0；controller继续服务他路。源码未改，无Git写操作，完整DAG与未化简assumptions收益未验证。 [结果](exp/fullsym-timeout/iter/result.md#表达式化简与共享)。


## 共享终态保存历史语义签收（2026-11-18）

2026-11-18 共享终态保存历史6ff879d5通过有限签收：本机T32／96GiB、程序900s／外限1000s，2911路径／91批／5822次bind全部完成；sample0=0、sample1唯一接纳，148前态／147后态寄存器、内存／终态／返回及按序守卫赋值均同fe2c9e08本机参照。scope峰4.763GiB、OOM0；现有非空记录缓存回归实际1项通过、DTO记录1→1。探索partial／376路径超时，不签完整DAG／全域；5请求（含2次启动127及一次0项筛选）全部退出，无遗留，不改源码／基础配置、无Git写操作。[报告](exp/fullsym-timeout/iter/result.md#共享终态保存历史语义签收)。


<!-- flat-merge-20261118-final -->
2026-11-18 平铺队列候选完成：fe2c9e08独立树＋未提交增量，新增开关位于execution_limits顶层（recursive默认，ordered_events=false默认）。区域127/5忽略、去重义务14、共享历史4、配置/CLI各1及fmt/release通过；4090六项T32/30s全部按窗口退出，OOM0，无本任务遗留。flat更早产出正常终态，但跳过有环区域且查询成本增加，不签算法提速／完整DAG／全域语义，不建议合并、不做judge。 [报告](exp/fullsym-timeout/iter/result.md#平铺队列合并angr-式)。


- 2026-11-18 [无 SMT 与内存修复配置整合](exp/fullsym-timeout/iter/result.md#无-smt-与内存修复并入新配置结构)：任务分支提交fc7cc763合入固定isarch@ae8db4b3，四字段归solver；限定回归、默认48,945字节一致及30秒零check探针通过。LOAD限时124、72个未认证异常候选，无manifest／完整DAG；新版本PMP=2未验，三请求全退出，不push、不动主线。

<!-- region-newbase-20261118 -->
2026-11-18 区域利用率第二轮收尾：d9491ef9合入新基线并迁字段；无SMT八项T32/本机120秒对照已全退出。不限深度消除上限回退但未提高正常候选吞吐，主要仍是构造子解包；RSS峰4.206GiB、区域/采样事务深度34/66，无OOM或遗留。未合回isarch/未push，完整DAG未验。[报告](exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)。


<!-- ctor-unpack-20261118 -->
2026-11-18 构造子解包回退已收尾：80份真实现场普通SMT均UNSAT，确认无SMT/defer执行了不可行match臂。受测v1五分钟两指令正常终态都下降，默认关闭；最终v2补守卫冻结，18项有限验证通过，性能仍待复验。15请求全退出，不合入，完整DAG/真实judge未验。[报告](exp/fullsym-timeout/iter/result.md#构造子解包回退)。

**2026-11-18 平铺合并第二轮已收尾**：76235a36保留候选，新配置和预算内循环支持通过限定回归；真实PMP循环未成功、两模式judge均900秒未进入判定，不建议合入。14请求退出/OOM0。[结果](exp/fullsym-timeout/iter/result.md#平铺合并第二轮)。


<!-- baseline-regress-20261118 -->
2026-11-18 基线回归核对完成：4090/T32、逐路径120秒/包装130秒/外限150秒，fe2c9e08与fc7cc763的LOAD均32次PMP64提交、最远64；scope峰8.151/8.059GiB、OOM0。旧32与平铺递归0统一重算仍成立，但平铺的逐路径预算为30秒且使用候选构建；本轮未复现主线归零，不触发提交二分。两项124全退出、无遗留；完整DAG/STORE/全域未验，无源码或Git修改。 [报告](exp/fullsym-timeout/iter/result.md#基线回归核对)。

- 2026-11-18 [区域默认值有限语义签收](exp/fullsym-timeout/iter/result.md#区域默认值语义签收)：d9491ef9新/旧默认PMP2两输入均逐字段一致；最大区域12、未触旧预算边界，partial不签全域。全部请求退出，未改源码、未提交Git。


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮完成共享区域规则。实验分支 `dc88afe0`，实测核心 `d2591776`。ITYPE 与旧基线及两组织者逐字节一致，两种缺省无序的 PMP=2 judge 有限签收，区域串行和 8 线程各 150 项通过（5 忽略）。PMP64 历史配方 32／32，默认加 defer／lazy 1／2。旧档 StateMerge 占 4.83%，访问日志整表改造暂缓。8 个请求退出、OOM 0。 [统一完成](exp/fullsym-timeout/iter/result.md#flat-merge3-unified)。

<!-- unify-smt-nosmt-20261118 -->


有/无Z3统一候选收尾：105处审计，20处D下沉、1处帧所有权保留；默认样本字节一致，无SMT零check/全uncertified，SMT LOAD仍32次PMP64提交。有限回归通过，5执行退出/OOM0；严格结构优先及全域仍开放，不合入。[结果](exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一)。


<!-- fold-const-20261118 -->
2026-11-18 条件恒值折叠收尾：共用Jump结构判定，默认关闭；有限回归与release通过，16项退出、OOM0，解包叶子归零但五分钟正常候选速率下降，不合入。完整DAG/语义未验。[报告](exp/fullsym-timeout/iter/result.md#条件恒值折叠)。

<!-- arm-error-leaf-20261118 -->
2026-11-18 臂内执行错误叶子。候选默认关闭，WIP `847ed6a1` 已在指定分支合并 `isarch@ef5e571b` 至 `07aa32fa`，合并后限定回归和 release 通过。合并前五分钟 STORE 正常终态 281.21→212.31/分钟，性能门未过，未调度 PMP=2 judge。24 个请求退出确认，候选未并回主线。 [报告](exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)。


## Sail 模型符号写法还原

独立分支 `2edce019` 已完成限定验收，尚未合入。六处 P1 和显式 SEW P2 已还原，`assert_nfields` 因四条段访存的负长度 panic 保留。最终 IR 的五个目标共 9 组样本逐字段一致，3 项原生单测及严格 VVTYPE 绑定通过。LOAD/STORE 自由符号短窗仍退化，无 SMT 早退。107 个执行已确认退出，另 3 个在启动前取消。[报告](exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原)


2026-11-18 Sail 内层合并端到端。测试分支 `80e794c8` 已并入 `94250843`，可合入 isarch。B64、B129 各 17 通过、10 XFAIL，旧 282 项结果逐项一致，Rust 172 通过。外层按兼容性分组仍待实现。 [报告](exp/fullsym-timeout/iter/result.md#并入最新-isarch-与-xfail)

## 四臂反馈消融短测（2026-11-19，本轮未完成）

共享 scheduler 08:01 CST 恢复，已过 05:31 截止，16 份单臂任务均未派发。`7cc31eb8` 已有四臂入口、父 entry 评分与四次连发。观察器一致桶修正候选 14 项单测通过，release 构建和四臂实测待完成。历史 r5 B0 复算 1920 个 mutant、275 个平台差异、238 条旧 bucket 错标、0 个独立新候选。改变特权级与新留出签名相关，仍是小样本线索。[结果与证据](exp/fuzz-loop/result.md)

- 2026-11-19 三个性能候选本机收尾。Isla `perf/load-dag-20261119` 完成本机收尾，三个开关默认关闭。裁剪 `e61362f6` 守卫 99/95 归一化等价，建议合入。错误叶子 `17d6e2a4`、具体值合并 `3cfd1551` 通过限定 PMP=2 judge，保留独立候选。PMP=64 的两分钟具体值对照正常终态均为 28。 [报告](exp/fullsym-timeout/iter/result.md#三个候选收尾)

**2026-11-19 全符号 LOAD 在途定位**。全符号 LOAD 的 `translateAddr@13` 已定位到外层区域里的重复 PMP 检查。守卫复用将五分钟峰值 RSS 从 10.03 降至 3.48 GiB，增量撤销将同档结束的区域尝试从 35,556 增至 61,821。候选 `9582d6c9` 的 PMP=2 两输入签收通过。十分钟仍有 245 个区域在途，`translateAddr@13` 结束数为 0，全符号 DAG 待验。下一处采样热点为有限域反复扫描前缀。 [报告](exp/fullsym-timeout/iter/result.md#全符号-load-的在途区域与循环守卫)

- 2026-11-19 按需求解在 `adfd96bc` 上重测。两种模式区域串行和 PMP=2 两输入签收通过，按需需延长整进程窗口。10 分钟 LOAD 的 RSS 与根成功指标不支持推广，建议保留实验分支。 [报告](exp/fullsym-timeout/iter/result.md#最新-isarch-的按需求解重测)


## 不同位宽的位向量与联合载荷合并

Isla `perf/union-width-20261119@ba5c8309` 已交付不同位宽的位向量与联合载荷合并。A9、A17、E4、F1、F2 在 B64／B129 及递归／平铺模式均合成 1 条。PMP=2 两输入与 `5c84a41c` 签收一致，2,174 条路径的签名和次数相同。全符号 LOAD 两档观察各有 6 个 `translateAddr@13` 根成功，完整 DAG 待验。 [结果](exp/fullsym-timeout/iter/result.md#不同位宽的位向量与联合载荷合并)


## 切片端点的有限域组合枚举

Isla `perf/slice-endpoints-20261119@a0f5d447` 已交付。E4 与 G1–G3 在 B64／B129 均合为 1 条，PMP=2 两输入签收通过。原 IR 无 SMT 两档的 `pt_walk` 第 88 行枚举终止为 0，下一处为 `read_mem` 的请求长度，完整翻译仍待验。 [报告](exp/fullsym-timeout/iter/result.md#切片端点的有限域组合枚举)

### 2026-11-25 有限域联合收窄与定义投影

候选 `8bfefb88` 功能验收通过，已合入 isarch。T64 后段两处 320,414→145,815，下降 54.5%，尚超 5 万次目标 95,815 次。 [报告与证据](exp/fullsym-timeout/iter/result-finite-domain-calls.md)

### 2026-11-26 寄存器发布后保留向量写日志

候选 `1335a546` 已完成同窗对照，已合入 isarch（OV2）。第二轮两读定义减少 32 倍，整对 Z3 查询未达三分之一目标。 [报告与证据](exp/fullsym-timeout/iter/result-overlay-register.md)

### OV2 写日志符号下标比较

私有候选 `4150a70f` 的固定 LD 第二对为 6.77、4.48 秒。600 秒 LOAD／STORE 成功根 33／59，OV2 同窗 33／58。两场已用本机进程确认退出。[取证与验收](exp/fullsym-timeout/iter/result-ov2-z3-slow.md)

### 2026-11-26 主线 LOAD 三个长根

候选 `35e64943`（已合入 isarch `e80727c4`）已完成 600、1800、3600 秒同机对照，逐根保住 33 个成功根。一小时内三个长根均越过 100 万步，仍在途。后段共同卡在求符号位向量的具体长度。 [报告与证据](exp/fullsym-timeout/iter/result-load-long-root.md)
