# 给 agy carbon 的算法设计任务（只读，不改任何文件）

你是算法设计顾问。项目：Isla（Sail IR 符号执行器）的 path merge。请读下列材料后，为两个问题各给出可落地的算法设计（数据结构、核心步骤、不变量、复杂度、边界、反例风险、与现有代码的接口），不要写代码，不要改文件，不要运行 cargo。中文，先结论后细节。

## 问题 1：错误叶认证的检查点回放成本
证据：agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-1800.md。LOAD 七个长根 635 秒前通过 163 项出口义务验证，之后 95% 的栈在 `publish_arm_errors → check_arm_error → from_checkpoint → replay`（isla/isla-lib/src/executor/region_merge.rs 约 1001 行发布循环；isla/isla-lib/src/smt/deferred_assertions.rs 约 260 行）。每个候选错误叶都要恢复该叶失败点的求解器并回放事件前缀，再检查叶守卫是否可达；原生检查只占 6 秒，回放占几乎全部时间。错误叶事件前缀共享（提交 51c8aff0）已做过一轮。请设计：如何让 N 个共享长前缀的错误叶的总认证成本从 N×前缀长度降下来，同时保持每叶判定与旧实现等价、Unknown 不丢叶。

## 问题 2：循环逐轮合并与历史释放（P-F）
读 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-pmp.md（第 14、15、30、34、76、77 行）与 result-review-capability.md（C 节、第 94 行）。pmpCheck 是 64 项只读“首个匹配即返回”的 foreach；现有滚动折叠（region_merge.rs `loop_iteration_fold`、`MergeHistory::replace_suffix_with_root`）只覆盖特定形状，已完成轮次的历史（逻辑臂、exit_ids、记录载荷、事务事件）仍随轮数增长 Θ(N²)。请设计：(a) 一个能覆盖退出极性反转、嵌套分叉、寄存器写、版本化 RAM 写的通用循环折叠（有序首个匹配合并：每轮一个继续守卫、一个累计返回值、共享定义）；(b) 已淘汰轮次历史的有界释放，判据是“活前沿仍引用什么”。

## 约束（不得违反）
不加步数/嵌套/片段/域大小限制；Unknown 和超时默认 panic/拒绝，不得当成不可行；不改 Sail 模型；配置走 TOML/CLI 不用环境变量；默认关开关先行；正确性靠与关闭合并的等价对照。

## 输出
写入 agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1.md（这是唯一允许写的文件）。
