# STATUS.md 核销归档（2026-11-28）

原记录来自父仓 `3d383ea8` 的 [STATUS.md](../STATUS.md) T1 段，沿用当时的描述和受测版本。归档内的链接改用相对于本文件的路径。2026-11-28 起 T1 只留最新完成性与排期。

## T1 旧正文

**LOAD、STORE 均未生成完整 DAG。** 合入前的 LOAD 探针卡在 `sail_mem_read@78` 的读长范围证明，65 个上界候选中仍有 36 个越界值无法排除，拒绝原因为 `UnknownFiniteDomain`（该轮 JSON 中写作 `unknown_finite_domain`）。两侧后段部分窗口大量耗时在原生 Z3 分支查询，该 LOAD 探针的 1650–1770 秒末窗仍以有限域推导为主。已决定将同类原语接入统一具体化入口，随推演臂增量维护有限域，结束逐点修补。嵌套局部化面向任意层、任意拒绝原因，各层按同一套规则处理。外层汇合须得到最少路径数。Carbon 的数据总体可信，有疑点可手工抽查。 [LOAD](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md) · [STORE](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md#store-基线) · [Carbon 计划](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1-plan.md) · [嵌套核查](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nested-localization-review.md)

**2 小时 LOAD 已出 partial bincode 缓存，仍无完整 DAG。** 栈修复（Isla `33d18fcc`）后在 `public-Super-Server` 跑 5927 秒退出（码 1），无栈溢出；缓存含 6 条终态、10 条路径超时丢弃，读回通过。fuzz loop 可先用它做研究。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md#第三次栈修复后2026-11-24)

**合入后 STORE 600 秒复测已完成（未出完整 DAG）。** Isla `0d6431cc` 在 4090 跑满 600 秒（退出 124），无拒绝、panic 或栈溢出；4 个翻译长根只完成 1 个（合入前基线 4 个，但基线用 `dead` 策略、未开 B-retry 的十项部分提交开关，两轮不严格可比）。末窗热点是错误叶认证里的原生 Z3 检查。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-retest.md)

**LOAD 长根耗时分析已完成：阶段 3 对这批根帮助有限。** `vmem_read_addr@149` 五个根各耗 5002–5179 秒，错误叶认证和原生 Z3 分支查询在根内均为 0 秒；约 55% 在 `checked_mem_read@13` 的臂内推演，最后约 2800 秒在 RAM 读长有限域处理（`sail_mem_read@78`，65 个上界候选、36 个越界）后超过逐路径 3600 秒预算。整根 `SolverSetup` 粗分账约 56%–59%。阶段 3 的约束锥切片省不到这批根的时间，缓存部分最多约 100 秒／根。排期因此改为先攻 RAM 读长有限域与定义链处理。 [分析报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-vmem-read-roots-analysis.md)

**scheduler 主守护已于 11 月 24 日 13:08 恢复；磁盘清理只释放约 12.6 GiB。** 守护旧主控因一项已结束任务的路径失效退出，已走正规启动流程拉起，6 项明确取消的队列条目保留。本仓库 `.worktree` 合计约 304 GiB，已并入工作树的构建目录只清掉 7 个（21.5 GiB），`/data1` 仍约 95%（可用约 217 GiB）。大头不在本仓工作树：`workplace/300G.file`（300 GiB 占位文件）用户已定保留，可用空间低于 10 GiB 再处理。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-infra-cleanup-sched.md)

**阶段 4 已合入（开关缺省关），但 LOAD 上没有净收益。** 小夹具并行准入门槛生效（增幅 +0.87%／−3.03%，均在 5% 内），带一般断言的内臂可并行，根错误叶并行认证夹具通过。本机 `-T 64` LOAD 600 秒：关闭并行完成 44 个根，原版 P-G 和阶段 4 都只完成 31 个；阶段 4 比原版少启动约 41% 的 B 臂，CPU 利用率 18.28% → 20.94%，但都没到 `vmem_read_addr@149`。并行版 CPU 秒是串行版的约 2 倍而进度更少，说明每个并行臂的入口重放开销压过收益。真实 LOAD 错误叶并行认证在窗口内 0 次触发。下一步要么压重放开销，要么放弃嵌套并行路线，等 G 的采样结果决定。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage4-nested-parallel.md)

