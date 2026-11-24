# 外层汇合点的最少路径数（2026-11-24）

**候选按简报的折叠口径得到最少组数。** 活跃结构体字段依次为 3、7、符号整数 x 时，关闭合并得到 3 条路径，旧版合成 2 条，候选合成 1 条。三者的输入覆盖和字段值一致。45 个小集合全部符合独立穷举。600 秒全符号 LOAD 中，两边各有 7 次普通分叉和 126 次局部拆分，实际区域拒绝原因和次数相同。到限时仍有工作在途，整条 LOAD 的最终路径数尚未知。 [红测](../../../../../.worktree/isla-min-paths-20261124/artifacts/red.log) · [旧版路径等价](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline-equivalence.log) · [候选测试](../../../../../.worktree/isla-min-paths-20261124/artifacts/final-tests.log) · [基线统计](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline/comparison.json) · [候选统计](../../../../../.worktree/isla-min-paths-20261124/artifacts/matched/comparison.json)

分支为 `perf/min-paths-20261124`，工作树为 `.worktree/isla-min-paths-20261124`，从 Isla `isarch@e7c88a402514ed731a4664b812a3d61b80c4e2d3` 建立，按简报保留未提交改动。生产改动集中于 `join_groups.rs`。场景运行器第 62 行把可接受的编号扩至 I 组，README 第 32 行同步编号约定。I3、I4 及其守卫形状从草稿原样复制。 [生产改动](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L326) · [场景运行器](../../../../../.worktree/isla-min-paths-20261124/test/path-merge/run_scenarios.py#L62) · [编号约定](../../../../../.worktree/isla-min-paths-20261124/test/path-merge/README.md#L32)

## 最少组数的依据

一个块可行，指存在一种成员顺序，从左向右逐个折叠时每一步都能通过原有的 `PreparedFold::prepare` 和 `prepare_state`。目标是用这样的块恰好覆盖当前出口的正常到达项。两项根出口仍经过原有入口。 [纯折叠](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L26) · [计划入口](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L392)

1. 先做贪心。严格模式优先处理带符号整数的成员，递归查看复合值。得到一组即可结束。若所有成员在同一活跃变量槽内都只保存严格具体字符串或 I64，则不同值数是组数下界。出口可丢弃的槽位排除在证明外，贪心达到下界也可结束。 [下界与排序](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L273)
2. 其余情况逐个尝试起点和后继。失败的有序前缀无法继续，成功的前缀记录为可行块，再尝试每个未用成员。同一集合的两个成功顺序可能有不同的后继，两种顺序都须扩展。给最终划分选块时，每个集合只需留一种已验证的构造顺序。找到整个集合的可行顺序即可返回一组。 [顺序搜索](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L233)
3. 对剩余集合 S，每个划分都恰好有一个块 B 包含最小成员。在所有包含该成员且位于 S 内的可行块中，取 `1 + 最少组数(S 去掉 B)` 的最小值，空集取零。按剩余成员集合记忆化。原贪心已最优时保留其分组。 [最小划分](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L118) · [方案选择](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L301)

选择默认无限制的精确搜索，因为反复试合已有组仍能多留路径。四个成员按 0、1、2、3 到达，冲突对为 (0,2)、(2,3)、(3,1)。贪心先组成 {0,1}，再留下 {2} 和 {3}。这三组之间都无法再合并，但重新分配为 {0,3}、{1,2} 即可得到两组。夹具用三个构造子载荷表示这些冲突。精确搜索不设到达项数上限。许多顺序都折到接近全长才失败时，最坏可能检查阶乘数量的有序前缀，并保存指数数量的可行块。 [四项反例](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/tests/region_join_plan_tests.rs#L341)

额外试探只在计划内准备帧和定义。回溯同时截断折叠节点和临时符号，最终按批准的树发布左守卫选择、完整守卫析取、逻辑臂关联和访问历史。错误终态沿原区域事务独立发布。 [构造](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/region_engine/join_groups.rs#L492) · [寄存器轨迹、错误叶和义务回归](../../../../../.worktree/isla-min-paths-20261124/artifacts/related.log)

## 穷举与等价验证

先在旧实现运行结构体排列测试，第一例得到 2 组，预期为 1。另在基线源码安装与候选相同的端到端夹具，仅改变旧版预期组数。内层的两个具体臂排在符号臂前时，recursive、flat 都实测旧版 3→2、候选 3→1。分别判定字段是否为 0、1、3、7，用 `equivalent_paths` 核对输入覆盖及返回值。早期端到端夹具恰好把符号臂排在前面，旧版已得到 1 组，因误期望 2 组而失败。调换布局后才复现旧版多留路径。 [首次红测](../../../../../.worktree/isla-min-paths-20261124/artifacts/red.log) · [早期布局](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline-first-layout.log) · [调整布局后的基线](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline-equivalence.log) · [最终候选](../../../../../.worktree/isla-min-paths-20261124/artifacts/final-tests.log)

对照先枚举每个非空子集的全部排列，以纯折叠接口判定块是否可行，再独立枚举所有集合划分。45 个集合中有 36 个固定随机输入、9 个定向输入，覆盖裸整数、符号整数、结构体、字符串和构造子载荷。共检查 **34,865 个块内顺序、4,003 个集合划分、2,061 次候选计划及实际构造**，组数差异为零。n ≤ 5 的每个集合都按全部排列重新赋来源坐标。 [独立判据](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/tests/region_join_plan_tests.rs#L222) · [逐例输出](../../../../../.worktree/isla-min-paths-20261124/artifacts/final-tests.log)

| 到达项数 | 集合数 | 每集合的划分数 | 每集合的块内顺序数 | 每集合的候选来源排列数 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 1 | 5 | 15 | 6 |
| 4 | 15 | 15 | 64 | 24 |
| 5 | 14 | 52 | 325 | 120 |
| 6 | 15 | 203 | 1,956 | 1 |

| B64 Sail 场景 | off | recursive | flat |
| --- | ---: | ---: | ---: |
| I3，两侧复用 p、q | 4 | 2 | 2 |
| I4，只有 q 能跨臂复用 | 4 | 3 | 3 |

六项通过路径数、可达输入和观测值检查，两个开启模式还通过守卫形状检查。Rust 草稿的四个标签两两不同场景为 4→4。定向组 7 项通过，另 26 项相关回归通过。MRET 冒烟运行 2.82 秒完成探索并生成 2 条用例。 [场景报告](../../../../../.worktree/isla-min-paths-20261124/artifacts/scenes-final.md) · [四标签夹具](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/tests/region_join_plan_tests.rs#L413) · [相关回归](../../../../../.worktree/isla-min-paths-20261124/artifacts/related.log) · [MRET](../../../../../.worktree/isla-min-paths-20261124/output/log/MRET.log)

## 合成输入开销

n 从 3 逐一测到 64。每格为 5 次 release 运行的中位耗时（微秒）／一次计划的 prepare_state 调用数。计时覆盖 JoinPlan::prepare 的来源排序及整个 partition，夹具构造和最终发布位于计时外。计数含失败试探和更优方案的重建。最后一列保留四个冲突成员，再追加互不兼容的具体整数，实际进入精确搜索。n=3 时取该夹具的前三项。 [全部 248 行 CSV](../../../../../.worktree/isla-min-paths-20261124/artifacts/partition-timings.csv) · [原始输出](../../../../../.worktree/isla-min-paths-20261124/artifacts/timings.log) · [夹具](../../../../../.worktree/isla-min-paths-20261124/isla-lib/src/executor/tests/region_join_plan_tests.rs#L365)

| n | 结构体末项为符号整数 | 互异具体 I64 | 三个重复字符串 | 冲突成员加单项 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 4.71／2 | 2.33／3 | 2.40／3 | 26.20／12 |
| 4 | 7.48／3 | 4.23／6 | 3.91／4 | 64.26／30 |
| 8 | 15.35／7 | 16.78／28 | 12.62／12 | 117.16／116 |
| 16 | 32.91／15 | 69.20／120 | 29.25／28 | 288.02／432 |
| 32 | 73.96／31 | 279.23／496 | 65.85／60 | 991.22／1640 |
| 64 | 143.54／63 | 1167.71／2016 | 140.32／124 | 3576.05／6360 |

## LOAD 600 秒对照

两次正式运行均为 public-Super-Server、T64、600 秒程序墙钟、660 秒调度外限、64 GiB RSS 上限。两个 release 均开启 `smt-thread-interrupt`，共用同一冻结 IR、scenario-B-retry.toml、Z3、监测和命令参数。isarch 的 `--timeout 3600s` 是单路径预算，600 秒由任务包装器执行并收尾。首轮候选使用默认 feature，单列保留。同配置补跑使用最终生产源码。 [基线实参](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline/argv.txt) · [候选实参](../../../../../.worktree/isla-min-paths-20261124/artifacts/matched/argv.txt) · [资源策略](../../../../../.worktree/isla-min-paths-20261124/artifacts/matched/scheduler-resource-policy.json) · [首轮候选](../../../../../.worktree/isla-min-paths-20261124/artifacts/candidate/comparison.json)

| 600 秒窗口 | 基线 | 最终候选 |
| --- | ---: | ---: |
| 普通分叉次数 | 7 | 7 |
| 最后快照的活跃任务／保留终态 | 7／0 | 7／0 |
| 汇合后保留多组次数 | 126 | 126 |
| 区域拒绝 union_payload | 126 | 126 |
| 打开根数／日志中成功结束的根数 | 38／31 | 38／33 |
| 采样 VmHWM（GiB） | 9.46 | 9.48 |

两次都在 600 秒到限，完整 DAG 与整条 LOAD 的最终路径总数尚无测值。窗口内局部拆分没有减少。额外试探会留下值诊断，type_mismatch 新增 140 条、unsupported_value 新增 28 条，init_mismatch 从 140 条升至 756 条。执行器实际拒绝仍只有上述 126 次。多结束的两个根只计为本窗口的进度。scheduler 记录正常收尾，三个探针的 isarch 和调度进程组均已退出。 [基线统计](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline/comparison.json) · [候选统计](../../../../../.worktree/isla-min-paths-20261124/artifacts/matched/comparison.json) · [基线调度](../../../../../.worktree/isla-min-paths-20261124/artifacts/baseline/scheduler-result.json) · [候选调度](../../../../../.worktree/isla-min-paths-20261124/artifacts/matched/scheduler-result.json)

## 复验入口

候选工作树内 cargo fmt、格式检查、git diff --check 和 release 构建均通过。Rust 1.93.1，Sail 0.20.1（446fb477），官方 Z3 5.4.0（d6c9b4fbb）。LOAD 冻结 IR 的 SHA-256 来源记录为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [构建日志](../../../../../.worktree/isla-min-paths-20261124/artifacts/release-matched.log) · [LOAD 配置](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/scenario-B-retry.toml)

```sh
source artifacts/env.sh
cargo fmt --all -- --check
cargo build --release --locked --features smt-thread-interrupt --bin isarch --bin isla-property
cargo test --release --locked --features smt-thread-interrupt -p isla-lib --lib region_join_plan -- --nocapture
cargo test --release --locked --features smt-thread-interrupt -p isla-lib --lib region_join_plan_partition_timings -- --ignored --nocapture
cargo test --release --locked --features smt-thread-interrupt -p isla-lib --lib -- region_merge_grouped_arrivals_keep_guards_and_register_traces region_merge_each_string_group_keeps_its_register_read nested_merge_failure_tests region_engine_tests
python3 test/path-merge/run_scenarios.py --path-merge-filter '^I[34]' --property-bin-dir "$PWD/target/release" --plugin "$PWD/../../isla/isla-sail/plugin.cmxs" --output-dir "$PWD/artifacts/scenes-final" --markdown "$PWD/artifacts/scenes-final.md"
make solve-MRET IR_FILE="$PWD/../isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir" THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=60s
```
