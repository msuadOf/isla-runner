# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。这一条已于 12-01 通过：SD 用 3,628 秒，LOAD 用 1,967 秒。现在推进其余 clause，同时提升 path merge 能力。

最后更新为 2026-12-01 上午。T1 已通过验收，12-01 当天合入的 9 项和已结束的任务移入[12 月 1 日归档](agents/status-history-20261201.md)。更早的核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | **SD／LOAD 两小时验收已通过**（isla `d77c384c`）。现在推进其余 clause：重筛结果为 345 项中完成 217。在跑 8 个 Codex 会话，内容分三块：段增长、path merge 全部能合并、各类 clause 卡点 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**：
- **SD／LOAD 两小时验收已通过**：isla `d77c384c`，SD 3,628 秒，LOAD 1,967 秒，`completeness=complete`，峰值 RSS 14.5 GiB；[报告](agents/path_merge_calibration_20261128/result-arm-error-fix48.md)。
- **其余 clause**：最新 120 秒短档在 `9a5aebd3` 加新 IR 上跑，345 项中完成 217、到限 98、出错 7、无编码 23；[报告](agents/path_merge_calibration_20261128/result-clause-screen3.md)。
- **12-01 完成**的项见[归档](agents/status-history-20261201.md)：第二批完备化、错误臂局部反证、按轮数拆片、范围反例复用、零字节读写、失败原因场景等。

**在跑**：8 个 Codex 会话，下文标"进行中"的各项。合入前逐个核对报告，并用 `--no-ff` 合入。

### 主题 A：后续 segment 越跑越慢（R10）

- **验收**：同一 slice 里，每个后续 segment 的 translate 和写侧／读侧 PMP 耗时都不超过首段的 1.5 倍；SD／LOAD 两小时内仍写出完整 DAG，总时长不变慢。
- **现状**：第四段是首段的 2.3–2.5 倍。剩余增长在两处：历史断言逐段累积；幸存候选回读历史。[诊断](agents/path_merge_calibration_20261128/result-seg-scope20.md)

| 措施 | 状态 |
| --- | --- |
| 逐段测量，增长分账到具体站点，实施通用改法（回边有界摘要或更优方案），两小时复验 | 第一轮 `seg-growth54` **R10 未达标，改进已合入** isla `281b06ac`。做法：在循环继续帧上记录普通断言的水位，布尔不可达证明只读本轮的断言，完整前缀仍留给出口认证。效果：第八段逐候选前提访问 16.9 万降到 9,665，投影节点 970 万降到 210 万；第八段 translate 从首段的 3.83 倍降到 2.13 倍。两小时内 SD、LOAD 都写出完整 DAG，SD 提前 275 秒，LOAD 推迟 361 秒（共享机波动）。全矩阵逐格一致，库测试 1,694 项通过。剩下差额在原生化简、构图、定义投影和寄存器读回，要把每段压到 1.5 倍以内，还得再省大约 10–13 秒，第二轮待定。[报告](agents/path_merge_calibration_20261128/result-seg-growth54.md) |
| 片间并行（四片交给多个 worker） | 暂缓：需要先扩展区域事务的多前沿交付协议。[方案](agents/path_merge_calibration_20261128/result-slice-parallel.md) |

### 主题 B：path merge 全部能合并

- **原则**（用户 12-01 确认）：
  - 合并的价值在于续接只推演一次，公式变大不是拒绝合并的理由；
  - 不比较读写次序时，读写只是带守卫的状态更新；
  - 形状或作用域不同时，靠移动汇合点解决；
  - 需要具体值时，按值局部拆分后再合并；
  - 字符串支持符号值。
- **参考**：[方案](agents/path_merge_calibration_20261128/plan-merge-everything.md) · [失败原因 catalog](agents/path_merge_calibration_20261128/merge-failure-catalog.md)
- **现状**：isarch 全矩阵 2,232 格，其中 2,056 PASS、148 待实现、28 已知 FAIL（归属见下表）。
- **验收**：[能力定义 M1–M8](agents/path_merge_calibration_20261128/merge-everything/capability.md) 中每个场景都合并成功；逐输入结果不放宽。

