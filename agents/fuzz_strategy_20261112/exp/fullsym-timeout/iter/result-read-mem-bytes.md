# 全符号 LOAD 的 RAM 读取字节数

**候选 LOAD 跑满 1800 秒，七个原始长根全部汇合，保留 11 条已认证正常终态，未发布完整 DAG。** 五个复杂 RAM 请求中，四个在 97.18–110.93 秒内完成首次宽度推导，返回的仍是符号值。三个随后在 `sail_mem_read@78` 被拒绝，原因是当前守卫无法把全部候选证明在 RAM 可读范围内。以 task 280 为例，同一请求在基线至少运行 309.0 秒仍未返回，候选耗时 110.93 秒。峰值 RSS 为 11.47 GiB。按简报，STORE 的复测条件未触发。[逐调用记录](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/ram.json) · [根结局及拒绝原因](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json) · [发布目录检查](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/publication.json)

## 七个原始长根

时刻从进程启动计，单位为秒。按每约 0.5 秒记录的日志位置取事件区间上界，再向上保留一位小数。七个原始尝试各有五次 PMP 扫描，全部成功汇合。最后一列是同一任务在后继尝试中的首次 PMP 折叠。候选最后一根在 782.4 秒汇合，基线为 731.9 秒。本轮可测得的提速发生在根汇合之后。[候选逐根事件](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json) · [后继折叠](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/evidence.json) · [本轮基线](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/final.json)

| task | 基线汇合 | 候选第五次 PMP 首折叠 | 候选根汇合 | 候选后继 PMP 首折叠 |
| --- | ---: | ---: | ---: | ---: |
| 274 | 731.9 | 66.9 | 782.4 | 982.9 |
| 275 | 667.9 | 57.9 | 679.4 | 818.9 |
| 276 | 633.9 | 43.9 | 597.9 | 764.4 |
| 277 | 702.4 | 70.4 | 731.9 | 904.4 |
| 278 | 679.4 | 53.4 | 714.9 | 877.4 |
| 279 | 593.9 | 48.4 | 609.9 | 750.9 |
| 280 | 694.9 | 70.4 | 730.4 | 947.9 |

## 每次 RAM 字节数推导

下表的“用时”只计读原语尝试把符号宽度确定为具体字节数的阶段，排除事前统计开销。对于未返回的调用，从进入时刻的上界算到包装器发出 TERM，向下取整给出耗时下界。基线取得五个复杂调用的样本后于 1670.88 秒收尾，候选在 1800.00 秒收尾。不同任务进入同一 IR 位置的墙钟相差数百秒。[基线日志时间线](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/sampling.jsonl) · [候选日志时间线](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/sampling.jsonl)

| task／符号 | 基线首次进入 | 基线推导用时 | 候选首次进入 | 候选首次推导用时 | 候选调用数／返回数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 274／v669 | 1600.9 | ≥70.0 | 1726.0 | ≥74.0 | 1／0 |
| 275／v661 | 1441.4 | ≥229.5 | 1570.9 | 106.123 | 1／1 |
| 276／v377 | 789.4 | 0.066 | 790.9 | 0.069 | 1／1 |
| 277／v669 | 1513.9 | ≥157.0 | 1645.4 | 97.181 | 1／1 |
| 278／v661 | 1552.9 | ≥118.0 | 1573.4 | 98.143 | 1／1 |
| 279／v377 | 763.9 | 0.067 | 777.9 | 0.069 | 1／1 |
| 280／v672 | 1361.9 | ≥309.0 | 1554.4 | 110.930 | 1／1 |

基线的七个任务都从普通 RAM 读的同一 IR 调用点进入。任务 276、279 各有一个四值输入，候选宽度是 1、2、4、8 字节，均返回 1 字节。其余五个任务各有 96 个二值选择条件和一个四值输入。按 ITE 所选臂展开，实际只需考虑 100 组赋值，产生 65 个不同位向量值，即 0 和从 1 到 2⁶³ 的 64 个二次幂。这些值还没经过路径约束过滤。[每次进入、返回和完整候选值](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/ram.json)

