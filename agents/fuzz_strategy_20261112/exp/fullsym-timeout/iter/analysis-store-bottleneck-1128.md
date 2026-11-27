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

## 再补充：逐叶清单后的判断（Claude，2026-11-28）

数据来源：[result-store-leaf-inventory.md](result-store-leaf-inventory.md)。task 273／274／275／276 实际是 SD／SW／SH／SB。

### SB 是“合并到位”的样板

SB（写宽 1 字节）整棵树只有 3 片叶：译址失败（L11）、访问异常（L03）、成功（L12）。RAM 写以**带守卫的写事件**留在合并结果里，`checked_mem_write` 的检查、MMIO、RAM 三臂都在区域内合并了，没有 B、C、R 分叉。这说明 Isla 现有机制已经能把“访问检查失败／写 CLINT／写 RAM”合成一条路径。

### SD／SW／SH 多出来的叶，大多是本该合并的重复

| 指令 | 本该合成一片的叶 | 共同行为 | 被谁拆开 |
| --- | --- | --- | --- |
| SD | L17、L06 | 访问异常，`mtval` 同为 `v765`，无内存写 | B（物理检查）与 C→D（CLINT 拒绝）分叉 |
| SW | L19、L02 | 同上 | 同上 |
| SH | L18、L07 | 同上 | 同上 |
| SD | L13、L01 | `Retire_Success`，一个写 CLINT、一个写 RAM 8 B | C（MMIO／RAM）分叉；SB 里这两类合在 L12 |
| SW | L23、L22 | 同上 | 同上 |

非对齐的多次子访问（R 分叉之后）更费：SD 的写宽 4／2／1 三支，各自从第 2 次子访问起重做一遍完整的全符号译址，6 条未完成路径（P294／P297／P299、P296／P298、P295）全在这里。三支下一步都是“对 `vaddr + offset * bytes` 再译址一次”，代码相同，只差 `bytes`。

### 根因

SB 和其他三条的唯一差别是：`split_misaligned` 给出的子访问宽 `bytes` 对 SB 恒为 1，对其他三条随符号 `vaddr` 的低位变化。于是 `write_mem#` 的宽度是符号值，区域内先报 `RetryOperand` 做局部具体化（Q07、Q08、Q12…），紧接着同一条指令 `sail_mem_write@44` 报 `StateEffect`，外层 B、C 只能部分提交或回退。之后 D、R、A 全是连锁反应。

区域内写 RAM 的准入在 `region_merge::preflight`（`WritesMemory` 且无 RAM 版本）、`frame.write_ram` → `Memory::speculative_ram_write`（地址不能与不透明区重叠），以及远程臂的 `transferable_instruction` 检查。isarch 没有加 `Custom`／`Constrained` 区，SB 的写也通过了，所以我推断拒绝点不是前两处，而是“局部具体化后重放的臂”走了不可转移指令的检查。这一点只读源码定不了，需要跑一次带拒绝栈的短测确认。

### 方案（按顺序）

1. **S2：局部具体化后的区域内 RAM 写不再被拒。** 先用短测拿到 SD 在 `sail_mem_write@44` 被拒时的确切代码位置和条件。再按根因修：写宽已被局部具体化为有限候选时，每个候选臂照 SB 的方式发带守卫的写事件，回到区域内汇合。预期：SD／SW／SH 的 B、C、D 不再分叉，上表的重复叶合并，每条指令的叶数接近 SB 的形态（加上非对齐子访问本身带来的不同写事件）。
2. **S3：写宽不在顶层分叉。** S2 之后，R 分叉若仍出现在顶层，就把它限制在原语处展开、之后汇合，让三支非对齐子访问共用后续的译址。
3. **S1（P6）：`@135` 的 `match_reservation` 误判。** 放在 S2 之后单独验证。PM 的数据说明，只放行 `@106` 会把时间转到更大的合并写根里。

验收：本机 T64、STORE 1800 秒同窗。看每条指令的叶数和叶的行为是否与上表的合并预期一致，样本用 `--check-samples` 复核；再看成功根、未完成路径、原生 Z3 累计秒。
