# 按需求解：不让增量 Z3 栈随每条路径同步，需要时才求解（参考 Angr/claripy）

## 目标（用户 2026-11-18 要求）
Angr 的约束是每个状态带一份集合，用到时才交给求解器，没有跨状态的 push/pop 栈。Isla 现在每条路径带增量 Z3 solver：分叉时 push/pop、事务回滚；我们已经量到每轮增长约 65% 来自 Z3 push 内部化，保存的路径各持一个冻结 solver（judge 内存曾随路径数线性增长）。要评估并实现一个**可切换的"按需求解"模式**：路径只保存**持久化（共享）的约束/定义列表**，求解器在真正需要时才物化，并配合结果缓存。defer、no_smt 已是部分延后；本任务是把"求解器何时存在"也延后。

## 工作树
`.worktree/isla-on-demand-20261118`，分支 `exp/on-demand-solve-20261118`（基于 isarch@fe2c9e08）。只改此树。

## 步骤
1. **只读设计（先交一页再实现）**：现在 Solver 的生命周期（`isla-lib/src/smt.rs`、`smt/transaction.rs`：start_transaction/提交/回滚、checkpoint、`Solver` 随 `LocalFrame` 克隆/保存的方式、resident judge 怎样恢复 solver）；哪些查询类别需要即时答案（分支可行性、区域出口检查、必需查询、断言义务）；一个"持久约束列表 + 按需物化 solver"的契约：约束列表怎样在分叉间共享（持久链/Arc）、何时物化（只在真实 check 时，物化时按哪个前缀、增量复用哪些）、结果缓存键（约束集合的规范化标识 → sat/unsat/model）、与事务回滚/区域合并/lazy_z3_scope 的关系、对 judge 恢复的影响。若必须改默认模式语义才能成立，停下报告；改动只许在新模式里。
2. **原型（TDD）**：运行时开关 `solver_mode = "incremental"`（默认，行为不变）或 `"on_demand"`（TOML `[execution_limits]` + CLI flag，不用环境变量）；新代码放新模块；先小测试（单次分支查询、事务回滚、缓存命中），再接真实路径。不支持的场景明确 panic 或拒绝，不写 fallback。既有区域 120/5 忽略、去重/义务 18、共享历史 4 项不变。
3. **收数据（先小后大）**：同输入同 T32 增量 vs 按需对照（30 秒/1–2 分钟起）：真实查询数与耗时、Z3 push 次数及时间占比、每路径内存、RSS 斜率、PMP 64 轮提交、终态/分钟；注意按需模式每次物化的重新内部化代价，要量化缓存命中率。
4. 报告：设计、数据、风险（尤其重复内部化代价）、推荐下一步；不合并。

## 规则
- 只改本工作树；git 写操作由 Claude 做；不动 Sail 模型/基础配置/其它工作树；防御性编程不写 fallback；Isla 保持模型通用；中文。
- 实验走 scheduler（本机或 4090，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；有别的 Codex 任务在跑，由 scheduler 调度，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「按需求解」（写前重读、局部编辑），原始数据放 raw/on-demand-solve-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；设计要求改默认模式语义；RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加要求：配置位置（用户 2026-11-18）
path merge 的参数应是全局的，不属于 region_options。本任务**新增**的开关一律放在 `[execution_limits]` 顶层（与 `path_merging`、`region_step_budget` 并列）并配同名 CLI flag，不要加进 `[execution_limits.region_options]`；已有 region_options 字段本任务不搬动、不改名（统一迁移由 Claude 另做）。
