# 简报：其余 clause 的短档筛查——提前找出与访存循环无关的问题（sol high，只读运行，2026-11-29）

## 目的

T1 最终要推进 LOAD、STORE 之外的 345 个 clause。现在主题 A 还在修访存循环，但其他 clause 上可能有与它无关的问题：error、panic、栈溢出、无界循环、不支持的原语、配置缺口等。先在当前 isarch `d995a40c` 上做一次**短档筛查**，把这些问题提前找出来、归类，便于并行修。

## 做法

1. 找出 clause 清单与已有的整 clause 运行入口：参考 `.claude/skills/remote-run/`（scheduler 的 Python／SSH 入口）和 [整 clause 运行简报](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-whole-clause-runs.md)、[11-27 STORE 2 小时](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md) 的配置。同一份冻结 IR、前态全符号场景，path merge 缺省开。清单来源写进报告。
2. 用 isarch `d995a40c` release（`/tmp` 独立目录构建，二进制冻结到数据盘，核对远端执行的就是它）。
3. **第一档：每个 clause 程序限时 120 秒**、外限 150 秒，`-T 32`，交 scheduler 批量跑（不指定 preston；scheduler 自行分配本机／4090，同时并发量由它决定，避免 OOM）。
4. 按结果分类：
   - **完成**（出完整 DAG）：记耗时；
   - **到限**：记到限时所在 Sail 函数＋源码行（只取最后进度或采样栈，不做深入剖析）；
   - **error／panic／栈溢出／OOM／不支持**：记错误信息、首个出错位置、最小复现命令。
5. 到限的 clause 按卡点函数聚类，标出哪些是已知的 `vmem_read_addr`／`vmem_write_addr` 分段循环（主题 A 在修），哪些是别的。
6. 若第一档后仍有大量 clause 到限、且卡点不明，可对**非主题 A 卡点的代表 clause**（每类 1–2 个）放宽到 600 秒补测；其余不放宽。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。
- 不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。删目录前确认 scheduler 队列未引用。
- 另有 `c-2h-now`（STORE／LOAD 各 2 小时）同时在 scheduler 上；本任务不要挤占它们的内存。
- 若发现次数为不透明符号且无法证明有限的循环，记录并在报告首段标出。

## 汇报

`agents/path_merge_calibration_20261128/result-clause-screen.md`，中文：先结论（完成／到限／出错各多少；与主题 A 无关的问题按类列出，每类给代表 clause、位置和复现命令），再写清单来源、配置、全表位置。
