# 有/无 Z3 逻辑统一：改代码前审计

起点 `fc7cc763`，分支 `refactor/smt-nosmt-unify-20261118`；指定工作树干净。检索范围 `isla-lib/src` 和 `src`，匹配行计数（同一行多个匹配只算一处）。

含测试 79 处，排除测试 60 处；分类：{'C': 23, '测试': 19, 'D': 21, 'A': 15, 'B': 1}。

## 整改决策

复用 `SmtResult`、`structural_bool`、分支证明缓存和 deferred_assertions。用 `Option<SmtResult>` 表达可选判定：None 表示未作证明的 Unknown，Some 保留真实 Sat/Unsat/Unknown/Error；禁止把跳过的检查伪装成 Sat。实际 solver Unknown 继续按旧调用点报错/拒绝。只把 D 的模式选择移到判定层，既有 A/C/B 不重构。

现有 skip/defer 分支刻意不做结构剪枝，连已知假候选也保留完整守卫。为保持行为，不扩大结构剪枝覆盖范围；结构判定继续复用既有安全检查/具体化路径。给所有可选分支加结构剪枝会改变无 SMT 区域分布，作为剩余行为差异记录，不在机械整改里顺带修改。

实现前先用现有入口新增特征测试，覆盖真/假分支候选、区域出口、断言义务、布尔证明与必需查询拒绝；再将相同断言接到统一判定接口。

## 逐处列表

