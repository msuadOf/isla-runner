# 把三个性能候选分支依次并入最新 isarch 并提交

在 Isla 仓库新建工作树 `.worktree/isla-candidates-20261119`（分支 `perf/candidates-20261119`，基于 isarch，当前 `6cdce385`）。依次把下列分支并入，每个单独提交：
1. `perf/fold-const-cond-20261118`：条件恒值折叠，配置名改为 `prune_constant_branches`。
2. `perf/arm-error-leaf-20261118`：保留臂内执行错误叶子。
3. `perf/merge-concrete-values-20261118`：具体值合并。

要求：配置字段迁到 `[execution_limits.path_merge]` 新结构（旧位置报配置错误，不留兼容）；不用环境变量；代码对模型通用，无具体函数名特例；有/无 Z3 共用一套判定逻辑；不加任何数量上限；缺省行为按各候选语义决定，在报告里写明；遵守 `isla/agents/guides.md`。每个候选并入后跑：区域测试串行（`RUST_MIN_STACK=67108864`）、配置测试、`nested_merge_` property、PMP=2 judge 语义签收（用 scheduler，4090 优先）。语义签收失败或架构上有疑点时停下写明，不要强行并入。在 `result.md` 新增章节「三个候选并入」，先结论（每个候选：并入提交号、签收结果、缺省值、架构评价），再细节。中文、cargo fmt；不合入主线；不留脱离会话进程；单步 30 分钟无进展则停下。
