# 简报（只读 review）：嵌套层局部化与外层合并的行为核查

只读：不改文件、不跑 cargo、不跑 isarch。基于 isla 子模块 isarch 当前 HEAD 的源码核对（isla/isla-lib/src/executor/region_merge.rs、region_engine.rs、region_engine/join_groups.rs、executor.rs 的 separate_nested_solver_unknown 与 advance_arm/run_loop/try_region 一带、speculation.rs；相关测试在 executor/tests/nested_merge_failure_tests.rs、region_merge_tests.rs）。参考：result-partial-commit.md、result-review-capability.md 第 65 行附近、join_groups/Planner::partition。

用户要求的行为分两部分，请逐条回答“已实现 / 部分 / 未实现”，给出代码位置（文件:行号）、已有测试、缺口，并给出补齐方案：
1. **内部退化成普通片段之后，外层能否正常判断是否能合并？** 具体：嵌套区域的两臂不能合并（任一拒绝原因：未判定类、状态不兼容、结构不支持等）而退化成互补的两个普通片段后，外层区域在自己的汇合点是否仍能把这两个片段当作普通到达项继续判断（兼容性、守卫、事务/保存点、延后义务、错误叶、逻辑臂）并成功合并？哪些拒绝原因会让外层也被迫放弃（整根回滚）？partial_commit_* 开关覆盖哪些原因、不覆盖哪些？
2. **外层汇合点的排列组合是否做到“最少路径数”？** 具体：内层退化后，外层汇合点有 n 个到达项（来自内层不同片段 × 外层各臂）。外层 Planner::partition / join_groups 是否会把“在外层同一出口、状态兼容”的到达项合并成尽量少的组（例如内层 A 片段与内层 B 片段在外层出口处状态相同就并成一个）？分组是贪心还是最优？是否可能因为分组顺序产生不必要的多路径？给出一个最小反例（若有）并估计最坏路径数；评估是否需要改成更好的分组（如按状态等价类划分）。
写出 result-nested-localization-review.md（先结论后细节，含逐条表格、测试清单和建议），放在 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/。
规矩：中文；不要引入新实现；不留脱离进程。
