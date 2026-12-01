# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。这一条已于 12-01 通过：SD 用 3,628 秒，LOAD 用 1,967 秒。现在推进其余 clause，同时提升 path merge 能力。

最后更新为 2026-12-01 下午。T1 已通过验收，12-01 当天合入的 9 项和已结束的任务移入[12 月 1 日归档](agents/status-history-20261201.md)。更早的核销见[11 月 30 日归档](agents/status-history-20261130.md)、[11 月 29 日归档](agents/status-history-20261129.md)、[11 月 28 日归档](agents/status-history-20261128.md)、[11 月 24 日归档](agents/status-history-20261124.md)和[11 月 18 日归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | **SD／LOAD 两小时验收已通过**（isla `d77c384c`）。现在推进其余 clause：重筛结果为 345 项中完成 217。在跑 8 个 Codex 会话，内容分三块：段增长、path merge 全部能合并、各类 clause 卡点 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | 已审查并合入 isarch `be425348`（本机、4090 各 5 份实机对照全部 agree；[报告](agents/rust_testcase_20261112/report-review-port.md)）；随机填值已合入 `5a800d56` | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**目标**：前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG；之后推进其余 345 个 clause。

**现状**：
- **SD／LOAD 两小时验收已通过**（isla `d77c384c`：SD 3,628 秒，LOAD 1,967 秒）。合入 `281b06ac` 之后，同机复跑 SD 1,853 秒、LOAD 2,163 秒，仍是完整 DAG。
- **其余 clause**：最近一轮全量短档在 `9a5aebd3` 上跑，345 项中 217 项完成。其后合入了浮点向量、向量密码、VAESDM 等修复，待重筛。
- **12-01 已完成的项**见[归档](agents/status-history-20261201.md)。
- **在跑的 Codex 会话**：stack-overflow63、screen4-panics63（均为受限模式）。

### 主题 A：后续 segment 越跑越慢（R10）

- **验收**：同一 slice 里，每个后续 segment 的 translate 和写侧／读侧 PMP 耗时不超过首段的 1.5 倍。
- **现状**：合入 `281b06ac` 后，第八段是首段的 2.13（SD）／2.25（LOAD）倍。剩余差额分散在原生化简、构图、定义投影和寄存器读回几处。[报告](agents/path_merge_calibration_20261128/result-seg-growth54.md)

| 措施 | 状态 |
| --- | --- |
| 第二轮：剩余差额逐项计时，挑能降一个数量级的点 | 待派：等主题 B 的实现合入后再测，合并能力变化会影响各段的工作量 |
| 片间并行（四片交给多个 worker） | 暂缓：需要先扩展区域事务的多前沿交付协议 |

### 主题 B：path merge 全部能合并，以及回归判据

- **原则**（用户 12-01 确认）：
  - 合并的价值在于续接只推演一次，公式变大不是拒绝合并的理由；
  - 不比较读写次序时，读写只是带守卫的状态更新；
  - 形状或作用域不同，靠移动汇合点解决；
  - 需要具体值，就按值局部拆开再合回；
  - 字符串可以是符号值。

  参考：[方案](agents/path_merge_calibration_20261128/plan-merge-everything.md) · [能力定义 M1–M8](agents/path_merge_calibration_20261128/merge-everything/capability.md) · [失败原因 catalog](agents/path_merge_calibration_20261128/merge-failure-catalog.md)
- **判据口径**（用户 12-01 确认）：
  - 期望必须精确、写死，与实现无关；
  - 按语义是否等价来比较，语义上无关的次序不比；
  - 预期的汇合点要实际观测，和期望对不上就报错。
- **现状**：isarch 全矩阵 196 个场景、2,352 格全部 PASS，没有待实现，也没有 FAIL。

| 措施 | 状态 |
| --- | --- |
| M1–M3：汇合点后移与作用域，以及符号断言吞掉正常路径的主线缺陷 | **已合入** isla `7a2b79ab`，随 value-split51 分支一起合入。终止臂单独交付；引用和 union 载荷推迟到最后一次使用后再汇合；符号断言默认按真假守卫分流，isarch 主路径也生效；读事件按实际次数保存。join-relocate51 第二轮在补写报告。[报告](agents/path_merge_calibration_20261128/result-join-relocate51.md) |
| M5–M6：按值局部拆分与符号字符串 | **已合入** isla `7a2b79ab`。全矩阵 2,304 格全部 PASS，原来的 28 个 FAIL 和 148 个待实现全部转绿。CSRImm、CSRReg 分别在 68、60 秒写出完整 DAG（之前到限）；RIVVTYPE 的 RetryOperand 336→0。`prefix-kept-after-midregion-failure` 由 Claude 改为一条路径，因为格式化不再拒绝。还没解决的：VSXSEGTYPE 的 RetryOperand 32 次和 UnknownFiniteDomain 32 次；FVVTYPE、FVFMTYPE 在掩码写回处有约 200 次 RetryOperand；VLSEGTYPE 的 IncompatibleState。[报告](agents/path_merge_calibration_20261128/result-value-split51.md) |
| 汇合点探针，以及全部场景的判据精确化 | **已合入** isla `6bd6abcb`（join-probes59，加 Astra 整体审查后的修正）：共 267 个探针，每个在模型里只有一个调用点；有限输入的 1,981 行逐输入期望全部穷举；按语义等价比较（被写字节按数据和属性的先后比，无关次序不比）；终态逐输入核对；内部指标只作诊断。195 个场景 2,340 格：2,292 PASS、48 待实现、0 FAIL。[探针](agents/path_merge_calibration_20261128/result-join-probes59.md) · [审查](agents/path_merge_calibration_20261128/result-tests-review61.md) |
| 内层汇合时机：探针查出 6 个场景的内层仍分开执行 | **已合入** isla `960d5d7a`（`inner-join62`）：四处内层汇合提前，分别是变宽读取后、透明包装前的普通返回、抽象调用出口（事件带守卫）、循环的共同正常出口。全矩阵 2,340 格全部 PASS；冻结 SD／LOAD 600 秒内，到达最大共同访存区域分别早 8.8 秒和 64 秒。[报告](agents/path_merge_calibration_20261128/result-inner-join62.md) |
| 内部优化开关 `incremental_choice_dag`、`coi_query_slicing` 的去留 | **已了结**：两个开关连同实现一起删除，isla `44d18864`。同机四种组合对照下，段进度、完整 clause 墙钟、峰值 RSS 都没有持续达到 10% 的改善；全矩阵四种组合逐格一致。旧字段和旧参数直接报错，不保留兼容。[报告](agents/path_merge_calibration_20261128/result-switch-eval57.md) |
| 重审被判“无效”而没合入的优化 | **基本了结**（`reassess58` 原理分级，`remeasure60` 多指标重测）：
- 原理上有效的 3 项：主线已有等价实现；L18 的 32 种输入已补回。
- 原理上无效的 3 项：丢弃。
- fn-memo：丢弃。跨入口可复用的调用只占 CPU 的 0.036%，低于 1% 的门槛。
- anchor-first-bound：丢弃。同一工作量下耗时 +57%，RSS +9%，未完成路径 5→6，路径签名不一致，延后模式还会崩溃。
- amo-queries47：暂无结论。现场 3 条 MMIO 查询两种策略都未决，限时又不同，不能比。等 AMO 重测时一并判定。
[重审](agents/path_merge_calibration_20261128/result-reassess58.md) · [重测](agents/path_merge_calibration_20261128/result-remeasure60.md) |
| 方案 4.3–4.4：具体化交付代码共用、`try_region` 按阶段拆分 | 随 value-split51 等改动顺手抽取，不单独派任务 |



### 主题 E：其余 clause 的卡点

| 措施 | 状态 |
| --- | --- |
| 向量密码 5 项比 `d995a40c` 慢（第一轮已合入，五项都能写出完整 DAG） | 第三轮 **不合入**。分层读取把寄存器选择深度从 31 降到 5，同一轮次的耗时降了约 20–40%（VAESKF1 106→66 秒），但峰值 RSS 上升（VAESEM 3.1 倍）。完成性仍是 0/5，而 `d995a40c` 在 300 秒档是 5/5。入口批量认证没有收益，丢弃。根因：`set_V_bits` 放行合并后，每一轮的写回都叠在上一轮的选择链上，ITE 嵌套深达上千层；旧版靠分叉让下标保持具体值。待定：把向量寄存器组下标当作控制量按值拆片（只拆下标，数据仍合并），需要和用户讨论。[报告](agents/path_merge_calibration_20261128/result-crypto-regress50.md) |
| 有上界的循环证不出有限域 | **已合入** isla `e91f33ee`（`loop-domain50` 三轮）：结构上界、前缀区间、多输入联合投影（宽度 × 地址尾零数），延后区域保留带守卫的拆片。VLXSEGTYPE 分段入口的未证成从 11 降到 0，VLSEGTYPE、VSSSEGTYPE 转为可拆片。VMVRTYPE 在新主线上没有回退：RSS 和原生查询都下降，同一进度点用时 9.25→8.54 秒。全矩阵 2,352 格全部 PASS。[报告](agents/path_merge_calibration_20261128/result-loop-domain50.md) |
| 浮点向量仍有 8 条到限（第一轮已合入 `f2716604`，4 条已转完整 DAG） | 剩余开销在逐元素出口义务重放、单锚点候选排除，以及 `read_vreg_extra` 有限域缺口。后者由 value-split51 处理；处理完再看是否需要第二轮 |
| STORECON、VLXSEGTYPE、VSXSEGTYPE、VLRETYPE 内存超过 16 GiB | 诊断完成：根子是分叉没合并（176 个任务）。等主题 B 合入后重测，再决定是否做"共享守卫子树"等修法（每项约省 1 GiB）。[报告](agents/path_merge_calibration_20261128/result-pmp-rss50.md) |
| AMO 仍到限 | 通用改进已合入 `e7d670cd`。MMIO 的 30 次长查询全部是 Sat，需要能在完整前提上验真的见证。等主题 B 合入后重测。[报告](agents/path_merge_calibration_20261128/result-amo-witness52.md) |
| 筛查口径：把错误叶算成“出错”（7 项向量断言都是可达的 Sail 错误叶，见 `sail-assert55`） | 待改：下一轮全量重筛时，错误叶按合法终态处理，出错只算执行错误、panic、保护终止 |
| 全量重筛 screen4（最新主线，新口径） | **已完成**：224 完成（+7）、76 到限、22 出错、23 无编码。16 项由到限转为完成（CSRImm、CSRReg 等）；9 项回退。出错 22 项都是执行器问题：13 项向量密码栈溢出，3 个 panic，2 个执行错误，3 个 `get_slice_int` 符号长度，1 个 RSS 超限。600 秒档里，VLXSEGTYPE、VSXSEGTYPE、VLRETYPE 撑满 600 秒，峰值 9–14 GiB，不再超过 16 GiB；AMO、STORECON 仍触发 16 GiB 保护。**进行中**（受限模式）：`stack-overflow63`（astra）把深 ITE 上的递归改为迭代；`screen4-panics63`（sol）修 panic、执行错误和符号长度。[报告](agents/path_merge_calibration_20261128/result-clause-screen4.md) |

### 主题 D：环境与维护

| 问题 | 状态 |
| --- | --- |
| Codex 会话历史库 | **已清理**：删除 6.5G 的 `thread_history_1.sqlite`，daemon 自动重建了新库（10M）；删除 183 个两天前的 rollout，`sessions` 3.9→3.3G。`logs_2.sqlite`（118M）被用户的 codex 命令行和 VS Code 插件占用，保留不动 |
| Codex 权限模式 | 受限模式已启用（`--worktree`）：只能写私有工作树、它的分支、`scheduler/runtime/`；Codex 无法自行合入主线。全权限模式（`--write`）保留，遇到问题时临时使用。三轮试点都通过。分支名自定，但须带目录前缀。旧 daemon 已停，续接故障随之消失 |
| 已合入旧分支清理 | **已完成**（用户 12-01 授权）：删除 20 个分支、14 个工作树；5 个被文档引用的证据目录先移到 `output/<工作树名>-evidence/`；`/data1` 可用空间 430→481G。`pin-shape13` 的工作树已损坏，只剩 `target`，直接删除了目录 |
| bisect36 探针工作树（detached，内容已 rebase 进 isarch） | 等用户处理：auto-mode 分类器拦下了删除命令 |
| `/data1` 用户配额（btrfs qgroup） | `df` 显示有空间也可能已经写不进；要用实际写入来探测。12-01 09:00–09:20 写满期间的数据，各任务已复核 |
| isla 仓库锁冲突 | 合入前先等锁；或者核对工作区与分支一致后，用 `commit-tree` 生成双亲合并提交 |
| 随机填值的变异、反馈、路径身份改动 | 留在 `.worktree/isla-randfill-20261112`，待定 |
| T2 读回 LOAD 缓存的对接 | 用户与 T2 直接沟通，不向主 agent 汇报 |

协作规则（一律用 git worktree、提交说明的格式与粒度、合入用 `--no-ff` 并概括 diff、计划编号不进代码与提交）已写入 [GIT.md](GIT.md) 和 [USE_CODEX.md](USE_CODEX.md)。

### 已决定不做（12-01 经 `reassess58` 原理重审、`remeasure60` 多指标重测确认）

- 单指令内旁路 `tlb`、非对齐"至多双页分解"：要改 Sail 模型或平台配置，不做。
- `concrete_length` 负缓存：同世代内重复 0 次。
- 锚点"首个上界即停"：多指标重测都变差，延后模式下还会崩溃。
- 回边后"本段先反证"：每窗只结清 35 次。同类思路后来以断言水位的做法合入了（`281b06ac`）。
- 汇合与发布的全量扫描：实测四处合计占 CPU 不到 0.04%。
- `F_MADD_TYPE_D` 位域见证：没有减少慢查询，已撤回。
- AMO "完整快照新建求解器"：暂无结论，等 AMO 重测时一并判定。
- 只读函数记忆化（fn-memo）：跨入口可复用的调用只占 CPU 的 0.036%。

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
