# Isla 配置解析与缺省审计 · 区域 03

**审计完成，报告未落盘。** 指定目录存在，但本会话的文件系统权限为只读，目录写入权限检查也未通过。下文是完整报告，目标文件为 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-03-config.md`。未修改源码、配置或 `result.md`，未运行 `cargo` 或 `isarch`。

## 结论

本区现有 **29 项探索、合并或样本覆盖限制及其配套参数**。无配置时直接生效的有 **1 项**，即全局路径合并默认关闭。有 **9 项**在启用相关策略、设置其他预算或选用特定输出后才应用缺省值，表中标为「条件生效」。历史默认上限已去除 **2 项**，分别是区域步数 **8192** 和嵌套深度 **16**。片段数可显式限额，但缺省已经不限。配置区另有 **3 项诊断限额、1 项硬时间限制和 2 项并发或内存调度参数**，详见下文。

现用 workaround 的显式配置仍会裁剪覆盖。78 份配置都设了 `on_limit_reached = "concretize"`，其中 75 份设了 `max_forks_per_branch = 1`。129 条 `fork_limit` 中，7 条预算为 0，122 条为 1，24 条带方向偏置。另有两份配置各把 `Illegal_Instruction` 用例限制为每桶 2 个。`make solve-*` 对映射到这些文件的 clause 会加载相应配置。是否触限还取决于执行是否到达匹配位置。证据见 `isla/scripts/run.mk:109`、`:233`，以及 `sail-riscv/configs/isla/workarounds/masktypei.toml:6`、`vvtype.toml:32`、`vxsg.toml:22`。

`finite_domain_max = 64` **只在候选分支生效**。当前 `isarch` 检出既无该字段，也无 `finite_domain_enumeration`，传入这些键会报未知字段。候选 `bb0f4448` 和 `aac06dcc` 均未进入当前检出。候选字段缺省为 `None`，功能缺省关闭，但功能一旦开启，入口会把缺省上限补成 64。这个上限应在候选合入前去掉。证据见 `bb0f4448:isla-lib/src/config/path_merge.rs:60`、`bb0f4448:src/isarch_main.rs:687`、`aac06dcc:src/isarch_main.rs:688`。

## 逐项审计

表中 `config.rs` 和 `config/` 路径以 `isla/isla-lib/src/` 为基准。消费端行号用于核对配置实际行为。下文的 `u32`、`usize` 和 TOML 有符号整数范围是表示边界。除特别注明外，省略可选字段即沿用运行时默认。

| 文件:行号 | 名称或键 | 缺省、写死值及校验 | 现在的作用及对 DAG 的影响 | 去除方案 |
|---|---|---|---|---|
| `config.rs:1590` | 1．`max_forks_per_branch` | `None`，接受 `0..=u32::MAX` | 仍在，代码缺省不限。达到同一静态分支计数上限后截断或具体化，DAG 可能缺少可行分支。75 份 workaround 显式设 1 | 保留显式选项和 `None` 缺省，清除 workaround 设置 |
| `config.rs:1591` | 2．`max_forks_per_path` | `None`，接受 `0..=u32::MAX` | 仍在，缺省不限。卡住路径后续 fork，也约束需要具体值时产生的分支 | 保留显式选项和 `None` 缺省 |
| `config.rs:1592` | 3．`max_backjumps_per_loop` | `None`，接受 `0..=u32::MAX` | 仍在，缺省不限。限制循环继续展开，可能缺少后续迭代的终态。超限的无条件回跳直接截断 | 保留缺省不限，清除显式循环预算 |
| `config.rs:1593` | 4．`max_path_depth` | `None`，接受非负 TOML 整数，字段为 `u64` | 仍在，缺省不限。限制控制流步数，可能缺少深层终态。运行时计数为 `u32`，超过它的合法配置值可能先遇计数溢出。见 `executor/execution_limits.rs:541`、`:834` | 保留缺省不限。运行时若保留可配上限，计数宽度与可接受配置范围应一致 |
| `config.rs:1594`、`:1916` | 5．`max_fork_pct_per_branch` | `None`，只接受有限的 `0.0..=1.0` | 仍在，缺省不限。某静态分支占本路径 fork 的比例超过阈值时触限 | 保留缺省 `None` 和比例合法性校验 |
| `config.rs:1595` | 6．`max_fork_pct_check_delay` | `None`，接受 `0..=u32::MAX`，比例规则启用时按 `0` | 仍在，**条件生效**。路径累计 fork 大于延迟后开始比例检查。该字段独立存在时没有探索效果。见 `executor/execution_limits.rs:744` | 与可选比例规则一起保留，缺省运行不启用比例规则 |
| `config.rs:1596` | 7．`call_context_depth` | `None`，接受非负 `usize` 范围内的 TOML 整数 | 仍在，**条件生效**。预算已启用时，`None` 和 `0` 都不区分调用历史。正数只取最近 N 帧，影响哪些调用共用预算。见 `executor/execution_limits.rs:479` | 保留为显式预算的计数参数。关闭预算后无需为此构造或截取调用历史 |
| `config.rs:1598`、`:1702` | 8．`on_limit_reached` | TOML `None`，运行时默认 `truncate`，另接受 `concretize` | 仍在，**条件生效**。`truncate` 可停止路径，`concretize` 只继续一个可行方向或当前求解模型。硬编码截断点另见无条件回跳和控制流计步。78 份 workaround 显式选 `concretize` | 清除 workaround 设置。优先把动作绑定显式预算，避免把动作缺省视为全局剪枝策略 |
| `config/path_merge.rs:131`、`:139` | 9．`regions` 的 `limit_filter` | 缺省无规则，显式项要求完整源码坐标 | 仍在，缺省不生效。只缩小部分已有分支、比例、回跳预算的适用范围，解析到运行时还会先清空预置的区域预算。自身不增加预算。见 `executor/execution_limits.rs:300`、`:413`、`:684` | 随显式限制保留，缺省为空。清理配置时连同关联预算一起移除 |
| `config/path_merge.rs:140` | 10．`regions` 的 `branch_limit` | 缺省无规则，条目必填 `max_forks_per_branch`，`0..=u32::MAX` | 仍在，缺省不生效。重叠规则取最小上限，覆盖通用分支预算。零可阻止该位置的第一次 fork。见 `executor/execution_limits.rs:419` | 保留显式规则，默认不设 |
| `config/path_merge.rs:144`、`config.rs:1688` | 11．`regions` 的 `fork_limit` | 缺省无规则，条目必填 `max_forks_per_region`，`0..=u32::MAX` | 仍在，加载所列 workaround 时生效。配置注释说区间共享计数，但现行执行按命中的区域和静态分支点计数。同一位置触限后可缺分支。见 `executor/execution_limits.rs:433`、`:768` | 清除 129 条现用规则。保留显式接口时，把配置注释改成现行计数语义 |
| `config.rs:1761`、`config/path_merge.rs:133` | 12．`sample_bias`、`sample_bias_direction` | 缺省无偏置，发生具体化采样时默认约 50/50。成对配置，分母 `2..=u32::MAX`，方向 `jump` 或 `fallthrough` | 仍在，**条件生效**。选中的优先方向改变，同一条触限路径只继续一侧。24 条现用规则设偏置。见 `executor/execution_limits.rs:890` | 删除现用偏置及其预算。保留时仅供显式限流 |
| `config/path_merge.rs:51` | 13．`path_merge.enabled` | `None`，运行时 `false`。`--path-merging` 置 `true` | 仍在，**缺省生效**。无匹配局部规则时走普通 fork，产物缺少本可形成的区域合并记录。普通 fork 本身可以继续探索两臂。见 `executor/execution_limits.rs:153`、`:374` | 把 DAG 探索入口的合并缺省打开。若改公共运行时默认，同时核对其他入口和显式关闭语义 |
| `config/path_merge.rs:149`、`config.rs:1663` | 14．`regions` 的 `merge_policy.mode` | 局部无默认规则，显式项必填 `force`、`adaptive` 或 `off`。打开合并后，无命中规则时缺省 `Adaptive` | 仍在，`Adaptive` **条件生效**。显式 `Off` 可跳过局部合并或使祖先推演拒绝。`Adaptive` 重放时会转 `Off`，区域拒绝可回普通 fork。`Force` 还可能因准入或合并失败而终止。见 `executor/region_merge.rs:192`、`:716`，`executor.rs:2218` | 缺省策略应继续尝试语义可合并的区域，并保留无法合并的原守卫和片段。逐项去掉纯策略性拒绝，保留正确性校验。避免把 `Force` 直接设成全局默认 |
| `config/path_merge.rs:61`、`config.rs:1877` | 15．`step_budget` | `None` 或 `-1` 不限。正数须可转 `usize`，拒绝 0 和小于 `-1` | 显式限制仍在，缺省不生效。触限可中断或分段区域推演，改变合并记录。历史 8192 已移除。见 `executor/region_merge.rs:15`、`:759` | 保留缺省不限与 `-1`；保留数值校验 |
| `config/path_merge.rs:53`、`config/region_options.rs:59`、`:98` | 16．`max_merge_depth` | `None` 或 `-1` 不限。正数须可转 `usize`，拒绝 0 和小于 `-1` | 显式限制仍在，缺省不生效。超过配置深度拒绝内层合并。历史 16 已移除。见 `executor/region_merge.rs:508` | 保留缺省不限与 `-1` |
| `config/path_merge.rs:55`、`:85` | 17．`max_fragments` | `None` 或 `-1` 不限。正数须可转 `usize`，拒绝 0 和小于 `-1` | 仍在，缺省不限。片段预算按 `limit - 1` 建立并传给子推演，可限制局部合并失败后保留在祖先区域中的独立片段。见 `executor/region_merge.rs:768` | 保留默认不限 |
| `config/path_merge.rs:25`、`config/region_options.rs:48` | 18．`solver.bool_proof_rlimit` | `0` 不限，接受 `0..=u32::MAX` | 仍在，缺省不生效。正值只限制可选布尔证明，耗尽时保留原符号关系。一般路径及终态判定不继承该值。本区无另一个通用 `solver.rlimit` 键。见 `smt/proof_budget.rs:4`、`smt/query.rs:211` | 保留 `0`。避免把正值传播到必须完成的判断 |
| `config/path_merge.rs:17` | 19．`solver.skip_branch_checks` | `false`，布尔值 | 仍在，缺省不生效。开启时跳过分支可行性查询，保留候选守卫，可能增加尚未判断可行性的分支。见 `smt.rs:3030` | 保留默认执行检查，显式跳过时记录认证口径 |
| `config/path_merge.rs:19` | 20．`solver.skip_bool_proofs` | `false`，布尔值 | 仍在，缺省不生效。开启时可选证明返回 `Unknown`，保留符号表达式，合并形状或成本可能变化。见 `smt.rs:3051` | 保留默认执行可选证明 |
| `config/path_merge.rs:21`、`:23`、`config/region_options.rs:104` | 21．`solver.no_smt`、`no_smt_keep_bool_proofs` | 两者均为 `false`。后者要求 `no_smt=true` 且 `skip_bool_proofs=false` | 仍在，缺省不生效。无 SMT 可产出未认证候选，必须查询的位置可能无法继续。isarch 限定为写入 DAG 缓存的 `solve-state`，拒绝认证和缓存读回。见 `smt.rs:3073`、`isla/src/isarch/region_options.rs:111` | 保留显式实验模式及认证边界，默认使用 SMT |
| `config.rs:1602`、`:1925` | 22．`filter_model_exceptions` | `[]`，名称须非空且无首尾空格 | 仍在，缺省不生效。匹配的完成帧在保存 `ResidentPath` 前被过滤，会少 DAG 终态和样本。见 `isla/src/isarch/exec.rs:1933` | 完整 DAG 配置继续使用空集合。显式输出筛选应放在保存终态之后 |
| `config.rs:1600`、`:2045` | 23．`case_quota` | `None`，拒绝空表。每键接受 `0..=u32::MAX`，0 删除整桶 | 仍在，缺省不限。只裁剪收尾的用例 JSON，按助记符、完整 `test_ins` 和返回值构造子分桶，超额时均匀采样。两份 workaround 显式设 2。见 `isla/src/isarch/exec.rs:1237`、`:1261` | 清除两份配额，保留 `None` 缺省 |
| `config.rs:1610`、`:1640`、`:2018` | 24．`enumeration.class_cap` | `1024`，正整数，须可转 `usize` | 仍在，**条件生效**。枚举开启时限制每个守卫类的投影解数，可能少见证或少计数。`predict` 也用它计算 `bounded_output`。已保存的符号公式与守卫记录不受此上限影响 | 改为可选值，缺省不限。需要每个守卫类一个代表的 corpus 初始导出继续显式设 1 |
| `config.rs:1611`、`:1641`、`:2018` | 25．`enumeration.path_cap` | `65536`，正整数，须可转 `usize` | 仍在，**条件生效**。限制每条完成路径的投影解总数，串行和并行都会在到限时停，后面的守卫类可能没有代表。`predict` 也用它计算输出上限。见 `executor/merge_enumeration.rs:618`、`:801`、`executor/merge_parallel.rs:82`、`:318` | 改为可选值，缺省不限。同步去掉串行、并行和预测中对隐式固定上限的依赖 |
| `config.rs:1612`、`:1642`、`:2018` | 26．`enumeration.sample_stride` | `1`，拒绝 0，须可转 `usize`。有字节预算时只接受 1 | 仍在，缺省全量导出已经枚举到的解。显式大于 1 会跳过部分见证，计数与已存 DAG 保留。见 `executor/merge_enumeration.rs:690` | 保留 1。流式后端对连续序号的要求可作为显式格式校验 |
| `config.rs:1616`、`:2009`、`:2031` | 27．`enumeration.max_output_bytes` | 结构体缺省 `None`。TOML 只配一个 `binary` 后端时补 **25,000,000,000 字节**。显式值须大于 0、仅一个 binary 且步长为 1；isarch 另拒绝小于 1024 | 仍在，**条件生效**。预算覆盖整个样本写出会话，达到上限可停止后续投影与输出。单 binary 配置能在 `enumeration.enabled=false` 时打开样本 writer。缓存终态在样本写出前保存。见 `isla/src/isarch/samples.rs:96`、`:143`、`isla/src/isarch/exec.rs:2058`、`:2154` | 删除自动补值。显式字节预算可用于有界导出。若现有二进制格式依赖有界 writer，把格式选择与停止条件拆开 |
| `config.rs:2031`，消费端 `executor/sample_outputs.rs:113` | 28．有界二进制的停滞停止 | 每 60 秒检查，3600 秒无新增组合或发现同名 `.stop` 文件时请求停止 | 仍在，**条件生效**。自动字节预算也会选中此 writer，停滞判断能提前结束样本枚举。`.stop` 属于显式操作 | 去掉缺省停滞停止，保留用户显式停止。外层程序和路径时间上限继续适用 |
| `config.rs:453`、`:552` | 29．`encoding_slices.case_limit` | `None`，显式为 `1..=u32::MAX`，拒绝 0、负数及越界 | 仍在，缺省不限。分片结果确定性归并后截断用例，影响样本覆盖。见 `isla/src/isarch/exec.rs:2920` | 保留缺省 `None`，完整导出配置省略该键 |

`finite_domain_max` 候选的显式类型为 `Option<NonZeroUsize>`，拒绝 0、负数和越界整数。超过上限时，结构分析不能提供完整的已知有限域。有 SMT 时可交给求解器继续，无 SMT 时可能少候选或无法继续。合入时应分别表达功能启用和可选上限，避免用同一个 `Option` 同时表示两者。证据见 `aac06dcc:isla-lib/src/smt/finite_domain.rs:210`。

## 诊断、硬限制和其他字段

| 文件:行号 | 名称或键 | 缺省及校验 | 影响和处理 |
|---|---|---|---|
| `config/path_merge.rs:31`、`config/region_options.rs:83` | `witness_shadow`、`witness_local_shadow`、`bool_proof_profile`、`progress`、`native_snapshot`、`call_census`、`probe_round_cost`、`probe_query_timings` | 全部 `false`，只接受布尔值 | 诊断，保留。消费端 `call_census` 为 100,000 行，probe 事件按类型为 200,000、8192 或 250,000 条。区域进度明细保留 64 项，独立慢查询导出 CLI 默认 5 份。这些值控制报告量。见 `executor/stats/call_census.rs:10`、`smt/z3_timeout.rs:86`、`executor/stats/region_progress.rs:235`、`isla/src/isarch_main.rs:448` |
| `config/path_merge.rs:39`、`config/region_options.rs:107` | `query_dump_sites`、`same_context_sites`、`query_dump_dir`、`obligation_dump_dir` | 位置列表 `[]`，目录 `None`。`same_context_sites` 最多 **2** 个位置。位置须非空且无首尾空格，`query_dump_sites` 非空时须给目录，目录字符串不可空 | 诊断，保留。两位置上限从诊断启用时起生效 |
| `config.rs:1646`、`:1994` | `enumeration.predict_probes`、`predict_seed` | 探针 256，至少 200；随机种子 0，接受非负 TOML 整数。探针的 `usize` 转换当前用 `unwrap()` | 探针数是 `predict` 模式的统计诊断限额。只影响估计，保留。将转换溢出改成字段级解析错误 |
| `config.rs:1648`、`:2003` | `enumeration.predict_domain_cap` | 256，拒绝 0，`usize` 转换当前用 `unwrap()` | 统计诊断限额。只在 `predict` 中限制单个投影分量的精确核验，触顶会标记精确层不完整并给下界。保留诊断行为。见 `executor/merge_predict.rs:248` |
| `config.rs:1586`、`:1921` | `judge_resident_batch_size` | `None` 时等于线程数 `-T`，显式须为正 `usize` | 内存调度，保留。分批恢复 solver 并扫描全部路径。见 `isla/src/isarch/resident.rs:55` |
| `config.rs:1643`、`:2018` | `enumeration.enumeration_threads` | `min(可用并行度, 16)`，显式正 `usize`，可超过 16 | 并发调度，保留。16 限制缺省 worker 数，全部分区仍可处理。见 `executor/merge_parallel.rs:165` |
| `config.rs:454`、`:564` | `encoding_slices.timebox_s` | `None` 继承全局路径超时，显式为正 `u64` 秒，实际取两者较小值 | 硬时间限制，保留。程序外限、路径限时和 RSS/scope 限额由外层入口配置。见 `isla/src/isarch/exec.rs:1558`、`isla/scripts/run.mk:209`、`scheduler/nodes.conf:59` |
| `config.rs:1608`、`:1638`、`:1983` | `enumeration.enabled`、`mode` | 整表省略时为 `None`。表存在时 `false`、`samples`。模式还接受 `count` 和 `predict` | 路径结束后的功能选择。`count` 和 `predict` 不写代表样本。保留显式启用，去除启用后的隐式覆盖上限 |
| `config.rs:1614`、`:1959` | `enumeration.outputs`、`outputs[].format`、`outputs[].path` | `[]`。单项必填格式和非空路径，允许 `v1_jsonl`、`compact_jsonl` 或 `binary`，每种格式和路径至多一次 | 输出布局，保留。文件冲突与预算停写由各自校验处理 |
| `config.rs:1587`、`:1733`、`:1809`、`:1908` | 全局 `enabled`、`strict`、`ir_sha256` | `None`、`false`、`None`。`enabled=false` 时同表只允许该键。哈希须为 64 位十六进制，`strict=true` 时必填 | 显式启动检查。严格模式可因哈希或源码区域不匹配拒绝运行。未知的显式策略函数始终报错。非严格 isarch 遇哈希不符时告警后继续。保留显式校验和缺省非严格。见 `isla/src/isarch_main.rs:380` |
| `config.rs:1597` | `branch_sampling_seed` | TOML `None`，运行时 `0x4953_4c41_5f4c_494d`；显式为非负 TOML 整数 | 采样可复现性参数。只在选择具体化动作时影响方向，保留 |
| `config/path_merge.rs:48`、`:50`，`config.rs:1561` | `strategy`、`ordered_events` | `None`，运行时分别为 `recursive`、`false`。策略接受 `recursive` 或 `flat`，后者字段接受布尔值 | 合并组织方式；本次按简报只核对读写顺序字段的缺省。现有两个策略可能给出不同合并形状，该差异需由策略实现区核验 |
| `config/path_merge.rs:56`、`:65` | `defer_range_proofs`、`defer_ctor_checks`、`defer_exit_check`、`lazy_z3_scope`、`witness_eval`、`prefix_compact` | 全为 `false`，只接受布尔值。`lazy_z3_scope` 只在延迟出口检查时生效 | 改变证明时机和推演方式。没有本区配置的数值探索限额。保留，运行时是否能把更多信息带入 DAG 由相应实现区核验 |
| `config/path_merge.rs:95`、`:123`，`config.rs:1746`、`:1784`、`:1862` | `regions` 结构与坐标 | `None`，显式 `[]` 被拒。每项必填 `kind`。行号 `1..=u32::MAX`，列号 `0..=u16::MAX`，起点不得晚于终点。`merge_policy` 的非空函数名与坐标互斥，同一选择器配置冲突 mode 会报错 | 保留坐标和冲突校验。建议接受 `regions=[]` 作为显式清空配置，便于覆盖 `includes` 继承的区域数组 |

顶层 `[execution_limits]`、`path_merge`、`solver`、`diagnostics`、`regions` 明确拒绝未知字段。`enumeration` 和 `outputs` 用允许键列表校验。旧 `path_merging`、`region_step_budget`、`region_options`、`regions`、`branch_region_limits`、`region_fork_limits`、`merge_policy`、`merge_enumeration` 顶层位置均已删除，仍传旧键会收到迁移错误。这里的删除属于配置迁移，现行位置的限制仍按上表生效。见 `config.rs:1887`、`:1935`、`config/path_merge.rs:13`、`:28`、`:45`。

## 建议的改动清单

1. **先关闭现用 workaround 的显式限制。** 注释或删除 75 个 `max_forks_per_branch`、129 条 `fork_limit` 及其偏置、78 个 `on_limit_reached`，以及 `vvtype.toml:32` 和 `vxsg.toml:22` 的配额表。保留 `[execution_limits]`、`strict=false` 与 IR 来源字段，使 `isla/scripts/run.mk:233` 的独立配置文件入口仍可加载。`config.rs:1909` 会拒绝把 `enabled=false` 与这些元数据放在同一表里，因此逐条注释更容易回退。
2. **删除单 binary 的隐式会话上限。** 移除 `config.rs:2031` 的 25 GB 补值。显式预算继续校验后端、步长和最小文件容量。同步核对 `isla/src/isarch/samples.rs:143` 和 `executor/sample_outputs.rs:104`，保持原输出格式可读，将 3600 秒无进展停止改为显式选项或移除该自动停止。保留显式 `.stop` 和外层时间限额。
3. **把精确投影的默认改为全量。** 将 `config.rs:1610`、`:1611`、`:1640` 和 `:2018` 的 `class_cap`、`path_cap` 改为可选上限，缺省 `None`。一并更新串行枚举、并行分区、原子停止和 `predict` 的有限计数分支。显式正数仍可用于定量导出，例如 `isla/src/isarch/fuzz/classifier.rs:95` 的 `class_cap=1`。维持 `sample_stride=1`。
4. **让完整 DAG 入口缺省尝试合并。** 从 `config/path_merge.rs:51` 和 `executor/execution_limits.rs:139`、`:374` 贯通入口默认值。优先从完整 DAG 入口启用，以缩小对其他调用方的影响。逐项处理 `executor/region_merge.rs:192` 的策略性 `Off` 和推演重试；语义不兼容时保留原守卫和片段。`Force` 会把部分拒绝变为失败，适合继续作为显式核对选项。
5. **保留已经不限的缺省值。** 保持 `config.rs:1590` 至 `:1595` 为 `None`，`config/path_merge.rs:53`、`:55`、`:61` 省略或填 `-1` 均不限，`solver.bool_proof_rlimit=0` 不限。若允许配置用 `regions=[]` 清空继承项，修改 `config/path_merge.rs:100`，在 `config.rs:2337` 的覆盖链上确认空数组确实替换旧规则。为保留 `predict` 的显式参数，把 `config.rs:1998` 和 `:2007` 的转换溢出改成解析报错。
6. **在候选合入前处理有限域。** 在 `aac06dcc:src/isarch_main.rs:688` 去掉 `map_or(64, ...)`。在候选的 `isla-lib/src/smt/finite_domain.rs:210` 独立读取功能开关与可选大小上限。完整 DAG 配置启用该能力时，缺省枚举已证明的完整有限域。当前主线尚无这两个字段，无需在现行解析器增加占位。
7. **完整 DAG 配置使用空异常过滤列表。** 保持 `config.rs:1602` 缺省 `[]`。仍需按异常筛选用例时，将筛选放到终态保存之后，避免 `isla/src/isarch/exec.rs:1933` 提前丢掉 DAG 终态。

## 复核方法

- 用 `rg --files isla/isla-lib/src/config` 枚举配置子模块，逐段读 `config.rs`、`config/path_merge.rs`、`config/region_options.rs` 的字段、`Default`、`serde`、允许键和数值转换。检索词包括 `limit|budget|quota|cap|threshold|rlimit|timeout|sampling|truncate`、`.take(`、`.min(`、`try_from`、`unwrap` 和数字比较。用执行端引用确认每个字段何时消费。
- 用 `git -C isla diff 0bc1af75 HEAD -- isla-lib/src/config.rs isla-lib/src/config` 核对父仓 gitlink 与当前检出的配置源码。当前 Isla HEAD 为 `f983744c0ceee3803eb01c956ddb29e408873f22`，父仓记录 `0bc1af751bcabbf81f9bfda44be613b9a0168160`，这三个配置文件无差异。用 `git show 0c985a9f^` 和 `git show 0c985a9f` 核对历史 8192 与 16 的移除。
- 用 `git grep`、`git log --all -G` 和候选提交的源码核对 `finite_domain_max`、`finite_domain_enumeration`。用 `rg` 统计 Sail-RISC-V 实际 TOML，并与 `git grep HEAD` 核对表数。Sail-RISC-V 检出和父仓 gitlink 均为 `d877550e7d39f2beb2fda06f6815b1a05127ad33`。上述结论均为静态源码与配置核对。
