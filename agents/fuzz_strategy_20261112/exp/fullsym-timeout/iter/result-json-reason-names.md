# JSON 拒绝原因改用 Rust 变体名

已在 `perf/json-reason-names-20261123` 实现。区域诊断、拒绝统计及终止路径摘要现在直接输出 Rust 变体名。例如有限域候选不足时，诊断写 `"reason":"UnknownFiniteDomain"`，摘要计数键为 `"failure-reasons":{"UnknownFiniteDomain":1}`。109 项 Rust 定向测试和四个 release 构建目标通过。候选待合入。

`SpeculativeRejectReason` 的 serde 输出和 `Display` 都取变体名。测试用的变体列表和枚举本身由同一处定义生成，无需添加依赖或手工同步列表。区域诊断直接传入 `IncompatibleState`、`UnionPayload` 和 `NestingLimit` 枚举值。结构化的 `reason` 使用拒绝类别，例如 `UnknownZ3`。错误详情使用 `SmtError` 的原始变体名，例如 `Z3Unknown`。求解器返回的原始文字保存在 `reason_unknown`。

缓存续读走已有字符串映射。回归测试在同一旧摘要中放入旧键和新键，读取后分别计数，旧键作为枚举输入则会被拒绝。TOML／CLI 继续使用 `partial_commit_*`、`on_path_timeout` 等原有字段。scheduler 的实时快照消费者已改查 `UnknownExtern`，生产者和消费者需要一起切换。Isla 保存在指定的 [独立工作树](../../../../../.worktree/isla-json-reason-names-20261123/)。scheduler 和配套说明保存在父仓的 [独立工作树](../../../../../.worktree/runner-json-reason-names-20261123/)，分支为 `perf/json-reason-names-runner-20261123`，基线为 `09aa041f`。分开检出是为了让共享工作区的旧版执行器继续配套使用旧消费者。状态和报告已同步到共享工作区，父仓 Isla gitlink 仍指向基线。

## 新旧名称

下表适用于 `reason`、`failure_reasons`、`reason_counts`、`summary.failure-reasons` 等拒绝类别的输出。

| 旧标签 | 新标签 | 旧标签 | 新标签 |
| --- | --- | --- | --- |
| `unknown_finite_domain` | `UnknownFiniteDomain` | `unknown_z3` | `UnknownZ3` |
| `z3_timeout` | `Z3Timeout` | `z3_resource_exhausted` | `Z3ResourceExhausted` |
| `unknown_deferred_mode` | `UnknownDeferredMode` | `exit_unsat` | `ExitUnsat` |
| `symbolic_assertion` | `SymbolicAssertion` | `path_timeout` | `PathTimeout` |
| `no_join` | `NoJoin` | `has_back_edge` | `HasBackEdge` |
| `exception_check` | `ExceptionCheck` | `region_escaped` | `RegionEscaped` |
| `stack_escaped` | `StackEscaped` | `step_budget` | `StepBudget` |
| `nesting_limit` | `NestingLimit` | `fragment_limit` | `FragmentLimit` |
| `state_effect` | `StateEffect` | `unknown_extern` | `UnknownExtern` |
| `recursive_effect` | `RecursiveEffect` | `callee_state_write` | `CalleeStateWrite` |
| `register_read_after_write` | `RegisterReadAfterWrite` | `repeated_register_write` | `RepeatedRegisterWrite` |
| `register_read_write` | `RegisterReadWrite` | `register_sequence` | `RegisterSequence` |
| `relaxed_register` | `RelaxedRegister` | `incompatible_state` | `IncompatibleState` |
| `union_payload` | `UnionPayload` | `depth_mismatch` | `DepthMismatch` |
| `loop_history_mismatch` | `LoopHistoryMismatch` | `sampling_state` | `SamplingState` |
| `policy_off` | `PolicyOff` | `symbolic_jump` | `SymbolicJump` |
| `monomorphize` | `Monomorphize` | `expression_retry` | `ExpressionRetry` |
| `unary_retry` | `UnaryRetry` | `binary_retry` | `BinaryRetry` |
| `variadic_retry` | `VariadicRetry` | `special_call_retry` | `SpecialCallRetry` |
| `integer_conversion` | `IntegerConversion` | `retry_condition` | `RetryCondition` |
| `symbolic_value_enumeration` | `SymbolicValueEnumeration` | `retry_operand` | `RetryOperand` |
| `announce_pc` | `AnnouncePc` | `interrupt` | `Interrupt` |
| `zero_instruction` | `ZeroInstruction` | `limit_sampling` | `LimitSampling` |
| `limit_truncation` | `LimitTruncation` | `assume` | `Assume` |
| `assert` | `Assert` | `arbitrary` | `Arbitrary` |
| `exit` | `Exit` |  |  |

