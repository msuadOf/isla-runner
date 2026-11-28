# Release 诊断与守卫读取测试修复（2026-11-29）

两项测试已修复。在 debug 和 release 中分别单独运行、随 `isla-lib` 全库运行，均通过。两种构建各通过 1,519 项单测、54 项集成测试和 3 项文档测试。代码已提交到 `perf/release-diag-test-20261128`，基点为 `be425348`。

## 根因与修复

- **诊断名称在 release 中写错。** 基点的 debug 测试通过，release 实际得到 `wakeup_request`，预期为 `print`。这两个原语的函数体都返回 `Val::Unit`，优化时共享了实现地址。旧 IR 改写丢掉了注册名，诊断按函数指针反查，再在同地址候选中按副作用等级和名称排序，选出了别的原语。修复在改写成一元、二元或多元原语指令时，按冻结 IR 中的指令位置保存注册名。静态拒绝诊断读取这个名字。测试改用实际 IR 加载入口，分别断言 `print` 与 `prerr_endline`。直接构造且只带函数指针的指令沿用既有保守名称选择。 [函数体](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/primop.rs#L3656) · [反查规则](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/primop/effects.rs#L321) · [IR 改写](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/ir.rs#L1649) · [诊断](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/executor/region_summary.rs#L320) · [回归测试](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/executor/tests/region_admission_tests.rs#L260)
- **守卫读取测试依赖其他测试初始化 SMT。** debug 和 release 在新进程单跑时，都在 `Solver::new_with_symbol_namer` 访问进程级 `SMT_CONFIG` 时 panic。测试现于创建求解器前显式调用 `configure_tastic(Tactic::Qfaufbv)`，与同模块的其他测试一致。原有事件顺序和守卫断言全部保留。 [初始化要求](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/smt.rs#L3049) · [测试修复](../../.worktree/isla-release-diag-test-20261128/isla-lib/src/smt/transaction_tests.rs#L879)

## 验证

基点按 `cargo test -p isla-lib <测试名> -- --nocapture` 复现，release 加 `--release`。debug 守卫读取用基点构建出的同一个单测程序加 `--exact` 独立复现。 [debug 诊断](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/baseline-debug-diagnostics_state_effect_rejections_name_the_instruction.log) · [release 诊断](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/baseline-release-diagnostics_state_effect_rejections_name_the_instruction.log) · [debug 守卫读取](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/baseline-debug-direct-smt_guarded_read_order_is_deferred_until_outer_publication.log) · [release 守卫读取](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/baseline-release-smt_guarded_read_order_is_deferred_until_outer_publication.log)

修复版用 Rust／Cargo 1.93.1 和 Z3 5.4.0 验收。共享盘写入阻塞时终止了在途构建，改用 `-j 8 --target-dir "$tmp_target"` 将构建产物放到临时内存盘。每条测试命令的外限为 30 分钟。单项仍用上面的筛选命令，全库用 `cargo test -p isla-lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，release 两种命令均加 `--release`。全库每种构建各有 27 项既有忽略和 1 项按简报跳过。临时构建目录已清理。

| 检查 | debug | release |
| --- | --- | --- |
| 诊断测试单跑 | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-debug-diagnostics_state_effect_rejections_name_the_instruction.log) | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-release-diagnostics_state_effect_rejections_name_the_instruction.log) |
| 守卫读取测试单跑 | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-debug-smt_guarded_read_order_is_deferred_until_outer_publication.log) | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-release-smt_guarded_read_order_is_deferred_until_outer_publication.log) |
| 全库，包含上述两项 | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-debug-suite.log) | [通过](../../.worktree/isla-release-diag-test-20261128/target/release-diag-test-logs/ram-release-suite.log) |

`cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。

## 提交

- `cfc47a536cfe8afe058d3140400cf31f583fe900` 保留原语调用点的注册名以修复拒绝诊断
- `31fee989bd6827fa440ffa7b67906a5a06b6c010` 让守卫读取排序测试自行初始化 SMT
