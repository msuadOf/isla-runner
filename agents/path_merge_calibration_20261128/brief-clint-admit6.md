# 简报：STORE 分段写根卡在 `clint_store` 的 MSIP 分支准入（sol high，先诊断，2026-11-29）

## 背景

[c-2h-now](result-c-2h-now.md)（isarch `d995a40c`，2 小时）：STORE SD（task 273，根 114700）、SW（task 274，根 114532）到限时都在 `vmem_write_addr@106`（`sys/vmem_utils.sail:239`）的合并根里，最后位置是 `clint_store@18`，即 `sail-riscv/model/sys/platform.sail:144` 的 `if addr == MSIP_BASE & ('n == 8 | 'n == 4)`，内层 `@38` 仍在分支准入。单次准入至少 974.4 秒（SD），SW 有两次 916／118 秒。同场还有 `clint_store` pc 454（`platform.sail:147`）的 `SpeculativeRejectReason::RetryOperand` 15 次。

数据：`/data1/baiyifan/tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log`（在途根快照约第 343403 行）、`STORE-analysis.json`、`STORE/monitor.jsonl`。

## 步骤

1. **先诊断，只读**（读日志和代码，必要时本机 `-T 32` 短测；不改代码）：
   - "分支准入"在代码里是哪一步（区域合并的哪个函数），这段时间花在 Z3 查询、有限域投影、还是求解器准备（`solver_setup`）？日志里有没有对应的 `probe_query_event`／`SLOW_SMT`／`depth0_check`？
   - 准入的条件是什么：`addr` 是分段写的物理地址（来自译址结果的合并值），`'n` 是段宽（拆片后应已具体）。条件为什么贵：地址表达式带了多少历史定义、是否和 `seg-defs5` 正在修的"旧定义被反复化简"是同一机制？
   - `RetryOperand` 拒绝 15 次是什么意思，是否导致同一准入被重复做。
2. **给出修法**：若原因是 `seg-defs5` 正在处理的定义重复化简，写明并停止（等 `seg-defs5` 合入后复测）。若是别的机制，在报告里写出 1–2 个候选修法（文件:行号、语义为什么不变、预计省多少），**不实施**，由 Claude 定夺后再派。

## 规则

- 只读诊断：不改源码、配置、模型；不提交 git、不 push。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身。
- 短测用本机，`clause-screen2`、`seg-defs5` 在用 scheduler 与内存；长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-clint-admit6.md`，中文：先结论（准入慢在哪、原因、是否与 seg-defs5 同机制、候选修法），再写证据位置。
