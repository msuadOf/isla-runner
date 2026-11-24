# 2026-11-25 全符号 LOAD 与 STORE 两小时长跑

## 当前结论

LOAD 仍在运行。STORE 首次运行在约 729 秒因采集包装器异常提前退出，已按相同二进制、场景、节点和预算重跑。Isla `f0a1a6e8` 的 `solve-state` 收到 SIGTERM 时会补写诊断并终止进程，CLI 没有在整场到限时自动发布 partial 缓存的入口。本轮沿用 7200 秒程序限时与逐路径时限，调度外限为 7500 秒。 [简报](brief-long-test-1125.md)

## LOAD

4090／T48 上运行到程序限时。包装器在第 7200 秒发送 SIGTERM，子进程返回 `-15`，含收尾 7203.179 秒。scheduler 记录 `timeout / 124`，已确认进程组退出，scope 为 inactive，OOM 计数为 0。日志记录 6 条已检查正常终态、0 条错误叶，逐路径到限丢弃为 0（日志口径）。没有 `manifest.json`、`manifest.pending` 或 bincode 分片，无法执行读回或抽样。 [退出记录][load-exit] · [调度结果][load-scheduler] · [收尾核对][load-audit] · [计数][load-stats]

### 根时间线

共 54 个根启动，47 个成功，2 个部分提交前缀，5 个到限时在途。时间以 isarch 启动为零点，先记包装器看见起止日志的时刻，再列 isarch 报告的用时。对于在途根，用时和位置取最后一份信号快照。最近登记的 PC 会滞后，登记距退出最久达 2952 秒。 [全量根时间线][load-timeline]

| 根 | task | 开始（秒） | 结束（秒） | 用时（秒） | 结果或最近登记位置 |
| --- | ---: | ---: | ---: | ---: | --- |
| `translateDataAddr@6` | 276 | 390.7 | 408.7 | 18.1 | 成功 |
| `translateDataAddr@6` | 279 | 440.7 | 464.7 | 23.4 | 成功 |
| `vmem_read_addr@149` | 279 | 468.7 | 568.8 | 99.6 | 成功 |
| `translateDataAddr@6` | 280 | 498.7 | 592.8 | 93.9 | 成功 |
| `translateDataAddr@6` | 278 | 520.8 | 602.0 | 80.6 | 成功 |
| `translateDataAddr@6` | 277 | 530.8 | 629.1 | 99.5 | 成功 |
| `vmem_read_addr@149` | 276 | 532.8 | 643.1 | 111.5 | 成功 |
| `translateDataAddr@6` | 274 | 584.8 | 677.1 | 91.9 | 成功 |
| `translateDataAddr@6` | 275 | 598.8 | 695.1 | 96.5 | 成功 |
| `vmem_read_addr@149` | 278 | 687.1 | — | 6513.3 | 在途，`sail_mem_read@59 / instruction`，697,938 步 |
| `vmem_read_addr@149` | 280 | 841.2 | — | 6359.6 | 在途，`pmpRangeMatch@16 / finish_arrivals`，665,108 步 |
| `vmem_read_addr@149` | 274 | 883.3 | — | 6318.8 | 在途，`vmem_read_addr@201 / finish_arrivals`，371,721 步 |
| `vmem_read_addr@149` | 275 | 911.3 | — | 6290.8 | 在途，`matching_pma_bits_range@22 / finish_arrivals`，652,713 步 |
| `vmem_read_addr@149` | 277 | 929.3 | — | 6271.8 | 在途，`vmem_read_addr@201 / finish_arrivals`，371,721 步 |

### 栈与上次两小时对照

11 次 GDB 都返回 0，80 条线程栈均可识别 Isla 的 Rust 帧。43 条栈经过 `Z3_simplify`，3 条经过 `Z3_solver_check_assumptions`，0 条经过 `Z3_substitute`。2400–4800 秒的每次采样各有 5 条栈经过化简。3600 秒的代表调用链为 `Solver::combined_values → Rewrites::narrow → Z3_simplify`。这些是定时截取的栈计数。另有 24 次已返回的分支可行性检查集中在 `sys/vmem_utils.sail:126:4` 与 `183:6`，跨线程累计约 2825 秒。 [原始栈与日志][load] · [栈和查询统计][load-stats]

