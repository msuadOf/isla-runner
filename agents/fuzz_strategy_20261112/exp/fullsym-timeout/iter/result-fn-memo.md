# 只读函数调用的精确记忆化

**P3 通过语义验收，真实 LOAD 未达到提速目标。** 基线 `4a98d3ce`，私有分支 `perf/fn-memo-20261125`。测试提交 `d56ae1ef`，实现提交 `a057f856`，实验结论提交 `d03b8476`。普通 Sail 夹具把函数体入口从 5 次降到 2 次，实际全量 LOAD 只命中 14 次，省下 34 步。保留私有分支供审查；现有数据不能支持将它用于主线提速。

## 真实路径

所有运行均在本机、不绑核、`-T 64`，使用官方 Z3 5.4.0 `d6c9b4fbb` 和冻结 B-retry 配置。短窗程序／外限为 90／110 秒；表中步数是实际派发的 IR 指令。`DefineConst` 和 `Z3_simplify` 是全进程计数。基线与候选的统计都保留冻结配置中的区域诊断。 [基线快照](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/baseline-summary.json) · [候选快照](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/candidate-summary.json)

| 90 秒窗口 | IR 步数（基线 → 候选） | DefineConst | Z3_simplify | 命中／查表 | 命中省去的步数占比 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 全量 LOAD | 1,800,852 → 319,122 | 628,519 → 51,744 | 602,928 → 69,151 | 14 / 5,895 | 34 / 319,156 = 0.0107% |
| LD、Sv39、PMP16 | 222,371 → 53,579 | 54,073 → 13,914 | 108,663 → 14,936 | 66 / 1,014 | 134 / 53,713 = 0.2495% |

分母把实际跳过的正文步数加回候选实际步数。全量候选执行了 12,604 次有定义的函数调用。基线与候选在固定时间内分别成功结束 41 和 25 个根，其中翻译根分别成功 7 和 0 个。相同的单条 LD 翻译根可直接对照：45,818 → 45,800 步，省 18 步（0.039%）。全量候选的窗口步数少了 82.3%，但完成的工作也少，不能当作加速；去掉命中计数输出后仍只成功 25 个根。共享机负载会影响墙钟和窗口进度。 [关计数复测](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/lockoff-summary.json)

**getter 为什么零命中。** `_get_Pmpcfg_ent_A` 只从参数取位，区域准入要求动态全局读足迹为空。首轮短窗有 1,357 次调用，1,341 次查表。追加的全量定点窗口又观察到 1,302 次查表，1,302 次遇到空表，1,302 次正常算完并入表，随后进入 `run_loop` 时清掉了全部 1,302 条。该窗口没有条目因为容量、声明重绑或事务回滚被清除，也没有一次查到旧条目后因实参或读足迹不等而拒绝。30 秒探针尚未到达 getter，归因取 90 秒窗口。 [逐原因计数](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/memo-getter-full-load-90s/probe.json)

追加探针用 `Val::is_symbolic` 递归检查入参。1,424/1,424 次 getter 计算的参数含有符号，全部成功入表，全部由下一次 `run_loop` 入口重置清除。符号参数可以通过准入。此次空表发生在比较实参和足迹之前，因此扩大容量或弱化参数相等判断都不能纠正这批未命中。 [符号实参实测](../../../../../.worktree/isla-fn-memo-20261125/artifacts/probe/memo-getter-symbolic-full-load/probe.json)

在一小时定向调查中另写了最小候选。它尝试让同一求解器在任务、SharedState 和有效事务编号均一致时，跨 `run_loop` 入口保留已完成条目；未返回的观察仍取消，事务回滚及符号重绑仍清表。该试验在限时内完成补丁和探针接入，release 构建到依赖编译时到限终止，未运行候选二进制。现有统计也没有比较相邻 getter 的事务编号，所以这份改动能保住多少条目仍未知。验收及分支提交均归于原有的保守实现。 [定向修改](../../../../../.worktree/isla-fn-memo-20261125/artifacts/getter-followup/candidate-module.patch) · [入口修改](../../../../../.worktree/isla-fn-memo-20261125/artifacts/getter-followup/candidate-tracked.patch) · [停止时的构建记录](../../../../../.worktree/isla-fn-memo-20261125/artifacts/getter-followup/build.log)

