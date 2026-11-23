# JSON 拒绝原因改用完整的 Rust 变体名

区域诊断、拒绝统计和路径终止摘要使用 `类型名::变体名`。例如，Z3 超时时，区域拒绝的 `reason` 为 `SpeculativeRejectReason::Z3Timeout`，查询错误详情的 `cause.reason` 为 `SmtError::Z3Timeout`。详细诊断的 `first_indeterminate`、`region_first_indeterminate_summary` 以及统计键 `failure_reasons`、`reason_counts`、`summary.failure-reasons` 统一使用完整形式。

共享宏 `qualified_reason_enum!` 从枚举声明生成名称。拒绝枚举的 serde 和 `Display` 共用生成的方法，`SmtError` 的错误详情与 `Display` 也取自同一声明。遍历测试用 `std::any::type_name` 的最后一段和 `Debug` 拼接期望值，独立验证序列化。Z3 原始字符串仍在 `reason_unknown`。

缓存回归测试将 `unknown_finite_domain`、`UnknownFiniteDomain`、`SpeculativeRejectReason::UnknownFiniteDomain` 放在同一摘要，读回后分别计数 2、3、1。实时枚举输入只接受完整形式，TOML／CLI 沿用原配置名。

scheduler 实时快照改查 `SpeculativeRejectReason::UnknownExtern`，两侧配套切换。阶段 1b 的拒绝点传递枚举，合入后使用同一序列化，本轮未编辑该分支。 [Isla 工作树](../../../../../.worktree/isla-json-reason-names-20261123/) · [scheduler 工作树](../../../../../.worktree/runner-json-reason-names-20261123/)

## 新旧名称

下表适用于 `reason`、`failure_reasons`、`reason_counts`、`summary.failure-reasons` 等拒绝类别的输出。

| 旧小写标签 | 上一版的纯变体名 | 完整形式 |
| --- | --- | --- |
| `unknown_finite_domain` | `UnknownFiniteDomain` | `SpeculativeRejectReason::UnknownFiniteDomain` |
| `unknown_z3` | `UnknownZ3` | `SpeculativeRejectReason::UnknownZ3` |
| `z3_timeout` | `Z3Timeout` | `SpeculativeRejectReason::Z3Timeout` |
| `z3_resource_exhausted` | `Z3ResourceExhausted` | `SpeculativeRejectReason::Z3ResourceExhausted` |
| `unknown_deferred_mode` | `UnknownDeferredMode` | `SpeculativeRejectReason::UnknownDeferredMode` |
| `exit_unsat` | `ExitUnsat` | `SpeculativeRejectReason::ExitUnsat` |
| `symbolic_assertion` | `SymbolicAssertion` | `SpeculativeRejectReason::SymbolicAssertion` |
| `path_timeout` | `PathTimeout` | `SpeculativeRejectReason::PathTimeout` |
| `no_join` | `NoJoin` | `SpeculativeRejectReason::NoJoin` |
| `has_back_edge` | `HasBackEdge` | `SpeculativeRejectReason::HasBackEdge` |
| `exception_check` | `ExceptionCheck` | `SpeculativeRejectReason::ExceptionCheck` |
| `region_escaped` | `RegionEscaped` | `SpeculativeRejectReason::RegionEscaped` |
| `stack_escaped` | `StackEscaped` | `SpeculativeRejectReason::StackEscaped` |
| `step_budget` | `StepBudget` | `SpeculativeRejectReason::StepBudget` |
| `nesting_limit` | `NestingLimit` | `SpeculativeRejectReason::NestingLimit` |
| `fragment_limit` | `FragmentLimit` | `SpeculativeRejectReason::FragmentLimit` |
| `state_effect` | `StateEffect` | `SpeculativeRejectReason::StateEffect` |
| `unknown_extern` | `UnknownExtern` | `SpeculativeRejectReason::UnknownExtern` |
| `recursive_effect` | `RecursiveEffect` | `SpeculativeRejectReason::RecursiveEffect` |
| `callee_state_write` | `CalleeStateWrite` | `SpeculativeRejectReason::CalleeStateWrite` |
| `register_read_after_write` | `RegisterReadAfterWrite` | `SpeculativeRejectReason::RegisterReadAfterWrite` |
| `repeated_register_write` | `RepeatedRegisterWrite` | `SpeculativeRejectReason::RepeatedRegisterWrite` |
| `register_read_write` | `RegisterReadWrite` | `SpeculativeRejectReason::RegisterReadWrite` |
| `register_sequence` | `RegisterSequence` | `SpeculativeRejectReason::RegisterSequence` |
| `relaxed_register` | `RelaxedRegister` | `SpeculativeRejectReason::RelaxedRegister` |
| `incompatible_state` | `IncompatibleState` | `SpeculativeRejectReason::IncompatibleState` |
| `union_payload` | `UnionPayload` | `SpeculativeRejectReason::UnionPayload` |
| `depth_mismatch` | `DepthMismatch` | `SpeculativeRejectReason::DepthMismatch` |
| `loop_history_mismatch` | `LoopHistoryMismatch` | `SpeculativeRejectReason::LoopHistoryMismatch` |
| `sampling_state` | `SamplingState` | `SpeculativeRejectReason::SamplingState` |
| `policy_off` | `PolicyOff` | `SpeculativeRejectReason::PolicyOff` |
| `symbolic_jump` | `SymbolicJump` | `SpeculativeRejectReason::SymbolicJump` |
| `monomorphize` | `Monomorphize` | `SpeculativeRejectReason::Monomorphize` |
| `expression_retry` | `ExpressionRetry` | `SpeculativeRejectReason::ExpressionRetry` |
| `unary_retry` | `UnaryRetry` | `SpeculativeRejectReason::UnaryRetry` |
| `binary_retry` | `BinaryRetry` | `SpeculativeRejectReason::BinaryRetry` |
| `variadic_retry` | `VariadicRetry` | `SpeculativeRejectReason::VariadicRetry` |
| `special_call_retry` | `SpecialCallRetry` | `SpeculativeRejectReason::SpecialCallRetry` |
| `integer_conversion` | `IntegerConversion` | `SpeculativeRejectReason::IntegerConversion` |
| `retry_condition` | `RetryCondition` | `SpeculativeRejectReason::RetryCondition` |
| `symbolic_value_enumeration` | `SymbolicValueEnumeration` | `SpeculativeRejectReason::SymbolicValueEnumeration` |
| `retry_operand` | `RetryOperand` | `SpeculativeRejectReason::RetryOperand` |
| `announce_pc` | `AnnouncePc` | `SpeculativeRejectReason::AnnouncePc` |
| `interrupt` | `Interrupt` | `SpeculativeRejectReason::Interrupt` |
| `zero_instruction` | `ZeroInstruction` | `SpeculativeRejectReason::ZeroInstruction` |
| `limit_sampling` | `LimitSampling` | `SpeculativeRejectReason::LimitSampling` |
| `limit_truncation` | `LimitTruncation` | `SpeculativeRejectReason::LimitTruncation` |
| `assume` | `Assume` | `SpeculativeRejectReason::Assume` |
| `assert` | `Assert` | `SpeculativeRejectReason::Assert` |
| `arbitrary` | `Arbitrary` | `SpeculativeRejectReason::Arbitrary` |
| `exit` | `Exit` | `SpeculativeRejectReason::Exit` |

