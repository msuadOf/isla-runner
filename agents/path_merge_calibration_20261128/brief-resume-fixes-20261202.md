# 简报：恢复暂停的修复任务（2026-12-02）

本简报同时用于两个任务，按任务名对号执行：

- `deep-expr-iterative64-r2`：astra high，总时长上限 4 小时，不得产生二级子代理。
- `screen4-panics63-r3`：sol high。

## 共同要求

- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。
- **为什么暂停过**：用户 12-01 要求先专注 SD/LOAD，两个任务因此被暂停，现在恢复。
- **开工第一步**：先看清工作树里已有的提交和未提交改动，然后 `git merge --no-ff isarch`，跟进到 `1fcdba53`。新主线已经合入两项相关改动：
  - `26383fd9`：把同一轮循环入口的组合守卫从线性 `Or` 链改为平衡析取，可能已经消除 VSHA2MS_VV 那类 527 层嵌套；
  - 寄存器读计数改为写时复制。

## deep-expr-iterative64-r2

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-stack-overflow-20261201`，分支 `fix/stack-overflow-20261201`。
- **原简报**：`agents/path_merge_calibration_20261128/brief-deep-expr-iterative64.md`，原要求照旧。

步骤：

1. 在新主线上，用 120 秒档复测 13 项栈溢出 clause，看还剩哪些。
2. 对仍溢出的，按原简报找全递归点，改为迭代实现。
   - 已经不溢出的，同样要把会被深层嵌套触发的递归遍历改成迭代，因为别的负载还会碰到。但优先处理实际触发的那些。

报告写到 `codex-out/result-deep-expr-iterative64.md`。

## screen4-panics63-r3

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen4-panics-20261201`，分支 `fix/screen4-panics-20261201`。
- **原简报**：`agents/path_merge_calibration_20261128/brief-screen4-panics63.md`，原要求照旧。

步骤：

1. 在新主线上复测这 8 项：MVVCOMPRESS、MASKTYPEI、VXTYPE、VIOTA_M、VFUNARY0、NITYPE、NVTYPE、NXTYPE。
2. 对仍出错的，逐项按原简报修复。

报告写到 `codex-out/result-screen4-panics63.md`。
