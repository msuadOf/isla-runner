# 区域里的臂抛出"被过滤的模型异常"（internal_error 等）：该臂直接丢弃，不要让整个区域失败

## 背景（用户 2026-11-18 更正我的理解）
整 clause 合并第二轮（result.md「第二轮：并入有限域枚举」）的当前首发阻塞：`translationMode` pc 63 → `sys/vmem.sail:214:17`，`satpMode_of_bits` 得到 `None()` 后走模型 `internal_error`，区域拒绝类别 `region_escaped`。我当时误以为必须把 `satp.MODE` 约束成合法域。**用户早已决定：这种终态（模型异常 `Error_internal_error`、`Error_reserved_behavior` 等）这条路径可以直接删（filter 掉）。** isarch 已有这个过滤（`[execution_limits] filter_model_exceptions = [...]`，CLI `--filter-model-exception`，合入于 isla dbfc6e70；匹配逻辑 `src/isarch/model_exception.rs`，只比较构造子名，通用；应用点 `src/isarch/samples.rs`、`src/isarch_main.rs:844` 附近），**但它只作用在路径走到终态、输出样本的那一刻**。区域推演里，臂执行中抛出该异常会作为"异常逃出区域"被拒绝（`isla-lib/src/executor/region_merge.rs` 的 `RegionRejection::ExitsRegion` → `SpeculativeRejectReason::RegionEscaped`，约 :228、:268、:325、:900、:1518、:2084），**区域根本等不到"终态被过滤"那一步**，过滤形同虚设，整个区域因此失败。

## 目标
让区域尊重同一个过滤配置：**区域内某条臂执行到抛出一个被配置过滤的模型异常时，该臂视为被丢弃的路径（等同"这条路径最终会被过滤掉"），区域用其余臂继续合并，不拒绝整个区域。** 语义依据：被过滤的终态在输出里本来就被删掉，所以在区域里提前把这条臂删掉，对**保留下来的路径集合**与最终输出等价；这和现有"乐观断言"（`AssertionFailure` 路径被丢弃）、死臂（`commit_dead_transaction`，带完整到达守卫）是同一类处理，**复用它们，不要另写一套**。