| 措施 | 状态 |
| --- | --- |
| 审查能力定义和 24 个 Sail 草稿，补进 `scenarios/merge-everything/`，`merge-failures/` 中的失败场景期望改为合并成功 | **已交付** `merge-tests53`（分支 `perf/merge-tests53-20261201`）：新增 28 个、修订 16 个场景，2,172 格中 1,944 PASS、188 待实现、40 FAIL，旧的 1,836 格不变。40 个 FAIL 来自 4 个真实缺陷，其中 3 个 off 模式也错：周期推进丢失（归 effects51）；臂内 `assert(y != 0)` 把正常输入判为失败（归 join-relocate51）；`bits_str` 输出 `#b` 而 Sail 是 `0b`（归 value-split51）；`MergeTerms::expression_sort` 崩溃（归 join-relocate51）。这个分支不单独合入，各实现任务把它并进自己的分支，以其作为验收。[报告](agents/path_merge_calibration_20261128/result-merge-tests53.md) |
| M1–M3：汇合点后移与作用域（return、NoJoin、RegionEscaped、IncompatibleState、UnionPayload） | 第一轮交付 `join-relocate51`：15 个定向场景、180 格通过。实现了三件事：终止臂单独交付、正常返回共享续接；引用和 union 载荷推迟到最后一次使用之后再汇合；修了符号断言误判。**发现主线正确性问题**：isarch 的 `pessimistic_assert` 在断言可能为假时，把整条路径交付为失败，带符号断言的 clause 因此可能丢掉正常路径；第一轮的修复只在 property 观测模式下生效。**进行中**第二轮：(1) 断言分流对 isarch 缺省生效，并复测 4 个向量 clause；(2) 修组合场景中丢失的读事件；(3) 复验 48 个超外限的格；(4) 冻结 SD／LOAD 对照。[报告](agents/path_merge_calibration_20261128/result-join-relocate51.md) |
| M5–M6：按值局部拆分与符号字符串（UnknownDeferredMode、UnknownFiniteDomain、RetryOperand，`bits_str` 等） | 第一轮交付 `value-split51`：向量下标按候选值在区域内拆分；新增符号字符串类型，前缀用 `0b`／`0x`，与字面量比较转成源值谓词，打印时不分叉。CSRImm 的拒绝从 8.5 万降到 1,749，CSRReg 从 10 万降到 1,749。仍需要具体值的站点：`set_X` 的延后查询，以及向量的 `init_masked_source`、`read_vreg_seg`、`read_vreg_extra`、`sail_ones`。四小时上限到时全矩阵没跑完，Claude 正在补跑；跑完后派第二轮处理剩余站点。[报告](agents/path_merge_calibration_20261128/result-value-split51.md) |
| M4：StateEffect 的十个子原因改为带守卫的状态更新 | **已合入** isla `93ea3c22`（`effects51`），同时带入了共享回归场景。M4 的 120 格全过。修复了普通分叉丢周期的问题（off 模式同样受影响）。不透明写回调、外部 I/O 仍然拒绝。主线暂带 28 格已知 FAIL：断言 12 格、`bits_str` 12 格、组合场景 4 格，等 join-relocate51、value-split51 第二轮合入后转绿。[报告](agents/path_merge_calibration_20261128/result-effects51.md) |
| 回归判据修正（Claude 逐个审查了 47 个新增和修订的场景，逐输入期望都对） | **已合入** isla `82823b60`（`tests-fix56`）。改了四处：访存比较改为读按多重集合、写按逐字节地址的先后，不同地址之间不比次序；形状全部写死，期望路径数大于 1 却缺形状文件时直接判 FAIL；分支公告场景补上了事件核对；原生查询次数只做诊断。另外补了 4 个缺省配置场景，现在都已合成一条路径。全矩阵 2,280 格，既有格的判定不变。**待办**：`values/symbolic-bitwidth-abstract` 仍期望合并后有 4 组，理由是抽象调用事件的位宽不同、不能逐臂加守卫。按“全部能合并”原则应改为 1 组，抽象调用事件也带守卫，等 value-split51 第二轮之后一起处理。[报告](agents/path_merge_calibration_20261128/result-tests-fix56.md) |
| 内部优化开关 `incremental_choice_dag`、`coi_query_slicing` 的去留（方案 4.2 遗留问题，主线缺省为关） | **进行中** `switch-eval57`（sol）：先读代码确认开与关语义等价，再在同一台机器上对比开关开、关两种情况（冻结 SD／LOAD 跑 600 秒，5 个 clause 跑 120 秒，加全矩阵）。收益 ≥10% 且语义一致，就缺省打开并删掉开关；否则连实现一起删。[简报](agents/path_merge_calibration_20261128/brief-switch-eval57.md) |
| 重审被判“无效”而没合入的优化（用户 12-01 要求：先按原理分三级，不确定的用多个正确指标重审，不能凭单一指标定案） | **进行中** `reassess58`（astra，只读）：fn-memo、anchor-first-bound、本段先反证、amo-queries47、native-share15-pmp-draft、clint-load18-atomic，以及“已决定不做”的各项；核对当初用的判据是否有偏差，对“不确定”的项给出重测方案。[简报](agents/path_merge_calibration_20261128/brief-reassess58.md) |
| 方案 4.3–4.4：两条具体化路径共用交付代码，`try_region` 按阶段拆分 | 随 `value-split51` 等改动顺手抽取，不单独派任务 |

