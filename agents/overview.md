## 路径合并配置单份定义（2026-11-28）

私有候选 `106d9380` 从同一份字段声明生成 TOML、运行时区域与求解器选项以及 isarch 的 CLI 覆盖。保留有关闭侧回归的字段。 [字段盘点与结果](path_merge_calibration_20261128/result-config-single-def.md)

## 约束切片与增量选择图（2026-11-24）

**阶段 3 选择图与出口约束切片已完成四场对照。** 4090／T32 下，LOAD 600 秒完成根 33 → 34，STORE 400 秒两组均为 22。两种负载的原生分支检查次数下降，累计耗时增加。两个开关缺省关闭。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md)

# LOAD 化简与代入调用方（2026-11-24）

从现有 perf 数据恢复全部 17,832 条目标样本的调用方。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-z3-simplify-callers.md)

# `pmpCheck` 循环记录收束（2026-11-22）

已在独立 Isla 工作树验证默认关闭的只读循环记录压缩：LOAD 600 秒将目标 returned／continuation records 压至 511／511，峰值 RSS 降约 10%；STORE 的记录同样收束但 RSS 收益不足 1%。事务／区域深度和语义 judge 尚未验收，未合入。[结果](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pmp-loop.md)

- 2026-11-21 long10 路径探索与缓存发布。Isla `5a008335` 的发布阶段采样峰值 RSS 为 44.24 GiB，7,200 秒程序到限时仍在写段文件，未发布 manifest。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long10)

- 2026-11-21 [NA4 前态合法性](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#na4-前态合法性)。候选 `ffbca73c` 约束符号 PMP 的合法模式，9 份冷重放转为 UNSAT，G=0 仍保留 NA4。库、双位宽场景和 PMP=2 通过。

- 2026-11-21 long9 路径探索与缓存发布。Isla `71626c6a` 的带 SMT 全符号 LOAD 在 31 分 32 秒结束路径探索，记录 190 个已检查正常终态、5,015 个已检查错误叶和 84 条最终逐路径到限。缓存发布准备阶段触及 16 GiB 主机可用内存保护线，进程峰值 RSS 180.21 GiB。无 panic、无缓存文件或 manifest，抽样 judge 条件未满足。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long9)

- 2026-11-21 [long8 路径探索与缓存发布](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long8)。Isla `71626c6a` 的带 SMT 全符号 LOAD 在 30 分 21 秒结束路径探索，记录 151 个已检查正常终态、4,511 个已检查错误叶和 73 条最终逐路径到限。缓存发布准备阶段触发 96 GiB RSS 上限，采样峰值 98.04 GiB，无 panic、无 manifest，缓存发布待验。

