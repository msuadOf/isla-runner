# 简报：最新 isarch 上冻结 SD／LOAD 能否走到整组汇合出口（sol high，只读运行，2026-11-29）

## 目的

isarch `a491b13c` 已合入共享首段译址、回边历史缩写、义务前缀共享与增量诊断计数、`Ok` 分支析取改写、拆片段宽具体化。此前所有运行都没观测到整组汇合：SD `vmem_write_addr@298`（四片 n=1/2/4/8 汇合）、LOAD `vmem_read_addr@277`。本任务回答：在 `a491b13c` 上，两者分别在何时走到整组出口；走不到时卡在哪片哪段、哪个 Sail 站点。

## 做法

1. release 构建 `a491b13c`（`/tmp` 独立目录，`/tmp` 不够先清 `/tmp` 旧文件；禁止 `/var/tmp`），二进制冻结到数据盘，核对远端／本机实际执行的就是它。复用 seg-width7 的站点探针与冻结输入（`/data1/baiyifan/tmp-codex/seg-width7-20261129.TpcliW/` 的 `sd-run`、`load-run` 清单；SD `0x0020b023`、LOAD `0x0000b103`），探针只加计时，不改语义。
2. 交 scheduler，`-T 32`，优先 `public-4090server`、不可用则本机（不指定 preston）：
   - SD：程序限时 1800 秒、外限 1860 秒；
   - LOAD：程序限时 1200 秒、外限 1260 秒。
   两项可同时跑。走到整组出口并完成区域提交后即可提前结束。
3. 记录：每片每段的译址、写／读侧 PMP、RAM 写／读时刻；单片出口与整组出口时刻；整组汇合后到程序结束的时间；整组区域提交是否成功、是否出现错误／未完成路径；RSS 峰值。若到限，给出最后在途的 Sail 函数＋源码行与已在该位置停留的时间。
4. 与 seg-width7 报告的同输入计时对照（注明节点与负载差异）。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身，看是否到达整组出口、耗时、有无错误。
- 并行任务 `l7-exact`、`setup-walk9`、`clause-screen2` 在用本机与 scheduler；不挤占内存。长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。删目录前确认 scheduler 队列未引用。
- 次数为不透明符号且无法证明有限的循环，停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-join-check10.md`，中文：先结论（SD／LOAD 是否走到整组出口、各在第几秒、之后是否顺利提交；没走到则卡在哪），再写逐片逐段计时表、配置、原始数据位置。
