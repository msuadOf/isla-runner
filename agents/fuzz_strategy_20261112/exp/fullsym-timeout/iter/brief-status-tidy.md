# 整理 STATUS.md：从 124 KB/390 行的流水账收敛成当前看板，旧内容完整归档

## 背景与用户要求（2026-11-18）
用户："你可以维护一下 status.md"。`/data1/baiyifan/workplace/isla-runner/STATUS.md` 现在 124,320 字节、390 行，今天追加了大量长条目；而项目规矩（`AGENTS.md`「文档权威关系」、`STATUS.md` 自己的「维护规则」节）要求：STATUS 只放"现在要做什么、做到哪、谁在做（按话题分段，只留最新）"，**待办完成立即删除**，详细证据在 `specs/TODOs.md`、`docs/RESULTS.md`、`agents/<topic>/status.md`、`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`。需要把它整理成一个可读的看板。

## 做法（详细）
1. **先备份归档，不丢信息**：把当前 `STATUS.md` **原样**复制为 `agents/status-history-20261118.md`（顶部加一段中文说明：归档时间、原因、"STATUS.md 已收敛，本文件是整理前的完整内容"），并在 `agents/overview.md` 的议题入口里加一行指向它。归档文件与新 `STATUS.md` 都由你提交（见规则）。
2. **重写 `STATUS.md`**（目标：≤ 约 250 行、每条尽量 1–3 行，只写结论与指针，长证据一律用链接指向 `result.md` 的章节或 `agents/**`）。结构（保留现有话题分段的标题风格，T1/T2/T3 与 scheduler 小节不能丢；其中已完成且无后续的旧条目删除，已合入并稳定的只留一行"已合入：…（commit/日期）"）：
   - **顶部：当前总目标与进度一句话**（T1：前态全符号 LOAD/STORE 各 ≤2h、无 error/panic/未完成路径、产出完整 DAG；现状：仍未达成，整条根区域合并成功率 0%，首发阻塞链见下）。
   - **用户决议清单**（每条一行：决议 → 现状：已落实/进行中/未做 → 指针）：见下方"素材"。
   - **进行中的任务表**（任务名｜分支/工作树｜做什么｜状态｜报告章节）。
   - **未合入分支表**（分支｜内容｜建议：合入/放弃/暂缓/待你审核｜原因）。
   - **待用户决定**（编号清单）。
   - **T2/T3/scheduler 等其它话题**：沿用现有最新状态，压缩；已合入完成的 scheduler 子节（网络恢复、单任务内存保护、分派跳过不可达节点、普通非对齐访问、延迟 Z3 作用域待办、合并历史共享候选等）只留一行"已合入"。
   - **维护规则**节原样保留。
