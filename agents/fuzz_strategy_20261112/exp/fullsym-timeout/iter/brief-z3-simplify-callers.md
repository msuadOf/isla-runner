# 简报：谁在调用 Z3_simplify 与 Z3_substitute（利用已有采样数据）

背景：`result-load-read-length-profile.md` 的四个采样窗（2300–3300 秒，19,606 条有效调用栈）显示：叶帧 78%–84% 在 libz3；`Z3_simplify` 在 41%–77% 的栈上，`Z3_substitute` 在 15%–50% 的栈上（后两窗各约一半）；原生 `Z3_solver_check*` 为 0；有限域命名空间的栈占 14%–47%，但“有限域投影／切片”只占 0.1%–4%。也就是说时间在 Z3 的化简和代入上，不在求解，也不在已知的有限域投影函数里。报告里没有说是谁在调用它们。

目标：用**已有采样数据**（不用重跑 LOAD；数据位置见该报告的 `[perf]`、`[windows]` 链接，目录 `.worktree/isla-load2h-20261124/artifacts/load-profile/`，必要时在 `output/` 或远端取回的目录里找 `perf-*-stacks.txt`、`perf-summary.json`）回答：
1. 把每条含 `Z3_simplify` 或 `Z3_substitute` 的栈，向上找到**最近的 Isla Rust 帧**（排除 `libz3`、`Z3_*`、`std`/`core` 与 smt 包装薄层，保留 `isla_lib::smt::...` 里有语义的函数，如 `translate_exp`、`simplify`、`Solver::*`、有限域、`resolve_*`、`rewrite` 等），按窗口统计各调用方的样本占比，列前 15 名。
2. 每个前 5 的调用方：给出源码位置（文件:行号）、它为什么调用 Z3 的化简或代入、被谁调用（上一层语义帧）。判断它是否在“对同一个大表达式反复化简／代入”（重复工作）还是“表达式本身很大、一次就慢”。证据不足就写明缺什么。
3. 读 `isla-lib/src/smt.rs`、`smt/` 下 `Z3_simplify`、`Z3_substitute` 的所有调用点，列表：位置、触发条件、有无缓存。
4. 给出 2–3 个最可能的优化方向（例如缓存化简结果、避免重复代入、让代入在 Isla 侧完成），每个写出预期影响的栈占比；不要编造数字，只用上面统计出的占比。

规则：中文；调查为主，不改源码，不跑 cargo/isarch，不提交 scheduler；不编辑 STATUS.md；不 git 提交；输出放 /data1。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-z3-simplify-callers.md`，先结论后例子。
