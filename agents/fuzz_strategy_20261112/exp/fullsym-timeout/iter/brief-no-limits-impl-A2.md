# 实施 A2：执行器核心、无 SMT 证明预算、DAG 入口缺省合并——探索限制一律缺省不限

## 背景（用户 2026-11-18，三令五申"不要限制"）
探索类限制一律缺省不设；只保留时间/内存外层硬限制。10 个只读审计已完成，报告在 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/`；与本任务相关：area-01-region-merge.md、area-02-executor-core.md、area-04-smt-layer.md、area-05-isarch.md、area-08-isla-bins-opts.md、area-09-hardcoded-caps.md、area-10-docs-tests.md（测试夹具部分）。**先读这些审计的「建议的改动清单」，以其文件:行号为起点，但以当前源码为准。**
本任务**不碰**枚举/样本输出/预测（`config.rs` 里 `class_cap`/`path_cap`/25 GB/predict 部分、`merge_enumeration.rs`、`merge_parallel.rs`、`merge_predict.rs`、`sample_*`、`samples.rs`——由并行的 A1 做）和 workaround/run.mk（另一个任务）。

## 工作树
`.worktree/isla-nolim-core-20261118`，分支 `fix/no-limits-core-20261118`（基于 isla isarch@0bc1af75）。只改此树；git 提交在本分支内完成，不 push，不合入。

## 要做（详细，按审计编号）
1. **property 入口的写死配额**（area-02 第 1 项、area-08 第 1 项、area-09 第 1 项）：`isla/src/property.rs:73–78` 三个固定的 `ExecutionLimits` 值删除，改用 `TaskState::new()`（`isla-property129` 的 `property129.rs:73–80` 已是这个写法，对照），删掉因此不用的导入；`axiomatic.rs:321–334` 的 PC 上限保持缺省 `None`。
2. **`on_limit_reached` 与探索限额**（area-02 第 2 项）：`executor/execution_limits.rs:136,163,294,851–887`：`on_limit_reached` 现有缺省 `Truncate`，仍有预算的路径会被截断；改成**显式可选策略**（未设预算时不存在"达到限制"，不得有任何隐含截断）；核对并保证 `executor.rs:2111,2252,3119` 与 `executor/symbolic_length.rs:489` 在**无预算**时普通分支、具体化、重试都继续提交剩余候选；`SamplingState` 标记仍准确反映已发生的覆盖收缩（显式配置了限额的情形）。
3. **DAG 入口缺省尝试合并**（area-01 第 2 项、area-02 第 3 项、area-03 第 4 项、area-05 第 2 项、area-08 第 2 项）：`executor/execution_limits.rs:153,374–379,457–468`、`config/path_merge.rs:51`、`src/isarch_main.rs:662–706`、`src/isarch/exec.rs:1296–1302`：完整 DAG 入口（isarch 的 solve-state/DAG 导出路径）在没有显式配置时**缺省 path merge 开启、策略 `Adaptive`、循环区域分析开启**；显式关闭入口保留（TOML `[execution_limits.path_merge] enabled=false` / CLI），显式 `Off`/`Force` 保留原有用途；其它调用方（fuzz、footprint 等）影响最小化——先检索 `ExecutionLimits::default`、`with_path_merging` 调用点，只改 DAG 入口。`isla/src/execute-function.rs:118–120,204–217` 同样缺省开启合并（显式关闭走各自入口）。写测试：无配置时 DAG 入口走合并；显式关闭仍关闭；缺省行为变化写进报告。
4. **零编码公告提前退出**（area-02 第 4 项）：`executor/task.rs:136`、`executor.rs:1621–1637,2692–2721`：这个"零编码公告"哨兵会提前结束路径；交给显式入口选择：需要结束哨兵的调用方通过 `with_zero_announce_exit(true)` 开启，**缺省关闭**；检索所有调用方并同步。
5. **计数溢出**（area-02 第 5 项、area-09 第 6 项）：`executor/execution_limits.rs:500–573,646–655,684–695`、`executor/frame.rs:416,684`、`Event::Fork` 与缓存消费者：先消除"无配置的控制流步数及 fork ID 溢出终止"——把计数类型加宽（`u64`，必要时 `u128`）；加宽唯一编号时处理缓存/协议兼容（路径缓存格式版本，保留防回绕的 `checked_add` 断言，溢出即 panic，不静默截断）；再检查有限回跳预算"先递增后比较"的边界。
6. **符号长度/具体化的剩余前沿交付**（area-02 第 6 项）：`executor/symbolic_length.rs:89–122,324–347,469–486`、`executor.rs:2999–3015,3111–3119`：一次局部推演被拒绝时仍要保住**所有候选**（复用普通执行已有的互补守卫分叉）；无 SMT 模式保留未认证标记。**注意**另有任务在做有限域枚举（`perf/finite-domain-enum-20261118`@bb0f4448，未合入），你**不要**实现它，只保证现有路径不丢候选。
7. **无 SMT 结构证明的 256 次预算**（area-04 第 1 项）：`smt/no_smt.rs:159、:237` 去掉 `budget`：用**迭代遍历**（显式栈）+ **按 AST 缓存的上界计算**处理深式和共享子式（不得再用递归深度或访问次数上限），保留位宽及回绕语义；测试复核"超过 256 次访问仍可证明的表达式"和"带回绕、无法证明的表达式"。
8. **SMT 时间限制显示与实际值对齐**（area-04 第 4 项，时间属保留项，只修不一致，不改缺省）：`smt/z3_timeout.rs:69、:219、:235`、`smt.rs:3402`、`src/isarch_main.rs:449` 的帮助文本：直接构建报告调用无时限，线程中断构建报告其有效限时，终态错误报告独立 deadline；帮助文字与实际一致。
9. **保留不动**：`executor.rs:2051–2063` 的时间安全点、外层内存上限；`executor.rs:1840–1881`、`executor/speculation.rs:89–110` 的诊断记录（诊断类，保留）；`smt/proof_budget.rs:4`（`0` 映射 `None`）、`smt/dedup.rs:55`。
10. **区域引擎差异**（area-01 第 1 项）：显式 `max_merge_depth` 对递归内层有检查，平铺内层挂起绕过；`flat_region_merge.rs:91–98` 接入同一深度检查**或**在报告说明交给"统一完成"任务（`exp/flat-merge-20261118` 正在重构这些文件，**避免冲突，本条只写进报告，不改 `flat_region_merge.rs`/`region_merge.rs`/`region_engine.rs`**）。area-01 的第 3–5 项（循环继续臂独立保留、根区交付多片段、受守卫出口）是**合并能力**不是限制，同样只记录在报告里作为后续清单，不做。
11. **测试夹具同步**（area-10 测试表中属于你这一组的：`region_merge_tests.rs` 约 :5036/:5213/:5222、`region_loop_merge_tests.rs:672`、`region_loop_segment_tests.rs:248`、`region_engine_tests.rs:90/102/106`、`transaction_tests.rs:460`、`config.rs` 约 :2514/:2807/:2821/:3007/:3169–:3364、`execution_limits.rs:1045/1464`、`exec.rs:4830/4974/4936/5463/5478`）：缺省合并策略变更时重写缺省 `Off/Adaptive` 断言；保留显式有限预算（`8192`、`16`、`7`、`11`、配额 `0/3`）的对照；保留无 TOML 时 fork/回跳/路径深度均为 `None` 的断言。若 `on_limit_reached` 改为必填，更新相应夹具。
12. **文档**（area-10 文档 1–3、6 中属于你这一组）：`isla/README.md:458、:462、:802`、`isla/specs/isarch-cli.md:89、:528、:534、:547`、`isla/agents/guides.md:15、:19、:32`：按审计建议改——通用探索省略分支、路径、回跳、比例、区域额度即不限；首个迁移示例去掉 `max_forks_per_branch=7`/`step_budget=8192`/显式 `adaptive`；有限预算移入"对照示例"；`guides.md` 的"不得引入默认非零的探索上限"改为"不得引入缺省有限探索上限"。

## 验证与规则
`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib` 受影响模块全部通过；区域测试串行（`region_merge`、`nested_merge_failure` 13 项）与 8 线程各一次；有限域/去重/共享历史/配置测试；release 构建；默认小样本（ITYPE/0x00000013）与基线对照：**缺省合并开启会改变输出？**——对 ITYPE 单指令应逐字节一致，不一致要解释；PMP=2 两输入 judge（沿用 raw/owed-verify-20261118 写法）一次，缺省合并开启后与已签收结果逐字段一致。默认值变化清单（旧→新）写进报告。有/无 Z3 共用逻辑；Isla 保持模型通用；不用环境变量；防御性编程不写 fallback；先检索复用；中文。实验走 scheduler（本机/4090，不指定 preston），不得 nohup/setsid/&；单步 30 分钟无进展停下汇报。
**报告用绝对路径**追加到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节「去除限制 A2：执行核心」（写前重读、局部编辑），原始数据放 `.../iter/raw/no-limits-impl-A2-20261118/`；不要写进 isla 工作树的 `agents/` 里的 result.md。