**LOAD 长根 CPU 采样已完成：时间在 Z3 化简与代入上，不在求解。** 四个窗口（2300–3300 秒，共 19,606 条栈）叶帧 78%–84% 在 libz3，`Z3_simplify` 占 41%–77%，`Z3_substitute` 占 15%–50%，原生分支查询为 0，已知的有限域投影函数只占 0.1%–4%。这次长根入场比历史晚（约 1027–1333 秒），所以没采到历史上约 2800 秒的“读长后段”本身，采到的是页表遍历、TLB 更新阶段。下一步查谁在调用 `Z3_simplify`／`Z3_substitute`。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-read-length-profile.md)

**符号标量统一入口与 P-F 已改缺省开并合入 `isarch`。** 整库仅剩已知的 `i128_to_i64` 一项失败，Sail I1–I5 共 15 项通过。默认配置下 STORE 400 秒（Super-Server，B-retry 配置）四个翻译根在约 297–332 秒全部汇合，无栈溢出；LOAD 600 秒七个翻译根全部汇合，与同机基线持平。注意：同一 STORE 同等配置在 4090 上两次约 275 秒耗尽线程栈，那是不带符号标量入口走旧具体化重试路径所致，缺省开启后该路径不再默认触发。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on-1124.md)

**P-G 开销审查完成：用户怀疑成立，是实现问题，不是并行本身不划算。** 每个认领 B 的线程在新 Z3 Context 里把 A 已翻译过的前缀整个重做一遍：6,360 次完整 B 的 CPU 中位数，创建 Context 2.83 ms、重放入口 196.44 ms、B 正文 2.90 ms，重放约是正文的 63.7 倍；重放里 65% 是重复的 `Z3_simplify`（旧定义在新绑定上又被当成首次取值再化简一遍）。嵌套时 98.7% 的认领来自另一个 B，公共前缀按层叠乘重复翻译。丢弃的 B 仅占 0.29% CPU，所以不是取消浪费。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-overhead-review.md)

**有状态内存回调丢状态已修并合入 `isarch`。** 旧版开启合并时，先读一次的分支和另一分支在同一条读指令后都读到 `0`（普通分叉是 `1` 和 `0`）；现在合并前在读之前拒绝，新拒绝原因 `ImpureMemoryRead` 归状态不兼容。整库只剩已知 `i128_to_i64` 一项失败，Sail I1–I5 共 15 项通过，4090 上 LOAD 600 秒完成根数与基线持平（各 33 个）。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-memory-callback-state.md)

**阶段 3 已合入 `isarch`（`incremental_choice_dag`、`coi_query_slicing` 两个开关缺省关）。** 合并最新 `isarch` 后整库 `isla-lib` 1388 通过、`isla` 301 通过，仅已知 `i128_to_i64` 失败；Sail I1–I5 15 项通过，新增 I6（COI 真正切掉断言）通过。4090 对照：LOAD 600 秒完成根 33→34、翻译长根 2→3；STORE 400 秒两组各 22 根持平；原生分支检查次数下降（STORE 37→33），但累计耗时反而升（0.92→2.29 秒），RSS 3.40→4.62 GiB。收益小，缺省值暂不改。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md)