同为 4090／T48 的 `f3f3da2e` 上轮是 47 个根成功、6 条正常终态，`vmem_read_addr@149` 也只成功 2 个。本轮 7 个翻译根均在约 695 秒内结束，上轮最晚约 1295 秒。两个短访存根分别用 99.6 和 111.5 秒，上轮为 222.5 和 227.9 秒。尾部五根仍未结束，其中三个最新登记的步数由上轮约 37 万推进到 65–70 万，另两个最后登记在约 37 万步且记录已久。峰值 RSS 从上轮 13.67 GiB 增到本轮 26.25 GiB。本轮同时纳入多项合入与采集变化，耗时未按改动单独归因。 [上轮两小时 LOAD](result-load-2h-relaxed.md) · [本轮采样][load-monitor]

## STORE

### perf 与调用方

本机四窗均以 `cpu-clock:u`、49 Hz、DWARF 记录，命令请求 60 秒。下表的跨度为有效样本首末时间戳之差。用采样中的用户寄存器、栈字节与 ELF CFI 展开，再解析 Rust 内联帧。API 一列按整条栈是否包含该帧计数，库一列按叶帧计数。 [采集及栈文件][store] · [逐窗统计][store-perf] · [完整排名][store-ranks]

| 名义时刻（秒） | 有效样本 | 首末样本跨度（秒） | libz3 叶帧 | `Z3_solver_check_assumptions` | `Z3_simplify` | `Z3_substitute` |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 7,241 | 93.29 | 7,159（98.87%） | 6,822（94.21%） | 362（5.00%） | 0（0.00%） |
| 1800 | 11,045 | 59.64 | 10,845（98.19%） | 10,112（91.55%） | 862（7.80%） | 0（0.00%） |
| 3600 | 3,564 | 43.94 | 3,546（99.49%） | 2,740（76.88%） | 0（0.00%） | 0（0.00%） |
| 5400 | 1,946 | 39.40 | 1,801（92.55%） | 1,649（84.74%） | 141（7.25%） | 0（0.00%） |
| 合计 | 23,796 | — | 23,351（98.13%） | 21,323（89.61%） | 1,365（5.74%） | 0（0.00%） |

合计叶帧还包括 libc 298 条、isarch 129 条、glibc loader 12 条、libstdc++ 4 条和未知库 2 条。STORE 的采样主要落在带假设的可满足性检查。化简的 1365 条中，1245 条最近的业务调用方是 `ConstBinding::ast`。 [展开口径与计数][store-perf]

以下按每条样本中离叶帧最近的 Isla 帧排名。求解包装层按实际栈保留，1331 条无法恢复到 Isla 帧的样本仍计入百分比分母。 [完整排名][store-ranks]

| 排名 | Isla 调用方 | 样本 |
| ---: | --- | ---: |
| 1 | `smt::z3_timeout::timeout_Z3_solver_check_assumptions` | 20,841（87.58%） |
| 2 | `smt::const_binding::ConstBinding::ast` | 1,247（5.24%） |
| 3 | `smt::Solver<B>::z3_assert` | 116（0.49%） |
| 4 | `executor::stats::memory_stats::exp_stats` | 58（0.24%） |
| 5 | `smt::finite_domain::projection::AnchorProjection::contains_anchor` | 23（0.10%） |
| 6 | `executor::stats::region_cost::make_mut` | 15（0.06%） |
| 7 | `smt::Solver<B>::translate_exp` | 13（0.05%） |
| 8 | `executor::stats::merge_timing::write_snapshot` | 12（0.05%） |
| 9 | `smt::finite_domain::rewrites::InputDependencies::mask` | 12（0.05%） |
| 10 | `smt::no_smt::StructuralBoolCache::clear` | 12（0.05%） |
| 11 | `smt::no_smt::<impl isla_lib::smt::Ast>::structural_bool_uncached` | 11（0.05%） |
| 12 | `smt::Ast::mk_or` | 9（0.04%） |
| 13 | `smt::Solver<B>::record_check_result` | 8（0.03%） |
| 14 | `executor::region_engine::prepare_state` | 7（0.03%） |
| 15 | `smt::Ast::mk_not` | 6（0.03%） |

## 采集预检与 STORE 重跑

- 4090 首次 GDB 预检按逻辑路径查找映射，scheduler 以符号链接挂载输入，导致地址匹配失败。修正后用真实路径找到可执行映射，再按 ELF 程序头计算 PIE 加载偏移并加载调试符号。预检返回 0，已有 Rust 帧和源码行号。正式 LOAD 使用这版包装器。 [首次预检][probe-first] · [修正后的 Rust 栈][probe-stack]
- STORE 首次运行和 LOAD 相隔约 5 秒启动。第 600 秒的 perf 成功记录，但包装器内 `sudo -n chmod` 在 8 秒后抛出异常，触发清理，isarch 在 728.942 秒以 `-9` 退出，scheduler 返回 1。求解日志记录 4 条已检查正常终态。重跑保持同一生产二进制、IR、TOML、argv 和节点，权限处理移到整场退出后，并在 perf 采样窗口后单独触发 GDB。 [首次退出][store-first-exit] · [包装器异常][store-first-console] · [初次统计][store-first-summary]

