# STATUS — 仓库当前待办与状态（只保留最新）

T1 要让前态全符号的 LOAD、STORE 各在 2 小时内无错误、无 panic、无未完成路径地生成完整 DAG。两项尚未生成完整 DAG，最新长跑与待办见 T1。

最后更新为 2026-11-21。旧看板见[整理前的完整归档](agents/status-history-20261118.md)，验收口径和详细证据见 [GOAL](specs/GOAL.md)、[TODOs](specs/TODOs.md)及[验证结果](docs/RESULTS.md)。

## 话题总览

| 话题 | 当前状态 | 负责人 |
| --- | --- | --- |
| T1 全 clause path merge 符号执行 | 目标为 347 个 clause 各在 2 小时内完整结束，先攻克全符号 LOAD／STORE，再按新前态复验历史 314/347 | Claude 调度，Codex 实施 |
| T2 fuzzing 策略探索 | 初始观察长窗复测部分完成：314159 四臂完成，42 仅 B0；scheduler 125 后不重启 | Claude 设计，Codex 协助 |
| T3 testcase 生成与差分执行迁到 Rust | L1／L2／L3 候选已交付，待统一审查 | Claude 审查，Codex 实施 |

## T1 全 clause path merge 符号执行

以下 Isla 改动已合入 isarch（父仓指针已更新）：`fix/enum-counter`（枚举计数回绕）、`perf/range-narrow`（`defer_range_proofs`／`defer_ctor_checks` 缺省开）、`perf/errorleaf-memory`（错误叶共享前缀，`arm_error_batch_size=64`）、`perf/timeout-account`（逐路径超时记账）、缓存发布断言修复（`5078e03c`，已检查错误叶不再要求未认证标记，测试 `6c7cfa09`）、区域臂内位宽不一致改为 `ExecError::Type` 而非 Z3 abort（`1eb35b9c`）、Sail 插件保留映射 `nf` 上下界（`a950ec4f`）。Sail 的 P2 还原已合入 sail-riscv isarch（`5c9ac9ac`，12 次 `--check-samples` 全过），须用新插件重新生成 IR。 [错误叶内存](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶内存) · [P2 还原](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-p2-还原)

### 全符号 LOAD／STORE 2 小时目标

- [ ] 缓存发布流式候选 `5a008335` 已提交独立分支。待 Claude 合并并安排真实 LOAD 发布复测。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#缓存发布流式化)

**long9 已收尾**。Isla `71626c6a` 的带 SMT 全符号 LOAD 在 31 分 32 秒结束路径探索，记录 190 个已检查正常终态、5,015 个已检查错误叶和 84 条最终逐路径到限。缓存发布准备阶段触及 16 GiB 主机可用内存保护线，进程峰值 RSS 180.21 GiB。无 panic、无缓存文件或 manifest，抽样 judge 条件未满足。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long9)

long7（带 SMT LOAD，父仓 `1eb35b9c` 对应 Isla，T32）已跑满 2 小时程序限时（7,206 秒，−15），**无位宽 panic，但未得完整 DAG**：121 个已检查正常终态、3,692 个已检查错误叶（均为 NA4），663 根成功、12 超时、128 `solver_unknown`，66 条最终到限（集中在 `pt_walk`），峰值 RSS 62.8 GiB，无 manifest，缓存发布仍未验证。下一步：`pt_walk` 切片端点前缀扫描、PMP／PMA 分派去重、NA4 错误叶开销、发布体积归因。 [long7](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long7)

候选 `perf/long7-tail-20261121@71626c6a` 已交付。T32 十分钟 LOAD 在 `checked_mem_read` 的目标解包处将出口义务登记从 52 次降至 0 次，记录到至少 53 次守卫复用。已检查正常终态 35 → 58，峰值 RSS 35.72 → 36.65 GiB。长尾原生 check 的净收益和完整 DAG 待验。 [归因与对照](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long7-长尾归因)