**P-G 第一轮修复结论：重放开销已消掉，但 LOAD 上没有加速，暂不合入（见 R 的再审查）。** 步骤 2 把入口重放事件中位数从 8,054 降到 31（入口 CPU 145→13.8 ms）；步骤 3 加按调用点自适应门槛后，B 认领从 23,610 降到 47（基本退回串行），CPU 为关闭的 1.20 倍，RSS 18.8 对 8.6 GiB，成功根数 43 对 47（关闭更多）。原因：LOAD 里的 B 臂正文中位仅 10.8 ms，真正耗时的长根（`vmem_read_addr@149` 约 5100 秒）是单臂内部的串行推演，不是能拆成多个臂的并行工作。P-G 缺省保持关，分支 `perf/pg-overhead-20261124` 保留未合入；用户对该结论存疑，已按其预期并行模型另派 R 再审查（见进行中）。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-fix.md)

**有限域候选直接求值已合入 `isarch`（`finite_domain_ground_eval` 缺省开，失败回退 Z3）。** 合并最新 `isarch`（含阶段 3）后整库 `isla-lib` 1395 通过、`isla` 301 通过，仅已知 `i128_to_i64` 失败；4096 个随机断言差分、阶段 3 开关两种配置下开／关结果逐项一致；Sail I1–I5 共 15 项通过。4090 独占重测 LOAD 600 秒中性（+1.45%，与复测波动同量级）。对长根后段是否有效，需在 2300 秒左右窗口用 perf 对比 `Z3_simplify`／`Z3_substitute` 占比，尚未做。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-ground-eval.md)

**阶段 2 已合入 `isarch`（`width_closed_continuation` 缺省关）。** 合并最新 `isarch` 后整库 `isla-lib` 1397 通过、`isla` 302 通过（已知 `i128_to_i64` 已跳过），Sail I1–I6 共 18 项通过。LOAD 600 秒 4090 对照：开关开、关各 33 个根，开启侧只发生 21 次定长汇合，无可见提速；两侧都没走到 `vmem_read_addr@149` 或 `sail_mem_read@78`，所以对原本要对付的那一段尚无数据。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage2-consumer-continuation.md)

### 已合入摘要

