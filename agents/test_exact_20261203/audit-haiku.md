# 回归期望未写死的盘点（haiku 只读盘点，2026-12-03，基于 isarch 2999b588）

规则见根 `AGENTS.md`“回归测试期望一律写死”。Claude 已抽查确认第一节的结构性问题（`run_scenarios.py` 的 `reference_differences` 不参与判定）属实；其余行号由 haiku 给出，修改前以源码为准。

## 一、path-merge 运行器：写了确切值但不参与判定（约 333 个字段实例）

`test/path-merge/run_scenarios.py` 把下列字段的不符结果写进 `result.diagnostics["reference_differences"]`（或 `reference_paths`、`merge_records_reference`），状态只看 `errors`／`assertions`／`capability_failures`，所以计数不符仍报 PASS，输出也不打印。

1. `expect_paths_unmerged`／`expect_paths_merged`（202 个场景）：约 1204、1243–1249 行，只写入 `reference_paths`，`result.count` 无人比对。另有 8 个场景缺这两个字段：`terminals/mixed-terminal-guards`、`strings/early-return-reference-width-format`、`references/register-index-rounds`、`memory/misaligned-access-{split,regions,policy,boundary}`、`memory/overlapping-writes-readback`。
2. `long_merged = { paths = N }`（1 个场景）：约 1155–1157 行。
3. `report_native_checks`（2 个场景，`count = 0`）：约 1161–1175、1267–1268、1552–1556 行，只打印“参考 N 次，实测 M 次”；README 约 69 行写“只供参考”。
4. `expect_rejections`（69 个场景）：约 962–966、1310–1312 行，`verify_rejections` 的不符并入 `reference_differences`。
5. `expect_root_rejections`（10）、`expect_local_rejections`（4）、`read_data_ite`（1）、`refutation_windows`（1）：`record_diagnostic`（约 1177–1181 行）把 `CheckError` 转存到 `reference_differences`。
6. `expect_merge_records`（1 个场景）：约 1276–1279 行，只写入 `merge_records_reference`。
7. `symbolic_loop_decisions`（11）、`decided_read_ite_refs`（2）、`loop_entries`（29）：约 1074–1106、1283–1286 行，`loop_result.capability_failures` 只复制进 `reference_differences`。
8. README 约 59、69、73、104、116 行把这些字段写成“诊断／参考／只供参考”。

已核对合规：`register_reads`、`join_probes`、`expected_outcomes`、`.shape.kdl`（树结构精确比较，值用 SMT 等价）。xfail／todo 场景 0 个；`widths/translate-result.sail:7`、`branches/five-leaves-ready-order.sail:10` 是 ready 场景但留有 `reason` 注释，需清理或确认。

## 二、Rust 测试：区间或上下限（A 类，约 58 行）

- `src/isarch/fuzz/difftest/tests.rs:12`（`manifest.len() >= 200`）、`:402`（`original_pairs.len() >= 5`）
- `src/isarch/fuzz/tests.rs:42`（`score(&known) > 1.0`）
- `src/isarch/target/riscv/pma/tests.rs:671`（size 区间）
- `isla-lib/src/executor/stats/merge_diagnostics_tests.rs:92`（`details_emitted <= 1000`）
- `isla-lib/src/executor/stats/merge_timing_tests.rs:51`（`sites.len() <= 4096`）
- `isla-lib/src/executor/region_merge/loop_control_tests.rs:523`（`depth <= 7`）
- `isla-lib/src/executor/tests/region_loop_segment_tests.rs:223、273、491、508、526、578、579`
- `isla-lib/src/executor/tests/region_loop_exit_tests.rs:372`
- `isla-lib/src/executor/tests/region_merge_tests.rs:1948、3404、3456、3589–3590、4762`
- `isla-lib/src/executor/tests/region_arm_runtime_tests.rs:914、940、1201`
- `isla-lib/src/executor/tests/flat_region_merge_tests.rs:453`
- `isla-lib/src/executor/tests/merge_history_tests.rs:173`
- `isla-lib/src/executor/tests/task_queue_tests.rs:53`
- `isla-lib/src/executor/tests/union_vector_tests.rs:555、706`
- `isla-lib/src/smt/deferred_assertions/tests.rs:134、149`
- `isla-lib/src/smt/finite_domain/tests.rs:54、527、676、677、679、736、757、815、816、839、865、902、980、1101、1153、2079`
- `isla-lib/src/smt/finite_domain/branch_tests.rs:116、227`
- `isla-lib/src/smt/finite_domain/incremental_rewrite_tests.rs:56、99`
- `isla-lib/src/smt/finite_domain/arithmetic_tests.rs:476`
- `isla-lib/src/smt/transaction_tests.rs:1612、1652、1835`
- `isla-lib/src/smt/rewrite_tests.rs:104、298`
- `isla-lib/src/primop/vector_bits_tests.rs:318`

## 三、Rust 测试：只查存在／非空（C 类，约 70 行）

- `isla-lib/src/executor/tests/region_merge_tests.rs:306、494、994、1896、2498、4397、5147、5264、5333、5519、5681、5994、6120、6793`
- `isla-lib/src/executor/tests/region_loop_merge_tests.rs:24、183、347、474、557、782、786`
- `region_loop_segment_tests.rs:525`；`region_loop_exit_tests.rs:456、458`；`region_loop_shapes_tests.rs:175`
- `region_arm_runtime_tests.rs:633、931、1425、1455`
- `region_admission_tests.rs:738、777`；`region_global_state_tests.rs:49、91`；`region_filtered_exception_tests.rs:151、193`；`region_filtered_match_tests.rs:97`；`nested_merge_failure_tests.rs:69`；`nested_enum_tests.rs:111`；`flat_region_merge_tests.rs:163、190、220`；`region_engine_tests.rs:177`
- `isla-lib/src/smt.rs:6159、6168、6172、6178`（`take_stashed_model().is_some()`）
- `isla-lib/src/executor.rs:8542、8579、14479、18014、18401`
- `isla-lib/src/executor/samples.rs:1218`；`sample_mutation_tests.rs:100、136`
- `isla-lib/src/executor/stats/merge_diagnostics_tests.rs:91、139`
- `isla-lib/src/primop/effects_tests.rs:9、238、259`
- `isla-lib/src/smt/rewrite_tests.rs:148`；`transaction_tests.rs:25`；`finite_domain/scalar.rs:691`；`finite_domain/incremental_rewrite_tests.rs:407、576`；`smt/dedup/tests.rs:597`
- `src/isarch/fuzz/difftest/tests.rs:63、127`；`src/isarch/target/riscv/pma/tests.rs:206`；`target.rs:2269`；`union_vector_tests.rs:299`；`wide_address_and_monomorphization_tests.rs:192`

## 四、待确认（相对大小、序关系）

- `primop/effects_tests.rs:62、67、71、262`（效果格序 `>=`）
- `src/isarch/fuzz/tests.rs:39、47、56、60`（score 相对大小）
- `executor/region_merge/loop_control_tests.rs:203、222、367`（符号编号 `>= first_symbol`）
- `region_loop_segment_tests.rs:658、673`；`region_loop_exit_tests.rs:267、283`
- `smt/finite_domain/ground_tests.rs:176`（`direct_checks < sparse_checks`）
- `region_arm_tests.rs:54`（符号编号下限）
- `smt/query_tests.rs:1092`（`test_query_count() > before`）
- `target.rs:1039–1062、1149–1152`（`reg_list().contains(...)` 只查成员）

排除：耗时、RSS、错误信息文本的 `contains`。
