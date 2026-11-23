# 区域合并部分提交：设计与本轮实施范围

## 结论

第一步改为局部化**嵌套区域的 `solver_unknown`**，不是根出口认证失败。内层推演失败时只回滚内层事务，把该内层分支降级为仍在外层区域中的两个普通片段；外层继续执行并在自己的汇合点合并。新增 `execution_limits.path_merge.partial_commit_solver_unknown`，缺省关闭。根出口认证失败局部化列为第二步，不在本轮实现。

## 当前丢弃与可复用边界

目前 `try_region` 的嵌套错误在 `region_merge.rs:857-859` 向外返回，最终根事务回滚。因此内层已走过的路径条件、局部绑定、ITE、访问日志、记录和缓冲错误叶都会丢失，外层也不能合并。`RegionResult::Separate` 只局部化共同出口的状态合并失败；它和 `region_arrivals: Vec<LocalFrame>` 已能让一个外层逻辑臂携带多个到达片段。

新路径只在嵌套、拒绝原因为 `solver_unknown` 且开关开启时生效，有两个同义入口。

- 内层区域事务已建立时，先 `rollback_transaction(tx)`，帧恢复到内层分支入口；缓冲错误叶随事务撤销，不能越过回滚发布。
- 分叉可行性查询在 `try_region` 之前失败时，内层事务尚未建立。因此保留当前外层臂事务及此前状态，直接从该分叉创建片段；不能错误地回滚外层臂。

两种入口都在**当前外层逻辑臂**下创建 true／false 两个 `branch_arm` 片段，保留外层到达守卫、PC、调用栈、路径预算和访问日志。片段放入 `frame.region_arrivals` 并返回 `Separate`／`Run::Suspended`，由 `advance_region_arm` 的内部 `ReadyFragments` 工作栈继续执行，而不是调用普通 fork 的 `sink.submit`。最终外层 `finish_arrivals` 对这些片段和兄弟臂分组、合并或继续 Separate。

每新增一个片段调用已有 `charge_fragment_growth`，不新增限制（缺省仍无限）。内层回滚后，内层产生的延后义务和事务事件一同撤销；两个普通片段从内层入口重新执行，义务、读写足迹和 SMT 前缀在各自守卫下重新建立，仍由外层出口认证。不得直接提交或转移未认证义务。片段的逻辑臂以原外层臂为父，避免遗漏共享前缀；最终的记录、条件读取、DAG 和 judge 仍由现有外层汇合／发布路径生成。

`timeout` 不纳入第一步：它是同一个逐路径预算耗尽，保留预算会立即再超时，重置预算改变 `--timeout` 语义。`symbolic_value_enumeration` 等具体化／重试拒绝也暂不纳入：它们需要保留专门的重试状态和普通调度语义，不能仅按布尔分支复制帧。其他拒绝保持原根回滚。

## 数据订正与收益

`584bc535` 的 T32、3600 秒 LOAD 中，`raw.log` 只有 `solver_unknown=7`（`get_X`）与 `timeout=353`；`progress.tsv` 的在途区域从 245 升至 357。28 条到限路径中 99.75% 的回滚步数是预算耗尽时仍在途的区域展开，不是反复拒绝重跑；每步约 13 ms，SMT 仅 0.25%。所以本场 LOAD 的收益有限，但该机制针对 STORE 和其他 clause 中可高频出现的嵌套 Unknown，仍实施。

## 验收

## 实施与验证

实现加入开关的 TOML 解析和运行时快照，缺省仍为 `false`。`feasible()` 对开启开关的嵌套 `SmtError::Unknown` 也先归属为 `solver_unknown`，避免 `on_unknown=dead` 在形成片段前丢弃该路径。正常关闭开关时不改变此错误的既有处理。

新增的 `partial_commit_solver_unknown_keeps_outer_merge` 强制内层分叉可行性查询返回 Unknown。它覆盖 Recursive 和 Flat 两个组织者：开启开关后外层根记录仍提交，结果与无路径合并的三条普通路径等价，且拒绝统计恰为一次 `solver_unknown`。原根出口认证回滚测试更名为 `partial_commit_default_keeps_root_exit_rollback`，保持默认行为基线。

已执行：

- `cargo fmt`
- `cargo test -p isla-lib partial_commit_solver_unknown_keeps_outer_merge -- --nocapture`：通过。
- `cargo test -p isla-lib region -- --test-threads=1`：318 个匹配测试完成，未见失败。
- `cargo test -p isla-lib merge_diagnostics -- --test-threads=1`：8 通过。
- `cargo build -p isla --release`，以及 `target/release/isarch --help`：通过。

300 秒 LOAD 对照已在同一 Super-Server 节点顺序完成，二者都是 `-T 64`，程序限时 300 秒、脚本外限 420 秒、队列外限 450 秒。基线与开启开关都正常结束（约 305 秒），根成功数 48、在途区域 189、完成区域 62,865、正常终态 0、`solver_unknown=7`、SMT 查询 278；路径超时和求解器丢弃均为 0。开关没有改变本场结果，且开启侧 SMT 总时 150.40 秒，基线为 127.61 秒。这 7 次 Unknown 都归于 `get_X`，没有命中可局部化的嵌套分叉；因此保持缺省关闭，不扩大到 timeout、具体化或根出口认证。探针目录为 `.worktree/isla-partial-commit-20261122/artifacts-probe/`。