三个实现任务和测试任务都改执行器或测试目录，按完成先后依次 rebase、合入；测试任务的场景是实现任务的最终验收。

### 主题 E：其余 clause 的卡点

| 措施 | 状态 |
| --- | --- |
| 向量密码 5 项回退：VAESEM、VAESKF1／2、VSHA2MS_VV、ZVKSHA2TYPE，从 60–107 秒变成超过 120 秒 | 第一轮 **已合入** isla `084beb2f`。根因是我们自己的循环拆片：`918de317` 按起点×上界拆片后，入口查询从 7 次涨到 740 次；`9a5aebd3` 按轮数分组后，片内下标仍是符号值。修法是固定同轮数片里控制量的公共高位。五项改为 150–455 秒写出完整 DAG，VAESDM 首次在 353 秒写出完整 DAG；全矩阵 1,860 格通过。仍比 `d995a40c` 慢 2–6 倍。**进行中**第二轮：入口组合查询批量化（约 2,675 次）；二分 `465e5a93` 之前的求解器准备开销。[报告](agents/path_merge_calibration_20261128/result-crypto-regress50.md) |
| 30 个有上界的循环证不出有限域（`read_vreg_seg`、`process_v*seg`、`vmem_*_addr` 等） | 第一轮 `loop-domain50` 已交付，**待合入**。做法：整数控制量复用结构上界、前缀里的有符号区间、带守卫等式；延后区域保留带守卫的候选，交给出口认证。效果：未证成站点 26→10（按 clause 计 46→15），全矩阵 1,872 格通过；VCPOP_V 在 107 秒写出完整 DAG。回退：VMVRTYPE 同机 20→66 秒。与 crypto 的 `loop_control` 改动有测试冲突，未合入。**进行中**第二轮：rebase 并解决冲突、修 VMVRTYPE 回退、补剩余站点。[报告](agents/path_merge_calibration_20261128/result-loop-domain50.md) |
| STORECON、VLXSEGTYPE、VSXSEGTYPE、VLRETYPE 内存超过 16 GiB（`pmpReadAddrReg`、`pt_walk`） | 诊断完成 `pmp-rss50`：内存主要花在两处，一是多个活动求解器的 Z3 原生分配（7.6 GiB），二是未发布的事务事件和守卫（数百万条，约 3 GiB）。VLXSEGTYPE、VSXSEGTYPE 有 176 个任务、144 个排队，根子在分叉没合并。候选修法（共享事务守卫的公共子树、辅助求解器批量装入稳定前缀）预计各省约 1 GiB，不到一个数量级。等“全部能合并”合入后重测，再决定做不做。[报告](agents/path_merge_calibration_20261128/result-pmp-rss50.md) |
| 浮点向量 12 类到限（`fp_ge`、`riscv_f32_symbolic_bits`、`accrue_fflags`、`riscv_f64_result_bits` 等） | 第一轮 **已合入** isla `f2716604`：有限域上界按共享 ITE 值臂做记忆（值臂访问 12,285→36），4 条转为完整 DAG：VFWCVTBF16 27 秒，RFWVVTYPE 457 秒，FVVMTYPE 503 秒，FWVVMATYPE 595 秒。仍到限 8 条，剩余开销在逐元素的出口义务重放、单锚点候选排除，以及 `read_vreg_extra` 有限域缺口（与 `loop-domain50` 相关）。[报告](agents/path_merge_calibration_20261128/result-vec-fp54.md) |
| AMO：`checked_mem_read@13` 前缀组认证和 `translateAddr` 标签分支的长查询 | `amo-witness52` 的通用改进 **已合入** isla `e7d670cd`：前缀组认证复用局部反证和组合见证；汇合处的标签分支交给区域出口认证。MMIO 前缀查询 9,948→6,128 线程秒，AMO 仍然到限（164 条未完成）。根因已查明：MMIO 的 30 次长查询全是 Sat，靠反证省不了时间，需要能在完整前提上验真的见证，现有 4 个模型都验不过。暂缓，等“全部能合并”合入后重测。[报告](agents/path_merge_calibration_20261128/result-amo-witness52.md) |
| 7 项 Sail 断言出错：VLSEGTYPE、VLSSEGTYPE、VLSEGFFTYPE、VSSEGTYPE、VSSSEGTYPE、VFWMACCBF16_VF、VVTYPE | **已查清** `sail-assert55`：7 项都是合法前态下可达的 Sail 错误叶（分段访存、BF16 的断言先于非法指令检查；`VVTYPE` 多读了一组寄存器），Isla 无缺陷，配置不改。筛查脚本把错误叶算作“出错”，口径待改：错误叶是合法终态，按是否到限、是否有未完成路径归类。三项分段 load 未完成，归 `loop-domain50`。[报告](agents/path_merge_calibration_20261128/result-sail-assert55.md) |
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