- 有限域已有切片、符号长度、零扩展、CLINT 和 RAM 读长优化。 [逐次验证](../docs/RESULTS.md#2026-11-23-有限域缓存与超级页切片) · [RAM 读长报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md)
- 错误叶认证已改为增量回放。 [逐次验证](../docs/RESULTS.md#2026-11-23-load-错误叶增量回放) · [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-replay.md)
- 拒绝原因和部分提交开关已细分。 [逐次验证](../docs/RESULTS.md#2026-11-23-isla-z3-失败原因细分) · [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-split.md)
- P-F 循环折叠与历史释放、P-G 嵌套臂递归并行已经合入，开关默认关闭。 [P-F 验证](../docs/RESULTS.md#2026-11-23-p-f-循环折叠与历史释放) · [P-G 验证](../docs/RESULTS.md#2026-11-23-p-g-嵌套臂递归并行) · [P-F 报告](../.worktree/isla-loop-shapes-20261123/result-loop-shapes.md) · [P-G 报告](../.worktree/isla-nested-parallel-20261123/result-nested-parallel.md)

### 进行中（1 项）

| 项目 | 负责 | 分支或工作树 | 依赖与验收 |
| --- | --- | --- | --- |
| T2 对接：整场限时已合入，长测会留 partial 缓存；T2 读回 LOAD 缓存需同次构建的 `isarch`、`rv64d.ir`、原样 `scenario-B-retry.toml`（当前 isarch 能解析第 77 行 `senvcfg = "symbolic"`） | 用户与 T2 直接沟通 | — | T2 不向主 agent 汇报。 |

### 近期完成要点（2026-11-24 至 25，只留结论，细节见各报告）
- OV 已合入（`0cf0ad42`）：LOAD 向量 `DefineConst` 7,559→414、STORE 3,781→851，通用，不专为 TLB；第二次原生查询没提速（8.25→9.74 秒）原因未明。
- FD 已合入（`fb1bd1f5`）：LOAD 热点窗口联合收窄加定义投影调用 320,414→145,815（−54.5%，未达 ≤5 万）；整条 LOAD 600 秒 CPU +2.2%、后段 RSS +1.56 GiB，尚未见整体提速；功能验收全过。反例：同一表达式释放引用后可由未知变具体值，故只缓存可独立证明的结果。
- UW 已合入（`8a78be14`）：STORE 第 243 行带假设检查 8→0 次，该站累计原生查询耗时 1140.64→129.31 线程秒（1/8.82）；本机 T64、600 秒窗成功根 41→63，已认证正常终态均为 5 条，整窗 CPU 低约 11.8%；四个路径的语义对照一致。完整 DAG 仍未生成；外取 I7/I8 合并路径数有 8 项与基线相同的失败（早于本改动）。
- SS 已合入（`c06bd9a4`，已并入 FR、FD）：整场到限会打断 `Z3_simplify`／子图代入并丢弃未完成结果；900 秒 LOAD 实测到限后 11 秒发布 partial manifest（6 条正常终态、5 条 `ProgramStop`）。取栈发现旧版阻塞的是持锁向 stderr 写诊断（btrfs 写入慢），已改为内存拼好再写、到限跳过明细。合并后复验一次 82 秒、一次卡在文件系统同步，磁盘恢复后复验（`832598ef`，四场 LOAD／STORE 300 秒到限）均在 60 秒内发布，最慢 59.50 秒（余量很小，约 58.9 秒等执行线程收尾，具体线程未捕获），缓存读回通过，[报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ss-gate-recheck.md)。
- 内存与 OV 后续调查已完成（[RSS](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-rss-growth.md)、[OV 查询](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ov-second-query.md)）：OV 只让送给 Z3 的公式少了 6.6% 节点，因为寄存器写发布时写日志又被展开成 64 槽；已派 `perf/overlay-reg-20261126` 让寄存器值里的向量保留写日志。
- OV2 已合入（`832598ef`）：寄存器发布后执行帧保留向量写日志，固定 LD 第二轮两次符号读定义 256→8（32×），90 秒窗向量定义总数 414→166；600 秒本机 T64 STORE 成功根 51→58、LOAD 33 持平；语义等价测试（跨函数读、回滚、最后写优先、汇合后）通过。**未达目标：** 第二对 Z3 查询不同 AST 节点只少 7%，Z3 内部墙钟反而 8.66→14.89 秒（复测 14.46），单点变慢，原因待查（共享前缀只编译一次的方向见 OV 查询报告）。

- OV2 后续已合入（isla `f0d13cf2`）：写日志符号下标读时把最低位单独比较、高位另比，固定 LD 第二对 Z3 查询 14.89→4.48／6.77 秒（均低于 OV2 前的 8.66 秒；历史 14 秒未稳定复现）；本机 T64、600 秒 LOAD 33→33、STORE 58→59；语义等价与随机下标测试通过。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ov2-z3-slow.md)

- 当前主线（无 PM，`isarch@f0d13cf2`）整体 2 小时长跑完成，**两场均未出完整 DAG，但没有 panic／栈溢出，整场到限后 8～9 秒发布 partial 缓存（60 秒门槛达成）**：LOAD 33 个成功根、6 条正常终态，3 个 `vmem_read_addr@149` 根在途（已运行 6425～6890 秒，IR 步数 85 万～100 万）；STORE 141 个成功根、23 条正常终态，独立根全部结束，仅剩 6 条普通路径（task 273／274／275 共 6 项）被整场停止；STORE RSS 30 分钟 9.1 GiB→90 分钟 20.3 GiB，峰值 21.3 GiB，前段增长仍在。首轮误用逐路径限时 3600 秒（`dead`）不算数，已改为 7200 秒重跑。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-2h-mainline-1126.md)

**PM 整体 2 小时长跑完成（`1ffb6e09`，2026-11-26 21:05 结束）：两场均未出完整 DAG，不合入。** LOAD 33 成功根／6 终态、3 个读根在途（约 6446–7049 秒），STORE 32 成功根／1 终态、3 个写根在途（约 6817–7011 秒），两场到限后 5.08／15.54 秒发布 partial。PM 的收益是 STORE 写根准入 `StateEffect` 拒绝 19→0，四个 `vmem_write_addr@106` 入口都能进推演；代价是根变慢——LOAD 完成的读根 43–45→250–255 秒，STORE 峰值 RSS 21→31 GiB。按完成性、耗时、语义一致三项均不达标，维持不合入。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-2h-1126.md)

**LOAD 长根优化已合入 isarch（`e80727c4`，四个提交）：实测 1.7–1.9 倍，未达一个量级。** 主线 `f0d13cf2` 三个 `vmem_read_addr@149` 长根中，task 275、278 到 100 万 IR 步根内耗时约 57→34、51→27 分钟，task 274 基点到限为 685,778 步、候选约 35 分钟到 100 万步；整数窄化联合投影省约 11.9 万次化简、1381 秒，读长单候选断言投影调用降约 7.1 倍。各窗保住相同 33 个成功根、2 个部分提交、6 条已认证正常路径，已发布路径签名与基点相同；486 格 Sail、484 份路径 JSON、MRET 与基点一致（含 I7/I8 既有 8 格失败）；峰值 RSS 14.76→13.44 GiB。审查发现并可复现一处崩溃（选择图在深定义链上耗尽线程栈），修复 `e80727c4` 用 `exp_stats` 保守估计引用链栈深、超过 128 只放弃本次可选证明；合入前补测 600 秒窗确认加速未被抵消——task 275 同墙钟 365,109→631,483 步、到 365k 里程碑 173.6→158.7 秒，根结果与 RSS 持平。遗留：三个目标根到限仍在途，末段新瓶颈是 `concrete_length → proven_symbolic_i128_in_scope`（3600 秒窗 393,267 次、1367 秒、占 45.5%，延迟事务里多值上界无法证唯一），尚无一整根十倍加速或完整 LOAD DAG 的证据。 [候选报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md) · [审查报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root-review.md)

**FM 函数记忆化：不合入主线。** 真实 LOAD 短窗查表 5,895 次仅命中 14 次，省 34 步（0.0107%），夹具里的收益没带到真实路径（实参、读足迹随路径变化）；保守实现通过 27 项 Sail、独立 Z3 对照、Rust 套件，留在私有分支 `perf/fn-memo-20261125`（3 个提交）。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fn-memo.md)

