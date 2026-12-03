# 续跑向量写回（r3，astra high，2026-12-03）

你前两轮保留的 6 个提交已整理后合入 isarch（新头 `76efeff7`，合并提交 `76efeff7`）。120 秒档 14 项向量完整跑完 1→8 项。仍到限的 6 项：VAESDM、VAESDF、VAESEM、VGHSH_VV、MASKTYPEX、ZVKSHA2TYPE。screen6 里另有 `write_vreg_extra` 组 5 项到限：FVFTYPE、FWFTYPE、VFNUNARY0、VFUNARY1、VFWUNARY0。前两轮报告和证据（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-writeback93-20261203/codex-out/result-vec-writeback93.md`。独立正常出口试验 `d9dea53d` 在本地分支 `perf/vec-writeback93-independent-exit-20261203` 上：完成 10/14，但冻结访存变慢。

- **新工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-writeback93-r3-20261203`，分支 `perf/vec-writeback93-r3-20261203`，基于 isarch `76efeff7`。旧工作树只读。构建产物、临时文件、日志放新工作树内。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `vwb3-` 开头；每作业 32 GiB；节点优先 4090 和本机。
- **总时长上限**：5 小时。

## 要做的

1. **定位**：在新主线上对 6 项到限和 `write_vreg_extra` 组各取代表，量时间花在哪：到达帧整理、选择链深度、原生化简、候选投影、不可达证明。从 120 秒起步。
2. **改进**：挑占比最大的一项，找能把计数或耗时降一个数量级的通用改法。
   - 独立正常出口思路可以重新评估：能否保留它对完成性的收益，同时去掉冻结访存的变慢。
   - 不硬编码 Sail 函数名，不加开关、不加环境变量。
   - 控制量可以按值拆开，数据照常合并。
3. **验收**：
   - 先写红测再改实现；isla-lib 全库测试、全矩阵 0 FAIL。
   - 冻结 SD/LOAD 600 秒同机对照，看有没有明显回退。
   - 上述向量项在 120 秒档两版对照，报完成性、墙钟、CPU、RSS。

## 报告与提交

- 报告写到 `codex-out/result-vec-writeback93-r3.md`，中文，先写结论。
- 一个功能一个提交，`类型(英文模块): 中文描述`，正文写前后对比。不要把 `codex-out/` 提交进分支。
- 单步 30 分钟没进展就停下汇报；提交作业后在回合内等结果；结束前确认队列项全部终结。
