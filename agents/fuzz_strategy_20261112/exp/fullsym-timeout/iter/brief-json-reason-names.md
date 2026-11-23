# 简报：JSON 里的拒绝原因直接用代码里的标识符名

用户要求（2026-11-23）：代码里枚举怎么写，JSON 里就怎么输出，方便 grep 查找。例如枚举变体 `UnknownFiniteDomain` 在 JSON 的 `reason` 里就是 "UnknownFiniteDomain"，不再是 "unknown_finite_domain"。

## 现状
- `SpeculativeRejectReason`（isla-lib/src/executor/speculation.rs 约 21 行起，约 50 个变体）通过 serde 序列化为 snake_case 标签，`Display` 也走 serde（约 `impl fmt::Display for SpeculativeRejectReason`）。
- 另有同类“reason”类枚举/字符串：`SmtError` 变体（isla-lib/src/error.rs：Z3Timeout、Z3ResourceExhausted、Z3Unknown、NoSmt…）、`region_first_indeterminate_summary` 的 reason、merge_diagnostics 里的 `failure_reasons`/`reason_counts`、路径终止错误的 `summary.failure-reasons`、`exit_unsat` 等回滚原因。
- 引用旧小写名字的位置（先 grep 全量）：isla-lib/src/executor/stats/merge_diagnostics*.rs、executor/tests/*.rs、smt/query_tests.rs、config*.rs 的注释和测试、src/isarch/exec.rs 与 region_options.rs、isarch_main.rs、README.md、specs/isarch-cli.md、仓库根 .claude/skills/remote-run/SKILL.md，以及仓库里读这些 JSON 的 python/脚本（grep scripts/ tools/）。

## 要做
1. 去掉 SpeculativeRejectReason 上的 serde rename（snake_case），让序列化结果等于变体标识符；`Display` 也输出标识符（可直接用派生/Debug 同名，保持单一事实来源，不再手写表）。
2. 凡是输出到 JSON/日志/统计键、且对应某个枚举变体的 reason 字符串，一律改成对应的代码标识符，覆盖上面列的同类枚举；不对应枚举的临时字符串（如 "model_or_general" 之类的用途标签、purpose）保持不变，但在报告里列出它们，供之后决定是否也枚举化。
3. 不留兼容：不要同时接受新旧两种写法；缓存里已存的旧摘要（merge diagnostics 旧缓存）按原字符串读回，不去翻译，也不报错。配置字段名（TOML/CLI 如 partial_commit_*）不属于这次改动，保持原样。
4. 同步所有测试、文档、示例、脚本里的旧名字；用 grep 确认旧的小写名字（unknown_finite_domain、unknown_z3、z3_timeout、z3_resource_exhausted、unknown_deferred_mode、path_timeout、exit_unsat、incompatible_state、nesting_limit 等）不再残留于代码、测试、文档（agents/ 下的历史报告和证据保持原样不改，必要时在 specs 里加一行对照说明新旧名字映射）。
5. 测试：加一个枚举遍历测试，断言每个变体的序列化结果与 `format!("{:?}")` 相同，防止以后又被改回。

## 约束
纯重命名，不改行为；中文；cargo fmt；输出放数据盘；不自己 commit；只做定向测试 + release 构建，不跑 LOAD 探针；结果写 result-json-reason-names.md（先结论后例子，含新旧名字对照表）。
分支 perf/json-reason-names-20261123，工作树 .worktree/isla-json-reason-names-20261123，基于 isarch 当前 HEAD。另有两个任务（阶段 1、阶段 1b）并行在改 smt/finite_domain*、primop*、region_merge*；你只做名字替换，尽量不动逻辑，减少合并冲突。

## 补充要求（用户，2026-11-23，取代上面第 1、2 条的“只写变体名”）
补充要求（用户，2026-11-23）：JSON 里的 reason 不要只写变体名，要写带命名空间的完整形式，即 枚举类型名::变体名，例如 SpeculativeRejectReason::UnknownFiniteDomain、SmtError::Z3Timeout。这样 grep 方便，也避免不同枚举里同名变体（如 Timeout、Unknown）重叠。实现：序列化与 Display 统一输出 类型名::变体名，用单一事实来源（宏或统一函数），不要手写表；遍历测试改为断言序列化结果等于 类型名 + "::" + format!("{:?}", 变体)；统计键、merge_diagnostics 的 failure_reasons/reason_counts、终止错误摘要同样使用完整形式；文档示例同步。不对应枚举的用途标签仍不动，在报告里列出。
