# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-30（T1 核销：11-29 完成的措施移入归档，只留问题、验收、进行中与待做）。历次核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | LOAD、STORE 均未生成完整 DAG，2 小时内首次走到整组出口、卡在出口认证（`exit-fix23` 修）。A：第四段译址仍为首段 2.8 倍（门槛 1.5，`seg-scope20b` 诊断联合投影）；B：新判据与 H5 通用拆片待合入（`pin-merge24`）；C：clause 筛查需重生成 IR 后复测 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**（isarch `07910acd`）：两项均未生成完整 DAG。最近一次正式 2 小时（`f41ed31b`）**首次走到整组出口**——SD、LOAD 四片 `n=1/2/4/8` 约 4,150 秒在 `@298`／`@277` 汇合，无错误、无 panic；之后出口义务认证约 1,100 秒，候选出口可行性检查超过 1,700 秒到限。此后合入 PMP 上界索引、原生投影共享、向量热点三项、完备化首批 7 项。11-29 已完成措施的全文见[11-30 归档](agents/status-history-20261130.md)，验证记录见 [RESULTS](docs/RESULTS.md)。

### 主题 A：分段访存循环后续段越跑越慢

- **问题**：同一片里第 k 段译址耗时随 k 增长；每段新增约 275 条全新断言根，联合投影要回读全部历史。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5。
- **现状**：第四段为首段 SD 2.82、LOAD 2.76 倍（`79d97c83`）；第四段 PMP 普通断言访问已降到约 1/610，剩余增长在联合投影。

