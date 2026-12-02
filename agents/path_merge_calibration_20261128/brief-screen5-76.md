# 简报：全量重筛 screen5（sol high，只做筛查，不改源码，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-screen5-20261202`，分支 `check/screen5-20261202`，基于 isarch `1fcdba53`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 要做的

1. 在 `1fcdba53` 上构建一次 release isarch。
2. 沿用 [clause-screen4](result-clause-screen4.md) 的脚本、冻结 IR 和配置（`output/clause-screen4-20261201/scripts/`），对全部 345 项跑 120 秒短档。并行度和节点交给 scheduler。
3. 与 screen4 逐项对照，按以下几类列出变化：
   - 完成 → 到限；
   - 到限 → 完成；
   - 出错 → 其他；
   - 新增出错。

   新增出错和回退的，给出首个差异站点和复现命令。
4. 不修复任何问题，只交付清单。此外，另有 deep-expr、screen4-panics、screen4-regress 三个修复任务在跑，它们的结果出来后由 Claude 安排复测。
5. 报告写到 `codex-out/result-screen5-76.md`。逐项结果表放在 `codex-out/`，格式与 screen4 相同。