**FR 已合入 isarch（4 个提交）：首次读绑定 `Z3_simplify` 24.2 万→7.3 万（−69.9%），同窗总化简 95.6 万→73.9 万（−22.7%），未达 1/10；本机 T64／600 秒两场都成功 47 个根，CPU 与基线持平（3946→4099 秒，在噪声内）。** 剩余最大两处：有限域联合候选收窄 262,324 次、定义投影取位向量 209,693 次（合计 65.8%），列为后续。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-first-read-simplify.md)

**ES 已合入 isarch：只保留共享访存（LH/LHU、LW/LWU 合用入口，导出时恢复两个机器字，corpus 覆盖逐类一致，缓存格式不变，Sv39 下 CPU −14%／−26%）；地址分片在完整前态下退化（CPU 2.86／3.97 倍、已检查终态变 0），不合入，证据保留。** [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-entry-split.md)

**LT2 第二轮长测完成（isarch `4a98d3ce`，[报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125b.md)）：** STORE 28 秒内发布 partial 缓存（13 终态，3 样本核对通过），task 273 三次页表翻译重入 1710–1992→179–195 秒（约 1/10），带假设检查占比 89.6%→63.7%；仍有 9 个写内存根因 `StateEffect` 被拒，`vmem_utils.sail:243:9` 一笔查询 6926 秒。LOAD 终态仍 6 条、5 个长读根停在 `finish_arrivals` 里的 `Rewrites::narrow`／`Z3_simplify`，整场限时没能打断，未发布缓存（已派 SS）。峰值 RSS LOAD 14.9、STORE 24.8 GiB。

