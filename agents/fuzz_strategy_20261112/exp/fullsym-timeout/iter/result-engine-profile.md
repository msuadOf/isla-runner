# 延后区域的引擎开销剖析

## 结论

整场 LOAD 中“每个 IR 步约 13 ms、SMT 仅 0.25%”不是单条 IR 指令本身慢，也不是
区域反复重试：它是少数长期在途区域持续执行、合并和保留嵌套事务的累计账单。
本轮 T64 探针的 14 个活动根在 600 秒时都积累到 **26 或 28 层保存点**；每个根持有约
20 MiB frame、27 MiB 缓冲事件、9.4 MiB 事件守卫和 40.4 MiB 求解器容器的逻辑容量。
这解释了在途区域数和 RSS 一同增长。

可直接支持的首要 CPU 热点是表达式的 **翻译和化简**，不是保存点创建或 `LocalFrame`
克隆。局部逐轮计时的 10.45 秒样本中，`Ast::simplify` 为 44.01%，
`Solver::translate_exp` 为 35.29%，解释器主体为 18.11%。`StateMerge` 本身仅 0.09%，
说明 ITE 的直接拼接不是主要时间；代价在随后将累积表达式转为 Z3 AST 并化简。

“求解器设置”仍是全场的主桶之一，但本轮不能证明它是“每层都重放已断言事件”：配置已
开启 `lazy_z3_scope`，局部样本的 `replay_assert` 几乎为零。现有源码的
`transaction_assertions` 确会在实际查询时重译全部尚未发布的断言；结合每根约 27 MiB
的缓冲事件，它是应优先验证的候选，但尚不是已证实的主因。

`perf` 因内核权限拒绝，故没有伪造“前 10 个 Rust 函数的 perf 占比”。下表是现有、无源码
改动的逐轮成本计数器所能提供的前 10 个 Rust 入口；只代表带诊断的局部轮次，不能直接
替代整场无扰动 CPU 采样。

| 排名 | 计数入口 | Rust 位置 | 局部时间占比 |
| ---: | --- | --- | ---: |
| 1 | simplify | `isla-lib/src/smt.rs::Ast::simplify` | 44.01% |
| 2 | translate | `isla-lib/src/smt.rs::Solver::translate_exp` | 35.29% |
| 3 | interpreter | `isla-lib/src/executor.rs::run` | 18.11% |
| 4 | traverse | 事务事件遍历 | 2.22% |
| 5 | state_cow | `executor/stats/region_cost.rs::make_mut` | 0.18% |
| 6 | state_merge | `executor/region_merge.rs`／`region_engine.rs` 的状态合并 | 0.09% |
| 7 | release | `smt/transaction.rs::rollback_transaction` | 0.05% |
| 8 | event_buffer | `smt/transaction.rs::start_transaction_with_guard` | 0.03% |
| 9 | definitions | `smt.rs::Solver::add_internal` | 0.02% |
| 10 | frame_clone | `executor/frame.rs::LocalFrame::clone` | 0.005% |

## 三项假设的判定

1. **(a) 检查点启动或 frame 克隆直接耗尽 CPU：否定。** `savepoint` 和 `frame_clone`
   分别仅占局部样本 0.003%／0.005%，`state_cow` 也仅 0.18%。不过它们不是无影响：
   活动根的 frame 与事务缓冲很大，复制和保留的主要影响是放大常驻状态及后续表达式工作，
   而非这两个函数调用本身的直接时间。
2. **(b) ITE 合并后表达式增长使化简与哈希昂贵：支持。** `StateMerge` 很小，但
   `translate_exp + simplify` 合计 79.30%。`region_engine` 合并状态，随后求解器在
   `translate_exp` 与 `Ast::simplify` 处理累积表达式；这与“合并构造后的表达式规模”一致。
   本轮未记录 AST 节点数，故结论限于“翻译／化简是热点”，不把具体增长全归因于 ITE。
