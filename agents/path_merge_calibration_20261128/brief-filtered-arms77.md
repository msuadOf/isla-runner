# 简报：manifest 漏记被过滤的模型异常臂（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-filtered-arms-20261202`，分支 `fix/filtered-arms-manifest-20261202`，基于 isarch `1fcdba53`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 问题

这是 DAG 审计（Opus）的发现。四次 SD／LOAD 正式运行的日志里都有 `filtered_model_exception_arms=225`，但 manifest 和 summary 写的是 `filtered-model-exception-paths=0`、`completeness=complete`。

原因在于开启 path merge 后，`filter_model_exceptions` 是在合并区域内按"臂"过滤的，没有计进按"路径"统计的计数。结果只看 manifest，会误以为前态全部被覆盖；实际上有一片前态（satp.MODE 为保留值且不在 M 态，会走到 `vmem.sail:214` 的 `internal_error`）被过滤掉了。

审计报告在 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-dag-audit-opus-20261202/audit-out/result-dag-audit-opus.md`。

## 要做的

1. 找到臂级过滤的计数位置（日志里的 `filtered_model_exception_arms`），以及 manifest/summary 的汇总位置，给出文件:行号。
2. 把臂级过滤如实写进 manifest 和 summary：
   - 新增或修正字段，记录被过滤的臂数，以及过滤位置分布（`filtered-model-exception-sites`）；
   - 只要发生过任何过滤，`completeness` 就不能再写成无条件的 `complete`。具体做法是在 manifest 中说明"覆盖的前态已排除被过滤的条件"，或者写入被过滤臂守卫的析取（如果拿得到），让后续能够核对。

   选哪种做法，按现有代码结构定，并在报告里说明理由。不加开关；字段格式变化时，旧读取方遇到旧字段直接报错，不保留兼容。
3. 写 Rust 测试：开启合并时在一臂中触发被过滤的模型异常，断言 manifest 计数不为 0。要先红后绿。
4. 用冻结 SD 跑 120 秒，确认新字段会出现。跑全矩阵和库单测。
5. 报告写到 `codex-out/result-filtered-arms77.md`。