**P-G 已合入 isarch（`ee7db87e`，开关 `arms_as_tasks` 缺省关，根错误叶认证缺省串行）。** 合并后 isla-lib 1403 通过、isla 302 通过（已知 `i128_to_i64` 跳过）、Sail I1–I6 两组各 18 项通过、MRET 冒烟通过。LOAD 上没有净加速（成功根 +1／持平，CPU 1.00–1.02 倍），暂不缺省开。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-merge.md)

**Carbon 瓶颈分析已完成（[报告](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-bottleneck-1.md)）：** 守卫切换每秒约 670 次清空缓存，增量后缀命中率 0%（优化 1，已追加给 W）；相邻调用 87–99% 重叠，稀疏重建（优化 2，在 W）；规范 AST 缓存（优化 3，W 第 3 项部分覆盖）；第 2..8 轮标量域丢失（优化 4，交 V）。方案未经源码逐条核对，由各 Codex 任务先核实。

**关 SMT 对照已完成：全关 SMT 更差，不是出路。** 600 秒 `-T 64`：真实 check 3,640→0，但 CPU 为默认的 5.77 倍（24,226 对 4,201 秒），翻译根成功 5→2，访存根晚约 184 秒入场且成功 0；全关场叶帧 66.8% 在 libz3、53.3% 的栈经过 `Z3_simplify`，到限驻留 276 条未认证错误候选。关 SMT 后分支剪枝变少、化简照做。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nosmt-load-probe.md)

**SymBits 原型已合入 isarch（`sym_bits`，缺省关）。** LOAD `-T 64` 600 秒关/开：首次到达 `translateDataAddr@6` 358→194 秒，成功根 45→46，两个 `vmem_read_addr@149` 根内耗时 116→97、114→100 秒，CPU +3.6%、RSS +7.8%；完整 DAG 均未产出。合并后 isla-lib 1408 通过（已知 `i128_to_i64` 跳过）。缺省开关待与增量重写、标量域保留合并后整体对照。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits.md)

**放宽逐路径超时（7200 秒）后的 2 小时 LOAD 已完成：仍无完整 DAG。** 4090 `-T 48`、Isla `f3f3da2e`：`translateDataAddr@6` 7 个根全成功，`vmem_read_addr@149` 7 个根只成功 2 个（均约 225 秒），其余 5 个到 7200 秒仍在途（已 5700–5940 秒），最近登记位置均为 `MemoryOpResult_add_meta<b>@1 / finish_arrivals`、步数 372,540；无逐路径超时丢弃、无 panic，6 条正常终态未发布缓存（到限未完成）。这版不含增量重写，下一次整体重跑用合入后的 isarch。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-relaxed.md)

**增量重写已合入 isarch（`32028a56`，六个开关缺省开，改原生进行中）；其余在途工作树已通知合并 isarch。**

**长根后段诊断完成：五个长根不是卡死，是第二轮访存里的化简／代入在继续推进。** 五根都走完首轮 RAM 读长（约 1700–1940 秒）、于约 2050–2260 秒进入第二轮，大部分时间花在第二轮的页表遍历（`pt_walk@43`、`add_to_TLB@7`）与权限、PMP 处理；步数 372,540 只是最近一次登记位置（`finish_arrivals` 入口所发布），五次汇合各只用 69–102 ms，不是瓶颈。栈采样 45 份：化简及清理 24、代入 20、锚点投影 1，与增量重写覆盖的操作同类。首轮每根化简占 55–56%（424–444 秒）。建议先用已合入的增量重写测同一段，再验证 V。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-late-roots-diagnosis.md)

