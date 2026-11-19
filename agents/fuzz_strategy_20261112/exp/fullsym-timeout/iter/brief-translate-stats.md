# 简报：统计 translateAddr（页表遍历 × PMP 检查）到底有多少路径

## 背景与问题
用户质疑："translateAddrWithPBMT 看起来不复杂，为什么全符号 LOAD 里它 10 分钟都跑不完？"我推测大头是页表遍历 `pt_walk`（`sail-riscv/model/sys/vmem.sail:72`）每层读 PTE 时都带 64 条目 PMP 检查（`pmpCheck`），但没有逐层计数。需要用数据说明路径到底在哪里膨胀。**如果合并做得对，这些该合成很少的几条**，所以要同时给出"理想合并后的条数"与"现在实际执行的条数"。

## 数据来源（只读分析为主）
- 无 SMT 长跑日志 `.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log`（`region_progress`、`region_depth_summary`、`merge_timing_site`、`merge_value_summary_key`、`region_iteration`、`loop_iteration_fold`、`PATH_CACHE_TERMINAL`、`MEMORY_STATS` 等；该任务仍在运行，只读，不要改动其文件或进程）。
- 历史探针产物：`.worktree/isla-fd-prefix-20261119/artifacts/`、`.worktree/isla-load-inflight-20261119/artifacts/`、`.worktree/isla-state-effect-20261119/artifacts/`（`summary.json`、GDB 栈、`region_progress` 导出）。
- 源码：`sail-riscv/model/sys/vmem.sail`（`translateAddrWithPBMT` 377、`translate`、`translate_TLB_hit` 234、`translate_TLB_miss` 283、`pt_walk` 72、`satp_mode_width` 335）、`sail-riscv/model/` 下 PMP/PMA 检查（`pmpCheck`、`checked_mem_read`、`mmio_read`、`clint_load`）。

## 任务
1. 静态分解：从 `translateAddrWithPBMT` 出发画出调用树（到 `pt_walk`、`pmpCheck`、`checked_mem_read` 为止），标出每层的分支因子（satp 模式 4 种 × 层数 × PTE 各标志位判定 × PMP 64 项 × PMA 分类等），给出**不做任何合并**的路径数上界（乘积）的数量级，并说明各因子来自 Sail 的哪一行。
2. 动态统计（用现有日志，按站点/调用实例）：`translateAddr@13` 区域里的步数、分叉数、前沿数、已完成的内层区域数（`pmpCheck@76` 等）、各内层区域的路径/成功数与耗时、在途位置分布、`region_depth_summary` 的深度分布；用它估算"每个 translateAddr 实例已经执行了多少条路径等价工作"。
3. 小规模实测以补缺（本机 T32，无 SMT，原 IR，全符号 LOAD，沿用最近探针配置；**120 秒、必要时 5 分钟**，不要更长）：使用 isla 当前 `isarch` 头新建 release 构建的独立工作树（`.worktree/isla-translate-stats-20261119`，分支 `exp/translate-stats-20261119`）；若现有诊断不足以统计各层路径数，只在该工作树里加**诊断输出**（不改合并行为），例如每个区域出口记录"到达片段数→交付帧数"。
4. 回答：(a) 页表遍历 × PMP 的不合并路径数量级；(b) 当前合并实际把它合到了多少、卡在哪些拒绝原因；(c) 理想合并（所有能合并的都合并）后该剩多少条、依据是什么；(d) 因此最该先修什么（对应 `merge-principle-audit.md` Top 10 的哪几项）。
5. 输出 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/translate-stats.md`（中文，先结论，附表和证据链接）。

## 规矩
中文；本机运行，不用 scheduler，不用 flock；本机另有多个长跑任务，不要碰其进程与文件；Z3 用官方 5.4；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