- 2026-11-21 [long7 长尾首项优化](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#首项优化)。`71626c6a` 复用当前路径的构造子标签。十分钟 LOAD 目标解包的出口义务 52 → 0，正常终态 35 → 58。长尾原生 check 的净收益和完整 DAG 待验。

- 2026-11-20 [long6 路径探索与缓存发布](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long6)。Isla `fe5cb74c` 带 SMT 的 LOAD 在 16 分 50 秒因位宽检查提前退出，确认站点为 `sys/vmem_tlb.sail:144:12`。无 manifest，缓存发布修复仍待实跑验证。

- 2026-11-20 [long5 路径探索与缓存发布](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long5)。`isarch@fc908dfb` 带 SMT 的 LOAD 在 16 分 37 秒因原生 Z3 `bvand` 位宽错误退出。峰值 RSS 40.44 GiB，无 manifest，缓存发布修复仍待实跑验证。

- 2026-11-20 [SATP 查因 C](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-satp)。复现旧位宽汇合和标签回退，当前默认已越过两处。五分钟采样显示页表递归仍重复做切片有限域推导。两个候选保留，完整 DAG 尚待验证。

- 2026-11-20 [错误叶内存](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶内存)。Isla `perf/errorleaf-memory-20261121@6eeb54ea` 共用错误叶前缀并分批释放认证求解器。T32 300 秒 LOAD／STORE 的 head 堆下降 32.2%／29.6%，缺省 64 叶峰值 RSS 下降 2.7%／7.8%。库测试、场景回归和 PMP=2 judge 签收通过。 分支保留。

- 2026-11-20 [范围义务的延后证明](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#范围义务的延后证明)。Isla `perf/range-narrow-20261121@d8deb5c3` 已交付。`defer_range_proofs`、`defer_ctor_checks` 缺省开启。120 秒 LOAD 的窄化处回退 7 → 0，`get_X@16` 总回退仍为 7 次，均在后续寄存器向量索引检查。库测试、B64／B129 场景和 PMP=2 两输入签收通过。

- 2026-11-20 [smt-long3 查因 A2](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a2)。原预算复跑最终到限 14／10 条，新账 SMT 时间中位 79.40%／83.29%。旧账在进入嵌套执行时覆盖，短窗仍不足以确认放宽预算的完成数。
- 2026-11-20 [smt-long3 查因 B](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-longcause-b)。短窗确认错误叶快照复制与 Z3 批内状态的内存开销。范围证明回退在臂内。枚举计数已在独立分支修复。
- 2026-11-20 [错误叶认证优化后的带 SMT 长跑](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-5af7617e)。Isla `5af7617e` 到两小时有 445／547 个已检查正常终态，完整 DAG 未达。求解热点转到 PMP／PMA 结果分派，峰值 RSS 52.56／51.79 GiB。

- 2026-11-20 [临时开启独立错误叶后的带 SMT 长跑](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long2-f61bd2dc)。Isla `f61bd2dc` 的 LOAD／STORE 均到两小时，88／15 个正常终态，PMP NA4 断言占 91.70%／98.64% 的累计 check 耗时，完整 DAG 未达。

- 2026-11-20 [loops-calls 与 isarch 合并](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#loops-calls-与-isarch-合并)。Isla `f61bd2dc` 完成两分支汇合，库测试、场景及 PMP=2 签收通过，待快进。

- 2026-11-19 [确定性汇合计划与页表汇合分账](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#确定性汇合计划与页表汇合分账)。Isla `perf/joinplan-20261119@9e848aff` 已交付确定性汇合计划与分账。串行区域 246 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 两输入语义签收通过。120 秒对照汇合 CPU 47.79 → 30.42 秒，五分钟根成功均为 141，汇合 CPU 接近，RSS 1.48 → 1.62 GiB。完整 DAG 待验。

- 2026-11-19 [Isla 旧审计分支处置](fuzz_strategy_20261112/exp/fullsym-timeout/iter/old-branches-decisions.md)。13 个分支已核对，四组移植交付在 `chore/old-branches-20261119@4a51c5c3`。

- 2026-11-19 [切片端点的有限域组合枚举](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#切片端点的有限域组合枚举)。Isla `perf/slice-endpoints-20261119@a0f5d447` 已交付。E4 与 G1–G3 在 B64／B129 均合为 1 条，PMP=2 两输入签收通过。原 IR 无 SMT 两档的 `pt_walk` 第 88 行枚举终止为 0，下一处为 `read_mem` 的请求长度，完整翻译仍待验。

- 2026-11-19 [全符号 LOAD 地址翻译逐实例统计](fuzz_strategy_20261112/exp/fullsym-timeout/iter/translate-stats.md)。本机 T32 五分钟档的 50 次 PMP 循环均交付一帧，当前热点在翻译拆分后的重复调用。两档均已收尾，完整 DAG 待验。

- 2026-11-19 [三个区域候选本机收尾](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#三个候选收尾)。裁剪守卫归一化一致，错误叶子与具体值合并通过有限 PMP=2 签收，均在 `perf/load-dag-20261119`。

- 2026-11-18 [变异字段权重](fuzz_strategy_20261112/exp/ablation/result-mutweights.md)：指定judge工作树内新增TOML权重与可选均匀子集，默认兼容；6＋14项、release及894个有效短测完成，新模式未超过旧默认的共同前缀新签名率；无在途，未提交／合并。

- 2026-11-17 [PMP条目数0/2/4诊断](fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)：仅诊断count=N，24项至120s均未完整，count=0独立复现页表预算失败；部分缓存读回成功但resident成对核对未完成。29项全退出、OOM0，不改源码/基础配置、不提交，64条目目标仍开放。

- 2026-11-17 [小规模符号 PMP 差分接续2](fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmp-small-diff-2-status.md)：预算配置入口 `ae69da1c`，2项定向／10项回归与release通过；PMP=2的A侧1／2／5分钟仍不完整，得到1份NAPOT S STORE局部双向全字段相等见证。1300／600步探针真实分段提交0，完整差分与分段验收未达；17项全收尾，不push，不改产品配置／模型。
- 2026-11-19 [调度器会话节点分配](scheduler_sessions_20261119/status.md)：T1、T2 共用 daemon，会话各自选节点，队首等待独立。

- 2026-11-16 [scheduler 指定节点](fuzz_strategy_20261112/exp/sched-nodepin/result.md)：父仓库 `a14ed548` 已合入master，队列可选nodes白名单，相关74项通过；临时树／分支已删，未push。共享daemon未重启，下次重启生效。

- 2026-11-14 [通用合并审查与合入](fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-3-result.md)：Isla isarch@4c3557c4，父gitlink同步；111项定向测试、fmt和release通过；3d LOAD46分钟／STORE17分钟完整，跨节点不算纯加速比；3e原二进制及worktree保留，未push。

- 2026-11-14 [通用合并第2块语义补验](fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-result.md)：旧582份在新DAG全接纳且后态一致，新71类代表双向judge通过；按限定判据验收，146条路径口径作废，未推广为全输入域证明。

- 2026-11-12 [Verilator 翻译并行测速](verilate_jobs_20261112/status.md)：独立目录依次比较默认／16／32，保留主构建，仅作本地配置修改。

- 2026-11-10 [三节点 path merge 实测](pathmerge_remote_20261110/status.md)：主确认314/347；第84轮整数向量／WMVV已在原语新基线去重合并并接纳，30目标和888旧输入全过。本线退出、预约0；逐项数据与当前入口见专题。

# Agents Overview

- 2026-11-24 有状态内存读回调统一在推演读前拒绝。4090 LOAD 600 秒两组各完成 33 个根。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-memory-callback-state.md)

- 2026-11-24 [有限域候选直接求值](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-ground-eval.md)。LOAD 600 秒结束根数 47 → 40，STORE 400 秒各 28 个。四处全具体夹具缩短到原耗时的约 16%–23%。

- 2026-11-24 T1 LOAD 两小时 bincode 的 `fuzz/main` 读回探针：同目录场景 TOML 在第 77 行 `senvcfg` 即解析失败，未进入缓存读回或导出 corpus，不能接入四臂实验。[结果](fuzz_strategy_20261112/exp/pagetable-loop/result-probe-load2h.md)

- 2026-11-24 STORE 四臂补跑已完整结束：B0／B1／B2／T 均为 200／200；旧域与宽域的 LOAD／STORE 导出在固定 64 类上计数不变，未替换共同域或重跑四臂。[结果](fuzz_strategy_20261112/exp/pagetable-loop/result-store-and-domain.md)

- 2026-11-24 合入后全符号 LOAD 长跑。Isla `0d6431cc` 在 64 MiB 进程栈复跑中再次溢出，两次均在 `add_to_TLB@54` 附近留下范围检查，未发布 bincode。 [实验报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md#第二次)

- 2026-11-23 [缺失样例前态寄存器](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md)：回放输入确实缺少 `mip`；任务已实际启动，但在缓存读回／校验后被 32 GiB RSS 限额终止，judge 输出为 0，仍未取得接纳结论。v2 调用点探针已完成，`other` 占互斥时间 99.8445%。

- 2026-11-21 [缓存发布流式化](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#缓存发布流式化) 已合入 isarch，真实 LOAD 发布复测正在运行。[集成测试修复](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#集成测试修复) 已验证，待 Claude 合并。

- 2026-11-19 [Path merge 场景测试](path_merge_scenarios_20261119/status.md) 已按用户裁定收紧期望，63 项在两种位宽及三种配置下复验。[能力矩阵与逐项清单](path_merge_scenarios_20261119/review.md)

- 2026-11-12 [LOAD / STORE 缓存 v2](fuzz_strategy_20261112/exp/cache-v2/result.md)：按 brief 停止；二进制读写已有，读后独立枚举初始 corpus 的 Rust 入口缺失，未启动长探索或远端验证，最小修改方案已交付。
- 2026-11-10 [Isla 两分支合并前审查与当轮修复](isla_premerge_review_20261110/status.md)：限相对 `daf61c04` 审查并完成修复；无新增失败，缺 IR 七项原失败保留，合并树待验证。

- 2026-11-10 [221 个 clause 的路径合并与写缓存实测](pathmerge_cache_all_clauses_20261110/status.md)：主轮继续运行；新增第二轮等待脚本，环境错误补跑、Poison 改 default，主轮收尾后自动接续，保留两轮记录。

- 2026-11-09 [isarch 整合](isarch_integration/status.md)：方案 B，独立候选整合与实测。

- 2026-11-09 三仓及各工作树暂存区外文件审计与清理完成。审查 52 个实际 Git 工作目录，按内容比对恢复 79 份未暂存工作文件，删除 4,538 个确认无用的旧副本、编译缓存与字节码；未运行测试、未计算哈希。保留独有实现及历史证据，详见 [审计报告](../.worktree/unstaged-cleanup-20261109/audit.md)、[专题状态](unstaged_cleanup_20261109/status.md)。

- 2026-11-09 Isla 仓库历史大体积 RISC-V IR 文件彻底移除完成。使用 `git-filter-repo` 清理 `isarch`、`feat/linearize-tri-strategy-grafted`、`feat/witness-randomization` 及 tag `allai`，仓库 packed 大小从 101MB 缩减至 29MB，已强制推送到 GitHub 远端；主仓 `isarch` 子模块 gitlink 已同步更新推送到远端；各工作树已暂存 IR 残留亦已清理完毕，详见 [专题状态](push_index_cleanup_20261109/status.md)。

- 2026-10-24 Isla通用支持分支的设计与操作流程、原工作区对fix＋float组合的精确区别见 [深入说明](general_support_review/design-comparison-20261024.md)。

- 2026-10-23 继续本地 CPU fuzzing 反馈讨论，补充 DRVFuzz 2026、压力／时序／数据来源／双执行反馈，以及候选创新的边界；未开发或实验。[微架构反馈量](semantic_mutation_fuzzing/microarchitecture-feedback.md)、[证据等级](semantic_mutation_fuzzing/microarchitecture-feedback-sources.json)。

- 2026-10-22 用户要求先建立覆盖反馈的系统认识，再讨论选型；当前仅文献研究，本地CPU功能验证定位不变。[覆盖反馈与符号执行架构综述](semantic_mutation_fuzzing/coverage-feedback-review.md)、[来源与证据范围](semantic_mutation_fuzzing/coverage-feedback-sources.json)。

- 2026-10-22 Isla 种子变异议题已从论文讨论推进至 [E0–E7 实验矩阵](semantic_mutation_fuzzing/experiments.md)；完成既有随机化的12次生成侧 pilot，尚无新变异器或DUT效果结论。[结果与限制](semantic_mutation_fuzzing/pilot-results.md)、[议题状态](semantic_mutation_fuzzing/status.md)。

- 2026-10-22 Sail-RISC-V新建内存独立分支（2提交）及通用先行／浮点后续分支（4＋10提交），均从4f2ac293开始；model职责分类、通用边界及32次严格检查见 [交付](sail_riscv_commit_review/topics-20261022.md)。

- 2026-10-21按用户要求删除Sail-RISC-V旧23提交链的两个本地分支；保留功能归组分支及detached旧工作树。[清理记录](sail_riscv_commit_review/status.md)。

- 根仓 `float`／`memory` 双分支已建立，各自固定组件gitlink并提供独立worktree；入口与验证边界见 [双分支说明](../specs/topic-versions.md)。Sail-RISC-V独立subagent代码审阅已完成，见 [报告与建议](sail_riscv_commit_review/independent-review-20261021.md)。

- 2026-10-21 Sail-RISC-V／Isla分支与工作树已重新核对，内存、仅浮点、通用及随机化边界、已有试合并和接纳选择见 [分支核查状态](branch_merge_review/status.md)。

- Sail-RISC-V 已按model功能重组为11个模型提交＋1个忽略规则提交（2026-10-19，`3ea3cbaf`）；原23提交链保留。见 [交付与验证](sail_riscv_commit_review/commits-by-category-20261019.md)。

- FLI/BF16汇编修复已发布 [上游PR #2030](https://github.com/riscv/sail-riscv/pull/2030)；本地验证及线上状态见 [记录](sail_riscv_commit_review/pr-1a135b24-20261018.md)。

- `1a135b24` 对应的FLI/BF16汇编错误在官方最新0.16中仍存在；2026-10-18独立上游核查与复现见 [报告](sail_riscv_commit_review/upstream-1a135b24-20261018.md)。

- Sail-RISC-V 改动已在独立worktree拆为23个提交（2026-10-16，原工作区保留），见 [状态](sail_riscv_commit_review/status.md)及 [实际提交/文件/验证索引](sail_riscv_commit_review/commits-20261016.md)；[原14批逐文件提案](sail_riscv_commit_review/file-details.md)留作历史。

- 仅浮点分支 `feat/float-only-20261008` 本轮独立复审与修复见 [状态](float_only_review/status.md)。

- 通用支持分支 `refactor/general-support-20261007` 独立审查见 [状态](general_support_review/status.md)。

本文件是根目录 `AGENTS.md` 引用的代码分析入口索引。

- 仓库和代码逻辑的持续发现记录在 [findings.md](findings.md)。
- 当前 `zSTORE` / `zLOAD` 路径爆炸议题记录在 [zSTORE_path_explosion/](zSTORE_path_explosion/)。
- Ara 历史 PoC 分析见 [ara_poc_batch/status.md](ara_poc_batch/status.md)，证据入口见 [根档案索引](../archives/README.md)。
- XiangShan 草稿复现见 [vext_issue_draft_reproduction/status.md](vext_issue_draft_reproduction/status.md)；V 扩展收敛见 [v_symbolic_dedup/status.md](v_symbolic_dedup/status.md)。
- 新议题应在 `agents/<议题名>/` 下维护 `plan.md` 和 `status.md`，并把可复用的代码理解同步回 [findings.md](findings.md)。
- Isla 浮点支持调查与实施计划见 [float_support_review/status.md](float_support_review/status.md)，现行计划见 [float_support_review/plan.md](float_support_review/plan.md)。
- Isla `origin/feat/memory-support` 内存支持调查见 [memory_support_review/status.md](memory_support_review/status.md)。
- workaround 描述归属与运行配置生成见 [workaround_ownership/status.md](workaround_ownership/status.md)。
- 内存 clause 分支覆盖对照（W19+G1-G8）见 [memsolve_branch_coverage/status.md](memsolve_branch_coverage/status.md)。
- GitHub 内存 issue 与本仓 PoC／求解／DiffTest 分阶段对照见 [memory_github_xref/status.md](memory_github_xref/status.md)。

- 初态 TOML 配置实施见 [状态](initial_state_config/status.md)。

- 2026-10-29 初态部分符号化8948cc4已合入refactor/general-support，原dirty内容保留；[合入记录](initial_state_config/status.md)。

- 2026-10-29 general ef882f0＋float be1296b相对7b7337b复审：主体设计可接受，新增runner组合编译问题，旧ret_val具化缺口及偏好配置建议；[报告与测试](general_float_review_20261029/status.md)。

- 2026-10-29 general先、float再合入feat/float-support，最终31506ee；runner兼容与ret_val具化修复、独立GPT-6.1 Sol审阅通过，原dirty已stash保全。[交付](general_float_merge_20261029/status.md)。

- 2026-10-29 两源分支各自统一具体化术语，general cc7700b/float-only99a28b0，再顺序合回feat/float-support@75e7440。[交付与验证](terminology_concretization_20261029/status.md)。

- 2026-10-29按澄清重做原general/float两个merge，目标现b0138b7，代码tree不变；[记录](terminology_concretization_20261029/status.md)。

- 2026-10-30根float/memory分支已分别更新提交bb9d271/1731207，版本与初始化核对通过；[记录](branch_merge_review/root-version-update-20261030.md)。

- float/memory及子模块的JSON语义独立复审见[状态](json_semantic_review_20261030/status.md)。

- JSON语义复审修复与GCC/Clang双工具链验收见[状态](json_semantic_fixes_20261030/status.md)。

- 2026-10-30 JSON语义复审修复已提交到根float90bb726／memory31ef3b9；双工具链与IR同步限定验收见[报告](json_semantic_fixes_20261030/report.md)。

- 当前float/memory双subagent独立审阅见[状态](independent_topic_review_20261030/status.md)。

- 2026-10-30 两subagent独立复审完成：float／memory分别给出当前JSON语义与覆盖修改意见，未改实现。[汇总](independent_topic_review_20261030/summary.md)。

- NaN-boxing显式分支恢复见[状态](nan_unbox_branch_restore_20261031/status.md)。

- 2026-10-31按用户要求恢复NaN-boxing显式if，根float1c7a354；[实施与限定验证](nan_unbox_branch_restore_20261031/status.md)。

- 2026-10-31浮点分支合并同类改动盘点见[报告](branch_folding_inventory_20261031/report.md)。

- 浮点分支合并逐项并行消融见[状态](branch_ablation_20261031/status.md)。

- 2026-10-31五组并行消融完成：完整Clause时间与条件见证分别统计，超时不算加速比；[汇总](branch_ablation_20261031/report.md)。

- 浮点慢路径的SMT查询、策略重放和等价sqrt条件定位见[性能报告](branch_ablation_20261031/solver-diagnosis/report.md)。

- Z34.16统一策略源码调查：枚举阻断default浮点probe，预处理后通用分发候选验证见[报告](branch_ablation_20261031/z3-strategy-source/report.md)。

- Z3上游枚举/浮点策略改进的独立复现及本地议题草稿见[评估](branch_ablation_20261031/z3-upstream-assessment/report.md)。

- Z3 default浮点＋枚举源码修复及TDD、41query/双侧模型回读结果见[交付](branch_ablation_20261031/z3-upstream-fix/report.md)。

- Z3补丁两位独立审查、P2修复与修订复验见[汇总](branch_ablation_20261031/z3-upstream-fix/independent-review/summary.md)。

- 2026-11-01 Z3两个最小替代方案已分别独审并发布PR11505/11506，A修复lambda边界后重验，B两条长query仍待重测；[状态](branch_ablation_20261031/z3-alternative-prs/status.md)、[代码等价性](branch_ablation_20261031/z3-alternative-prs/equivalence.md)。

**Z3 fork主线选择A与数据共享（2026-11-01，完成）**：msuadOf/z3默认main已指向953e433；独立证据分支2dec1be8公开120次数据/12输入/哈希与便携复现脚本（40次smoke通过）。issue11500评论6553829092包含逐次结果、命令及内容，远端回读一致；未替换生产Z3。[交付记录](branch_ablation_20261031/z3-alternative-prs/status.md)。

**Isla CLI默认default、Make具体策略（2026-11-01，已修改／限定验证）**：float缺省Default并支持qffp；memory已有default不重复改；两条源码与runner快照Make的ALL显式qfaufbv、非访存浮点显式qffp，无新增报错、保留覆盖。TDD2/2、4×347目标dry-run及新Z3下CLI不传参数/Make qffp两次FLEQ_S均10条finished。未提交/推送/更新gitlink，未全Clause回归。[修改与证据](isla_tactic_defaults_20261101/status.md)。

**采用维护者Z3方案（2026-11-02，已切换fork main／新版CI待完成）**：maind5aa015a2正常合入PR11506 head6ef1c356（上游已MERGED），移除全局A，改为扩展原probe并在qffp内dt2bv；四solver/test文件与PR精确一致，保留发布CI。fpa/18API/64模型断言及Isla default/qffp两次FLEQ_S各10条finished通过；不外推旧性能数据，旧Release仍为A。[版本/验证/CI](z3_maintainer_route_20261102/status.md)。

**官方最新Z3编译（2026-11-02，完成／限定验证通过）**：干净官方master1fd1d3613（#11506），Release shell/libz3/test-z3构建安装至.tmp/z3-official-20261102/install；版本含官方SHA。fpa、两个default原查询（flags-11 8.33秒SAT）、18API/64原断言模型回读及Isla隔离default FLEQ_S10条finished通过；未全Clause或切换生产/系统库。[版本与使用目录](z3_official_build_20261102/status.md)。

**Isla正式切到官方Z3（2026-11-02，完成／限定验证）**：用户前缀~/.local/opt/z3-official-1fd1d3613，根/float/memory Make显式链接及RPATH、Release真实重编译，四处程序版本均官方1fd1d3613；根Debug亦切换。6次浮点/定向访存smoke全finished、无错误超时，SMT初始化2/2通过。保留旧系统库/在途源码/既有输出，未提交/推送/更新gitlink，未全Clause回归。[证据与边界](isla_official_z3_switch_20261102/status.md)。

- 浮点review三项集成与条件核账见[状态](float_review_completion_20261102/status.md)；新官方Z3的14工作负载受控消融已后台启动，见[实时报告](branch_ablation_official_z3_20261102/live-report.md)。

- 预算内显式语义分支恢复、Sail源码/Isla IR协同及GPT-6.1 Sol独审见[状态](explicit_branch_restore_20261102/status.md)。

- 其余特殊值及活动lane控制流恢复见special_control_restore_20261102/；flags/sat显式分支超时定位见explicit_branch_timeout_diagnosis_20261102/，均为2026-11-02当前任务。

- [flags/sat完整超时归因确认](explicit_branch_timeout_diagnosis_20261102/confirmation-report.md)：7200秒路径账、六策略臂、活动gate及collector因果控制。


**编码约束分离与饱和显式分支（2026-11-02，实施中）**：用户授权，独立Sol源码/IR/实际结果复核；保留完整路径最终验证及全部编码候选，修normal/压缩和异常可达性，四配置同步。见[状态](encoding_constraint_isolation_20261102/status.md)。

- Sail-RISC-V与Isla内存协同接纳审阅见[状态](coordinated_memory_review_20261102/status.md)。

- 2026-11-02 编码辅助约束分离与活动lane饱和分支完成，Sol独审及三完整Clause预算验收通过；[版本/证据/边界](encoding_constraint_isolation_20261102/status.md)。

- 内存协同正确性F1–F5修复及实施后Sol独审已完成，限定范围可接纳、无未关闭P1/P2；见[状态](coordinated_memory_fixes_20261102/status.md)、[独审](coordinated_memory_fixes_20261102/independent-review/report.md)。

- 2026-11-02 已发布三个浮点组件提交，遗留控制流与枚举重放闭环见[计划](float_review_closure_20261102/plan.md)。

- 2026-11-02 内存符号化架构调研完成：核对 SeqMemory/回调/fork 与在途 concrete 修复，对照 isla-testgen、angr/KLEE/QEMU/AFL；保留 Sail 语义权威，按快照、alias 和路径分叉分别优化；未新跑性能或动态测试。[报告](memory_symbolization_architecture_20261102/report.md)、[状态](memory_symbolization_architecture_20261102/status.md)。


2026-11-02 浮点遗留项：旧float a6b6ecd及子模块已安全推送。新模型8ad5e8e、Isla42000be已实现并通过独立Sol源码审查；新IR/完整Clause/动态验收待完成，不继承旧PASS。见 [专题](float_review_closure_20261102/status.md)。


2026-11-03 用户补充Isla共同参照0008fae最小性原则；两Sol已签18纯数据分支与mask包装收敛候选源码，独立named模型树实施，冻结214版77预算继续，未宣称整体PASS。后续strict/IR/定向/预算分别记录。见[现状](float_review_closure_20261102/status.md)。

- [Sv39 全符号页表实证](mmu_symbolic_experiment/status.md)：60秒预算对照完成；全符号返回至少415条，16线程至少3181条，完整计数未知；原始PTE见证核验通过。


2026-11-03 e9最小候选的源码、严格IR、永久回归及新定向数值/汇编/Make均获Sol分阶段限定签收；77项完整预算新批pool16已启动（初始2，资源门扩容），未宣称整体闭环。当前进展见[议题状态](float_review_closure_20261102/status.md)。

- 2026-11-03 [局部路径合并与直接fork评估](localized_path_merge_review/status.md)：静态核查完成，历史实现不具备等覆盖性能对照前提；新实验待实现。

- 2026-11-03 [函数线性化三策略评审](linearization_tri_strategy_review/status.md)：静态核查完成，发现断言、纯净性与 Union 合并边界；无新增动态 PASS。


- 2026-11-03 float收敛提交及发布闭环：根float0665526d、模型0f7b8fbc、Isla591693d，三远程回读一致；Sol限定验收通过，OPEN延期memory，见[交付与合流边界](float_review_closure_20261102/final-report.md)。


- 2026-11-03 float0665526d向memory合流的状态核对、隔离冲突预检和Sol独审见[合流议题](float_memory_merge_20261103/status.md)。


- 2026-11-04 float向memory正式合流实施/SchemaUnion与独审证据见[合流状态](float_memory_merge_20261103/status.md)。


2026-11-04 float→memory限定合流发布完成：根memory `29aa4765`、Isla `4d085b14`、模型 `bf861b3e`，三正式远程逐SHA回读及原目标三仓clean均获Sol独立终核。Rust610/665、永久26/104负控、315/300、union9、nat8/helper4、ExecuteAs、定向Make和双工具链通过；原F1/原域访存partial/全域无退化未证与OPEN继续单列，未扩功能。完整索引见 [合流状态](float_memory_merge_20261103/status.md)。

- 2026-11-04 合流后ALL全量JSON批次见[状态](full_generation_20261104/status.md)。


2026-11-04 全量生成已启动：memory29aa4765/Isla4d085/modelbf861，实际已审bin3e44，ALL347×三个RV64配置=1041任务，12×T1，Clause/路径/SMT各7200秒。79qffp/268qfaufbv按配置，默认128别名/RV32 solve不支持实证登记；资产冻结、FIFO压缩日志，输出`.worktree/runner-memory/output/full-generation-20261104/`。进度见`agents/full_generation_20261104/status.md`。


2026-11-04 用户要求全量生成仅v128并提并发：旧controller3047417和12个在途任务已定向优雅退出，原122项v128成果哈希不变；新controller367606仅重跑剩余225项，40并发×T2，无taskset/128CPU，预算均7200s。新入口`.worktree/runner-memory/output/full-generation-v128-fast-20261104/`，每15秒更新progress。见`agents/full_generation_20261104/status.md`；启动不代表任务成功。


2026-11-04 全量生成按最新用户指定改为仅v128、10worker×THREADS32、无taskset。旧367606及40个在途任务已定向优雅退出；旧155项产物保留，66项成功继承，89项非成功+192未完成共281新任务。新PID2047613，实测10个isarch均T32/128CPU，入口`.worktree/runner-memory/output/full-generation-v128-10x32-20261104/`，进度每15秒刷新。见`agents/full_generation_20261104/status.md`。


2026-11-04 服务器重启后v128续跑已启动：新宿主PID101892，严格4worker×T32，无taskset/128CPU，三层7200秒。132项旧成果/14085条JSON样例逐SHA保留（后来66项11881样例仍按partial/failed保留），10中断+205未执行共215项队列。新入口`.worktree/runner-memory/output/full-generation-v128-4x32-resume-20261104/`，显式gpt-6.1-terra每60秒专项监控。状态见`agents/full_generation_20261104/status.md`，启动不表示全量PASS。

- 2026-11-05 浮点向量/AMO/AES64理论路径与当前实际日志剖析见[状态](path_scale_20261105/status.md)。


- 2026-11-09 [历史分支清理](historical_branch_cleanup_20261109/status.md)：25个本地分支完成审计，12个列入清理；脚本及隔离验证完成，原Git只读，交付Claude沙箱外执行。


- 2026-11-09 std-gaps与isarch的[六提交核对及合并影响](historical_branch_cleanup_20261109/std-gaps-analysis.md)：已证明无Git文本冲突、x0保留；方案B按指定范围仅迁分页补丁，剩余向量变更须精确候选验收。


- 2026-11-09 [std-gaps完整合入isarch](isarch_std_gaps_merge_20261109/status.md)：候选整合与限定实测完成，含新IR和向量边界验证。


- 2026-11-09 [origin远程历史分支清理](origin_branch_cleanup_20261109/status.md)：10条指定分支，网络受限，准备提交租约保护的外部脚本。


- 2026-11-09 [三仓全分支推送与暂存区清理](push_index_cleanup_20261109/status.md)：审计223条暂存和12分支，先发布后仅清索引。


- 2026-11-09 [暂存区外审计与清理](unstaged_cleanup_20261109/status.md)：52个工作目录审计完成，恢复79份、删除4538个文件；COW/MMU等独有实现及证据保留，未跑测试和哈希核对。

- 2026-11-09 [执行帧 CoW 合入与回调隔离](cow_local_frame_20261109/status.md)：候选7885b24d及限定验证完成；原.git只读，实际主线待快进。

- 2026-11-09 [MMU 实验最终结论与关停归档](mmu_symbolic_experiment/final-report.md)：停止旧预算调优，保留Markdown和处理后数据，旧运行中间产物已清理。

- 2026-11-12 scheduler 网络恢复独立候选：148项通过、补丁 --check 通过，生产未替换，待第82轮后合入。见[报告](pathmerge_remote_20261110/scheduler-resilience-report.md)与[设计清单](pathmerge_remote_20261110/scheduler-resilience-plan.md)。

- 2026-11-12 [修复版 emu campaign 报告](rust_testcase_20261112/campaign-20261112/report.md)：四场景各 1000 mutant，正式 3998 agree、2 次远端超时，独立重放 2/2 agree；语义分歧与 R-XS-001 均为 0。模型探索仍 partial；历史失败、节点分担与耗时见报告。

- 2026-11-28 [T3 Rust testcase 与差分执行](rust_testcase_20261112/status.md) 已完成审查及移植，本机与 4090 各 5 份对照一致。 [验收报告](rust_testcase_20261112/report-review-port.md)


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](pathmerge_remote_20261110/scheduler-hotreload-report.md)。

- 2026-11-12 [原 LOAD / STORE 路径缓存实验](fuzz_strategy_20261112/exp/cache/result.md)：双格式 partial 快照已生成；LOAD 子集／单远端通过，STORE 路径身份认证失败，全类集合未验证，按 brief 不改 Rust；不作 cache-v2 验收。

- 2026-11-13 [缓存独立启动 fuzz](fuzz_strategy_20261112/exp/cache-fuzz/status.md)：E-cfg双缓存及限定检查完成，582／584类三份身份一致，初始corpus全部judge，各50/50 mutant认证，4090复用加载完成。来源partial／68条排除区错误及全开未收敛局限保留，未Git提交。

- 2026-11-14 [通用合并第3b块](fuzz_strategy_20261112/exp/fullsym-diag/impl-3b-result.md)：活跃性同步常量剪边，测试与release通过；E-cfg改后超时／137、无完整DAG，语义验证及后续全符号运行停止，待定位资源增长。

- 2026-11-14 [通用合并第3c块](fuzz_strategy_20261112/exp/fullsym-diag/impl-3c-result.md)：读取条件指数复制已定位并修复；E-cfg完整及582／67双向语义认证通过。全符号LOAD／STORE各一次超时，仍未完成，不宣称整体性能收益；未提交。

- 2026-11-14 [全符号第3d块两小时对照](fuzz_strategy_20261112/exp/fullsym-diag/impl-3d-result.md)：3c LOAD／STORE均complete、各3/3新代表judge通过；3a LOAD触发RSS保护，STORE完整。基线STORE交叉抽查25分钟未完成，跨节点不推加速比；本轮请求全退，不改源码、不提交。


- 2026-11-14 [反馈消融前置审计](fuzz_strategy_20261112/exp/ablation/result.md)：全符号缓存含模型内部错误与现有Rust testcase不支持的前态，按brief停在输入范围决定点；完整corpus与四臂未运行，未提交。
- 2026-11-16 [反馈消融长跑部分结果](fuzz_strategy_20261112/exp/ablation/result.md)：通用复现修复及四臂小跑首请求一致通过；两STORE满12h外限退出，1/16组满2000，余组部分或未运行，无正式反馈效果排名。已补曲线与方差，待决定旧定义加资源或通用接口加入共同硬件输入域；本轮无在途计算，未提交。

- 2026-11-15 [通用合并第4块](fuzz_strategy_20261112/exp/fullsym-diag/impl-4-result.md)：逐区域／SMT计时完成，查询实验负收益撤回；最终8回归及18份代表完整judge通过，8项请求全退出，未提交。

<!-- fullsym-plat-current -->
- 2026-11-15 [全符号香山平台 LOAD／STORE](fuzz_strategy_20261112/exp/fullsym-plat/status.md)：冻结 `78a2f132` 的12项探索已收尾，主两项外限124；旧配置两项完整且各6/6抽查通过，PMP为主要新增求解热点，不转署T1后续MMIO配置。

- 2026-11-15 [PMA 与 CLINT 禁区设计](fuzz_strategy_20261112/exp/pma-target/design.md)：PMA 解析／编码收进 RISC-V target，九段权限、实际接线、测试范围分开；Sail 能力缺口及缓存迁移已列明。只读调查，未实施、无动态 PASS。

- 2026-11-15 [PMA 第1、2步独立候选](fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)：迁移及namespace完成，44项定向、release和新旧配置启动通过，九段编码一致；未提交、待review，禁区仍未实施。

- 2026-11-15 [PMA 后续修订](fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)：用户取消namespace，仅保留根表与同表可选元数据；同树44项及release／真实启动复验通过，未提交；禁区不再需要调用前置条件接口，本轮未做。

- 2026-11-15 [PMA 第1、2步合入](fuzz_strategy_20261112/exp/pma-target/impl-merge-1-result.md)：`isarch@1205968e`，单一根表、target归属及旧编码／缓存兼容完成；44项定向、fmt、release和真实启动通过，指定工作树已删除，不push。先前候选说明仅指合入前状态。

- 2026-11-15 [普通非对齐与 PBMT 候选](fuzz_strategy_20261112/exp/pma-target/impl-misalign-result.md)：父仓库 `775031d4`，严格 IR／30/30 judge／策略单测完成，只提交任务分支，不合并、不push。

- 2026-11-20 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶认证开销)：同一根区域的错误叶共用求解器。全符号 LOAD／STORE 十分钟 NA4 累计 check 秒数下降，PMP=2 和场景回归通过。完整 DAG 待验。

- 2026-11-15 [普通非对齐合入](fuzz_strategy_20261112/exp/pma-target/impl-misalign-merge-result.md)：Sail bddb0d29／Isla 8799be8e，逆序回归修复，32/32 judge；原子不合，其他运行冻结。

- 2026-11-16 全符号超时接续：内存统计已提交独立分支9b182bdd，9＋6项有限测试与release通过；最终64GiB复验待本机准入，LOAD排队30分钟取消、未执行，STORE未投，无RSS／分账实测或遗留进程。旧11bc6c2b及32GiB结果仅作历史证据，不合并／push。[本轮记录](fuzz_strategy_20261112/exp/fullsym-timeout/mem-run-result.md)。

- 2026-11-16 [全符号短探针实测](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)：undo双T16在约13分钟收尾，预算失败仍93—95%，STORE后段RSS增长更快；两项取消确认，无遗留。优先考虑减少长区域查询／失败重试，未改执行器或提交。

- 2026-11-16 [全符号预算与证明复用续轮](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)：A／B／C／D均未整体过门并已全收尾；D43项有限验证通过但12分钟比值不达标，不judge／延长／提交。后续从12分钟逐级升级，单次含外限≤2h。

- 2026-11-16 配置二分收尾：9项STORE短探针全部退出确认；PMP组为主要预算失败诱因，非对齐继续放大；双关约9.8m完整，PMA字段不是已测主因。缓存方向暂停，不改源码、不提交。[差异、数据与模型建议](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-16 [通用SMT查询去重](fuzz_strategy_20261112/exp/fullsym-timeout/iter-dedup-result.md)：53a83324独立提交，16项有限回归与最终6/6 judge；保留供分段整合，真实叠加与全域非退化尚待验证。

- 2026-11-16 [judge成本与通用预筛](fuzz_strategy_20261112/exp/ablation/raw/judge-cost/result.md)：独立96c41a82候选，64＋32逐字段一致、4回归；固定mutant认证18.21×，真实25.6分钟76个完整硬件观察，6分歧另列、20取消失败排除；所有请求退出，未提交／合并。

- 2026-11-17 全符号合并单线：独立fef41037，30秒T32曲线显示翻译仅占0.262%、Z3主导，不做A；整函数重复性前缀不足，不做B。通用事件过滤配置化及诊断保留，10项定向/fmt/release、6/6 judge通过；基础配置未改，无在途，完整DAG目标未达。[结果](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 求解器定位任务1收尾：独立62de535c修复dump枚举名字冲突并加有界导出，5项回放/fmt/release通过；T32/30秒捕获第2/4/6/8轮，离线每批≤1分钟。公式增长与进程状态共同影响，收窄/切片/命名前缀/策略均未压平，未改生产策略，无本路在途；完整慢因及完整DAG仍未解决。PMP开启judge由另一会话负责。[证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 进程内差距定位：独立69a12005，T1/4/8/32短测＋10项同Context配对确认原RegionQuery增量/搜索状态可放大约4倍，但fresh有慢反例，不改生产策略；6项回归/fmt/release通过，7项均退出。完整DAG及13倍精确分摊仍未完成。[当前状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 fresh A/B收尾：独立a8051515，native全量fresh未改善，改做迭代边界前缀固化（默认关闭）；10项定向/fmt/release、6/6 PMP OFF judge通过。LOAD同第9轮34.76→19.54秒，STORE仍退化，未默认启用或签全域非退化；11项已退出，性能最长1分钟，无本路在途。[状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 断言义务收尾：修好本分支3项回归（96c41a82均通过），最终区域107/107、查询去重11项及6份旧judge通过；T32短测推进到64轮展开但未完成出口提交，五份PMP输入仍未完成验证。12项任务已退出，保留默认关闭候选；未push/合入，后续选项见报告。 [证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 义务域修订停止：4份补采检查在入口/前序/类型域下cfg=0x10、A=NA4反例仍SAT，固定模型复核通过；加回自身成功条件才UNSAT。按停止条件停STORE30秒，T32终态/分钟32→14，目标完整提交0；107区域/14查询义务/2诊断回归通过，2探针均退出，默认关闭未提交。 [证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 常量假断言死臂收尾：指定segment-dedup树HEAD1d0f0f62+未提交前置/修补，两处复用带完整守卫的死臂事务；T1–T4、111区域（5忽略）/14查询义务/fmt/release通过。30秒T32/4090的STORE吞吐24→48、LOAD48→72个终态/分钟，但完整64轮提交均0、RSS上涨，按简报不升级；pmp2开启侧judge未完成，双方后态一致及目标下游耗时未验证。9任务已退出，无本路在途，不提交/合并/push。 [证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


- 2026-11-17 [纯函数摘要原型](fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)：指定 516b4608 独立树完成通用分析与 2–4 轮摘要复用等价／失效验证；24 定向、真实 IR 1、111 区域（5 忽略）、14 去重义务通过。默认关闭、未提交，无在途；真实 64 轮只留方案，未运行。


2026-11-17 死臂候选2分钟对照收尾：516b4608仅加默认关闭诊断，1项只读/111区域（5忽略）/14去重义务/fmt/release通过。四项T32/4090、程序2m/包装130s/scheduler3m全退出；候选STORE/LOAD均52轮、完整64轮提交与出口开始均0，限时截在展开。单轮中位约0.43→3.8秒且check0；RSS约8GiB、末段约3.2GiB/min增长。目标下游无样本，不升5/10分钟；未提交，未动他路。 [证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


2026-11-17 每轮耗时归因收尾：f3cf4715仅默认关闭诊断，同二进制T32/4090的STORE关/开30s各一次；1项分账/111区域（5忽略）/14去重义务/fmt/release通过。native push/pop/assert占增长65.27%（16–25轮53.03%），CPU样本约73.2%循环栈经过Z3_solver_push→内部化/位爆破；保存点克隆仅3.19%，未归因时间10.95%。已按>=50%停止，不升档、不跑LOAD、不实施方案；2项退出、无OOM，不提交，未动他路。 [证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。

- 2026-11-17 延迟Z3作用域收尾：独立a286b00c默认关闭候选，T1–T5/区域116（5忽略）/去重义务14及fmt/release通过；额外事务1项基线同失败。30秒斜率STORE/LOAD下降43.5%/42.0%，2分钟64轮提交30/29、基线0/0；RSS10.38/10.51GiB、下游22–26秒及终态下降仍待处理。PMP两输入judge未完成，完整DAG未验收。10项均退出、OOM0，无在途，不提交/合并/push。[报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域)。


<!-- lazy-pmp2-judge-current -->
2026-11-17 延迟Z3作用域PMP=2补验：96549e16/原冻结程序，--timeout为逐路径预算；放宽墙钟至5分钟后双方均进入resident。关闭侧sample0未接纳、sample1接纳一次，147个后态寄存器及内存/返回与历史普通模型一致；开启侧恢复1923路径后32GiB scope OOM，成对语义未验收，按停止条件不升10分钟。6项全退出/无在途，源码与基础配置未改、无Git写操作。[证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域-pmp2-judge)。

- 2026-11-17 [区域预算可配置](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域预算可配置-1-关闭)：96549e16独立候选完成TOML/CLI与-1关闭，118区域/14去重义务通过；LOAD/PMP=0短档未重现预算热点，未签真实收益，8请求均退出，不提交。


- 2026-11-18 [分段去重线开关迁移](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#分段去重线环境变量改配置)：16项TOML／CLI及默认对照、有限回归完成；PMP=2本机310秒仍在探索，语义复验未完成，全部退出。Git操作依brief留Claude，不签整体合入PASS。


- 2026-11-18 [延迟作用域语义签收（第二次）](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收第二次15-分钟窗口)：本机T32/96GiB、900s包装/1000s外限，403.234s完成两输入judge；sample0未接纳、sample1唯一接纳且后态/内存/返回同关闭侧与历史模型，有限签收PASS。scope峰68.816GiB/OOM0，无本任务遗留；探索partial/394路径超时，完整DAG/全域等价未验证。首次310s超时报告保留，源码/配置未改、不提交。


- 2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。[结果](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-生成-dag)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因)。

- 2026-11-18 [合并历史共享候选](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并历史共享)：限定回归和LOAD内存对照完成；PMP=2 judge触96GiB OOM，按停止条件收尾，语义未签收，8请求全退出。


- 2026-11-18 [共享合并历史语义签收](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享合并历史语义签收)：冻结最终程序在本机190GiB完成PMP=2两输入有限签收，scope峰111.471GiB、OOM0；sample0未接纳，sample1唯一接纳且全字段同关闭侧／历史模型。探索partial、完整DAG未验收；所有请求全退出，无Git写操作。

- 2026-11-18 [resident分批恢复](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#resident-judge-分批恢复)：4260路径／solver峰32、scope峰7.355GiB；接纳和后态同历史，守卫编号导致严格历史字节检查FAIL，按停止收尾，4090未测，无在途、未提交。


## 欠账验证（isarch@fe2c9e08）

2026-11-18，当前fe2c9e08的PMP=2两输入与4090／62GiB以内judge均通过有限语义签收：本机3618路径、scope峰5.112GiB；4090 2847路径、scope峰4.706GiB，solver峰均32、OOM均0。sample0未接纳、sample1唯一接纳且前后状态／内存／返回同参照。两项均已退出；探索仍partial，完整DAG／全域未验收，不改源码或Git。共享controller继续服务另一会话任务。 [结果与证据](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)。


<!-- ast-simplify-20261118 -->
2026-11-18 [表达式化简与共享](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#表达式化简与共享)：现有Z3化简／共享已生效，5份PMA离线对照无稳定正收益，按brief不实施；6请求全退出、OOM0，未改源码或Git。

- 2026-11-18 [配置统一迁移](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移)：指定树实现及限定验证完成，树外现用配置迁移补丁待应用；未提交。

- 2026-11-18 [共享终态保存历史语义签收](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享终态保存历史语义签收)：6ff879d5本机PMP=2两输入有限签收及1项非空记录缓存往返通过，scope峰4.763GiB／OOM0；探索仍partial，5请求全退出，未改源码或Git。


- 2026-11-18 [平铺队列合并候选](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺队列合并angr-式)：九项四模式、默认回归及六项短测完成；支持域变化使终态收益不能归因，不合并／judge，无在途。


- 2026-11-18 [无 SMT 与内存修复配置整合](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-与内存修复并入新配置结构)：任务分支fc7cc763合入新版配置，四字段归solver；限定回归及默认样本一致，30秒LOAD零check、72个uncertified异常候选。完整DAG／新版本PMP=2未验，全部退出，未push或移动主线。

- 2026-11-18 [区域合并利用率第二轮](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)：任务分支d9491ef9合入新基线；无SMT八项T32四组合完成，深度34/采样事务66、RSS峰4.206GiB。不限深度把上限回退移至构造子解包，正常候选吞吐未提高；全退出，不合回isarch、不push。


- 2026-11-18 [构造子解包回退](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退)：80份现场证不可行；默认关闭候选受测版五分钟正常终态下降，最终守卫冻结修补18项通过，性能待复验；15请求全退出、不合入。

**2026-11-18 平铺合并第二轮**：预算内循环候选76235a36完成限定回归，真实循环死臂拒绝/PMP64提交0，PMP2两模式judge未完成，不合入、无在途。[报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第二轮)。


<!-- baseline-regress-20261118 -->
2026-11-18 基线回归核对完成：4090/T32、逐路径120秒/包装130秒/外限150秒，fe2c9e08与fc7cc763的LOAD均32次PMP64提交、最远64；scope峰8.151/8.059GiB、OOM0。旧32与平铺递归0统一重算仍成立，但平铺的逐路径预算为30秒且使用候选构建；本轮未复现主线归零，不触发提交二分。两项124全退出、无遗留；完整DAG/STORE/全域未验，无源码或Git修改。 [报告](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基线回归核对)。

- 2026-11-18 [区域默认值有限语义签收](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域默认值语义签收)：d9491ef9新/旧默认PMP2两输入均逐字段一致；最大区域12、未触旧预算边界，partial不签全域。全部请求退出，未改源码、未提交Git。

- 2026-11-18 [PMA查询搜索成本拆解](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解)：五份导出通用等价改写后check2.261–3.340秒，43次有效证明UNSAT；互斥目标复用有方向差异。仅离线，全部收尾，无源码或Git写操作，未签线上收益。


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮完成共享区域规则。实验分支 `dc88afe0`，实测核心 `d2591776`。ITYPE 与旧基线及两组织者逐字节一致，两种缺省无序的 PMP=2 judge 有限签收，区域串行和 8 线程各 150 项通过（5 忽略）。PMP64 历史配方 32／32，默认加 defer／lazy 1／2。旧档 StateMerge 占 4.83%，访问日志整表改造暂缓。8 个请求退出、OOM 0。 [统一完成](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-unified)。


<!-- fold-const-20261118 -->
2026-11-18 [条件恒值折叠](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠)：指定候选完成统一结构判定、有限验证与16项探针；已定位死臂归零但正常候选速率下降，默认关闭、不做judge、不提交合入。

<!-- arm-error-leaf-20261118 -->
2026-11-18 [臂内执行错误叶子](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)。默认关闭候选已同步 isarch，限定回归通过，STORE 五分钟正常候选吞吐下降。
- 2026-11-19 [最新缺省无 SMT 长跑](fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑最新缺省)。`4e0ad168` 两项 `retry_operand` 均为 0。LOAD 到两小时有 518 个未认证正常终态，STORE 在 105.42 秒发布部分缓存，完整 DAG 待达。

## MRET 冒烟配置定位（2026-11-29）

默认 MRET 冒烟通过。定向 STORE 配置若用于自由 MRET 前态，需补齐特权级白名单及 MPP 合法域。 [定位与验收](path_merge_calibration_20261128/result-mret-hypervisor.md)

## 循环拆片的片间并行（2026-11-29）

已复现多前沿交付和内层回滚阻塞，区域事务方案已记录。 [议题状态](path_merge_calibration_20261128/status.md) · [实施方案与证据](path_merge_calibration_20261128/result-slice-parallel.md)

保存点回滚已在私有候选 `715c8496` 修复，1,260 格逐格一致。多前沿交付协议待实施。 [修复与验证](path_merge_calibration_20261128/result-savepoint-rollback.md)

递归控制量保持合并的私有候选 `c3306a2b` 恢复 SD 首片 5 笔 PTE，写侧 PMP 短档仍超出目标。L14 和矩阵复验完成。 [结果](path_merge_calibration_20261128/result-recursion-guarded-keep.md)

## 页表递归返回阶段的共享守卫（2026-11-29）

私有候选 `63df97b2` 将布尔有限域证明的残余断言一次化简，SD 短档恢复到约 79 秒。`n=2` 第二段返回为 76.52 秒，SD 长档到 `n=4` 首段，整组出口待验。 [定位与复验](path_merge_calibration_20261128/result-ptwalk-return.md)

LOAD `n=2` 首段原生查询在 `63df97b2` 已存在。私有候选 `7cc8ae47` 在 4090 上完成首段实际 RAM 读取，第二段 PMP 到限，SD 第二段写入与基点同量级。 [结果](path_merge_calibration_20261128/result-load-native3.md)

## 跨片断言与跨段成功守卫（2026-11-29）

私有候选 `9b7ba5af` 已验证互斥断言略过、守卫缩写与保存点恢复。冻结 SD 的后段 PMP 和后片首段墙钟仍超过 1.5 倍门槛，矩阵 1,260 格逐格一致。 [报告](path_merge_calibration_20261128/result-segment-carry3.md)

## 后续段与后续片化简代价（2026-11-29）

私有候选 `4fc6865b` 将 SD `n=4` 首段译址由 234.44 秒降至 126.92 秒，1.5 倍墙钟门槛仍未达。LOAD 守卫缩写下的读宽单测通过，真实第二段读宽到限缺测。 [报告](path_merge_calibration_20261128/result-history-cost4.md)

## 共享首段与同片段间缩写（2026-11-29）

isarch `f8838649` 的四片共享首段译址（约 46 秒一次）和 `734a5699` 的回边历史定义缩写已合入；同片后续段单次化简达 1.5 倍门槛，整段译址墙钟仍超出，修复在 `prefix-share8`。 [共享首段](path_merge_calibration_20261128/result-shared-prefix5.md) · [历史定义缩写](path_merge_calibration_20261128/result-seg-defs5.md) · [译址分账](path_merge_calibration_20261128/result-translate-growth7.md)

## 2 小时长跑新卡点与 clause 筛查（2026-11-29）

`d995a40c` 两场 2 小时仍 partial；区域外 `Ok` 分支查询（`result-branch6`）与拆片后段宽符号致 CLINT 停顿（`seg-width7`）在修。clause 筛查第一批的配置缺口与 CSR 回调已修（`edc514af`、`cbceeaab`）。 [长跑](path_merge_calibration_20261128/result-c-2h-now.md) · [CLINT 诊断](path_merge_calibration_20261128/result-clint-admit6.md) · [筛查](path_merge_calibration_20261128/result-clause-screen.md) · [CSR 回调](path_merge_calibration_20261128/result-csr-callback6.md)

