# 顶层区域入口跳过可行性查询的结果（2026-11-25）

**停止合入。** 在 Isla `e900dacf` 上，候选把可合并菱形的入口原生查询从 2 次降到 0 次，普通分叉回退也能及时补查。但在只有一臂可达时，候选把另一臂独有的寄存器读写进了执行迹；同一输入在强制合并、区域步数预算为 0 时，还会从正常返回变为退出码 86。两者都命中简报的外部契约停止条件。已把候选、夹具和逐例日志保存在指定工作树，恢复该树到基线源码，未提交。[逐例结果][matrix] · [候选补丁][patch] · [夹具补丁][fixture]

## 同一个输入发生了什么

夹具只有一个顶层 Jump。真臂返回 `true`，假臂读取一个初值为 `false` 的寄存器并返回它。加入 `(g ∨ h) ∧ (g ∨ ¬h)` 后，可达输入只能有 `g=true`。夹具核对了结构布尔与有限域都未能直接判定 `g`。两种版本都使用普通 Z3，启用 `defer_exit_check`。先写夹具，基线在“双臂可达时入口应为 0 次”上实得 2 次，随后才改生产路径。[红测][red] · [夹具][fixture]

| 场景 | 基线入口 → 候选入口原生查询 | 候选回退补查 | 观测 |
| --- | ---: | ---: | --- |
| 两臂可达，普通合并 | 2 → 0 | 0 | 均合成一个正常结果。分别固定 `g=true/false`，返回值错误的反例查询均为 UNSAT |
| 仅真臂可达，普通合并，区域步数预算 0 | 2 → 0 | 2 | 动态拒绝后才补查。均正常返回 `true`，分叉任务队列为空 |
| 仅真臂可达，普通合并，预算不限 | 2 → 0 | 0 | 可达域和返回值仍相同；假臂寄存器的 `ReadReg` 从 0 个变为 1 个，合并记录也从 0 条变为 1 条 |
| 仅真臂可达，强制合并，区域步数预算 0 | 2 → 0 | 0 | 基线正常返回 `true`；候选因 `StepBudget` 在 pc 3 退出 86，未返回正常结果 |

第三项在验证返回值后才因多余的寄存器读断言失败。该事件出现在 `solver.trace().to_vec()`，样本前态收集代码也遍历这个接口。此处直接比对了迹，没有导出实际样本文件。根提交处的错误叶查询可以过滤不可达的错误任务；本例假臂能正常结束，读事件已随正常合并进入迹。第四项中，`try_region` 内部会在 Force 拒绝时直接结束进程，调用者没有机会在 Fork 之前补查。[基线迹][base-trace] · [候选迹][skip-trace] · [回退顺序][fallback] · [强制退出][force] · [样本前态收集][samples]

候选沿用原有函数控制流分析筛选顶层入口，保留结构和有限域剪枝。未知侧直接进区域，未把未知写为“双 SAT”。只有 `Rejected` 返回普通执行器时，才重新走原来的两侧可行性检查。未增加配置项。既有守卫义务及错误叶认证均沿用原实现。[候选补丁][patch]

## 原生查询实际在算什么

原来的 `Instr::Jump` 依次检查当前路径前提与 `g`、与 `¬g` 能否同时成立。两侧可行才尝试合并。相同约束版本的双 SAT 记录、现有模型或见证可以省掉一侧原生求解；见证不满足反侧时，仍要判断是否存在另一个解。结构布尔及有限域可以直接排除已证伪的一侧。到达原生调用意味着本次可用的提前判定均未给出答案。[入口][exec] · [查询复用][dedup] · [原生调用与见证][solver]

为量出实际输入，用 Carbon 原探针二进制（基于 `f0a1a6e8`）和原冻结 IR、Sv39 配置，重放单条 `sd x5,0(x6)`。本机 `-T 64`、不限核，程序 120 秒，外限 135 秒（133 秒发 TERM，另留 2 秒收尾）。通过动态库探针在 Z3 调用边界分别遍历断言和假设，对共享 AST 节点去重。`translateAddrWithPBMT@13` 提交后，`translateDataAddr@6` 同一线程、同一源位置的两次调用如下。探针运行到外限，退出 124，两次目标调用都已经返回。[命令][argv] · [原始数据][probe] · [计数源码][size-src]

| 入口假设 | 已发布断言数 | 断言 DAG 节点 | 假设 DAG 节点 | 两者并集节点 | 单次耗时 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `g` | 364 | 10,178 | 8,444 | 10,180 | 74.538 秒 |
| `¬g` | 364 | 10,178 | 8,445 | 10,181 | 0.376 秒 |

