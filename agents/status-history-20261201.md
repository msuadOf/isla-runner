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



---

# 2026-12-01 下午整理前的 T1 原文

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**：
- **SD／LOAD 两小时验收已通过**：isla `d77c384c`，SD 3,628 秒，LOAD 1,967 秒，`completeness=complete`，峰值 RSS 14.5 GiB；[报告](path_merge_calibration_20261128/result-arm-error-fix48.md)。
- **其余 clause**：最新 120 秒短档在 `9a5aebd3` 加新 IR 上跑，345 项中完成 217、到限 98、出错 7、无编码 23；[报告](path_merge_calibration_20261128/result-clause-screen3.md)。
- **12-01 完成**的项见[归档](status-history-20261201.md)：第二批完备化、错误臂局部反证、按轮数拆片、范围反例复用、零字节读写、失败原因场景等。

**在跑**：8 个 Codex 会话，下文标"进行中"的各项。合入前逐个核对报告，并用 `--no-ff` 合入。

### 主题 A：后续 segment 越跑越慢（R10）

- **验收**：同一 slice 里，每个后续 segment 的 translate 和写侧／读侧 PMP 耗时都不超过首段的 1.5 倍；SD／LOAD 两小时内仍写出完整 DAG，总时长不变慢。
- **现状**：第四段是首段的 2.3–2.5 倍。剩余增长在两处：历史断言逐段累积；幸存候选回读历史。[诊断](path_merge_calibration_20261128/result-seg-scope20.md)