long4 A（`69aace80`）60 个已检查正常终态、2,432 个已检查错误叶，因缓存发布断言 panic 退出（该断言已修）；发布本身约 28 分钟、38 GB JSON、峰值 RSS 60.63 GiB，归属未查清。long5 与 long6 在探索阶段分别因 `bvand` 27／36 位、`vmem_tlb.sail:144:12` 的 `and_bits` 36／27 位不一致退出，缓存发布均未到达。该位宽不一致现为类型错误，成因（不可行臂）为推断、未证实。 [long4](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#load-两小时长跑带-smt-与不带-smt新头) · [long5](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long5) · [long6](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long6)

SATP／`translateAddr` 结论：位宽返回合并拒绝已消失（具体值合并缺省开）；`translationMode@56` 的 `solver_unknown` 是 Isla 延后构造子检查的内部 Unknown（原生 Z3 调用 0），缺省 `defer_ctor_checks` 已修。当前真正阻塞是 Bare／分页翻译区域卡在 `pt_walk`：无 SMT 为切片端点有限域代入加每次 PTE 读的 PMP 检查，带 SMT 为 `svAddr` 切片的子范围义务。试验分支 `exp/satp-20261121`（`f4bd2b42`）与 `exp/satp-slice-bounds-20261121`（`eeec6c6d`）无净收益，未合入。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-satp)

Isla `perf/range-narrow`（`d8deb5c3`）已合入。`defer_range_proofs`、`defer_ctor_checks` 缺省开启。120 秒 LOAD 的窄化处回退 7 → 0，`get_X@16` 总回退仍为 7 次，均在后续寄存器向量索引检查。库测试、B64／B129 场景和 PMP=2 两输入签收通过。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#范围义务的延后证明)

查因 A2 已交付。原预算复跑有 14／10 条最终到限，真实 SMT 占比中位数为 79.40%／83.29%，回滚的原生 check 为零。旧账在嵌套进入执行器时会恢复更早快照。两档放宽的五分钟复测均未达到原预算，历史完成数仍缺有效估计。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a2)

11 月 20 日 `isarch@5af7617e` 带 SMT 长跑第三轮收尾。LOAD／STORE 在两小时限时后退出，均无完整 DAG。已检查正常终态 445／547，PMP NA4 累计查询耗时较第二轮下降 82.88%／87.77%。PMP／PMA 结果分派成为新的主要耗时组，峰值 RSS 为 52.56／51.79 GiB。两项无原生 Z3 超时、panic，进程均已退出。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-5af7617e)

长跑查因 B 已收尾。短窗实测约两千份复制的错误叶快照占近 7 GiB，错误叶认证的共享求解器在整批完成前持有查询状态。原 52 GiB 的堆归属仍缺历史快照。`get_X` 范围查询在臂内回退。枚举计数修复已合入（`fix/enum-counter`）。 [诊断与数据](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-longcause-b)

Isla 候选 `perf/errorleaf-cost-20261120@5af7617e` 复用同一根区域内错误叶的 Z3 上下文。本机 T32 十分钟 LOAD／STORE 的 NA4 累计 check 时间下降 78.8%／82.8%，正常终态由 22／0 增至 88／88，峰值 RSS 由 13.10／11.05 增至 15.91／15.39 GiB。四项均到限，完整 DAG 待验。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶认证开销)

11 月 20 日 `isarch@f61bd2dc` 带 SMT 长跑收尾，两项均到两小时且未生成完整 DAG。LOAD／STORE 有 88／15 个已检查正常终态。显式开启独立错误叶后，两项另保留 5,024／7,102 个 PMP NA4 断言错误叶，该位置占累计 Z3 check 时间的 91.70%／98.64%。两项无原生 Z3 超时，进程均已退出。 [长跑报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long2-f61bd2dc)

11 月 20 日 `49f6ba7b` 的带 SMT 复跑已收尾，LOAD／STORE 均到两小时，分别记录 476／484 个已检查正常终态、169／173 条逐路径超时错误，均无 manifest。枚举及候选重试范围的 Z3 check 去重耗时占累计时间 0.90%／2.70%。 [复跑报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑复跑49f6ba7b还原版-ir)

带 SMT 的还原版 IR 长跑已收尾。`isarch@92945c96` 本机并行各 T32，LOAD／STORE 均到两小时，分别记录 326／394 个已检查正常终态，队列 15／13 项，无缓存 manifest。逐路径到限已发生，未观察到原生 Z3 超时或 panic。 `phys_access_check` 的 PMP／PMA 结果分派占两项累计 Z3 check 时间约一半。 [本轮结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑最新-isarch还原版-ir)

无 SMT 第三轮（`nosmt-long3`）使用 Isla `4e0ad168`、原 IR、全符号前态、PMP 64／可写 32、本机每项 T32。

