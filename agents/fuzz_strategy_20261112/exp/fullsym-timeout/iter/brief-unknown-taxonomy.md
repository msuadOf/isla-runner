# 简报：把 solver_unknown 拆成四种原因（类型化，不再统一叫 Unknown）

## 用户要求（2026-11-23）
“有限域推导没覆盖”“延后模式的限制”这类原因不应该被解释成 solver unknown，要单独分类；四类各自单独成一种情况，不要统一做成一个 Unknown。

## 四类（先对照源码核对、必要时修订，修订依据写进报告）
1. **有限域推导没覆盖**：Isla 自己的有限域/结构化推导给不出有限候选集，或候选含不可达值，导致无法继续（典型：zeros/ones/zero_extend 的符号位宽）。这不是求解器的结论。
2. **Z3 返回 unknown 或超时**：真正的求解器 Unknown（含 rlimit/超时）。
3. **延后模式的限制**：deferred 区域内不能立刻做完整可达性/模型查询，落成 `model_or_general` 等“延后强制查询”（smt.rs 约 3815、3818、3954 行 `note_deferred_mandatory_query`、`no_smt_cannot_continue`）。无 Z3（no_smt）模式下同类也归此。
4. **路径超时**：逐路径墙钟到限（`on_path_timeout`，缺省 panic）。若源码里它已经是独立类型，则只补统一分类与统计。

## 做法
1. 先盘点（只读）：grep 所有产生 Unknown/`solver_unknown` 的位置（smt.rs、smt/finite_domain*、smt/no_smt.rs、executor.rs 约 2501–2526、region_merge.rs 约 238/544/880–897、deferred_assertions.rs、executor/stats/merge_diagnostics.rs 约 652、samples.rs 约 1006、config path_merge/region_options 的 `partial_commit_solver_unknown`），列表：位置→现在归哪类→能否由调用点直接判定。写进 result-unknown-taxonomy.md。
2. 设计：新增类型化原因（例如 `UnknownCause` 枚举，四个变体，携带必要诊断：位置、涉及的符号/宽度、候选集、Z3 reason-unknown 文本），沿结果类型（SmtResult/ExecError/拒绝原因 JSON 的 `reason` 字段）一路透传，不再用单个字符串 `solver_unknown`。拒绝原因字符串拆成四个稳定名字（如 `unknown_finite_domain`、`unknown_solver`、`unknown_deferred_mode`、`path_timeout`），统计、merge_diagnostics、日志按类别分别计数。
3. 策略：默认行为不变——四类都不得悄悄当“路径不可行”；缺省仍 panic/拒绝。但策略开关按类别分开：`partial_commit_solver_unknown` 改成按类别可配（旧名保留一个迁移期别名是不允许的——项目约定不留旧字段兼容，遇旧字段报错；请据此改配置解析和 TOML 示例、测试里用到的字符串）。配置用 TOML/CLI，不用环境变量。
4. 第 1、3 类要额外评估“能否自动升级”：第 1 类遇到时能否回退到 Z3 枚举（有 Z3 时），第 3 类能否在不破坏延后语义下立即求解；本任务只实现分类与透传，升级方案写成报告里的建议，不顺手改行为。
5. TDD：先写红测试：每类各一个夹具，断言产生的原因类别正确、统计分别计数、旧的 `solver_unknown` 名字不再出现；现有 `solver_unknown_*` 测试（executor.rs 约 13506–13597、samples.rs 约 1006）改名并保持行为。新旧语义等价：没有任何路径因此被多丢或少丢。
6. 分支 perf/unknown-taxonomy-20261123，工作树 .worktree/isla-unknown-taxonomy-20261123（基于 isarch 当前 HEAD）。注意并行任务也在改相关文件（错误叶回放改 deferred_assertions.rs/region_merge.rs 发布循环，P-F/P-G 改 merge_history/parallel_arms）：改动尽量局限在类型定义与透传处，最小侵入，报告里列出改过的函数和行号方便合并。

## 规矩
中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内不要中途结束；验证用定向测试和 release 构建即可，不跑 LOAD 探针；结果写 result-unknown-taxonomy.md（先结论后例子）。