| 措施 | 状态 |
| --- | --- |
| 逐段测量，增长分账到具体站点，实施通用改法（回边有界摘要或更优方案），两小时复验 | 第一轮 `seg-growth54` **R10 未达标，改进已合入** isla `281b06ac`。做法：在循环继续帧上记录普通断言的水位，布尔不可达证明只读本轮的断言，完整前缀仍留给出口认证。效果：第八段逐候选前提访问 16.9 万降到 9,665，投影节点 970 万降到 210 万；第八段 translate 从首段的 3.83 倍降到 2.13 倍。两小时内 SD、LOAD 都写出完整 DAG，SD 提前 275 秒，LOAD 推迟 361 秒（共享机波动）。全矩阵逐格一致，库测试 1,694 项通过。剩下差额在原生化简、构图、定义投影和寄存器读回，要把每段压到 1.5 倍以内，还得再省大约 10–13 秒，第二轮待定。[报告](path_merge_calibration_20261128/result-seg-growth54.md) |
| 片间并行（四片交给多个 worker） | 暂缓：需要先扩展区域事务的多前沿交付协议。[方案](path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 全部能合并

- **原则**（用户 12-01 确认）：
  - 合并的价值在于续接只推演一次，公式变大不是拒绝合并的理由；
  - 不比较读写次序时，读写只是带守卫的状态更新；
  - 形状或作用域不同时，靠移动汇合点解决；
  - 需要具体值时，按值局部拆分后再合并；
  - 字符串支持符号值。
- **参考**：[方案](path_merge_calibration_20261128/plan-merge-everything.md) · [失败原因 catalog](path_merge_calibration_20261128/merge-failure-catalog.md)
- **现状**：isarch 全矩阵 2,232 格，其中 2,056 PASS、148 待实现、28 已知 FAIL（归属见下表）。
- **验收**：[能力定义 M1–M8](path_merge_calibration_20261128/merge-everything/capability.md) 中每个场景都合并成功；逐输入结果不放宽。

| 措施 | 状态 |
| --- | --- |
| 审查能力定义和 24 个 Sail 草稿，补进 `scenarios/merge-everything/`，`merge-failures/` 中的失败场景期望改为合并成功 | **已交付** `merge-tests53`（分支 `perf/merge-tests53-20261201`）：新增 28 个、修订 16 个场景，2,172 格中 1,944 PASS、188 待实现、40 FAIL，旧的 1,836 格不变。40 个 FAIL 来自 4 个真实缺陷，其中 3 个 off 模式也错：周期推进丢失（归 effects51）；臂内 `assert(y != 0)` 把正常输入判为失败（归 join-relocate51）；`bits_str` 输出 `#b` 而 Sail 是 `0b`（归 value-split51）；`MergeTerms::expression_sort` 崩溃（归 join-relocate51）。这个分支不单独合入，各实现任务把它并进自己的分支，以其作为验收。[报告](path_merge_calibration_20261128/result-merge-tests53.md) |
| M1–M3：汇合点后移与作用域（return、NoJoin、RegionEscaped、IncompatibleState、UnionPayload） | 第一轮交付 `join-relocate51`：15 个定向场景、180 格通过。实现了三件事：终止臂单独交付、正常返回共享续接；引用和 union 载荷推迟到最后一次使用之后再汇合；修了符号断言误判。**发现主线正确性问题**：isarch 的 `pessimistic_assert` 在断言可能为假时，把整条路径交付为失败，带符号断言的 clause 因此可能丢掉正常路径；第一轮的修复只在 property 观测模式下生效。**进行中**第二轮：(1) 断言分流对 isarch 缺省生效，并复测 4 个向量 clause；(2) 修组合场景中丢失的读事件；(3) 复验 48 个超外限的格；(4) 冻结 SD／LOAD 对照。[报告](path_merge_calibration_20261128/result-join-relocate51.md) |
| M5–M6：按值局部拆分与符号字符串（UnknownDeferredMode、UnknownFiniteDomain、RetryOperand，`bits_str` 等） | 第一轮交付 `value-split51`：向量下标按候选值在区域内拆分；新增符号字符串类型，前缀用 `0b`／`0x`，与字面量比较转成源值谓词，打印时不分叉。CSRImm 的拒绝从 8.5 万降到 1,749，CSRReg 从 10 万降到 1,749。仍需要具体值的站点：`set_X` 的延后查询，以及向量的 `init_masked_source`、`read_vreg_seg`、`read_vreg_extra`、`sail_ones`。四小时上限到时全矩阵没跑完，Claude 正在补跑；跑完后派第二轮处理剩余站点。[报告](path_merge_calibration_20261128/result-value-split51.md) |
| M4：StateEffect 的十个子原因改为带守卫的状态更新 | **已合入** isla `93ea3c22`（`effects51`），同时带入了共享回归场景。M4 的 120 格全过。修复了普通分叉丢周期的问题（off 模式同样受影响）。不透明写回调、外部 I/O 仍然拒绝。主线暂带 28 格已知 FAIL：断言 12 格、`bits_str` 12 格、组合场景 4 格，等 join-relocate51、value-split51 第二轮合入后转绿。[报告](path_merge_calibration_20261128/result-effects51.md) |
| 回归判据修正（Claude 逐个审查了 47 个新增和修订的场景，逐输入期望都对） | **已合入** isla `82823b60`（`tests-fix56`）。改了四处：访存比较改为读按多重集合、写按逐字节地址的先后，不同地址之间不比次序；形状全部写死，期望路径数大于 1 却缺形状文件时直接判 FAIL；分支公告场景补上了事件核对；原生查询次数只做诊断。另外补了 4 个缺省配置场景，现在都已合成一条路径。全矩阵 2,280 格，既有格的判定不变。**待办**：`values/symbolic-bitwidth-abstract` 仍期望合并后有 4 组，理由是抽象调用事件的位宽不同、不能逐臂加守卫。按“全部能合并”原则应改为 1 组，抽象调用事件也带守卫，等 value-split51 第二轮之后一起处理。[报告](path_merge_calibration_20261128/result-tests-fix56.md) |
| 内部优化开关 `incremental_choice_dag`、`coi_query_slicing` 的去留（方案 4.2 遗留问题，主线缺省为关） | **进行中** `switch-eval57`（sol）：先读代码确认开与关语义等价，再在同一台机器上对比开关开、关两种情况（冻结 SD／LOAD 跑 600 秒，5 个 clause 跑 120 秒，加全矩阵）。收益 ≥10% 且语义一致，就缺省打开并删掉开关；否则连实现一起删。[简报](path_merge_calibration_20261128/brief-switch-eval57.md) |
| 重审被判“无效”而没合入的优化（用户 12-01 要求：先按原理分三级，不确定的用多个正确指标重审，不能凭单一指标定案） | **进行中** `reassess58`（astra，只读）：fn-memo、anchor-first-bound、本段先反证、amo-queries47、native-share15-pmp-draft、clint-load18-atomic，以及“已决定不做”的各项；核对当初用的判据是否有偏差，对“不确定”的项给出重测方案。[简报](path_merge_calibration_20261128/brief-reassess58.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 随 `value-split51` 等改动顺手抽取，不单独派任务 |

三个实现任务和测试任务都改执行器或测试目录，按完成先后依次 rebase、合入；测试任务的场景是实现任务的最终验收。

### 主题 E：其余 clause 的卡点

| 措施 | 状态 |
| --- | --- |
| 向量密码 5 项回退：VAESEM、VAESKF1／2、VSHA2MS_VV、ZVKSHA2TYPE，从 60–107 秒变成超过 120 秒 | 第一轮 **已合入** isla `084beb2f`。根因是我们自己的循环拆片：`918de317` 按起点×上界拆片后，入口查询从 7 次涨到 740 次；`9a5aebd3` 按轮数分组后，片内下标仍是符号值。修法是固定同轮数片里控制量的公共高位。五项改为 150–455 秒写出完整 DAG，VAESDM 首次在 353 秒写出完整 DAG；全矩阵 1,860 格通过。仍比 `d995a40c` 慢 2–6 倍。**进行中**第二轮：入口组合查询批量化（约 2,675 次）；二分 `465e5a93` 之前的求解器准备开销。[报告](path_merge_calibration_20261128/result-crypto-regress50.md) |
| 30 个有上界的循环证不出有限域（`read_vreg_seg`、`process_v*seg`、`vmem_*_addr` 等） | 第一轮 `loop-domain50` 已交付，**待合入**。做法：整数控制量复用结构上界、前缀里的有符号区间、带守卫等式；延后区域保留带守卫的候选，交给出口认证。效果：未证成站点 26→10（按 clause 计 46→15），全矩阵 1,872 格通过；VCPOP_V 在 107 秒写出完整 DAG。回退：VMVRTYPE 同机 20→66 秒。与 crypto 的 `loop_control` 改动有测试冲突，未合入。**进行中**第二轮：rebase 并解决冲突、修 VMVRTYPE 回退、补剩余站点。[报告](path_merge_calibration_20261128/result-loop-domain50.md) |
| STORECON、VLXSEGTYPE、VSXSEGTYPE、VLRETYPE 内存超过 16 GiB（`pmpReadAddrReg`、`pt_walk`） | 诊断完成 `pmp-rss50`：内存主要花在两处，一是多个活动求解器的 Z3 原生分配（7.6 GiB），二是未发布的事务事件和守卫（数百万条，约 3 GiB）。VLXSEGTYPE、VSXSEGTYPE 有 176 个任务、144 个排队，根子在分叉没合并。候选修法（共享事务守卫的公共子树、辅助求解器批量装入稳定前缀）预计各省约 1 GiB，不到一个数量级。等“全部能合并”合入后重测，再决定做不做。[报告](path_merge_calibration_20261128/result-pmp-rss50.md) |
| 浮点向量 12 类到限（`fp_ge`、`riscv_f32_symbolic_bits`、`accrue_fflags`、`riscv_f64_result_bits` 等） | 第一轮 **已合入** isla `f2716604`：有限域上界按共享 ITE 值臂做记忆（值臂访问 12,285→36），4 条转为完整 DAG：VFWCVTBF16 27 秒，RFWVVTYPE 457 秒，FVVMTYPE 503 秒，FWVVMATYPE 595 秒。仍到限 8 条，剩余开销在逐元素的出口义务重放、单锚点候选排除，以及 `read_vreg_extra` 有限域缺口（与 `loop-domain50` 相关）。[报告](path_merge_calibration_20261128/result-vec-fp54.md) |
| AMO：`checked_mem_read@13` 前缀组认证和 `translateAddr` 标签分支的长查询 | `amo-witness52` 的通用改进 **已合入** isla `e7d670cd`：前缀组认证复用局部反证和组合见证；汇合处的标签分支交给区域出口认证。MMIO 前缀查询 9,948→6,128 线程秒，AMO 仍然到限（164 条未完成）。根因已查明：MMIO 的 30 次长查询全是 Sat，靠反证省不了时间，需要能在完整前提上验真的见证，现有 4 个模型都验不过。暂缓，等“全部能合并”合入后重测。[报告](path_merge_calibration_20261128/result-amo-witness52.md) |
| 7 项 Sail 断言出错：VLSEGTYPE、VLSSEGTYPE、VLSEGFFTYPE、VSSEGTYPE、VSSSEGTYPE、VFWMACCBF16_VF、VVTYPE | **已查清** `sail-assert55`：7 项都是合法前态下可达的 Sail 错误叶（分段访存、BF16 的断言先于非法指令检查；`VVTYPE` 多读了一组寄存器），Isla 无缺陷，配置不改。筛查脚本把错误叶算作“出错”，口径待改：错误叶是合法终态，按是否到限、是否有未完成路径归类。三项分段 load 未完成，归 `loop-domain50`。[报告](path_merge_calibration_20261128/result-sail-assert55.md) |
| 之后 | 探针加长到 3,600 秒，推进其余 clause 的完整 DAG |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 `~/.codex/thread_history_1.sqlite`，6.3 GB | **进行中**：后台在线裁剪。该库是 `~/.codex/sessions` 下 rollout 的投影，删除后再打开 thread 会从 rollout 重建。分小批删除 3 天前无活动、且未在 supervisor 登记的 thread 投影，再分段 `incremental_vacuum`，不需要停 Codex |
| `/data1` 用户配额（btrfs qgroup） | 12-01 约 09:00–09:20 写满（`EDQUOT`），`df` 看还有 190G 但已经写不进。已删除合入工作树的 `target`，并清掉 144 个已合入工作树，现可用约 471G。这段时间内的构建、日志、计时可能不完整，各在跑任务已收到通知并自行复核 |
| bisect36 探针工作树（detached 在 `8be8d5a1`，内容已经 rebase 进 isarch） | 等用户处理：auto-mode 分类器拦下了删除命令 |
| 剩余工作树 | 8 个含嵌套 artifacts 子工作树的旧工作树，以及 12-01 的 `*-base`、`*-probe` 探针工作树，暂留 |
| isla 仓库锁冲突 | 并行任务占用 isla 仓库锁时，`git merge` 会中途停下。合入前先等锁；或者先核对工作区与分支一致，再用 `commit-tree` 生成双亲合并提交 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112`，待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

协作规则（一律用 git worktree、提交说明的格式与粒度、合入用 `--no-ff` 并概括 diff、计划编号不进代码与提交）已写入 [GIT.md](GIT.md) 和 [USE_CODEX.md](USE_CODEX.md)。

### 已决定不做

- 单指令内旁路 `tlb`、非对齐"至多双页分解"等需要改 Sail 模型或平台配置的方案：不做。`tlb` 是模型的职责，改模型既要保证语义，又会损害通用性。
- `concrete_length` 负缓存：不做，同世代内重复 0 次。
- 锚点"首个上界即停" v2+v3：不合入。认证失败时白做，还会改变下游拆分顺序。分支 `perf/anchor-first-bound-20261128` 留档。
- 回边后"本段先反证"和场景 L18：不合入。每窗只结清 35 次，完整查询的访问量不变。
- 汇合与发布的全量扫描：不优化。实测四处合计占 CPU 不到 0.04%。
- `F_MADD_TYPE_D` 位域见证试改：已撤回，没有减慢查询。
- AMO "完整快照新建求解器"：不合入，两处热点的单次查询仍要 850／714 秒。