这次 Jump 在冻结 IR 中检查翻译结果是否为 `Err`。标签的定义引用上游地址翻译结果。Z3 收到一个布尔假设，其内部包含约 8,400 个不同节点，且与已有断言高度重合。同规模的两侧耗时相差约 198 倍；这一测量未分解位爆破、学习子句复用及搜索顺序各占多少。它用于解释查询输入，与生产候选的性能对照分开计算。[冻结 IR][ir] · [探针日志][probe]

## 历史数据复核

按各日志最后一份 `merge_timing_summary` 复算。表中秒数为各线程已返回调用的累计时间。`wall_seconds` 包含取模型，单独核对 `smt_seconds` 后占比也相同到一位小数。右两列按 `probe_query_event` 的 `purpose=branch_feasibility` 和冻结 IR 源位置分别累加。[复算输出][history] · [统计脚本][audit]

| LOAD 预算 | 区域外 / 全部 SMT 墙钟秒 | 占比 | 区域外查询数 / 单次最高 | `translateDataAddr@6` | `vmem_read_addr@149` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2400 秒 | 1949.45 / 2262.18 | 86.18% | 199 / 257.14 秒 | 10 次，1085.20 秒 | 14 次，383.85 秒 |
| 7200 秒 | 3263.78 / 3969.38 | 82.22% | 201 / 279.82 秒 | 12 次，1449.67 秒 | 14 次，865.45 秒 |

Carbon 的区域外占比成立，但该统计还包含其他站点及用途。原 Sv39 短探针中，STORE 只记录到目标位置一次返回，用时 53.242 秒，LOAD 未记录该位置的返回。原始短测无法支持“双侧合计 106 秒”。本次延长观测，两侧合计 74.913 秒。[短探针逐事件复核][history]

按同一 task 配对两根，用 `attempt_end` 和下一根 `execute_start` 的进程内时钟计算间隔。7200 秒那场的五个长根确实在约 1257–1494 秒开始执行 `vmem_read_addr@149`，这是从进程起点算的时间。其同任务前一根结束后的实际间隔为 4.91–262.31 秒。下表右列只累计相同线程、落在该间隔内的 @149 入口原生查询。[两场完整逐根明细][timeline]

| task | 7200 秒场 @6 开始 → 结束 | @149 开始 | 两根间隔 | 间隔内 @149 查询 |
| ---: | ---: | ---: | ---: | ---: |
| 274 | 1024.71 → 1251.72 | 1256.63 | 4.91 | 4.30 |
| 275 | 1074.46 → 1290.36 | 1451.56 | 161.20 | 160.61 |
| 276 | 710.10 → 730.27 | 732.08 | 1.81 | 1.35 |
| 277 | 958.44 → 1181.83 | 1367.59 | 185.76 | 185.05 |
| 278 | 819.82 → 1038.39 | 1290.65 | 252.27 | 251.56 |
| 279 | 661.02 → 681.10 | 682.54 | 1.44 | 0.93 |
| 280 | 999.70 → 1231.64 | 1493.95 | 262.31 | 261.64 |

## 验收边界和复核

夹具使用 `cargo test --offline --locked -j 12 -p isla-lib --release --lib skip_entry_check_contract -- --nocapture`。候选和夹具的 `cargo fmt --all -- --check`、`git diff --check` 通过。两份补丁从基线可分别应用，先应用夹具即可复现红测，再应用候选复现外部差异。生产树保留 `e900dacf`。此次未生成新 IR。[基线红测][red] · [候选汇总测试][candidate] · [夹具][fixture] · [生产差异][patch]

发现契约变化后，依简报停止。LOAD 600 秒、STORE 400 秒候选对照、完整 DAG 与整指令路径数比较、isla-lib 和 isla 全套、Sail I1–I6 与路径合并夹具、区域臂组、MRET 均未执行。现有数字不足以签收区域外 SMT 降至十分之一。若另行立项，保守选项是保留入口可行性证明，优先复用同一前提下已有的证明；继续尝试延迟查询，则需同时解决正常死臂的可观察事件和 Force 退出前的可行性判定。[简报](brief-skip-entry-check.md)

