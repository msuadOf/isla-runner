# STORE 瓶颈分析（Claude，2026-11-28）

数据来源：[STORE 写根定位报告](result-store-write-root-locate.md)，以及我对合入后 2 小时 STORE 原始日志（`.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log`）中 `probe_query_event` 的重新汇总。

## 结论

**主线 STORE 的时间几乎全在普通路径的原生 Z3 检查上，而普通路径上的检查从不查 SAT 见证池。**

1. 整场已返回的原生检查共 397 次、41,472 线程秒，到限时还有 6 次在途、约 7,458 线程秒。六条未完成路径的路径分账里，SMT 包装层占 86.1%；解释器、汇合、帧加起来不到 2%。
2. 耗时最多的检查位置（同一次运行，按累计线程秒排序）：

| 位置 | 操作／用途 | 次数 | 累计秒 | 最长秒 |
| --- | --- | ---: | ---: | ---: |
| `vmem_utils.sail:239`（译址结果 `Ok`/`Err` 分派） | `CheckSat`／`arm_close_or_general` | 10 | 11,476 | 2,182 |
| `range_util.sail:22`（PMA 区间包含） | `CheckSatAssuming`／`boolean_proof` | 64 | 8,884 | 1,382 |
| `vmem_utils.sail:126`（译址成功臂） | `CheckSatAssuming`／`branch_feasibility` | 8 | 6,628 | 1,352 |
| `pma.sail:112` | `branch_feasibility` | 6 | 2,133 | 462 |
| `read_write_v1.sail:241` | `CheckSat` + `general` | 33 | 3,134 | 406 |
| `mem.sail:42`（物理地址对齐） | `boolean_proof` | 6 | 1,243 | 475 |

   `vmem_utils.sail:239` 的 10 次里，前 3 次（263–273 秒）紧接着同线程的 `@106` 区域尝试以 `StateEffect` 被拒，属于白做；后 7 次在 3,681–5,964 秒，是退回逐路径推演后的普通分叉检查，每次 1,000–2,200 秒。
3. `witness_fast_sat`（`isla-lib/src/smt/witness_shadow.rs:494`）在 `transaction_depth() == 0` 时直接返回 false，只有入口分支例外。区域外的普通路径只能复用单个缓存模型（`cached_bool_value`）。整场 147 条 `region_witness_fast` 全部来自区域出口和前缀认证。也就是说，那 6 条退回逐路径推演的路径，所有分支检查都直接交给 Z3。
4. 影子比对（`shadow_probe`）依赖区域进度元数据，区域外拿不到，所以现有日志没有这些检查的 sat/unsat 结果，也不知道见证池能不能覆盖它们。

## 判断

- 如果这些慢检查多数答案是 Sat（分叉两边都可行），把见证池扩到区域外的普通检查，就能把它们从几百、上千秒变成毫秒级（区域出口实测一次 0.16 ms）。这是能降一个数量级以上的点。
- 如果多数是 Unsat（某个分支在当前路径下必然不成立，像第 243 行的反向检查），见证池帮不上，要走结构判定或局部切片，类似 UW。
- 不管哪种，`StateEffect` 的误判（`match_reservation` 被当成写状态，而普通 STORE 根本到不了 @135）都值得修。但 PM 的 2 小时数据表明，放行后时间会转到合并写根内部的 `clint_store`，所以 P6 要放在见证池之后单独验证，不和它绑在一起。

## 下一步

派 Codex 做一个短对照，同时回答“结果是 Sat 还是 Unsat”和“见证池能省多少”：见 [brief-store-witness-depth0.md](brief-store-witness-depth0.md)。
