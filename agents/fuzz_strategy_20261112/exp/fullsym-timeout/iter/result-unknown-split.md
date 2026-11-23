# Z3 超时、资源耗尽和未判定的分类

Isla 现在分别报告 `z3_timeout`、`z3_resource_exhausted` 和 `unknown_z3`。例如，快照查询设为 `rlimit=1` 时，当前链接的 Z3 会返回 `canceled`。Isla 读取这次查询消耗的资源计数，确认它触及上限后报告 `z3_resource_exhausted`。线程限时实际触发时，Isla 直接报告 `z3_timeout`，并保留原来的 SMT2 转储。

## 判定与迁移

| JSON 原因 | 错误变体 | 判定例子 | 部分提交的 TOML 开关 |
| --- | --- | --- | --- |
| `z3_timeout` | `SmtError::Z3Timeout` | 线程中断已触发，或 Z3 报告 `timeout`、`interrupted`、未触及资源限额的 `canceled` | `partial_commit_z3_timeout` |
| `z3_resource_exhausted` | `SmtError::Z3ResourceExhausted` | `max. resource limit exceeded`、`memout`，或资源计数已触及上限的 `canceled` | `partial_commit_z3_resource_exhausted` |
| `unknown_z3` | `SmtError::Z3Unknown` | Z3 返回 UNDEF 并报告 `(incomplete (theory arithmetic))` 等未能判定的原因 | `partial_commit_unknown_z3` |

三个开关各对应一类失败，全部缺省关闭。这样可单独开启资源耗尽后的嵌套回退。CLI 将字段名中的下划线换为连字符，例如 `--partial-commit-z3-resource-exhausted=true`。旧组合开关的两版 TOML 和 CLI 拼写都报错。`unknown_finite_domain`、`unknown_deferred_mode` 和 `path_timeout` 沿用原标签。

`on_unknown` 继续处置已归到单条探索路径的三类 Z3 失败，缺省 panic，显式 `dead` 仍记录丢弃并使缓存作废。`on_path_timeout` 继续处置逐路径墙钟到限。可选布尔证明的资源预算仅约束该次证明，耗尽时保留原表达式。样本验收仍向调用方返回查询错误。

区域拒绝、路径丢弃和终止摘要各用对应的新标签。区域诊断的首次未完成判定字段改为 `first_indeterminate`，汇总事件为 `region_first_indeterminate_summary`。旧缓存摘要按原字符串读回，避免将历史合并诊断猜成其中一类。Z3 返回的原始文本仍在 `reason_unknown` 中。 [CLI 与 TOML 示例](../../../../../.worktree/isla-unknown-split-20261123/specs/isarch-cli.md#探索路径的限时与求解失败)

## 验证

受测版本为 Isla `28682378dbe1bfb0dba63ec8da52bcaa7b655037` 加工作树差异。基线包含分类提交 `ffd616bc`，简报中的 `a5919a5c` 在本地无法解析。Rust/Cargo 1.93.1，release 核实链接官方 Z3 构建 `d6c9b4fbb`。

| 验证 | 结果 |
| --- | --- |
| 实现前红测试 | 旧组合开关仍被接受，`timeout` 被归入旧类别，真实快照查询耗尽 rlimit 时返回 `canceled`。 [日志](../../../../../.worktree/unknown-split-artifacts/red.log) |
| 默认特性定向测试 | 30 项通过（Isla 核心 23、isarch 6、axiomatic 1）。覆盖真实 rlimit、Z3 原因字符串注入、部分提交开关、嵌套回滚、路径处置和缓存摘要读回。 [日志](../../../../../.worktree/unknown-split-artifacts/final-tests.log) |
| 线程中断特性定向测试 | 4 项通过。实际中断的快照和范围查询保留 SMT2 转储，回滚后可继续查询。 [日志](../../../../../.worktree/unknown-split-artifacts/interrupt-final.log) |
| release 与静态检查 | 四个目标构建成功。格式和 `git diff --check` 通过。Isla 受跟踪文件中没有旧 Z3 未判定标签和变体名，有限域文件与 `primop.rs` 无改动。 [构建日志](../../../../../.worktree/unknown-split-artifacts/release.log) |

```sh
cargo test --locked -j 8 -p isla-lib -p isla -p isla-axiomatic --lib -- \
  z3_failure_reason_classifies_native_results default_snapshot_keeps_context_configuration_and_explicit_seed \
  default_integer_range_proof_preserves_incremental_scope_and_limits default_vector_bounds_keep_errors_limits_and_incremental_scope \
  default_boolean_proofs_keep_small_incremental_and_unknown_behavior boolean_proof_rlimit_unknown unknown_taxonomy unknown_z3 \
  partial_commit path_failure_policy_tests merge_diagnostics_root_records_first_indeterminate region_options_cli_defaults \
  region_options_reject_removed z3_failure_policy path_timeout_policy terminal_query_solver_failures \
  default_complex_feasibility_keeps_three_results_and_rollback address_constraint_smt_error_keeps_the_structured_timeout \
  smt_timeout_result_preserves_error_artifact_identity --test-threads=1
cargo test --locked -j 5 --target-dir target/interrupt -p isla-lib --features smt-thread-interrupt --lib -- \
  default_snapshot_interrupt_keeps_dump_and_restores_queries default_range_interrupt_keeps_complete_dump_and_rollback_model \
  thread_timeout_waits_for_the_wrapped_call_to_return z3_failure_reason_classifies_native_results --test-threads=1
cargo build --locked -j 8 --release --bin isarch --bin isla-execute-function --bin isla-property --bin isla-property129
```

改动保留在 `perf/unknown-split-20261123` 的独立工作树，未提交或合入。按简报未跑 LOAD 探针。未完备理论和内存耗尽用注入的 Z3 原因字符串验证。
