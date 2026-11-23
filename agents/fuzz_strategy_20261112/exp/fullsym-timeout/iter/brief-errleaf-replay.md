# 简报：错误叶认证时反复恢复检查点（续 load-1800）
证据：result-load-1800.md。七个 LOAD 长根 635 秒前都通过 163 项出口义务验证并进入提交，1800 秒仍在提交；600–1770 秒 280 条栈中 266 条（95%）在 `publish_arm_errors → check_arm_error → from_checkpoint → replay`（region_merge.rs 约 1001 行发布循环；smt/deferred_assertions.rs 约 260 行 check_arm_error）。七根提交期间 2,240 次原生检查合计仅 6.06 秒，说明耗时全在“为每个候选错误叶恢复失败点求解器并回放事件”，不在 Z3。
目标：把错误叶认证的总成本从“每叶一次从检查点完整回放”降到可接受（目标：七根在数分钟内完成提交，或明确新的真实阻塞）。
路径（先量化再选，红测试先行）：
1. 先统计：每根错误叶数量、每叶回放的事件数、叶之间共享前缀长度（上轮已做错误叶事件前缀共享 51c8aff0，参考其数据结构）。
2. 候选方案：(a) 按叶的失败点排序，沿共享前缀增量回放（一个 Solver 往前推进并在叶处 push/pop，不再每叶重建）；(b) 同一检查点的叶分批共用一个恢复出的 Solver；(c) 对守卫可结构性判定的叶（常量/已被出口义务蕴含）跳过回放；(d) 回放时跳过与该叶守卫无关的断言（相关性切片，复用有限域的锚点依赖思路）。语义不能变：每个叶的可达性判定结果与旧实现一致，Unknown 仍按策略 panic，不丢叶。
3. 红测试：小夹具（多个共享前缀的错误叶），断言回放事件总数/重建 Solver 次数下降且判定与旧实现一致；新旧等价对照。
4. 分支 perf/errleaf-replay-20261123，工作树 .worktree/isla-errleaf-replay-20261123（基于 isarch 当前 HEAD）。LOAD 探针用 `-T 64`，600 秒起步（scheduler，public-Super-Server，RSS 64 GiB），gdb 采样；七根越过提交则继续放宽到 1800 秒。
规矩：中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果；结果写 result-errleaf-replay.md（先结论后例子）。