| 600 秒，不加命中探针 | 启动／结束根（基线 → 候选） | 已认证正常终态 | 退出（基线 → 候选） |
| --- | --- | --- | --- |
| LOAD | 35/29 → 53/51；候选 47 成功、1 次部分提交、3 次整场停止拒绝 | 0 → 1 | 137 → 137，均触及外限 |
| STORE | 26/22 → 34/34；候选 30 成功、4 次区域状态效应拒绝 | 0 → 3 | 137 → 124，候选发布 partial |

逐路径限时 3,600 秒，整场 600 秒，外限 635 秒并给终止信号 3 秒收尾。四场均未见 panic 或栈溢出。长窗结束的根数未退步，STORE 四次拒绝位于 `vmem_write_addr@106`；基线 600 秒内未到此处，其错误行为的逐输入对照由夹具及回归覆盖，长窗自身不能证明所有错误路径等价。STORE 的 partial manifest 记录 3 条正常路径、0 条执行错误；两条指令均未产出完整 DAG。 [运行脚本](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/run.py) · [基线 LOAD](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/baseline-LOAD/summary.json) · [候选 LOAD](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/final-LOAD/summary.json) · [基线 STORE](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/baseline-STORE/summary.json) · [候选 STORE](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/final-STORE/summary.json)

## 准入和语义验证

普通执行按函数和完整实参的结构相等查表，再比较实际读取的寄存器与 let 的当前值。稳定值本身作为版本见证，无关写入允许命中；命中仍求值调用方实参、登记有序寄存器读、赋值到调用点。静态效应沿调用图传播，执行时遇到自由符号初始化、分叉、查询或额外义务会放弃本次观察。内存读、设备访问均执行原路径。区域仅复用同一保存点内无全局读的纯直线叶子，有限区域步数预算、远端臂、逐指令检查点等仍执行原路径。公开指令迹和显式调用探针需要函数正文时也照常执行。 [实现](../../../../../.worktree/isla-fn-memo-20261125/isla-lib/src/executor/function_memo.rs) · [独立审查及修复](../../../../../.worktree/isla-fn-memo-20261125/artifacts/review.md)

- **Rust、格式。** 红测先复现同参调用返回不同的符号编号。四项定向绿测覆盖足迹失效、fresh 符号、真实区域与预算。release `isla-lib` 1,447 通过、26 忽略、已知 i128 项过滤 1。区域臂 29 通过、1 忽略。`isla` 完整套件 371 通过，含库 303、isarch 26。首次有 7 个测试缺工作目录的 `rv64d.ir`，补上指向冻结 IR 的链接后全套通过。`cargo fmt --all -- --check`、`git diff --check` 通过。 [命令](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/cargo-command.sh) · [红测](../../../../../.worktree/isla-fn-memo-20261125/artifacts/rust/red.log) · [绿测](../../../../../.worktree/isla-fn-memo-20261125/artifacts/rust/green.log) · [库](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/final-lib.log) · [区域臂](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/final-arms.log) · [isla](../../../../../.worktree/isla-fn-memo-20261125/artifacts/accept/final-isla.log)
- **Sail、独立 Z3、MRET。** I1–I6 及三个新夹具在关闭、递归和平铺模式共 27/27。B13 五次寄存器读均保留，写入相关寄存器后重算，解释步数 170 → 146；B14 实际合并时函数体 4 → 2 次，122 → 106 步；C15 两写三读均按序，函数体 3 → 3 次。对导出的路径公式分别查询反例，B13/B14/C15 的 56/32/8 个允许输入全数覆盖，均无反例。MRET 以冻结 IR、T32、逐路径 30 秒／外限 45 秒退出 0，产出 2 条用例。 [Sail](../../../../../.worktree/isla-fn-memo-20261125/artifacts/sail/final.md) · [Z3](../../../../../.worktree/isla-fn-memo-20261125/artifacts/sail/final-z3.log) · [MRET](../../../../../.worktree/isla-fn-memo-20261125/artifacts/sail/mret-final/make.log)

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