| 输出位置 | 旧标签 | 上一版的纯变体名 | 完整形式 |
| --- | --- | --- | --- |
| 有限域错误详情 | `unknown_finite_domain` | `FiniteDomain` | `SmtError::FiniteDomain` |
| 延后查询错误详情 | `unknown_deferred_mode` | `DeferredQuery` | `SmtError::DeferredQuery` |
| 无 SMT 错误详情 | `unknown_deferred_mode` | `NoSmt` | `SmtError::NoSmt` |
| Z3 未判定详情 | `unknown_z3` | `Z3Unknown` | `SmtError::Z3Unknown` |
| Z3 超时详情 | `z3_timeout` | `Z3Timeout` | `SmtError::Z3Timeout` |
| Z3 资源耗尽详情 | `z3_resource_exhausted` | `Z3ResourceExhausted` | `SmtError::Z3ResourceExhausted` |
| 未完成路径 | `sail-poison` | `Poison` | `Val::Poison` |

## 保留的用途和临时原因

| 来源 | 保留的字符串 |
| --- | --- |
| SMT 查询用途 `purpose` | `model_or_general`、`model_or_general_query`、`model_query_deadline`、`mandatory_query`、`boolean_proof`、`branch_feasibility`、`range_proof`、`terminal_value`、`model_value`、`path_execution`、`symbolic_value_enumeration`、`monomorphize`、`unclassified` 及原语操作名 |
| 无 SMT 统计和区域诊断 | `structurally_proved_checks`、`assumed_safe_checks`、`unverified_assertions` 及查询用途。区域阶段、差异描述如 `merge_states`、`local_join_rejected`、`missing_arm`、`init_mismatch` 和 `unsupported_value` |
| 路径与编码诊断 | `path-error`、`arm-error-leaf`，以及机器编码缺失、仍有未具体化位或宽度不支持的说明 |
| 合并枚举、验证及见证 | `output_budget`、`stop_file`、`path_cap`、`component_domain_exceeds_verification_cap`、`no_model`、`no_valid_witness` |
| 透传文本 | Z3 的原始原因如 `canceled`、`memout`，以及差分测试 worker 的错误详情 |

