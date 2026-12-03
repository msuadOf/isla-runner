# AMO 长查询第五轮 amo-queries106（astra high，2026-12-03）

工作树 `.worktree/isla-amo-queries106-20261203`，分支 `perf/amo-queries106-20261203`，基于 isarch `5a8dc9db`（已含 AMO R4 `33912e1a`、向量写回 R3、path-merge 测试重构）。

上一轮（R4）的报告：`.worktree/isla-amo-queries86-20261202/codex-out/result-amo-queries86.md` 第 379 行起。脚本、冻结输入和对照方法都在该工作树 `codex-out/amo86/` 下，可以只读复用。R4 结论：AMO 1,800 秒正常终态 19→66，仍有 **158 条未完成**；R4 之后的热点已从前缀组认证移到 `prefix_obligations`（第 85、95、81 行）、第 222 行 `arm_close_or_general`、第 231 行 `branch_feasibility`。

公共规则同前（`agents/path_merge_calibration_20261128/brief-common-20261202.md`）：构建目录、TMPDIR、日志都放本工作树内的 `target/`、`.tmp/`、`codex-out/`；共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `amo106-` 开头；每个作业 32 GiB；探针一律 `-T 32`，对照两边同一 `-T`；节点优先 4090，不指定 preston。

## 要做的

1. **先分账：158 条未完成卡在哪**（本轮最先交付，先写进报告再动代码）。
   - 在 `5a8dc9db` 上跑 AMO 1,800 秒，到时收尾。对每条未完成路径记录：卡住时所在的 Sail 位置（文件:行）、正在等的查询用途（`prefix_obligations`、`arm_close_or_general`、`branch_feasibility`、`prefix_group_certification` 等）、该查询已耗时、结果（还在跑／Unknown）。
   - 按“位置 × 用途”聚合成表：条数、累计线程秒、最长秒。说清前三类占未完成的多少。
   - 对前三类各抽 1–2 个最慢查询导出原式，离线重放，判断是 Sat 还是 Unsat、慢在哪（公式规模、量词／数组、重复字段组、除数等）。
2. **按分账结果攻最大的一类**，目标是让该类的累计耗时降一个数量级。
   - 先复用已有机制：有限域前缀索引、字段试值见证（`witness_shadow.rs`）、断言水位、前缀组反证、投影判定复用。说明现有机制为什么没覆盖这一类，再决定新增什么。
   - 方案通用，不硬编码 Sail 位置，不加开关，不加探索限制。
   - 如果分账显示主要瓶颈不是查询而是别的（内存、调度、路径数爆炸），如实报告并停在分账，不要硬改。
3. **验收**：
   - 先写红测再改实现；isla-lib 全库测试、`make -C isla test-path-merge` 全矩阵 0 FAIL（新 `.shape.kdl` 完全等价判定）。
   - 冻结 SD/LOAD 600 秒同机对照，看有没有明显、可重复的回退（计时噪声约 100% 量级，小差异照实记录即可）。
   - AMO 1,800 秒两版对照：isarch `5a8dc9db` 与新候选。报正常终态、未完成、执行错误、CPU、RSS、Z3 峰值和各热点。

## 停止条件与报告

- 总时长上限 5 小时；单步 30 分钟没有进展就停下汇报；提交作业后在回合内等结果。
- 在分支上按功能提交（`perf(smt): 中文描述` 之类），不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push。
- 报告写到 `codex-out/result-amo-queries106.md`，先写结论（分账表 + 改了什么 + 对照数字），再写细节。不要把 `codex-out/` 提交进分支。
