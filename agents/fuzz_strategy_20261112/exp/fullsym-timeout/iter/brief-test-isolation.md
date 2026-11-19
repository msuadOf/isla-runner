# 修复区域测试并行时的全局计数器互相干扰

## 现象
isarch 上 `cargo test -p isla-lib --lib region_merge -- --test-threads=8`（`RUST_MIN_STACK=67108864`）有 1 项失败：`executor::tests::region_merge_tests::merge_diagnostics_execution_is_observational`，在 `isla-lib/src/executor/tests/region_merge_tests.rs:4546` 的 `assert_eq!(timing["all_smt"]["queries"]["sum"], on_queries)` 失败；`--test-threads=1` 全部 124 项通过。之前平铺合并第二轮也遇到过同类现象（全局计数 34/28）。

## 根因（已初步判断，需你确认）
测试读取的是**进程级全局**状态：`crate::smt::test_query_count()`（全局查询计数）、`stats::merge_timing::summary_for_test()`、`diag::configure("off"/"detail")` 与 `diag::summary_for_test()`（诊断开关与汇总）、`shared.execution_stats`。并行线程里的其它区域测试也做真实 SMT 查询并写这些全局状态，于是"开启诊断前后查询数相等""汇总里的查询总数等于本测试的查询数"这类断言被别的测试污染。

## 要做（详细）
1. 先检索：`rg -n "test_query_count|summary_for_test|diag::configure|merge_timing::|reset_for_test" isla-lib/src` 列出所有读写这些全局状态的测试与被测函数，写进报告（文件:行号）。
2. 选方案并说明理由。首选**测试串行化**：在 `isla-lib/src/executor/tests/` 的测试公共位置（先检索已有的测试辅助模块，已有就复用，不要新建平行辅助）增加一个全局互斥（`static GLOBAL_DIAGNOSTICS_LOCK: Mutex<()>`，守卫处理 PoisonError 用 `unwrap_or_else(|e| e.into_inner())` 以免一个测试 panic 连带全部失败），**所有**读取或配置上述全局状态的测试在整个测试体里持有它。不得把生产代码的全局计数器改成线程局部（生产环境是多线程共享统计）；不得用环境变量；不得用 `#[serial]` 之类新依赖（除非仓库已使用）。
3. 不能改变任何被测行为或断言语义；已有 `--test-threads=1` 的通过结果必须保持。
4. 验证：`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=8` 连续运行 **5 次**全部通过（记录 5 次的通过数）；`smt::dedup`、`shared_history`、`config::tests` 各跑一次通过；再用 `--test-threads=1` 跑一次区域测试确认 124 通过。

## 规则
- 工作树 `.worktree/isla-test-isolation-20261118`，分支 `fix/test-global-isolation-20261118`（基于 isarch@ef5e571b）；只改此树的测试代码；git 写操作由 Claude 做；Z3 环境：`LIBRARY_PATH` 与 `LD_LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`，独立 `CARGO_TARGET_DIR`。
- 防御性编程，不写 fallback；中文；先写失败复现（并行跑能稳定复现的方式，如循环运行若干次），再修。
- 报告追加到 iter/result.md 新章节「区域测试并行隔离」，写前重读、局部编辑；先结论后证据，写清未验证项。
- 单步 30 分钟无进展则停下汇报。