| 输出位置 | 旧标签 | 新标签 |
| --- | --- | --- |
| `SmtError` 有限域错误详情 | `unknown_finite_domain` | `FiniteDomain` |
| `SmtError` 延后查询错误详情 | `unknown_deferred_mode` | `DeferredQuery` |
| `SmtError` 无 SMT 错误详情 | `unknown_deferred_mode` | `NoSmt` |
| `SmtError` Z3 未判定详情 | `unknown_z3` | `Z3Unknown` |
| `SmtError` Z3 超时和资源耗尽详情 | `z3_timeout`、`z3_resource_exhausted` | `Z3Timeout`、`Z3ResourceExhausted` |
| 未完成路径的 `Val::Poison` 诊断 | `sail-poison` | `Poison` |

## 保留的用途和临时原因

| 来源 | 保留的字符串 |
| --- | --- |
| SMT 查询用途 `purpose` | `model_or_general`、`model_or_general_query`、`model_query_deadline`、`mandatory_query`、`boolean_proof`、`branch_feasibility`、`range_proof`、`terminal_value`、`model_value`、`path_execution`、`symbolic_value_enumeration`、`monomorphize`、`unclassified` 及原语操作名 |
| 无 SMT 统计和区域诊断 | `structurally_proved_checks`、`assumed_safe_checks`、`unverified_assertions` 及查询用途。区域阶段、差异描述如 `merge_states`、`local_join_rejected`、`missing_arm`、`init_mismatch` 和 `unsupported_value` |
| 路径与编码诊断 | `path-error`、`arm-error-leaf`，以及机器编码缺失、仍有未具体化位或宽度不支持的说明 |
| 合并枚举、验证及见证 | `output_budget`、`stop_file`、`path_cap`、`component_domain_exceeds_verification_cap`、`no_model`、`no_valid_witness` |
| 透传文本 | Z3 的原始原因如 `canceled`、`memout`，以及差分测试 worker 的错误详情 |

## 验证

受测 Isla 为 `e7c88a402514ed731a4664b812a3d61b80c4e2d3` 加本次未提交差异。Rust／Cargo 1.93.1，四个 release 二进制实际链接官方 Z3 `d6c9b4fbb` 安装中的 `libz3.so.5.4`。验证于 2026-11-23 至 24 日完成。构建产物和原始日志放在数据盘的 `.worktree/json-reason-names-20261123-artifacts/`。

| 检查 | 结果 |
| --- | --- |
| 实现前的枚举遍历测试 | 如期失败。实际为 `unknown_finite_domain`，期望为 `UnknownFiniteDomain`。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/red.log) |
| Rust 定向测试 | Isla 核心 105 项、isarch 4 项通过。逐个检查变体的 serde、`Display` 和反序列化，覆盖合并拒绝、首次未判定的详细记录和汇总、路径处置、Z3 资源限额及旧缓存原键。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/final-tests.log) |
| scheduler 策略 | 交付工作树的 17 项停止规则、错误隔离和内存保护测试通过，覆盖 `UnknownExtern` 的两种快照格式。首次 Python 调用缺少测试模块搜索路径，后续补齐。 [交付测试日志](../../../../../.worktree/json-reason-names-20261123-artifacts/scheduler-final.log) |
| scheduler 本机队列 | 候选首轮批量调用中该用例通过，后续复测超过 35 秒外限，包括在交付树及隔离副本中的复测。隔离基线通过。复核时发现早先一次隔离通过仍在测基线，已经排除。带候选的隔离复测只打印启动路径，未产出队列汇总，原因未定位。已回收本次测试残留控制器。 [首轮日志](../../../../../.worktree/json-reason-names-20261123-artifacts/scheduler-tests.log) · [隔离基线](../../../../../.worktree/json-reason-names-20261123-artifacts/scheduler-direct-baseline.log) · [隔离候选](../../../../../.worktree/json-reason-names-20261123-artifacts/scheduler-direct-isolated.log) |
| release | `isarch`、`isla-execute-function`、`isla-property`、`isla-property129` 构建通过。 [日志](../../../../../.worktree/json-reason-names-20261123-artifacts/release.log) |
| 格式和文本扫描 | `cargo fmt --all --check` 及两个仓库的 `git diff --check` 通过。现行拒绝代码和消费者无旧标签。检索命中的旧拼写用于配置、内部模块或函数名、缓存兼容夹具、新旧对照和历史记录。 |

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
cargo build --locked -j 8 --release --bin isarch --bin isla-execute-function --bin isla-property --bin isla-property129
cargo fmt --all --check
```
