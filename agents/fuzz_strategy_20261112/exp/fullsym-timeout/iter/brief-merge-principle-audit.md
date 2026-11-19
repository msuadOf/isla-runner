# 简报（只读审计，astra）：还有哪些地方违背"能合并就合并"原则

只读：不改源码、不跑 cargo/isarch、不写 git、不开后台进程、不派二级子代理。产出 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/merge-principle-audit.md`（中文，先结论后例子）。

## 用户原则
所有能 path merge 的都要 merge，寄存器读写顺序也忽略，能合并就合并，有问题想办法合并。不合并会让后续路径集体翻倍、时间翻倍。缺省值不得按短测路径数决定。改动面大不是理由，目标是通用化的符号求解引擎。

## 要审计的范围（isla 子模块当前 `isarch`，`isla/isla-lib/src/executor/` 与 `smt/`、`primop*`、`config.rs`）
逐项找出**违背该原则**的地方，每项给：位置（文件:函数:行）、现行为、什么情形下保留为独立路径或拒绝合并、违背原则的程度、应改成什么（想办法合并的具体做法）、估计影响面、优先级。至少覆盖：
1. 全部合并拒绝原因：`SpeculativeRejectReason` 各变体及 `is_join_rejection` 之外的变体（`union_payload`、`incompatible_state`、`state_effect`、`RegisterSequence`、`RelaxedRegister`、`LoopHistoryMismatch`、`FragmentLimit`、深度/预算/采样状态相关等），说明每一种在何时触发、是否可以改为合并。
2. 缺省关闭的合并相关开关与候选：`merge_concrete_values`（用户已裁定应缺省开）、`prune_constant_branches`、`arm_error_leaf`、`defer_call_effect_checks`、`filter_model_exceptions`、`filter_match_failures`、有限域枚举、`ordered_events` 等，逐个说明缺省值、应否缺省开、依据（以原则为准，不以短测数据为准）。
3. 区域准入限制：`try_region` 的准入条件（直接内存写、Custom/Constrained 读、设备 I/O、不支持的效应、循环回边、调用深度、函数摘要）里，哪些是可以消除的"不愿意合并"，哪些是真正的语义障碍；对后者给出"想办法合并"的设计思路。
4. 到达时点与范围：外层合并失败后局部保留（Adaptive/Force 模式）、两片段嵌套直接各自保留、`count > 2` 才分组、根发布 k 个任务等处，是否有"本可合并而没合并"的情形；循环回边与续配（loop continuation arms、root multi-fragment delivery、guarded exits）这三个未做的合并能力缺口的现状与设计。
5. 值与表示：不同宽度位向量、union 负载、Uninit/Init/Poison、vector 长度不同、struct、string、I64 等的合并规则缺口（与 `total-merge-design.md` 任务衔接，不重复其设计，只列缺口与证据；该任务可能尚在进行中，不依赖其产出）。
6. 寄存器与内存：读写顺序、读足迹、条件读、内存写、事件次序相关的限制。
7. 非 region 的合并（调用返回、有限域/枚举、SMT 辅助合并 `merge_val` 等）里的类似问题。
8. 日志证据：`.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log`（`merge_value_reject`、`local_join_rejected`、`merge_value_summary_key` 等）和 `groupmerge-review.md` 的统计，把代码里的缺口与实际拒绝次数对上，按实际影响排序。

## 输出
- 汇总表：缺口 × 位置 × 现拒绝次数/证据 × 是否违背原则 × 建议 × 优先级。
- Top 10 优先修复清单，每项一段设计概要与测试建议（可对应 `isla/test/path-merge` 场景目录的分组 A/B/C/D）。
- 列出你认为**确有语义障碍**、不能合并的情形（写明为什么，以及用什么表示可以绕过，例如带守卫值），供用户拍板。
- 不要偏向已有实现；只以原则、正确性、通用性为准。

## 规矩
单步 30 分钟无进展就停下写报告。汇报先结论后例子。