## 实现要求（详细）
1. **只读定位（先写一页）**：①臂里 `throw`（Sail 的 `throw` 在 IR 里怎样表示：`have_exception` 全局/`current_exception`、`ExecError::...`、`Instr::Exit`？）如何在区域里被识别为 `ExitsRegion`（`region_merge.rs` 约 :200–330 的静态判定和 :880–910、:2070–2090 的臂执行结果处理）；②`filter_model_exceptions` 目前如何从 TOML/CLI 进入 isarch（`isla-lib/src/config.rs` :1583、:1906；`src/isarch_main.rs:844`；`src/isarch/samples.rs:15`）但**没有进入 isla-lib 的执行器/区域代码**——需要把"被过滤的异常构造子集合"作为只读执行限制传到 `ExecutionLimits`/`TaskState`（先检索现有的执行限制传递路径，复用，不新建平行配置）；③`commit_dead_transaction`、乐观断言（`AssertionFailure` 丢弃）和臂死亡的统一处理入口。
2. **通用判定**：只有当抛出的异常值是 `Val::Ctor(ctor, payload)` 且 `ctor` 的去 zencode 名称**精确等于**配置的某个被过滤构造子（沿用 `filtered_site` 的匹配规则，函数在 isarch 里；若要在 isla-lib 使用，把匹配函数提到 isla-lib 的合适位置并让 isarch 调用同一份，**不要复制**）时才丢弃；其它异常（真正的架构异常、未被过滤的模型错误）仍按现状。不含 RISC-V/模型名/函数名/位置特判；开关就是 `filter_model_exceptions` 本身（空列表＝行为与现状逐字节一致）；**不新增环境变量**。
3. **丢弃的做法**：按死臂处理——保留该臂的到达守卫的否定作为路径约束（对存活臂有效），撤销该臂已产生的事件/定义/周期/义务影响（沿用 `commit_dead_transaction` 的回滚规则）；记录一条诊断（被丢弃的构造子名、载荷字符串里的源码位置、IR 位置→Sail 行号），计数不能丢，必须出现在 `--merge-diagnostics` 与最终统计里，便于审计"我们丢了多少条被过滤的臂"。有/无 Z3 共用同一逻辑（见 isla/agents/guides.md「有 Z3 与无 Z3 共用一套合并逻辑」）：这里不需要任何求解器判定（被过滤是配置决定，不是可达性证明），不得写 `if no_smt {…} else {…}`。注意与"输出时的过滤"保持一致：同一配置下，区域内丢弃与终态过滤得到的**保留路径集合应一致**。
4. **TDD（先写失败测试）**：参照 `isla-lib/src/executor/tests/region_merge_tests.rs`、`nested_merge_failure_tests.rs`、`symbolic_ctor_unwrap_tests.rs` 的小 IR 写法：(a) 符号 `if` 的一臂 `throw Error_internal_error(...)`、另一臂正常返回，配置 `filter_model_exceptions=["Error_internal_error"]`：区域成功、只剩正常臂、返回值/覆盖与"不合并＋终态过滤"的普通执行等价（用 `equivalent_paths` 并在比较前把普通执行里的被过滤路径剔除）；(b) 配置为空：该区域按现状拒绝（`region_escaped`），与现状一致；(c) 抛出**未被过滤**的异常：仍拒绝；(d) 嵌套区域里内层臂抛被过滤异常、外层照常合并；(e) 两臂都抛被过滤异常（双死）：按已有"双死"规则处理（整条路径被过滤，区域结果与普通执行一致）；(f) 诊断计数出现；(g) defer/即时两种配置。先红后绿；`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`、`nested_merge_failure`、有限域/去重/共享历史/配置测试通过。
5. **真实对照（先小后大）**：用整合分支同口径探针（本机无 SMT、T32、PMP=64、`step_budget=-1`、`max_merge_depth=-1`、逐路径 1200 秒；程序 30 秒→120 秒；`filter_model_exceptions=['Error_internal_error','Error_reserved_behavior']`）、**原 IR**（`exp/cache/inputs/rv64d.ir`，LOAD 根 pc 804→`base_insts.sail:291:2`、STORE pc 976→`333:2`）：开关（即该配置）关/开：根成功率、首发失败阶段与原因（IR 位置→Sail 行号）、被丢弃臂数及位置分布（应包含 `translationMode` pc63 `vmem.sail:214:17`）、新的首发阻塞；整合分支二进制、配置与任务写法见 `raw/merge-all-20261118/round2/`。若整合分支的候选（`finite_domain_enumeration`、`finite_domain_masked_slices`、`defer_call_effect_checks`、三个原候选）不在你的基线 isarch 里，先在你的工作树里 `git merge exp/merge-all-candidates-20261118`（isla 仓库内分支，HEAD `aac06dcc`）后再测，以便和前两轮同口径；合并冲突保留两边。
6. **语义门**：若建议合入，PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法，配置里带同一个 `filter_model_exceptions`）与已签收结果逐字段比对（被过滤的终态本来就不出现在样本里）。

