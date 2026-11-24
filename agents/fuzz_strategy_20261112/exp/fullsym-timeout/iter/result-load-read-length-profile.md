# LOAD 长根 RAM 读长 CPU 采样（2026-11-24）

**四个计划窗口共取得 19,606 条有效调用栈。五个长根各完成一次 RAM 读长范围检查，但 3300 秒内未观察到历史长根后段的第二次检查，因此这次仍无法分摊目标阶段约 2800 秒的开销。** 四窗实际覆盖页表遍历、TLB 更新和下一轮地址翻译。前两窗以 Z3 化简为主，后两窗的 Z3 表达式代入占比升至 47%–50%。四窗各自最热的叶函数均低于 20%。 [采样汇总][perf] · [在途位置][positions] · [历史长根分析](result-vmem-read-roots-analysis.md)

## 窗口和样本

时间从 Isla 进程启动起算。每窗请求采集 60 秒。后两窗根据 `merge_inflight` 推迟到约 2940 和 3238 秒，以尽量贴近程序限时。第三窗最后一条样本较计划上界迟 0.57 秒，表中保留实际时间。 [采样进程记录][windows] · [首窗补采记录][first-events]

| 计划范围（秒） | 实际样本范围（秒） | 有效样本数 | 五个长根的在途位置 |
| --- | ---: | ---: | --- |
| 2300–2400 | 2300.61–2360.56 | 4,492 | `pt_walk`、`check_PTE_permission` |
| 2600–2700 | 2600.91–2660.86 | 5,025 | `pt_walk`、`add_to_TLB@7` |
| 2900–3000 | 2940.62–3000.57 | 5,045 | `add_to_TLB@7/@54`、`_get_Mstatus_MPP@7` |
| 3200–3300 | 3238.68–3298.63 | 5,044 | 最快的 task 275 从 `pmpRangeMatch@6` 到 `translateDataAddr@6`，其余四根最近的位置均为 `_get_Mstatus_MPP@7` |

首窗解码报告丢失 510 条样本，占尝试采集量的 10.20%。表中分母采用成功解码的 4,492 条。其余三个计划窗口的解码日志无丢样警告。 [首窗解码日志][first-loss] · [原始采样与函数计数][perf]

## 按函数统计

表中每个单元格为样本数及占该窗有效样本的比例。调用栈内同一函数按样本去重，一条样本可以命中多行。最上方两行使用叶帧，即采样瞬间正在执行的函数及其所属库。有限域投影／切片行匹配定义链投影、候选投影、守卫投影、窄化及有限域切片等可见调用帧。 [聚合脚本][analysis] · [逐函数计数][perf]

| 统计项 | 2300 秒窗 | 2600 秒窗 | 2940 秒窗 | 3238 秒窗 |
| --- | ---: | ---: | ---: | ---: |
| 叶帧在 `libz3` | 3,787（84.31%） | 4,219（83.96%） | 3,998（79.25%） | 3,956（78.43%） |
| 最热叶函数 | `th_rewriter_cfg::get_subst` 515（11.46%） | `ast_manager::register_node_core` 766（15.24%） | 同左 968（19.19%） | 同左 716（14.20%） |
| 有限域命名空间 | 613（13.65%） | 1,588（31.60%） | 1,953（38.71%） | 2,389（47.36%） |
| 有限域投影／切片 | 70（1.56%） | 213（4.24%） | 6（0.12%） | 27（0.54%） |
| `project_finite_definition`（迭代实现及其闭包） | 0 | 2（0.04%） | 5（0.10%） | 0 |
| `translate_exp` | 2（0.04%） | 4（0.08%） | 0 | 4（0.08%） |
| `Z3_simplify` | 3,456（76.94%） | 3,133（62.35%） | 2,065（40.93%） | 2,259（44.79%） |
| `Z3_substitute` | 663（14.76%） | 1,362（27.10%） | 2,542（50.39%） | 2,352（46.63%） |
| 原生 `Z3_solver_check*` | 0 | 0 | 0 | 0 |
| Z3 搜索内部帧，未见 `Z3_solver_check*` 帧 | 0 | 0 | 0 | 0 |
| 嵌套汇合 `finish_arrivals` | 0 | 0 | 0 | 0 |
| `resolve_scalar`／`resolve_scalar_choice` | 0／0 | 0／0 | 0／0 | 0／0 |
| RAM 读长附近的 Rust `read_mem`／`read_mem_byte_count` | 0 | 0 | 0 | 0 |

按调用栈覆盖率，`Z3_simplify` 四窗均超过 30%，`Z3_substitute` 在后两窗超过 30%。叶帧占比始终最高的是具体的化简或 AST 登记函数，其中最大值为第三窗 `ast_manager::register_node_core` 的 19.19%。Isla 解释执行 `sail_mem_read` 的 IR，定位该处要结合在途日志和可见的 Rust 原语帧。许多调用栈只展开到 Z3 或 Isla 的 SMT 包装层，四窗各有 111、223、731、2,283 条最后一帧未能符号化。表中的零表示未看见对应帧，尤其无法由此给 `finish_arrivals` 的总开销估出上限。 [调用栈与符号统计][perf] · [RAM 原语对应关系](result-read-mem-bytes.md)

