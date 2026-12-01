# STATUS 归档：T1（2026-12-01 整理前全文）

本文件保存 2026-12-01 整理 STATUS.md 时移出的 T1 原文：T1 两小时验收通过，以及 12-01 当天合入的各项措施。现行状态见 [STATUS.md](../STATUS.md)。

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**（isarch `7c61e199`）：SD、LOAD 都已能在 2 小时内走到整组出口并完成交付——四片约 1,530 秒到齐，出口义务认证约 400 秒（`Unsat`），首片可行性约 100–210 秒（`Sat` 并验真），随后交付；但尚未在限时内写出完整 DAG（上一场监督器漏计进展提前停机）。正式验收进行中。11-29～30 完成的措施见[归档](status-history-20261130.md)，验证记录见 [RESULTS](../docs/RESULTS.md)。

### 主题 C：正式验收（当前关键路径）

| 措施 | 状态 |
| --- | --- |
| T1 正式 2 小时验收 | **通过**：`arm-error-fix48` 在 isla `d77c384c` 上 SD 3,628 秒、LOAD 1,967 秒写出完整 DAG，零错误零未完成，峰值 RSS 14.5 GiB。[报告](path_merge_calibration_20261128/result-arm-error-fix48.md) · [上一轮](path_merge_calibration_20261128/result-formal-2h35.md) |
| 交付前错误臂认证（`vmem_pte.sail:143`） | **已合入** isla `d77c384c`：沿 ITE 链局部反证（布尔部分用 Splr），21 叶全部判死，38／20 秒，原生查询 0；未决叶按片析取批证。新增依赖 `splr`。 |

### 主题 A：分段访存循环后续段越跑越慢

- **问题**：同一片里第 k 段译址耗时随 k 增长；每段新增约 275 条全新断言根，联合投影回读历史。
- **验收**：每片后续段译址与写／读侧 PMP ≤ 首段 × 1.5。
- **现状**：第四段为首段 2.49／2.34 倍（`465e5a93` 同机测得）。PMP 普通断言访问已降约 1/610，旧根访问再降 61%；剩余增长在 55 个幸存候选回读历史与 13,214 次构图失败（93.8% 在 PMP 函数）。[诊断](path_merge_calibration_20261128/result-seg-scope20.md)

