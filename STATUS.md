# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-12-01（T1 核销：11-30 完成的出口认证、按片可行性、续接见证、事件共享、比较延后、判据写死与编号清理等移入归档；正式验收列为关键路径）。历次核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | **SD／LOAD 两小时验收通过**（isla `d77c384c`：SD 3,628 秒、LOAD 1,967 秒，`complete` DAG，错误／panic／未完成均为 0）。下一步：其余 345 clause（`clause-screen3` 重筛中） | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**（isarch `7c61e199`）：SD、LOAD 都已能在 2 小时内走到整组出口并完成交付——四片约 1,530 秒到齐，出口义务认证约 400 秒（`Unsat`），首片可行性约 100–210 秒（`Sat` 并验真），随后交付；但尚未在限时内写出完整 DAG（上一场监督器漏计进展提前停机）。正式验收进行中。11-29～30 完成的措施见[归档](agents/status-history-20261130.md)，验证记录见 [RESULTS](docs/RESULTS.md)。

### 主题 C：正式验收（当前关键路径）

| 措施 | 状态 |
| --- | --- |
| T1 正式 2 小时验收 | **通过**：`arm-error-fix48` 在 isla `d77c384c` 上 SD 3,628 秒、LOAD 1,967 秒写出完整 DAG，零错误零未完成，峰值 RSS 14.5 GiB。[报告](agents/path_merge_calibration_20261128/result-arm-error-fix48.md) · [上一轮](agents/path_merge_calibration_20261128/result-formal-2h35.md) |
| 交付前错误臂认证（`vmem_pte.sail:143`） | **已合入** isla `d77c384c`：沿 ITE 链局部反证（布尔部分用 Splr），21 叶全部判死，38／20 秒，原生查询 0；未决叶按片析取批证。新增依赖 `splr`。 |

### 主题 A：分段访存循环后续段越跑越慢

- **问题**：同一片里第 k 段译址耗时随 k 增长；每段新增约 275 条全新断言根，联合投影回读历史。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5。
- **现状**：第四段为首段 2.49／2.34 倍（`465e5a93` 同机测得）。PMP 普通断言访问已降约 1/610，旧根访问再降 61%；剩余增长在 55 个幸存候选回读历史与 13,214 次构图失败（93.8% 在 PMP 函数）。[诊断](agents/path_merge_calibration_20261128/result-seg-scope20.md)

