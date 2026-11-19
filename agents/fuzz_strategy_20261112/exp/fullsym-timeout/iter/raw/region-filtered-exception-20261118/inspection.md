# 区域模型异常过滤定位

基线 `isarch@ddddefc8`。目标是让启用了模型异常过滤的区域与普通执行后过滤保留同一组路径。整合中使用 `exp/merge-all-candidates-20261118@aac06dcc`，以便用上一轮的六个合并开关复测。

- Sail 的 `throw` 将具体联合构造子写到 `current_exception`，设置 `have_exception` 和 `throw_location`，随后走异常返回。原 IR 的 `translationMode` pc 63 调用终止函数，后者构造 `Error_internal_error`，写异常槽后返回 `arbitrary`。调用者按 `have_exception` 选择异常边。独立的 `exit match`、显式 `exit` 和断言失败走各自的执行结果。
- `region_summary::function_effect_summaries` 在完整 CFG 上推导 `non_returning`。区域 CFG 把这些调用当作终止节点，并从普通区域的后支配分析移除异常边。终止调用通常仍是区域节点，实际拒绝来自 `region_merge::preflight`，位置就是调用指令。静态 `ExitsRegion`、运行时跨出区域及臂返回非挂起结果也会归入 `region_escaped`。因此只改臂结果的 match 无法触及原 IR 的首发点。
- TOML `ExecutionLimitsConfig.filter_model_exceptions` 与 CLI `--filter-model-exception`（优先于 TOML）在 `isarch_main` 生成最终 `SampleOptions`，由 `SampleSession` 传给普通终态和缓存的共同过滤函数。运行时的 `ExecutionLimits` 经 `solve_execution_limits` 和 `TaskState` 进入真实执行循环，目前没有最终采用的列表。复用这条通道及唯一的精确构造子匹配。
- 直线区域与循环工作栈均将 `Run::Dead` 交给 `commit_dead_transaction`。事务撤销本臂的定义、事件、查询义务、周期等，仅对父域断言臂守卫的否定。外层拒绝时仍可整体回滚。验收将比较返回及覆盖，并检查双死、后代、即时与延迟模式和诊断。

## 实现前收到的更正

用户明确要求在抛出时结束普通执行和区域推演中的匹配路径。执行器在完成对全局 `have_exception` 的写入后读异常槽，命中时返回 `Run::Dead`，此时未执行 `throw_location`、`arbitrary` 或调用者的异常处理。静态准入只接受能证明到达匹配 throw 的终止调用。运行时和输出回读用同一个去 zencode 后精确匹配规则。可能被 Sail 捕获的匹配异常也遵循这项更正，旧终态过滤仅处理实际到达的终态。
