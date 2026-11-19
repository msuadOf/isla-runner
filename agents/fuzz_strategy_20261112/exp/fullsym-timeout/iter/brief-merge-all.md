# 合并限制全关之后，整条 clause 为什么还合不上：整合各候选并逐个排障，直到能合上

## 目标与判据（用户 2026-11-18）
"只有在合并限制全部关掉的情况下，整条指令还能合并上，路径合并功能才算完善。" 现在 isarch 已默认：区域嵌套深度不限、`path_merge.step_budget` 关闭（-1）。要弄清**在这种情况下 LOAD（以及 STORE）整条 clause 为什么仍然合并不成**，并逐个解决，直到顶层区域能把整个 clause 合并成功。

**"合并上"的判据（不要用终态/分钟）**：看**最外层（根）区域尝试**的结果：`execute LOAD` 入口处第一个分支（`match width` 的第一条 `if`，IR 位置见 `raw/ctor-unpack-20261118/source-map.json` 的写法）开出的根区域是否 `success`；成功即整个 clause 合成了一个状态集合。统计：根尝试总数、成功数、各失败原因分布（含 IR 位置→Sail 行号）、成功时合并后终态数（应很少）、根区域耗时。辅助：同一时刻队列剩余项数与活动任务数（越少越好）。

## 整合分支
`.worktree/isla-merge-all-20261118`，分支 `exp/merge-all-candidates-20261118`（基于 isarch@966486b7）。依次合入下列已完成但默认关闭、未合入的候选分支（都在子模块 isla 仓库里）：
1. `perf/fold-const-cond-20261118`（1e243a99）：条件背后恒值时只取一臂，开关 `[execution_limits.path_merge] fold_constant_conditions`（旧位置 `region_options` 不再有）。它需要从 fc7cc763 基线并入当前 isarch。
2. `perf/arm-error-leaf-20261118`（07aa32fa，已并入 ef5e571b）：臂内执行错误叶子，`arm_error_leaf`。
3. `perf/merge-concrete-values-20261118`（2e11baac，基于 fc7cc763）：`merge_concrete_values`，String/I64 不同具体值合并。
合并时解决冲突，保留两边功能；有/无 Z3 共用逻辑（见 isla/agents/guides.md「有 Z3 与无 Z3 共用一套合并逻辑」），冲突处用上游 `Option<SmtResult>` 分层判定，不得新写 `no_smt` 分叉。合并后：`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`、去重/共享历史/配置测试通过；每合入一个候选单独提交。不要合入 `perf/ctor-unpack-20261118`（已被折叠恒值取代，倾向放弃）和按需求解。

## 排障循环（先小后大，每轮只解决当前最大的一类）
1. 用整合后的二进制，同输入同 T32，**无 SMT**（`[execution_limits.solver] no_smt=true`，沿用 raw/ctor-unpack-20261118 的 LOAD 任务写法，本机）：**30 秒→2 分钟**（再不够才 5 分钟），逐路径 `--timeout` ≥120 秒，打开三个候选开关，`--merge-diagnostics detail`。同时对 `no_smt=false` 的有 SMT defer＋lazy 做一次 2 分钟（4090）。
2. 读诊断，回答：根区域尝试是否 success？若否，**第一个**导致根区域失败的原因是什么（IR 位置→Sail 行号、错误类别）？按占比排序，写成表。
3. 针对占比最大且**属于 Isla 通用能力缺口**的一类，设计并实现通用修复（默认关闭、新开关放 `[execution_limits.path_merge]`；不得含 RISC-V/模型名/函数名/位置特判；有/无 Z3 共用逻辑），每个修复单独提交；写失败测试在先。**属于模型写法问题**（例如 `execute LOAD` 里按 width 复制了 4 份）的，不要在这里改 Sail 模型——另有任务 `.worktree/sail-revert-patterns-20261118` 在还原模型的符号写法并重新生成 IR；你只需记录"该失败来自模型写法"。
4. 回到 1，直到根区域成功或剩下的原因都属于模型写法或需要用户决策。每轮记录：做了什么、根区域成功率变化、剩余原因。最多做 3 轮；第 3 轮后无论是否合上都汇报。
5. 如果 `/data1/baiyifan/workplace/isla-runner/.worktree/sail-revert-patterns-20261118` 已经产出还原后的 IR（`.../raw/sail-revert-20261118/`），再用它重跑一次第 1 步，对比"模型还原前/后"的根区域结果；没有就不等，只在报告里注明未测。
6. 语义门：仅当某个修复被建议合入时，才做 PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法）。