| 措施 | 状态 |
| --- | --- |
| 后续 segment 增长（R10：每段 PMP／translate ≤ 首段 1.5 倍，现约 2.3–2.5 倍） | PMP 小字段上界已合入 isla `c6febf46`。**进行中** `seg-growth54`（astra）：在最新主线先测逐段比值并分账，再实施通用改法（回边有界摘要或更优方案），两小时复验。[简报](path_merge_calibration_20261128/brief-seg-growth54.md) |
| 回边后"本段先反证"与回归场景 L18 | 暂不合入：每窗只结清 35 次，完整查询访问量不变 |
| 片间并行（四片交给多 worker） | 暂缓：需先扩展区域事务的多前沿交付协议。[方案](path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 能力回归（合得对、合得全）

- **问题**：合并在若干形状上合不起来或合错；与实现无关的行为写死为精确期望，偏差即缺陷。[循环能力定义](path_merge_calibration_20261128/loop-capability/capability.md) · [逐场景分析](path_merge_calibration_20261128/metrics-per-scenario.md)
- **现状**：isarch 全矩阵 111 场景 1,332 PASS，无 TODO、FAIL、XFAIL；场景按功能命名、分入 8 个子目录，代码与提交中无计划编号。

| 措施 | 状态 |
| --- | --- |
| 路径合并完备化第二批（11 个提交） | **全部合入**：前 5 个 `cde7f92a`；其余 6 个连同变慢修复 isla `541f49db`（守卫共享、逻辑臂压缩 2,835→251、选择树、投影前缀索引；同机 600 秒 SD 8-4 快 28 秒，LOAD 8-5 快 91 秒并多完成一段；RSS 2.5→3.1／3.5 GiB）。[报告](path_merge_calibration_20261128/result-slow-fix40.md) |
| 失败原因回归场景（55 种拒绝原因已梳理成 [catalog](path_merge_calibration_20261128/merge-failure-catalog.md)） | **已合入** isla `c37fa0d7`：20 对、40 个场景，原有 1,332 格逐格一致。零字节写在普通执行中 panic（关闭合并也会复现），已由 isla `bd1b77fb` 修复（零字节读写不再 panic，全矩阵 1,812 格 PASS）。catalog 待更正：未初始化值、异宽载荷实际能汇合。[报告](path_merge_calibration_20261128/result-failure-scenarios44.md) |
| 让 path merge 全部能合并（用户 12-01 确认：合并价值在于续接只走一次；不比较次序时读写只是带守卫的状态更新；字符串应支持符号值） | **进行中**（并行）：`join-relocate51`（astra，汇合点后移／作用域：return、NoJoin、RegionEscaped、IncompatibleState、UnionPayload）；`value-split51`（astra，按值局部拆分＋符号字符串：UnknownDeferredMode、UnknownFiniteDomain、RetryOperand）；`effects51`（sol，StateEffect 十个子原因改带守卫状态更新）。失败场景期望改为合并成功。能力定义与 24 个 Sail 草稿（M1–M8）见 [capability.md](path_merge_calibration_20261128/merge-everything/capability.md)；**进行中** `merge-tests53`（astra，审查定义与草稿、补进 `scenarios/merge-everything/`、可派 sol 跑通），三个实现任务已追加以此为验收。[方案](path_merge_calibration_20261128/plan-merge-everything.md) · [简报](path_merge_calibration_20261128/brief-merge-everything51.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 随改动推进：按方案与 Astra 审查，只在触及对应代码时顺手抽取，不单独派任务（下一个触及点：延后模式按值局部拆分，若获批） |

### 主题 E：其余 clause 与各类卡点

| 措施 | 状态 |
| --- | --- |
| 其余 clause 筛查 | `clause-screen3`（isarch `9a5aebd3`＋新 IR）：345 项中 217 完成（+11）、98 到限、7 出错（均为旧有 Sail 断言）、23 无编码；600 秒补测 16 完成、28 到限、4 内存超限。**进行中**（并行）：`crypto-regress50` 向量密码 5 项回退（60–107 秒→>120 秒）定位与修复；`loop-domain50` 30 个有上界循环未证成有限域；`pmp-rss50` STORECON／VLXSEGTYPE／VSXSEGTYPE／VLRETYPE 内存超限诊断。[报告](path_merge_calibration_20261128/result-clause-screen3.md) · [简报](path_merge_calibration_20261128/brief-screen3-follow50.md) |
| clause 复测（`retest42`，`7c61e199`＋新 IR） | **RIVVTYPE、MVVMATYPE、`F_MADD_TYPE_D` 写出完整 DAG**（342／446／55 秒，错误 0）。未解决：VAESDM 按组起点×上界拆出 1,824 片、RSS 超 32 GiB；AMO 1,200 秒到限（RSS 26.7 GiB），`checked_mem_read@13` 前缀认证 13,342 线程秒、`translateAddr` Ok 分支查询 4,249 线程秒；FVFMATYPE／FVFMTYPE 外限（逐元素浮点区域；**进行中** `vec-fp54`：浮点向量 12 类代表采样找共同热点并修，[简报](path_merge_calibration_20261128/brief-vec-fp54.md)）。**进行中**：`vaesdm-split45` **已合入** isla `9a5aebd3`（按具体轮数分组：1,824→57 片，RSS >32 GiB→2.8–6.9 GiB；600 秒内仍未写完，41 条路径未完成，[报告](path_merge_calibration_20261128/result-vaesdm-split45.md)）、`vec-proofs46` **已合入** isla `e2362199`（复用已证范围反例：RIVVTYPE 342→44 秒、MVVMATYPE 446→18 秒，查询 720→16、1,680→48、840→0；路径与逐输入核对一致，[报告](path_merge_calibration_20261128/result-vec-proofs46.md)）、`amo-queries47` 未达验收（完整快照新建求解器无效，两处仍有 850／714 秒单次查询、164 条未完成；候选留私有分支不合入，[报告](path_merge_calibration_20261128/result-amo-queries47.md)）。**进行中** `amo-witness52`：错误臂局部反证已合入，在最新主线上复测，Unsat 类复用局部反证／同片析取，Sat 类修补见证或推迟到区域认证（[简报](path_merge_calibration_20261128/brief-amo-witness52.md)）。[复测](path_merge_calibration_20261128/result-retest42.md) · [简报](path_merge_calibration_20261128/brief-retest-fix45.md) |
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

