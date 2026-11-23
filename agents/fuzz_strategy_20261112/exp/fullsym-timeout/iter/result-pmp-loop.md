# `pmpCheck` 循环记录收束候选（2026-11-22）

## 结论

`pmpCheck@80` 的增长来自逐轮区域记录历史，而不是 `logical_frontiers=2` 本身失效。
两个逻辑前沿仍各自携带此前轮次的完整 `region_merge_records` 后缀；在下一轮的 `finish_region` 和退出前沿折叠中，该后缀继续接回，因而 returned／continuation records 随轮数增长。

候选在默认关闭的 `execution_limits.path_merge.prefix_compact` 下，将满足条件的已完成只读循环后缀汇总为一条根记录。LOAD T64 的 600 秒同口径对照中，最后一个 `pmpCheck@80` 事件从 `127,832/122,697` 条 returned／continuation records 降至 `511/511`，峰值 RSS 从 21.13 GiB 降至 19.03 GiB（约 10.0%）。STORE 300 秒中为 `120,832/82,781` 降至 `384/384`，但 RSS 仅从 10.18 GiB 降至 10.10 GiB。

这只证明运行时记录历史收束，不能证明整条 clause 已更快或已语义签收：两侧的最大区域／事务深度相同，LOAD 的完成区域数略少，且所有窗口均在程序限时前主动停止，未产出完整 DAG 或可用样本供 `--check-samples`／judge 复验。因此开关保持默认关闭，未提交或合入。

## 范围与实现

