# 简报：审查循环出口三类回归的方案与草稿（astra high，只读，总时长上限 1 小时，不得产生二级子代理，2026-12-02）

只读审查：不改任何文件，不跑 cargo，不跑 isarch。

## 审查对象

方案和三个 Sail 草稿，都在 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/loop-exit-tests/` 下：`plan.md` 和三个 `.sail`。

对照的源码是 isla 主线，路径为 `/data1/baiyifan/workplace/isla-runner/isla`（isarch `dbd933e4`）。重点看以下几处：

- `isla-lib/src/executor/region_merge.rs:2630-2670`（`fold_loop_exit`）；
- `region_merge.rs:3330-3350`（`LoopExitPrefix`）；
- `isla-lib/src/executor/speculation.rs` 中 `StateEffectReason` 的定义；
- 运行器约定 `test/path-merge/README.md`。

## 要回答的问题

1. **能不能触发**：每个草稿在开启合并、`ordered_events=true` 时，能否真的走到目标子原因？如果会被更早的拒绝原因截走，例如 `NoJoin`、`RetryOperand`、`HasBackEdge`，或者根本不会形成循环出口折叠，请指出，并给出能触发目标原因的最小修改。
2. **期望对不对**：草稿注释里的期望结果、写入序列和探针分组，是否与 Sail 语义一致？`loop-early-exit-ordered` 的关闭合并分组是 `[[1],[3],[5],[7]]`、`[[2],[6]]`、`[[4]]`、`[[0]]`，请核对。
3. **顺序比较是否恰当**：严格顺序比较的是否都是语义上必要的顺序？是否把语义无关的顺序也写进了期望？
4. **有无遗漏**：这三类原因还有没有方案未覆盖、但值得写成回归的触发形态？例如 `LoopExitShape` 在无序模式下的触发路径。
5. **方案的处置规则**：当前达不到理想合并时用 `capability_xfails` 登记精确分组，这条规则是否合理？

## 输出

报告写到 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-loop-exit-tests-20261202/codex-out/review-loop-exit70.md`（只允许写这个文件），中文。逐条写问题、依据（文件:行号）和修改建议，先写结论。
