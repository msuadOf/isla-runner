# LOAD `vmem_read_addr@149` 长根耗时报告

**五个根各运行了 5,002–5,179 秒，约 55% 的时间集中在 `checked_mem_read@13` 的臂内推演。五个根内的错误叶认证和原生 Z3 分支查询均为 0 秒。** 最后一段耗时约 2,800 秒，最后一次位置更新在嵌套汇合入口，随后日志记录了 RAM 读长有限域结果，并在 `sail_mem_read@78` 报出逐路径超时。现有记录能定位这段工作，无法精确拆分汇合与有限域各耗多少。 [最终区域计时](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:325093) · [一次超时的原始记录](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:321152)

指定的 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-vmem-read-roots-analysis.md` 未能落盘，因为 `/data1` 在本会话中以只读方式挂载。完整报告在下方。调查仅解析既有产物和源码，未运行 `cargo` 或 `isarch`，未提交调度任务或 Git 变更。

## 各根的时间去向

这批使用 Isla `33d18fcc`，在 `public-Super-Server` 以 T64 运行。外层程序预算 7,200 秒，调度外限 7,500 秒，逐路径预算 3,600 秒。进程在 5,926.7 秒以码 1 退出，manifest 保留 6 条正常终态，记录 10 条执行超时。同位置的 task 276、279 分别在 134.3、129.7 秒成功，task 273 没有该位置的根记录。 [运行参数](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/argv.json) · [退出记录](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/exit.json) · [缓存 manifest](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/cache/LOAD/manifest.json)

以下每行以 `merge_root_end.elapsed_seconds` 为分母。首轮止于 `vmem_read_addr@271` 回边。后段从最后一次 `merge_inflight` 位置更新起算，起点按 `wall_seconds - sample_age_seconds` 还原。后段包含该位置更新之后的工作和超时收尾。

| task / attempt | 根墙钟（秒） | 首轮至回边 | 回边后至最后位置更新 | 最后位置更新至拒绝 |
|---|---:|---:|---:|---:|
| 274 / 65702 | 5,099.6 | 349.6（6.86%） | 1,968.2（38.60%） | 2,781.8（54.55%） |
| 275 / 65938 | 5,091.7 | 351.3（6.90%） | 1,938.3（38.07%） | 2,802.1（55.03%） |
| 277 / 65945 | 5,141.9 | 349.9（6.80%） | 1,983.6（38.58%） | 2,808.4（54.62%） |
| 278 / 64393 | 5,001.9 | 349.5（6.99%） | 1,894.4（37.87%） | 2,758.0（55.14%） |
| 280 / 65940 | 5,179.3 | 352.2（6.80%） | 2,008.6（38.78%） | 2,818.5（54.42%） |
| **合计** | **25,514.4** | **1,752.5（6.87%）** | **9,793.2（38.38%）** | **13,968.8（54.75%）** |

合计是并发根各自的墙钟之和。最终 `merge_timing_site` 扣除子区域后，`checked_mem_read@13` 独占 13,963.7 秒（54.73%），其父层 `checked_mem_read@6` 独占 0.7 秒，`vmem_read_addr@149` 根自身独占 776.2 秒（3.04%），其余嵌套区域独占 10,773.8 秒（42.23%）。这与逐根快照给出的后段占比相符。 [首轮计时](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:184481) · [在途快照](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:317324) · [最终分账](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:325093)

| 开销 | 每根可核实的秒数与占比 |
|---|---|
| 遍历与解释执行 | 首轮 `traverse` 为 **0.61–0.74 秒（约 0.01%）**，`interpreter` 为 **138.6–143.1 秒（2.72%–2.86%）**。用逐路径分账扣除根前用时，整根解释执行大类约 **2,000–2,090 秒（39%–41%）**，其中也含未单列的 Rust 工作。 |
| 合并 | 首轮 `state_merge` 为 **0.40–0.45 秒（约 0.008%）**。整根 `Merge` 粗分账约 **30–118 秒（0.5%–2.3%）**，包含守卫处理，区间来自根入口缺少同步分账快照。 |
| 错误叶、出口义务及出口认证 | 每个超时根均为 **0 秒（0%）**。失败发生在 `arm_execution`，出口义务记录为 `verification_seconds=0`，无验证结果。成功的同位置两根各有 70 次错误叶查询，查询用时分别为 **3.12 和 3.20 秒**。 |
| 原生 Z3 分支查询 | 五根各 **0 次、0 秒（0%）**。每根记录的 **27,377** 次 `branch_feasibility` 是延后查询计数。进入各根前，同一位置的两次真实分支查询合计 **15.7–156.1 秒／根**，计入逐路径预算。 |
| 有限域和表达式处理 | 首轮 `simplify` 实测 **203.0–208.9 秒（3.99%–4.07%）**，计时代码覆盖 `Z3_simplify`。整根 `SolverSetup` 粗分账约 **2,840–3,050 秒（56%–59%）**，其中还有翻译、遍历和其他求解器准备工作。有限域独占秒数和后段 `simplify` 秒数无法从本批分离。 |

表中首轮细项与整根粗分账覆盖同一段时间。`region_cost` 只在回边输出快照，五个长根各有首轮快照，第二轮没有走到下一次快照。`probe_query_event` 在约 1,458 秒触及输出上限。零查询结论由独立的 `region_progress`、最终区域计时和逐路径 SMT 分账交叉确认。本批未留 CPU 采样或调用栈。`monitor.jsonl` 只记录全程耗时、产物大小和日志进度。 [逐路径记录](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:321673) · [探针截断](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:273180) · [计时口径](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/isla-lib/src/executor/stats/region_progress.rs:256) · [监控记录](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/monitor.jsonl)

## 拒绝原因与 3,600 秒预算

`PathTimeout` 从逻辑路径首次在执行线程上运行时累计活跃墙钟。函数调用共享计时，分叉继承已用前缀，排队暂停计时。3,600 秒是协作式限时，执行器在下一条 IR 指令前的安全点检查；此前正在执行的 Rust 工作可以跨过预算。五个根入口已用约 **619–731 秒**，进入最后一段时已用约 **2,863–3,070 秒**，最终在累计 **5,621–5,888 秒**时检测到超时。该时点线程 CPU 已累计 **5,597–5,864 秒**。 [路径计时实现](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/isla-lib/src/executor/path_timing.rs:23) · [安全点检查](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/isla-lib/src/executor.rs:2358)

以 task 278 为例，最后一次位置更新在 `checked_mem_read@13` 下的 `MemoryOpResult_add_meta<b>@1 / finish_arrivals`，此时路径累计约 2,863 秒。之后约 2,758 秒跨过预算，直到 RAM 读长处理记录了 **65 个上界候选、36 个越界、暂留 4 个并登记范围义务**，才在 `sail_mem_read@78` 安全点检测到超时。其他四根顺序相同。位置探针每 256 步或在指定阶段更新，最后位置与终止之间还有 142 步，因此只能把超预算定位到这段推演，无法把整段归给某一次 `finish_arrivals` 或 `resolve_scalar`。 [在途位置](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:290628) · [读长义务与超时](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:321152) · [位置更新实现](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/isla-lib/src/executor/stats/merge_timing.rs:310)

超时先归在 `checked_mem_read@13`（`sys/mem.sail:224:6`），再经过 `checked_mem_read@6`（`sys/mem.sail:222:4`）传至 `vmem_read_addr@149`（`sys/vmem_utils.sail:183:6`）。因此统计有 **15 次区域拒绝**。每个失败根回退后的两个普通分支继承已超预算的时间，分别在 `vmem_read_addr@150` 和 `@162` 结束，共 **10 条最终路径超时**。 [区域拒绝统计](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:325230) · [一对回退分支](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:321680)

四次 `UnknownDeferredMode` 统计来自 task **276 和 279** 上的两个 `zset_X@31` 事件，Sail 位置为 `core/regs.sail:294:13–43`。每个事件在内层 `set_X@16` 与外层 `execute@807` 各记一次。该处调用 `wX_from_vector` 写 GPR，符号索引越界检查需要 `general` 查询，延后模式返回 `SmtError::DeferredQuery`。两个外层根分别用时 22.0、21.3 秒，并各自部分提交了一个已验证前缀。 [task 276](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:157845) · [task 279](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:182703) · [GPR 写入范围检查](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/isla-lib/src/executor.rs:575)

## 阶段 3 能省多少

- **`IncrementalChoiceDag` 和分层改写缓存**直接针对有限域联合推导中的重复工作，包括展开已经确定的守卫、重译前缀断言和跨臂重复化简。首轮已测得约 **200 秒／根**的表达式化简工作，可作为量级参照。若其中一半属于可复用工作，首轮约可省 **100 秒／根**。这是条件估算，日志没有化简调用点分账，无法确认其中多少由有限域产生，也无法确认后段约 2,800 秒中有多少可被阶段 3 消掉。 [阶段 3 设计](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md:224)
- **根出口约束锥切片**直接对应根外分支查询和终态认证。这五个失败根内部可直接节省的原生查询时间为 **0 秒**。仅看各根入口前同一位置的两次分支查询，可作用的已执行时间为 **15.7–156.1 秒／根**，实际省时还取决于可删除的约束及切片开销。历史报告中的 62%–81% 是其他运行窗口的数据。 [约束锥设计](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md:319) · [本批根前查询示例](/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-defchain/raw.log:163925)
- **跨过本次预算的量级**是每条路径至少减去 **2,021–2,288 秒**的已观察开销，约为对应根墙钟的 **40%–44%**，还需留出后续出口工作。能否达到这一量级，取决于最后约 2,800 秒中有限域投影、定义链处理和嵌套汇合各占多少，以及候选改动能复用多少。现有产物无法给出这一净收益或据此判断完整 DAG 的完成时间。