| 真实 RAM 查询 | 普通断言 | 活动守卫 | 含任一输入锚点的普通断言／守卫 | 测量遍历的不同节点（遇锚点即停） |
| --- | ---: | ---: | ---: | ---: |
| 276、279 | 862 | 3 | 98／2 | 29,903–29,904 |
| 275、278、280 | 944 | 3 | 181／3 | 32,551–32,556 |
| 274、277 | 945 | 3 | 182／3 | 32,554–32,555 |

复杂查询同时在途时分属五个不同的 Z3 上下文。虽然两个任务使用相同的符号编号，前缀也各有差异。基线在每个任务上只观察到一次对该符号的真实请求，7 次均无继承上界，精确前缀缓存也均未命中。实际的重复在一次推导内部，每组赋值都要经过相同的路径断言，旧改写键还包含其他输入的赋值。基线另行统计宽度、断言和图规模花费 23–61 毫秒，计时在真实推导开始前结束。[逐任务的上下文、前缀与缓存](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/ram.json)

本次基线的最后一轮 GDB 采样在 1650 秒，5 条栈均在读字节数的联合枚举。1530–1650 秒的 25 条活跃栈中，21 条在这个调用链。按测量 ELF 的行号，18 条在用当前赋值改写路径断言，3 条在检查已改写残余时化简。21 条中 17 条在 Z3 化简，4 条在 Z3 代入。[基线内联栈](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/decoded-stacks.jsonl) · [基线带测量行号的源码](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/arithmetic-measured.rs#L420)

## 候选走到了哪里

候选的七次请求也都未命中精确前缀缓存，均无继承上界。两次简单请求仍确定为 1 字节。五次复杂推导均有 97 个输入，其中只有一个是自由输入；断言按所含输入划分只有三种组合。四次完成的联合枚举均检查 100 组赋值，97 组未被排除。派生绑定预检在这四次均淘汰 0 组。以 task 280 为例，整个循环访问 95,206 项路径条件与绑定，其中 86,324 次使用空替换向量，可复用已有化简；访问次数包含缓存命中。task 274 的最后一条进度记录已进入第 61 组，首次推导到截止时尚未返回。[逐组计数、最慢改写与返回](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/ram.json)

RAM 要求实际读长落入 1–536,870,911 字节，计算方式为 `u32::MAX / 8`，以便用非空、位宽可由 u32 表示的位向量保存结果。首次推导保留符号宽度时，读原语报告 `SymbolicNatural`，执行器从 `fork_symbolic_value` 进入 `RequireWithin` 分支并用活动守卫收紧候选。task 280、278、275 各自在首次返回后约 112–119 秒记录区域拒绝，墙钟上界分别为 1783.4、1783.9、1791.4 秒。三次最终报告均保留 65 个不同的 64 位候选，其中 36 个按读长解释落在允许范围外，包括 0 和位模式 `0x8000000000000000`。该记录给出上界，未逐值认证可达性。延后查询模式下，执行器无法证明所有候选都可安全分叉，根拒绝原因为 `unknown_finite_domain`，首次未判定事件为 `unknown_deferred_mode / model_or_general`。嵌套位置是 `vmem_read_addr@149 → checked_mem_read@6 → checked_mem_read@13 → sail_mem_read@78`，对应冻结 IR 的普通 RAM 读取。[候选值及首个未判定](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json) · [读长范围](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/primop.rs#L4843) · [范围收紧](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/executor/symbolic_length.rs#L671) · [延后查询的拒绝](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/executor/symbolic_length.rs#L788)

最后完整快照已结束 72,096 个区域，6 个在途，分别是 task 274、277 的三层访问区域。运行时已提交 19 个任务、完成 11 个，保留的终态全部为 `normal / checked`。根尝试有 40 次成功、7 次分开继续和 5 次拒绝。另两次拒绝在简单任务 276、279 的 `set_X@31`，基线已有同一位置的记录。尚无最终清单可统计整条 LOAD 的全部错误或未完成路径。[终态、任务和在途父链](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/evidence.json) · [基线终态](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/evidence.json)

## 末窗热点

1650–1770 秒每 30 秒取样，共 25 条活跃线程栈。13 条在 `project_finite_definition` 沿定义重新计算派生符号，全部落在第 554 行的原生化简；9 条还在首次读宽度的联合枚举，其中 5 条在化简、4 条在代入。其余三条分别在原生分支查询、分支候选排除和表达式翻译。1770 秒单轮为 4 条派生符号求值、1 条首次推导。前 13 条的最内层位置明确，48 帧的回溯在递归链内截断，未直接展开最外层调用者。对收紧阶段的归因还依据实际返回、同位置拒绝和重试分支的源码。收尾前另一次从调度进程组外请求的深栈没有取得样本，未计入上述统计。[内联栈](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/decoded-stacks.jsonl) · [额外采样记录](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/deep-tail.txt) · [派生定义求值](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/smt/finite_domain.rs#L554) · [守卫对派生符号的投影](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L195)

全窗共 391 条活跃线程栈，172 条在原生可满足性检查，159 条在有限域，25 条在错误叶增量回放。按调用者细分，原生分支查询 122 条，整数范围转换的单锚点投影与区域执行的分支候选各 36 条，原生候选可行性查询 35 条。主线继续受限于如何用当前路径条件证明读长有效，三个具体拒绝已经给出值域和源码位置。[全窗与末窗分类](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/by-caller.json) · [按家族聚合](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/hotspots.json)

## 从栈定位到真实读请求

上一轮 LOAD 在 1650–1770 秒的 25 条活跃栈中，13 条进入 `Z3_simplify`，12 条进入 `Z3_substitute`。展开上一轮测量 ELF 的内联调用者后，25 条均定位到 `combined_values` 处理路径断言时的 `Rewrites::narrow`。冻结 IR 的 `read_ram` 把宽度放入请求的 `size` 字段，`sail_mem_read` 的普通 RAM 分支将它作为 `read_mem` 第四个参数传入。执行器试图确定唯一字节数，以便构造正确位宽的读结果。[旧末窗栈](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/decoded-stacks.jsonl) · [读请求](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L9746) · [读原语](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L9646) · [字节数入口](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/primop.rs#L4834)

在该调用点单独统计每个任务、操作数、活动守卫、缓存与调用起止。候选规模使用旧选择图的遍历顺序，只走每组赋值中被选择的 ITE 臂。相关断言指翻译后的 Z3 DAG 中至少含一个该图的输入锚点。普通断言和活动守卫分列。测量遍历与真实值域判定分别计时，遍历所得宽度是路径过滤前的候选集合。[基线测量补丁](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/base-census.patch) · [候选测量补丁](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/candidate-census.patch)

## 修复与等价性

原来的联合改写缓存使用“全部活跃输入的替换及其顺序、断言 AST”作为键。改变另一个输入后，即使某条断言只引用同一个输入，旧键也会变化。候选对所有断言共享的 Z3 子式只遍历一次，记录可能出现在子树中的输入。每条断言仅使用与它有关的活跃替换，保留它们原来的顺序。空替换直接复用已有化简，非空替换继续使用当前代和上一代的原生改写缓存。摘要用 128 位，输入过多时共享一位，只会多保留工作。绑定器保守保留全部输入，嵌套锚点也记录子树里的输入，以处理外层未赋值的臂。[断言依赖与联合枚举](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L274) · [残余复用](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/smt/finite_domain/rewrites.rs#L108)

一组赋值同时选择了自由输入和派生输入时，先用原检查验证派生输入的绑定。已化简为假的绑定可以立即排除整组。幸存赋值仍按原顺序检查断言、投影派生符号、合取残余及判断能否复用见证。[绑定检查](../../../../../.worktree/isla-read-mem-bytes-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L406)

| 调用计数夹具 | 修改前 | 修改后 |
| --- | ---: | ---: |
| 两个输入各两个值，100 条无关断言，首次全量代入／化简 | 412／522 | 4／114 |
| 同一夹具，切换到相邻活动臂的代入／化简 | 4／13 | 0／9 |
| 四组赋值中两组与派生守卫冲突，代入次数 | 102 | 38 |

第一项先在启动版本上红测。第二个红测使用只做断言筛选的中间版本，单独检验提前排除绑定矛盾的效果。两组夹具都逐项对照旧逐组合实现，包括回调顺序和认证标记。[首个红测](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/red.log) · [断言筛选](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/joint-green.log) · [派生守卫红测](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/guard-red.log) · [修复后](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/guard-green.log)

另将 96 层条件选择与四值输入的同一夹具分别编译在 `28682378` 和候选上。七种前缀场景覆盖首次查询、已有见证、正反守卫、派生值等式、死臂和回滚。每种比较首组即停、完整回调序列，以及完整值域／自由输入，两版 21 行输出逐项相同。超过 128 个输入且交叠锚点位于不同 ITE 臂时，也与逐组合实现一致。[两版逐项对照](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/matrix-result.txt) · [交叠与碰撞](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/overlap.log) · [有限域回归](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/final-regression.log)

## 上轮已有的算术测试失败

`primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 在窄化原语执行前就断言 `finite_domain(previous_level)` 必须是 `Known`。这一夹具同时约束 `level` 和独立的 `sv_width`。对 `level - 1` 投影后，另一条非字面量断言仍未认证，因此只能得到 `Bounded([-1, 0, 1, 2])`。上轮改动前已记录同一失败。本轮启动版本与候选分别实测，均返回相同的四个上界值并在同一断言失败。工作树保留该测试原文。[上一轮红测](../../../../../.worktree/isla-within-clint-20261123/artifacts/red.log) · [本轮基线](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/known-base.log) · [本轮候选](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/known-candidate.log)

## 版本、配置和进程回收

分支为 `perf/read-mem-bytes-20261123`，基线是 `28682378dbe1bfb0dba63ec8da52bcaa7b655037`。诊断与候选依次经 scheduler 固定在 `public-Super-Server`，使用相同的冻结 RV64 IR、B-retry 配置、`-T 64`、64 GiB RSS 限额。两场整程序限时均为 1800 秒，scheduler 外限 1860 秒，沿用命令中的单路径限时 3600 秒。基线在五个复杂调用均有后续采样时提前收尾，峰值 RSS 10.78 GiB。候选跑满整程序限时，峰值 RSS 11.47 GiB。两场分别于 1672.65、1801.92 秒回收子进程，两项调度均为 finished / success；此状态表示包装器正常完成。定时 GDB 分别成功 55／55、59／59 次，子进程和调度进程组都已退出。[基线实参](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/argv.txt) · [候选实参](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/argv.txt) · [基线资源](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/scheduler-resource-policy.json) · [候选资源](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/scheduler-resource-policy.json) · [基线调度](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/scheduler-result.json) · [基线回收](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/diagnostic/audit.json) · [候选调度](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/scheduler-result.json) · [候选回收](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/load/audit.json)

产品源码已撤下测量代码。`cargo fmt --all -- --check`、`git diff --check`、release 构建与 27 项有限域测试通过。干净 release 同一 IR 运行 `make solve-MRET`，T32、单路径 30 秒、外限 60 秒，2.70 秒完成探索并生成 2 条用例。源码和报告均未提交。[有限域回归](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/final-regression.log) · [release 构建](../../../../../.worktree/isla-read-mem-bytes-20261123/artifacts/clean-build.log) · [MRET 输出](../../../../../.worktree/isla-read-mem-bytes-20261123/output/log/MRET.log)