| 措施 | 状态 |
| --- | --- |
| 联合投影为何必须回读全前缀 | `seg-scope20b` 诊断完成：后续窗 13,309 次布尔入口全是反证（值枚举 0 次）；13,214 次在构图阶段就失败（93.8% 在 PMP 函数，缺可枚举上界或遇 `Bvlshr`／`Bvor`／`Bvand`），不读历史；真正逐候选读旧根的是 60 次查询的 141 个候选。其中 54 个靠一条代入后单独为假的活动守卫即可排除、32 个本可先由活动守卫排除，55 个幸存者确需历史。共享的是 satp、mstatus、权限、PMP 配置、RAM 版本，整块历史不是小接口，但幸存者实际用到的旧块形状只有 14 种。**进行中** `guard-first29`（sol）：布尔反证逐候选先查活动守卫投影项、再读旧根。之后再定幸存者的有界摘要。[诊断](agents/path_merge_calibration_20261128/result-seg-scope20.md) · [简报](agents/path_merge_calibration_20261128/brief-guard-first29.md) |
| 回边后"本段先反证"与回归场景 L18 | 暂不合入：每窗只结清 35 次，完整查询访问量不变，反增约 2 万次访问；等上行结论 |
| 片间并行（四片交给多 worker） | 暂缓：需先扩展区域事务的多前沿交付协议。[方案](agents/path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错；与实现无关的行为要写死为精确期望（划分、逐输入结果、续接次数、分组粒度、循环结构、拒绝位置），偏差即缺陷。[循环能力定义](agents/path_merge_calibration_20261128/loop-capability/capability.md) · [逐场景分析](agents/path_merge_calibration_20261128/metrics-per-scenario.md)
- **现状**：isarch 矩阵 1,296 PASS、12 TODO（旧判据）；新判据与修复在待合入分支上。

| 措施 | 状态 |
| --- | --- |
| 判据写死＋出口失活槽修复＋H5 循环控制量通用拆片（含向量元素循环）＋H7、I7 场景＋寄存器次序判据改正 | 集成分支 1,320 PASS；次序改正（`edff4292`，haiku）后 Astra 复核：**修改后合入**——四处模式对照仍按时序比较寄存器、访存无序比较只做了一半、按 `accesses` 提前过滤访存会漏报合并侧多出的写、省略形状文件时未核对划分、`ordered_events` 两处入口不一致。**进行中** `runner-fix33`（sol）一次修完并跑全矩阵，之后 `--no-ff` 合入。执行器两处修复复核未见语义问题。[复核](agents/path_merge_calibration_20261128/result-order-review31.md) · [简报](agents/path_merge_calibration_20261128/brief-runner-fix33.md) |
| 计划编号清出代码、文件名、测试名（场景按功能命名与分组） | 待做：上两项合入后派 `label-cleanup26`。[简报](agents/path_merge_calibration_20261128/brief-label-cleanup26.md) |
| 路径合并完备化剩余 15 项（I3 顶层续行、闭合前沿重分组、逐成员限额、不透明回调等） | **进行中** `merge-recheck17b`（sol）；首批 7 项已合入。旧提交"严格模式逐输入寄存器写次序"不按缺省行为移植。[复核](agents/path_merge_calibration_20261128/result-merge-recheck17.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 待做：与 `merge-recheck17b`、`pin-merge24` 改同一批执行器文件，等它们合入后再做 |

### 主题 C：最终验收与其余 clause

| 措施 | 状态 |
| --- | --- |
| 整组出口认证与可行性检查 | 认证已合入 isarch `89b0135e`：约 41% 义务在登记前用冻结守卫证掉（2,482→1,480），取根与化简 984→1.7 秒，整组义务认证 SD 1,135→488、LOAD 1,026→613 秒（均 `Unsat`，剩余主要是一次原生查询）。**可行性检查仍卡**：旧模型 8 次全未验上，落到一次约 3,900 条假设的原生查询，1,800 秒未返回；单片出口在延迟模式下不产生模型。**进行中** `exit-feas30`（astra）：按片拆成逻辑等价的析取逐片求解（先查最小的 `n=1` 片，模型对完整前提验真），红绿单测与库测试已过；正修订"同片多个到达帧按拆片序号归并"，之后跑正式 2 小时验收（中途被内容过滤误拦一次，已原样续跑）。[认证结果](agents/path_merge_calibration_20261128/result-exit-fix23.md) · [简报](agents/path_merge_calibration_20261128/brief-exit-feas30.md) |
| 正式 2 小时复验 | 由 `exit-feas30` 的实测完成；之后各项后段优化合入再复验 |
| 其余 clause 筛查（335／345 有结果；10 项未启动） | 新 IR 已生成（`ir-regen27`，`output/ir-regen27-20261130/`）：VSXSEGTYPE、VLSEGTYPE 各少 4 个 `assert_nfields` 错误叶，VLSEGTYPE 余 24 个模型断言失败叶；冻结 SD／LOAD 拆片入口、出口与段数与旧 IR 一致。待做：主线合入后用新 IR 全量重筛并补跑 10 项。[结果](agents/path_merge_calibration_20261128/result-ir-regen27.md) |
| 向量指令复测 | 待做：RIVVTYPE、MVVMATYPE 带上已合入的掩码与乘法修复及 H5 拆片后重测；VAESDM 现按组起点与上界拆出 64–288 片，复查组合数 |
| 浮点：`F_MADD_TYPE_D` 的 `accrue_fflags` 慢查询 | 诊断完成：`old != (old | flags)` 展开三次 FMA（约 18.8 万 SAT 变量），60 秒 15 次查询 297 秒；同一分支已有 20 次区域内汇合、原生查询 0。**进行中** `fflags-merge32`：结果只流入可合并 `Jump` 的比较不再先求具体值、直接带守卫进区域。若仍被浮点公式拖住，再做共享乘积与舍入的精确原语。[诊断](agents/path_merge_calibration_20261128/result-fflags-diag27.md) · [简报](agents/path_merge_calibration_20261128/brief-fix32.md) |
| AMO 到限 | 诊断完成：内存首先涨在 `pt_walk` 读 PTE 的物理访存检查（`vmem.sail:103`→`mem.sail:221`），120 秒内事务事件缓冲 0→132 万条、946 MiB，守卫另 146 MiB；与 LOAD／STORE 共享页表遍历与 PMP 开销，未发现不透明循环。**进行中** `pt-events32`：页表遍历与 PMP 嵌套区域交付共享有序事件前缀（通用，非原子专用）。[诊断](agents/path_merge_calibration_20261128/result-amo-diag27.md) |
| 之后 | 探针升至 3600 秒，推进其余 clause 的完整 DAG |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite` 6.3 GB | 用户同意归档清理；须在无 Codex 任务运行时做 |
| 已合入分支的工作树 | 11-30 清理一轮：isla 工作树 254→231（23 个已合入且干净的，证据 1.29 GiB 先复制到 `output/worktree-evidence/`），清掉 `tmp-codex` 源码副本与 `/dev/shm` 三个旧目录（`/dev/shm` 可用 78→88 GB）。其余 170 个工作区不干净（多为 artifacts、未跟踪文件）、10 个未合入、1 个被 scheduler 队列引用（`isla-unwrap-reuse-20261125`），暂留；`/data1` 尚余 391 GB |
| 11-28 23:00–11-29 01:00 本机磁盘写阻塞 | 该时段本机计时不可信，结论依赖时需重测 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112` 待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

规则类（协作一律用 git worktree、提交说明格式与粒度、合入用 `--no-ff` 并概括 diff、计划编号不进代码与提交）已写入 [GIT.md](GIT.md) 与 [USE_CODEX.md](USE_CODEX.md)。

### 已决定不做

- 单指令内旁路 `tlb`、非对齐"至多双页分解"等改 Sail 模型或平台配置的方案：不做（`tlb` 是模型职责，改模型须保语义且损通用性）。
- `concrete_length` 负缓存：不做（同世代重复 0 次）。
- 锚点"首个上界即停" v2+v3：不合入（认证失败时白做、改变下游拆分顺序；分支 `perf/anchor-first-bound-20261128` 留档）。
- 逐点优化表达式化简不作为主线：从宏观结构入手。
- 方案 3.3 汇合与发布全量扫描：实测四处合计占 CPU < 0.04%，不优化。
- `F_MADD_TYPE_D` 位域见证试改：未减慢查询，撤回。

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失前态修复的 31 项样本相关测试和 release 构建通过。long11 配对回放已验证省略 `mip` 可被接纳，期望后态的 `mip` 仍需由其余输入与路径约束确定。v2 调用点探针的 `other` 占互斥时间 99.8445%，缺少结构相等命中证据。 [配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- 11-28：L1（Rust 生成汇编与 ELF）、L2／L3（原生 emu 调度与三方判定）审查后合入 isarch `be425348`，审查修了 7 类问题（写死的内存范围改读配置、STORE 源寄存器缺失、真 S 态 `ecall` 返回误判、scheduler 并发争用、PPN 掩码漏过滤等）；生产入口默认走 Rust，历史 Python worker 需显式 `--difftest-backend python`。随机填值已于 11-29 拆出合入 isarch `5a800d56`（[结果](agents/rust_testcase_20261112/result-randfill-split.md)），变异与反馈改动仍留在 `.worktree/isla-randfill-20261112` 待定。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

## scheduler

有他人未提交的 scheduler 改动，状态待其会话更新。

[mutweights]: agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md
[ablation]: agents/fuzz_strategy_20261112/exp/ablation/status.md
[ablation-r5]: agents/fuzz_strategy_20261112/exp/ablation/result-b0-r5-observations.md
[t2-status]: agents/fuzz_strategy_20261112/status.md
[3e]: agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3e-result.md
[physmap]: agents/fuzz_strategy_20261112/exp/physmap/result.md
[pma]: agents/fuzz_strategy_20261112/exp/pma-target/status.md
[t3-report]: .worktree/isla-testcase-20261112/agents/rust_testcase_20261112/report-codex-l2l3.md

## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。
