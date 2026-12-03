# Load／Store DAG 路径数核对

**状态（2026-12-03）：核对完成，数量级未对上，后续处理未开展。** 结论、数据与复现见[报告](report.md)。

根因：`compact_loop_suffix` 丢弃已完成轮次的守卫记录。

待办：

1. **本会话已停止**（12-03 用户要求：主线修复由其他会话负责）。Codex `reccompact104`（[简报](brief-reccompact104.md)）的私有提交 `fbd1b54f`（分支 `fix/reccompact104-20261203`，未合入，完整 SD／LOAD 对照未完成，600 秒窗口峰值内存高于基线，报告在其工作树 `codex-out/result-reccompact104.md`）可供接手参考。待办内容：修计数用守卫记录丢失（回归：M 态对齐 Load、PMP 放开 2 项应得 1,361，现为 661；样本判定未发现 DAG 丢路径）。
2. 缓存读回支持 `count`，不支持的组合报错。
3. 大规模场景改用乘加或估计方式计数。
4. **实施中**（Codex `shapepaths105`，[简报](brief-shapepaths105.md)，工作树 `.worktree/isla-shapepaths105-20261203`，从重构分支 `f001a84c` 开出）：`.shape.kdl` [总路径数回归](shape-total-paths.md)。合入顺序：重构 → 记录修复 → 本项。
