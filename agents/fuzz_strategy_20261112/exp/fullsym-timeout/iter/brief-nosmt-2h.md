# 无 SMT 模式 2 小时长测：LOAD 与 STORE 各一路，看能不能跑完（用户 2026-11-18 要求）

## 目标（围绕它）
前态全符号下 LOAD/STORE 各 ≤2h 产出完整 DAG。无 SMT 实验（result.md「无 SMT 生成 DAG」）零真实 check、候选终态吞吐远高于基线，但当时 LOAD 在 115 秒因合并历史深复制 OOM；该问题已由共享合并历史修复（isarch@bd10b9de，LOAD 100 秒 RSS 末段斜率 11.2→0.04 GiB/min）。现在看无 SMT 模式**能不能在 2 小时内把探索跑完**（队列清空、写出路径缓存、summary 结束），以及此时的候选 DAG 规模、内存、耗时分布和未认证标记情况。**产物是 uncertified 候选，不是验收结果。**

## 受测对象
工作树 `.worktree/isla-no-smt-port-20261118`，分支 `merge/no-smt-20261118`：已提交 `ae0b582d`（无 SMT 开关移植到 isarch@caa1b084）并已合并 isarch@bd10b9de（共享合并历史），干净。**先在此树新构建 release**（独立 `CARGO_TARGET_DIR`；`RUST_MIN_STACK=67108864`，官方 Z3 库路径同前）；跑一遍限定回归（区域 120＋共享 4、去重/义务 18、no_smt 定向 10、CLI/摘要/path_cache），数目应不退化（7 项缺 `rv64d.ir` 既有失败保持）；默认配置小编码样本与 isarch 逐字节一致。再做实验。

## 实验（走 scheduler，各一次，不重跑）
节点：本机 `public-Super-Server`（物理 247 GiB；同时可能有 resident judge 分批恢复实验占内存，所以每路 scope 限 **80 GiB**，`MemorySwapMax=0`，不设 `MemoryOOMGroup`；写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`；RSS 轮询上限同为 80 GiB）。两路同时：
- LOAD 与 STORE 各一项：`solve-state --clause=LOAD|STORE --path-merging --tastic default -T 32 --path-cache-only --path-cache-write … --path-cache-format both`（沿用 `raw/whole-clause-20261117/*-task.json` 的 argv），完整 IR、`raw/merge-iterate-20261116/inputs/current.toml`；开关用 TOML（`[execution_limits.region_options]`：`no_smt=true`、`defer_exit_check=true`、`lazy_z3_scope=true`、`witness_eval=true`、`progress=true`、`probe_round_cost=true`、`probe_query_timings=true`），不加 `--smt-timeout`；诊断全开（`--memory-stats`、`--merge-diagnostics summary`）。
- **程序限时 7200 秒（逐路径 `--timeout` 设 7200s，使其不先截断），包装 `timeout --signal=TERM --kill-after=5s 7260s`，scheduler 外限 7500 秒**；提交前写明。
- **监控**：本回合内每 5–10 分钟读一次进度/RSS（scope 内存、`--memory-stats`、已保留终态数、队列/活动任务数、已结束根区域分布、`uncertified`/`assumed_safe_checks`/"无法继续"计数）；**RSS 到 70 GiB 先取消**（不撑到 OOM）；数据已能回答"能不能跑完/卡在哪"（例如队列已清空、或 RSS 单调逼近上限、或吞吐归零）就提前取消，不等满 2 小时。不要设 Cron/定时唤醒，在本回合内轮询（用 sleep/等待命令）。
- 若某路在 2 小时内**探索结束**（队列空，path cache/manifest 写出）：报告候选终态总数、正常/异常分布、DAG/缓存大小、`assumed_safe_checks` 与"无法继续"的原因分布（带 Sail 源码行号）；并做**离线抽样认证**：从已发布缓存用 `TraceReader` 恢复，随机抽 N=64 条终态，用普通求解配置（官方 Z3）逐条查询守卫是否可满足，报告 SAT/UNSAT/Unknown 与时间，估不可行比例（带误差）；这是离线工具，主流程仍不开 SMT。若工具不存在，先实现最小只读版本（放 `tools/` 或工作树 `output/`，不进 Isla 源码；说明）。
- 若未跑完：给出推进曲线（终态/分钟、RSS、队列长度随时间）、卡点与是否在收敛（外推到完成的时间，注明是粗外推）。

## 规则
- 不改源码/配置/模型，不提交 git，不 push；只新建/追加报告与原始数据（离线抽样工具除外，见上）。不用 workaround。
- 长任务走 scheduler，本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；共享 daemon 须带 `--continue-on-timeout --continue-on-error`，已退出则沿用 `scheduler/scripts/run_remote.py` 前台批次；不干预其它任务。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「无 SMT 两小时长测」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/nosmt-2h-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：RSS≥70 GiB、节点失联、数据已足以判断。术语：fuzzing 语境写 corpus / corpus entry。
