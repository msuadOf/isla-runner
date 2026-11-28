# 简报：修 release 下才失败的诊断测试（sol high，2026-11-28）

## 背景

- `isla-lib` 测试 `diagnostics_state_effect_rejections_name_the_instruction` 在 release 构建失败、debug 通过；在 `a2cecf68` 上就已失败，是既有问题。
- 另有 `smt_guarded_read_order_is_deferred_until_outer_publication` 单独运行失败、全套运行通过（测试隔离问题），一并查。
- 代码基点：isarch `be425348`。

## 工作树

`.worktree/isla-release-diag-test-20261128`，分支 `perf/release-diag-test-20261128`（已由 Claude 从 isarch 建好）。

## 步骤

1. 用 `cargo test --release -p isla-lib <测试名> -- --nocapture` 复现，对比 debug 输出。判断是测试依赖了 debug 专有行为（`debug_assert`、`cfg(debug_assertions)` 分支、溢出检查、日志级别），还是 release 下真有行为差（这种情况是生产缺陷，优先修生产代码）。
2. 对隔离失败的测试，查它依赖的全局状态（全局计数器、静态缓存、日志初始化、环境）；修成单独运行也通过。
3. 修根因，不删测试、不放宽断言、不加 `#[ignore]`。
4. 验收：两个测试在 debug、release、单独运行、全套运行下都通过；`cargo test -p isla-lib`（跳过已知 `i128_to_i64` 一项）debug 与 release 各一次；`cargo fmt`。

## 规则

- 只在本工作树和本分支上改；不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。
- 不加开关或环境变量。
- 不留 `nohup`／`setsid`／`&` 进程；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-release-diag-test.md`，中文：先结论，再写根因（文件:行号）、修复、提交号。
