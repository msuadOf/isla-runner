# 审计补充与整改后结论

改代码前主审计见 audit-before.md，79处（生产60、测试19）。后续查漏将字段访问、模块声明也纳入：新增26处。扩大检索只补A/B/C/E/测试，没有新增D。当前完整基线清单105处，其中生产79处、测试26处；分类{'C': 37, '测试': 26, 'D': 21, 'A': 16, 'B': 4, 'E': 1}。本表行号全部属于HEAD 6faf20b7（生产代码同fc7cc763），不是整改后的行号。

| 文件:原行号 | 函数 | 判断 | 分类 | 处理 |
| --- | --- | --- | --- | --- |
| `isla-lib/src/config.rs:2669` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `no_smt = true` | 测试 | 现有测试，不属生产判断 |
| `isla-lib/src/config.rs:2698` | `config_layout_freeze_snapshot_preserves_all_twenty_options` | `no_smt: true,` | 测试 | 现有测试，不属生产判断 |
| `isla-lib/src/config/path_merge.rs:21` | `模块/字段` | `pub no_smt: bool,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/config/region_options.rs:14` | `模块/字段` | `pub no_smt: bool,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/config/region_options.rs:60` | `from_config` | `no_smt: limits.solver.no_smt,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/executor/stats/memory_stats.rs:173` | `print` | `if crate::smt::no_smt::options().no_smt {` | B | 未认证诊断/摘要标记 |
| `isla-lib/src/executor/stats/memory_stats.rs:174` | `print` | `eprintln!("{}", crate::smt::no_smt::diagnostics());` | B | 上行认证诊断的输出，不是额外模式分叉 |
| `isla-lib/src/executor/tests/region_merge_tests.rs:5232` | `no_smt_candidate_merge_does_not_check_assertion_or_exit` | `cfg.solver_options.no_smt = true;` | 测试 | 现有测试，不属生产判断 |
| `isla-lib/src/executor/tests/symbolic_ctor_unwrap_tests.rs:63` | `no_smt_constructor_unwrap_assumes_matching_tag_without_query` | `cfg.solver_options.no_smt = true;` | 测试 | 现有测试，不属生产判断 |
| `isla-lib/src/smt.rs:202` | `模块/字段` | `pub mod no_smt;` | E | 模块声明 |
| `isla-lib/src/smt.rs:667` | `模块/字段` | `pub no_smt: bool,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/smt.rs:668` | `模块/字段` | `pub keep_bool_proofs: bool,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/smt/dedup/tests.rs:329` | `no_smt_global_zero_checks_and_explicit_safety_assumptions` | `cfg.solver_options.no_smt = true;` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/smt/dedup/tests.rs:350` | `no_smt_third_mode_only_permits_boolean_proofs_even_in_defer` | `cfg.solver_options.no_smt = true;` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/smt/dedup/tests.rs:351` | `no_smt_third_mode_only_permits_boolean_proofs_even_in_defer` | `cfg.solver_options.keep_bool_proofs = true;` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `isla-lib/src/smt/no_smt.rs:36` | `no_smt` | `self.ctx.solver_options.no_smt` | A | 判定能力读取 |
| `src/isarch/exec.rs:888` | `with_case_quota` | `summary: SolveSummary { uncertified: isla_lib::smt::no_smt::options().no_smt, ..Default::default() },` | B | 未认证诊断/摘要标记 |
| `src/isarch/region_options.rs:22` | `模块/字段` | `("no_smt", "no-smt"),` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `src/isarch/region_options.rs:92` | `apply_cli` | `"no_smt" => updated.solver.no_smt = value,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `src/isarch/region_options.rs:108` | `validate_no_smt_mode` | `if options.no_smt` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `src/isarch/region_options.rs:115` | `validate_no_smt_mode` | `return Err("no_smt 只支持 solve-state --path-cache-only --path-cache-write，不支持样例认证或缓存读回".into());` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `src/isarch/region_options.rs:227` | `no_smt_cli_preserves_toml_and_supports_bare_and_false` | `format!("no_smt=true\n{field}=true")` | 测试 | 现有测试，不属生产判断 |
| `src/isarch/region_options.rs:238` | `no_smt_cli_preserves_toml_and_supports_bare_and_false` | `RegionOptions { no_smt: true, ..Default::default() }` | 测试 | 现有测试，不属生产判断 |
| `src/isarch/region_options.rs:266` | `no_smt_cli_rejects_conflicting_proofs_and_unsafe_modes` | `let options = RegionOptions { no_smt: true, ..Default::default() };` | 测试 | 现有测试，不属生产判断 |
| `src/isarch_main.rs:685` | `isla_main` | `no_smt: solver_region_options.no_smt,` | C | 配置字段/CLI/运行时快照/合法模式验证 |
| `src/isarch_main.rs:688` | `isla_main` | `if solver_region_options.no_smt {` | C | 配置字段/CLI/运行时快照/合法模式验证 |

## D整改与保留

21处D中，20处的模式判定移入既有Solver判定/义务接口，调用方统一消费None（未知且未认证）或Some(SmtResult)（真实判定）。分支/臂复用dedup；断言复用deferred_assertions；构造子/初态/编码/终态复用完整check_sat，不创建另一套模型或合并器。真实Unknown/Error按原调用点传播，不作为候选放行。

保留1处D：region_merge.rs原541行的candidate_frame仍由validates_candidates决定是否复制帧，未查询模式沿用原帧。这是帧存储/恢复差异，虽然源码不再直接写no_smt，不能仅因此称为消除；统一帧所有权需要改变原来的复制成本、并重新验证回滚与内存，不属于本轮机械下沉。明确留待后续，不签D清零。

结构判定继续用已有structural_bool/no_smt_safety/structural_scalar，不添加一套平行化简器。没有把结构判定插入原来直接skip/defer的所有分支：改前特征表明符号形式的false在no_smt下仍是完整守卫候选，新增剪枝会改变该行为；按brief行为保持与停止判据不擅自扩大。故本轮只签局部流程统一，不签指南“每个可选检查都先结构判定”的全量达成。

诊断差异：no_smt根区域出口现在通过统一接口，因此新增obligation/exit_check阶段事件，result=null明确没有查询；实际check为0，不能把该事件当作认证。其它默认样本/查询拒绝/义务/成功守卫保持。
