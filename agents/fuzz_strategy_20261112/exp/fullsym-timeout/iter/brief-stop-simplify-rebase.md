# 简报：把 SS 分支并入最新 isarch 并解决冲突

SS（整场停止要能打断化简）已验收通过（见 `.worktree/isla-stop-simplify-20261125/result-stop-simplify.md`），但分支基点早于已合入主线的 FR（首次读化简）和 FD（有限域调用）。我在主线试合入时出现 5 个文件的冲突：

- `isla-lib/src/smt/const_binding.rs`（1 处）：SS 的 `simplify_small()` 返回布尔、失败时恢复 `pending` 并提前返回；FR 的主线版本先走 `simplify_terminal_choice()`，否则 `simplify_small()`。两者要合起来：保留 FR 的终端选择复用，同时 SS 的停止语义（被中断就丢弃结果、不写入 `value`、恢复 `pending`）对两条路径都成立。
- `isla-lib/src/smt/finite_domain/arithmetic.rs`（1 处）：FD 改成批量 `batch::assigned_bools`；SS 的版本逐个 `required_constant` 且遇到非常量要返回 false。保留 FD 的批量，同时保证“被停止中断后不产生未完成结论、返回 false”。
- `isla-lib/src/smt/finite_domain/rewrites.rs`（4 处）、`finite_domain/incremental_rewrite_tests.rs`、`smt/rewrite_tests.rs`：同类，两边的测试都要保留。

做法：
1. 在工作树 `.worktree/isla-stop-simplify-20261125`（分支 `perf/stop-simplify-20261125`）里 `git merge isarch`（本地分支 `isarch`，子模块仓库同一对象库），解决全部冲突。不要改 isarch，不要 push。
2. 解决原则：FR、FD 的优化行为与测试一律保留；SS 的停止/中断语义一律保留；两边的红绿测试都要在合并结果里通过。若两者语义确实不相容，停下写进报告，不要擅自删某一方。
3. 验收：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64` 一项）；FD/FR/SS 各自的定向测试；Sail I1–I6；MRET。再用 scheduler 在本机 -T 64 复验 SS 的 900 秒 LOAD（限时 900、外限 1000），应仍在限时后 60 秒内发布 partial manifest。
4. 合并提交中文说明，写清冲突怎么取舍。不改 STATUS.md，输出放 /data1，不要留脱离会话的进程。
5. 报告更新到 `result-stop-simplify.md` 末尾，先结论后例子。
