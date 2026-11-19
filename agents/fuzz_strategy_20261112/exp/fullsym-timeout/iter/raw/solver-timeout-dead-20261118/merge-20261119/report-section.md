
### 2026-11-19 并入最新 isarch

Isla 候选最终提交为 `b5897ae9`。先把简报指定的 `80e794c8` 合进 `851544ff`，再把工作期间前进到的 `08585f92` 合进 `1587389b`。后者含平铺与递归共用的区域引擎，两种组织者的丢路径测试均通过。父仓 `85b8c7f3` 与当时的 `master@63c368af` 合并试算无冲突，保留原提交。两条候选分支均待主线合入。

A1 的重试死亡返回值、A2 的时限和模型异常、match 失败过滤均保留。终值诊断直接记录 A2 传入的实际命中限额。`on_unknown` 仍位于 `[execution_limits.solver]`。缓存沿用 schema 4 和旧 schema 3 的 JSON 读回规则。首次缓存回归发现带可选字段的有类型 manifest 无法二进制往返，`b5897ae9` 将作废字段放到 JSON manifest 顶层和 `errors` 内，保留原二进制布局。golden 格式无需变更。 [缓存红测](raw/solver-timeout-dead-20261118/merge-20261119/test-path_cache.log) · [缓存复验](raw/solver-timeout-dead-20261118/merge-20261119/retest-path_cache.log)

`cargo fmt --check` 和启用 `smt-thread-interrupt` 的 release 构建通过。区域 161 项通过、5 项忽略，嵌套失败 15 项、配置 80 项、超时策略 7 项通过。isarch 的作废退出码与缓存拒绝 2 项、策略配置 1 项、终值 2 项和缓存 8 项通过。scheduler 的 66 分类定向测试通过。 [区域](raw/solver-timeout-dead-20261118/merge-20261119/test-region_merge.log) · [配置](raw/solver-timeout-dead-20261118/merge-20261119/test-config.log) · [策略](raw/solver-timeout-dead-20261118/merge-20261119/test-solver_unknown.log) · [作废](raw/solver-timeout-dead-20261118/merge-20261119/retest-solver_timeout.log) · [最终构建](raw/solver-timeout-dead-20261118/merge-20261119/release-final.log)

PMP=2 的原 live `--judge-resident` 口径在 `1587389b` 返回 **66**，实际运行 358.67 秒。A2 把终值重解以路径剩余时间为限，其中 210 次真实求解中断触发作废并阻止进入验收求解。`model-query-timeouts` 合计 462，另 252 次在发查询前已用完路径预算。两边的限时与作废规则都照此保留。 [live 摘要](raw/solver-timeout-dead-20261118/merge-20261119/judge/live-summary.json) · [中断记录](raw/solver-timeout-dead-20261118/merge-20261119/judge/live-key-events.log) · [调度](raw/solver-timeout-dead-20261118/merge-20261119/scheduler-live-results.jsonl)

最终 `b5897ae9` 用现有 `--path-cache-only` 探索，再以 `--path-cache-read --check-samples-judge` 完成两输入判定。两步均使用 4090、T32、原 IR 和配置、逐路径 30 秒及缺省 SMT 限时，总程序／scheduler 外限 900／1000 秒。读回接口要求期望后态字段，校验输入补齐这四个字段，两个前态逐字段保持一致。合计 359.86 秒，scope 峰 4.819 GiB。323 条执行路径到限，探索 partial。schema 4 缓存重建 1773 条保留路径，SMT 超时和丢弃均为 0。读回判定返回 0，sample0 接纳 0 条，sample1 唯一接纳。物化的前后态、访存、返回值、路径签名，以及按各自顺序对齐的守卫赋值与三个已签收结果一致。有限语义门在缓存读回口径通过，原 live 口径仍会因旧 JSON 代表值的终值重解触发作废。两项实验均确认退出，OOM 为零。 [逐字段比较](raw/solver-timeout-dead-20261118/merge-20261119/cache-judge-comparison.json) · [实测命令](raw/solver-timeout-dead-20261118/merge-20261119/cache-judge-task.json) · [调度](raw/solver-timeout-dead-20261118/merge-20261119/scheduler-cache-results.jsonl)
