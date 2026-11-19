# STORE 整条 clause 直接跑 2 小时（内存上限放到 64 GiB）

## 目标与原因
前态全符号下 STORE ≤2h、无 error/panic/未完成路径、产出完整 DAG。上一轮（result.md「整条 clause 运行」）STORE 在 226 秒触 32 GiB scope OOM，RSS 约 13 GiB/2 分钟线性增长；用户要求把内存上限放到 64 GiB 再试，看内存增长是否会收敛、PMA 范围查询之后还能走多远。这是"复杂的一条直接跑 2 小时并开全部调试数据"的延续。

## 节点变更（2026-11-17 晚，Claude 依据上一次预检）
上一次尝试停在预检：4090 物理内存仅 62.46 GiB，放不下 64 GiB 单任务上限（见 result.md「STORE 64GiB 整条运行」）。本次改派**本机**（scheduler 的本机节点，物理内存约 247 GiB、可用约 200 GiB；节点名按 scheduler 配置 `scheduler/config/` 里本机条目写，用 `nodes:[...]` 钉住），其余不变。先预检本机物理内存与 CPU 核数（T32 需要 ≥32 核空闲；有别的 Codex 任务在本机编译/跑测试，核数不够就停下报告，不降 T），再提交。不指定 preston。

## 做法
- 沿用上一轮 STORE 的任务：`raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-task.json`（冻结程序 `raw/lazy-z3-scope-20261117/inputs/isarch-lazy-scope`、完整 IR、`raw/merge-iterate-20261116/inputs/current.toml`、T32、本机（原为 4090，见上）、defer/见证快路/lazy scope、全部诊断与 `--memory-stats`、`--path-cache-write`，不加 --smt-timeout）。**只改一处：单任务内存上限 64 GiB**。设置方式沿用此前 64 GiB 复验的任务写法（见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/raw/mem-run/`），不改 scheduler 通用默认；先确认所选节点物理内存足够再提交，不够就停下报告。
- 程序限时 7200 秒，外限 7500 秒；包装 `timeout --signal=TERM --kill-after=5s 7200s`。数据够判断就提前取消（例如已能回答"内存是否收敛、最远走到哪、下一个瓶颈是什么"），不等满。
- 实验只在一台机器跑一次；走 scheduler，不指定 preston；PMA 查询重放任务（brief-pma-query-replay.md）在 4090 上，互不抢占。

## 每个观察窗口回答
1. RSS 曲线（是否收敛、斜率）、是否再触 64 GiB；`--memory-stats` 逻辑分账里增长最快的类别。
2. 最远推进：PMP 64 轮提交次数、PMA `range_subset` 之后各位置的查询耗时分布、是否出现完整结束的根尝试、正常终态/SailException 终态数、是否出现完整 DAG。
3. 耗时分账与预算失败/必需查询被拒位置（Sail 源码行号），与上一轮对比。
4. 结论：能否在 2 小时内收敛到完整 DAG；若不能，卡点与占比。

## 规则
- 只读运行：不改源码、配置、模型，不提交 git，不 push；只新建/追加报告和原始数据。
- 长任务走 scheduler，在本回合内轮询到结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；共享 daemon 须带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限。
- 报告追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「STORE 64GiB 整条运行」（写前重读、局部编辑），原始数据放 raw/store-64g-20261117/；中文，先结论后证据，写清未验证项。
- 停止判据：节点失联、物理内存不足、单步 30 分钟无进展。
- 术语：fuzzing 语境写 corpus / corpus entry。
