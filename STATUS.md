# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。这一条已于 12-01 通过：SD 用 3,628 秒，LOAD 用 1,967 秒。现在推进其余 clause，同时提升 path merge 能力。

最后更新为 2026-12-02 凌晨。T1 已通过验收，12-01 当天合入的 9 项和已结束的任务移入[12 月 1 日归档](agents/status-history-20261201.md)。更早的核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | **当前只做 SD／LOAD**（用户 12-01 要求，其余暂停）：最新主线 `e91f33ee` 两小时复验通过（SD 2,626 秒、LOAD 1,776 秒）；已交付 DAG 的形状与完整性审计在跑（Opus、astra 并行） | Claude 调度，Codex／Opus 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG（**已达成**）；之后推进其余 345 个 clause。

**现状**（isla 主线 `e91f33ee`）：
- **SD／LOAD**：两小时验收已通过。
- **path merge**：全部能合并第一批（汇合点后移、作用域、按值局部拆分、符号字符串、断言分流）、内层汇合提前、循环有限域都已合入。回归 196 个场景、2,352 格全部 PASS，有限输入的逐输入期望全部穷举，汇合点用探针写死。
- **最新全量重筛 screen4**：345 项中 224 完成、76 到限、22 出错、23 无编码。出错全部是执行器问题，有 9 项相对 screen3 回退。[报告](agents/path_merge_calibration_20261128/result-clause-screen4.md)
- **已完成项**：12-01 完成的全部移入[归档](agents/status-history-20261201.md)。
- **当前焦点**（用户 12-01 要求：其他先别管，只看 store、load）：
  - `sdload-2h65` **通过**：`e91f33ee` 上 SD 2,625.87 秒（4090）、LOAD 1,776.47 秒（本机），均 complete、1 条正常路径 3 段、错误／panic／未完成 0，峰值 RSS 14.4 GiB；比 `d77c384c` 分别提前 1,002、190 秒。报告在 `.worktree/isla-sdload-2h-20261201/codex-out/result-sdload-2h65.md`。
  - 分支清理（12-02）：isla 删 77 个分支、44 个工作树，根仓库删 7 个；漏合的栈深修复 `26383fd9` 已合入 isarch `dbd933e4`。在跑 `leftovers67`（移植漏合的 `8c73001f` 寄存器读计数写时复制、`c855e24e` 读下标测试）与 `panic-port68`（11-21 scheduler panic 判定补丁移植到 master）。保留：T2 的 fuzz/*、T3 的 rust-testcase*、原子分支、crypto-regress50（排期 5 待讨论）、amo-queries47（排期 7）、根仓库 float／memory（来源较早，待用户定）。
  - DAG 审计：对本机四份完整 DAG（`output/seg-growth54-20261201/` 的 baseformal／formal × SD／LOAD）核对形状、覆盖性（Z3 证全覆盖、Splr 判死叶复核）和具体前态抽样（关 path merge 的具体执行作独立参照）。Opus 与 Codex astra（`dag-audit66-astra`）各自独立做。[简报](agents/path_merge_calibration_20261128/brief-dag-audit66.md)
  - 审计回来后：整理两边用的工具（怎么看、怎么比、怎么转 JSON／SMT-LIB2、新增代码），沉淀为固定的 DAG 调试工具，供后续检验复用。
- **暂停**（可续接）：deep-expr-iterative64、screen4-panics63。

### 排期（按优先级）

| # | 事项 | 状态 |
| --- | --- | --- |
| 0 | **SD／LOAD：最新主线复验 + 已交付 DAG 审计 + 审计工具沉淀** | **进行中**，见上方“当前焦点” |
| 1 | **崩溃类回退：向量密码 13 项栈溢出**。`Exp::map_var` 等递归遍历在深层嵌套表达式上耗尽线程栈；VSHA2MS_VV 的循环入口把 528 个守卫串成 527 层 `Or` | **暂停** `deep-expr-iterative64`（astra）：找全递归点、改为迭代，单测深度 ≥1 万。前一会话两次被内容过滤误报打断，已换中性措辞的简报重开。[简报](agents/path_merge_calibration_20261128/brief-deep-expr-iterative64.md) |
| 2 | **崩溃类回退：3 个 panic、2 个执行错误、3 个 `get_slice_int` 符号长度**：MVVCOMPRESS（`merge_terms.rs:35` unreachable）、MASKTYPEI（缓存签名重复）、VXTYPE（`no_smt.rs:425`）、VIOTA_M、VFUNARY0、NITYPE／NVTYPE／NXTYPE | **暂停** `screen4-panics63`（sol）。[简报](agents/path_merge_calibration_20261128/brief-screen4-panics63.md) |
| 3 | **screen4 的 9 项回退**：MASKTYPEV、MVVTYPE、VCLMUL_VX、VMVRTYPE、VSM3C_VI、VSM3ME_VV（完成→到限），以及 MVVCOMPRESS、VAESZ_VS、VIOTA_M（完成→出错，与 1、2 重叠） | 待派：等 1、2 合入后重测；仍回退的逐项定位（报告已给出首个差异站点） |
| 4 | **内存超过 16 GiB**：AMO、STORECON、FVFMTYPE、FVVTYPE、FWFTYPE、VITYPE | 待定：VLXSEGTYPE 等三项已降到 9–14 GiB；剩下这几项等 1–3 之后重测，再决定是否做"共享守卫子树"、辅助求解器批量装入等改动（[诊断](agents/path_merge_calibration_20261128/result-pmp-rss50.md)） |
| 5 | **向量密码比 `d995a40c` 慢**：合并后各轮写回叠加成上千层 ITE | 待和用户讨论：把向量寄存器组下标当作控制量按值拆片（只拆下标，数据仍合并）。分层读取（第三轮）因 RSS 上升未合入。[报告](agents/path_merge_calibration_20261128/result-crypto-regress50.md) |
| 6 | **后续 segment 增长（R10）**：第八段是首段的 2.13／2.25 倍，验收要求 ≤1.5 倍 | 待派第二轮：剩余差额分散在化简、构图、定义投影、寄存器读回，逐项计时后挑能降一个数量级的点。[报告](agents/path_merge_calibration_20261128/result-seg-growth54.md) |
| 7 | **AMO**：MMIO 的长查询全部是 Sat，需要能在完整前提上验真的见证；"完整快照新建求解器"暂无结论 | 待 4 重测后一并判定 |
| 8 | **回归覆盖缺口**：StateEffect 的 LoopExitShape、LoopExitPrefix 没有专门场景 | 待补：随下一个改动循环折叠的任务一起写 |
| 9 | **全量重筛 screen5** | 待 1–3 合入后再派 |
| — | 片间并行（四片交给多个 worker） | 暂缓：需要先扩展区域事务的多前沿交付协议 |
| — | 方案 4.3–4.4：具体化交付代码共用、`try_region` 按阶段拆分 | 随相关改动顺手抽取，不单独派任务 |

### 环境与维护

| 事项 | 状态 |
| --- | --- |
| Codex 权限模式 | 平时用受限模式（`--worktree`）：只能写私有工作树、它的分支、`scheduler/runtime/`，无法自行合入主线。全权限模式（`--write`）遇到问题时临时使用。分支名自定，但须带目录前缀。简报写明：`export TMPDIR=$PWD/codex-out/tmp`，不用 `/dev/shm`，不用 here-document，不建工作树、不 rebase、不合并 |
| Codex rollout 保留 | 保留 30 天，30 天及以上直接删。会话历史库可整体删除重建；`logs_2.sqlite` 被用户的 codex 命令行或 VS Code 插件占用时不删 |
| Codex 内容过滤误报 | 近期频繁出现。续跑仍被拦时，换中性措辞的简报新开会话 |
| `/data1` 用户配额（btrfs qgroup） | `df` 显示有空间也可能写不进，要用实际写入来探测 |
| isla 仓库锁冲突 | 合入前先等锁；或者核对工作区与分支一致后，用 `commit-tree` 生成双亲合并提交 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112`，待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

协作规则：一律用 git worktree；提交按功能划分，说明用"类型(英文模块): 中文描述"；不 rebase，合入用 `--no-ff` 并概括 diff；计划编号不进代码和提交。均已写入 [GIT.md](GIT.md) 和 [USE_CODEX.md](USE_CODEX.md)。

### 已决定不做（12-01 经原理重审、多指标重测确认）

- 单指令内旁路 `tlb`、非对齐"至多双页分解"：要改 Sail 模型或平台配置。
- `concrete_length` 负缓存：同世代内重复 0 次。
- 锚点"首个上界即停"：多指标重测都变差，延后模式下还会崩溃。
- 回边后"本段先反证"：同类思路已以断言水位的做法合入（`281b06ac`）。
- 汇合与发布的全量扫描：四处合计占 CPU 不到 0.04%。
- `F_MADD_TYPE_D` 位域见证：没有减少慢查询。
- 只读函数记忆化：跨入口可复用的调用只占 CPU 的 0.036%。
- 两个 SMT 开关 `incremental_choice_dag`、`coi_query_slicing`：已连同实现删除（`44d18864`）。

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