3. **(c) 每层重放已断言事件使求解器设置线性增长：部分否定，保留后续验证。** 全场
   `solver_setup` 桶确实很大，但当前 `lazy_z3_scope=true`，样本中 `replay_assert` 近零，
   不能称为每层无条件 Z3 push/assert。另一方面，`transaction_assertions` 在查询时会遍历
   `transaction_events` 并逐项 `translate_exp`，活动根已有约 27 MiB 缓冲事件，故应测量
   真正查询时的重译规模，而不是仅以保存点深度推断。

## 为什么在途区域会增长

600 秒 T64 运行的根结果为 success=48、solver_unknown=7；全层 success=62,858、
solver_unknown=7。末次 merge 计数为 started=63,054、finished=62,865、in_flight=189；
14 个根仍在执行。没有 timeout 臂，也没有负缓存命中，符合“不是反复重试”的前提。

源码允许嵌套区域继续存活：`region_merge.rs::try_region` 按当前区域再开事务；
`region_engine.rs::finish_arrivals` 在无法合为一个状态时保留 `Groups`，将片段放入
`frame.region_arrivals`；本轮 `max_merge_depth=-1`。因此内层成功并不意味着根退出：根须等
待这些片段到同一出口，期间各层保存点、事件和 guard 都继续保留。末次内存快照的 14 个
根每个深度为 26 或 28，正是这个累积机制的直接证据。

## 探针、限制和证据

- 首个 180 秒 T32 的 `perf` 包装任务在 0.47 秒即被权限拒绝；同预算的无 perf 降级
  T32 探针实际运行 182.56 秒后由程序限时停止，峰值 16.27 GiB。之后用户要求新探针
  统一 T64，故 600 秒探针使用 `-T 64`、64 cores。
- T64 运行使用 Isla `584bc535`、同一 `rv64d.ir`、`--timeout 3600s`、程序限时 600 秒、
  scheduler 外限 660 秒、`public-Super-Server`、64 GiB 单任务 RSS 上限。实际墙钟
  604.09 秒，峰值 35.38 GiB，程序限时正常收尾；scheduler 记录执行确认且外限未触发。
- `perf --version` 可执行，但 `/proc/sys/kernel/perf_event_paranoid=4`；`perf record -F 99 -g`
  返回“Failure to open any events”。未修改内核权限，按简报降级为 `ISLA_STATS`、
  `PATH_ACCOUNT`、merge diagnostics 与现有逐轮成本计数器。
- 降级探针本身有扰动：`PATH_ACCOUNT` 的日志序列化在最长路径中平均占 207.96 秒，不能把
  该项或带它的总墙钟占比当成生产成本。表中的逐轮成本只用于区分保存点、合并、翻译和化简。

原始数据位于
[`artifacts-engine-profile-600s-t64-20261122`](../../../../../.worktree/isla-slice-enum-20261122/artifacts-engine-profile-600s-t64-20261122/)
的 `B-retry/raw.log`、`B-retry/summary.json` 和 scheduler 的
`scheduler/runtime/daemon/run/results.jsonl`。被权限拒绝的 perf 尝试保留在
[`artifacts-engine-profile-20261122`](../../../../../.worktree/isla-slice-enum-20261122/artifacts-engine-profile-20261122/)。

## 最小改法候选（仅意见，未改源码）

1. 在 `transaction_assertions` 的查询边界缓存未变更事件前缀已翻译／化简的 AST；只翻译
   新增后缀或守卫变化部分。必须以事务回滚、声明重绑和 guard 改写为失效边界，不能跨 solver
   context 复用裸 AST。
2. 在 `try_region` 的区域准入处加入可观测、可配置的“深度 + 缓冲事件／guard 大小”上限；
   达阈值时用现有 `Separate` 路径而不是继续嵌套。先做只读计数验证门槛，不能仅凭本轮内存
   快照直接固定阈值。
3. 对合并后反复出现的 `Exp` 做事务内结构化翻译缓存，先限定在同一 solver context 与同一
   声明版本。预期减少 `translate_exp`／`simplify`，但必须验证不会改变模型引用、回滚或
   trace 顺序。

上述候选中，优先验证第 1 项；它直接对应已观测的表达式热点和大事件缓冲，且改动范围比改写
区域调度更小。
