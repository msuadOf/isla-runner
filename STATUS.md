# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-23。旧看板见[整理前的完整归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | 目标为 347 个 clause 各在 2 小时内完整结束，先攻克全符号 LOAD／STORE，再按新前态复验历史 314/347 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | L1／L2／L3 候选已交付，待统一审查 | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

**LOAD、STORE 均未生成完整 DAG。** LOAD 的 1800 秒读长探针中，七个原始长根已汇合，保留 11 条已认证正常终态。三个后继在 `sail_mem_read@78` 因有限域候选不足而拒绝，65 个候选读长中有 36 个尚无法排除的越界值。另两个后继根在 `set_X@31` 受延后或无 SMT 模式限制而整根回滚。上轮 600 秒 STORE 探针的四个原始长根均在 550 秒内汇合。 [LOAD](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md) · [STORE](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md)

**原生 Z3 分支查询已成为部分后段窗口的主要开销。** STORE 在 450–570 秒的 21 条活跃栈中有 17 条位于原生 Z3 检查。早期错误叶回放版 LOAD 在 750 秒后有 108／219 条位于原生分支查询，另有 28 条位于终态认证。最新 LOAD 在 1650–1770 秒的末窗仍以有限域推导为主，750 秒后的分账待按当前版本核实。 [STORE 采样](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md#store-基线) · [早期 LOAD](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-replay.md) · [最新 LOAD](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md#末窗热点)

**已合入 Isla isarch。** 以下编号为父仓 gitlink 提交。

- 有限域优化依次覆盖切片边界的相关断言复用（`ddc95c13`，`pt_walk@516` 切片中位 7.3 → 0.3 秒）、`zeros(shift)`（`a6d26f64`）、`zero_extend`（`f885c787`）、CLINT 宽度转换（`9d7f34e3`）与 RAM 读字节数联合推导（`762c83ff`）。 [逐次验证](docs/RESULTS.md)
- 错误叶认证增量回放（`f4eab5a8`）减少 98.31% 的 SMT 回放事件。该轮 LOAD 七个原始长根全部汇合，提交各耗 95–133 秒，最后一根约在 738 秒汇合。STORE 四根 550 秒内汇合的数据来自随后的 STORE 基线。 [LOAD 回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-replay.md) · [STORE 基线](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md#store-基线)
- 拒绝原因分类（`a5919a5c`、`830d71ed`）区分有限域候选不足、Z3 超时、Z3 资源耗尽、Z3 未判定、延后或无 SMT 模式限制及路径墙钟到限。部分提交由各类 `partial_commit_*` 开关控制，旧组合开关报错。根出口已证不可满足时另记回滚原因。 [初版分类](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-taxonomy.md) · [Z3 细分](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-split.md)
- P-F 循环折叠形状与历史释放（`fa45863f`）和 P-G 嵌套臂递归并行（`8756340a`）的开关默认关闭。P-F 的 N=16 嵌套扫描夹具将记录槽从 641 降到 3，600 秒 LOAD 未见内存收益。P-G 小夹具中位耗时增加约 26–27%，LOAD 长根收益待测。 [P-F](.worktree/isla-loop-shapes-20261123/result-loop-shapes.md) · [P-G](.worktree/isla-nested-parallel-20261123/result-nested-parallel.md)

**JSON 原因名已在独立候选验证。** 新输出直接使用 Rust 变体名，例如 `UnknownFiniteDomain`。候选待合入，scheduler 须与新输出一并切换。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-json-reason-names.md)

**设计决定。** 同类原语一次性接入统一具体化入口，有限域事实随推演臂增量维护。拒绝按原因细分，超时与资源耗尽归入执行限额。Carbon 设计中的数字未全部核实，实测以各结果报告为准。 [通用机制](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md) · [定长汇合](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-fixedwidth-1.md) · [算法计划](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1-plan.md)

### 剩余待办

1. [ ] **进行中。** Astra 在 `perf/stage1-resolver-20261123` 实施阶段 1 的统一具体化入口与随臂增量有限域，在 `perf/stage1b-pe-poison-20261123` 实施阶段 1b 的 P-E 局部化拒绝与构造子内 `Poison` 合并。 [阶段 1](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-stage1-resolver.md) · [阶段 1b](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-stage1-pe-poison.md)
2. [ ] JSON 拒绝原因进一步按 `indeterminate`、`limit`、`unsupported`、`merge_incompatible`、`retry`、`semantic` 分类，待用户确认后派发。 [分类排期](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-docs-sync-1123.md)
3. [ ] 阶段 2 让 `consumer_continuation` 穿过纯包装调用，在变长临时值用完后恢复定长汇合。 [设计](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-fixedwidth-1.md)
4. [ ] 阶段 3 实施 `IncrementalChoiceDag` 和根出口相关约束切片，降低原生 Z3 分支查询开销。 [设计](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md)
5. [ ] 阶段 4 放宽嵌套并行，支持嵌套臂携带 `Def::Assert` 并设置任务粒度门槛，并行完成提交期认证。分别在 LOAD 上实测 P-G 和 P-F 开关。 [设计](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md)
6. [ ] LOAD、STORE 均生成完整 DAG 后，将探针由 1800 秒升至 3600 秒，再验证其余 345 个 clause，按需推进 `SymBits` 表示（路线 A）。 [路线 A](agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-fixedwidth-1.md)
7. [ ] 低优先级处理有状态内存回调在合并时丢失状态的问题。 [能力审查](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-capability.md)

早期探针、已撤回的 `root_cert_split` 和 long11 的 `mip` 配对回放见 [历史验证](docs/RESULTS.md) 与 [议题记录](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失前态修复的 31 项样本相关测试和 release 构建通过。long11 配对回放已验证省略 `mip` 可被接纳，期望后态的 `mip` 仍需由其余输入与路径约束确定。v2 调用点探针的 `other` 占互斥时间 99.8445%，缺少结构相等命中证据。 [配对回放](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- L1 已在 Rust 生成汇编和 ELF。L2／L3 候选已实现启动 emu 和三方判定，本机与 4090 各 10 份实机对照通过。`.worktree/isla-testcase-20261112` 中为未提交候选，待与随机填值一起审查。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

## scheduler

会话节点分配已在独立分支 `feat/scheduler-sessions-20261119` 完成验收。 [专题](agents/scheduler_sessions_20261119/status.md)

默认节点顺序为 4090、本机、preston。定位探针用 T32，从 30 秒或 1–2 分钟起步，程序与调度外限见实验规矩。 [AGENTS.md](AGENTS.md)

已合入：热交接（父仓 `62408cf5`，2026-11-18），可在不打断在途任务的情况下切换 controller、driver、daemon。 [交接报告][handover]

### scheduler 网络恢复候选

已合入：网络恢复、配置热重载与动态 CPU 准入（父仓 `f9e0dd55`，2026-11-12）。 [验证结果](docs/RESULTS.md#2026-11-12-scheduler-网络恢复独立候选)

### scheduler 单任务内存保护

已合入：单任务 RSS／scope 内存保护（父仓 `fdfbf6ca`，2026-11-13）。 [验证结果](docs/RESULTS.md#2026-11-13-scheduler-单任务内存保护)

### scheduler 分派跳过不可达节点

已合入：分派跳过不可达节点（父仓 `e8917716`，2026-11-15）。 [状态](agents/sched_skip_unreachable/status.md)

已合入：队列项支持节点白名单 `nodes`（父仓 `a14ed548`，2026-11-16）。 [交付][nodepin]

## 普通非对齐访问（2026-11-15，已合入本地主线）

已合入：普通非对齐及 PBMT 支持（Sail-RISC-V `bddb0d29`、Isla `8799be8e`）。 [合入报告][misaligned]

### 延迟 Z3 作用域候选待办（2026-11-17 原候选）

已合入：延迟 Z3 作用域（Isla `caa1b084`、父仓 `d32c5a21`，2026-11-18，默认关闭）。 [报告][lazy]

## 合并历史共享候选（2026-11-18）

已合入：不可变的共享合并历史（Isla `bd10b9de`）、终态共享保存（`6ff879d5`）和联合体未激活槽合并（`fe60a503`，缺省关闭，父仓 `ee2f1a14`）。 [共享历史][shared] · [未激活槽][poison]

[long3]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑最新缺省
[slice-endpoints]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#切片端点的有限域组合枚举
[history]: agents/status-history-20261118.md
[baseline]: docs/baseline-314.md
[prestate]: agents/pathmerge_remote_20261110/prestate-concretization-audit.md
[t1-status]: agents/pathmerge_remote_20261110/status.md
[whole]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并限制全关后的整-clause-合并
[whole2]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#第二轮并入有限域枚举
[filter]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域内被过滤的模型异常臂
[nested]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-端到端内层合并失败不连累外层
[pma-search]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解
[workaround]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#workaround-目录删除
[flat]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第三轮续测与签收
[unify]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一
[timeout-brief]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-solver-timeout-dead.md
[config]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移
[flags]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#分段去重线环境变量改配置
[metric]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#进展指标重定
[reserved]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/sail-reserved-classify.md
[a1]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#去除限制-a1枚举与样本输出
[a2]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#去除限制-a2执行核心
[b]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#去除限制-b父仓库
[sail-test]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-sail-nested-tests.md
[fold]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠
[error-leaf]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子
[finite]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有限域符号量枚举
[finite-sync]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-同步-isarch-并取消有限域上限
[ctor]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退
[demand]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#按需求解
[values]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并具体值
[poison]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#联合体未激活槽合并与-register_sequence
[sail-revert]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原
[mutweights]: agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md
[ablation]: agents/fuzz_strategy_20261112/exp/ablation/status.md
[ablation-r5]: agents/fuzz_strategy_20261112/exp/ablation/result-b0-r5-observations.md
[t2-status]: agents/fuzz_strategy_20261112/status.md
[3e]: agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3e-result.md
[physmap]: agents/fuzz_strategy_20261112/exp/physmap/result.md
[pma]: agents/fuzz_strategy_20261112/exp/pma-target/status.md
[t3-report]: .worktree/isla-testcase-20261112/agents/rust_testcase_20261112/report-codex-l2l3.md
[handover]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#调度器热交接补完与验收
[nodepin]: agents/fuzz_strategy_20261112/exp/sched-nodepin/result.md
[misaligned]: agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-merge-result.md
[lazy]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域
[shared]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并历史共享


## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。
[sailnested]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-端到端内层合并失败不连累外层

[old-branches-decisions]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/old-branches-decisions.md
