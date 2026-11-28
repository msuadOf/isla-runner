# 简报：S1 与合并条件选边并入 isarch 前的合并准备（sol，2026-11-28）

## 目标

把 `perf/merge-cond-specialize-20261128`（含 S1 全部提交与 `528aab60`、`6bcca963`）与 isarch 最新（`9b21fb84`，含 H5／E5 修复 `df4dcb99`、`6a96fd7f` 与符号位宽切片）合在一起，确认可以合入。判据只看语义与完成性：**不得用成功根、路径、终态、叶的数量作判据**（合并越强这些数越少，属正常）。

## 步骤

1. 工作树 `.worktree/isla-s1-effect-defer-20261128`：从 `perf/merge-cond-specialize-20261128` 新开分支 `perf/s1-merge-isarch-20261128`，`git merge isarch`（预检无文本冲突）。只在出现编译错误或测试失败时做最小修正，修正单独提交并写明原因。未跟踪的 `artifacts/` 保留。
2. 验收：
   - `cargo fmt --check`；`cargo test -p isla-lib`（已知 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 基点即失败，可跳过并注明）；`cargo build --release` 能出 isarch。
   - 从上层运行 `make -C isla test-path-merge`（全矩阵，两种位宽）。与 isarch `9b21fb84` 的基点逐格对照：期望 C15 转 PASS、H5 长跑四格 PASS（随 isarch 的 H5 修复），其余与基点一致。基点矩阵若需要重跑，在独立临时工作树里跑 isarch。
   - `make solve-MRET` 冒烟。
3. 不跑 STORE／LOAD 长跑（之后由 Claude 安排）。

## 不许做

- 不改 isarch（合入由 Claude 做）、STATUS.md、子模块指针，不 push。可在私有分支提交，中文说明。
- 不改合并行为；不加开关、环境变量或探索限制。
- 长任务交 scheduler；不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。

## 汇报

`agents/path_merge_calibration_20261128/result-s1-merge-prep.md`：先结论（能否合入），再列合并提交号、修正提交（如有）、测试结果、矩阵逐格对照差异表。
