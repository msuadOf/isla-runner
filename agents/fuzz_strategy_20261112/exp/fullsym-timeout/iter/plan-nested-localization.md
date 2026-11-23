# 计划：区域合并"内层失败不影响外层"（嵌套拒绝局部化）与并行度（2026-11-22）

## 动机与证据

- 现状（代码 `isla-lib/src/executor/region_merge.rs` 约 859–870 行 `if nested { Err(error) } else { Ok(RegionResult::Rejected) }`；调查见 [result-partial-commit.md](result-partial-commit.md)）：嵌套区域在臂执行阶段被拒（`solver_unknown`、符号值枚举、`symbolic_jump`、各类重试等）时，错误沿 `advance_arm` 返回父区域，一路到根，整个根事务回滚。只有汇合阶段的五类状态不兼容已局部化为 `Separate`（`nested_merge_failure_tests.rs`）。
- 用户原则（2026-11-22）：内层无法 merge 不代表外层无法 merge。内层的拒绝只应让内层降级。
- 原先返回 Err 的原因：区域内的普通分叉若走 `sink` 会让任务逃出区域。可行方案是片段留在外层区域工作栈内，以 `region_arrivals`／`Separate` 交外层汇合（`arms` 是 `Vec<Vec<帧>>`，一个臂已可有多个到达帧）。
- 整场 LOAD（Isla `584bc535`，T32，预算 3600 秒）：拒绝只有 `solver_unknown=7`（`get_X@16`）与 `timeout=353`（预算耗尽时在途区域展开，`regions_in_flight` 245→357）；28 条最终到限是 14 个根在单线程里持续深入嵌套，约 13 ms／IR 步，SMT 仅 0.25%。见 [result-full1h-attr.md](result-full1h-attr.md)。
- 线程利用：`active=14`、`queued=0`（900–3600 秒），一根区域占一个线程（[result-parallelism.md](result-parallelism.md)）。

## 阶段与顺序

| 阶段 | 内容 | 负责 | 依赖 | 状态 |
| --- | --- | --- | --- | --- |
| P0 | `get_X` 符号寄存器号的范围检查改为出口义务（消除 7 个 solver_unknown 根） | Codex（`perf/getx-defer-20261122`） | 无 | 进行中 |
| P1 | 引擎热点剖析：为何 13 ms／步、在途嵌套区域数为何持续增长（假设：事务／检查点克隆、ite 项增长、求解器设置重放） | Codex（只读 + perf 探针，`-T 64`） | 无 | 进行中 |
| P2 | **嵌套拒绝局部化**：臂执行阶段的内层拒绝（先 `solver_unknown`，再评估其他原因）只回滚内层事务，内层分支降级为区域内普通分叉，片段交外层汇合；配置开关缺省关，验证后缺省开 | Codex（`perf/partial-commit-20261122`，`result-partial-commit-impl.md`） | 无；改 `region_merge.rs`／`region_engine.rs` | 进行中（设计中） |
| P3 | 根出口认证失败局部化：`check_candidate_sat` Unknown 时分治检查各臂，通过的组仍合并，失败的组以 `Separate` 发布 | Codex | P2 合入（同改 `region_merge.rs`） | 待排期 |
| P4 | **各臂作为任务并行，汇合点会合**（用户 2026-11-22 澄清）：`if c` 分叉后 A、B 是两条路径，各占一个线程、各自求解器（由分叉点检查点回放）推演到汇合点；先到的冻结帧与新增 trace 登记到汇合表后结束，最后到达者回放其余臂的 trace，调用现有 `finish_arrivals`／`JoinPlan` 汇合并继续。不是“一条路径多个线程”。设计已出：[result-arms-as-tasks.md](result-arms-as-tasks.md)（固定 A 存活的 help-first；首个前置难点是 B 的新符号 `SymRemap` 确定性重命名；第一版仅最外层、二臂、无嵌套/错误叶/延后义务，开关缺省关） | Codex（实现待 P2、P3） | P2、P3 合入（同改 `region_merge.rs`）；翻译缓存（P1b）后回放成本复测 | 设计完成，待排期 |
| P1b | 事务断言重译缓存（剖析显示 `simplify` 44%、`translate_exp` 35%；候选1 缓存未变更事件前缀的已翻译 AST） | Codex（`perf/translate-cache-20261122`，只改 smt，不碰 region 文件） | P1 报告 [result-engine-profile.md](result-engine-profile.md) | 进行中 |
| P5 | 全 clause 回归：关/开新开关各跑 LOAD，对比回滚比例、根结果、normal 终态数；再 STORE | Codex + scheduler | P2 | 待排期 |

写同一文件的阶段（P2、P3）不并行；P0、P1 与它们并行（P0 改 `primop.rs`/`smt` 不同文件）。

## 验收口径

- P2：单元测试（内层臂触发 `solver_unknown`，外层仍合并，终态集合与全部普通分叉语义等价；延后义务和读足迹随片段带走；开关关闭时行为逐字不变）；探针（同场景关/开各一次，`-T 64`，同预算）比较 `rolled_steps/steps`、根 outcomes、normal 终态数、solver_unknown 根数。
- 不新增探索限制；片段增长走现有计数。
- 数据有效性靠 judge／`--check-samples` 语义重确认，不靠哈希。

## 未决问题

- 内层拒绝的哪些原因可以安全局部化（`symbolic_jump`、`symbolic_value_enumeration` 需要区域内普通分叉的片段怎么表示枚举候选）。
- timeout 拒绝不进第一版（逐路径预算语义，见 result-partial-commit.md 第 4 节）。
