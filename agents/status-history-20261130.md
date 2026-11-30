# STATUS 归档：T1（2026-11-30 整理前全文）

本文件保存 2026-11-30 整理 STATUS.md 时移出的 T1 原文，含 11-29 当天完成的各项措施与当时的状态，供追溯。现行状态见 [STATUS.md](../STATUS.md)。

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。**现状**：isarch `75fdeb2e`，两项均未生成完整 DAG。最近一次 2 小时长跑在 `f41ed31b`：首次走到整组出口，卡在出口认证与可行性检查（见主题 C）。11-29 整理前的全文与已完成措施见[归档](status-history-20261129.md)，验证记录见 [RESULTS](../docs/RESULTS.md)。

### 主题 A：分段访存循环（`vmem_write_addr`／`vmem_read_addr`）跑不完

- **问题**：非对齐访存按 n∈{1,2,4,8} 段逐段译址、PMP、读写；后续段、后续片越跑越慢，SD 四片的整组出口 `@298`、LOAD 的 `@277` 至今未观测到。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5；四片在整组出口汇合并提交。
- **已达成**（11-28～29，详见归档）：入口按控制量拆片、段数定域、选边；首段译址四片共享一次（`f8838649`）；跨片断言略过（`4fc6865b`）；同片后续段单次化简 ≤ 1.34 倍（`734a5699`、`465f3313`）；段宽在拆片时具体化（`a491b13c`）。
- **当前差距**：联合投影按候选依赖剪枝、无替换不重建已合入（`f41ed31b`，定义重建每窗约 1,100 万根→849 根，后续段每窗快 31–71 秒），后续段译址仍为首段 SD 1.62／1.99 倍、LOAD 1.99／2.20 倍。[结果](path_merge_calibration_20261128/result-coi-prune11.md)