## 为什么错过长根后段

- 历史两小时运行中，五个长根约在启动后 622–733 秒入场。本次用根入口前的 `probe_query_event` 时间定位，入场已经推迟到约 1,027–1,333 秒。到限时，推进最快的 task 275 最近一次上报为 `translateDataAddr@6 / finish_arrivals`，32.75 万步。其余四根最近一次上报均为 `_get_Mstatus_MPP@7`，28.26 万步。历史第二次读长工作之前的最后一次位置更新在 `MemoryOpResult_add_meta<b>@1 / finish_arrivals`，37.25 万步。 [历史根入口][old-root] · [本轮根入口][new-root] · [本轮在途位置][positions] · [历史后段位置][old-tail]
- 本轮五个长根在约 1347–1572 秒各记录一次同址范围检查，上界 65 个候选、36 个越界、暂留 4 个。历史原跑在同五根中各记录了两次，计数相同。确认后段需要结合区域尝试、步数和在途位置。 [本轮范围检查][new-read] · [历史首轮检查][old-first-read] · [历史后段检查][old-last-read]
- 首窗触发条件过宽，在看到 `sail_mem_read@14` 时于 1172 秒启动。保留的额外窗口实际为 1172.70–1232.65 秒，共 9,078 条样本，其中 4,131 条（45.51%）含原生 `Z3_solver_check*`，`smt::context::bcp` 的叶帧占 37.11%。它结束在本次第一次同址范围检查记录之前，期间混有其他路径的工作。随后对同一 Isla 进程在 2300 秒补采，并以该补采结果作为表中首窗。 [提前触发记录][early] · [补采记录][first-events] · [采样汇总][perf]

在本轮 3300 秒上限内，目标后段的函数占比仍待测。若另开后续采样，针对首轮读长可用第一次范围检查前的在途位置设窗。若要取历史第二轮的样本，需要让长根推进到 37.25 万步附近，再以根内位置触发。

## 运行与退出

- 复用 `load2h-defchain` 的 Isla `33d18fcc1fbfa11951dc697dab73f1f9fc1b82d3` release 二进制、冻结 RV64D IR 和 `scenario-B-retry.toml`，复制文件逐字节一致。IR 沿用 Sail `446fb477` 与 Sail-RISC-V `2edce019` 的版本来源。保留 `-T 64`、逐路径 3600 秒以及其他求解开关。去掉 `--path-cache-write`、`--path-cache-only` 和随写出校验的 `--path-cache-format`，因此普通终态可走原有样本枚举流程，和历史缓存专用运行存在这一工作量差异。沿用 STORE 的用户态 CPU 时钟和 DWARF 调用栈，本轮采用 17 Hz、32760 字节栈快照。 [历史配置与来源](result-load-2h-bincode.md) · [实际 argv][argv] · [任务清单][task] · [采样包装器][wrapper]
- 首次提交排在 P-F/P-G 后，4090 随后仍被其他 controller 持有，因此按顺位使用 `public-Super-Server`。首跑磁盘监控的 `du` 在 I/O 拥塞时超时，包装器约 59 秒退出，scheduler 确认退出码 1。保留首跑，改用直接统计文件大小后在本机按 T64 重跑。 [首次调度][initial-run] · [首跑退出][initial-exit] · [复跑批次][batch]
- 复跑按程序／外限 3300／3400 秒执行，磁盘上限 60 GB。包装器在程序到限后终止 Isla，连同采样解码在 3302.32 秒收尾，scheduler 确认退出码 124。峰值 RSS 13.08 GiB，退出前监控到的产物峰值 1.05 GB。无缓存目录，日志未见 panic 或栈溢出。两次调度均已退出，复跑监督器、Isla、进程组和补充采样均已收尾。本轮未改源码或 `STATUS.md`，未作 Git 提交，保留 scheduler 引用文件。 [复跑退出][exit] · [资源监控][monitor] · [调度结果][result] · [进程核对][audit]

[perf]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/perf-summary.json
[positions]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/positions.jsonl
[windows]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/perf-windows.jsonl
[first-events]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/perf-2300-nominal-events.jsonl
[first-loss]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/perf-2300-nominal-decode.log
[analysis]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/summarize-perf.py
[old-root]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log#L163950
[new-root]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/raw.log#L161024
[old-tail]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log#L290628
[new-read]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/raw.log#L181669
[old-first-read]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log#L182690
[old-last-read]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log#L321152
[early]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/perf-2300-metadata.json
[argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/argv.json
[task]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/task.json
[wrapper]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/run-load.py
[initial-run]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/scheduler-run/results.jsonl
[initial-exit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/exit.json
[batch]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/batch.json
[exit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/exit.json
[monitor]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/monitor.jsonl
[result]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/scheduler-run/results.jsonl
[audit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/exit-audit.json
