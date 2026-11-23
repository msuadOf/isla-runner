# 未判定原因分类（2026-11-23）

独立候选已把拒绝原因拆成四类。39 项定向测试通过，isarch 与另外三个受影响的命令完成 release 构建。样本验收、嵌套回滚及显式丢弃夹具的路径数符合原预期。候选基于 Isla `8893fa65`，修改留在 `perf/unknown-taxonomy-20261123` 工作树，未提交。

| JSON 的 `reason` | 发生条件 | 诊断与处置 |
| --- | --- | --- |
| `unknown_finite_domain` | 已启用有限域推导，但无法提供消费者可用的候选，且当前不能取模型 | 保留符号编号、位宽和已有候选。可选的有限域分析返回空信息本身不计拒绝。 |
| `unknown_solver` | 实际 Z3 查询返回 UNDEF、证明耗尽资源或受保护的 Z3 操作超时 | UNDEF 保留查询目的、位置、耗时和原生 reason-unknown；软中断保留原操作、时限与转储。可选布尔证明仍保留原表达式。 |
| `unknown_deferred_mode` | 延后区域或无 SMT 模式阻止必需查询 | 记录用途与位置；跳过可选证明、成功登记义务的操作也能继续执行。 |
| `path_timeout` | 执行路径自己的墙钟预算耗尽 | 沿用独立 `ExecError::Timeout` 及 `on_path_timeout`。缺省在最终到限时 panic。 |

基线还有一项已确定的结果。根出口检查明确返回 Unsat 时，有一个回滚分支也写 `solver_unknown`。候选把这个分支记为 `exit_unsat`；存在已保存错误叶时的原有死出口分支仍按原条件处理。

## 基线盘点

以下行号属于基线，路径省略 `isla-lib/src/` 前缀，标有 `src/isarch/` 的路径相对 Isla 根目录。

| 产生或消费位置 | 基线结果 | 可直接判定的原因 |
| --- | --- | --- |
| `smt/finite_domain.rs:440–512,697,729` 和投影、交集、索引 | Known、Bounded 或 Unknown 作为内部推导结果 | 可以。仅在消费者没有可用候选、也不能完成模型枚举时形成拒绝。 |
| `primop.rs:1375–1435`、`executor/symbolic_length.rs:177,653–758` | 可选唯一值证明可返回 None；不可用的候选转模型枚举，受阻时写 NoSmt 或 SolverUnknown | 可以。有限域启用而候选不足、有限域被关闭、实际 Z3 查询失败可在枚举点分别判定。 |
| `smt.rs:3621,3642–3655,3815–3819,3951–3955`、`smt/no_smt.rs:57` | 跳过布尔证明、延后查询返回裸 Unknown；no_smt 强制查询返回 NoSmt | 可以。调用点知道模式、目的与源码位置。 |
| `smt.rs:3792–3798,3860,3994`、`smt/query.rs:159` | Z3 的 UNDEF 转为 Unknown 错误，可选布尔证明耗尽限额返回裸 Unknown；软中断携带 SmtTimeout | 可以。必须从执行该次查询的原生 solver 读取 reason-unknown。 |
| `smt/deferred_assertions.rs:140–166`、`smt/dedup.rs:58` | 既记录延后阻塞，也记录成功转为义务或跳过的查询 | 可以。登记义务本身不产生拒绝。 |
| `executor/region_merge.rs:236–240,775–812`、`executor/region_engine.rs:148,193` | 臂内失败、出口查询未定一律转 SolverUnknown，另有 SmtError；出口 Unsat 也可能转 SolverUnknown | 需要保留上游载荷。出口已证 Unsat 可直接区分。 |
| `executor.rs:2496–2526`、`executor/region_merge.rs:544,880–902` | 一个开关决定是否将嵌套拒绝转为外层两个片段 | 从带类型的拒绝决定保留片段，回滚和发布规则沿用原实现。 |
| `executor.rs:1290,1974`、`executor/speculation.rs:165–167` | 路径超时用 ExecError::Timeout，区域原因写 timeout | 可以。路径墙钟与 Z3 单次操作计时分别计数。 |
| `executor/stats/merge_diagnostics.rs:652–669`、`executor/stats.rs:313` | 以字符串匹配 solver_unknown 或按拒绝枚举记数 | 从拒绝枚举取得类别。首个被延后的查询与最终根拒绝可以有不同原因。 |
| `smt.rs:2702,2711`、`executor/samples.rs:203,556,647,1006`、`executor/{sample_fast,sample_mutation,merge_enumeration}.rs`、`memory.rs`、`src/isarch/{exec,encoding,mod}.rs` | 未定转为无载荷 Z3Unknown，或终止本次可选枚举 | 从结果透传。布尔简化、候选见证、property、axiomatic 和 execute-function 还有只按可用性分支的消费者。 |
| `config/{path_merge,region_options}.rs`、`config.rs:2757,2869` | 一个布尔字段，默认关闭 | 配置解析可以拒绝已删除字段。 |