## 规则
- 工作树 `.worktree/isla-region-filtered-exc-20261118`，分支 `perf/region-filtered-exception-20261118`（基于 isarch@ddddefc8）；只改此树；git 提交在本分支内完成，不 push，不合入 isarch。
- Isla 保持模型通用；防御性编程不写 fallback；中文；不用环境变量；先检索复用已有抽象。
- 实验走 scheduler（本机优先、4090 辅助且注意 62.46 GiB；不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T；预算由小到大（30 秒/2 分钟起，不超过 5 分钟）；不过度测试。
- **报告用绝对路径**写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「区域内被过滤的模型异常臂」，写前重读、局部编辑），原始数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/region-filtered-exception-20261118/`；不要写进 isla 工作树的 `agents/` 里的 result.md。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 更正（用户 2026-11-18，覆盖上文"区域里丢臂"的实现位置）：在符号执行执行到该 throw 的那一刻就退出并丢弃这条路径，不分区域内外
用户的要求：**这个行为本身就应该是——符号执行执行到抛出被过滤异常（`Error_internal_error` 等）的那条指令时，立刻结束这条路径并丢弃它**（不要继续往上展开、不要走到终态才过滤）。这是执行器的通用行为，**不是区域特有的补丁**：普通执行（无区域）也应在 throw 处直接丢弃；区域里看到的就是一条"已死亡的臂"，沿用现有死臂处理自然丢弃，而不是被当成 `ExitsRegion` 拒绝。
因此实现位置改为：**执行器处理异常抛出（IR 里 `throw`/设置 `current_exception`＋`have_exception`、跳向异常出口的那一处，先检索确定）**——抛出的值是 `Val::Ctor(ctor, payload)` 且 `ctor` 精确匹配配置的被过滤构造子时，不再把该异常传播出去，而是按"路径死亡"处理（与 `Run::Dead`/断言乐观丢弃/`commit_dead_transaction` 同一入口；保留该路径到达守卫的否定给存活路径；记录审计：构造子名、载荷里的源码位置、IR 位置→Sail 行号、被丢数计数，计数出现在统计与 `--merge-diagnostics`）。区域侧：臂里出现这种死亡，用现有"臂死亡"逻辑，区域继续；因为死亡发生在 throw 处而不是异常逃出区域，`ExitsRegion` 的静态判定也要对"只可能抛被过滤异常的调用"放行（先核对：区域准入时若静态分析认为某被调函数"可能抛异常"而拒绝，需区分"可能抛被过滤异常"与"可能抛其它异常"，前者放行）。输出侧原有的终态过滤（`src/isarch/samples.rs`）保留作为兜底，但在 throw 处已丢弃的路径不会再走到那里，需保证两者一致（同一配置下保留的路径集合相同）。
测试补充：(h) **普通执行（无区域、不合并）**：符号 `if` 一臂 `throw Error_internal_error`，配置过滤时该路径在 throw 处结束，不产生终态，另一臂正常；不配置时行为与现状一致；(i) 被调用函数深处 throw（经多层调用返回前），路径在 throw 处结束，不执行 throw 之后的任何指令（用副作用/事件计数断言"throw 之后没有再执行"）；(j) 区域内同上，区域成功；(k) 抛未被过滤的异常行为不变。性能侧顺带记录：丢弃发生在 throw 处是否减少了无谓执行（被丢路径的后续指令数）。

## 第二轮（用户 2026-11-18）：越过 `exit match`，并对过滤行为做语义签收
第一轮结果（`c92f9079`）：throw 处丢弃已实现；原 IR 120 秒 LOAD 丢 100 次、STORE 28 次，全来自 `translationMode` pc 63；新的首发阻塞是 `satp_mode_width_forwards` pc 21 的 **`exit match`**（Sail 编译出的 match 失败出口，IR 无独立源码坐标，对应 `sys/vmem.sail:335–340` 的 SATP 模式到宽度映射）。同一用户原则适用：**模型里"手册未定义/不可达"的出口（match 失败）这条路径直接丢弃，不能让整个区域失败**（与 `internal_error` 同类：手册里没有这种状态，在 DAG 里本来就不该出现）。
1. **只读核对**：`exit match` 在 IR 里怎么表示（`Instr::Call` 到 `exit` 原语并带 match 位置字符串？还是 `Instr::End`/`terminal_calls`？见 `isla-lib/src/ir/regions.rs` 的 `terminal_calls` 与 `RegionOptions`、`executor.rs` 里 `exit` 的处理）；普通执行里 `exit` 现在的结果（路径以 `Run::Dead`？`Run::Finished`？还是产生一个终态？）；区域里为什么拒绝成 `exit`（`SpeculativeRejectReason::Exit`）。
2. **实现（通用、不含模型/函数名/位置特判、有/无 Z3 共用）**：为 match 失败出口增加和 `filter_model_exceptions` 同一套机制的过滤：新配置 `[execution_limits] filter_match_failures`（bool，CLI `--filter-match-failures`）——为真时，执行到 Sail 编译出的 match 失败 `exit`（先确定如何**通用地识别**它：例如 `exit` 调用的实参是 match 失败字符串、或 IR 里 `exit` 调用点带有 match 失败标记；若 IR 里没有可靠标记，则退而按"执行到 `exit` 原语"整体处理并在报告里说明风险）立即结束该路径并丢弃（同 throw 处丢弃的实现：`Run::Dead`、保留到达守卫的否定、记录审计与计数），区域里表现为死臂。缺省**关闭**（行为与现状一致），场景配置里打开；先写失败测试（普通执行与区域各一，嵌套，双死，关闭时按现状，defer/即时），再实现。
3. **再测原 IR 根区域**（同第一轮口径，加上 `filter_match_failures = true`）：根成功率、新的首发阻塞（IR 位置→Sail 行号）、丢弃计数。
4. **语义签收（这次要做）**：PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法，配置带 `filter_model_exceptions=['Error_internal_error','Error_reserved_behavior']` 和 `filter_match_failures=true`），与已签收结果逐字段比对（被过滤的终态本来就不出现在样本里，应一致）。两次 judge：开关关/开各一次，写清差异。
5. 若签收通过，明确给出"可合入 isarch（缺省关闭，行为与现状一致）"的建议；仍不合入，由我合。报告追加到你的章节末尾新小节「第二轮：match 失败出口与签收」（绝对路径、写前重读、局部编辑）。

## 下一步（用户 2026-11-18）：做成只含过滤功能、基于最新 isarch 的可合入分支
你的结论是"建议增量合入 isarch，`filter_match_failures` 缺省关闭"。但你的分支基线是 `7f04c9a9`（含整合分支 `exp/merge-all-candidates` 里的一堆默认关闭候选：折叠恒值、臂内错误叶子、具体值合并、有限域、延后效应检查等），**这些不应随过滤功能一起合入**。请：
1. 在新分支 `perf/filtered-exception-isarch-20261118`（新工作树 `.worktree/isla-filtered-exc-isarch-20261118`，基于 isla `isarch`（当前 `bebb68fd`，含共享区域核心、局部化、workaround 目录删除、配置新结构））上，**只带入你的两个提交的功能**（`c92f9079` throw 处丢弃、`5e11baee` match 失败出口）：用 `git cherry-pick`，冲突时（我试过：`c92f9079` 在 isarch 上有冲突）**手工解决并保留 isarch 现有功能**；依赖了整合分支里才有的代码（例如 `finite_domain`、`defer_call_effect_checks`、`finite_domain_masked_slices`）的部分，**拆出来只保留过滤自身需要的最小改动**，不要把候选带进来；统一让它走共享区域核心（`region_engine.rs`、`finish_arrivals`）的死臂处理，递归与平铺两种组织者都覆盖。
2. 新配置字段 `filter_match_failures`（`[execution_limits]`，CLI `--filter-match-failures`）放在 `[execution_limits]` 顶层与 `filter_model_exceptions` 并列；缺省关闭（行为与现状逐字节一致）。
3. 测试：把你的新测试适配到 isarch 现有测试结构（`strategies()` 递归/平铺矩阵、`Option<SmtResult>`），`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1` 与 8 线程各一次、`nested_merge_failure`（13 项）、配置/去重/共享历史测试通过；release 构建；默认小样本逐字节一致（空过滤配置）。
4. **语义签收复用**：你已在候选上做过 PMP=2 两输入 judge（开关关/开，结果一致）；在新分支的最终提交上再做一次（开关开，带 `filter_model_exceptions` 与 `filter_match_failures`），与已签收结果逐字段一致。
5. 完成后给出"可合入 isarch"的明确结论；不合入，不 push，由我合。报告追加到你的章节末尾新小节「基于最新 isarch 的可合入分支」（绝对路径、写前重读、局部编辑）。
**另外 `translateAddr` pc 13 的 `smt_error`（越过 `exit match` 后新的首发阻塞）这一轮不处理**，只在报告里写清它是什么（SMT 层错误还是求解器错误？位置→Sail 行号），作为后续任务的输入。
