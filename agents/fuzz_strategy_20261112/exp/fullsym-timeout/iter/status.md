# 全符号 LOAD／STORE 当前状态（2026-11-23 晚）

LOAD 和 STORE 均未生成完整 DAG。阶段 1 的统一具体化入口与随臂增量有限域正在 `perf/stage1-resolver-20261123` 实施。阶段 1b 的 P-E 局部化拒绝和构造子内 `Poison` 合并正在 `perf/stage1b-pe-poison-20261123` 实施。两项由 Astra 并行推进。后续按 JSON 拒绝分类、变长岛定长汇合、选择图与根出口约束切片、嵌套并行与提交认证的顺序推进。 [完整排期与设计](../../../../../specs/TODOs.md#剩余待办) · [阶段 1 盘点](result-stage1.md) · [阶段 1b 简报](brief-stage1-pe-poison.md)

# JSON 拒绝原因名（2026-11-23，候选待合入）

区域诊断、统计和路径终止摘要的新标签与 Rust 变体同名。109 项 Rust 定向测试和四个 release 构建目标通过。 [结果](result-json-reason-names.md)

# RAM 读取字节数（2026-11-23）

父仓 `762c83ff` 已合入联合推导提速。基于 Isla `28682378` 的候选 LOAD 七根在 782.4 秒内汇合，四个复杂请求完成首次读长推导。三个在 `sail_mem_read@78` 以 `unknown_finite_domain` 拒绝，65 个候选中有 36 个尚未排除的越界值。另两个后继根在 `set_X@31` 以 `unknown_deferred_mode` 整根回滚。1800 秒保留 11 条已认证正常终态，1650–1770 秒末窗以有限域推导为主。 [计数、逐根时刻与末窗栈](result-read-mem-bytes.md) · [根诊断](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json)

# CLINT 宽度转换与 STORE 复测（2026-11-23）

Isla `42ded6f1` 的 STORE 四根均在 550 秒内汇合，末窗 17／21 条活跃栈位于原生 Z3 检查。父仓 `9d7f34e3` 已合入 CLINT 宽度转换。基于同版的 LOAD 候选五个后继越过 CLINT 判断，1800 秒时停在读取字节数的联合有限域上。 [逐根结果与采样](result-within-clint.md)

# LOAD 错误叶增量回放（2026-11-23）

父仓 `f4eab5a8` 已合入。基于 Isla `8893fa65` 的回放候选逐项认证七根的 2,989 叶，SMT 回放事件减少 98.31%，提交各耗 94.78–133.19 秒，最后一根在 738.34–738.84 秒汇合。该版 750 秒后 219 条活跃栈中有 108 条位于原生分支查询，另有 28 条位于终态认证。在当前版本按同窗复核待办。 [报告](result-errleaf-replay.md)

# Z3 查询失败细分（2026-11-23，已合入）

父仓 `a5919a5c`、`830d71ed` 先后合入。现行原因包括 `unknown_finite_domain`、`z3_timeout`、`z3_resource_exhausted`、`unknown_z3`、`unknown_deferred_mode`、`path_timeout`，已证不可满足的出口记为 `exit_unsat`。部分提交按类别开启，旧组合开关报错。Z3 细分候选默认特性 30 项、线程中断特性 4 项定向测试及四个 release 构建目标通过。 [结果](result-unknown-split.md) · [上一版分类](result-unknown-taxonomy.md)

# 循环折叠与嵌套臂并行（2026-11-23，已合入）

父仓 `fa45863f` 合入 P-F，两个开关默认关闭。在启用 `loop_fold_shapes` 的 N=16 嵌套扫描夹具中，开启 `prefix_compact` 将记录槽从 641 降至 3，600 秒 LOAD 未见内存收益。`8756340a` 合入默认关闭的 P-G，两层与三层小夹具中位耗时增加 25.8% 与 27.0%，LOAD 长根未测。此前有限域优化由父仓 `ddc95c13`、`a6d26f64`、`f885c787` 固定，切片中位 7.3 → 0.3 秒，随后七根依次通过 TLB 掩码长度和零扩展。 [P-F](../../../../../.worktree/isla-loop-shapes-20261123/result-loop-shapes.md) · [P-G](../../../../../.worktree/isla-nested-parallel-20261123/result-nested-parallel.md) · [逐次验证](../../../../../docs/RESULTS.md)

# LOAD 1800 秒探针（2026-11-23）

Isla `8893fa65` 的七个原始根都已开始提交。累计 2,240 次原生检查共耗时 6.06 秒，后段采样主要落在错误叶检查点回放。第六次 PMP 扫描和完整 LOAD DAG 均未出现。 [逐根验证](result-load-1800.md)

# long11 `mip` 配对回放与范围义务测试（2026-11-23）

两份样本均被同一 LOAD 路径接纳，守卫一致。省略前态 `mip` 后，judge 补出 `mip=0x0`，原期望后态为 `0x8`，报告记录 1 条不一致。范围义务定向测试修复后 1 项通过，候选待 Claude 提交。 [完整结果](result-mip-verify.md)

# P3 根出口认证失败局部化（2026-11-23，未合入）

隔离工作树已实现默认关闭的 `root_cert_split`：在最终 ITE 合并前按原始到达守卫重验出口义务和候选；失败时通过既有 `Separate` 保留各守卫普通后继。新增夹具、嵌套失败 18 项、诊断 8 项和 release 构建通过；`region` 筛选集 297 通过、22 忽略、1 个范围义务失败待归因，未签全绿或性能收益。无可复用根出口 Unknown 场景，未提交 scheduler 探针。[完整结果](result-root-cert.md)

# `pmpCheck` 循环记录收束候选（2026-11-22，未合入）

`perf/pmp-loop-20261122` 已在默认关闭的 `prefix_compact` 下压缩无寄存器、无内存写入循环的运行时合并记录。真实 T64 对照把 LOAD 600 秒末尾 `pmpCheck@80` 的返回／继续记录从 127,832／122,697 降到 511／511，峰值 RSS 21.13 → 19.03 GiB；STORE 300 秒从 120,832／82,781 降到 384／384，但 RSS 仅 10.18 → 10.10 GiB。区域／事务最大深度未降、完整 DAG 与样本 judge 均未达，因此保持开关关闭，待 Claude 审核 Git 操作。[结果](result-pmp-loop.md)

# STORE Unknown／拒绝短探针（2026-11-22，已收尾）

当前 `isarch@75390184` 的 `public-Super-Server` T64／300 秒全符号 STORE 只有 success（根 22、全层 17,968），`solver_unknown`、区域拒绝和最终逐路径超时均为 0；峰值 RSS 10.17 GiB。未满足开关对照条件，不升 600 秒、不改源码，完整 DAG 仍未验收。[结果](result-store-probe.md)

# 表达式调用点归因（2026-11-22）

`perf/translate-cache-20261122` 的 v2 T64／180 秒 LOAD 已完成。38 个逐轮互斥计时合计 13.049 秒，`other` 为 13.029 秒（99.8445%），其中 `split_misaligned@pc=11` 为 12.332 秒。`other` 是默认归类，统计没有顶层 `Exp` 的结构相等命中率；候选 1 保留不合入，不据此认定可去重或承诺收益。此前 daemon 已停止的记录仅为历史状态。[完整结果](result-translate-cache.md)

# NA4 前态合法性

Isla `perf/na4-prestate-20261121@ffbca73c` 已实现 G≥1 时每个 PMP 配置项的 A 字段排除 NA4。G=0 路径保留。9 份真实查询冷重放转为 UNSAT，耗时 1.57–3.98 毫秒。全量回归与 PMP=2 两输入通过，待 Claude 合并和复测全符号 LOAD。 [报告](result.md#na4-前态合法性)

# long10 路径探索与缓存发布（已收尾）

Isla `5a008335` 在本机 T32 的带 SMT 全符号 LOAD 中用 43 分 16 秒结束路径探索，收集 242 个已检查正常终态和 6,338 个已检查错误叶，另有 102 条最终逐路径到限。发布阶段的采样峰值 RSS 为 44.24 GiB。7,200 秒程序到限时仍在写段文件，保留 82.17 GB JSON 和 2.10 GB bincode。日志未见 panic，未发布 manifest，缓存读回和抽样 judge 待验。 [报告](result.md#long10)

# long9 路径探索与缓存发布（已收尾）

Isla `71626c6a` 的带 SMT 全符号 LOAD 在 31 分 32 秒结束路径探索，记录 190 个已检查正常终态、5,015 个已检查错误叶和 84 条最终逐路径到限。缓存发布准备阶段触及 16 GiB 主机可用内存保护线，进程峰值 RSS 180.21 GiB。无 panic、无缓存文件或 manifest，抽样 judge 条件未满足。 [报告](result.md#long9)

# 缓存发布流式化

Isla `5a008335` 已合入 isarch。发布逐条转换、校验和写出，schema 7 跨段引用错误叶共享前缀。long10 正在复测真实 LOAD 的发布峰值、耗时和文件大小。集成测试修复 `d6102065` 已通过验证，待 Claude 合并。 [报告](result.md#缓存发布流式化) · [集成测试修复](result.md#集成测试修复)

# long8 路径探索与缓存发布（已收尾）

Isla `71626c6a` 的带 SMT 全符号 LOAD 在 30 分 21 秒结束路径探索，记录 151 个已检查正常终态、4,511 个已检查错误叶和 73 条最终逐路径到限。缓存发布准备阶段触发 96 GiB RSS 上限，采样峰值 98.04 GiB，无 panic、无 manifest，缓存发布待验。 [报告](result.md#long8)

# long7 长尾归因与首项优化

long7（Isla `f35e0bda`）已到两小时程序限时，121 个已检查正常终态、3,692 个已检查错误叶，无位宽 panic、无完整 DAG 或 manifest。候选 `perf/long7-tail-20261121@71626c6a` 已交付。T32 十分钟 LOAD 在 `checked_mem_read` 的目标解包处将出口义务登记从 52 次降至 0 次，记录到至少 53 次守卫复用。已检查正常终态 35 → 58，峰值 RSS 35.72 → 36.65 GiB。长尾原生 check 的净收益和完整 DAG 待验。 根库、执行器库及双位宽场景矩阵通过。 [归因](result.md#long7-长尾归因) · [候选验证](result.md#首项优化)

# long6 路径探索与缓存发布（已收尾）

Isla `fe5cb74c` 的带 SMT 全符号 LOAD 由本机 scheduler T32 执行，16 分 50 秒时在 `sys/vmem_tlb.sail:144:12` 的 `and_bits` 检出左 36 位、右 27 位。SIGABRT 退出前记录 77 个已检查正常终态、2,558 个已检查错误叶，峰值 RSS 42.60 GiB。未到缓存发布，无 manifest，未触发 judge，进程均已回收。 [报告](result.md#long6)

# long5 路径探索与缓存发布（已收尾）

Isla `fc908dfb` 的带 SMT 全符号 LOAD 由 scheduler 在本机 T32 运行。16 分 37 秒时 Z3 因 `bvand` 的 27／36 位操作数不匹配退出 1，保留 76 个已检查正常终态和 2,560 个错误叶的日志。峰值 RSS 40.44 GiB，未到缓存发布，无 manifest，未触发 judge。运行及监督器已回收，发布修复仍待实跑验证。 [报告](result.md#long5)

# SATP 查因 C（2026-11-20）

历史 `translationMode@56` 的 39／53 次回退均在原生查询前发生，当前缺省已能汇合。位宽映射拒绝已消失。无 SMT LOAD 在线程栈中实测到页表切片反复代入前缀，带 SMT LOAD 在 VPN 切片边界检查回退。各有一个独立候选，限定回归通过，五分钟均未完成翻译汇合或 DAG。 [报告](result.md#smt-long3-satp)

同版单开关对照分别复现两处位宽拒绝和 22 次标签回退。函数探针确认当前 LOAD 的 PBMT 入口已有实际地址及页故障返回。两次五分钟采样确认页表递归在后续层又进入切片有限域推导，有限域候选的整体提速仍待证实。 [复查证据](result.md#smt-long3-satp-recheck)

# 错误叶内存（2026-11-20）

Isla `perf/errorleaf-memory-20261121@6eeb54ea` 共用错误叶前缀并分批释放认证求解器。T32 300 秒 LOAD／STORE 的 head 堆下降 32.2%／29.6%，缺省 64 叶峰值 RSS 下降 2.7%／7.8%。库测试、场景回归和 PMP=2 judge 签收通过。 RSS 收益低于门槛，分支保留，全部进程已收尾。 [报告](result.md#错误叶内存)

# 范围义务的延后证明（2026-11-20）

Isla `perf/range-narrow-20261121@d8deb5c3` 已交付。`defer_range_proofs`、`defer_ctor_checks` 缺省开启。120 秒 LOAD 的窄化处回退 7 → 0，`get_X@16` 总回退仍为 7 次，均在后续寄存器向量索引检查。库测试、B64／B129 场景和 PMP=2 两输入签收通过。 [报告](result.md#范围义务的延后证明)

# smt-long3 查因 A2（2026-11-20）

独立分支 `perf/timeout-account-20261121@f3f349ec` 已交付默认关闭的活动路径分账。原预算复跑 14／10 条最终到限，SMT 占比中位数 79.40%／83.29%，回滚的原生 check 为零。旧路径统计会在嵌套执行时从帧恢复并漏掉查询。2,400／3,600 秒五分钟对照均无到限，历史 154／173 条的完成数仍无法可靠外推。八项运行均退出。 [报告](result.md#smt-long3-查因-a2)

# smt-long3 查因 B（2026-11-20）

两项短窗确认错误叶的 checkpoint 执行迹复制和认证批内 Z3 状态。原两小时堆归属欠历史快照。`get_X` 臂内的范围询问返 Unknown，因而跳过出口义务检查。枚举对可回滚统计取差已在 `fix/enum-counter-20261121@da2fbccc` 修复，29 项相关库测试通过。 [报告](result.md#smt-long3-longcause-b)

# 带 SMT 长跑第三轮（2026-11-20）

**查因 A 已交付。** 五份同站点重采的分派公式覆盖 64 项 PMP，冷重放主要花在 Z3 搜索。原长跑 179／202 条到限诊断的路径 SMT 占比中位数为 26.5%／25.4%，回滚后的完整成本待分账。三处区域 `solver_unknown` 来自延迟区域内的符号构造子解包，计时快照内部 check 为 0。 [诊断与修法顺序](result.md#smt-long3-查因-a)

本机 LOAD／STORE 同批各 T32，Isla `5af7617e`、还原版 IR、官方 Z3 5.4.0，显式开启独立错误叶。两项到两小时，正常终态 445／547、错误叶 6,211／8,787，完整 DAG 未达。求解热点转到 PMP／PMA 结果分派，峰值 RSS 52.56／51.79 GiB。全部进程已退出。 [报告](result.md#smt-long3-5af7617e) · [进度](../../../../../.worktree/isla-smt-long3-20261121/artifacts/progress.tsv)

# 错误叶认证开销（2026-11-20）

Isla 候选 `perf/errorleaf-cost-20261120@5af7617e` 复用同一根区域内错误叶的 Z3 上下文。本机 T32 十分钟 LOAD／STORE 的 NA4 累计 check 时间下降 78.8%／82.8%，正常终态由 22／0 增至 88／88，峰值 RSS 由 13.10／11.05 增至 15.91／15.39 GiB。四项均到限，完整 DAG 待验。 PMP=2 两输入、全量库、嵌套 property 和场景矩阵通过。 [报告](result.md#错误叶认证开销)

# 循环、调用与独立错误叶（2026-11-20）

Isla 主线已包含循环与调用的合并提交 `f61bd2dc`，原任务分支和检出已清理。库测试 1,222 通过、0 失败，嵌套 property 54 项通过。全量场景 414 PASS、6 TODO，仅 B8、B10、B12 的合并格从两条变为一条。B11 保留独立错误叶，PMP=2 两输入签收与参照一致。 [合并报告](result.md#loops-calls-与-isarch-合并) · [原候选](result.md#循环调用与独立错误叶)

# 确定性汇合计划与页表汇合分账（2026-11-19）

Isla `perf/joinplan-20261119@9e848aff` 已交付确定性汇合计划与分账。串行区域 246 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 两输入语义签收通过。120 秒对照汇合 CPU 47.79 → 30.42 秒，五分钟根成功均为 141，汇合 CPU 接近，RSS 1.48 → 1.62 GiB。完整 DAG 待验。 [报告](result.md#确定性汇合计划与页表汇合分账)

# 工作树清理复查（2026-11-20）

已移除 4 个完成任务的 Isla 检出及已并入分支，证据在原路径。/data1 可用空间净增 23.80 GiB。 [清单和复查结果](worktree-cleanup-plan.md#2026-11-20-0158-cst-复查结果)

# 旧审计分支处置（2026-11-19）

Isla `chore/old-branches-20261119@4a51c5c3` 汇合四组移植。13 个旧分支中，4 个移植、5 个可清理、4 个保留。区域和有限域串行、54 项嵌套 property、全量场景无新增失败。PMP=2 基线与候选均完成 2,174 条路径重放，两份输入接纳 0／1，唯一守卫与后态一致。 [决定表与验证](old-branches-decisions.md)

# 带 SMT 长跑（2026-11-19）

11 月 20 日 `f61bd2dc` 的第二轮简报长跑已收尾。LOAD／STORE 各 T32，均到两小时，分别记录 88／15 个正常终态、5,024／7,102 个已检查错误叶、73／105 条逐路径超时错误。独立错误叶所对应的 PMP NA4 断言占累计 check 时间的 91.70%／98.64%。两项未生成完整 DAG，无 manifest、原生 Z3 超时或 panic，进程全部退出。 [报告](result.md#smt-long2-f61bd2dc) · [进度](../../../../../.worktree/isla-smt-long-20261120/artifacts/progress.tsv)

11 月 20 日 `49f6ba7b` 复跑已收尾。两项均到两小时，LOAD／STORE 记录 476／484 个已检查正常终态、169／173 条逐路径超时错误，均无完整 DAG 和 manifest，原生 Z3 超时、panic 均为零。末次 Z3 存活 context 为 33／32 个，分配估计 16.50／19.02 GiB，枚举及候选重试查询去重耗时占 0.90%／2.70%。本轮进程均已退出。 [复跑报告](result.md#带-smt-长跑复跑49f6ba7b还原版-ir) · [进度](../../../../../.worktree/isla-smt-long-20261119/artifacts/retest-49f6ba7b/progress.tsv)

`isarch@92945c96`、还原版 IR、PMP 64／可写 32、本机各 T32 的带 SMT 长跑已收尾。LOAD／STORE 都到两小时，分别记录 326／394 个已检查正常终态、157／162 条逐路径到限错误，均无完整 DAG 或 manifest。PMP／PMA 结果分派占两项累计 Z3 check 时间约一半。枚举专属 check 计数回绕。两项无 panic，实验进程均已退出。 [结果](result.md#带-smt-长跑最新-isarch还原版-ir) · [进度](../../../../../.worktree/isla-smt-long-20261119/artifacts/progress.tsv)

# 无 SMT 长跑第三轮（2026-11-19）

`perf/consumer-no-split-20261119@53f44eb5` 已交付指令内候选汇合。两种组织方式和位向量实现下，E1、E2、E3、E5、E6 一条，E4 两条。PMP=2 在 26 条保留路径中接纳为 0／1，守卫和前后态同参照。该改动已进入本轮基线。 [报告](result.md#具体消费者的指令内候选汇合)

Isla `perf/union-width-20261119@ba5c8309` 已交付不同位宽的位向量与联合载荷合并。A9、A17、E4、F1、F2 在 B64／B129 及递归／平铺模式均合成 1 条。PMP=2 两输入与 `5c84a41c` 签收一致，2,174 条路径的签名和次数相同。全符号 LOAD 两档观察各有 6 个 `translateAddr@13` 根成功，完整 DAG 待验。 [本轮验证](result.md#不同位宽的位向量与联合载荷合并)

`isarch@4e0ad168` 的 LOAD 到限，保留 518 个未认证正常终态，退出时排队 765 项。STORE 在 105.42 秒退出，发布 140 个终态的部分缓存，摘要记 332 条执行错误。两项 `retry_operand` 均为 0，完整 DAG 未达。旧头 `eb34aa2a` 的 LOAD／STORE 均于 1986.08 秒中止，记录为 `aborted-old-head`。全部实验进程已退出。 [新头结果](result.md#无-smt-长跑最新缺省) · [旧头记录](result.md#无-smt-长跑旧头中止) · [进度](../../../../../.worktree/isla-nosmt-long3-20261119/artifacts/progress.tsv)

# translateAddr 全符号 LOAD（2026-11-19）

Isla `perf/concrete-default-on-20261119@203da29d` 缺省开启具体值合并。区域 269 项、B64／B129 property 54 项、场景 42 项通过。PMP=2 两输入有限签收通过。原 IR 本机 T32 两分钟，`satp_mode_width_forwards` 状态不兼容 45→0，切片枚举拒绝改由有限域重试。完整 LOAD DAG 待验。 [报告](raw/concrete-default-on-20261119/result.md)

全符号 LOAD 的有限域前缀索引已在独立分支 `perf/fd-prefix-20261119@138b8650` 交付。区域和有限域串行测试 282 项通过，PMP=2 同配置两输入语义签收通过。原 IR 本机 T32 十分钟仍有 15 个 `translateAddr@13` 在途，结束数为 0，完整 DAG 待验。采样中的下一批热点为进度及内存诊断的表达式大小统计、Z3 表达式化简。 峰值 RSS 4.55 GiB，共 187 个区域在途。 [报告](result.md#全符号-load-的有限域前缀复用)

`perf/state-effect-20261119` 已提交调用效应检查 `740a4793`、扩展位宽重试 `17895cf8`、定义链投影 `56ae7c0f`。关闭效应延后后，零扩展 120 秒探针命中 82 次有限域候选，原位置的枚举报错为 0。开启效应延后后，首个内层拒绝是 `satp_mode_width_forwards@11` 的 I64 返回值 57／48 不能直接合并，`translateAddr@13` 无结束记录。最终版 10 分钟探针墙钟 603.24 秒、峰值 RSS 17.952 GiB，全局根成功 24。三个提交均通过逐路径 300 秒的 PMP=2 两输入有限签收。全符号 LOAD DAG 待验。 [调查与验证](result.md#调用效应与零扩展位宽)

---

# 区域预算配置收尾：-1关闭，合成IR通过，真实热点未重现

2026-11-17，指定no-budget工作树，96549e16加未提交差异；TOML `region_step_budget` 与CLI `--region-step-budget`，默认8192、-1关闭、非法值报错。普通共享与循环独立/逐轮预算全部覆盖，步数诊断保留。长区域及长单轮覆盖/结果等价，区域118通过/5忽略、去重义务14、配置/CLI非法值、fmt/diff/release通过。

同冻结二进制T32/PMP=0/4090的30秒及120秒对照，StepBudget均0；120秒默认/-1的pt_walk根成功246/193、作废367/261，正常终态919/709、RSS采样峰5.342/5.170GiB。30秒终态变化反向，不签性能收益/退化；真实预算热点、完整DAG与真实judge未验收。按小实验范围停在2分钟。

共享daemon失效后改用scheduler独立前台批次；8请求执行退出均确认，包含启动127和两项取消，旧失联请求仅标记本轮cancel防止重放。scope OOM0、本路在途0；不改模型/基础配置/他人工作树，不提交/合并/push。原失败、调度选择与未验证项保留。

[完整报告](result.md#区域预算可配置-1-关闭) · [对照数据](raw/no-budget-20261117/comparison.json) · [退出审计](raw/no-budget-20261117/exit-audit.json)

---

# 延迟 Z3 作用域 PMP=2 judge：关闭侧完成，开启侧OOM，按停止条件收尾

2026-11-17，指定96549e16树，源码未改。短档未进judge是墙钟不足：--timeout30s为逐路径预算，resident等待探索队列清空；两侧远端完整r4输入逐字段一致，mtime/mip正确。程序路径预算保留30秒，墙钟逐级至5分钟后双方均进入resident。

关闭侧1419条保留路径、228.80秒完成两输入判定：sample0未接纳、sample1接纳一次，guard/post唯一，147后态寄存器及内存/返回与历史普通执行模型逐字段相同。开启侧1923路径已恢复，301.55秒触发32GiB scope OOM，输出0行，无成对后态证据；命中停止条件，不升10分钟或加内存，不签成对语义PASS。关闭侧探索仍partial/261路径超时，零接纳不是全域排除证明。

6项全部退出确认、retrieval complete、无清理残留/本路在途；OOM1。只改实验配置、取证与记录，无Git写操作，不动源码、模型、基础配置或scheduler。后续需先降低resident内存或另议资源，完整DAG/全域语义及上轮下游/RSS仍开放。

[完整结果](result.md#延迟-z3-作用域-pmp2-judge) · [阶段汇总](raw/lazy-pmp2-judge-20261117/summary.json) · [退出审计](raw/lazy-pmp2-judge-20261117/exit-audit.json)

---

# 延迟 Z3 作用域收尾：64轮可提交，PMP judge及整clause仍开放

2026-11-17执行指定简报，独立a286b00c树加默认关闭 ISLA_REGION_LAZY_Z3_SCOPE，只改变defer内临时native scope；创建时guard AST、完整到达守卫、读取足迹及原查询拒绝语义保留。T1–T5、区域116（5忽略）/去重义务14、fmt/release通过；额外事务31过1失败，原基线同项复现。

同二进制T32/4090，30秒共同轮号斜率STORE/LOAD下降43.5%/42.0%，native斜率0；按门槛升程序2m/包装130s/scheduler3m。候选64轮提交30/29次（含收尾），基线0/0；出口检查约24ms、提交148–151ms。STORE目标下游仅2条返回22.069/26.352s，LOAD关联样本0；RSS峰10.38/10.51GiB，终态数下降，未签整体非退化或完整DAG。

PMP=2两输入开/关均未进入resident judge，过滤/接纳与后态一致未验证。10项全部退出、OOM0、无在途/清理残留；按brief止于2分钟，不加机制、不提交/合并/push，不改模型/基础配置。待补两输入认证、下游慢查询与RSS及完整clause。

[结果](result.md#延迟-z3-作用域) · [数据](raw/lazy-z3-scope-20261117/comparison.json) · [退出审计](raw/lazy-z3-scope-20261117/exit-audit.json)

---

# 每轮耗时归因收尾：Z3 push的内部化主导增长，短档已过停止门槛

2026-11-17执行brief-per-round-cost，指定segment-dedup@f3cf4715只加默认关闭诊断；同冻结isarch-round-cost、defer+死臂均开、T32/4090，STORE诊断关/开各30s/包装35s/scheduler1m。新增分账TDD1项、111区域（5忽略）/14去重义务、fmt/release通过。

780条目标回边的互斥分项/墙钟中位1.00000059，未归因总时间10.95%。增长份额：native push/pop/assert约65.27%，保存点整表克隆3.19%，guard构造0.30%，Frame克隆11.36%；第16–25轮独立窗口native仍53.03%。两侧最远25轮、轮内check0；不能由零check排除Z3成本。

perf因缺节点kernel对应工具包不可用，未改权限/安装软件；同项libprofiler约31秒CPU采样成功，不换分配器。循环调用栈内约73.2%样本经过Z3_solver_push→internalize_assertions→位向量内部化/位爆破，pop另约9.2%，基线也一致。叶符号未解析约8.5%，不猜测隐藏malloc/free。

已写仅缓冲的defer事务、延迟native scope的通用方案及必须保留的guard/rollback/查询/模型引用边界，**未实施**。数据达到增长>=50%停止判据，因此不追加LOAD或2分钟；结论只限本次STORE，不能转署LOAD。

两项任务都退出确认，无OOM/清理残留/本路在途；未提交/合并/push，未动模型/基础配置/其它任务。LOAD、64轮出口/下游、优化后收益和语义、广义分配/释放分账与RSS所有者仍未验证。

[结果章节](result.md#每轮耗时归因)、[成本及CPU汇总](raw/per-round-cost-20261117/comparison.json)、[循环栈Top](raw/per-round-cost-20261117/roundcost-20261117-store-on-30s-r1-loop-hotspots.txt)、[退出审计](raw/per-round-cost-20261117/exit-audit.json)。

---

# 死臂候选2分钟对照收尾：展开仍随轮号变慢，未到出口

2026-11-17执行brief-2min-pair，指定segment-dedup@516b4608仅加默认关闭日志，6文件未提交。新增只读快照1项、111区域（5忽略）/14去重义务、fmt/diff与release通过；同源码冻结isarch-deadarm2，守卫/死臂/查询策略未改。

四项T32/4090，程序120秒/包装130秒/scheduler180秒，不加smt-timeout：基线STORE/LOAD最远17/16轮，候选均52轮，完整64轮提交0。目标出口check和commit开始/结束均0；已结束目标仅timeout，未结束仍在execute，不能归为get_X/窄化拒绝或出口查询慢。

候选单轮中位从1–8轮约0.43秒升到41–48轮约3.8秒，轮内Z3 check均0。线性粗外推展开64轮STORE约179–186秒、LOAD约174–178秒，未实测、不含出口/下游，不能作为性能承诺。RSS峰8.018/8.059GiB，90–120秒斜率3228/3268MiB/min，不将收尾释放误读成负增长。

新增断言raw树线性3×轮号+7，旧断言按事件位置保持；本测点未展开定义或待提交外层守卫，旧离线+37口径未对齐，不能宣称复现。保存声明表项同步增长，不能由相关性断定具体瓶颈。

已记录普通区域后第一批查询及同task提交序列；64轮目标后样本0，P50/P90/P95/P99/MAX与提交耗时仍NA。四项全部退出确认，无OOM/清理残留/本路在途；不符合申请5–10分钟的前提，按简报不升级，未提交/合并/push，未动其他会话。上轮PMP语义门与完整DAG未验收的限制保留。

[结果章节](result.md#2-分钟对照)、[全数据](raw/deadarm-2min-20261117/comparison.json)、[退出审计](raw/deadarm-2min-20261117/exit-audit.json)。下方保留其它会话的PMP条目数诊断与历史状态。

---

# PMP 条目数0/2/4诊断收尾：PMP之外仍有阻塞

2026-11-17仅诊断，count=0/2/4；冻结witness-fast/defer关与deadarm/defer开，T32/4090。24项探索均先30s再120s，均未完整完成；未升5/10分钟。count=0的120s基线LOAD/STORE在pt_walk@157仍有36/26次根预算失败，PMP之外的页表阻塞已独立复现。count=2/4有PMP局部区域成功，不代表整clause完成。

可读部分DAG仅count=2 STORE基线30s（31正常+4模型异常），读回8s退出0。4份模型异常均为非法SATP.MODE的Error_internal_error。count=4 STORE30s留下无manifest碎片。四项resident尝试成对后态比较0，一项缺pmpaddr_n panic134，其余包装124；不称一致或不一致，不补写前态。

最大已返回SMT77.582s、采样RSS峰5.536GiB；日志超时行会重复，未完成路径总数不能闭合。每路径PMP调用分布、完整完成时间形状、64条目性能和全域语义均未验证。完整64条目目标仍开放。

全部29项退出已确认、scope OOM=0、无本路在途或待确认清理。只读使用冻结程序/IR，配置副本仅覆盖count；未改源码、模型或基础配置，未commit/merge/push，未干预其他任务。

详见[result.md的PMP条目数诊断章节](result.md)、[24项表格](raw/pmp-small-count-20261117/tables.md)、[参数核对](raw/pmp-small-count-20261117/pair-audit.json)、[退出审计](raw/pmp-small-count-20261117/exit-audit.json)。后续可另行处理页表长区域、必需查询回退、完整judge输入和调用关联诊断；本轮未实施。

<details>
<summary>上轮常量假断言死臂状态（历史，原文保留）</summary>

### 死臂候选2分钟对照已收尾

当前结论与证据见文件开头；此前进行中记录对应本轮准备阶段。

---

# 纯函数摘要原型：步骤 1–3 限定通过，真实 64 轮仅留方案

2026-11-17 执行 `brief-pure-summary-proto.md`。源码只在 `.worktree/isla-summary-reuse-20261117`，分支 `exp/pure-summary-20261117`，基线 `516b4608`；默认关闭、未提交／合并／push，不接入默认调用路径。

通用分析器在指定真实 IR／count=64／grain=10 下得到相同五项传递读集，19 个加载后函数无纯度拒绝；原始 20 个中的通用比较函数被加载器改写为原语。具体 false 断言已分类，真实循环终止性仍未证明。

2／3／4 轮合成循环的完整返回关系、正常域和三个寄存器读取守卫差异均 UNSAT；早返回、重叠优先级、默认返回与死臂同时覆盖。读集写入后重建，实例内部符号不串用，构造子／向量长度及枚举载荷验证通过。原型写入通知由调用者提供，尚未连接正式执行帧，不能用于生产跳过调用。

24 项定向（含 13 项新增）／真实 IR 1 项／区域 111 项（5 忽略）／去重与义务 14 项及 fmt／diff 检查通过。官方 Z3 5.4.0、64MiB 测试栈、独立数据盘 target。真实 64 轮、完整 DAG、性能和 PMP judge 未测；步骤 4 仅写方案，不运行。全部本轮进程已退出，无在途任务。

前轮常量假断言死臂、defer 与性能结果仍按原版本成立，详见 result.md 原章节；本轮不扩大其验收范围。

[完整结果与下一步](result.md#纯函数摘要原型) · [实施计划](raw/pure-summary-20261117/plan.md) · [逐函数分析](raw/pure-summary-20261117/analysis.json) · [验证](raw/pure-summary-20261117/verification.md)

</details>


## 整条 clause 运行已收尾（2026-11-17）

冻结lazy-scope程序，完整配置、T32/4090；STORE按7200s/7500s提交，226.083s触32GiB scope OOM；LOAD首档600s/900s，数据足够后取消，195.651s退出。各32次完整64轮目标提交，正常终态均0、无完整DAG。PMP后明确慢点为PMA的range_subset（core/range_util.sail:22）；已返回查询中位65.634/47.492s。get_X/split_misaligned必需查询拒绝仍在，pt_walk预算失败本窗口未重现。2项全退出/清理确认，无本路在途；不升档、不改源码/基础配置、不提交。下一步仍是PMA真实查询与内存增长及完整DAG，不能继承局部性能PASS。[完整结果](result.md#整条-clause-运行)。


## STORE 64GiB 原 4090 预检（2026-11-17，历史）

按 brief 停止在提交前：4090 物理内存 62.460 GiB，小于单任务 64 GiB，可用 47.439 GiB。未提交／未执行，无本轮在途；64 GiB 内存收敛、PMA 后续推进与完整 DAG 均未验证。须有充足物理内存的 4090，或先修订实验条件；不改默认、不提交 Git。[预检证据与后续选项](result.md#store-64gib-整条运行)。

## STORE 64GiB 本机运行已收尾（2026-11-17）

依最新节点变更在 `public-Super-Server` 实际执行一次，T32／程序7200s／外限7500s／64GiB；约125秒触线，scope 181.767s OOM，scheduler 188.841s确认退出137。32次PMP64完整提交，正常终态0、SailException9，无DAG；PMA两处已返回查询占T32时间容量33.35%，活动执行帧逻辑净增长2.173GiB，未能归属全部RSS。新增观测到pmaCheck／phys_access_check必需查询拒绝。两项前置启动失败未进入STORE；三请求全退出、无在途，临时任务资源覆盖已清除。未改源码／基础配置，不提交Git；完整clause、全部内存归因与judge仍未验收，跨节点不计算加速比。[本机报告与证据](result.md#store-64gib-整条运行本机)。


## 分段去重线开关迁移（2026-11-18收尾）

16项功能／诊断已改TOML＋CLI，无旧环境兼容；区域111通过5忽略／去重义务14／查询32／配置3／CLI2／release／fmt通过，默认样本逐字节相同。exec原7项缺IR失败仍在，继承过滤提交新增exec／path_cache各1通过。唯一scheduler本机T32／64GiB、逐路径30秒／墙钟310秒仍在探索，judge124、0行输出，未完成sample0／1及历史后态复验。已确认全部退出，无本路在途；工作目录整合完成，正式Git操作留Claude，不签整体合入PASS。[清点、证据与交接](result.md#分段去重线环境变量改配置)。


## 2026-11-18 延迟作用域语义签收

2026-11-18 延迟作用域语义签收未完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧仅一次T32本机96GiB；逐路径30s/包装310s/外限360s，实际311.451s返回124，仍在探索、2853条已保留路径，0份judge。scope峰5.340GiB、采样RSS峰5.307GiB、OOM0；未进入resident，不能证明大内存解决历史OOM。只读确认全部恢复solver同时保留，已描述按路径/有界批次判完释放方案，未实施。已退出无遗留，不改源码/基础配置，无Git写操作。 [结果](result.md#延迟作用域语义签收) · [内存分析](raw/lazy-judge-signoff-20261118/memory-analysis.md)。

## 2026-11-18 延迟作用域语义签收（第二次，15 分钟窗口）

两输入有限签收已完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧本机T32/96GiB仅一次；逐路径30s、包装900s、scheduler外限1000s。403.234s退出1，探索332.617s保存2810路径，恢复17.845s、judge25.547s；sample0未接纳，sample1接纳一次且guard_unique/post_unique为真，148前态/147后态寄存器、前后内存与返回逐字段同关闭侧及历史模型。scope峰68.816GiB、RSS采样峰68.586GiB、OOM0。有限两输入签收PASS；探索partial/394路径超时/3模型异常，全域等价与完整DAG未验证。本任务已退出无残留，不改源码/基础配置，无Git写操作，首次报告保留。 [完整结果](result.md#延迟作用域语义签收第二次15-分钟窗口)。


## 2026-11-18 无 SMT 生成 DAG

2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。正常候选不等于已认证路径；最终未发布缓存。第三种在defer内恢复BooleanProof，30s真实查询耗时更高，未测长档或完整PMA成本。[结果](result.md#无-smt-生成-dag) · [全数据](raw/no-smt-20261117/comparison.json) · [退出审计](raw/no-smt-20261117/exit-audit.json)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](result.md#无-smt-内存归因)。[对账数据](raw/nosmt-memory-20261118/summary.json)。


## 合并历史共享候选（2026-11-18，按OOM停止）

2026-11-18 合并历史共享候选按OOM停止：指定caa1b084独立树11文件／661行，4项新TDD及118区域／14去重义务／7转储／59配置／3 CLI通过，原7缺IR失败保持。100秒LOAD末次RSS11.082→7.852GiB、记录clone采样22.03%→未观察到；正常终态0、无完整DAG。关键PMP=2两输入judge恢复3683路径后触96GiB scope OOM，0行输出、语义未验收；8请求全退出无遗留，不提交／合并／push。后续推荐单独处理resident按路径／有界批次恢复判完释放，再复验。 [结果](result.md#合并历史共享)／[交付状态](raw/shared-merge-history-20261118/status.md)。


## 共享合并历史语义签收（2026-11-18）

2026-11-18 共享合并历史两输入有限语义签收PASS：冻结isarch-final，本机T32／190GiB、逐路径30s／包装900s／外限1000s，518.199s退出1；探索386.879s保存3935路径、judge59.763s。sample0未接纳、sample1唯一接纳，148前态／147后态寄存器、内存及返回逐字段同关闭侧和历史模型；scope峰111.471GiB／OOM0。探索partial／222路径超时，完整DAG与全域等价未验证；实际judge仅一次，前置127启动失败原证据保留，所有请求退出无遗留，不改源码／基础配置、不提交。 [报告](result.md#共享合并历史语义签收)。


## resident judge 分批恢复（2026-11-18）

2026-11-18 resident judge 分批恢复候选收尾：指定 caa1b084 独立树，默认批大小=T、flag/TOML；3新TDD、118区域／14去重义务／7转储／60配置／3 CLI、release/fmt通过，exec原76＋7缺IR失败保持。本机T32／96GiB，4260路径134批、8520次bind，solver峰32、scope峰7.355GiB（历史68.816）；接纳报告及全部Sample字段同历史。守卫记录编号不同导致历史整行字节FAIL，按最保守停止，不签整体严格验收、不投4090；1项实际模型执行已退出无残留，不提交／合并／push。 [结果与证据](result.md#resident-judge-分批恢复)。


## 欠账验证（isarch@fe2c9e08）

2026-11-18，当前fe2c9e08的PMP=2两输入与4090／62GiB以内judge均通过有限语义签收：本机3618路径、scope峰5.112GiB；4090 2847路径、scope峰4.706GiB，solver峰均32、OOM均0。sample0未接纳、sample1唯一接纳且前后状态／内存／返回同参照。两项均已退出；探索仍partial，完整DAG／全域未验收，不改源码或Git。共享controller继续服务另一会话任务。 [结果与证据](result.md#欠账验证isarchfe2c9e08)。


## 表达式化简与共享（评估收尾）

2026-11-18 表达式化简与共享评估完成：fe2c9e08／T32／4090，LOAD和STORE各120秒取得8份PMA慢查询，选5份离线；约572万展开节点已共享为3683–3696个DAG节点。三种通用化简均仅少65次树节点出现、DAG反增2，内部化计数完全相同；完整重放无稳定收益，按brief不实施生产开关、不做候选在线A/B或合并签收。6项实际请求全退出、OOM0；controller继续服务他路。源码未改，无Git写操作，完整DAG与未化简assumptions收益未验证。 [报告](result.md#表达式化简与共享) · [量化数据](raw/ast-simplify-20261118/summary.json)。


<!-- nosmt-mem-signoff-20261118 -->
2026-11-18 共享终态保存历史6ff879d5通过有限签收：本机T32／96GiB、程序900s／外限1000s，2911路径／91批／5822次bind全部完成；sample0=0、sample1唯一接纳，148前态／147后态寄存器、内存／终态／返回及按序守卫赋值均同fe2c9e08本机参照。scope峰4.763GiB、OOM0；现有非空记录缓存回归实际1项通过、DTO记录1→1。探索partial／376路径超时，不签完整DAG／全域；5请求（含2次启动127及一次0项筛选）全部退出，无遗留，不改源码／基础配置、无Git写操作。[报告](result.md#共享终态保存历史语义签收)。



## 配置统一迁移

2026-11-18，指定config-layout工作树实现及限定验证完成：config63、区域118/5忽略、去重义务14、共享历史4、限制31、CLI3、isarch配置应用9、样本8、缓存7、主入口27通过，两个release二进制与fmt通过；默认ITYPE两侧48945字节一致。真实scheduler及78份Sail配置受只改指定树约束，提供迁移补丁尚未应用，阻塞全仓切换；全exec短测未完成，不签全仓PASS。不提交／合并。[报告](result.md#配置统一迁移)。


## 平铺队列合并（2026-11-18收尾）

2026-11-18 平铺队列候选完成：fe2c9e08独立树＋未提交增量，新增开关位于execution_limits顶层（recursive默认，ordered_events=false默认）。区域127/5忽略、去重义务14、共享历史4、配置/CLI各1及fmt/release通过；4090六项T32/30s全部按窗口退出，OOM0，无本任务遗留。flat更早产出正常终态，但跳过有环区域且查询成本增加，不签算法提速／完整DAG／全域语义，不建议合并、不做judge。 [结果与证据](result.md#平铺队列合并angr-式)。


## 无 SMT 与内存修复并入新配置结构（2026-11-18）

指定任务分支已完成合并提交`fc7cc763`（父6ff879d5、isarch@ae8db4b3），四字段归`execution_limits.solver`，旧位置拒绝，CLI不变。限定回归通过；默认ITYPE两侧48,945字节一致；本机T32 LOAD30秒包装／50秒scheduler外限退出124，真实check0、72个异常候选全为uncertified。无manifest／完整DAG或新版本PMP=2签收；三项任务退出确认、无遗留。已跟踪内容干净，未push、未合入主线。 [报告](result.md#无-smt-与内存修复并入新配置结构) · [证据](raw/nosmt-merge-newconfig-20261118/checks.json)。

## 平铺合并第二轮（已收尾，未签收）

2026-11-18 平铺第二轮收尾：任务分支76235a36合入固定isarch@fc7cc763，新字段迁入path_merge，循环队列/前沿折叠及限定区域137/5忽略通过。12项T32/PMP64/30秒与120秒对照均124，回边拒绝0，但真实循环被flat_dead_arm拒绝，PMP64提交0；两事件模式PMP2 judge各900秒仍探索、0判定输出，未签语义。14请求已退出、OOM0，无在途；不合入isarch、不push。 [完整报告](result.md#平铺合并第二轮)。

## 构造子解包回退（2026-11-18收尾）

指定fc7cc763独立树完成调查、默认关闭候选与TDD。80份真实现场普通SMT均UNSAT；受测v1的LOAD/STORE五分钟正常终态978→594、986→863，整体收益未达；后续主要为String等值合并限制。最终v2修好符号重定义影响守卫的问题，18项及release/fmt/diff通过；v2性能、真实根出口签收、完整DAG/judge未验。15请求全退出，无本任务在途，不提交/合入/push。共享主控仍服务其它会话。[报告](result.md#构造子解包回退) · [版本与数据](raw/ctor-unpack-20261118/provenance.json)。


<!-- region-defaults-signoff-20261118 -->
2026-11-18 区域默认值两输入有限签收PASS：d9491ef9／本机T32／PMP2，新默认省略深度和步数预算，对照16/8192；程序900秒/外限1000秒、96GiB，两个defer候选关闭、不开no_smt。新/旧3025/1567路径均判完，sample0未接纳、sample1唯一接纳，148前态/147后态寄存器、内存/终态/返回及99个按序守卫赋值同owed参照；scope峰4.940/3.952GiB、OOM0。两侧最大区域12、预算回退0，未验证越过旧边界路径、完整DAG或全域；探索partial。4请求全退出（含2次启动127），无本任务残留；不改源码/现用配置/模型，无Git写操作。 [报告](result.md#区域默认值语义签收)。



<!-- baseline-regress-20261118 -->
2026-11-18 基线回归核对完成：4090/T32、逐路径120秒/包装130秒/外限150秒，fe2c9e08与fc7cc763的LOAD均32次PMP64提交、最远64；scope峰8.151/8.059GiB、OOM0。旧32与平铺递归0统一重算仍成立，但平铺的逐路径预算为30秒且使用候选构建；本轮未复现主线归零，不触发提交二分。两项124全退出、无遗留；完整DAG/STORE/全域未验，无源码或Git修改。 [报告](result.md#基线回归核对)。


## PMA 查询搜索成本拆解（2026-11-18，离线完成）

五份fe2c9e08真实导出／官方Z3 d6c9b4fbb：累积PMP条件、128位比较及枚举数据ITE共同形成慢搜索，非65条独立成本。通用数据ITE相等判断展开＋位掩码恒等式先证明再重放，43次有效差异证明UNSAT；组合五份check2.261–3.340秒，双代表同期6.768→2.063／4.587→2.259秒。五份原目标相同；同前缀互斥目标复用第二项0.115／4.536秒，方向相关，五份混用无稳定收益。只读离线，无源码／模型／基础配置改动，不跑isarch，无Git写操作；全部退出，线上T32／完整DAG／judge未验。

[完整报告](result.md#pma-查询搜索成本拆解) · [状态与复现](raw/pma-search-20261118/status.md)


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮（授权选项 B 前的历史阶段）：复用审计和共享核心方案已交付；仅合入固定上游为f0f916bf，未重构／补死臂。19去重、5历史、56配置及fmt通过，区域两次栈溢出、集成夹具编译失败；新性能／judge未执行，请求0。不合回isarch、不push。 [报告](result.md#平铺合并第三轮)。

<!-- unify-smt-nosmt-20261118 -->

## 有/无 Z3 逻辑统一（2026-11-18收尾）

指定6faf20b7（生产同fc7cc763）独立树完成105处扩展审计、20处D判定下沉；剩余候选帧所有权D一处及普遍结构剪枝范围保留，不签全量准则。区域122/5忽略、去重义务21、共享5、配置66、CLI5/主入口27及有限回归通过；默认48945字节一致，4090无SMT30秒真实check0且69/77候选全uncertified，SMT120秒PMP64提交32、最远64同基线。5执行全退出/OOM0，1本机取消未执行、3未入队，无在途；不合入/不提交。完整DAG/STORE/PMP2未验。[报告](result.md#有无-z3-逻辑统一) · [审计](raw/unify-20261118/audit-complete.md)。


<!-- fold-const-20261118 -->
## 条件恒值折叠（2026-11-18收尾）

fc7cc763指定候选完成统一Jump结构折叠，默认关闭，无新增no_smt/skip_*分叉。TDD、有限回归、release/fmt通过。16项T32全退出、OOM0；五分钟LOAD/STORE已定位解包叶子1679/1360→0/0，但正常候选速率分别下降81.3%/70.2%，保持默认false，按简报跳过judge。不提交/合入，完整DAG与全域语义未验；SMT折叠计数未采集，不能当0。[报告](result.md#条件恒值折叠) · [退出审计](raw/fold-const-20261118/exit-audit.json)。

### 进展指标重定

2026-11-18。PMP2/4/8/16、两种 SMT 模式和完整 PMP 队列对照共 30 个五分钟请求，全部到限 124、无排空或结束摘要，无 OOM 或遗留。原 PMP2 无 SMT 基线 1202.03 秒仍有 7527 项。终态／分钟退出性能门。折叠在 PMP64 降低积压、PMP2 无 SMT 增加积压；构造子 v2 未证明收敛优势。现有逐终态来源分解限平铺第二轮。 [报告](result.md#进展指标重定) [退出审计](raw/progress-metric-20261118/exit-audit.json)

## 区域测试并行隔离（2026-11-18 收尾）

在 `ef5e571b` 复现三次全局诊断计数串扰后，指定工作树内两项直接启用诊断的区域测试改用单用例子进程。八线程连续五轮和单线程一轮均通过 124 项（各 5 忽略），去重 22、共享历史 5、配置 55、诊断 6 项及 fmt 通过。由 Claude 接手提交和合并。[报告](result.md#区域测试并行隔离)。


<!-- flat-merge3-option-b-current -->
平铺与递归统一版在 `exp/flat-merge-20261118@b0e89796` 完成本轮验收，可由用户合入。串行与 8 线程区域测试各 161 项通过，ITYPE 双组织者与旧档逐字节一致，PMP=2 两份 judge 均通过有限签收。受测上游为 `94250843`，与验收结束时的 `80e794c8` 试算合并无冲突。 [并入最新 isarch](result.md#flat-merge3-isarch-sync)。
<!-- /flat-merge3-option-b-current -->

## 臂内执行错误叶子（2026-11-18 收尾）

候选默认关闭，WIP `847ed6a1` 已在指定分支合并 `isarch@ef5e571b` 至 `07aa32fa`，合并后限定回归和 release 通过。合并前五分钟 STORE 正常终态 281.21→212.31/分钟，性能门未过，未调度 PMP=2 judge。24 个请求退出确认，候选未并回主线。 [结果与证据](result.md#臂内执行错误叶子)。

## Sail 模型符号写法还原（限定验收收尾）

独立分支 `2edce019` 已完成限定验收，尚未合入。六处 P1 和显式 SEW P2 已还原，`assert_nfields` 因四条段访存的负长度 panic 保留。最终 IR 的五个目标共 9 组样本逐字段一致，3 项原生单测及严格 VVTYPE 绑定通过。LOAD/STORE 自由符号短窗仍退化，无 SMT 早退。107 个执行已确认退出，另 3 个在启动前取消。[结果](result.md#sail-模型符号写法还原)

## 异常抛出和 match 失败过滤

`perf/filtered-exception-isarch-20261118@5b3620c3` 基于 `isarch@41321334`，只含两类过滤增量。区域串行与八线程各 159 项通过，默认 ITYPE 逐字节一致，PMP=2 两输入签收通过。分支可由用户合入。第二轮 `translateAddr` pc 13 的无 SMT 枚举错误另待处理。 [报告](result.md#基于最新-isarch-的可合入分支)


## Sail 内层合并端到端

测试分支 `80e794c8` 已并入 `94250843`，可合入 isarch。B64、B129 各 17 通过、10 XFAIL，旧 282 项结果逐项一致，Rust 172 通过。外层按兼容性分组仍待实现。 [报告](result.md#并入最新-isarch-与-xfail)

## 汇合点按兼容性分组合并（2026-11-19）

Isla `fe38bdc8` 完成汇合点跨臂分组。递归和平铺的 S1–S6 路径数均为 2、1、3、2、2、2，54 项 Sail property 通过。串行区域测试 162 项通过、5 项忽略，PMP=2 LOAD／STORE judge 均通过有限签收。 候选已提交到独立分支。 [报告](result.md#汇合点按兼容性分组合并)。

## 求解器超时与 live 常驻判定（2026-11-19）

Isla `2731b181` 已合并 `fe38bdc8` 并修复路径缓存夹具的编译错误。串行区域、54 项 Sail property 和三轮 PMP=2 live judge 均通过限定验收。终值超时仍记录为普通错误。Isla 与 scheduler `85b8c7f3` 待合入。 [结果](result.md#2026-11-19-同步汇合点分组合并)


## 有限域枚举同步（2026-11-19）

候选 `6cdce385` 已同步 `isarch@2731b181`，取消隐式候选数量上限，配置拒绝旧字段。65 候选零实际 SMT 查询，串行区域及还原 IR 的无 SMT LOAD／STORE 30 秒冒烟通过。候选待合入。 [报告](result.md#2026-11-19-同步-isarch-并取消有限域上限)


## 2026-11-19 LOAD DAG 候选接入

Isla `perf/load-dag-20261119` 完成本机收尾，三个开关默认关闭。裁剪 `e61362f6` 守卫 99/95 归一化等价，建议合入。错误叶子 `17d6e2a4`、具体值合并 `3cfd1551` 通过限定 PMP=2 judge，保留独立候选。PMP=64 的两分钟具体值对照正常终态均为 28。 [报告](result.md#三个候选收尾)

## 三个候选并入（2026-11-19）

独立分支 `perf/candidates-20261119@b0a01fe0` 已提交恒值分支剪枝，缺省关闭。串行区域、配置、54 项 Sail property 和 4090 PMP=2 两输入有限 judge 通过。臂内错误叶子的旧清理方式会破坏当前逻辑臂事件归属，按停止条件暂停第二项，具体值合并顺延。 [报告](result.md#三个候选并入)

## translateAddr 调查（2026-11-19）

原 IR 的历史拒绝见 `translateAddr` 调查，当前验证见本文件开头。 [早期调查](result.md#translateaddr-调查) · [调用效应与位宽](result.md#调用效应与零扩展位宽)


<!-- nosmt-long2-20261119 -->
## 无 SMT 合入后串行长跑（2026-11-19）

Isla `4bb6a77b` release，本机 T32、原 IR、全符号、无 SMT。LOAD／STORE 均到限退出（7207.04／7213.02 秒），未生成 DAG，保留 363／361 个未认证正常终态。两项实际 SMT 查询均为零，进程均已退出。 [报告](result.md#无-smt-长跑合入后)

## 按需求解重测（2026-11-19，收尾）

候选 `exp/on-demand-retest-20261119@9971520e` 基于 `adfd96bc`，两种模式各通过 269 项区域串行库测试。逐路径 450 秒的 PMP=2 judge 两输入结果一致，按需延长整进程窗口后完成。10 分钟 LOAD 峰值 RSS 10.38→11.13 GiB，根成功 299→281。建议继续使用缺省增量模式，按需保留在实验分支。 [报告](result.md#最新-isarch-的按需求解重测)

## Sail 符号写法还原复验（2026-11-19）

Isla `dc9e5396` 的 8 次本机 T32 全符号探针收尾。还原版已越过旧 LOAD／STORE 缺具体值的位置，峰值 RSS 降 38%–60%，翻译仍未结束。两份 IR 各通过 9 份样本检查。旧 PMP=2 配方与 Sail 类型冲突，合法 16 条／2 条可用的定向 judge 与历史语义一致，全符号合法配置到限。建议合入 Sail `2edce019`，由用户决定。 [报告](result.md#sail-符号写法还原分支复验)


## 区域分组保留寄存器读事件（2026-11-19）

Isla `fix/region-read-event-20261119@24ab6001` 完成修复。递归和平铺的四组读取与普通分叉一致，严格模式保留重复读取。有 SMT 和无 SMT 的回归通过，串行区域 230 项通过、19 项忽略，相对基线无新增失败。本机 PMP=2 LOAD 两输入有限签收通过，4,859 条路径全部完成判定。两轮均已退出。 [报告](result.md#区域分组保留寄存器读事件)


## 第二批路径合并缺省开启（2026-11-19）

Isla `perf/defaults-batch2-20261119@17fb3953` 启用恒值分支裁剪、调用效应延后、精确有限域及经证明的局部 Poison 消除。串行区域 269 项和 `nested_merge_` 54 项通过，场景与基线逐项一致。PMP=2 两输入有限签收通过。原 IR 的本机 T32 两档探针记录到 `translateAddr@13` 结束 52／57 次，完整 LOAD DAG 待验。 [报告](result.md#第二批路径合并缺省开启2026-11-19)

## 地址翻译逐实例统计（2026-11-19）

原 IR、本机 T32、无 SMT 的 120／300 秒探针到限收尾。五分钟 50 次 `pmpCheck@76` 各交付一帧，16 次 `translateAddr@102` 仍在途。优先处理同一指令内的重试、不同位宽合并和 `pt_walk` 返回载荷的初始化状态。诊断留在独立分支 `abfc6bdf`，完整 LOAD DAG 待验。 [统计](translate-stats.md)

## PMP 检查区域开销（2026-11-19）

`perf/pmpcheck-cost-20261119@508ee68e` 已完成本机对照。寄存器读守卫复用与共享寄存器表使两个 PMP64 形状的线程 CPU 中位数下降约 36%／59%。区域及有限域、嵌套 property、场景对照和 PMP=2 两输入签收均通过。候选留在独立分支，全符号 LOAD 完整 DAG 待验。 [分账](pmpcheck-cost.md) · [结果](result.md#pmp-检查区域开销分账与优化)

## PMP 检查开销第二轮（2026-11-19）

`perf/pmpcheck-cost2-20261119@8f275f81` 已在独立分支交付三个通用优化。相邻只计时窗口的 42,705 步组线程 CPU 中位数为 11.05 → 8.38 秒。全量场景无新增失败，PMP=2 两输入签收与既有结果一致。完整全符号 LOAD DAG 待验。 [结果](result.md#pmp-检查开销第二轮)


## 切片端点的有限域组合枚举（2026-11-19）

Isla `perf/slice-endpoints-20261119@a0f5d447` 已交付。E4 与 G1–G3 在 B64／B129 均合为 1 条，PMP=2 两输入签收通过。原 IR 无 SMT 两档的 `pt_walk` 第 88 行枚举终止为 0，下一处为 `read_mem` 的请求长度，完整翻译仍待验。 [报告](result.md#切片端点的有限域组合枚举)
## 探索限制最终核查

独立分支修复 5 组默认遗漏，Isla 提交 `c652949e`。指定配置、区域串行和嵌套 property 通过。 [报告](result.md#2026-11-19-探索限制最终核查)


## 访存请求长度的有限域枚举（2026-11-19）

Isla `perf/read-size-20261119@3a0837a7` 已交付。读长度接受安全的穷尽上界，切片计算补齐位向量左移。区域、有限域、B64／B129 property、全量场景和 PMP=2 两输入签收通过。原 IR 本机 T32 的 STORE 120 秒、LOAD 120／300 秒均观察到零枚举终止、零执行错误叶，各窗口均到限。完整 DAG 待验，下一处采样热点为 `pt_walk@61` 的到达片段汇合。 [结果](result.md#访存请求长度的有限域枚举)

## 可回滚的直接内存写与逐事件守卫

`perf/memory-writes-20261119@b294ea0e` 完成实现。C6、C7、C11、H2 合为一条，A12、A20、B11、C8–C10、D8 通过。全量场景零新增失败。本机 PMP=2 复跑判完 2,174 条路径，两份输入接纳 0／1，唯一守卫和后态与参照一致。候选待集成。 [结果](result.md#可回滚的直接内存写与逐事件守卫)


## Z3 直接链接与全量测试清理（2026-11-19）

Isla `fix/z3-link-tests-20261119@49c1c05e` 基于 `92945c96`，构建时核验并直接链接官方 Z3 5.4。Rust 工作区 1,645 项通过、0 失败、20 项原有忽略。区域与有限域串行 261 项、嵌套 property 54 项通过，420 格场景判定与基线一致。PMP=2 本机 T32 逐路径 600 秒，分阶段判完 2,174 条路径。样例接纳 0／1，守卫与后态唯一并和既有签收一致。 [报告](result.md#z3-直接链接与全量测试清理)

## 缺失样例前态寄存器（2026-11-22）

候选工作树 `.worktree/isla-sample-missing-pre-20261122` 删除普通 judge、带 judge 输出检查和快档分类的完整前态键集预检；样例缺失字段按无约束处理，由完整 SMT 模型补入见证。31 项样本相关测试和 release 构建通过。long11 B-retry 的单个输入确实缺少 `mip`，但回放在缓存读回／校验后被实际 32 GiB RSS 限额终止，`report.json` 缺失、judge 行为 0；尚不能确认该样本不再被拒绝。此前 daemon 未执行的记录仅为历史状态。 [报告](result-mip-fix.md)
