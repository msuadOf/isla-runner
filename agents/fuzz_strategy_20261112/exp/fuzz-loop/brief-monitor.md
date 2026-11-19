# 接续：盯 fuzz loop 实验运行并取回数据（gpt-5.6-terra）

前一个 Codex（gpt-6.2-sol，会话 01a1efed-8e52-7fb3-98e3-e1372064ecd5，日志 `codex.log`/`codex-2..4.log`）被内容过滤误报反复打断，由你接续**监控实验运行**（不接手实现类工作；主要改代码、写测试、找证据仍是 gpt-6.2-sol）。先读 `brief.md`、`plan.md`、`status.md`、`raw/scheduler/budget-plan.json`、`codex-4.log` 末尾。中文，先结论后细节，白话。

## 现状
16 份单臂任务（LOAD/STORE × 种子 314159/42 × B0/B1/B2/T，程序限时 600 秒、外限 660 秒、T32，nodes 只有 public-4090server 与 preston）已入 scheduler 队列，正在陆续运行；B0 首对已退出并取回（STORE 136 个 mutant；LOAD 十分钟只够观察 56/64 个初始 corpus entry，没进变异）。总时限窗口 2026-11-19 08:10–11:10(CST)。

## 你要做的
1. 每个任务退出后取回数据（`scheduler/scripts/manage_data.py fetch --destination <新目录>`，目标必须不存在；已有 `raw/scheduler/fetch_finished.py` 可参考，别重复取已取回的）。**不要重新提交已经在队列里的任务，也不要放本机**，节点只能 4090/preston。
2. 发现问题（任务异常退出、初始阶段占掉整个 10 分钟却没进变异、观察器/统计口径错误等）：能小改代码就小改（在 `.worktree/fuzz-exp-loop-20261119` 或 `.worktree/fuzz-loop-observer-20261119`，不提交），大改只写进 `status.md` 的"待办/建议"，不要自己重写。
3. 初始阶段（硬件重放 64 个 corpus entry）在 LOAD 上就占满 10 分钟：这是实验设计问题，请在 status.md 写清数据和建议（比如把程序限时放宽到 20 分钟、或缩小初始 corpus、或初始阶段与变异并行），但不要自行改变已在队列里的任务，也不要增加队列；由 Claude 决定后续阶梯。
4. 全部 16 项取回后：用 `analysis.py`（已有）出初步统计（各臂留出信号曲线、corpus 增长、平台差异单列、新分歧），写入 `status.md`，然后结束回合并汇报；不要写 `result.md` 的结论部分（由 gpt-6.2-sol 或 Claude 做证据判断）。
5. 回合内用 `sched_probes.py` 或 scheduler 状态轮询，不留脱离进程（`nohup`/`setsid`/`&`/自写等待脚本）；每次轮询间隔 5 分钟左右；不为"核对"算哈希。

## 汇报
先结论：几项已完成、有没有异常、已取回数据的位置，再给表格。
