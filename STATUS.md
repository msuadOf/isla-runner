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

**现状**（isarch `7c61e199`）：两项均未生成完整 DAG。最近一次正式 2 小时（`f41ed31b`）**首次走到整组出口**——SD、LOAD 四片 `n=1/2/4/8` 约 4,150 秒在 `@298`／`@277` 汇合，无错误、无 panic；之后出口义务认证约 1,100 秒，候选出口可行性检查超过 1,700 秒到限。此后合入 PMP 上界索引、原生投影共享、向量热点三项、完备化首批 7 项。11-29 已完成措施的全文见[11-30 归档](agents/status-history-20261130.md)，验证记录见 [RESULTS](docs/RESULTS.md)。

### 主题 A：分段访存循环后续段越跑越慢

- **问题**：同一片里第 k 段译址耗时随 k 增长；每段新增约 275 条全新断言根，联合投影要回读全部历史。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5。
- **现状**：第四段为首段 SD 2.49、LOAD 2.34 倍（`465e5a93`，同机同基线测得）；PMP 普通断言访问已降到约 1/610，旧根访问再降 61%，剩余增长在幸存候选回读历史与构图失败。

| 措施 | 状态 |
| --- | --- |
| 联合投影为何必须回读全前缀 | 诊断完成（全是布尔反证；真正逐候选读旧根的是 60 次查询的 141 个候选，55 个幸存者确需历史，用到的旧块形状只有 14 种）。布尔反证先查活动守卫已合入 isarch `465e5a93`：第四段旧根访问降 61%、原生重算降 27%，结论逐候选一致，整窗墙钟在噪声内，第四段为首段 2.49／2.34 倍（门槛 1.5）。待定：幸存者的有界摘要（回边保留上一段对活跃输入的关系），或给 PMP 1–2 位字段补可枚举上界以减少 13,214 次构图失败；先看出口可行性与正式 2 小时结果再定优先级。[诊断](agents/path_merge_calibration_20261128/result-seg-scope20.md) · [守卫先查](agents/path_merge_calibration_20261128/result-guard-first29.md) |
| 回边后"本段先反证"与回归场景 L18 | 暂不合入：每窗只结清 35 次，完整查询访问量不变，反增约 2 万次访问；等上行结论 |
| 片间并行（四片交给多 worker） | 暂缓：需先扩展区域事务的多前沿交付协议。[方案](agents/path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错；与实现无关的行为要写死为精确期望（划分、逐输入结果、续接次数、分组粒度、循环结构、拒绝位置），偏差即缺陷。[循环能力定义](agents/path_merge_calibration_20261128/loop-capability/capability.md) · [逐场景分析](agents/path_merge_calibration_20261128/metrics-per-scenario.md)
- **现状**：isarch `918de317` 已合入新判据（划分、逐输入结果、续接次数、分组粒度、循环结构写死；寄存器读写缺省按多重集合比较），以及循环出口失活槽与循环控制量来源拆片两项修复；全矩阵 110 场景 1,320 PASS，无 TODO、FAIL、XFAIL。

| 措施 | 状态 |
| --- | --- |
| 路径合并完备化第二批（11 个提交：字符串末次使用后顶层续行、无环区域同指令片段汇合、提前返回前共享续行、闭合时原始出口重新分组、限额与不透明读取等） | 交付（`perf/merge-recheck17b-20261129`，基于 `5b72b16a`）：矩阵逐格一致或按预期多合并，库单测 1,608 项；**但冻结 SD／LOAD 推进变慢**（`n=4` 第 4 段 290→450、292→474 秒，RSS 降 14–19%）。**进行中** `bisect36`：逐提交定位变慢原因并给不弃合并能力的修法，再定合入。[复核](agents/path_merge_calibration_20261128/result-merge-recheck17.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 待做：与 `merge-recheck17b` 改同一批执行器文件，等它合入后再做 |

### 主题 C：最终验收与其余 clause

| 措施 | 状态 |
| --- | --- |
| 整组出口认证与可行性检查 | 认证整批化简已合入（`89b0135e`）。按片检查可行性已合入 isarch `d1092d0d`（矩阵 1,332 格逐格一致）：四片到达守卫互斥、并集即整组到达，逐片查询与原整组查询等价。**冻结 LOAD 首次在 2 小时内完成整组出口交付**：2,044 秒四片到达，认证 504 秒，`n=1` 片 145 秒 `Sat` 并验真，3,990 秒交付。SD 2,368 秒四片到达后被调度取消，交付未知。[结果](agents/path_merge_calibration_20261128/result-exit-feas30.md) |
| 交付后 `Ok(data)` 分支查询 | 已合入 isarch `7c61e199`：续接分支复用已验真的出口片模型找见证（半字对照片内查询 293.57→2.38 秒）。正式运行中 SD／LOAD 均约 1,530 秒四片到齐、认证约 400 秒、首片 Sat 后完成交付，但监督器漏计进展提前停机，未写出 DAG；交付前另有 8 次 `vmem_pte.sail:143` 错误路径检查共约 645 秒。[结果](agents/path_merge_calibration_20261128/result-ok-branch34.md) |
| T1 正式 2 小时验收 | **进行中** `formal-2h35`：`7c61e199`、修正后的监督器、无探针，SD／LOAD 各 7,200 秒，看能否写出完整 DAG。[简报](agents/path_merge_calibration_20261128/brief-next35.md) |
| 交付前错误路径检查（`vmem_pte.sail:143`，8 次共约 645 秒） | **进行中** `arm-error37`（先诊断）：查什么、为何逐次、能否按片／复用出口模型／批量化。 |
| 其余 clause 筛查（335／345 有结果；10 项未启动） | 新 IR 已生成（`ir-regen27`，`output/ir-regen27-20261130/`）：VSXSEGTYPE、VLSEGTYPE 各少 4 个 `assert_nfields` 错误叶，VLSEGTYPE 余 24 个模型断言失败叶；冻结 SD／LOAD 拆片入口、出口与段数与旧 IR 一致。待做：主线合入后用新 IR 全量重筛并补跑 10 项。[结果](agents/path_merge_calibration_20261128/result-ir-regen27.md) |
| 向量指令复测 | 待做：RIVVTYPE、MVVMATYPE 带上已合入的掩码与乘法修复及 H5 拆片后重测；VAESDM 现按组起点与上界拆出 64–288 片，复查组合数 |
| 浮点：`F_MADD_TYPE_D` 的 `accrue_fflags` 慢查询 | 已合入 isarch `3c8a80b2`：结果只流入可合并 `Jump` 的定宽符号位向量比较不再先求具体值、直接带守卫进区域；该站点原生查询 15→0，60 秒短测探索 54.78→2.54 秒，汇合与路径不变；新增场景 `comparison-guarded-merge`。整条指令完成性待复测。[结果](agents/path_merge_calibration_20261128/result-fflags-merge32.md) |
| AMO 到限 | 事件载荷共享已合入 isarch `27af384b`：嵌套区域交付复用父事务事件，事件缓冲 AMO −23.7%、SD −11.1%、LOAD −10.5%，SD／LOAD RSS 0.93／1.04→0.85 GiB；AMO 120 秒内汇合多 10.4%、RSS 3.45→3.77 GiB。待做：AMO 更长档复测，看是否仍触发内存保护。[结果](agents/path_merge_calibration_20261128/result-pt-events32.md) |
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
