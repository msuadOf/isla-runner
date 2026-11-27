# 简报：把 PM 分支并入最新 isarch 并解决冲突

PM（Path Merge 补完）两轮复审修复后已定稿（`perf/merge-complete-20261125`，最终提交 `0fd5e0fc`，见 [result-merge-complete.md](result-merge-complete.md)），但分支基点是 `isarch@0cf0ad42`。此后主线又合入了 FD（有限域调用）、UW（枚举解包复用标签守卫）、SS（整场停止打断化简，并入了 FR）。我在主线试合入时出现 7 个文件冲突：

- `isla-lib/src/config.rs`
- `isla-lib/src/executor.rs`
- `isla-lib/src/executor/region_engine.rs`
- `isla-lib/src/executor/region_merge.rs`
- `isla-lib/src/executor/stats/region_progress.rs`
- `isla-lib/src/executor/task.rs`
- `isla-lib/src/smt/dedup/tests.rs`

做法：
1. 在工作树 `.worktree/isla-merge-complete-20261125`（分支 `perf/merge-complete-20261125`）里 `git merge isarch`，解决全部冲突。不改 `isarch`，不 push。
2. 取舍原则：PM 的语义（去掉预算类限制、内外层失败互不传播、叶数最小性、两轮复审修复的全部回调/守卫/限额处理）一律保留；UW 的标签守卫复用、SS 的整场停止/中断语义（含 `program_control`、停止时跳过明细）、FD、FR、OV 的优化与测试一律保留。两边的红绿测试都要在合并结果里通过。若语义确实不相容，停下写进报告，不要擅自删某一方。
3. 验收：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64` 一项）；Sail 场景全集；I1–I8；MRET；复审里的 9 个 IR × 3 策略（关合并、递归、平铺）仍全部一致；UW 的标签复用测试、SS 的停止测试仍通过。
4. 再用 scheduler 在本机 -T 64、600 秒各跑一次 STORE 与 LOAD（冻结 IR 与配置沿用 `.worktree/isla-merge-complete-20261125` 里上一轮对照的产物），报告成功根数，与 isarch（`0a689887` 对应的 isla 提交）同窗基线并列。成功根不应系统性变少。
5. 合并提交用中文写清冲突怎么取舍。不改 STATUS.md，输出放 /data1，不要留脱离会话的进程，磁盘卡住的命令直接重试。
6. 报告更新到 result-merge-complete.md 末尾，先结论后例子。
