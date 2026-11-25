# 只读函数调用的精确记忆化

## 实验依据和计数口径

Carbon 的“精确重复”是同一任务、同一函数的参数指纹、首见的寄存器读值指纹和所观察到的 RAM 版本重复。它说明哪些调用值得检查。参数里相同的符号编号可能来自不同的推演臂；实际复用还需证明符号定义仍有效、守卫和读事件可以保留。单参模板记录屏蔽任一参数后其余指纹相同，包含所有参数完全相同的情况，也未验证被屏蔽参数之间有固定差值。其步数包含子调用，把多层函数的步数相加会重复计数。 [Carbon 探针](../../../../../.worktree/isla-carbon-rounds-20261125/isla-lib/src/carbon_rounds_probe.rs) · [原报告](../agy/carbon-repeat-rounds-1.md)

基线探针在本机 `-T 64` 下使用程序 90 秒／外限 110 秒，完整 LOAD 和单条 LD 分别在 99.52、99.17 秒以 124 退出。全量 LOAD 有 1,743,313 次 IR 派发、497,234 次 `DefineConst`、494,129 次 `Z3_simplify`。下表分母为窗口内登记了返回的调用。 [本轮原始计数](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/carbon-full-load/probe.json) · [启动参数](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/run-probe.py)

| 全量 LOAD | 本轮命中／调用 | 本轮比例 | Carbon 原值 |
| --- | ---: | ---: | ---: |
| `pmpReadAddrReg`，精确指纹 | 4,348 / 4,796 | 90.66%（695,680 步） | 90.7%（700,480 步） |
| `_get_Pmpcfg_ent_A`，精确指纹 | 6,765 / 7,213 | 93.79%（81,180 步） | 93.8% |
| `currentlyEnabled`，精确指纹 | 380 / 432 | 87.96%（103,732 步） | 88.0% |
| `read_pte`、`checked_mem_read`，屏蔽单参 | 各 28 / 35 | 80.00% | 80.0% |
| `phys_access_check`、`pmpCheck`，屏蔽单参 | 28 / 35、28 / 36 | 80.00%、77.78% | 各 28 / 38（73.7%） |

钉一条 LD、Sv39、PMP 实现数和可用数各 16 的窗口中，前两轮站点 Jaccard 为 92.43%，与 Carbon 一致。按步数加权的相似度为 67.09%（原 76.47%）。`translateDataAddr` 总共返回 2 次，探针把其中 0 次归入只读；忽略 TLB 后，第 2 次命中了第 1 次的架构模板。“跨轮 100%”的分母只有这一次后续调用。 [缩小窗口实测](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/carbon-sv39-pmp16/probe.json)

冻结 RV64D IR 给出了这些函数各自需要处理的语义。行号对应本次两组程序共用的 [rv64d.ir](../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir)。

| 函数 | 影响复用的操作 |
| --- | --- |
| `_get_Pmpcfg_ent_A`（27881） | 固定取参数结构体的 bits[4:3]。所有数据依赖都在参数内。 |
| `pmpReadAddrReg`（28365） | 读取 `sys_pmp_grain`、`pmpcfg_n`、`pmpaddr_n`，执行向量索引、字段提取和条件跳转。命中时须保留实际寄存器读迹及索引行为。 |
| `pmpCheckRWX`（28876）、`currentlyEnabled`（101403） | 前者按访存类别分支，后者按扩展枚举分派并可递归调用自身。“本次返回时没有写寄存器”不能证明所有输入使用同一守卫。 |
| `pmpCheck`（29177）、`phys_access_check`（54309） | 前者对 PMP 数量登记类型假设，后者调用前者及 PMA 检查。模板须覆盖约束和守卫。 |
| `read_pte`（56593）、`checked_mem_read`（54416） | 前者登记 PTE 大小假设并转入特权读。后者在普通内存和 `mmio_read` 间分派。相同 `ram_version` 不能说明 MMIO 返回值、异常或读事件相同。 |
| `translateDataAddr`（58359） | 经翻译和页表访问可读写 TLB。Carbon 的“架构环境”键对 TLB 做了排除，不能据此复用整个翻译结果。 |

## P2 参数化摘要

建议将后续原型限定在 P3 已证明无额外义务的直线位向量函数。用一个有类型的形参建立返回表达式，在调用点用真实实参替换形参。所有自由符号都必须由实参和经核对的读足迹提供。模板若包含守卫或错误出口，则每次实例化都须在调用点重建守卫、重新处理错误与读事件；首轮已经选中的分支不能代替下一轮的分支判断。对 RAM 还须恢复地址、读宽、内存版本和访问次序；对设备访问仍走原执行路径。生成与实例化成本应和相同输入的直接推演对照。

最小例子取 `f(q) = if q < limit then mem[q] else 0xff`，用 64 位地址和 8 位内存元素。Z3 5.4.0 证明把新实参 `p + delta` 代入守卫和读地址后，模板与直接求值不等为 UNSAT。同一版内存、`p=0`、`delta=1`、`limit=2` 时，两个地址可以分别读出 1 和 0。另一个 SAT 查询证明旧地址满足守卫时新地址仍可能越界。此例验证了代入与原值复用的区别；尚未给真实页表遍历构造完整模板。 [SMT-LIB](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/parameter-summary.smt2) · [求解输出](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/parameter-summary.log)