| 措施 | 状态 |
| --- | --- |
| 后续 segment 增长（R10：每段 PMP／translate ≤ 首段 1.5 倍，现约 2.3–2.5 倍） | PMP 小字段上界已合入 isla `c6febf46`。**进行中** `seg-growth54`（astra）：在最新主线先测逐段比值并分账，再实施通用改法（回边有界摘要或更优方案），两小时复验。[简报](agents/path_merge_calibration_20261128/brief-seg-growth54.md) |
| 回边后"本段先反证"与回归场景 L18 | 暂不合入：每窗只结清 35 次，完整查询访问量不变 |
| 片间并行（四片交给多 worker） | 暂缓：需先扩展区域事务的多前沿交付协议。[方案](agents/path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错；与实现无关的行为写死为精确期望，偏差即缺陷。[循环能力定义](agents/path_merge_calibration_20261128/loop-capability/capability.md) · [逐场景分析](agents/path_merge_calibration_20261128/metrics-per-scenario.md)
- **现状**：isarch 全矩阵 111 场景 1,332 PASS，无 TODO、FAIL、XFAIL；场景按功能命名、分入 8 个子目录，代码与提交中无计划编号。

| 措施 | 状态 |
| --- | --- |
| 路径合并完备化第二批（11 个提交） | **全部合入**：前 5 个 `cde7f92a`；其余 6 个连同变慢修复 isla `541f49db`（守卫共享、逻辑臂压缩 2,835→251、选择树、投影前缀索引；同机 600 秒 SD 8-4 快 28 秒，LOAD 8-5 快 91 秒并多完成一段；RSS 2.5→3.1／3.5 GiB）。[报告](agents/path_merge_calibration_20261128/result-slow-fix40.md) |
| 失败原因回归场景（55 种拒绝原因已梳理成 [catalog](agents/path_merge_calibration_20261128/merge-failure-catalog.md)） | **已合入** isla `c37fa0d7`：20 对、40 个场景，原有 1,332 格逐格一致。零字节写在普通执行中 panic（关闭合并也会复现），已由 isla `bd1b77fb` 修复（零字节读写不再 panic，全矩阵 1,812 格 PASS）。catalog 待更正：未初始化值、异宽载荷实际能汇合。[报告](agents/path_merge_calibration_20261128/result-failure-scenarios44.md) |
| 让 path merge 全部能合并（用户 12-01 确认：合并价值在于续接只走一次；不比较次序时读写只是带守卫的状态更新；字符串应支持符号值） | **进行中**（并行）：`join-relocate51`（astra，汇合点后移／作用域：return、NoJoin、RegionEscaped、IncompatibleState、UnionPayload）；`value-split51`（astra，按值局部拆分＋符号字符串：UnknownDeferredMode、UnknownFiniteDomain、RetryOperand）；`effects51`（sol，StateEffect 十个子原因改带守卫状态更新）。失败场景期望改为合并成功。能力定义与 24 个 Sail 草稿（M1–M8）见 [capability.md](agents/path_merge_calibration_20261128/merge-everything/capability.md)；**进行中** `merge-tests53`（astra，审查定义与草稿、补进 `scenarios/merge-everything/`、可派 sol 跑通），三个实现任务已追加以此为验收。[方案](agents/path_merge_calibration_20261128/plan-merge-everything.md) · [简报](agents/path_merge_calibration_20261128/brief-merge-everything51.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 随改动推进：按方案与 Astra 审查，只在触及对应代码时顺手抽取，不单独派任务（下一个触及点：延后模式按值局部拆分，若获批） |

### 主题 E：其余 clause 与各类卡点

| 措施 | 状态 |
| --- | --- |
| 其余 clause 筛查 | `clause-screen3`（isarch `9a5aebd3`＋新 IR）：345 项中 217 完成（+11）、98 到限、7 出错（均为旧有 Sail 断言）、23 无编码；600 秒补测 16 完成、28 到限、4 内存超限。**进行中**（并行）：`crypto-regress50` 向量密码 5 项回退（60–107 秒→>120 秒）定位与修复；`loop-domain50` 30 个有上界循环未证成有限域；`pmp-rss50` STORECON／VLXSEGTYPE／VSXSEGTYPE／VLRETYPE 内存超限诊断。[报告](agents/path_merge_calibration_20261128/result-clause-screen3.md) · [简报](agents/path_merge_calibration_20261128/brief-screen3-follow50.md) |
| clause 复测（`retest42`，`7c61e199`＋新 IR） | **RIVVTYPE、MVVMATYPE、`F_MADD_TYPE_D` 写出完整 DAG**（342／446／55 秒，错误 0）。未解决：VAESDM 按组起点×上界拆出 1,824 片、RSS 超 32 GiB；AMO 1,200 秒到限（RSS 26.7 GiB），`checked_mem_read@13` 前缀认证 13,342 线程秒、`translateAddr` Ok 分支查询 4,249 线程秒；FVFMATYPE／FVFMTYPE 外限（逐元素浮点区域；**进行中** `vec-fp54`：浮点向量 12 类代表采样找共同热点并修，[简报](agents/path_merge_calibration_20261128/brief-vec-fp54.md)）。**进行中**：`vaesdm-split45` **已合入** isla `9a5aebd3`（按具体轮数分组：1,824→57 片，RSS >32 GiB→2.8–6.9 GiB；600 秒内仍未写完，41 条路径未完成，[报告](agents/path_merge_calibration_20261128/result-vaesdm-split45.md)）、`vec-proofs46` **已合入** isla `e2362199`（复用已证范围反例：RIVVTYPE 342→44 秒、MVVMATYPE 446→18 秒，查询 720→16、1,680→48、840→0；路径与逐输入核对一致，[报告](agents/path_merge_calibration_20261128/result-vec-proofs46.md)）、`amo-queries47` 未达验收（完整快照新建求解器无效，两处仍有 850／714 秒单次查询、164 条未完成；候选留私有分支不合入，[报告](agents/path_merge_calibration_20261128/result-amo-queries47.md)）。**进行中** `amo-witness52`：错误臂局部反证已合入，在最新主线上复测，Unsat 类复用局部反证／同片析取，Sat 类修补见证或推迟到区域认证（[简报](agents/path_merge_calibration_20261128/brief-amo-witness52.md)）。[复测](agents/path_merge_calibration_20261128/result-retest42.md) · [简报](agents/path_merge_calibration_20261128/brief-retest-fix45.md) |
| 之后 | 探针升至 3600 秒，推进其余 clause 的完整 DAG |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite` 6.3 GB | **进行中**：该库是 `~/.codex/sessions` rollout 的投影缓存（删后打开 thread 会从 rollout 重建），在线分小批删除 3 天前无活动、未登记在 supervisor 的 thread 投影，再分段 `incremental_vacuum`（库为 incremental auto_vacuum），不需停 Codex |
| 已合入分支的工作树 | 11-30 清一轮（254→231，证据在 `output/worktree-evidence/`）；其余 170 个工作区不干净、10 个未合入、1 个被 scheduler 引用，暂留；`/data1` 尚余约 390 GB |
| isla 仓库锁冲突 | 并行任务占用 isla 仓库锁时 `git merge` 会中途停下；合入前先等锁，或在核对工作区与分支一致后用 `commit-tree` 生成双亲合并提交 |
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