3. **事实核对（不要只信我给的素材）**：用 `git`（父仓库、`isla/`、`sail-riscv/`）、`git worktree list`、`ls .worktree`、`~/.codex-companion/state/*/jobs/*.json` 的状态（只读）核对：哪些分支已合入 isarch/master、哪些工作树还在、哪些 Codex 任务在跑；有出入的以实际为准，并在整理报告里列出差异。**不要启动或取消任何任务，不要动任何分支/工作树，不要改 scheduler**。
4. **其它规则**：中文；链接按文件相对位置写；不把本机绝对路径写进可提交文档（`STATUS.md` 里用仓库相对路径，链接写相对路径）；术语遵循 `TRANSLATOR.md`（fuzzing 语境写 corpus / corpus entry）；不改 `agents/**` 的历史记录；**工作区里有用户未提交的改动（`AGENTS.md`、`TRANSLATOR.md`、`agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`scheduler/nodes.conf` 等）：不要碰、不要提交它们**。
5. **提交**：只 `git add STATUS.md agents/status-history-20261118.md agents/overview.md`（先看 `git status`，确认 `agents/overview.md` 里你的改动只有那一行，而它在工作区里**已有用户的未提交改动**时，**不要**把 `agents/overview.md` 加入提交——改为把指针写进 STATUS.md 顶部，不动 overview），提交说明中文、白话（前后对比：整理前 124 KB/390 行，整理后 N KB/M 行，旧内容见归档）；不 push。
6. 完成后在 `result.md` 不用写章节；直接在最终回复里给：整理前后行数/字节、保留与删除原则、与实际核对的差异清单。

## 素材（2026-11-18 晚的最新状态，我整理的，供你对照核对）
**用户强调的决议与现状**
- 探索限制一律缺省不设，只保留时间/内存（三令五申）：进行中——workaround 目录已删（Sail 8b454ed1、Isla bebb68fd、父仓 3a801f71，已合入）；去除限制 A1（枚举/样本输出，分支 fix/no-limits-enum-20261118）、A2（执行核心，fix/no-limits-core-20261118）、B（父仓库残留，fix/no-limits-parent-20261118）在跑；之后派全面复核。
- 默认忽略寄存器/变量读写次序，只考虑赋值关系（TOML `[execution_limits.path_merge] ordered_events` 缺省 false）：进行中，在平铺统一任务里。
- 平铺与递归同一套代码，只换组织者：共享核心与局部化已合入 isarch（isla 0bc1af75，缺省 recursive）；统一剩余策略的续跑任务（线程 01a1ed86，exp/flat-merge-20261118 工作树保留）在跑。
- 内层合并失败不连累外层：已合入（commit ef42b028 实现、9b70967e/ddddefc8 Rust 测试、0bc1af75 共享核心）；Sail 端到端测试（test/path-merge，分支 test/sail-nested-merge-20261118）在做。
- 有/无 Z3 共用一套逻辑：20 处下沉已合入（isla ef5e571b），保留 1 处（候选帧复制）；准则在 isla/agents/guides.md。
- 被过滤的模型异常 throw 处丢弃：分支 perf/region-filtered-exception-20261118（5e11baee，含整合候选，不能直接合）→ 新分支 perf/filtered-exception-isarch-20261118 重做中，做完立即合入（用户："做完了赶紧 merge"）。
- Z3 超时：路径直接 dead；但进程最终必须以非 0 专用退出码退出、结果不算数：任务 perf/solver-timeout-dead-20261118 在跑。
- 配置布局：path merge 参数放 `[execution_limits.path_merge]`（全局/局部/诊断）、`.solver`，旧字段不兼容：已合入。
- 不用环境变量做配置：已合入的做到；旧实验分支里还有 `ISLA_*` 环境变量开关。
- 新任务用 gpt-6.2-sol，提示词写细：文档已更新；更早启动的任务仍是 6.1-sol。
- 性能候选合入前要语义签收（judge）；新性能门=队列排空并写出摘要的墙钟，限时内排不空时联合比较末段队列趋势/已结束根/根成功率；终态/分钟退出性能门（进展指标重定，result.md「进展指标重定」）。
- 保留值原则（手册定义的非法→按非法指令建模；手册未定义→断言；WARL→按手册合法化）：Sail 分级修改分支 fix/sail-reserved-classify-20261117（1b0d520e）等用户审核，不合并。
- 原子相关改动单独分支不合主线：feat/atomic-20261115（父/isla/Sail）。
- 历史里清除 .ir：等所有后台任务结束后统一重写历史，现在不做。
- 删 worktree/目录前确认 scheduler 队列未引用：平铺工作树 .worktree/isla-flat-merge-20261118 因此保留。
**今天合入 isarch 的主要内容（isla）**：延迟 Z3 作用域、共享合并历史、resident 分批恢复、模型异常过滤（终态处）、慢查询导出、配置新结构、无 SMT 开关＋终态保存共享历史、区域默认值（深度不限、预算关闭）、有/无 Z3 统一、区域测试并行隔离、内层合并失败能力测试、共享区域核心＋局部化（0bc1af75）、workaround 目录删除（bebb68fd）、guides 准则；父仓库：调度器热交接（master 62408cf5 起）。
**未合入（isla）**：perf/fold-const-cond（倾向合入，改名 prune_constant_branches）、perf/arm-error-leaf（倾向合入）、perf/finite-domain-enum（合入前去隐式 64 上限）、perf/merge-poison-slots（并入最新 isarch 中）、perf/region-filtered-exception（见上）、exp/merge-all-candidates（整合探针，不合，拆开合）、perf/ctor-unpack（建议放弃，被折叠恒值取代）、perf/merge-concrete-values（暂缓）、exp/on-demand-solve（建议放弃）、perf/merge-poison-slots-probe（可删）；旧线 fix/fullsym-*（lazy-z3-scope、no-budget、eager-join、no-smt 已被取代待删；pma-query、pmp-judge-samples、defer-exit-check、loop-segment 待核；含 ISLA_* 环境变量开关）、exp/pure-summary（设计上不合）、fix/fullsym-timeout-iter-* 一批（应已被取代）。**Sail**：fix/sail-revert-symbolic-patterns-20261118（2edce019，等审核，建议等有限域合入后无 SMT 重测）、fix/sail-reserved-classify-20261117、fix/zvksha2-sew-assert、model-fix-vd-nf、codex/visg-lookup-r85（老的待核）。**父仓库**：feat/atomic-20261115、float、memory（老的待核）、fix/runner-workaround-refs-no-limits-20261118（已手工应用，可删）。
**后台进行中的任务**：去除限制 A1/A2/B；平铺统一完成（含忽略读写次序）；求解器超时 dead＋非 0 退出码；SMT 等价改写（perf/smt-rewrite-20261118）；未激活槽合并并入最新 isarch；过滤功能的可合入分支；Sail 端到端测试；本整理任务。
**待用户决定**：旧分支/候选取舍（上面的建议是否同意）；旧分支是否派只读核对；AGENTS.md 与 specs/TODOs.md 里清理 workaround 引用的补丁已应用到工作区但未提交（和用户自己的未提交改动混在同文件，用户提交）；scheduler/nodes.conf 的优先级改动（本机 100/4090 50，与"4090 优先"相反）是否有意；非 isarch 路径上的限制（isla-axiomatic/litmus/footprint）是否处理；DAG 入口缺省合并对其它入口的影响；T2 会话变异权重配置（.worktree/isla-ablation-judge，未提交）；Sail 两个分支何时审核。
**T1 阻塞链（整 clause 根区域合并，原 IR）**：根成功率仍 0（LOAD 0/15、STORE 0/4）；依次：根自身准入 state_effect（defer_call_effect_checks 候选）→ privLevel_bits internal_error 兜底臂（有限域枚举/过滤）→ XLEN 无效编码（掩码切片推导）→ translationMode internal_error（过滤 throw 处丢弃已越过）→ satp_mode_width_forwards exit match（filter_match_failures 已越过）→ translateAddr pc13 的 smt_error（新，未解）。还原宽度写法的 IR（Sail 还原分支）：访存调用内根成功 LOAD 310/394、STORE 187/291，后代合并阶段失败向上传播 LOAD 28/84、STORE 27/104（translateDataAddr union_payload、clint_store register_sequence），局部化后上界 LOAD 85.8%/STORE 73.5%。合并能力缺口清单（循环继续臂独立保留、根区域交付多片段、受守卫出口）还没有任务。
