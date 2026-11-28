# S1 固定根诊断

## 结论

- 固定 SD 根在 600 秒内做了 **8 次 PMP 扫描、512 次回边、504 次 PMP 逐轮折叠**。其中两次来自写值，五次来自 PTE 读，一次来自翻译中的 1 字节检查。每个 PMP 调用的出口均从 2 个输入前沿收敛到 1 个。三个 `write_width` 重试都在首个写侧 PMP 返回之后，观察到的调用链不符合 `64 × 写段数 × 写宽候选数` 的展开模型。 [逐调用与出口记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/samples.json)
- `$27` 是 Sail 的循环索引 `i`。根入口已赋值 0。约 380.31 秒，两条到达 `End` 的前沿都带具体值 0，出口折叠删除了该槽。下一次折叠遇到上一结果缺槽、另一前沿为 `Guarded(0,1)`，随即产生 `IncompatibleState`。该形状源于合并时的槽删除，两条前沿均到达函数出口。 [运行时槽位](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L22552) · [删除和冲突](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49049)
- 600 秒档的 **518.98 秒** 归入求解准备，占根内墙钟约 **86.4%**。Z3 可满足性检查为 0 次。PMP 推进之后，根的解释器最后到达 `clint_store@454`，从 440 秒到 600 秒没有新增折叠或具体化重试。最近记录的合并位置是 `clint_store@18 / finish_arrivals`，与历史 1,800 秒 SD、SW、SH 三根的末段位置一致。 [长档独占分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54632) · [长档末次采样](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54631)

## 固定入口与采样口径