| 指令 | 无 SMT 第三轮 | 完整 DAG |
| --- | --- | --- |
| LOAD | 两小时到限，518 个未认证正常终态，末次采样队列 765 项、RSS 10.63 GiB（约 11 GiB）。`smt_error` 占根区域拒绝的 77.11%（1,021／1,324）。 | 未生成 |
| STORE | 105.42 秒排空队列，保存 140 个未认证正常终态和 332 条执行错误，其中 288 条是 `sys/vmem.sail:88:14` 的无 SMT 枚举终止。 | 部分缓存 |

`sys/vmem.sail:88` 是该轮两项共同的主要执行错误来源。区域 `smt_error` 是汇合结果标签，两项实际 SMT 查询均为 0。Isla `d316e5ae` 已合入 `slice-endpoints`（`a0f5d447`）。原 IR 的 LOAD 120／300 秒探针中，第 88 行的枚举终止均归零，剩余 6／27 条同类终止集中在 `read_write_v1.sail:182` 的 `read_mem` 请求长度。STORE 和还原版 IR 的完整长跑仍待复验。 [长跑报告][long3] · [根拒绝对照](.worktree/isla-nosmt-long3-20261119/artifacts/comparison.md) · [切片端点报告][slice-endpoints]

Isla 主线已包含循环与调用的合并提交 `f61bd2dc`，原任务分支和检出已清理。库测试 1,222 通过、0 失败，嵌套 property 54 项通过。全量场景 414 PASS、6 TODO，仅 B8、B10、B12 的合并格从两条变为一条。B11 保留独立错误叶，PMP=2 两输入签收与参照一致。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#loops-calls-与-isarch-合并)

**当前调度**由 Claude 负责。Isla `perf/read-size-20261119@3a0837a7` 已交付。读长度接受安全的穷尽上界，切片计算补齐位向量左移。区域、有限域、B64／B129 property、全量场景和 PMP=2 两输入签收通过。原 IR 本机 T32 的 STORE 120 秒、LOAD 120／300 秒均观察到零枚举终止、零执行错误叶，各窗口均到限。完整 DAG 待验，下一处采样热点为 `pt_walk@61` 的到达片段汇合。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#访存请求长度的有限域枚举)