- 工作树：`.worktree/isla-pmp-loop-20261122`，分支 `perf/pmp-loop-20261122`，起点 `isarch@75390184`。
- 只改该工作树的 `isla-lib`；未改模型、IR、默认配置、`partial_commit_solver_unknown`，也未执行 Git 写操作。
- 新增 `MergeHistory::replace_suffix_with_root`（[merge_history.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/merge_history.rs#L124)），只替换指定后缀，保留此前共享前缀。
- `compact_completed_loop_history`（[region_merge.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_merge.rs#L1592)）把后缀的 `value_symbols`、`input_symbols`、单臂读取和访存读取合并进最后的根记录，再删除逐轮记录组织。
- 调用点在一次循环迭代成功汇合之后（[region_merge.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_merge.rs#L1901) 与 [#L1957](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_merge.rs#L1957)）。适用条件为：开关开启、循环体无寄存器写入、当前事务无内存写入、单一退出脊柱和原有迭代收束条件均成立。
- 守卫定义、状态 ITE、执行迹和事务本身没有删除。源码注释也明确该限制；因此该候选不尝试把有架构写入或内存写入的循环强行压缩。

## 增长机制

每轮的具体行为如下。

1. `finish_prepared_region` 以当前帧已有记录数为前缀，给新增臂的根记录挂父记录，再把合并结果记录追加到帧（[region_engine.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_engine.rs#L487)–[#L567](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_engine.rs#L487)）。它保留历史前缀，不能自行判断循环的旧轮次可释放。
2. `fold_prepared_exit_frontiers` 把累计退出和新退出一同交给 `finish_prepared_region`；它只为重复 ID 改名并把累计 ID 集继续扩展（[region_merge.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_merge.rs#L1502)–[#L1565](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/region_merge.rs#L1502)）。所以退出前沿的记录后缀是累计的。
3. `loop_iteration_fold` 的 `logical_frontiers=2` 只说明有“累计退出”和“继续”两条逻辑前沿，不限制各自历史向量的长度。两条前沿都能携带前几轮记录，故 2 个前沿仍能出现十万条记录。
4. 原有 `solver.compact_region_query_prefix()` 仅压缩辅助查询器的逻辑前提，且不改执行 solver／执行迹（[query.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/smt/query.rs#L836)）；它不会回收 `LocalFrame.region_merge_records`。
5. 新逻辑仅在成功汇合后汇总这段后缀，保留所有为后续状态、守卫和读取验证所需的载荷。`region_arrivals` 在该路径进入下一轮前已经消费；新的压缩不触碰仍在执行的 arrival 或事务层。

红测中，原实现 N=4 的最终记录数为 11、N=16 为 137；打开候选后两者相等，且 N=16 与关闭合并的返回关系等价。夹具的终态事务深度为零；执行迹必须保留逐轮事件，故不能以“终态 trace 事件数恒定”作为正确断言。真实探针也显示最大区域／事务深度未下降，见下节限制。

## 验证

已运行：

- `cargo fmt`
- `cargo test -p isla-lib loop_iteration_frontiers_keep_constant_history_after_each_round -- --nocapture`：通过；开启候选时 N=4／N=16 记录数相等，N=16 与未合并路径的返回关系等价。
- `cargo test -p isla-lib loop -- --test-threads=1`：52 通过、1 忽略。
- `cargo test -p isla-lib merge_diagnostics -- --test-threads=1`：8 通过。
- `cargo test -p isla-lib region -- --test-threads=1`：执行中未观察到失败，但收集端截断了完整尾部；不把它记为独立 PASS。
- `cargo build --release --bin isarch`：成功；候选探针使用该产物。
- `git diff --check`：通过。

新增测试位于 [region_loop_segment_tests.rs](../../../../../.worktree/isla-pmp-loop-20261122/isla-lib/src/executor/tests/region_loop_segment_tests.rs#L497)。它隔离进程级配置，构造每轮一符号分叉、含 exit／continue 汇合且无架构写入的循环，比较 N=4、N=16 和未合并执行的返回关系。

## T64 对照探针

输入为既有全符号 `B-retry`、`rv64d.ir`；两侧均为 `-T 64`、`PATH_LIMIT=3600`、`public-Super-Server`，基线用既有二进制，候选用本次 release 二进制并仅设 `prefix_compact = true`。180 秒／600 秒 LOAD 的外限为 300／720 秒，300 秒 STORE 外限为 360 秒；600 秒 LOAD 的 RSS 限额为 128 GiB，其余为 64 GiB。运行均由 `append_queue.py --batch` 提交。

| clause／程序限时 | 指标 | 基线 | 候选 | 解释 |
| --- | --- | ---: | ---: | --- |
| LOAD／180 秒 | 峰值 RSS | 9.28 GiB | 8.66 GiB | 下降 6.7% |
|  | 在途／完成区域 | 82／22,207 | 75／21,615 | 在途较少；完成数也少，不能称吞吐提升 |
|  | 最后 records（返回／继续） | 81,547／81,560 | 379／379 | 记录收束 |
| LOAD／600 秒 | 峰值 RSS | 21.13 GiB | 19.03 GiB | 下降 10.0% |
|  | 在途／完成区域 | 125／33,756 | 118／32,361 | 根成功数均为 31；完成数候选少 4.1% |
|  | 最后 records（返回／继续） | 127,832／122,697 | 511／511 | 记录收束 |
| STORE／300 秒 | 峰值 RSS | 10.18 GiB | 10.10 GiB | 下降 0.7% |
|  | 在途／完成区域 | 56／17,968 | 56／17,968 | 根成功数均为 22 |
|  | 最后 records（返回／继续） | 120,832／82,781 | 384／384 | 记录收束 |

三组均无 OOM、panic、执行错误或路径超时；都因预期的程序限时发送 SIGTERM，未产生完整 DAG。`merge_inflight` 诊断本版本没有区域深度字段，故不能伪造“深度分布”；改以 `region_depth_summary` 记录：180 秒 LOAD 两侧均为 `max_depth=16`、`max_transaction_depth=30`，600 秒 LOAD 两侧均为 20／38，300 秒 STORE 两侧均为 20／38。候选只收束记录历史，尚未收束活跃区域或事务嵌套。

调度器 `results.jsonl` 已记录 180 秒 LOAD、600 秒基线 LOAD、两项 STORE 为 `finished`。600 秒候选 LOAD 的运行本体已由本地 `summary.json` 和客户端日志确认正常按程序限时退出（603.00 秒、19.03 GiB），但其 scheduler proxy 未追加结果后仍在无子进程轮询。确认实际 `isarch` 已退出后先发 SIGTERM，6 秒后仍空转，遂只对这个无子进程的包装进程发 SIGKILL 回收；随后 scheduler 写入 `return_code=125`、`outcome=unknown`、`execution_confirmed=false` 的基础设施错误条目。故该窗口的运行结论只依赖保留的原始日志、本地摘要和客户端日志，不能作为 scheduler 已确认退出的证据。

原始证据目录：

- [180 秒 LOAD 基线](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/baseline/B-retry/)
- [180 秒 LOAD 候选](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/candidate/B-retry/)
- [600 秒 LOAD 基线](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/baseline-600/B-retry/)
- [600 秒 LOAD 候选](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/candidate-600/B-retry/)
- [300 秒 STORE 基线](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/baseline-store-300/B-retry/)
- [300 秒 STORE 候选](../../../../../.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122/candidate-store-300/B-retry/)

## 结论边界与后续

候选解决了本简报已定位的“循环记录持续挂接”问题，并在真实 LOAD／STORE 中重现了常数级记录数；但它没有证明嵌套区域／事务层已随迭代收束，也没有产生可 judge 的完整样本。保守决定是保持开关默认关闭、不扩大适用范围、不合并。下一步若继续，应先为活跃区域／事务层增加独立且不改变执行迹的计数，再在有完整缓存时进行同输入的 `--check-samples` 或 judge 语义签收。