[matrix]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/fixture-results.tsv
[patch]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/rejected-entry.patch
[fixture]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/fixture.patch
[red]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/red.log
[candidate]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/candidate.log
[base-trace]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/base-trace.log
[skip-trace]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/skip-trace.log
[fallback]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/skip-fallback.log
[force]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/skip-force.log
[argv]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/sv39-size/argv.json
[probe]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/sv39-size/raw.log
[size-src]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/query-size.cpp
[history]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/history.txt
[audit]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/audit-logs.py
[timeline]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/timeline.txt
[samples]: ../../../../../.worktree/isla-skip-entry-check-20261125/src/isarch/samples.rs
[exec]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/executor.rs
[dedup]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/smt/dedup.rs
[solver]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/smt.rs
[ir]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir

## 保持契约的提速

**在同一条 Sv39 `sd x5,0(x6)` 上，保留入口正反两侧的可行性判定，把两次检查的合计耗时从 76.892 秒降到至多 0.551 秒，至少提速 139 倍。** 慢侧的答案是 SAT。最近一份模型不能证明这一侧，更早的一份可以。候选复用现有的四份见证池，每次先验证完整前提和当前分支条件，再决定是否需要原生求解。生产改动留在 Isla `e900dacf` 的独立工作树，未加配置项，未提交。[基线现场][kc-fix-base] · [候选现场][kc-fix-entry] · [生产实现][kc-witness]

完整 LOAD／STORE 的限时实验给出了另一项结果。区域外原生 SMT 的累计秒数分别降至基线的 1/40.50、1/42.80，但结束的根也分别从 46 降到 31、从 28 降到 22。四场均未发布整条指令的 DAG，无法据此认定端到端提速或核对这两条整指令的最终路径数。[四场汇总][kc-full]

### 定点验收

两次均用 `e900dacf` 的发布构建、本机 `-T 64`、同一冻结 IR、同一 Sv39 配置和指令编码 `0x00533023`。取 task 275、同一线程、同一探针时钟，从 `translateAddrWithPBMT@13` 的 `region_commit` 量到 `translateDataAddr@6` 的 `execute_start`。两次运行的调用实例均为 554 → 553。候选的间隔包含两侧见证求值和引擎开销，因此给出了入口总耗时的上界。[基线命令][kc-fix-base-args] · [候选命令][kc-fix-entry-args]

| 版本 | 前根提交（秒） | 后根入场（秒） | 间隔（秒） | 区间内原生分支检查 |
| --- | ---: | ---: | ---: | --- |
| 基线 | 140.432095 | 250.443349 | 110.011254 | 两次，54.498893 + 22.393577 = 76.892470 秒 |
| 候选 | 346.370174 | 346.920813 | 0.550639 | 0 次 |

两根间隔缩短约 200 倍。用更保守的基线两次原生耗时除以候选区间上界，得到 139.64 倍。候选从进程启动到目标根入场实际晚了 96.48 秒。短窗定点和并行诊断最初分别给 180／200、240／260 秒（程序／外限），未拿到完整目标记录；扩大到 600／625 秒后，取到目标即提前收尾。[定点停止记录][kc-stop-base] · [候选停止记录][kc-stop-entry]

### 慢侧的结果和求解器状态

Sv39 的 `sd x5,0(x6)` 在 `translateDataAddr@6` 上两侧均为 SAT。两侧各自取得含 162 个常量解释的模型，模型把对应假设求值为真。Carbon 原探针二进制在 T64 重放的 FFI 检查分别用时 53.964、0.315 秒。第一侧新增 2,697,957 次决策、6,112 次冲突、278,386,856 次传播和 45 次重启；第二侧只新增 14,153 次决策、4 次冲突和 997,517 次传播。第一侧的耗时花在寻找满足赋值。上一轮 74.538 / 0.376 秒是另一场实测。[现场日志][kc-capture] · [统计差值][kc-strategies]

`--tastic default` 在本版本调用 `Z3_mk_solver`，未显式给 seed 就沿用 Z3 缺省参数。顶层 `branch_feasibility` 是执行器的查询用途标签，基线走 `check_sat_with` 的 General 策略。这条无浮点快照请求的路径直接在主 Solver 上用假设求解。内层推演的 BranchFeasibility 另有复杂度判据，不能拿它解释这里的调用。现场两侧的 Context、Solver 地址相同；第一侧的 `num-checks` 已从 10 增到 11。前一次同 Solver 的 SAT 见证所在前提有 74 条断言，这 74 条都还在当前的 364 条中。@13 提交过程另有独立错误叶求解器，其局部假设与学习状态不能直接并入主 Solver。[调用代码][kc-query] · [模型与公共断言记录][kc-bank]

### 四种办法的实测

