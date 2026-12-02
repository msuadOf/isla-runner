# 收尾：screen4-panics63（新会话，2026-12-02）

旧会话两次被平台的内容过滤误拦，无法续跑，所以开新会话接手。

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen4-panics-20261201`，分支 `fix/screen4-panics-20261201`。
- **原要求**：
  - `agents/path_merge_calibration_20261128/brief-screen4-panics63.md`；
  - `brief-resume-fixes-20261202.md` 中的 screen4-panics63 一节；
  - 公共规则 `brief-common-20261202.md`，必须遵守。

## 现状（上一会话已做完的）

- 已跟进主线；
- 库单测通过：1653 通过，28 忽略；
- 成对复测：MVVCOMPRESS、VIOTA_M 生成了完整缓存，MASKTYPEI 到时限后写出部分缓存；
- 矩阵复测已用同一批二进制重新排队（`codex-out/matrix-r2`）。

各项产物都在 `codex-out/` 下。

## 要做的

1. 先看 `git status`、`git log` 和 `codex-out/`，弄清已有的提交、未提交改动，以及 scheduler 上各项任务的状态。不要重复已完成的工作。
2. 等矩阵复测和成对复测在 scheduler 中出结果，查看 8 项：MVVCOMPRESS、MASKTYPEI、VXTYPE、VIOTA_M、VFUNARY0、NITYPE、NVTYPE、NXTYPE。确认它们在新主线上是否还有 panic 或错误；还有错的，按原简报修复。
3. 新构建一律放 `/var/tmp/codex-scratch/isla-screen4-panics-20261201/target`。
4. 整理提交，报告写到 `codex-out/result-screen4-panics63.md`：中文，先写结论，再逐项给出状态与证据。
