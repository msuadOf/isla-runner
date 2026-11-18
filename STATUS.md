# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。目标仍未达成，原 IR 短测的整条根区域合并成功率为 0%，首发阻塞链见下文。

最后更新为 2026-11-18。旧看板见[整理前的完整归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | 目标为 347 个 clause 各在 2 小时内完整结束，先攻克全符号 LOAD／STORE，再按新前态复验历史 314/347 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 消融改为短档逐级加长，四臂比较仍待完成 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | L1／L2／L3 候选已交付，待统一审查 | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

- 前态保持全符号，仅允许在位字段级指定扩展启停，平台参数按香山取值。历史 314/347 来自含前态具体化的配置，33 项旧重跑已经取消。待核对基础配置和 clause 级覆盖、先试简单 clause，再复验未确认项和全量。 [前态审计][prestate] · [历史清单][baseline]
- 原 IR 短测的 LOAD／STORE 根成功为 0/15、0/4。首发依次推进：根准入 `state_effect`（延后调用效应检查）→ `privLevel_bits` 的 `internal_error`（有限域枚举及过滤）→ XLEN 无效编码（掩码切片推导）→ `translationMode` 的 `internal_error`（抛出处过滤）→ `satp_mode_width_forwards` 的 `exit match`（match 失败出口过滤）→ `translateAddr` PC 13 的 `smt_error`，仍待定位。开启 match 过滤后 6 个 LOAD 根到限未结束，已结束根为 0/9。 [整条根][whole] · [异常与 match 过滤][filter]
- 还原宽度写法的 IR 在访存调用内成功 LOAD 310/394、STORE 187/291。后代合并失败占根拒绝 28/84、27/104，首发为 `translateDataAddr` 的 `union_payload` 与 `clint_store` 的 `register_sequence`；局部化可挽回全部此类拒绝时，估计上界为 85.8%／73.5%。 [还原 IR 数据][whole2]
- 合并能力还有三项待安排：独立保留循环继续臂、允许根区域交付多个片段、承载受守卫的出口。旧分段去重及多条迭代分支的尖端已在 `isarch` 历史中，工作树清理前仍要核对队列。 [合并失败设计][nested] · [旧线归档][history]
- 完整 PMP 的 PMA 范围查询仍慢；离线等价改写已取得数据，在线收益待验证。 [查询拆解][pma-search]
- 已合入（11-18）：终态模型异常过滤 `dbfc6e70`、慢查询导出 `e2a2fe08`、resident 分批恢复 `f3621078`、无 SMT 及终态共享历史 `7a22eb73`（父仓）、区域默认不限深度且关闭步数预算 `220d30c1`、区域测试并行隔离 `966486b7`；共享区域核心与内层合并失败局部化 `0bc1af75`、联合体未激活槽合并 `fe60a503`、去除限制 A1/A2 `41321334`、SMT 等价改写 `bv_rewrite`（缺省关闭；PMA 查询中位耗时 LOAD 59.5→29.4 秒、STORE 62.8→31.9 秒，PMP=2 judge 通过）`77cc26fe`、过滤抛出处与 match 失败出口 `94250843`。 [验证记录](docs/RESULTS.md)

### 用户决议清单

| 决议 | 现状 | 指针 |
| --- | --- | --- |
| 探索限制缺省一律不设，只保留时间和内存 | 大部分已合入：workaround 目录（Sail `8b454ed1`、Isla `bebb68fd`）、A1 枚举/样本输出缺省不限（`4f3683ab`）、A2 执行核心与 DAG 入口缺省合并（`b8b3a026`）、B 父仓残留（父仓 `92a6fda8`）；仍待：有限域 64 上限（合入前去）、全面复核（找 10 个审计漏掉的）、Z3 超时策略 | [目录删除][workaround] · [A1 报告][a1] · [A2 报告][a2] · [B 报告][b] |
| 默认只比赋值关系，忽略寄存器和变量访问次序 | 进行中。`ordered_events` 已缺省为 `false`，主线目前由平铺组织者读取，统一任务补齐剩余行为 | [平铺合并][flat] |
| 平铺与递归共用区域策略，只切换组织者 | 进行中。共享核心已合入 Isla `0bc1af75`，缺省仍为递归 | [共享核心与续测][flat] |
| 内层合并失败只影响本汇合点 | 局部保留已合入。Sail 端到端测试（`test/property` 扩展）发现外层**不跨臂归并兼容片段**：S1 为 6 条（预期 2）、S3 9（预期 3）、S4 8（预期 2）、S5 6（预期 2）、S6 4（预期 2），语义全部通过，旧基线同样 6 条；测试分支并入最新 isarch 并加 XFAIL 标记中，缺口待实现 | [能力测试][nested] |
| 有无 Z3 共用逻辑 | 已合入 Isla `ef5e571b`，20 处判定下沉，候选帧复制保留模式选择 | [统一报告][unify] · [Isla 准则](isla/agents/guides.md) |
| 被过滤的模型异常在抛出处丢弃 | 已合入 Isla `94250843`（含 match 失败出口 `filter_match_failures`，缺省关闭；PMP=2 judge 通过）；越过后新阻塞 `translateAddr` pc13 的 `smt_error` 待查 | [抛出处过滤][filter] |
| Z3 超时则当前路径结束，进程最终以专用非零退出码退出，该批结果无效 | 进行中，Isla 与父仓各有工作树 | [任务简报][timeout-brief] |
| 合并配置归入 `[execution_limits.path_merge]`，求解配置归入 `[execution_limits.solver]`，旧字段报错 | 已合入 Isla `ae8db4b3`，父仓迁移见 `beef846f` | [配置报告][config] |
| 功能与实验配置走 TOML／CLI | 主线已落实本轮迁移，旧实验分支仍有 `ISLA_*` 开关，取舍见分支表 | [旧线开关迁移][flags] |
| 新任务使用 gpt-6.2-sol，简报写明实现与验收细节 | 已写入 `5d0a7cca`，早期会话按各自启动记录 | [派任务约定](USE_CODEX.md) |
| 性能候选合入前做 judge 语义签收 | 已定。性能以队列排空并写出摘要的墙钟为主；到限联合比较末段队列趋势、已结束根和根成功率，终态数用于解释运行情况 | [性能门][metric] |
| 保留值按手册分类 | 已定。明确非法按非法指令建模，未定义用断言，WARL 按手册合法化。Sail 分级候选待用户审核 | [分级报告][reserved] |
| 原子特性留在独立分支 | 已落实。父仓、Isla、Sail-RISC-V 的 `feat/atomic-20261115` 均独立保留待审 | [原子分支](#未合入分支) |
| 从 Git 历史清除 `.ir` | 未做。全部后台任务及队列结束后再统一安排，保留测试夹具 `ir_cache_assumption.ir` | [归档][history] |
| 清理目录前查 scheduler 队列引用 | 已落实保留决定。平铺工作树继续使用，清理前再查队列 | [平铺任务](#进行中的任务与待接纳的交付) |

### 进行中的任务与待接纳的交付

| 任务 | 分支／工作树 | 做什么 | 状态 | 报告章节 |
| --- | --- | --- | --- | --- |
| 平铺和递归统一 | `exp/flat-merge-20261118` · `.worktree/isla-flat-merge-20261118` | 共用策略及访问次序 | **统一版 `dc88afe0` 已验收**（`ordered_events` 缺省忽略、同一套测试两种组织者结果一致、两种 PMP=2 judge 通过、ITYPE 逐字节一致）；与最新 isarch 合并有冲突（`region_engine.rs`、`region_merge_tests.rs`），Codex `01a1ed86` 正在并入最新 isarch；之后接"汇合点按兼容性分组合并"（Sail S1 缺口） | [统一完成][flat] |
| 求解器超时 | Isla `perf/solver-timeout-dead-20261118` · `.worktree/isla-solver-timeout-dead-20261118`；父仓 `fix/solver-timeout-exit-code-20261118` · `.worktree/parent-solver-timeout-20261118` | 丢掉当前路径并传递专用退出码 | Codex 进行中，Isla 有未提交改动，父仓已有候选提交 | [任务简报][timeout-brief] |
| Sail 端到端：内层合并失败不连累外层 | `test/sail-nested-merge-20261118` · `.worktree/isla-sail-nested-tests-20261118` | `test/property` 框架扩展（`--expect-paths`/`--dump-paths`、多配置 `.opts`）及 S1–S6 用例 | 测试已提交（`3aa21c87`/`fbbbc6ba`/`35e05846`）；正在并入最新 isarch 并给已知缺口加 XFAIL，使其可合入 | [验收][sailnested] |
| 汇合点按兼容性分组合并（待派） | — | 外层汇合点对到达的片段按兼容性分组、组内 n 路合并，修复 Sail S1/S3/S4/S5/S6 的路径数缺口 | 等统一版并入 isarch 后派给 Codex `01a1ed86`；验收＝取消 XFAIL 并全部通过 | [验收][sailnested] |

### 未合入分支

| 分支 | 内容 | 建议 | 原因 |
| --- | --- | --- | --- |
| Isla `perf/fold-const-cond-20261118` | 条件恒值折叠 | 合入前复核 | 倾向保留通用剪枝，拟改名 `prune_constant_branches`；先按新性能门和 judge 签收。 [证据][fold] |
| Isla `perf/arm-error-leaf-20261118` | 保留臂内执行错误叶子 | 合入前复核 | 倾向保留能力，旧窗口未过性能门，judge 未触发。 [证据][error-leaf] |
| Isla `perf/finite-domain-enum-20261118` | 有限域枚举 | 合入前复核 | 先取消隐含 64 上限并签收。 [证据][finite] |
| Isla `exp/merge-all-candidates-20261118` | 整合诊断探针 | 放弃整体合入 | 按各候选分别验收与合入。 [证据][whole] |
| Isla `perf/ctor-unpack-20261118`、`exp/on-demand-solve-20261118` | 构造子解包与按需求解原型 | 放弃 | 解包拟由恒值折叠覆盖；按需求解保留实验结论。 [解包][ctor] · [按需][demand] |
| Isla `perf/merge-concrete-values-20261118` | 具体值合并 | 暂缓 | 仍需整体性能和语义证据。 [结果][values] |
| Isla `fix/fullsym-{lazy-z3-scope,no-budget,eager-join,no-smt}-*` | 旧限额与作用域候选 | 暂缓 | 主要路径已有新实现，确认分支独有增量和队列引用后再清理。 [归档][history] |
| Isla `fix/fullsym-{pma-query,defer-exit-check,loop-segment}-*`、`fix/pmp-judge-samples-20261117` | 旧诊断、分段及语义补验 | 待核对 | 先识别尚未进入主线的增量与证据，生产开关迁 TOML／CLI 后再审。 [迁移报告][flags] |
| Isla `exp/pure-summary-20261117` | 纯函数摘要原型 | 放弃合入 | 保留设计与验证记录。 [归档][history] |
| Sail-RISC-V `fix/sail-revert-symbolic-patterns-20261118`（`2edce019`）、`fix/sail-reserved-classify-20261117`（`1b0d520e`） | 符号写法还原及保留值分级 | 待用户审核 | 还原版建议等有限域枚举合入后补无 SMT 复验。 [写法还原][sail-revert] · [分级][reserved] |
| Sail-RISC-V `fix/zvksha2-sew-assert`、`model-fix-vd-nf`、`codex/visg-lookup-r85` | 旧模型修复 | 待核对 | 查主线是否已吸收等价修复。 [T1 记录][t1-status] |
| 父仓、Isla、Sail-RISC-V `feat/atomic-20261115` | AMO／SC 与 reservation，testcase 前置 LR 待做 | 待用户审核 | 用户指定独立保留；父仓 `c0eb94d5`、Isla `d0ff6033`、模型 `f84f95a6`。 [PMA 状态][pma] |
| 父仓 `float`、`memory` | 浮点及内存议题版本 | 待核对 | 先核对版本用途与独有提交。 [分支说明](specs/topic-versions.md) |
| 父仓 `fix/runner-workaround-refs-no-limits-20261118` | workaround 引用清理 | 放弃分支 | 补丁已手工应用，`AGENTS.md` 和 `specs/TODOs.md` 中的相关改动待用户提交。 [目录删除][workaround] |

### 待用户决定

1. 确认候选合入、暂缓和清理取舍，以及是否安排旧分支的只读核对。
2. `AGENTS.md` 与 `specs/TODOs.md` 的 workaround 引用清理已与用户改动混在各自文件，留给用户提交。
3. `scheduler/nodes.conf` 未提交值为本机 100、4090 50，派发顺序与已定的 4090 优先相反，待确认配置意图。
4. 决定是否处理 Isla 的 axiomatic／litmus／footprint 入口上的限制，以及 DAG 缺省合并是否应影响其他入口。
5. 审定 T2 的变异字段权重配置及其合入时机。 [候选报告][mutweights]
6. 安排 Sail-RISC-V 符号写法还原和保留值分级两支的审核。 [写法还原][sail-revert] · [分级][reserved]

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
- 物理地址分布调查已交付。PMA 第 1、2 步已合入 Isla `1205968e`，CLINT 禁区和 testcase 的 MMIO／空洞地址处理等全符号化完成后再安排。 [物理地址调查][physmap] · [PMA 状态][pma]

## T3 testcase 生成与差分执行迁到 Rust

- L1 已在 Rust 生成汇编和 ELF。L2／L3 候选已实现启动 emu 和三方判定，本机与 4090 各 10 份实机对照通过。`.worktree/isla-testcase-20261112` 中为未提交候选，待与随机填值一起审查。 [议题状态](agents/rust_testcase_20261112/status.md) · [L2／L3 交付][t3-report]

## scheduler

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

PMP64 缺省参数加 defer／lazy 的出口认证仍待优化，120 秒内 LOAD／STORE 提交 1／2 次。 [实测](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-unified)。

## 维护规则

1. **只存最新状态**：完成的任务立刻从本文件删除，结果写进 `docs/RESULTS.md` 或对应 `agents/<topic>/status.md`，历史靠 Git 恢复；不在这里留已完成列表或过程叙述。
2. **一个话题一段**：话题指目的不同的事情，同一话题的不同部分写成同一段里的待办项，不拆成话题。新话题加到总览表并新增一节。
3. **小改动**：每次只改自己负责的话题段落，用局部编辑，不整文件重写；改前重新读一遍，防止覆盖别人的更新。
4. **每个待办写清楚**：做什么、依据文件或路径、做到哪、被什么阻塞；进行中的会话登记负责范围，会话结束要更新。
5. **数字以数据为准**：进度数字的权威来源是实测目录里的 `progress.json` 等文件，本文件只写摘要并指明来源。
6. **Git**：提交由 Claude 做（其他 agent 不做 git 写操作）；提交说明遵循 [TRANSLATOR.md](TRANSLATOR.md) 和 commit 可读性要求。每次有话题状态变化或阶段完成时提交一次，使仓库状态可恢复。
7. 本文件不替代 [specs/TODOs.md](specs/TODOs.md) 的详细验证记录，二者冲突时以更新的、有命令和结果支持的记录为准，并在两处同步。
[sailnested]: agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-端到端内层合并失败不连累外层
