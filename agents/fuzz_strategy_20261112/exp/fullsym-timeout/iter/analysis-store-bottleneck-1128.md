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

## 补充：逐个拒绝对照 Sail 源码（用户质疑“普通路径本该合并”后）

整场 STORE 只有 28 次分叉、30 次推演拒绝，分布在 6 个位置（`[SPECULATION_REJECT_STATS]`）。最终 29 条路径（23 正常 + 6 `ProgramStop`）全部由这些分叉切出。区域内部的 `pmpCheck`、`pmaCheck`、`range_subset`、`translateDataAddr` 等子区域都合并成功。

| 拒绝 | 次数 | Sail 源码 | 语义上能否合并 |
| --- | ---: | --- | --- |
| `vmem_write_addr@106`／`@218` → `@135`，`StateEffect` | 10 + 3 | `vmem_utils.sail:246` `if res & not(match_reservation(...))` | **能，属误判。** 普通 STORE 传 `res=false`，`&` 短路，`match_reservation` 根本不执行；配置把它设成 `undefined : %bool`，加载成 `PrimopReset(Uninit)` 后被统一归为写状态。 |
| `sail_mem_write@44`，`RetryOperand` | 6 | `read_write_v1.sail:241` `write_mem#(…, request.size, value)` | 写宽 `bytes` 来自 `split_misaligned`（`vmem_utils.sail:84`）：对齐时 `(1, width)`，非对齐时 `(width / 2^ctz(vaddr), 2^ctz(vaddr))`，随符号 `vaddr` 变化。写宽不同，内存事件的个数和宽度就不同，最终是不同的叶；但现在是整条路径按写宽分叉，可以考虑只在原语处按有限域 {1,2,4,8} 局部展开。 |
| `clint_store@454`，`RetryOperand` | 5 | `platform.sail:147` `mip[MSI] = [data[0]]` | 同上：`data` 宽 `8 * 'n`，`'n` 为符号写宽。 |
| `checked_mem_write@6`／`@13` → `sail_mem_write@44`，`StateEffect` | 3 + 3 | `mem.sail:287–294`：访问检查失败／MMIO／RAM 三臂 | RAM 臂发出 `write_mem` 事件，另两臂不发。后态寄存器可以合并，事件序列不同；要合并须支持带守卫的写事件。这几臂最终本就是不同的叶（访问异常、CLINT 写、RAM 写）。 |

初步判断：
- **第一类（13 次）确定该合并**，是误判。修好后 `@106` 区域会继续走到 Ok 臂里的 `write_mem`，届时会在第四类同样的位置被拒（PM 放行后时间转到合并写根内部，也说明了这一点）。
- 第二、三类是写宽符号带来的整路径分叉，属于“分叉位置太早”，不是“本不该分”。
- 第四类是真实的外部事件差异。
- 23 条已发布叶里每个 task 有 3–8 条，比按行为分类估计的要多（例如 SB 只有一次对齐访问，估计只有译址异常、访问异常、CLINT、RAM 这几类）。是否存在后续行为相同却被早期分叉复制的叶，等逐叶清单（[简报](brief-store-leaf-inventory.md)）导出后再逐条核对。