| 措施 | 状态 |
| --- | --- |
| 后续段译址剩余增长（`n=4` 第四段为首段 3.2 倍：每段新增约 275 条全新断言根，证明与 PMP 上界查找扫描全部历史断言） | `seg-scope20` 实施方案一：**PMP 上界索引生效**——第四段 PMP 普通断言访问 2,375 万→3.88 万（约 1/610），已合入 isarch `75fdeb2e`（矩阵 1,293 PASS、12 TODO，I8 外限 3 格重跑通过）；**局部反证无效**（每窗只结清 35 次、60 次幸存、13,214 次目标无法构图，完整查询访问量不变），与 L18 暂不合入。第四段仍为首段 2.93／2.90 倍。**进行中** `seg-scope20b`：诊断联合投影为何必须回全前缀、方案二是否可行；`native-share15` 原生投影共享完成：第四段整窗 SD 96.1→79.5、LOAD 95.7→75.3 秒，重算降到 55%，第四段仍为首段 2.82／2.76 倍；已合入 isarch `79d97c83`（矩阵 1,281 PASS＋15 格 Sail 编译外限重跑通过、12 TODO；库单测 1,646 项）。[结果](path_merge_calibration_20261128/result-seg-scope20.md) · [设计](path_merge_calibration_20261128/result-seg-scope-astra19.md) |
| 整组出口复验（`join-check10`，`a491b13c`，SD 1800 秒、LOAD 1200 秒） | **完成，未到整组出口**，无错误。`n=1/2/4` 单片出口 SD 48／143／634 秒、LOAD 47／130／690 秒；到限时 SD 写完 `n=8` 前 5 段，LOAD 读完前 3 段。同片后续段译址仍逐段增长（SD `n=8`：115→164→382→241 秒，首段 28 秒）；另有几处单次 PMP 长窗口 57–130 秒（同类一般 5–13 秒）。[报告](path_merge_calibration_20261128/result-join-check10.md) |
| 下一步 | 按外推两项可能在 2 小时内走到出口，已直接发起主题 C 的正式 2 小时（`join-2h13`），已改用含 coi-prune11 的 `f41ed31b` 重跑。`n=8` 一片串行走 8 段，若后续段比值降不下去，片间并行（下行）优先级上调 |
| 片间并行（四片交给多 worker，估约 2.6 倍） | **暂缓**：需先扩展区域事务的多前沿交付协议；等单片耗时稳定再定。[方案](path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错，需要能力回归兜底；结果确定的场景要把形状和数量写死，偏差即缺陷。[方案](path_merge_calibration_20261128/plan.md) · [循环能力 R1–R15](path_merge_calibration_20261128/loop-capability/capability.md)
- **现状**：矩阵 1,296 格为 1,284 PASS、12 TODO，无 XFAIL（`30ef4849`）。L7 与 C17、I1、I2、I5、I6、L6 的判据均已写死为精确期望，实测一次全部一致。

| 措施 | 状态 |
| --- | --- |
| 回归判据全面写死（不只形状）：划分、逐输入结果、续接只推演一次、分组粒度、循环结构、拒绝位置 | `pin-shape13` 与四组全部完成，已集成到分支 `perf/pin-integrate-20261129`（已整理为 3 个提交：运行器 `88822d27`、L16／L17 出口失活槽修复 `25b6b5c3`、A–L 组期望 `b5f437cf`）。A／B／C／D 组首跑全过（若干格 30 秒外限复跑通过）；位宽消费者（E3、E4、E6、F2、G2）原期望"按位宽各执行一次"是我的分析失误，实现按带守卫宽度只执行一次更好，已改期望。H5 已修（`h5-split20`：控制量来自调用返回值字段、解构、寄存器读及其算术时也在循环入口按值拆片；H5 8 格转 PASS，向量 RIVVTYPE／MVVMATYPE／VAESDM 循环入口出现具体值、符号判定 0；冻结 SD／LOAD 拆片不变）。**进行中** `pin-merge24`：集成分支＋H5＋H7 rebase 到 isarch `75fdeb2e`、补齐 I7 等新场景期望、全矩阵，交付后由 haiku 按[改正说明](path_merge_calibration_20261128/brief-order-fix25.md)把寄存器读写次序判据改为缺省多重集合（配置缺省 `ordered_events=false` 已确认，`execution_limits.rs:172`；仅 C17 比时序；C14 补回 S 写），Astra 复核后快进合入。[H5 结果](path_merge_calibration_20261128/result-h5-split20.md)[逐场景分析](path_merge_calibration_20261128/metrics-per-scenario.md) · [A](path_merge_calibration_20261128/result-pin-a16.md) · [BC](path_merge_calibration_20261128/result-pin-bc16.md) · [DG](path_merge_calibration_20261128/result-pin-dg16.md) · [HIL](path_merge_calibration_20261128/result-pin-hil16.md) · [H5 简报](path_merge_calibration_20261128/brief-h5-split20.md) |
| 计划编号清出代码（用户 11-29：A1、L15、R7 等计划叙述编号与任务名不进代码、文件名、测试名、提交说明，已写入 GIT.md） | 待做：`pin-merge24` 与次序判据改正合入后，派 `label-cleanup26` 统一把回归场景按功能命名与分组、清理 Rust／Python 测试名与注释中的编号（附旧编号对照表）。在跑任务已通知新提交照此执行。[简报](path_merge_calibration_20261128/brief-label-cleanup26.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 待做：与在跑的 `pin-shape13`（L16／L17 出口汇合修复）、`merge-recheck17` 改同一批执行器文件，等它们合入后再做 |
| PM 合并完备化（11-26 不合入；按"能合并就合并"重判） | 40 个旧提交盘点：4 已有、10 被接管、24 仍有新能力、2 冲突。首批 7 项移植已合入 isarch `bf1a85fa`（只读 let 共享、读足迹守卫简化、有限域取值交集认证、事务守卫共享等；矩阵逐格一致，冻结 SD／LOAD 峰值 RSS 降约 35%）。**进行中** `merge-recheck17b`：移植其余 15 项（I3 顶层续行、闭合前沿重分组、逐成员限额、不透明回调等）。[复核](path_merge_calibration_20261128/result-merge-recheck17.md) |

### 主题 C：最终验收与其余 clause

| 措施 | 状态 |
| --- | --- |
| STORE、LOAD 各 2 小时（`d995a40c`）找到的两个循环外卡点 | 已修：`Ok` 分支区外查询 5,071 秒（`811d3cff`）、CLINT 取位证位宽 974 秒（`a491b13c`）；长跑中是否归零待下一场实测。[长跑](path_merge_calibration_20261128/result-c-2h-now.md) |
| 正式 2 小时（`f41ed31b`，SD／LOAD 各 7200 秒） | **完成，首次走到整组出口，未完成提交**：四片 `n=1/2/4/8` 全部在出口汇合（SD 4154.77 秒到 `@298`，LOAD 4140.99 秒到 `@277`），无错误、无 panic。之后出口义务认证（约 2,500 条，`Unsat`）用 1,135／1,026 秒，候选出口可行性检查超过 1,700 秒到限。`n=8` 后段仍增长（第八段译址约 731 秒），第六段译址侧 PMP 350–375 秒。[报告](path_merge_calibration_20261128/result-join-2h13.md) |
| 整组出口认证与可行性检查过慢 | `exit-cert21` 诊断完成：认证慢在逐项首次取值化简（2,482 条反例逐根 3.22 亿节点、合起来仅 28 万，SD／LOAD 累计 984／689 秒）加一次原生求解 521／402 秒；可行性检查找正常可达状态，旧模型都没验上，落到一次 3,901 条假设的原生查询。**进行中** `exit-fix23`（astra）：认证整批化简（一次顶层化简代替逐项）、可行性复用单片出口已有的真实模型（不新增查询、不设预算）、登记时先证局部矛盾；完成后跑 2 小时验证能否交付完整 DAG。[诊断](path_merge_calibration_20261128/result-exit-cert21.md) · [简报](path_merge_calibration_20261128/brief-exit-fix23.md) |
| 其余 345 个 clause 120 秒筛查 | **完成**（335／345 有结果）：206 完成、98 到限（主题 A 7、其余按类定位）、10 出错、21 无编码；600 秒补测 8 项：3 完成、4 到限、AMO 触发 RSS 保护。[报告](path_merge_calibration_20261128/result-clause-screen2.md) |
| 续筛问题按类处理 | 诊断完成：
  - `clint-load18`：C_FLD／C_FSD 已被段宽具体化（`a491b13c`）覆盖，`clint_load`／`clint_store` 均收到具体宽度；补回归 H7（`perf/clint-load18-20261129`，随集成分支合入）。LOADRES 的对齐条件在 `split_misaligned` 重算后仍是符号，修复（复用活动臂原生守卫，`clint_load@38` 51.55→1.42 秒）按约定放在**原子分支 `perf/clint-load18-atomic-20261129` 待用户 review**；该改动本身在 `smt` 层是通用的。
  - `vec-loop18`：RIVVTYPE、MVVMATYPE 的元素循环上界 `num_elem` 由 vtype 算出但没在入口按值拆，VAESDM 起点上界皆符号——与 H5 同源，已并入 `h5-split20` 做成通用修复。
  - `float-sym18`：向量浮点逐元素推演与出口认证、标量 `accrue_fflags` 查询（占 98.7%）。
  - **进行中**：`vec-fp-fix22`（`mult_to_bits_half` 原生化、`init_masked_source` 一次构造掩码、`set_V_bits` 下标范围证明、`accrue_fflags` 查询）；`vec-errors18b`（出错 10 项，原会话被过滤误拦，已定位 `nfields` 合法域在冻结 IR 中被擦成 64 位整数，terra 续做）。[vec-loop18](path_merge_calibration_20261128/result-vec-loop18.md) · [float-sym18](path_merge_calibration_20261128/result-float-sym18.md) · [clint-load18](path_merge_calibration_20261128/result-clint-load18.md) · [简报](path_merge_calibration_20261128/brief-vec-fp-fix22.md) |
| 原子分支待用户 review | `perf/clint-load18-atomic-20261129` 的 `256e098e`（`perf(smt): 复用惰性作用域的重复布尔条件`）：LOADRES 的 `clint_load@38` 前 8 次尝试 51.55→1.42 秒，整条仍到限。改动在 smt 层、并非原子专用，用户确认后可考虑并入主线 |
| AMO 到限（120 秒 `phys_access_check`，`sys/mem.sail:182`；600 秒 204 秒触发 RSS 保护，停在 `pmpCheck`） | 待 `clint-load18`／主题 A 的访存改动后复测；原子相关改动按约定走独立分支、不合主线 |
| 之后 | 探针升至 3600 秒，推进其余 clause 的完整 DAG |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite` 6.3 GB（曾致 `database is locked`） | 用户同意归档清理；须在无 Codex 任务运行时做 |
| 协作方式 | 并行开发、基线、探针构建一律用 git worktree（默认 `.worktree/`，也可在 `/tmp`、`/var/tmp` 下 `worktree add`），不复制源码，里程碑才提交（11-29 用户要求，已通知所有在跑任务）；11-28 及之前散落的副本与工作树按规则迁移或删除中 |
| 散落副本清理 | 11-29 完成：删 `/dev/shm`、`/tmp` 旧 `isla-*` 目录 58 个、`.worktree` 外 worktree 1 个（`/dev/shm` 80%→38%）；保留 3 个 11-29 修改的目录与 `tmp-codex/join-check10-build-20261129.0XqFbv`（join-2h13 可能在用，结束后清） |
| 磁盘与临时目录 | `/data1` 低于 200 GB 即清已合入工作树（只删 `target` 与源码、留证据，不删 scheduler 队列引用的文件）；`/tmp` 不够直接清旧文件；`/var/tmp` 只许以 worktree 方式使用（11-29 已清 89 GB 非 worktree 残留）。工作树盘点见 [清单](worktree-inventory-20261128.md) |
| 已合入分支的工作树（shared-prefix5、seg-defs5、seg-width7、result-branch6、prefix-share8、l7-exact 等） | 待清：删源码与 `target`，留 `artifacts` 证据 |
| 11-28 23:00–11-29 01:00 本机磁盘写阻塞 | 该时段本机计时不可信，结论依赖时需重测 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112` 待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

### 已决定不做

- 单指令内旁路 `tlb`、非对齐"至多双页分解"等改 Sail 模型或平台配置的方案：不做（`tlb` 是模型职责，改模型须保语义且损通用性）。
- `concrete_length` 负缓存：不做（同世代重复 0 次）。
- 锚点"首个上界即停" v2+v3：不合入（认证失败时白做、改变下游拆分顺序；分支 `perf/anchor-first-bound-20261128` 留档）。
- 逐点优化表达式化简不作为主线：从宏观结构入手。
- 方案 3.3 汇合与发布全量扫描：实测四处合计占 CPU < 0.04%，不优化。



---

# 2026-12-01 整理前的 T1 原文

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**（isarch `7c61e199`）：两项均未生成完整 DAG。最近一次正式 2 小时（`f41ed31b`）**首次走到整组出口**——SD、LOAD 四片 `n=1/2/4/8` 约 4,150 秒在 `@298`／`@277` 汇合，无错误、无 panic；之后出口义务认证约 1,100 秒，候选出口可行性检查超过 1,700 秒到限。此后合入 PMP 上界索引、原生投影共享、向量热点三项、完备化首批 7 项。11-29 已完成措施的全文见[11-30 归档](status-history-20261130.md)，验证记录见 [RESULTS](../docs/RESULTS.md)。

### 主题 A：分段访存循环后续段越跑越慢

- **问题**：同一片里第 k 段译址耗时随 k 增长；每段新增约 275 条全新断言根，联合投影要回读全部历史。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5。
- **现状**：第四段为首段 SD 2.49、LOAD 2.34 倍（`465e5a93`，同机同基线测得）；PMP 普通断言访问已降到约 1/610，旧根访问再降 61%，剩余增长在幸存候选回读历史与构图失败。

| 措施 | 状态 |
| --- | --- |
| 联合投影为何必须回读全前缀 | 诊断完成（全是布尔反证；真正逐候选读旧根的是 60 次查询的 141 个候选，55 个幸存者确需历史，用到的旧块形状只有 14 种）。布尔反证先查活动守卫已合入 isarch `465e5a93`：第四段旧根访问降 61%、原生重算降 27%，结论逐候选一致，整窗墙钟在噪声内，第四段为首段 2.49／2.34 倍（门槛 1.5）。待定：幸存者的有界摘要（回边保留上一段对活跃输入的关系），或给 PMP 1–2 位字段补可枚举上界以减少 13,214 次构图失败；先看出口可行性与正式 2 小时结果再定优先级。[诊断](path_merge_calibration_20261128/result-seg-scope20.md) · [守卫先查](path_merge_calibration_20261128/result-guard-first29.md) |
| 回边后"本段先反证"与回归场景 L18 | 暂不合入：每窗只结清 35 次，完整查询访问量不变，反增约 2 万次访问；等上行结论 |
| 片间并行（四片交给多 worker） | 暂缓：需先扩展区域事务的多前沿交付协议。[方案](path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错；与实现无关的行为要写死为精确期望（划分、逐输入结果、续接次数、分组粒度、循环结构、拒绝位置），偏差即缺陷。[循环能力定义](path_merge_calibration_20261128/loop-capability/capability.md) · [逐场景分析](path_merge_calibration_20261128/metrics-per-scenario.md)
- **现状**：isarch `918de317` 已合入新判据（划分、逐输入结果、续接次数、分组粒度、循环结构写死；寄存器读写缺省按多重集合比较），以及循环出口失活槽与循环控制量来源拆片两项修复；全矩阵 110 场景 1,320 PASS，无 TODO、FAIL、XFAIL。

| 措施 | 状态 |
| --- | --- |
| 路径合并完备化第二批（11 个提交：字符串末次使用后顶层续行、无环区域同指令片段汇合、提前返回前共享续行、闭合时原始出口重新分组、限额与不透明读取等） | 交付（`perf/merge-recheck17b-20261129`，基于 `5b72b16a`）：矩阵逐格一致或按预期多合并，库单测 1,608 项；**但冻结 SD／LOAD 推进变慢**（`n=4` 第 4 段 290→450、292→474 秒，RSS 降 14–19%）。**进行中** `bisect36`：逐提交定位变慢原因并给不弃合并能力的修法，再定合入。[复核](path_merge_calibration_20261128/result-merge-recheck17.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 待做：与 `merge-recheck17b` 改同一批执行器文件，等它合入后再做 |

### 主题 C：最终验收与其余 clause

| 措施 | 状态 |
| --- | --- |
| 整组出口认证与可行性检查 | 认证整批化简已合入（`89b0135e`）。按片检查可行性已合入 isarch `d1092d0d`（矩阵 1,332 格逐格一致）：四片到达守卫互斥、并集即整组到达，逐片查询与原整组查询等价。**冻结 LOAD 首次在 2 小时内完成整组出口交付**：2,044 秒四片到达，认证 504 秒，`n=1` 片 145 秒 `Sat` 并验真，3,990 秒交付。SD 2,368 秒四片到达后被调度取消，交付未知。[结果](path_merge_calibration_20261128/result-exit-feas30.md) |
| 交付后 `Ok(data)` 分支查询 | 已合入 isarch `7c61e199`：续接分支复用已验真的出口片模型找见证（半字对照片内查询 293.57→2.38 秒）。正式运行中 SD／LOAD 均约 1,530 秒四片到齐、认证约 400 秒、首片 Sat 后完成交付，但监督器漏计进展提前停机，未写出 DAG；交付前另有 8 次 `vmem_pte.sail:143` 错误路径检查共约 645 秒。[结果](path_merge_calibration_20261128/result-ok-branch34.md) |
| T1 正式 2 小时验收 | **进行中** `formal-2h35`：`7c61e199`、修正后的监督器、无探针，SD／LOAD 各 7,200 秒，看能否写出完整 DAG。[简报](path_merge_calibration_20261128/brief-next35.md) |
| 交付前错误路径检查（`vmem_pte.sail:143`，8 次共约 645 秒） | **进行中** `arm-error37`（先诊断）：查什么、为何逐次、能否按片／复用出口模型／批量化。 |
| 其余 clause 筛查（335／345 有结果；10 项未启动） | 新 IR 已生成（`ir-regen27`，`output/ir-regen27-20261130/`）：VSXSEGTYPE、VLSEGTYPE 各少 4 个 `assert_nfields` 错误叶，VLSEGTYPE 余 24 个模型断言失败叶；冻结 SD／LOAD 拆片入口、出口与段数与旧 IR 一致。待做：主线合入后用新 IR 全量重筛并补跑 10 项。[结果](path_merge_calibration_20261128/result-ir-regen27.md) |
| 向量指令复测 | 待做：RIVVTYPE、MVVMATYPE 带上已合入的掩码与乘法修复及 H5 拆片后重测；VAESDM 现按组起点与上界拆出 64–288 片，复查组合数 |
| 浮点：`F_MADD_TYPE_D` 的 `accrue_fflags` 慢查询 | 已合入 isarch `3c8a80b2`：结果只流入可合并 `Jump` 的定宽符号位向量比较不再先求具体值、直接带守卫进区域；该站点原生查询 15→0，60 秒短测探索 54.78→2.54 秒，汇合与路径不变；新增场景 `comparison-guarded-merge`。整条指令完成性待复测。[结果](path_merge_calibration_20261128/result-fflags-merge32.md) |
| AMO 到限 | 事件载荷共享已合入 isarch `27af384b`：嵌套区域交付复用父事务事件，事件缓冲 AMO −23.7%、SD −11.1%、LOAD −10.5%，SD／LOAD RSS 0.93／1.04→0.85 GiB；AMO 120 秒内汇合多 10.4%、RSS 3.45→3.77 GiB。待做：AMO 更长档复测，看是否仍触发内存保护。[结果](path_merge_calibration_20261128/result-pt-events32.md) |
| 之后 | 探针升至 3600 秒，推进其余 clause 的完整 DAG |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite` 6.3 GB | 用户同意归档清理；须在无 Codex 任务运行时做 |
| 已合入分支的工作树 | 11-30 清理一轮：isla 工作树 254→231（23 个已合入且干净的，证据 1.29 GiB 先复制到 `output/worktree-evidence/`），清掉 `tmp-codex` 源码副本与 `/dev/shm` 三个旧目录（`/dev/shm` 可用 78→88 GB）。其余 170 个工作区不干净（多为 artifacts、未跟踪文件）、10 个未合入、1 个被 scheduler 队列引用（`isla-unwrap-reuse-20261125`），暂留；`/data1` 尚余 391 GB |
| 11-28 23:00–11-29 01:00 本机磁盘写阻塞 | 该时段本机计时不可信，结论依赖时需重测 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112` 待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

规则类（协作一律用 git worktree、提交说明格式与粒度、合入用 `--no-ff` 并概括 diff、计划编号不进代码与提交）已写入 [GIT.md](../GIT.md) 与 [USE_CODEX.md](../USE_CODEX.md)。

### 已决定不做

- 单指令内旁路 `tlb`、非对齐"至多双页分解"等改 Sail 模型或平台配置的方案：不做（`tlb` 是模型职责，改模型须保语义且损通用性）。
- `concrete_length` 负缓存：不做（同世代重复 0 次）。
- 锚点"首个上界即停" v2+v3：不合入（认证失败时白做、改变下游拆分顺序；分支 `perf/anchor-first-bound-20261128` 留档）。
- 逐点优化表达式化简不作为主线：从宏观结构入手。
- 方案 3.3 汇合与发布全量扫描：实测四处合计占 CPU < 0.04%，不优化。
- `F_MADD_TYPE_D` 位域见证试改：未减慢查询，撤回。

