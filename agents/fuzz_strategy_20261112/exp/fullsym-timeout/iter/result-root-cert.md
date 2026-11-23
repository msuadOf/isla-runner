# P3 根出口认证失败局部化（`root_cert_split`）

## 结论

实现已完成于隔离工作树 `.worktree/isla-root-cert-20261123`，且开关
`execution_limits.path_merge.root_cert_split` 缺省为 `false`。根区域先在最终状态
合并前保留原始到达片段；整根出口义务或候选认证返回 Unknown／反例时，按每个到达守卫
重新认证。若任一组不能认证，所有片段经既有 `Separate` 与 `publish_join_groups` 按自身守卫
继续，语义等价于不合并，未从已形成的 ITE 反向拆分。若各组均可认证，则继续现有正常合并。

这是一项正确性局部化，不是已验证的性能优化：出现失败组时，当前实现选择保守地把各组都
作为 `Separate` 发布；没有声称在同一根中同时保留“已合并成功组”和失败组的额外吞吐收益。
完整 DAG、真实 clause 收益及 judge 仍未验证。

## 工作树与实现

- 初始检查：`nested_merge_failure_tests.rs` 基线为 24,166 字节，当前为 26,414 字节；文件以
  完整测试模块结尾，`git diff --check` 通过，未截断，故没有还原测试文件。
- `PathMergeConfig`、`RegionOptions` 和 TOML 解析加入 `root_cert_split`，默认 `false`。
- `region_engine::finish_arrivals` 在 `JoinPlan` 消费原始到达片段前调用根认证分治；根外或未开
  `defer_exit_check` 时不改变原路径。
- `check_deferred_assertions_with(condition, ...)` 将待证义务限制在该到达守卫；
  `suspend_deferred_region_queries` 只临时执行真实候选查询，不改变义务作用域或事务。
- `LocalFrame::root_certification_done` 阻止已完成逐组认证的外层流程再次以整根查询覆盖结果。
- 新增 `root_cert_split_localizes_unknown_exit_obligation`：整根出口义务 Unknown、首组仍
  Unknown、另一组义务有反例时，开启开关后以 `Separate` 保留根区域记录，正常终态数与关闭
  路径合并的普通执行相同。原有默认关闭测试仍覆盖整根回放。

## 验证

- `cargo fmt`、`cargo fmt --check`：通过。
- `nested_merge_failure`：18/18 通过，其中新增根认证分治夹具通过。
- `merge_diagnostics`：8/8 通过。
- `region`：320 项中 297 通过、22 忽略、1 失败。失败为
  `smt::dedup::tests::region_util_defer_range_obligation_preserves_error_domain`：其禁用
  `defer_range_proofs` 的子进程断言期望 `Err(ExecError::Z3Unknown)`，实际不匹配。
  本轮未改该测试、范围窄化或其配置逻辑；且根分治开关在此路径缺省关闭，故不能据此归因于
  本轮实现，也不能把 `region` 全集记为 PASS。
- `cargo build --release --bin isarch`：通过；`target/release/isarch --help` 成功。

构建仍报告既有未修改位置的 unused 警告（`consumer_continuation.rs` 以及 `isarch` 的旧变量／
死代码）；本轮没有新增警告。

## 探针

未提交真实探针。daemon PID `2356845` 存活且队列支持 `nodes:["public-4090server"]`，但运行
摘要仍是重启前的 `return_code:125`；队列没有本任务可复用的根出口 `solver_unknown` 场景。
按简报，不能用无触发条件的 180 秒 `-T 64` 实验伪造对照，因此未占用 scheduler。后续只有在
同版本、同 IR／配置下取得可复用根出口 Unknown 场景后，才可按程序限时 180 秒、外限约 210 秒
提交 4090 对照。

## 未合入项

本轮未做 Git 写操作、提交或合并；主工作区已有改动未触碰。`region` 集合的上述失败需由范围
义务议题单独复现并归因后，才可把 P3 的相关回归签为全绿。