## 规则
- 只改本工作树（isla 仓库的整合分支）；git 提交在本分支内完成（不 push、不动别的分支）；Isla 保持模型通用；防御性编程不写 fallback；中文；不用环境变量。
- 实验走 scheduler（无 SMT 本机优先，有 SMT 4090；不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T；预算由小到大；**不要跑超过 5 分钟的实验，除非某个短测已证明有效**；不过度测试。
- **报告用绝对路径**写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「合并限制全关后的整 clause 合并」，写前重读、局部编辑），原始数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/merge-all-20261118/`；不要写进 isla 工作树里的 `agents/` 下的 result.md（只有 findings.md/overview.md 的一行摘要可以写在 isla 的 `agents/`）。
- 停止判据：单步 30 分钟无进展；RSS 撑爆（4090 仅 62.46 GiB）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 追加（用户 2026-11-18）：核对"嵌套传播"
`isla-lib/src/executor/region_merge.rs` 约 :735，嵌套区域被拒绝时 `if nested { Err(error) }`——内层失败作为错误向上抛，使外层区域整体失败，只有根区域才回退普通分叉。用户的判断：内层子区域/函数调用里的合并失败**不应**影响外层，"里面可以失败，外面可以成功"。请用现有诊断（`--merge-diagnostics detail` 的 propagated/根失败计数、`diagnostics::unattributed_error`/`propagated`）统计：根区域失败里有多少是"自身一层的失败"、多少是"嵌套内层失败传上来的"，按内层原因（IR 位置→Sail 行号、拒绝类别）排序；估计内层失败不外传时根成功率的上界。这是诊断，不在本整合分支里实现（共享核心重构任务 flat-merge3 在做），把它作为"当前最大阻塞"写进报告。

## 更正（用户 2026-11-18）：要统计的是"合并失败的上传"，不是"执行错误的上传"
上一节写的"嵌套传播"理解有偏差。用户的意思：较深层区域在**合并（merge）阶段**失败（`merge_states`/值合并/出口合并/义务认证/循环折叠等"合并动作"），会导致它所有上层区域也失败，这不应该。例子：`execute LOAD`/`STORE` 最顶层（按 `width` 的 4 路 `match`）非常对称、肯定能合并，但内部深处有合不上的地方，拖垮了顶层。
请改为这样统计：对每个**失败的根区域尝试**，找出其**最深的、最先失败的后代**，记录它失败的**阶段**（臂执行出错 / 状态或值合并失败 / 出口义务或认证失败 / 循环折叠 / 预算或深度）与原因（IR 位置→Sail 行号、拒绝类别）；按阶段与原因汇总：根失败中有多少是"由后代的**合并阶段**失败引起"；并估计"若合并失败只是局部事件（该汇合点不合并，片段继续走，祖先照常合并）"时顶层根区域的成功率上界（只数那些根失败的唯一原因是后代合并阶段失败的尝试）。现有诊断记录的粒度不够就加一个默认关闭的诊断输出，不改行为。仍然只做诊断，不在本分支实现。

## 第二轮（用户 2026-11-18）：并入有限域枚举，重测整 clause 根区域
第一轮结论：LOAD/STORE 根成功 0/24、0/4；首发阻塞链：根自身准入 `state_effect` → （用 `defer_call_effect_checks` 延后后）第 7 层 `privLevel_bits_forwards` 的 `internal_error` 兜底臂（无 SMT 没用 MPP 有限域排除）；还原宽度写法的试验 IR 在无 SMT 下卡在 `zeros`（需要具体长度）与 `subrange_internal`（需要具体范围）。有限域任务（分支 `perf/finite-domain-enum-20261118`@bb0f4448，工作树 `.worktree/isla-finite-domain-20261118`，开关 `[execution_limits.path_merge] finite_domain_enumeration`，默认关，result.md「有限域符号量枚举」）已实现：结构层从路径断言提取已知有限域；需要具体值的消费者按域枚举；条件/穷尽 match 的兜底臂按域剪枝；实测：还原 IR 开启后 LOAD `zeros` 7 次、STORE `subrange_internal` 4 次具体化，不再提前退出（退出码 1→124），无 SMT 实际 check 为 0；默认 IR 上 MPP 兜底条件被判不可达 LOAD 64 次、STORE 25 次。
请在整合分支 `exp/merge-all-candidates-20261118`（HEAD 5b1b4d56）内：
1. `git merge perf/finite-domain-enum-20261118`（isla 仓库内的分支），解决冲突，保留两边；有/无 Z3 共用逻辑，沿用 `Option<SmtResult>` 分层判定；`cargo fmt`；串行区域测试（`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`）、有限域 8 项、去重/共享历史/配置测试通过；新开关并入你的探针配置（同时开 `finite_domain_enumeration`、`defer_call_effect_checks`、三个候选）。
2. **重测根区域**：同第一轮口径（本机无 SMT、T32、PMP=64、`step_budget=-1`、`max_merge_depth=-1`、逐路径 1200 秒；程序 30 秒→120 秒，数据够就停，不超过 5 分钟）：(a) 原 IR（`exp/cache/inputs/rv64d.ir`），根=`execute` 首个 width 分支；(b) 还原宽度写法的 IR（`.worktree/sail-revert-patterns-20261118` 的产出；若 `raw/sail-revert-20261118/final/rv64d.ir` 已产出用 final，否则用 `trial/rv64d.ir`；还原 IR 里根的位置按 `source-map-trial.json` 的写法重新定位：LOAD 为 `execute` pc802→`base_insts.sail:291:8`，STORE 为 pc881→`323:8`）。统计：根尝试数、成功数、首发失败阶段与原因（IR 位置→Sail 行号）、占比；若根仍失败，列出新的首发阻塞。
3. **特别核对嵌套传播（用户的担忧）**：现在前面几层被剥掉，"首发于后代**合并阶段**的失败"是否开始出现？按第一轮的口径统计其次数与原因（`merge_states`/值合并/出口义务/循环折叠），并估计这些若变成局部事件时的根成功率上界。
4. 排障循环按原计划继续：每轮只处理当前最大的一类**通用能力缺口**（新开关放 `[execution_limits.path_merge]`，默认关，先写失败测试，每个修复单独提交；属于模型写法的只记录）。**本轮最多再做 2 个修复**，之后无论是否合上都汇报；不要把"局部化合并失败"自己实现（flat-merge3 在做，能力测试已在 isarch@ddddefc8 的 `nested_merge_failure_tests.rs`，目前 ignore）。
5. 报告追加到 result.md「合并限制全关后的整 clause 合并」章节末尾新小节「第二轮：并入有限域枚举」（绝对路径；写前重读、局部编辑），原始数据放 raw/merge-all-20261118/ 下新子目录 round2/。
规则、预算、停止判据同上文。
