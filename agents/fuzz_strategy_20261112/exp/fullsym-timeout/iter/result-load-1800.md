# LOAD 1800 秒探针（2026-11-23）

**七个原始翻译长根全部通过出口验证，1800 秒内成功汇合 0，拒绝 0，仍在途 7。** 七根各完成五次 PMP 扫描、320 轮，随后开始提交。未观察到第六次扫描或完整 LOAD DAG。程序截止前最后一个完整快照中，53,528 个区域已结束，余下七个正是这七个根。整场另有 31 个较短的根成功结束。峰值 RSS 为 **9.35 GiB／64 GiB**。[逐根记录与最后快照](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1800.json) · [运行日志](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/raw.log)

**耗时最多的是发布错误叶时反复回放检查点。** 600–1770 秒共有 280 条活跃线程栈。269 条正在回放检查点，其中 266 条（占全部栈的 95.0%）来自 `publish_arm_errors → check_arm_error → from_checkpoint → replay`，另 3 条来自出口义务验证。执行器为每个候选错误叶恢复该叶失败点的求解器，再检查其守卫是否可达。七根在提交阶段共完成 2,240 次原生检查，检查本身合计 6.06 秒，超时 0 次。[栈聚合](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/hotspots.json) · [带内联调用者的栈](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/decoded-stacks.jsonl) · [发布循环](../../../../../.worktree/isla-load-1800-20261123/isla-lib/src/executor/region_merge.rs#L1001) · [错误叶检查](../../../../../.worktree/isla-load-1800-20261123/isla-lib/src/smt/deferred_assertions.rs#L260)

## 七根的结束情况和扫描时刻

原始长根指各 task 第一次进入 `translateAddrWithPBMT@13` 的根尝试。表中时刻从 LOAD 进程启动算起，区间由相邻两次日志字节位置采样夹定。每根的 163 项义务合并验证均得到 UNSAT，即没有违反义务的输入。随后的出口可行性检查均得到 SAT，才进入提交阶段。七根均记录了 `commit_start`，截至进程回收都没有 `commit_end` 或 `merge_root_end`。第六次扫描按同一根内不同 `pmpCheck` 调用的首条折叠计数。路径计数也没有达到六次的记录。[逐根阶段、检查数与调用实例](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1800.json) · [收尾后复核](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/final.json) · [墙钟采样](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/sampling.jsonl)

| Task／根尝试 | 第五次 PMP 首折叠（秒） | 163 项义务验证结束（秒） | 进入提交（秒） | 第六次 PMP 首折叠（秒） | 提交期间原生检查（次） | 根结束时刻及结果 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 274／24732 | 82.33–82.83 | 634.37–634.87 | 634.37–634.87 | — | 314 | 截止仍在途 |
| 275／4332 | 53.34–53.84 | 620.83–621.33 | 620.83–621.33 | — | 317 | 截止仍在途 |
| 276／25 | 45.83–46.33 | 582.83–583.33 | 583.33–583.83 | — | 328 | 截止仍在途 |
| 277／12792 | 66.82–67.32 | 633.37–633.87 | 633.37–633.87 | — | 315 | 截止仍在途 |
| 278／5419 | 57.84–58.34 | 617.83–618.33 | 617.83–618.33 | — | 318 | 截止仍在途 |
| 279／27 | 42.83–43.33 | 536.84–537.34 | 537.34–537.84 | — | 332 | 截止仍在途 |
| 280／14076 | 70.33–70.83 | 625.34–625.84 | 625.34–625.84 | — | 316 | 截止仍在途 |

例如，task 279 最先进入提交，到限时已在这个阶段运行约 1,262 秒，完成了 332 次原生检查。最后进入提交的 task 274 也已运行约 1,165 秒，完成了 314 次检查。600、900、1200、1500、1800 秒时，七根提交期间累计完成的检查数分别为 155、1,321、1,732、2,012、2,240。此次保留整个 1800 秒窗口，因为这些检查还在完成，日志没有提供足以判定根何时发布的剩余叶数。[600 秒](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at600.json) · [900 秒](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at900.json) · [1200 秒](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1200.json) · [1500 秒](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1500.json) · [1800 秒](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1800.json)

## 热点和拒绝位置

全场 413 条活跃线程栈中，检查点回放 272 条（65.9%），有限域推导 124 条（30.0%）。有限域主要出现在前段，30–570 秒占 120／133 条。600 秒后的 280 条栈除 269 条回放外，还有 7 条只展开到表达式翻译或事件登记，4 条落在有限域推导。栈占比按每个采样时刻每个活跃线程计一条。[分段统计](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/hotspots.json) · [一次七个工作线程同时回放的采样](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/stack-660s.txt)

2,240 次提交阶段检查中，2,220 次来自 `pmp/pmp_control.sail:77` 的 NA4 断言，11 次来自 `sys/vmem_pte.sail:143` 的 PTE 可写蕴含可读断言，9 次来自 `sys/vmem.sail:140` 的超级页低位检查。这些计数按查询源位置统计。整场未记录新的 `solver_unknown` 或根拒绝。[逐根检查来源](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/at1800.json) · [NA4 断言](../../../../../sail-riscv/model/pmp/pmp_control.sail#L77)

区域内部另记录了 126 次已知的 `union_payload` 局部汇合拒绝。它们在 `pt_walk@167、@220、@236、@363` 各 28 次，在 `@269` 有 14 次，位置和计数与上一轮完全一致。以 @363 为例，日志显示成功构造子的 `ppn` 字段在一侧为 `Poison`，另一侧为 44 位符号值，无法在该点合并。七根随后均走到了根出口。[两轮位置和计数对照](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/local-rejections.json) · [原始拒绝原因](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/raw.log)

## 版本、调度和回收

在 `isarch` 当前 HEAD `8893fa6561a13471afb7a149a4f75d31bd18f5ed` 的独立工作树执行 `cargo build --release --locked --bin isarch`。沿用上一轮冻结的 RV64 IR、B-retry 配置及原生 Z3 观测器，使用 LOAD、`-T 64`、二进制路径缓存。包装器设置 1800 秒整场限时，原始 `--timeout 3600s` 为逐路径限时。scheduler 固定在 `public-Super-Server`，外限 1860 秒，RSS 限额 64 GiB。从第 30 秒起每 30 秒采一次 GDB 栈，59／59 次成功。[构建记录](../../../../../.worktree/isla-load-1800-20261123/artifacts/build.log) · [实际参数](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/argv.txt) · [IR 来源记录](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/input-origin.txt) · [调度批次](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/batch.json) · [生效资源策略](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/scheduler-resource-policy.json)

1800.00 秒向 LOAD 发送 TERM，1801.67 秒完成子进程回收。scheduler 返回 `finished/success`、退出码 0、耗时 1802.02 秒。工作目录没有发布缓存 manifest。已核对原 LOAD 进程和调度进程组均退出。本轮仅测量与记录，Isla 源码无修改，无提交。[程序退出](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/exit.json) · [调度终态](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/scheduler-result.json) · [进程与采样核对](../../../../../.worktree/isla-load-1800-20261123/artifacts/load/audit.json)
