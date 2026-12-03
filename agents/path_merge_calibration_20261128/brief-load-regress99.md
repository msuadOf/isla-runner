# 简报：定位合入后完整 LOAD 变慢与 AMO 完成数下降（sol high，2026-12-03）

## 现象

复测报告（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-merge-20261203/codex-out/result-recheck-merge95.md`，证据在同目录 `rc95/`。

- **完整 LOAD**（冻结输入，`-T 32`，`public-Super-Server`）：
  - DAG 写出 1,130 秒（12-02 基线，构建 `9749c271`）→ 2,027 秒（`d49710d6`）。
  - 四个读切片到齐 434→577 秒；整组交付 1,112→2,002 秒。多出的约 900 秒主要在访存出口整组交付之前。
  - 本轮 CPU 2,241 秒，和墙钟接近，这段几乎是单线程推进。
- **完整 SD**（4090）：反而快了 33.5%。
- **AMO 1,800 秒**：正常终态 5，R3 候选为 51。两次运行节点不同（本轮 4090、R3 在本机），CPU 28,766 秒对 42,635 秒。

之前各项合入前只做了冻结 SD/LOAD **600 秒**的对照，没有覆盖出口整组交付这一段，所以这里可能有真实的回退。可疑的合入：
- 大型前缀组的范围反证：每个大型前缀组在完整认证前先做一次弱式检查，预算 300 毫秒；
- 循环分片并行：出口收包与导入；
- 其他三项。

## 工作树与规则

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-load-regress99-20261203`，分支 `check/load-regress99-20261203`，基于 isarch `76efeff7`（已建好）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。
  - 构建产物、临时文件、日志放本工作树内。
  - 作业交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `lr99-` 开头）；每作业 32 GiB。
- **同时同机对照**：对照组必须在同一节点上同时启动，`-T 32`，冻结输入为 `output/frozen-v3-atomic-20261202/`。完整运行的参数沿用复测的 `rc95/run-formal.py` 和 `rc95/{sd,load}/evidence/run.json`。

## 要做的

1. **先看日志定位阶段**：对比基线和本轮 LOAD 的进展日志，说清多出的 900 秒花在哪一段、哪类操作上：
   - 基线：`/data1/baiyifan/workplace/isla-runner/output/sdload-2h81-20261202/load/`；
   - 本轮：`rc95/load/evidence/`。
   
   具体看原生查询次数和耗时、前缀组认证、范围反证调用次数和累计耗时、出口义务、分片导入。日志不够细时，用 `--merge-diagnostics detail` 已有的输出；仍不够，再加只计数的探针（独立构建，不提交）。
2. **按合入逐项二分**。isarch 第一父链上的累积版本依次是：
   - `dff5b8c7`（合入前）；
   - `48c41282`（加后续分段共享）；
   - `14b6fa71`（加遍历工作栈）；
   - `fcd80631`（加循环分片并行）；
   - `dc7a41b6`（加前缀组反证）；
   - `76efeff7`（加向量写回）。
   
   用这些版本在同一节点同时跑完整 LOAD，从最可疑的 `fcd80631` 和 `dc7a41b6` 两侧开始，找出变慢从哪一步出现。可以用 `git worktree add` 在 `.worktree/` 下建只读构建目录，不要复制源码。
3. **AMO**：在同一节点上同时跑 `dc7a41b6` 前后两个版本，各 1,800 秒，看正常终态差异是节点造成的，还是合入叠加造成的。参数沿用 R3：`.worktree/isla-amo-queries86-20261202/codex-out/amo86/r3/amo-comparison.json`。
4. **修复**：找到原因后，如果能在通用前提下修复（例如范围反证只在真正的大型组上调用，或缓存弱式检查结果），在本分支先写红测、再修，验收：
   - isla-lib 全库测试、`cargo test -p isla --release`（`seq_constrained_diamond` 那项允许失败）、全矩阵 0 FAIL；
   - 完整 LOAD、SD 与 isarch 同机同时对照。
   
   修不了的写清原因和候选方案，不要擅自回退已合入的功能。

## 报告

- 写到 `codex-out/result-load-regress99.md`，中文，先写结论：哪一项、哪一段、多少秒、修了没有。
- 一个功能一个提交，`类型(英文模块): 中文描述`，正文写前后对比；不要把 `codex-out/` 提交进分支。
- 总时长上限 5 小时；单步 30 分钟没有进展就停下汇报；提交作业后在回合内等结果；结束前确认队列项全部终结。
