# T2 小实验：共同规则（所有实验必读）

背景：T2 在讨论 isla-runner 的 fuzz 策略。carbon 与 astra 各发散了一批点子（`ideas/out-carbon-ideas.md`、`ideas/out-astra-ideas.md`），我们挑出 4 个小实验，用实测数据回答“哪些点子值得做”。你是只负责执行和报告的实验者，**不要自行改方案**；遇到方案跑不通，如实报告原因和你做的最小调整，不要硬凑结果。表达遵循 `GPT_SAY.md`：先结论，再数字，再例子；中文。

## 硬性规则

1. **可写范围**：只写你当前工作目录（`agents/fuzz_strategy_20261112/exp/xN/`）。原仓库其他位置一律只读：不改 `isla/`、`sail-riscv/`、`scheduler/`、`difftest-xiangshan/` 的任何文件，不碰 `.worktree/` 下任何目录（T1 批量正在后台运行，其运行目录、进度文件、节点缓存都不能碰）。需要改脚本就**复制**到你的目录再改。
   **例外（只读许可，2026-11-12 补）**：历史 fuzz 实验的备份快照 `/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/` 可以只读使用，里面有 step4/5/7/8 的 `output/`（corpus、mutant、`mutations.jsonl`、三方回放结果、`acceptance.json`）和 `tools/fuzz/`（`paging_worker.py`、`step8_evaluate.py`、`run_campaign.py`、`value_features.py` 等脚本）。它是备份，不是 T1 的运行目录。需要时复制小文件到你的目录再处理，不要整份复制（`output/fuzz-step8` 约 6.3 GB，用多少拷多少）。
2. **不 git 写操作**（不 add/commit/checkout/stash/worktree）。**不 cargo build、不重编 isla 或 emu**；只使用已编译好的二进制（`difftest-xiangshan/xiangshan/build/emu`、已有 `isarch` 二进制，路径自己在仓库里核对，只读使用）。
3. **资源**：本机正被 T1 占用约 45/128 核。你的 emu 并发 ≤ 4；任何求解类命令线程 ≤ 8；输出和日志只放你的目录（在 `/data1`，不要写 `/home`）。
4. **停止条件**：同一步 30 分钟无进展，或总用时超过 90 分钟，立刻停下写报告，说明卡在哪。
5. **如实报告**：每个数字写清楚来自哪条命令、哪份输出文件。没测的写“未测”，失败的写失败和原因，不把“实现完成”写成“验证通过”。不要为了让数字好看改口径。
6. **报告**：在你的目录写 `result.md`，结构固定：①一句话结论；②做了什么（命令、改动的脚本清单）；③数据表（含样本数、耗时、一致率等）；④例子（1–3 个具体样本：输入、预期、实际）；⑤失败/未测/风险；⑥对相关点子的判断（有用/没用/证据不足，以及为什么）。原始输出放 `raw/`。
7. **版本记录**：记下实际使用的 emu 路径与源码提交（应为 a13efc87）、NEMU 版本、输入样本来源文件，写进 `result.md`。输入样本的有效性用现有判定链（judge / 回放链）重新确认，不用哈希当门槛。

## 术语

变异所用的父样本集合叫 corpus，其中每个条目叫 corpus entry；变异产物叫 mutant。不写“种子”“语料库”。