[逐行检索结果（含测试及同名项）](../../../../../.worktree/unknown-taxonomy-artifacts/baseline-sites.txt)

## 分类如何传到输出

有限域、模式及 Z3 诊断由 `SmtError` 的不同变体携带。SMT 结果同时保留“可以放弃这项可选证明”和“查询失败”两种控制流。执行器将具体原因传到区域拒绝或路径错误，并以 `SpeculativeRejectReason` 的枚举值生成 JSON。区域的 `failure_reasons`、推演的 `reason_counts`、终止错误的 `summary.failure-reasons` 分别统计区域尝试、推演拒绝和已收集的终止错误；这些口径不能相加。缓存 manifest 会保存终止错误分类，旧摘要缺少该项时读取为空表。

例如，延后事务中的 64 位符号没有可用候选时，枚举点记录 `unknown_finite_domain` 和实际符号。在同一事务直接调用 `check_sat` 则记录 `unknown_deferred_mode`，用途是 `model_or_general`。夹具验证两步的原生检查增量均为零。另一个 `zero_extend` 夹具的目标位宽参数为 128 位，已有候选是 32、64；当消费者下界为 40 且结构信息不足以消除 32 时，诊断保留两项候选。

根结束事件分别保留最终拒绝和首处未判定。首个被延后的模型查询可以先于有限域拒绝发生；汇总键同时含根拒绝原因和首处原因。普通探索的 `dead` 策略只对已归属单条路径的真实求解失败生效。样本绑定和验收仍返回查询错误。

## 配置迁移与升级评估