- **双侧并行。** 在 `e900dacf` 的诊断副本里，从真实入口冻结一次检查点，两个线程各自在私有 Context 中调用 P-G 的 `ArmReplay::restore`，然后同时查询两侧。每个 worker 首次恢复 30,981 个事件，正反侧分别用时 1.233、1.630 秒；同一检查点原样热恢复只用约 3.0、2.4 微秒。原生查询分别用时 189.91、140.88 秒，含准备的双侧墙钟为 **191.39 秒**。先完成的一侧为 SAT，不能判定另一侧。若先得到一侧 UNSAT，只有已经证明**当前完整前提非空**，才能在逻辑上推出另一侧 SAT；前提本身不可满足时，两侧都可能 UNSAT。需要模型或传播中断错误的接口还要分别处理。本轮未实施取消逻辑。[P-G 现场][kc-pg] · [诊断补丁][kc-pg-patch]
- **多份见证。** 在另一场 `e900dacf` 原生执行上保留最近八份真实 SAT 模型，逐份复制，重新求值所有已发布断言和目标。在两次真正的入口查询上，最近一份模型的命中率为 0/2；把搜索扩到倒数第二份，命中率为 **2/2**。在慢侧，最近两份分别花 0.442、0.528 秒，两份都满足前提，只有第二份满足目标；在反侧分别花 1.014、0.812 秒。没有拦截原答案，同场两次原生检查仍用 74.322、0.956 秒。第三个捕获到的同源位置查询是出口义务，原生答案 UNSAT；旧模型使目标为假只能算未命中。[八份见证的逐次记录][kc-bank] · [第三次查询及用途][kc-capture]
- **原生增量。** 独立 CLI 在同一 Solver 中装入一次 364 条断言，依次 `push / assert / check / pop`，两个方向都取模型验证。先查正侧实得 78.27 + 0.46 = 78.73 秒；先查反侧为 61.48 + 1.52 = 63.00 秒。第二次查询确实可以受益于前一次搜索，但交换次序或重新写一次 push/pop 均未达到十分之一。[先正侧][kc-inc0] · [先反侧][kc-inc1]
- **tactic 和参数。** 独立 Z3 CLI 使用同版 Z3 5.4.0 和真实断言、假设；每格独立进程。下表单位为秒，计时从解析结束后发送 check 起算。每次求解预算 30 秒，包装预算 73 秒；首轮足以排除耗时超过 5.4 秒的方案。SAT 格另对返回模型求值，核对目标为真；错误和超限均单列。Z3 的 SMT-LIB 打印器曾把枚举 sort 的声明和引用拼成不同名字，同时让枚举零构造子与内存数组同名。重放器仅按声明的 sort 和相等运算两端类型消歧，逐项确认仍有 364 条前提。原始解析报错的运行作废。[重放脚本][kc-cli] · [原始解析错误][kc-parse] · [数据表][kc-strategies]

| 策略 | 正侧，现场 SAT | 反侧，现场 SAT | 出口义务，现场 UNSAT |
| --- | ---: | ---: | ---: |
| 默认，check-sat-assuming | 超限 30.00 | 超限 30.00 | 1.96 |
| 默认，新 Solver，直接 assert | 超限 30.59 | 超限 30.27 | 1.75 |
| smt.random_seed=7 | 超限 30.00 | 超限 30.00 | 1.61 |
| sat.phase=always_true | 超限 30.00 | 超限 30.00 | 1.52 |
| smt.arith.solver=2 | 超限 30.00 | 超限 30.00 | 2.13 |
| qfbv | 超限 30.52 | 超限 30.28 | 0.10 |
| simplify、propagate-values、solve-eqs、bit-blast、sat | Unknown 23.46 | canceled 30.00 | 4.89 |
| qfaufbv | 超限 30.43 | 超限 30.73 | 0.10 |
| smt | 超限 30.45 | 超限 30.27 | 1.29 |
| simplify、propagate-values、solve-eqs、smt | 超限 30.37 | 超限 30.64 | 1.72 |
| 默认，单次 push/assert/check | 超限 31.35 | 超限 31.00 | 1.09 |
| 先消去枚举（dt2bv），再 qfaufbv | 11.44 | 14.51 | 未测 |
| dt2bv、bvarray2uf、ackermannize_bv，再 qfbv | 14.22 | 9.08 | 未测 |
| sls-smt | 外限，无答案 | 0.21 | 未测 |
| 预处理加 ctx-simplify，再 smt | 超限 30.00 | 超限 30.00 | 未测 |

### 生产实现与契约

