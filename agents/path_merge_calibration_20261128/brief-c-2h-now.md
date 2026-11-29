# 简报：在当前 isarch 上先跑一场 STORE、LOAD 各 2 小时，看主题 A 之外下一个卡点在哪（sol high，只读运行，2026-11-29）

## 目的

主题 A（分段访存循环）还在修，但 isarch 从 11-27 的 `e80727c4` 到现在的 `d995a40c` 已合入十几项改动。先用当前版本各跑一场 2 小时，回答：

1. 完成性比 `e80727c4` 有没有变化（manifest 的 `completeness`、`stop_reason`、正常／错误／模型异常路径、`category_counts`）；
2. 到限时还没完成的根各卡在哪里（Sail 函数名＋`sail-riscv/model` 源码行），耗时分账；除了已知的 `vmem_write_addr`／`vmem_read_addr` 分段循环，**还有没有别的卡点**；
3. 有无 error、panic、栈溢出、逐路径超时丢弃，RSS 峰值。

判据不看成功根、路径、终态、叶数量本身，只看完成性、耗时、语义。

## 配置

- 复用 11-27 两场的输入与写法：[LOAD 2 小时](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md)、[STORE 2 小时](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md)。用同一份冻结 RV64D IR、逐字节相同的场景 TOML、官方 Z3 5.4.0（`d6c9b4fbb`），`--program-timeout 7200`，外限 7500 秒，带 `--path-cache-write`，到限后读回验证 `dto_equal`。
- 受测版本：isarch `d995a40c`。用独立 `/tmp` 目录构建 release，二进制复制到数据盘冻结路径，提交前核对远端实际执行的就是这个二进制（之前出过路径别名误用旧二进制的事故）。
- 两场交给 scheduler，`-T 64`（与 11-27 一致）；不指定 preston。本机内存约 74 GB 可用，两场各约 21–31 GiB，由 scheduler 安排，不要和其他 isarch 长任务抢到 OOM。
- 中途数据已足够回答上面三个问题（例如 30–60 分钟时卡点已稳定），可以提前取消并写明。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。
- 不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。删目录前确认 scheduler 队列未引用。
- 若发现次数为不透明符号且无法证明有限的循环，停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-c-2h-now.md`，中文：先结论（完成性对比、新老卡点、错误／panic、RSS），再写配置、逐根卡点表（函数＋源码行＋耗时）、原始数据位置。