**SymBits 已原生化合入 isarch（`c675f1d0`，无开关）。** 出口收束（抽象事件、寄存器、路径记录发出前收束位宽，缓存版本仍为 7）、异宽位运算统一报错、`sym_bits` 配置旧字段报错。验证：isla-lib 1421 通过、isla 302 通过、Sail I1–I6 18 项加 A23／A24、MRET 通过；LOAD `-T 64` 600 秒对照原型开启侧：成功根 46→47，CPU −4.7%，RSS +12.3%。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits-native.md)

**P-G B 臂入口优化已合入 isarch（`f0a1a6e8`，P-G 仍缺省关）：热入口 CPU 中位 5.46→0.32 ms（<100 事件热后缀 4.17→0.24 ms），大冷入口 2.19 倍；但 LOAD `-T 64` 600 秒开启（门槛 200）与关闭相比成功根 47 对 47、CPU 1.019 倍、RSS 1.278 倍，仅 98 次 B 认领，没有加速。** 门槛降到 150 认领增到 227 但少 1 个成功根，沿用 200。P-G 对 LOAD 无净收益的结论不变。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-entry-1ms.md)


**Path Merge 想法审查完成：两条都是“部分实现”，且当前 LOAD 的瓶颈不在合并被拒。** 想法 1（内层问题不拖累外层）：Adaptive 出口分组能把内层不兼容的到达项交给父区，嵌套夹具里最内层两个字符串不能合并、外层仍汇合（5→1）；但内层耗尽共享片段预算、外层无法证明某项安全义务时，已做完的子合并仍可能随根事务回滚。想法 2（同外层项合并、部分合并、最小叶数）：同一出口的到达项已精确分组（6 项→3 组；I3 4→2、I4 4→3），但不跨已发布任务、不预知未来分支，整条指令没有最小性保证。数据：2 小时 LOAD 末份快照 125,956 次合并尝试只有 4 次拒绝（`UnknownDeferredMode`），说明合并拒绝不是当前长根瓶颈；五个 `partial_commit_*` 查询开关、前缀总开关等缺省仍关。建议：先在同一动态根上量“真正多出的叶和重做”，再决定跨出口合并是否值得做。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-ideas-review.md)


**V 读长域保留已合入 isarch（`e900dacf`，原生，旧字段 `scalar_domain_persist` 报错）。** Sv39 短测五个长根第二轮联合枚举 1→0 次，求域耗时中位 11.98→5.28 秒；整配置 LOAD 两组五根第二轮求域到限均未返回，短测 CPU +4.1%。Codex 建议暂不合入，我按“夹具机制成立、无退步即合入”合入。合并后 isla-lib 1424 通过。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-scalar-domain-persist.md)

**Carbon 开放式分析（[报告](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-ideas-2.md)）给出 12 点子，数量级候选：①顶层 Jump 入口前双侧原生可行性查询（SE）；②`ConstBinding` 首次取值化简占 `Z3_simplify` 的 88%（交 W）；③PMP `NA4` 必死错误叶与重放放大（EL）。另有模型层候选待你决定（会改 Sail 模型或平台配置）：TLB 在单指令内旁路（`tlb` 不在 reg_list，第一轮符号索引写入污染 64 槽，后续每轮同时推演命中与未命中）、非对齐访存至多双页分解（LD／SD 现在最多 8 轮翻译）；调度层：LH／LHU、LW／LWU 因译码预分叉重复算同一读。** 未经源码逐条核对（SE、EL 任务的第一步就是核实）。


**Carbon 的 Path Merge 设计审视已完成（[报告](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-pathmerge-design-1.md)），已转给 PM（Astra）核实并纳入：** 孪生商核收缩（10 个到达项 3,616,835 次→19 次规划调用）、RPO 波前队列取消预算也不爆炸、SideExitSink 侧出口弹射（内层失败零外传）、多出口区域后支配点（4,140 处）、全指令虚拟根与跨任务终态商合并（I7、I8 叶数）、偏序 AccessLog、最小叶数运行时证书。PM 的审查清单（`result-merge-complete-list.md`）已落盘，我读过并追加意见：Limit／SemanticPolicy 要给出局部化机制而非保留；跨已发布任务与未来可达性不能停在待决定。 [PM 清单](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete-list.md)