顶层、非推演的分支进入 `EntryBranchFeasibility`，范围包括区域入口前的普通 Jump 检查。它沿用 General 的快照选择和查询标签。顶层原生 SAT 返回的模型保存在当前 Solver 的四份见证池里；命中时，把通过核验的模型供后续取值。每一侧都核验当前 Solver 的全部已发布断言、缓冲条件和这一侧的假设。遇到模型不适用或求值不确定，就沿原路径求解，保留原有 UNSAT、Unknown 和错误处理。只对得到正面见证的一侧直接返回 SAT。执行器的分叉、入口后的推演、Force 判退和出口认证仍沿原控制流执行。[入口路由][dedup] · [保留模型][solver] · [逐项求值][kc-witness]

先写双极性夹具。基线两侧可达、取值正确，但重复进了两次原生求解，触发红测。候选在增加断言后仍能分别取出满足各自极性和新前提的模型，原生次数为零；再加约束排除真臂，旧真侧模型失效，查询返回 UNSAT。上一轮触发停止的执行器夹具也用本轮契约重跑，覆盖两臂可达、普通回退、死臂读迹和 Force 零步预算。结果与基线一致，单臂输入正常返回，死臂未产生额外读或合并记录。临时夹具只保留为复核补丁。[红测][kc-red] · [稳定构建绿测][kc-green] · [执行器四例][kc-prev] · [夹具补丁][kc-prev-patch]

### 完整 LOAD／STORE 短测

沿用 B-retry 的冻结 IR、配置及环境，本机 `-T 64`、不限核。LOAD 的探索观测窗／外限为 600／625 秒，STORE 为 400／425 秒，原命令每路径限时 3600 秒。表中 SMT 秒数为最后一份完整 `merge_timing_summary` 里各线程**已返回原生调用**的累计墙钟，可超过进程运行时间。见证求值、尚未返回的调用和两个快照之间的进展均未计入这两列。根数按截至停止的完整事件统计，不限于该份快照。[复验参数与停止方式][kc-full-cmd] · [统计脚本][kc-full-script]

| 指令、版本 | 快照 | 区域外／全部原生 SMT（秒） | 区域外占比 | 区域外／全部查询次数 | 根开始／结束 | 结束结果 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| LOAD 基线 | 35 | 2042.877 / 2276.297 | 89.75% | 183 / 2887 | 51 / 46 | 46 成功 |
| LOAD 候选 | 15 | 50.442 / 72.942 | 69.15% | 122 / 134 | 38 / 31 | 31 成功 |
| STORE 基线 | 26 | 705.713 / 744.546 | 94.78% | 108 / 1431 | 30 / 28 | 27 成功、1 判退 |
| STORE 候选 | 8 | 16.488 / 26.444 | 62.35% | 71 / 82 | 26 / 22 | 22 成功 |

LOAD 基线按同一 task 配对，`translateDataAddr@6` 结束到 `vmem_read_addr@149` 入场，task 276、279、278、275 分别间隔 **51.37、80.18、31.91、9.26 秒**。STORE 基线的 task 276 完成 `@6` 后，在 `vmem_write_addr@106` 判退。候选两个窗口均未到 `@6`，无法给出这段间隔的候选值。候选 STORE 停止时日志末行只写了 28 个字符；逐根表使用此前的完整事件。四场均无终止路径发布记录。共享机负载可能影响计时，四个快照对应的执行进度也不同。[LOAD 基线逐根表][kc-tlb] · [LOAD 候选逐根表][kc-tlc] · [STORE 基线逐根表][kc-tsb] · [STORE 候选逐根表][kc-tsc]

### 回归和导出物对照

