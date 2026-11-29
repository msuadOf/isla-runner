# 简报：冻结 SD／LOAD 正式 2 小时长跑，看能否走到整组出口并完成提交（sol high，只读运行，2026-11-29）

## 背景

[join-check10](result-join-check10.md)（isarch `a491b13c`，本机 `-T 32`）：SD 1800 秒到限时已写完 `n=8` 前 5 段，LOAD 1200 秒到限时读完 `n=8` 前 3 段；`n=1/2/4` 单片汇合都已完成，无错误。按后续段耗时外推，两项都可能在 2 小时内走到整组出口（SD `vmem_write_addr@298`、LOAD `vmem_read_addr@277`）。本任务就是 T1 验收口径的正式长跑：2 小时内能否产出完整 DAG，无错误、无 panic、无未完成路径。

## 做法

1. **复用 join-check10 的冻结二进制**（`a491b13c` + `probe-465.patch` + `probe-log-cap.patch`，SHA 见其报告）、IR、TOML、指令（SD `STORE / 0x0020b023`，LOAD `LOAD / 0x0000b103`）和命令行（`-T 32`、`--path-merging --merge-diagnostics detail --path-cache-only`），不重新构建。若构建目录需要重建，放 `/tmp` 独立目录（`/tmp` 不够先清 `/tmp` 旧文件；禁止 `/var/tmp`）。
2. 交 scheduler：优先 `public-4090server`（先预检；被占用则用本机，不指定 preston）。两项同时跑：
   - SD：程序限时 7200 秒、外限 7260 秒；
   - LOAD：程序限时 7200 秒、外限 7260 秒。
   走到整组出口并完成区域提交、程序正常结束即可；不要提前取消已越过整组出口但还在收尾的运行。
3. 记录：沿用 join-check10 的逐片逐段计时表口径（`n=8` 第 4 段起是新数据）；整组出口时刻；`ls_region_delivery`／`ls_caller_resume` 是否出现；整组汇合后到程序结束的时间；最终输出是否 `complete`、错误／panic／未完成路径数；RSS 峰值。到限则给出最后在途的 Sail 函数＋源码行及停留时间。
4. **附带诊断（只用本轮日志，不另跑）**：join-check10 里出现了几处单次长窗口，与同片前后段相比突兀：SD `n=4` 第 4 段实际访存 PMP 63.73 秒、`n=8` 第 1 段实际访存 PMP 57.13 秒；LOAD `n=4` 第 4 段译址侧 PMP 129.74 秒、`n=8` 第 3 段实际访存 PMP 111.39 秒（同类窗口一般 5–13 秒）。用本轮日志看它们是否复现，复现时落在哪个 Sail 站点（函数＋源码行）、该段里是哪类工作（SMT 查询、化简、译址定义展开……）占了时间。只定位，不修。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身，看是否到达整组出口、是否完整提交、耗时、有无错误。
- 并行任务 `coi-prune11`、`pin-exact12`、`clause-screen2` 在用本机与 scheduler；不挤占内存。长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。删目录前确认 scheduler 队列未引用。
- 次数为不透明符号且无法证明有限的循环，停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-join-2h13.md`，中文：先结论（SD／LOAD 是否在 2 小时内走到整组出口、各在第几秒、之后是否完整提交、有无错误；没走到则卡在哪），再写逐片逐段计时表、长窗口定位、配置、原始数据位置。
