# 单一 PMA 根表：本轮复验证据

受测版本：`a9c1181adf2259add982b36e7f271f98fc395940` 加同一工作树本轮修订；目录 `.worktree/isla-pma-target-20261115`，未提交。配置只使用 `[[pma_regions]]`，`atomic`／`backing` 为可选字段。

Rust／Cargo 1.93.1，官方 Z3 5.4.0（`d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f`），构建继续使用 `.tmp/pma-target/target`。本轮日志为 `.tmp/pma-target/single-table/`；[首轮历史](initial-namespace/README.md)不替代本轮复验。

## pma

```sh
cargo test -p isla --lib pma_regions -- --test-threads=1
```

```text
test isarch::target::riscv::pma::tests::pma_regions_absent_returns_none ... ok
test isarch::target::riscv::pma::tests::pma_regions_alias_mapping ... ok
test isarch::target::riscv::pma::tests::pma_regions_aliases_encode_every_legacy_attribute ... ok
test isarch::target::riscv::pma::tests::pma_regions_apply_to_config_registers ... ok
test isarch::target::riscv::pma::tests::pma_regions_detailed_fields_and_override ... ok
test isarch::target::riscv::pma::tests::pma_regions_includes_replace_entire_array_and_keep_merged_value ... ok
test isarch::target::riscv::pma::tests::pma_regions_ir_missing_fields_and_wrong_enum_types_are_rejected ... ok
test isarch::target::riscv::pma::tests::pma_regions_lifecycle_checkpoint_output_and_restore_keep_legacy_names ... ok
test isarch::target::riscv::pma::tests::pma_regions_list_value_alias_fields ... ok
test isarch::target::riscv::pma::tests::pma_regions_optional_metadata_does_not_change_encoding ... ok
test isarch::target::riscv::pma::tests::pma_regions_real_nine_regions_match_original_encoding ... ok
test isarch::target::riscv::pma::tests::pma_regions_symbolic_bounds_hard_fails ... ok
test isarch::target::riscv::pma::tests::pma_regions_symbolic_injection_assigns_register_and_records_syms ... ok
test isarch::target::riscv::pma::tests::pma_regions_symbolic_size_parsing ... ok
test isarch::target::riscv::pma::tests::pma_regions_validation_hard_fails ... ok
test isarch::target::riscv::pma::tests::pma_regions_wrong_architecture_is_rejected ... ok
test result: ok. 16 passed; 0 failed; 0 ignored; 0 measured; 252 filtered out; finished in 0.24s
```

## cache

```sh
cargo test -p isla --lib isarch::path_cache::tests -- --test-threads=1
```

```text
test isarch::path_cache::tests::dag_only_requires_write_and_parses_without_enumeration ... ok
test isarch::path_cache::tests::sail_exception_terminal_dual_encoding_and_old_schema_rejection ... ok
test isarch::path_cache::tests::双编码_完整快照_target_与文件损坏检查 ... ok
test isarch::path_cache::tests::残缺目录必须拒绝 - should panic ... ok
test isarch::path_cache::tests::混合批次必须拒绝 - should panic ... ok
test isarch::path_cache::tests::阶段日志立即落盘并保留顺序 ... ok
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 262 filtered out; finished in 9.38s
```

## samples

```sh
cargo test -p isla --lib isarch::samples::tests -- --test-threads=1
```

```text
test isarch::samples::tests::resident_fast_requires_resident_input ... ok
test isarch::samples::tests::samples_f4_array_reads_keep_constraints_under_arm_guard ... ok
test isarch::samples::tests::samples_f5_复用前态格式化字节与模型查询一致 ... ok
test isarch::samples::tests::samples_f9_报告不得覆盖后端文件 ... ok
test isarch::samples::tests::samples_judge_options_require_check_and_distinct_outputs ... ok
test isarch::samples::tests::samples_options_validate_dependencies_and_limits ... ok
test isarch::samples::tests::samples_predict_配置后端也不创建样本文件 ... ok
test isarch::samples::tests::samples_preserve_lazy_register_input_without_treating_writes_as_input ... ok
test result: ok. 8 passed; 0 failed; 0 ignored; 0 measured; 260 filtered out; finished in 0.27s
```

## hints

```sh
cargo test -p isla --lib isarch::value_hints::tests -- --test-threads=1
```

```text
test isarch::value_hints::tests::detect_prestate_conflicts_reports_overlap ... ok
test isarch::value_hints::tests::hint_pin_sets_scope_and_dimensions ... ok
test isarch::value_hints::tests::materialize_pins_widths_and_validation ... ok
test isarch::value_hints::tests::pattern_expansion_boundaries_and_offsets ... ok
test isarch::value_hints::tests::plan_solve_batches_free_first_and_materialized ... ok
test isarch::value_hints::tests::region_anchors_prefers_concrete_pma_and_skips_symbolic ... ok
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 262 filtered out; finished in 0.02s
```

## includes

```sh
cargo test -p isla-lib --lib config::tests::config_includes -- --test-threads=1
```

```text
test config::tests::config_includes_load_through_isa_config_and_keep_conflict_checks ... ok
test config::tests::config_includes_merge_relative_files_in_order ... ok
test config::tests::config_includes_reject_cycles_missing_files_and_invalid_entries ... ok
test config::tests::config_includes_resolve_relative_to_staged_symlink ... ok
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 962 filtered out; finished in 0.02s
```

## enum

```sh
cargo test -p isla-lib --lib executor::tests::pma_enum_tests -- --test-threads=1
```

```text
test executor::tests::pma_enum_tests::pma_enum_boolean_attributes_merge ... ok
test executor::tests::pma_enum_tests::pma_enum_misaligned_merge ... ok
test executor::tests::pma_enum_tests::pma_enum_reservability_merge ... ok
test executor::tests::pma_enum_tests::pma_enum_reservability_non_eventual_merge ... ok
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 962 filtered out; finished in 1.93s
```

## 构建与真实配置启动

- `cargo check -p isla --bins`：PASS。
- `cargo fmt --all --check`、`git diff --check`：PASS。
- `cargo build -p isla --release --bin isarch`：本轮一次，PASS，1分22秒。
- 真实配置未改动，`list-instructions` 外限60秒、退出0，10.309秒；列出347个clause／743条指令，与首轮未改动配置的stdout完全一致。
- 启动命令及路径见 [summary.json](summary.json)；没有运行clause探索或大型缓存实验。

首轮迁移的TDD失败、Z3版本修正及枚举夹具修正记录保留在历史证据中；本轮44项定向、编译和启动均一次通过。
