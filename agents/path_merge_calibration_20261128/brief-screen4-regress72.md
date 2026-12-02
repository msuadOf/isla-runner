# 简报：screen4 中由完成退回到限的 6 项 clause（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen4-regress-20261202`，分支 `perf/screen4-regress-20261202`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 背景

[clause-screen4](result-clause-screen4.md) 在 isarch `e91f33ee` 上筛查时，有 6 项从 screen3 的"完成"退回为"到限"：MASKTYPEV、MVVTYPE、VCLMUL_VX、VMVRTYPE、VSM3C_VI、VSM3ME_VV。screen4 报告已给出每项的首个差异站点。

复现脚本是 `output/clause-screen4-20261201/scripts/repro.py <clause> 120`，脚本在主仓库，可读；输出改写到 `codex-out/`。

## 要做的

1. 在最新主线 `1fcdba53` 上，用 120 秒档复测这 6 项，确认哪些仍是回退。今天合入的栈深修复和写时复制，可能已经改变了结果。
2. 仍回退的，逐项定位根因：
   - 用二分或首个差异站点，找出是哪次合入、哪段代码造成的；
   - 区分两种情况：合并了更多内容导致后续变慢，还是某处退化。
3. 修复后要做到：
   - 这 6 项恢复为完成，或者在同一工作量下不慢于 screen3；
   - 不回退任何合并能力，不加开关。
4. 按公共规则跑回归，报告写到 `codex-out/result-screen4-regress72.md`。