`[execution_limits.path_merge]` 下的 `partial_commit_finite_domain`、`partial_commit_solver`、`partial_commit_deferred_mode` 分别控制对应嵌套拒绝是否在外层保留两个片段，缺省全关。CLI 使用相同名称，将下划线换成连字符并加 `--`。旧字段 `partial_commit_solver_unknown` 在 TOML 解析时报错。逐路径到限按简报第 4 类沿用 `on_path_timeout`；给已用尽墙钟的片段再开一个重试开关会改变路径预算。[TOML 示例](../../../../../.worktree/isla-unknown-taxonomy-20261123/specs/isarch-cli.md#探索路径的限时与求解失败)

- **有限域不足**。允许即时查询时，现有枚举入口已经会查询当前前缀、取一个模型值并保留剩余守卫。有界上界中可能含不可达值，必须在原前缀上判定候选。若以后在延后区域支持这种升级，应冻结当前臂的守卫、事务断言和待证义务，在独立查询上下文中验证；一次 Sat 只给一个见证，穷尽需要证明剩余式 Unsat。显式 `no_smt` 时应保留未认证状态。
- **延后模式限制**。能写成安全义务的范围和标签检查已有出口认证机制。需要具体模型值才能继续的操作不能只靠登记义务。未来可以评估只读快照，前提是重建逻辑臂前缀及缓冲断言，并保证查询得到的模型、断言和求解知识不会越过回滚。否则沿用退出区域后的普通分叉。此次实现只改变原因传递和显式配置。

## 验证

受测源码为 `8893fa6561a13471afb7a149a4f75d31bd18f5ed` 加此工作树差异。Rust/Cargo 1.93.1，release 链接官方 Z3 构建 `d6c9b4fbb`。所有测试和构建在数据盘本地运行，均已退出。按简报未运行 LOAD；这些夹具支持其覆盖场景的路径等价性。

| 检查 | 观察 |
| --- | --- |
| 红测试 | 基线仍接受已删除字段。无 SMT 长度失败没有所需类别，注入 Z3 UNDEF 后 panic 仍只写 `reason=unknown`。原有路径墙钟夹具已能报告 `path_timeout`。 |
| 分类与策略 | 配置互斥矩阵逐一开启三个开关，路径墙钟和已证 Unsat 均不会触发部分提交。无 SMT／延后分类、真实 Z3 rlimit、终止摘要四项各计 1，以及缓存摘要回读均通过。 |
| 路径和验收 | 显式 `dead` 时，单侧 UNDEF 留下另一侧，两侧 UNDEF 记录两次丢弃。部分提交夹具在递归组织者和平铺组织者的两种事件排序配置下均保留三个原分支的结果，合成一条路径。出口义务 UNDEF 先回放两条路径；验收 UNDEF 返回错误。已证出口 Unsat 仍回滚并恢复入口。 |
| 最终构建 | `cargo fmt --all` 已执行，保留基线中无关文件的排版。`git diff --check` 通过。默认特性下，四个 release 命令构建成功；本轮没有单独构建线程中断特性，软中断分类用结构化超时夹具检查。 |

```sh
cargo test --locked -p isla-lib -p isla --lib -- unknown_solver unknown_taxonomy symbolic_finite_domain_tests read_size_unknown partial_commit path_failure_policy_tests merge_diagnostics_root_records_first_unknown region_arm_worker_failures boolean_proof_rlimit_unknown deferred_exit_queries_never_publish region_merge_f2_force_and_adaptive_errors region_util_defer_ctor_obligation terminal_query_solver_failures region_options_cli_defaults path_timeout_policy --test-threads=1
cargo build --release --locked --bin isarch --bin isla-execute-function --bin isla-property --bin isla-property129
```

[配置红测试](../../../../../.worktree/unknown-taxonomy-artifacts/red.log) · [有限域红测试](../../../../../.worktree/unknown-taxonomy-artifacts/red-finite.log) · [路径策略红测试](../../../../../.worktree/unknown-taxonomy-artifacts/red-policy.log) · [最终定向测试，34＋5](../../../../../.worktree/unknown-taxonomy-artifacts/tests.log) · [release 构建](../../../../../.worktree/unknown-taxonomy-artifacts/release.log)

## 合并位置

候选的主要改动为 `error.rs:58` 的原因载荷、`executor/symbolic_length.rs:630` 的候选枚举、`executor/region_merge.rs:232` 的带原因拒绝及 `:584` 起的区域恢复逻辑。`smt/deferred_assertions.rs` 的错误叶发布、`merge_history` 和 `parallel_arms` 由并行任务处理。本候选只在它们的外围消费类型化结果。

实施期间 `isarch` 前进到 `a2f3ab37`。用临时 Git 索引对该版本执行三方补丁检查，49 个文件均可应用。运行和构建验证对应用户指定的基线；新主线组合未构建。 [三方检查](../../../../../.worktree/unknown-taxonomy-artifacts/merge-check.log) · [完整候选补丁](../../../../../.worktree/unknown-taxonomy-artifacts/candidate.patch)

<details>
<summary>改动函数、类型与候选行号（相对 Isla 工作树）</summary>

| 文件 | 改动位置 |
| --- | --- |
| `isla-axiomatic/src/page_table.rs` | `write:955`、`test_translate:1251` |
| `isla-axiomatic/src/page_table/setup.rs` | `address_constraints_require_sat:1094` |
| `isla-lib/src/config.rs` | `unknown_taxonomy_rejects_removed_combined_switch:2755`、`region_options_toml_accepts_switches_and_limits:2775`、`config_layout_freeze_snapshot_preserves_all_twenty_options:2843` |
| `isla-lib/src/config/path_merge.rs` | `PathMergeConfig:91`、`default:138` |
| `isla-lib/src/config/region_options.rs` | `RegionOptions:8`、`from_config:82` |
| `isla-lib/src/error.rs` | `SmtError:58`、`reject_reason:84`、`diagnostic:93`、`source_loc:112`、`eq:124`、`fmt:149`、`ExecError:180`、`source_loc:254`、`query_failure:296`、`rejection_reason:304`、`remap_symbols:314`、`fmt:350` |
| `isla-lib/src/executor.rs` | `enforce_path_timeout:1974`、`branch_decision:2111`、`run_loop_inner:2260`、`all_unsat_collector:4020`、`trace_collector:4131`、`trace_value_collector:4175`、`unknown_solver_jump_drops_only_the_indeterminate_side:13503`、`unknown_solver_assertion_drops_the_path:13541`、`unknown_solver_in_validation_reaches_the_collector:13573`、`unknown_solver_length_candidate_retains_the_remainder:13594`、`speculation_leak_panics_at_path_collector_boundary:13950`、`speculation_ir_rejects_all_branch_sources_before_side_effects:13973` |
| `isla-lib/src/executor/merge_enumeration.rs` | `satisfiable:209` |
| `isla-lib/src/executor/region_engine.rs` | `close_arm:125`、`append_loop_exit:240` |
| `isla-lib/src/executor/region_engine/join_groups.rs` | `construct:315` |
| `isla-lib/src/executor/region_merge.rs` | `reject:182`、`reject:222`、`reject_query:232`、`feasible:243`、`separate_nested_branch:561`、`try_region:584`、`validate_force_regions:1450` |
| `isla-lib/src/executor/region_summary.rs` | `error:331` |
| `isla-lib/src/executor/sample_fast.rs` | `analyze:125`、`classify:250` |
| `isla-lib/src/executor/sample_mutation.rs` | `query:62` |
| `isla-lib/src/executor/samples.rs` | `sat:199`、`judge:522`、`check:573`、`unknown_solver_acceptance_is_an_error:1001` |
| `isla-lib/src/executor/speculation.rs` | `SpeculativeRejectReason:21`、`is_indeterminate:75`、`partial_commit:79`、`force_diagnostic:172` |
| `isla-lib/src/executor/stats.rs` | `merge_rejected:313`、`rejection:452`、`stats_snapshot_owns_names_and_locations:499` |
| `isla-lib/src/executor/stats/merge_diagnostics.rs` | `Attempt:505`、`start:525`、`finish_rejected:589`、`drop:650`、`record_deferred_query:782`、`execute_arm_error:837`、`record_first_unknown_root:886` |
| `isla-lib/src/executor/stats/merge_diagnostics_tests.rs` | `merge_diagnostics_root_preserves_nested_rejection:192`、`merge_diagnostics_root_records_first_unknown_query:232` |
| `isla-lib/src/executor/stats/solver_failures.rs` | `SolverPathDrop:11`、`is_solver_failure:57`、`handle_solver_path_failure:62`、`PathFailureDiagnostic:110`、`new:123`、`panic:156` |
| `isla-lib/src/executor/symbolic_length.rs` | `fork_symbolic_value:630` |
| `isla-lib/src/executor/tests/merge_enumeration_reference.rs` | `blocking_satisfiable:4` |
| `isla-lib/src/executor/tests/nested_merge_failure_tests.rs` | `unknown_solver_nested_arm_keeps_root_and_survivor:461`、`unknown_solver_nested_arm_panics_in_both_organizers:490`、`partial_commit_unknown_solver_keeps_outer_merge:515`、`unknown_solver_exit_obligation_replays_and_drops_per_path:562` |
| `isla-lib/src/executor/tests/path_failure_policy_tests.rs` | `unknown_solver_panics_for_one_or_both_branch_sides:17`、`path_timeout_panics_before_the_next_instruction:55` |
| `isla-lib/src/executor/tests/read_size_tests.rs` | `read_with_finite_size:12` |
| `isla-lib/src/executor/tests/region_arm_runtime_tests.rs` | `region_arm_worker_failures:270` |
| `isla-lib/src/executor/tests/region_merge_tests.rs` | `region_merge_f2_force_and_adaptive_errors:2777`、`merge_enumeration_coupled_slices_caps_and_failure_result:3154`、`default_complex_feasibility_keeps_three_results_and_rollback:4950`、`lazy_scope_t3_query_exit_materialization:5682`、`partial_commit_default_keeps_root_exit_rollback:5952` |
| `isla-lib/src/executor/tests/symbolic_ctor_unwrap_tests.rs` | `region_util_defer_ctor_obligation_checks_original_guard:56` |
| `isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs` | `symbolic_finite_domain_unknown_reports_error_and_does_not_certify:149`、`symbolic_finite_domain_region_preserves_retry_and_rollback:174`、`symbolic_finite_domain_zero_extend_with_bounded_width:371` |
| `isla-lib/src/memory.rs` | `speculative_ram_write:356`、`check_concrete_overlap:532` |
| `isla-lib/src/primop.rs` | `try_concretize_bool_exp:143`、`proven_symbolic_i128:1368` |
| `isla-lib/src/simplify.rs` | `eval_carefully_part:958` |
| `isla-lib/src/smt.rs` | `SmtResult:2595`、`z3_unknown_error:2605`、`z3_reason_unknown:2622`、`is_sat:2704`、`is_unsat:2713`、`is_unknown:2723`、`check_sat_with_for_bool:3626`、`check_sat_with_strategy:3647`、`check_sat:3816`、`check_sat_deadline:3952` |
| `isla-lib/src/smt/dedup/tests.rs` | `deferred_exit_queries_never_publish_sat_and_restore_after_error:176`、`region_util_defer_range_obligation_preserves_error_domain:358`、`no_smt_stage1_switches_are_independent_and_never_certify_branches:428`、`no_smt_global_zero_checks_and_explicit_safety_assumptions:476`、`unify_characterization_assertions_and_mandatory_queries:537`、`unify_optional_candidate_checks_keep_real_unknown_and_obligations:609` |
| `isla-lib/src/smt/no_smt.rs` | `record:8`、`check_candidate_sat:41` |
| `isla-lib/src/smt/query.rs` | `check_arm_error:120`、`boolean_proof_rlimit_unknown_does_not_limit_range_branch_or_terminal:460` |
| `isla-lib/src/smt/query_tests.rs` | `default_snapshot_keeps_context_configuration_and_explicit_seed:145`、`default_integer_range_proof_preserves_incremental_scope_and_limits:262`、`default_vector_bounds_keep_errors_limits_and_incremental_scope:473`、`default_boolean_proofs_keep_small_incremental_and_unknown_behavior:642` |
| `isla-lib/src/smt/witness.rs` | `randomize_witness:41` |
| `src/execute-function.rs` | `model_collector:372` |
| `src/isarch/encoding.rs` | `mapping_paths:21` |
| `src/isarch/exec.rs` | `encdec_guard_roundtrip_ok:260`、`record_error:931`、`record_error_diagnostic:990`、`diversify_unconstrained_finite_domains:1120`、`run_symbolic_execute_with_target:1722`、`terminal_query_solver_failures_follow_path_policy:3725`、`unknown_taxonomy_counts_each_terminal_reason:3813`、`collector_preserves_first_error_including_non_smt:3849` |
| `src/isarch/memory_model.rs` | `expect_unsat:216`、`expect_sat_with:224` |
| `src/isarch/mod.rs` | `run_mapping:162`、`print_frame_args:346` |
| `src/isarch/path_cache.rs` | `ExplorationSummary:702`、`restored_summary:1127` |
| `src/isarch/region_options.rs` | `BOOL_OPTIONS:4`、`apply_cli:63`、`region_options_cli_defaults_and_boolean_overrides:199`、`unknown_solver_policy_uses_only_solver_table_and_cli:345` |
| `src/isarch/solve_summary.rs` | `SolveSummary:8`、`merge:85`、`solver_timeout_exit_and_invalid_summary:171` |
| `src/property/paths.rs` | `collect_path:394` |

</details>