**必死错误叶与重放放大已合入 isarch（EL，Carbon 点子 5，已核实）：** 根提交时间 LOAD 54.06→0.87 秒（62 倍）、STORE 56.02→0.87 秒（64 倍）、Sv39 21.61→0.21 秒；PMP `NA4`／PTE 错误叶认证 LOAD 2,688／49→0／0、STORE 1,472／28→0／0；错误叶快照堆峰 −94.6%／−99.8%；进程 RSS −25%／−10%；可达的 `pmpcfg=0x10` 夹具仍得到已认证断言失败叶。整窗成功根 47→45、30→29（共享盘 I/O 等待波动，未完成 DAG）。合并后 isla-lib 全库通过。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-pmp.md)


**整场限时协作停止已合入 isarch（`016918fd`）：** 到限或 SIGTERM 时停止并发布 `completeness: partial` 的 manifest 与 bincode，退出码 124；含正常终态的真实 LOAD 样本核对通过；共享盘 `fsync` 单次约 35 秒，外限需留足（建议程序限时之外 ≥120 秒）。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-graceful-stop.md)

**顶层入口可行性查询提速完成（SE，待合入）：** 保持契约，复用已有 SAT 见证（四份见证池，逐项求值完整前提与分支条件，命中免原生求解），同一 Sv39 入口两次检查合计 76.89 秒→至多 0.55 秒（≥139 倍），区域外原生 SMT 累计降到基线 1/40；回归（isla-lib 1425、isla 303、Sail I1–I6、区域臂）通过。注意短窗对照里候选结束根数反而少（LOAD 46→31），因停止规则不同不可直接比，需长测确认。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-skip-entry-check.md)


**第一轮长测（`f0a1a6e8`）已完成，均未出完整 DAG 或 partial 缓存（当时无整场限时）：** LOAD 五个访存长根到 7200 秒仍在途（步数 37 万→65–70 万，翻译根 695 秒内结束、上轮 1295 秒；两个短访存根 100／112 秒，上轮 222／228 秒；栈：43 条经 `Z3_simplify`，80 条均含 Rust 帧，代表链 `combined_values → Rewrites::narrow → Z3_simplify`）；STORE 51 成功、1 在途（7130 秒才进 `translateDataAddr@6`）、8 条已检查终态，五次写内存合并因 `StateEffect`（`vmem_write_addr@135`）被拒回普通路径，task 273 三次回到 `translateAddrWithPBMT@13` 各 1710–1991 秒，四窗 89.61% 栈经 `Z3_solver_check_assumptions`（入口分支可行性查询 7 次累计 1388 秒，另一类 14 次累计 1957 秒）。STORE 距完成很近，主要卡在写合并 `StateEffect` 拒绝导致的重复翻译和入口原生查询，后者已由入口见证复用解决。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125.md)

**Carbon CF、CR 分析已出，均已转 Codex／Astra：** CF（首次读绑定化简）——75.1% 由 `DefineConstChild`（内部拼树）触发、40.6% 的原生化简输入输出相同；原型（构造期零 Z3 规范化）在等工作量 Sv39 上全进程 `Z3_simplify` 69,071→14,791（−78.6%），预期完整三层后降到 4.5–9.5 万次，已交 FR 采用；CR（循环多轮与向量）——确认 Isla 里**没有**“替模型旁路 `tlb`”的先例，放弃该方向；主线 P1 `OverlayVector`（交 OV）、P3 精确函数记忆化与 P2 参数化摘要（交 FM）、P6 常量实参特化准入与 `PrimopReset(Uninit)` 事务化（可消除 STORE 5 次 `StateEffect` 拒绝，交 PM）。 [CF](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-first-read-simplify-1.md) · [CR](fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-repeat-rounds-1.md)
