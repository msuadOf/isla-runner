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