## 验证

受测 Isla 为 `e7c88a402514ed731a4664b812a3d61b80c4e2d3` 加本次未提交差异。scheduler 受测基线为 `09aa041f` 加工作树差异。Rust／Cargo 1.93.1，四个 release 二进制实际链接官方 Z3 `d6c9b4fbb` 安装中的 `libz3.so.5.4`。验证于 2026-11-23 至 24 日完成。构建产物和原始日志放在数据盘的 `.worktree/json-reason-names-20261123-artifacts/`。

| 检查 | 结果 |
| --- | --- |
| 改动前的遍历测试 | 按预期失败。实际为 `UnknownFiniteDomain`，期望为 `SpeculativeRejectReason::UnknownFiniteDomain`。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/qualified-red.log) |
| Rust 定向测试 | Isla 核心 105 项、isarch 5 项通过，覆盖序列化、统计键、首次未判定汇总、区域回滚、两种错误命名空间和三种缓存键并存。 [定向测试](../../../../../.worktree/json-reason-names-20261123-artifacts/qualified-tests.log) · [缓存回归](../../../../../.worktree/json-reason-names-20261123-artifacts/qualified-cache-test.log) |
| scheduler 策略 | 17 项通过，覆盖完整的 `SpeculativeRejectReason::UnknownExtern`、两种实时快照格式、错误隔离和内存保护。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/qualified-scheduler-policy.log) |
| release | `isarch`、`isla-execute-function`、`isla-property`、`isla-property129` 构建通过。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/qualified-release.log) |
| 格式和消费者 | `cargo fmt --all --check` 及两个工作树的 `git diff --check` 通过。检索 `scripts/`、`tools/`、`test/`、`scheduler/` 中的 Python／Ruby 等消费者，实时拒绝键匹配已更新。 |

以下命令在 Isla 候选工作树执行。验证使用默认 Cargo 特性，按简报只做定向验证与 release 构建。改动尚未提交，未执行 LOAD 探针。

```sh
cargo test --locked -j 8 -p isla-lib -p isla --lib -- \
  speculation::tests stats::tests merge_diagnostics merge_timing_tests nested_merge_failure_tests \
  flat_region_merge_tests path_failure_policy_tests region_poison_slots_tests unknown_taxonomy_counts_each_terminal_reason \
  terminal_query_solver_failures error_diagnostic_records_timeout_with_frame_names z3_failure_reason_classifies_native_results \
  default_snapshot_keeps_context_configuration_and_explicit_seed partial_commit region_filtered_exception_tests region_filtered_match_tests \
  region_arm_worker_failures region_m2_ region_memory_write_barriers region_crossing_loop loop_segment_sixty_four \
  region_merge_force region_merge_f2_force_and_adaptive_errors region_merge_callee_have_exception_write_rejects \
  region_merge_non_returning_helper_exempts_effects_but_rejects_executed_exit region_merge_inner_commit_then_outer_rollback_with_assertion \
  symbolic_finite_domain_unknown_reports_error_and_does_not_certify --test-threads=1
cargo test --locked -j 8 -p isla --lib restored_failure_reasons_keep_all_three_name_formats
cargo build --locked -j 8 --release --bin isarch --bin isla-execute-function --bin isla-property --bin isla-property129
cargo fmt --all --check
```

## scheduler 本机队列超过 35 秒的原因

超时发生在控制器创建 SQLite 表期间。基线和候选在数据盘上分别耗时 35.042、35.021 秒触发外限。两边都没有 `ready.json`，客户端和任务目录均为空，原因标签还未进入读取流程。 [数据盘基线](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/baseline.log) · [数据盘候选](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/candidate.log)

同盘单独运行控制器初始化，调用栈停在第一条 `CREATE TABLE`。对 SQLite 回滚日志和目录的前三次 `fsync` 分别耗时 5.680、14.888、25.125 秒，合计 45.693 秒。同期主机 I/O 压力 `full avg10` 为 53.25%，CPU 压力 `some avg10` 为 0.36%。 [调用栈](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/sqlite-init-stack.log) · [系统调用](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/sqlite-init.strace) · [主机压力](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/sqlite-init-pressure.log)

对照时把测试临时工作空间和控制目录放到 tmpfs，节点工作目录及最终证据仍放在数据盘。两侧保持 SQLite 同步和原测试外限，基线 12.113 秒、候选 12.216 秒，均通过。两边都先记录 `slow=timeout/124`，再记录 `fast=finished/0`。这些证据把超时定位到本机存储延迟。 [对照基线](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/baseline-fast-control.log) · [对照候选](../../../../../.worktree/json-reason-names-20261123-artifacts/queue-qualified/candidate-fast-control.log)