以 `71ffd582` 为基点，仅在本地 `probe/s1-diag-20261128` 上增加探针，提交 `6c22cafe`。沿用历史 B 的冻结 IR、TOML、编码检查点和求解器配置。入口过滤保留原 `TaskId` 分配，执行阶段只提交 task 273（SD，编码 0），沿真实执行前缀取第一个非嵌套的 `vmem_write_addr@106`。两次复跑入口均与历史调用链 `execute@881 → vmem_write@22 → vmem_write_addr@106` 对齐。根时钟从准入后的臂执行入口开始。 [入口筛选](../../.worktree/isla-s1-effect-defer-20261128/src/isarch/exec.rs#L3132) · [根内计时入口](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_merge.rs#L897) · [历史入口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L77738) · [输入与二进制哈希](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/provenance.sha256)

初次预约 64 核时，本机调度器已被另一场 7,200 秒测量占用，其余节点的单节点容量不足。撤回了未派发请求，按单根及默认关闭的臂并行预约 16 核，isarch 仍为 `-T 64`。调度器选择 `public-4090server`，通过已有通用任务接口暂存运行文件。构建、留存结果和取回文件均在本机 `/data1`，所有任务沿用指定的 `TMPDIR`，远端加载随任务冻结的同版运行库。 [撤回凭据](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120/scheduler/results.jsonl) · [120 秒任务定义](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/task.json)

首轮进场用 514.36 秒，540 秒整场限时仅留下 24.65 秒的根内数据。复跑增加前缀上限，根内按原定 120 秒截止。该档实际到根 391.94 秒，退出交付前停止，调度器确认程序退出码 124。进场前针对 `@106` 的一次可满足性检查在首轮耗时 248.91 秒，在完整 120 秒档约 101.90 秒，此项属于前缀成本。 [首轮查询](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120/raw.log#L23829) · [首轮截短](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120/raw.log#L27427) · [120 秒前缀](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L22545) · [调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/scheduler/results.jsonl)

600 秒档因前档尚未触发 `$27` 拒绝而启用，实际在 344.71 秒到根，根内 600.48 秒完成超时清理。调度器确认退出码 124、一条未完成路径，任务未到根出口交付。120 秒与 600 秒档各有 12 和 60 条逐 10 秒采样。 [长档进场](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L22469) · [长档终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54633) · [长档调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/scheduler/results.jsonl)

逐 10 秒表保存累计值、增量、当前函数和 PC、臂编号与调用编号。线程栈顶计为正在执行的臂，同线程祖先臂在等待下层。保留前沿是最近合并采样的计数，含待处理和已到达前沿，不能与执行中的臂数相加。折叠与回边分别按成功收拢和真实后跳计数。Z3 检查项只统计 `CheckSat` 和 `CheckSatAssuming`，模型求值另计。 [120 秒逐窗表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/windows.tsv) · [完整快照](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/samples.json) · [采样实现](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/s1_diag.rs#L209) · [600 秒逐窗表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/windows.tsv) · [600 秒完整快照](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/samples.json)

## PMP 与写段

Sail 的 `split_misaligned` 计算段数 `n` 和段宽 `bytes`。写循环每轮先翻译，再调用 `mem_write_ea`、`mem_write_value`。PMP 扫描上限为 64，命中或部分命中可提前返回，同一次调用的继续前沿扫描到末尾。该调用自己的早退返回值逐轮折叠，随后与末尾返回汇在该调用的出口。地址翻译中的 PTE 访存另起 `pmpCheck` 调用。 [段数和段宽](../../sail-riscv/model/sys/vmem_utils.sail#L82) · [写循环](../../sail-riscv/model/sys/vmem_utils.sail#L234) · [PMP 入口](../../sail-riscv/model/sys/mem.sail#L178) · [PMP 循环](../../sail-riscv/model/pmp/pmp_control.sail#L118) · [逐轮收拢](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_merge.rs#L2284) · [局部出口合并](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L381)

120 秒档第一次 `vmem_write_addr@213` 调用的偏移为 0，`bytes` 和 `n` 仍是符号值。写侧 PMP 调用 11553 使用同一个段宽符号，在根内 10.45 秒以 2→1 汇合。约 49.93、54.24、56.72 秒的 `write_width` 记录是写原语边界上的 64、32、16 位负载长度候选，共用同一个候选符号。约 60.42 秒，`vmem_write_addr@94` 的翻译入口已经持有 `Guarded(0,1)` 的偏移。之后的 PMP 调用 13592 和 15373 属于 PTE 读，宽度均为 8 字节。 [首段及 PMP 调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L23007) · [写侧汇合](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L25891) · [写入重试](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L26636) · [下一次翻译](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L26835) · [位长度边界](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/primop/sym_bits.rs#L13) · [重试分类](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/symbolic_length.rs#L185)

600 秒档完整重复了首段顺序。第二次写值在 386.15 秒到达 `@213`，偏移还是 `Guarded(0,1)`，PMP 段宽与首写使用同一个符号。它在 426.78 秒完成 2→1 汇合。期间 6 次翻译侧 PMP 分别是五次 `read_pte` 的 8 字节读和一次 `translateDataAddr@35` 的 1 字节检查。八次完成的扫描各执行 64 次 `@80` 分叉、64 次回边、63 次逐轮收拢。PMP 只在单次调用内汇合，写循环在 380.38 秒拒绝折叠后仍保有两个已到达的出口前沿及一个继续前沿。 [第一次写侧 PMP](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L22484) · [1 字节检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L45272) · [Sail 的 1 字节检查](../../sail-riscv/model/sys/vmem_utils.sail#L133) · [第二次写值](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49066) · [第二次写侧汇合](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L52497) · [写循环前沿](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49055)

## 槽位来源

运行时符号表将 `zz427` 解码为 `$27`。装载后的 IR 在 PC 62 声明 `I64`，PC 63 从 `first` 赋值，PC 73 读作本轮 `offset`，PC 285 在 `offset != last` 分支赋成 `offset + step`。`offset == last` 只置 `finished`，翻译错误则直接走函数返回。汇合实现对已到达 `End`、至少一侧为具体 `I64` 的类似局部槽可移除已有绑定。 [运行时 IR 声明](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120/raw.log#L23899) · [运行时 IR 更新](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120/raw.log#L24122) · [Sail 声明与使用](../../sail-riscv/model/sys/vmem_utils.sail#L228) · [Sail 更新](../../sail-riscv/model/sys/vmem_utils.sail#L272) · [End 槽位处理](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L878)

600 秒档在 380.312 秒捕获了第一次槽删除。臂 1 与臂 312 的 PC 均为 298（`End`），两侧的 `i` 仍为 0。装载后的 IR 中，`@106` 的翻译错误分支通过 PC 118 直接到达 PC 298。臂 1 是该分支，另一到达臂 312 也带着本轮入口的具体索引。在 380.384 秒的后续折叠中，左臂 2466 已没有该绑定，右臂 316 保留更新前后的 `Guarded(0,1)`，两侧仍在 `End`。合并前的基帧槽存在，通用区域局部槽删除条件 `drop_eligible` 为假，具体整数的 `End` 专用删除规则此前已生效。这里的 `Missing` 表示映射中没有绑定，`Uninit` 表示声明存在但尚无初值。此例的缺槽侧已经执行过初始赋值，前沿抵达 `End` 后只读取返回值。此次记录也没有证明缺槽侧守卫不可满足。 [删除](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49049) · [冲突](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L49050) · [首次写后受守卫偏移](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L26282) · [局部折叠回滚](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L324) · [翻译出错直接返回](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L22671) · [两种槽状态](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/stats/merge_diagnostics.rs#L408) · [End 读取](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor.rs#L3675)

## 时间分账

两个完整窗口均在根的臂执行阶段停表。600 秒档共 505 次逐轮收拢，其中 504 次在 `pmpCheck@80`。出口折叠尝试 506 次，505 次成功，1 次因 `$27` 发生 `IncompatibleState`，对应根内 380.384 秒。两档都触发 3 次 `write_width`、1 次 `scalar`。根内模型求值亦为 0。 [120 秒终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L33043) · [600 秒终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54633) · [原生调用计数入口](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/z3_timeout.rs#L464)

| 计数项 | 120 秒档次数 | 120 秒档累计秒 | 600 秒档次数 | 600 秒档累计秒 |
| --- | ---: | ---: | ---: | ---: |
| 分支可行性入口 | 8,596 | 6.882 | 24,114 | 40.295 |
| 逐轮前缀折叠 | 184 | 20.719 | 505 | 76.145 |
| 循环出口折叠尝试 | 183 | 20.540 | 506 | 74.592 |
| 到达片段汇合 | 4,102 | 12.124 | 11,550 | 69.869 |
| 符号长度重试入口 | 5 | 0.008 | 5 | 0.007 |
| Z3 可满足性检查 | 0 | 0.000 | 0 | 0.000 |

阶段函数计时含子调用，分支可行性入口包含延后查询的判定，逐轮折叠包含部分出口折叠与化简。按路径的互斥分账如下。 [延后分支查询](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/dedup.rs#L39) · [分账类别](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/stats/path_account.rs#L19) · [折叠计时位置](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_merge.rs#L2284) · [具体化计时位置](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/symbolic_length.rs#L113)

| 独占墙钟类别 | 120 秒档 | 600 秒档 |
| --- | ---: | ---: |
| 求解准备 | 95.956 | 518.977 |
| 解释器 | 16.390 | 52.698 |
| 合并 | 4.003 | 14.994 |
| 帧与保存点 | 3.361 | 12.179 |
| 诊断日志 | 0.371 | 1.280 |
| 事件 | 0.101 | 0.350 |
| 原生检查及模型求值 | 0.000 | 0.000 |

600 秒档第一段的 61.152 秒区间执行 16,859 次 Z3 表达式化简，累计 46.329 秒。下一轮翻译所在的 324.727 秒区间执行 44,259 次化简，累计 274.057 秒。两个区间共记录 61,118 次、320.386 秒化简。此处调用 `Z3_simplify`，归入求解准备。 [120 秒独占分账起点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L22551) · [120 秒终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/raw.log#L33042) · [600 秒起点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L22163) · [600 秒终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54632) · [600 秒回边成本](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/round-costs.tsv) · [化简入口](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt.rs#L1462)

从 440 到 600 秒，连续 17 个十秒样本均记录一个执行栈顶，最后的指令是 CLINT 的 `@454`，对应 Sail 的 `mip[MSI] = [data[0]]`。最近记录的合并阶段为 `clint_store@18 / finish_arrivals`，保留 7 个前沿，完成计时器没有继续增加。`merge_inflight` 的 15 秒采样报告 369,608 步并保持不变。根内约 376.63 秒的路径里程碑到终点共 223.85 秒，独占求解准备增加 204.68 秒。扣除里程碑到 440 秒之间的全部墙钟后，最后约 160 秒内仍至少有 141 秒归入求解准备。现有探针没有细分这段准备时间内各子调用。 [440 秒采样](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L52795) · [600 秒采样](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54631) · [路径里程碑](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L48781) · [步数停滞](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/raw.log#L54618) · [CLINT 指令来源](../../sail-riscv/model/sys/platform.sail#L147)

历史 B 的三条根均无已交付出口。每条最后一串采样都报告 694,973 步、8 个保留前沿，最近阶段均为 `clint_store@18` 的 `finish_arrivals`。该 PC 对应 CLINT 的 MSIP 地址判断。采样位置最后一次更新时间与步数一同停滞，限定了停留阶段，无法单凭历史快照分辨汇合准备、分组试探和结果构造各自耗时。 [Sail 对照](../../sail-riscv/model/sys/platform.sail#L144) · [汇合入口](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L381)

| 历史编码 | 根编号 | 连续同位置样本 | 可见停留秒 | 首末行 |
| --- | ---: | ---: | ---: | --- |
| SD / 273 | 33815 | 34 | 495.27 | [222423](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L222423) · [236399](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L236399) |
| SW / 274 | 42124 | 27 | 390.20 | [231331](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L231331) · [236401](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L236401) |
| SH / 275 | 37975 | 29 | 420.22 | [229993](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L229993) · [236400](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/raw.log#L236400) |

## 复核

release 构建包含 `smt-thread-interrupt`，`cargo fmt --check` 和汇总器单元测试通过。两档取回完整原始日志、逐窗表和退出凭据。探针提交留在本地诊断分支，生产分支和子模块未改动。 [构建记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/build-detailed.log) · [120 秒退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/120-full/exit.json) · [600 秒退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-diag/600/exit.json)
