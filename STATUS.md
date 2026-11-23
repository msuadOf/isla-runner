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

**当前结论（2026-11-23）**：父仓 `cc94d846` 指向 Isla `0c087238`（含撤回提交 `c5fcb93a`）。LOAD、STORE 都尚未在两小时内生成无未完成路径的完整 DAG。T64 长根均从 `translateAddrWithPBMT@13` 进入 `pt_walk`→`pmpCheck`；两份 astra 审查（[pmpCheck](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-pmp.md)、[通用能力](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-capability.md)）指出：单次 64 项扫描能汇合；长根主要卡在 `pt_walk` 递归越过模型上界（同一父链出现 6 组 `@535` 祖先，合法最多 5 次 PTE 读取），PMP 退出记录按轮数 Θ(N²) 增长；内存几十 GiB 缺堆采样归因。 [长根](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-roots.md)

**已合入**：NA4 前态约束、有限域 `%i→%i64` 精确跳过、保守端点和 `get_X` 的出口义务、样本缺前态字段修复、嵌套 `solver_unknown` 局部化、范围义务测试断言修复（`fix/dedup-test-20261123`，待提交合并）。缺省关闭且无完整 DAG／judge 结论的：`prefix_compact`、`arms_as_tasks`（含嵌套扩展，180 秒探针 38 领取／19 导入，长根仍卡住，利用率未升）。**`root_cert_split` 已撤回**（`c5fcb93a`）：审查指出 `region_engine.rs` 的分治在义务为 Sat/Unknown 时仍从出口继续，会吞掉错误域，且无收益证据。 [逐次结果](docs/RESULTS.md)

**排期（2026-11-23，按 advisor 意见）**：

- [ ] P-A `pt_walk` 越过上界：先诊断 `level > 0` 为何没判死并修复（Codex astra，`perf/ptwalk-bound-20261123`，进行中）；验收＝合法第 5 次读保留、level=0 错误叶保留、第 6 次消失，不得用深度上限。 [简报](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-ptwalk-bound.md)
- [ ] P-B `prefix_compact` 小修：`range(0,start)` 保活原整段 Arc、`exit_ids`/`previous_ids` 未随压缩重建。
- [ ] P-C 只读首匹配循环的有序汇合（O(N) 定义，缺省关，astra）。
- [ ] P-D 堆采样短探针：归因 RSS 几十 GiB 的构成。
- [ ] 缺 `mip` 样本回放：样本与缓存不配对，已改为同缓存导出样本再删 `mip` 的做法（sol，进行中）。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md)
- [ ] 降级：P4 后续、P5（待 P-A 让长根可完成）；有状态内存回调在合并里丢状态（待办，当前负载不触发）。

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 缺失样例前态修复已使省略字段按无约束处理；31 项样本相关测试和 release 构建通过。long11 B-retry 输入确实缺少 `mip`，但实际回放在缓存读回／校验后被 scheduler 的 32 GiB RSS 限额终止，`report.json` 缺失、judge 输出为 0，接纳结论仍未测。v2 调用点探针已完成：`other` 占互斥时间 99.8445%，但没有结构相等命中证据，不承诺去重收益。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md) · [探针](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)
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
