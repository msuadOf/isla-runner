# 续跑后续分段增长（r4，astra high，2026-12-03）

你上一轮的两项优化已合入 isarch（新头 `76efeff7`，合并提交 `48c41282`）。目标仍未达到：冻结 SD 的写根中，每个后续段的写侧 PMP 单次耗时不超过首段的 1.5 倍。上一轮测到最慢窗是首段的 2.21 倍，超额在状态汇合、写时复制和解释执行。报告（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-seg-growth-r3-20261203/codex-out/result-seg-growth-r3.md`，探针和分账脚本在同目录。

- **新工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-seg-growth-r4-20261203`，分支 `perf/seg-growth-r4-20261203`，基于 isarch `76efeff7`。
  - 旧工作树只读，不要在旧分支上继续。
  - 构建产物、临时文件、日志放新工作树内（`CARGO_TARGET_DIR`、`TMPDIR`）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `seg4-` 开头；每作业 32 GiB；节点优先 4090 和本机。
- **总时长上限**：5 小时。

## 要做的

1. **先补回归场景**（独立提交）：从 tag `archive/migration-20261203/seg-scope20-base-probe-20261129` 取出：
   - `test/path-merge/scenarios/L18-round-private-table.sail`、`.off.shape`；
   - `test/path-merge/run_scenarios.py` 里与它配套的改动。
   
   同一 tag 里的 `proof_observations.rs` 等计时探针不要带。在当前主线上补齐 on／long 模式的期望形状，跑通全矩阵后提交。场景名按功能命名，不带计划编号。
2. **重新量分账**：在新主线上重新量逐窗分账。片间并行已合入，各段时间可能变了。从 120 秒起步，按需放宽。
3. **攻最大的超额项**：状态汇合、写时复制、解释执行三者中挑占比最大的，找能把它的计数或耗时降一个数量级的通用改法。不加开关、不加环境变量、不硬编码模型函数名。
4. **验收**：
   - 先写红测再改实现；isla-lib 全库测试、`make test-path-merge` 全矩阵 0 FAIL。
   - 冻结 SD 后续段与首段之比，做不到 1.5 就给出剩余分账。
   - 冻结 SD/LOAD 600 秒同机对照，看有没有明显回退（计时误差约 100% 量级）。

## 报告与提交

- 报告写到 `codex-out/result-seg-growth-r4.md`，中文，先写结论。
- 一个功能一个提交，`类型(英文模块): 中文描述`，正文写前后对比。不要把 `codex-out/` 提交进分支。
- 单步 30 分钟没进展就停下汇报；提交作业后在回合内等结果；结束前确认队列项全部终结。