Isla `perf/joinplan-20261119@9e848aff` 已交付确定性汇合计划与分账。串行区域 246 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 两输入语义签收通过。120 秒对照汇合 CPU 47.79 → 30.42 秒，五分钟根成功均为 141，汇合 CPU 接近，RSS 1.48 → 1.62 GiB。完整 DAG 待验。 [结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#确定性汇合计划与页表汇合分账)

| 优先级 | 待办 | 依据与验收 |
| --- | --- | --- |
| P0 | 核对物理访问分派的剩余查询 | long8 在同机 T32 的 30 分钟窗口内，目标标签解包从 18 次／1,802.15 线程秒降到 8 次／163.77 线程秒。其余分派查询和 `pt_walk` 累计开销仍需定位。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long8) |
| P0 | 补齐 LOAD／STORE 完整 DAG 的剩余缺口 | 两项均无完整 DAG。long9 的 LOAD 在 31 分 32 秒结束路径探索，最终逐路径到限 84 条。缓存准备阶段 RSS 达 180.21 GiB，主机可用内存保护先于 190 GiB 单项上限触发。缓存发布与样本 judge 待验，另有寄存器向量索引回退和页表遍历热点。 [报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long9) |
| P1 | 继续实施全函数合并的值、效应与循环边界 | 已交付确定性 JoinPlan 和页表汇合分账。惰性槽、引用、寄存器历史、可回滚效应与循环续配仍按专题推进。 [本轮结果](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#确定性汇合计划与页表汇合分账) · [总体设计](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/total-merge-design.md#8-分阶段合入和验收) |
| P1 | 落实合并原则审计第 8–10 项 | 第 8 项的 C6/C7/C11/H2 与 B8 已合入。第 9 项的不同轮数循环退出（B10）和第 10 项的调用方捕获异常出口（B12）已合入。B11 的 property 失败叶已验，生产缺省仍待独立评估。 [逐事件写入报告](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#可回滚的直接内存写与逐事件守卫) · [审计验收例](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/merge-principle-audit.md#6-优先修复的十项及验收例) |
| P1 | 收尾场景 XFAIL／TODO | RAM 写候选的 70 场景双位宽矩阵为 402 PASS、12 XFAIL、6 TODO。剩余 XFAIL 为 B8/B10/B12，TODO 为 D2。 [候选逐项矩阵](.worktree/isla-memory-writes-20261119/artifacts/signoff/scenes.md) · [逐项规格](agents/path_merge_scenarios_20261119/review.md#收紧后的清单) |
| P2 | 清理遗留 `.worktree`／target | 先查 scheduler 队列是否引用，只删源码和 target，保留证据目录。 |
| P2 | scheduler 会话分配部署 | 父仓 `48906d1e` 已有会话分配。等部署窗口重启 daemon，核验按会话选节点和队首隔离。 [会话配置](scheduler/README.md#会话与节点分配) · [简报](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-scheduler-sessions.md) |
| 后续 | 按全符号前态复验其他 clause | 仍仅允许在位字段级设置扩展启停，平台参数按香山取值。核对基础配置和 clause 覆盖，从简单 clause 起步，再复验历史 314/347 和其余目标。 [前态审计][prestate] · [历史清单][baseline] |

### 待用户决定

1. 等后台任务和队列收尾后，决定是否从 Git 历史清除 `.ir`。保留测试夹具 `ir_cache_assumption.ir`。 [旧记录][history]
2. 三仓的 `feat/atomic-20261115` 继续独立保留待审，仍有 testcase 前置 LR 缺口。Sail 的 `fix/sail-reserved-classify-20261117` 待审保留值、断言与 WARL 处理。 [原子特性][pma] · [保留值分级][reserved]
3. 决定父仓 `fix/no-limits-final-20261119`、`feat/scheduler-sessions-20261119`、`fix/runner-workaround-refs-no-limits-20261118` 的文档差异如何收尾。保留 `AGENTS.md` 与 `specs/TODOs.md` 中已混入的用户改动。另需裁定是否继续处理 axiomatic／litmus／footprint 入口的探索限制和缺省合并策略。 [限制核查](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-探索限制最终核查) · [旧目录清理][workaround]
4. 审定 T2 的 `fuzz/*` 分支和变异字段权重，决定块 1／2／4 的历史实现、验证或诊断哪些移植、复验或归档。 [T2 状态][t2-status] · [候选报告][mutweights] · [分块状态](agents/fuzz_strategy_20261112/exp/fullsym-diag/status.md)
5. 决定旧审计分支 pure-summary、defer-exit-check、pmp-judge-samples、linearize、witness 和 region-filtered-exception 的独有增量是否移植，随后决定保留或删除分支。 [分支表](#未合入分支) · [旧线开关迁移][flags]
6. 确认 `scheduler/nodes.conf` 中工作区的本机 100、4090 50 是否为预期，当前优先级与既定的 4090 优先不同。 [节点偏好](AGENTS.md#实验规矩节点与定位问题的实验2026-11-16-用户确认)

### 未合入分支

按 `git -C isla branch --no-merged isarch`、`git branch --no-merged master`、`git -C sail-riscv branch --no-merged isarch` 列出本地引用。部分改动经其他提交进入主线，分支尖端仍会出现在清单中。

| 仓库 | 分支 | 现状与处置 |
| --- | --- | --- |
| Isla | `exp/merge-all-candidates-20261118` | 逐根诊断与掩码切片已移植到 `f98d2fb4`，其余功能已有分项实现。 [决定表][old-branches-decisions] |
| Isla | `exp/on-demand-retest-20261119`、`exp/on-demand-solve-20261118` | 保留重测分支的 Rust 实验实现。旧原型提交可清理，旧工作树须先保全未跟踪文件。 [决定表][old-branches-decisions] [重测结论](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#最新-isarch-的按需求解重测) |
| Isla | `exp/pure-summary-20261117` | 保留研究分支，生产帧接线和真实 64 轮收益待研究。 [决定表][old-branches-decisions] |
| Isla | `exp/sail-revert-recheck-20261119` | 保留冻结模型的复验脚本和记录。Sail 还原写法已并入模型主线 `6dc62eaf`。 [决定表][old-branches-decisions] |
| Isla | `exp/translate-stats-20261119` | 逐实例诊断独立保留。 [统计](agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/translate-stats.md) |
| Isla | `feat/atomic-20261115` | reservation 实现 `d0ff6033` 待审。 |
| Isla | `feat/linearize-tri-strategy-grafted`、`feat/witness-randomization` | 已移植到 `7fcbc8ad`、`4a51c5c3`。 [决定表][old-branches-decisions] |
| Isla | `fix/fullsym-defer-exit-check-20261117` | 提交功能已被现行实现接管。工作树仍有 12 个修改文件和历史引用，现阶段保留原工作树与引用。 [决定表][old-branches-decisions] [旧线记录][history] |
| Isla | `fix/fullsym-pma-query-20261117` | 慢查询资源字段移植到 `3a49be57`。限流实验没有整条收益。 [决定表][old-branches-decisions] |
| Isla | `fix/pmp-judge-samples-20261117` | 提交可清理。公开的 `step_budget=0` 在探索前报配置错误。 [决定表][old-branches-decisions] |
| Isla | `fuzz/exp/loop-feedback-20261119`、`fuzz/feat/ablation-base-20261119`、`fuzz/feat/ablation-observer-agreement-20261119` | 三个引用同指 `7cc31eb8`。待 T2 统一审定。 |
| Isla | `fuzz/feat/common-input-domain-20261119`、`fuzz/feat/initial-observation-reuse-20261119`、`fuzz/feat/loop-witness-20261119`、`fuzz/feat/pt-construction-record-20261119`、`fuzz/main` | 五个引用同指 `1509b7a5`。区分已提交的初始观察复用与各工作树待审内容。 |
| Isla | `master` | 独立上游分支。 |
| Isla | `perf/merge-poison-slots-probe-20261118` | 可清理，生产功能已由 `17fb3953` 等接管。 [决定表][old-branches-decisions] |
| Isla | `perf/region-filtered-exception-20261118` | 可清理，分支独有的异常及 match 失败过滤已分别并入 `3c4542c7`、`94250843`。 [决定表][old-branches-decisions] |
| 父仓 | `feat/atomic-20261115` | 原子特性报告 `c0eb94d5` 待审。 |
| 父仓 | `feat/scheduler-sessions-20261119` | 会话功能已并入 `48906d1e`，旧分支的文档差异待审。 |
| 父仓 | `fix/no-limits-final-20261119` | 最终核查实现已并入 `f192839d`，旧分支的文档差异待审。 |
| 父仓 | `fix/runner-workaround-refs-no-limits-20261118` | 主要引用清理已应用，分支被取代。待核对仍混在工作区的文档改动。 [旧目录清理][workaround] |
| 父仓 | `float`、`memory` | 独立议题版本，保留。 [分支说明](specs/topic-versions.md) |
| Sail-RISC-V | `codex/visg-lookup-r85`、`fix/zvksha2-sew-assert`、`model-fix-vd-nf` | 旧模型修复，待核对主线等价实现与独有增量。 [T1 记录][t1-status] |
| Sail-RISC-V | `feat/atomic-20261115`、`fix/sail-reserved-classify-20261117` | 模型 reservation `f84f95a6` 和保留值分级 `1b0d520e` 各自待审。 |
| Sail-RISC-V | `master` | 独立上游分支。 |

## T2 fuzzing 策略探索

- 变异在 Rust isarch 的符号执行解空间取点，初始 corpus 使用 `class_cap=1`。E2 主批次进度记录为 96 例完成，待汇总结论并结合消融选反馈信号；多指令序列暂缓。 [议题状态][t2-status] · [E2](agents/fuzz_strategy_20261112/exp/e2/status.md)
- v3 消融原定 32000 例的长跑已改为短档逐级加长。r5 四项在 30 分钟仅跑到 B0，四臂比较仍缺数据。 [消融状态][ablation] · [r5 观察][ablation-r5]
- 11 月 19 日四臂短测已备 16 份单臂模板，scheduler 在三小时截止后恢复，本轮 0 项派发。观察器候选定向单测 14 项通过，release 构建和四臂实测待完成。 [四臂报告](agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)
- 变异字段权重候选交付待审，改动未提交，位于 `.worktree/isla-ablation-judge`；六组短测未显示替换默认权重的覆盖优势。 [候选报告][mutweights]
- 通用合并 3e 抽检已收尾，`mip` 缺失归为记录差异，双向抽检未完成。X2 动态哨兵检查待决定是否重跑。 [3e 报告][3e] · [T2 状态][t2-status]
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
