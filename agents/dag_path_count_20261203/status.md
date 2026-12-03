# Load／Store DAG 路径数核对

**状态（2026-12-03）：核对完成，数量级未对上，后续处理未开展。** 结论、数据与复现见[报告](report.md)。

根因：`compact_loop_suffix` 丢弃已完成轮次的守卫记录。

待办：

1. **实施中**（Codex `reccompact104`，[简报](brief-reccompact104.md)）：修计数用守卫记录丢失（回归：M 态对齐 Load、PMP 放开 2 项应得 1,361，现为 661；样本判定未发现 DAG 丢路径）。
2. 缓存读回支持 `count`，不支持的组合报错。
3. 大规模场景改用乘加或估计方式计数。
4. `.shape.kdl` 增加[总路径数回归](shape-total-paths.md)：等 `pm-tests102` 交付。
