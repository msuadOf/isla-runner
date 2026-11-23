# 简报：把“资源耗尽/超时”从 Unknown 里分出来（unknown-taxonomy 的修订）
用户意见（2026-11-23）：资源耗尽、超时是控制层面（我们设置的 rlimit、超时、中断）造成的，原因明确，不应叫 unknown；应有明确的名字。只有 Z3 自己“不知道”（没有控制层面原因）才叫 unknown。名字里也不要再用 `solver`。
现状：已合入 isarch（提交 a5919a5c 的 perf/unknown-taxonomy-20261123）：拒绝原因 `unknown_finite_domain`、`unknown_solver`、`unknown_deferred_mode`、`path_timeout`；`SmtError::SolverUnknown { source_loc, purpose, wall, limit, reason }`（isla-lib/src/error.rs 约 58–170 行）。报告：result-unknown-taxonomy.md。
目标：
1. `unknown_solver` 拆成三类（按 Z3 的 reason-unknown 与我们这侧的中断状态判定；先核对源码里这些状态怎么拿到：smt.rs 约 3792–3798、3860、3994，smt/query.rs 约 159，受保护 Z3 操作超时 `SmtError::Timeout`）：
   - `z3_timeout`：我们设的超时/软中断触发（含 `SmtError::Timeout`、interrupt）。
   - `z3_resource_exhausted`：rlimit/内存等资源限额耗尽（reason-unknown 为 resource/rlimit/memout 一类，具体字符串以 Z3 实际输出为准，写进测试夹具）。
   - `unknown_z3`：Z3 返回 UNDEF 且没有以上控制层面原因（如 incomplete、theory 不支持）。
   变体与名字：`SmtError::SolverUnknown` 改 `Z3Unknown`；新增（或复用现有）超时/资源耗尽变体，名字与 JSON reason 一一对应。
2. 其余三类名字保持：`unknown_finite_domain`、`unknown_deferred_mode`、`path_timeout`。
3. 处置策略不变（缺省仍不得当不可行；on_unknown/on_path_timeout 语义不变）；`partial_commit_solver` 配置名与 CLI 同步改为对应新类别（`partial_commit_z3` 覆盖这三类？请按“一个开关一个类别”的原则给出方案并写进报告，旧字段遇到报错，不留兼容）。统计键、merge_diagnostics、stats、README/specs/isarch-cli.md 示例、测试里的字符串全部同步。
4. TDD：红测试覆盖三类的判定（可用 Z3 小夹具：设极小 rlimit 触发资源耗尽、设极小超时触发超时、用不完备理论触发真 unknown，若某类无法稳定触发，用注入的 reason 字符串单测判定函数）。旧名字 `unknown_solver`、`SolverUnknown` 不得残留（grep 确认）。
分支 perf/unknown-split-20261123，工作树 .worktree/isla-unknown-split-20261123（基于 isarch 当前 HEAD）。注意另一个任务正在改 isla-lib/src/smt/finite_domain*、primop.rs，你只改 error.rs、smt.rs/query.rs 的未定处理、config、stats、文档，最小侵入。
规矩：中文；cargo fmt；输出放数据盘；不自己 commit；只做定向测试和 release 构建，不跑 LOAD 探针；结果写 result-unknown-split.md（先结论后例子）。