| 范围 | 结果 |
| --- | --- |
| `isla-lib` release | 基线 1424 通过、25 忽略，候选增加一例后 **1425 通过、25 忽略**。仅排除已知的 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。最终使用同一生产代码的 release 测试二进制，另过滤已单独执行的临时契约夹具，故日志显示 2 filtered。此前全库一次触发 Force 测试的 10 秒子进程限时，原样单项 0.05 秒通过，最终全库亦通过。[基线][kc-libbase] · [首次全库][kc-libfirst] · [单项复跑][kc-force] · [最终全库][kc-lib] |
| isla 与 isarch | 基线和候选的 release 套件均为 303 + 26 通过。[基线][kc-islabase] · [候选][kc-isla] |
| 区域臂、路径合并夹具 | 候选区域臂 29 通过、1 忽略；路径合并的 JSON 语义夹具 5 通过。[区域臂][kc-arms] · [路径合并][kc-pathmerge] |
| Sail I1–I6 | B64 的 off、recursive、flat 三种模式各跑六例。两个版本各 18 项通过，18 份导出路径 JSON 逐文件解析后全等。I1 至 I6 的 off 路径数为 3、5、4、4、3、2，recursive 与 flat 均为 2、2、2、3、2、1。[基线][kc-sail-base] · [候选][kc-sail] · [逐项核对][kc-compare] |
| 样本导出和验收 | 缓存求解后导出样本并重新检查、恢复 STORE 写后态并认证 corpus、两种缓存编码恢复带守卫的写入后经 judge 验收，均在候选 isla 套件中通过。未完成的整配置 LOAD／STORE 没有最终样本可供逐项比对。[样本与 judge 回归][kc-isla] |
| MRET 普通导出 | 两侧均有 2 条路径；`summary`、`diagnostics`、`gen`、`state-domain` 全等。候选最初用 30／45 秒遇到外限，90／120 秒重跑成功。整份 JSON 唯一差异为来源记录中的路径限时参数 30s／90s。[基线结果][kc-mret-base] · [候选结果][kc-mret] · [逐字段核对][kc-compare] |
| MRET 持久化缓存 | 两侧首次均已认证 2 条正常路径，240 秒外限未等到完整发布。以同样的每路径 90 秒、外限 600 秒重跑，两侧退出均为 0，各写出 2 条正常路径、5 段，分支次数均为 1，两条路径分别带 0、5 条合并记录。`paths.json` 和 `segments.json` 均仅批次号不同；manifest 另外只差二进制路径、哈希及命令的程序路径。路径签名、顺序、内容、认证和完整性字段逐项相等。[基线发布][kc-cacheb] · [候选发布][kc-cachec] · [差异字段][kc-compare] |

已运行 `cargo fmt --all -- --check` 和 `git diff --check`。冻结 IR 通过工作树中忽略的 `rv64d.ir` 链接供测试读取，诊断用 P-G 双线程补丁和临时契约夹具均已撤出生产源码。见证实现及永久红测共改动五个 Rust 文件。[新增测试][kc-test] · [冻结 IR][ir]

[kc-fix-base]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-baseline-long/raw.log
[kc-fix-entry]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-entry-long/raw.log
[kc-fix-base-args]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-baseline-long/argv.json
[kc-fix-entry-args]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-entry-long/argv.json
[kc-witness]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/smt/witness_shadow.rs
[kc-query]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/smt/query.rs
[kc-stop-base]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-baseline-long/exit.json
[kc-stop-entry]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/fixed-entry-long/exit.json
[kc-capture]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/capture/raw.log
[kc-strategies]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/strategy-table.txt
[kc-pg]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/pg-long/raw.log
[kc-pg-patch]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/pg-diagnostic.patch
[kc-bank]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/bank/raw.log
[kc-inc0]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/incremental-0.jsonl
[kc-inc1]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/incremental-1.jsonl
[kc-cli]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/replay.py
[kc-parse]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/raw-parse.log
[kc-red]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/red.log
[kc-green]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-stable.log
[kc-prev]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/previous-contract.log
[kc-prev-patch]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-contract-fixture.patch
[kc-full]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/full-results-final.txt
[kc-full-cmd]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/full.py
[kc-full-script]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/full-results.py
[kc-tlb]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/baseline-load/roots.tsv
[kc-tlc]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-load/roots.tsv
[kc-tsb]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/baseline-store/roots.tsv
[kc-tsc]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-store/roots.tsv
[kc-libbase]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/lib.log
[kc-libfirst]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-lib-stable.log
[kc-force]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/force-retry.log
[kc-lib]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-lib-exact.log
[kc-islabase]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/isla.log
[kc-isla]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-isla.log
[kc-arms]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-arms.log
[kc-pathmerge]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/path-merge-fixtures.log
[kc-sail-base]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/sail-retry.log
[kc-sail]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-sail.log
[kc-compare]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/contract-comparison.json
[kc-mret-base]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/mret/output/rv64_zMRET.json
[kc-mret]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-mret-retry/output/rv64_zMRET.json
[kc-cacheb]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/base-long-cache/raw.log
[kc-cachec]: ../../../../../.worktree/isla-skip-entry-check-20261125/artifacts/keep-contract/entry-long-cache/raw.log
[kc-test]: ../../../../../.worktree/isla-skip-entry-check-20261125/isla-lib/src/smt/dedup/tests.rs
