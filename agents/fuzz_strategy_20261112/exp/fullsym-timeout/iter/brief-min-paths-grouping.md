# 简报：外层汇合点分组做到最少路径数（用户要求做完，不留“启发式不保证”）

## 背景（必读）
- 只读 review 报告：agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nested-localization-review.md 第 2 节。结论：外层汇合点分组是贪心——isla/isla-lib/src/executor/region_engine/join_groups.rs 约 191–261 行 `Planner::partition`（约 209 行：依次试“已有组的合并状态＋新成员”，第一次成功就停，全部失败才新建组；没有旧组之间再试合，没有回溯，没有最优性检查）。顶层优先排序（join_groups.rs:193–195，region_engine.rs:881）只识别顶层 Val::Symbolic，结构体里的符号整数不受益。三到达项以上走 partition；普通根只有两项且互不兼容时通常整根回退（region_engine.rs:336 一带，这是“根”特例，已由另一个任务相对化，你不要改 336 行的这条逻辑，只在 partition 内部工作）。
- 用户要求（2026-11-24）：没有做到最少路径数，就给他做完。目标：对任意到达项集合，分组结果的组数应当是“可行折叠的最少组数”。
- 最小反例（review 给出）：关闭 merge_concrete_values；同一外层出口三个守卫互斥的正常到达项，其他状态/读写历史/限制状态相同；活跃结构体只有字段 k；三项 k 依次为 I64(3)、I64(7)、符号整数 x（SMT 表示 BV64）。3 与 x 可合并、x 与 7 可合并、3 与 7 直接冲突（兼容性不传递）。现有算法按来源顺序先 3，再 7（与 3 冲突，新建组），再 x（只和第一个组合成功）→ 2 组；先把 x 折进来再收 3、7 可得 1 组。
- 配套 Sail 场景草稿（agents/…/iter/draft-scenarios/I3、I4）与 Rust 草稿（iter/draft-region_any_depth_tests.rs 里的 outer_join_merges_equivalent_fragments_to_fewest_paths）也要通过。

## 要实现
1. **红测试先行**（isla-lib/src/executor/tests/region_join_plan_tests.rs，沿用该文件已有的夹具和 JoinPlan/prepare_state 写法）：
   (a) 上述结构体三项反例：期望 1 组（现状 2 组，红）；
   (b) 裸整数 3、7、x 的对照（现状已被顶层排序优化，应保持 1 组）；
   (c) 四到六项的随机/枚举用例：每项取自 {I64 常量, 符号整数, 结构体内整数, 字符串常量} 的组合，覆盖“兼容性不传递”的各种形状；
   (d) **穷举最优性对照**：n ≤ 6 时枚举所有集合划分（Bell(6)=203），对每个块再枚举折叠顺序，判定该块能否折叠成功（用现有纯计划/prepare_state，不改状态），得到“最少组数”作为 oracle；断言新 partition 的组数 == oracle。
   (e) 到达顺序无关：同一集合所有排列（n ≤ 5）下组数相同。
2. **算法**：在不改变“每组折叠结果语义”的前提下，把贪心改成能达到上面 oracle 的方法。建议路径（可更优但需通过 (d)）：先沿用现有贪心得到初始分组；再做**到不动点的二次合并**：反复尝试把任意两个已有组的合并状态折叠（折叠顺序固定、确定性），成功则合并，直到没有一对能合并；每当某组因为新成员从具体值变成能容纳更多值的符号表示时，对其余组做重试；初始排序把“符号表示更宽”的成员（含结构体内的符号整数，需递归识别，而不是只看顶层 Val::Symbolic）优先放入。若不动点法仍达不到 (d) 的最优性，改为在小规模（n ≤ 某个**可配置**的阈值，缺省不限）上用精确搜索（带记忆化的集合划分搜索），大规模回到不动点法并在统计里记录“未证最优”；不要因为规模悄悄放弃优化，也不要加硬上限。需要性能数据：对 n=3..64 的合成输入记录 partition 的耗时和 prepare_state 调用次数。
3. 复用现有 JoinPlan::prepare / prepare_state，不要手写状态折叠；只构造最终批准的折叠（现有“纯计划→批准后再构造”的结构要保留，避免对每个试探都修改求解器状态）。逻辑臂归属、延后义务、守卫析取、错误叶不得因分组改变而出错：对每个最终组，成员的完整守卫和逻辑臂关联保持现有语义（join_groups.rs:31、region_engine.rs:553 一带）。
4. **等价验证**：新旧分组产出的路径集合语义等价——用现有 equivalent_paths 对照关闭合并的结果；Sail 场景 I3/I4（把 draft-scenarios 复制到 isla/test/path-merge/scenarios/，用 test/path-merge/run_scenarios.py --path-merge-filter '^I[34]' 跑 off/recursive/flat 三模式）。
5. 验证门：cargo fmt；定向测试；release 构建；LOAD 600 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB，外限只多收尾）对比总路径数/拆分次数是否下降、有无新拒绝。

## 约束
遵守 isla/AGENTS.md（中文、TDD、不写 fallback——不变量违反直接 panic、复用现有抽象、新代码放合适文件）；不加步数/嵌套/片段/域大小限制；不改 Sail 模型；配置走 TOML/CLI，新行为若有开关缺省按“能合并就合并”原则缺省开（它只减少路径数，需等价验证过再开）；中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果再结束；结果写 result-min-paths.md（先结论后例子，含 oracle 对照统计和耗时数据）。
分支 perf/min-paths-20261124，工作树 .worktree/isla-min-paths-20261124（基于 isarch 当前 HEAD）。另一个任务（阶段 1b，分支 perf/stage1b-pe-poison-20261123）在改 region_merge.rs/region_engine.rs 的 nested/根/最外层限制，你只改 join_groups.rs 和对应测试，避免碰 region_engine.rs；确需修改共享文件时最小改动并在报告里列出行号。