| 文件:原行号 | 函数 | 判断 | 分类 | 处理 |
| --- | --- | --- | --- | --- |
| `src/isarch_main.rs:683` | `isla_main` | `skip_branch_checks: solver_region_options.skip_branch_checks,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch_main.rs:684` | `isla_main` | `skip_bool_proofs: solver_region_options.skip_bool_proofs,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch_main.rs:686` | `isla_main` | `keep_bool_proofs: solver_region_options.no_smt_keep_bool_proofs,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch_main.rs:689` | `isla_main` | `eprintln!("未认证候选构造：no_smt=true keep_bool_proofs={}", solver_region_options.no_smt_keep_bool_proofs);` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config.rs:2563` | `no_smt_solver_config_defaults_switches_and_runtime_snapshot` | `for field in ["skip_branch_checks", "skip_bool_proofs", "no_smt", "no_smt_keep_bool_proofs"] {` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2564` | `no_smt_solver_config_defaults_switches_and_runtime_snapshot` | `let prefix = if field == "no_smt_keep_bool_proofs" { "no_smt=true\n" } else { "" };` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2581` | `no_smt_solver_config_rejects_old_and_misplaced_fields` | `for field in ["skip_branch_checks", "skip_bool_proofs", "no_smt", "no_smt_keep_bool_proofs"] {` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2599` | `no_smt_solver_config_proof_dependency` | `for text in ["no_smt_keep_bool_proofs=true", "no_smt=true\nno_smt_keep_bool_proofs=true\nskip_bool_proofs=true"]` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2603` | `no_smt_solver_config_proof_dependency` | `merge_config("[execution_limits.solver]\nno_smt=true\nno_smt_keep_bool_proofs=true").unwrap();` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2667` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `skip_branch_checks = true` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2668` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `skip_bool_proofs = true` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2670` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `no_smt_keep_bool_proofs = false` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2696` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `skip_branch_checks: true,` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2697` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `skip_bool_proofs: true,` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/config.rs:2699` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `no_smt_keep_bool_proofs: false,` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/executor/region_merge.rs:139` | `feasible` | `if solver.region_queries_deferred() &#124;&#124; solver.branch_checks_skipped() {` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:541` | `try_region` | `let mut candidate_frame = if solver.no_smt() { None } else { Some(frame.clone()) };` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:543` | `try_region` | `let defer = solver.no_smt()` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:584` | `try_region` | `if defer && !nested && output.is_ok() && !solver.no_smt() {` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:599` | `try_region` | `let result = if defer && !nested && result.is_ok() && !solver.no_smt() {` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:841` | `execute_region` | `let close_result = if solver.region_queries_deferred() &#124;&#124; solver.no_smt() {` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/executor/region_merge.rs:1835` | `execute_loop_region` | `let close_result = if solver.region_queries_deferred() &#124;&#124; solver.no_smt() {` | D | 统一分支/臂关闭/出口判定；帧副本依据是否需要出口验证 |
| `isla-lib/src/primop.rs:299` | `optimistic_assert` | `if solver.no_smt() {` | D | 断言是否延迟下沉到现有义务接口；调用方只处理一次 |
| `isla-lib/src/primop.rs:351` | `pessimistic_assert` | `if solver.no_smt() {` | D | 断言是否延迟下沉到现有义务接口；调用方只处理一次 |
| `isla-lib/src/primop.rs:1327` | `proven_symbolic_i128` | `if solver.no_smt() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/primop.rs:3146` | `eq_anything` | `if !solver.no_smt() && solver.check_sat_with(&both_tags, info).is_unsat()? {` | D | 构造子载荷过滤改用可选可行性判定，Unknown不剪枝 |
| `isla-lib/src/primop.rs:3153` | `eq_anything` | `if solver.no_smt()` | D | 构造子载荷过滤改用可选可行性判定，Unknown不剪枝 |
| `isla-lib/src/primop.rs:3188` | `eq_anything` | `if !solver.no_smt() && solver.check_sat_with(&equal_tag, info).is_unsat()? {` | D | 构造子载荷过滤改用可选可行性判定，Unknown不剪枝 |
| `isla-lib/src/primop.rs:3194` | `eq_anything` | `if solver.no_smt()` | D | 构造子载荷过滤改用可选可行性判定，Unknown不剪枝 |
| `isla-lib/src/primop.rs:8017` | `no_smt_stage1_bool_skip_preserves_symbolic_expression` | `cfg.solver_options.skip_bool_proofs = true;` | 测试 | 现有特征/配置回归，不属生产判断 |
| `src/isarch/memory_model.rs:183` | `symbolic_read` | `if !solver.no_smt()` | D | 初态/编码/终态验证改由可选判定返回；保留认证和错误传播 |
| `src/isarch/encoding.rs:59` | `mapping_paths` | `let viability = if solver.no_smt() {` | D | 初态/编码/终态验证改由可选判定返回；保留认证和错误传播 |
| `src/isarch/region_options.rs:20` | `模块/字段` | `("skip_branch_checks", "skip-branch-checks"),` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:21` | `模块/字段` | `("skip_bool_proofs", "skip-bool-proofs"),` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:23` | `模块/字段` | `("no_smt_keep_bool_proofs", "no-smt-keep-bool-proofs"),` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:90` | `apply_cli` | `"skip_branch_checks" => updated.solver.skip_branch_checks = value,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:91` | `apply_cli` | `"skip_bool_proofs" => updated.solver.skip_bool_proofs = value,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:93` | `apply_cli` | `"no_smt_keep_bool_proofs" => updated.solver.no_smt_keep_bool_proofs = value,` | C | 配置、CLI、默认值或启动提示 |
| `src/isarch/region_options.rs:226` | `no_smt_cli_preserves_toml_and_supports_bare_and_false` | `let text = if *field == "no_smt_keep_bool_proofs" {` | 测试 | 现有特征/配置回归，不属生产判断 |
| `src/isarch/region_options.rs:237` | `no_smt_cli_preserves_toml_and_supports_bare_and_false` | `let expected = if *field == "no_smt_keep_bool_proofs" {` | 测试 | 现有特征/配置回归，不属生产判断 |
| `src/isarch/region_options.rs:243` | `no_smt_cli_preserves_toml_and_supports_bare_and_false` | `let args = if *field == "no_smt_keep_bool_proofs" {` | 测试 | 现有特征/配置回归，不属生产判断 |
| `src/isarch/exec.rs:1840` | `run_symbolic_execute_with_target` | `if !solver.no_smt() {` | D | 初态/编码/终态验证改由可选判定返回；保留认证和错误传播 |
| `src/isarch/exec.rs:2041` | `run_symbolic_execute_with_target` | `if !solver.no_smt() && !solver.has_stashed_model() {` | D | 初态/编码/终态验证改由可选判定返回；保留认证和错误传播 |
| `src/isarch/exec.rs:2110` | `run_symbolic_execute_with_target` | `if solver.no_smt() { "uncertified" } else { "checked" }` | B | 终态认证输出 |
| `isla-lib/src/smt/no_smt.rs:35` | `no_smt` | `pub fn no_smt(&self) -> bool {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt/no_smt.rs:56` | `no_smt_safety` | `if !self.no_smt() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt/no_smt.rs:70` | `no_smt_assertion` | `assert!(self.no_smt());` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:665` | `模块/字段` | `pub skip_branch_checks: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/smt.rs:666` | `模块/字段` | `pub skip_bool_proofs: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/smt.rs:3024` | `branch_checks_skipped` | `pub fn branch_checks_skipped(&self) -> bool {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3025` | `branch_checks_skipped` | `self.ctx.solver_options.skip_branch_checks &#124;&#124; self.no_smt()` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3040` | `check_sat_with_for_bool` | `if self.ctx.solver_options.skip_bool_proofs &#124;&#124; (self.no_smt() && !self.ctx.solver_options.keep_bool_proofs) {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3045` | `check_sat_with_for_bool` | `if self.no_smt() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3061` | `check_sat_with_strategy` | `if self.no_smt() && !matches!(purpose, query::QueryPurpose::BooleanProof) {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3223` | `check_sat` | `if self.no_smt() && !self.boolean_proof_active {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt.rs:3358` | `check_sat_deadline` | `if self.no_smt() && !self.boolean_proof_active {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/executor/tests/region_merge_tests.rs:5183` | `no_smt_stage1_synthetic_jump_keeps_full_guards` | `cfg.solver_options.skip_branch_checks = skip;` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/executor/tests/region_merge_tests.rs:5275` | `deferred_rejection_restores_frame_with_branch_and_bool_checks_skipped` | `config.solver_options.skip_branch_checks = true;` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/executor/tests/region_merge_tests.rs:5276` | `deferred_rejection_restores_frame_with_branch_and_bool_checks_skipped` | `config.solver_options.skip_bool_proofs = true;` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/smt/dedup.rs:46` | `check_sat_with_for_branch` | `if self.deferred_region_queries &#124;&#124; self.branch_checks_skipped() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt/dedup.rs:63` | `note_jump_results` | `if !self.deferred_region_queries && !self.branch_checks_skipped() && a && b {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/smt/dedup/tests.rs:294` | `no_smt_stage1_switches_are_independent_and_never_certify_branches` | `SolverOptions { skip_branch_checks: branches, skip_bool_proofs: booleans, ..Default::default() };` | 测试 | 现有特征/配置回归，不属生产判断 |
| `isla-lib/src/executor/symbolic_length.rs:90` | `retry_symbolic_length` | `if solver.no_smt() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
| `isla-lib/src/config/path_merge.rs:17` | `模块/字段` | `pub skip_branch_checks: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/path_merge.rs:19` | `模块/字段` | `pub skip_bool_proofs: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/path_merge.rs:23` | `模块/字段` | `pub no_smt_keep_bool_proofs: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:10` | `模块/字段` | `pub skip_branch_checks: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:12` | `模块/字段` | `pub skip_bool_proofs: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:16` | `模块/字段` | `pub no_smt_keep_bool_proofs: bool,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:58` | `from_config` | `skip_branch_checks: limits.solver.skip_branch_checks,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:59` | `from_config` | `skip_bool_proofs: limits.solver.skip_bool_proofs,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:61` | `from_config` | `no_smt_keep_bool_proofs: limits.solver.no_smt_keep_bool_proofs,` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:83` | `validate` | `if self.no_smt_keep_bool_proofs && (!self.no_smt &#124;&#124; self.skip_bool_proofs) {` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/config/region_options.rs:84` | `validate` | `return Err("no_smt_keep_bool_proofs 需要 no_smt=true 且 skip_bool_proofs=false".into());` | C | 配置、CLI、默认值或启动提示 |
| `isla-lib/src/executor.rs:338` | `read_register_from_vector` | `let in_bounds_sat = solver.no_smt() &#124;&#124; !solver.check_sat_with(&in_bounds, info).is_unsat()?;` | D | 边界可行性查询下沉；安全前提仍复用no_smt_safety |
| `isla-lib/src/executor.rs:512` | `write_register_from_vector` | `let in_bounds_sat = solver.no_smt() &#124;&#124; !solver.check_sat_with(&in_bounds, info).is_unsat()?;` | D | 边界可行性查询下沉；安全前提仍复用no_smt_safety |
| `isla-lib/src/executor.rs:2176` | `run_loop_inner` | `let can_be_true = if solver.branch_checks_skipped() {` | D | 分支调用统一消费可行性；禁用判定保留候选且不登记证明 |
| `isla-lib/src/executor.rs:2183` | `run_loop_inner` | `let can_be_false = if solver.branch_checks_skipped() {` | D | 分支调用统一消费可行性；禁用判定保留候选且不登记证明 |
| `isla-lib/src/executor.rs:2974` | `run_loop_inner` | `if solver.no_smt() {` | A | 判定能力/必需查询边界；保持现有结构判定与拒绝 |
