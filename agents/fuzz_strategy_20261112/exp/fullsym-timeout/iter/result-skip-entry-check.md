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