## 到限行为与 partial 缓存

- `--timeout 7200s` 限制单条路径的活动墙钟时间。`--on-path-timeout dead` 允许单条路径到限后继续探索。正常执行收尾后，如果还有已判定未完成的路径，manifest 可以是 `completeness: partial`，并保存已完成的路径。 [CLI 路径限时][cli-timeout] · [CLI 路径缓存][cli-cache]
- 整场到限由实验包装器发送 SIGTERM。启用合并诊断时，`SnapshotReporter` 的处理器只登记信号，统计线程补写信号快照与内存统计，然后恢复原信号动作并重新投递。campaign 的取消后保存只适用于 fuzz 批次。 [合并诊断信号处理][signals] · [campaign 取消][campaign]
- `solve-state` 处理完探索队列和 ExecuteAs 续执行队列后，才把收集器中的路径交给缓存写入口。发布器写段和路径分片，最后用重命名发布 `manifest.json`。实现整场到限保存需要在执行器补协作停止，再让 `solve-state` 收尾流程把未处理工作登记为未完成并调用现有发布器。本轮保留现有源码。 [执行器入口][executor] · [探索收尾][explore] · [缓存入口][save] · [manifest 发布][publish]

## 受测版本与 T2 读回配置

- 两项使用 Isla `f0a1a6e83adaaff1229811866bccf825178eab3e`、Rust 1.93.1 的 release 构建（含调试符号，ELF Build ID `0b8bf5c8d1076792ae04bd6457736a9b859d0143`）。本机使用官方 Z3 `d6c9b4fbb`；4090 随任务传送同一 Z3 与构建主机的 glibc loader 及 ELF 依赖。 [构建日志][build] · [来源记录][provenance]
- 4090 的正式二进制预检读入了原样 TOML 并进入 LOAD 根探索。两项使用逐字节相同的冻结 IR 与 308 行场景配置，均复用前一场 LOAD。第 77 行为 `senvcfg = "symbolic"`，置于第 67 行的 `[symbolic_registers]` 下。配置解析校验该寄存器存在于冻结 IR，`"symbolic"` 写法由当前解析器支持。 [原始 TOML][config] · [完整逐行 TOML][numbered] · [配置解析器][config-parser] · [正式二进制预检][probe-r2] · [T2 旧探针](../../pagetable-loop/result-probe-load2h.md)
- T2 读回本轮 LOAD 的对应文件为同次构建的 `load/isarch`、`load/rv64d.ir`、原样 `load/scenario-B-retry.toml` 与已发布的 `cache/LOAD` 目录，使用 `--path-cache-read … --path-cache-encoding bin --path-cache-recompute-facts`。缓存目录须含 manifest 引用的全部分片。旧 `fuzz/main` 探针在场景解析阶段退出，尚无该二进制对 bincode 的兼容证据。 [读回选项][cli-cache] · [冻结 LOAD 目录][load]

[build]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/build.log
[provenance]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/input-provenance.txt
[config]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/scenario-B-retry.toml
[numbered]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/scenario-B-retry.numbered.txt
[load]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/
[cli-timeout]: ../../../../../.worktree/isla-long-1125-20261125/specs/isarch-cli.md#探索路径的限时与求解失败
[cli-cache]: ../../../../../.worktree/isla-long-1125-20261125/specs/isarch-cli.md#L401
[signals]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/executor/stats/merge_diagnostics.rs#L1060
[campaign]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/fuzz/campaign.rs#L195
[executor]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/executor.rs#L4049
[explore]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/exec.rs#L3046
[save]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/exec.rs#L3129
[publish]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/path_cache/publish.rs#L248
[probe-r2]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090-r2/raw.log
[config-parser]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/config.rs#L877
[probe-first]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090/stack-verify.log
[probe-stack]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090-r2/stack-verify.log
[store-first-exit]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/exit.json
[store-first-console]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/scheduler-console.log
[store-first-summary]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/run-summary.json
[load-exit]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/exit.json
[load-scheduler]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/scheduler-result.json
[load-audit]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/exit-audit.txt
[load-stats]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/run-summary.json
[load-timeline]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/root-timeline.tsv
[load-monitor]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/monitor.jsonl
[store]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store-r2/
[store-perf]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store-r2/perf-summary.json
[store-ranks]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store-r2/perf-ranks.tsv
