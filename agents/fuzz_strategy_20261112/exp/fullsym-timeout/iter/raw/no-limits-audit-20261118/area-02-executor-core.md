只读审计已完成。目标目录所在的文件系统以 `ro` 挂载，`area-02-executor-core.md` 未创建。完整报告附在下方。源码、配置和现有报告均未修改，未运行 `cargo` 或 `isarch`。[审计简报](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-no-limits-area-02.md)

# 区域 02 执行器核心与执行限制

## 结论

共核对 **28 项现存探索限制、策略及其从属设置**，其中 **4 项在无显式配置时已生效或仍可硬触发**。库默认关闭 path merge，零指令公告默认提前退出，控制流步数和 fork 计数分别存在 `u32` 溢出终止。另有 **3 项上限已取消默认值**，即区域步数、片段数和嵌套深度，显式配置入口仍在。**保留 5 项时间、内存和诊断机制**。表后单列枚举、求解和模型表示的支持边界。

最直接的覆盖损失仍来自 workaround。当前目录有 **75 份**显式设 `max_forks_per_branch = 1`，**78 份**设 `on_limit_reached = "concretize"`，还有 **129 条** `fork_limit` 规则，其中 122 条预算为 `1`、7 条为 `0`，24 条配置采样偏置。加载这些配置后，遇到限制时，执行器只继续一个可行方向或当前模型。另一侧及其后续分支进不了 DAG。采过样的路径还会被后续区域合并拒绝。`vvtype.toml` 和 `vxsg.toml` 另各有 `Illegal_Instruction = 2` 的用例输出配额。[workaround 示例](/data1/baiyifan/workplace/isla-runner/sail-riscv/configs/isla/workarounds/vvtype.toml:22) · [合并入口的采样检查](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:451)

另外，`isla-property` 会硬编码传入 **每分支 1024 次 fork、每循环 1000 次回跳、每路径 1,000,000 个控制流步**。这是该入口的默认行为。`isarch solve-state` 则从 `ExecutionLimits::default()` 开始，再叠加显式配置。[property 入口](/data1/baiyifan/workplace/isla-runner/isla/src/property.rs:73) · [isarch 入口](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:1296)

审计以本地 Isla `f983744c`、Sail-RISC-V `d877550e` 为准。父仓 HEAD `6d6bfa4f` 固定 Isla `0bc1af75`，与本地 Isla HEAD 的差异只有 `agents/guides.md` 新增规则。五个受审源码文件与两提交一致，受审文件和 workaround 目录均无未提交差异。以下 `executor.rs` 指 `isla/isla-lib/src/executor.rs`，`executor/` 指同目录下的子目录。配置和调用方只用于核对这五个文件的缺省值及实际入口。

## 探索限制与策略

| 文件:行号 | 名称或键 | 缺省值或写死值，是否生效 | 对探索及 DAG 的影响 | 去除方案 |
| --- | --- | --- | --- | --- |
| 1. `executor/execution_limits.rs:142,419,729,802` | `max_forks_per_branch` | `None`。库缺省不生效。workaround 常用 `1`，property 用 `1024` | 同一路径重复到达同一控制流分支点时，已有 fork 数 `>= max` 即拦截。普通分支和具体化重试均受影响。不同 IR PC 各计自己的次数 | 保留显式项和 `None` 缺省。移除默认调用方和 workaround 的赋值 |
| 2. `executor/execution_limits.rs:143,724,798,845` | `max_forks_per_path` | `None`。缺省不生效 | 普通分支和具体化重试共用路径累计 fork 数。累计 `>= max` 后拦截下一次 fork，源码区域筛选不影响此项 | 保留显式项和 `None` 缺省 |
| 3. `executor/execution_limits.rs:144,646,684`、`executor.rs:1738,2140,2163` | `max_backjumps_per_loop` | `None`。库缺省不生效。property 用 `1000` | `Jump` 的 `target <= pc` 在判定方向前先计数，`Goto` 也有回边检查。加一后 `> max` 触发。抽样模式要求退出方向可满足，无可行退出则截断。有可行退出时仍可能抽到继续臂 | 保留 `None` 缺省。移除 property 固定值 |
| 4. `executor/execution_limits.rs:145,633,672,708,834`、`executor.rs:2575` | `max_path_depth` | `None`。库缺省不生效。property 用 `1_000_000` | 限制累计 `Jump`、`Goto`、首次执行的 `Call`，包含非分叉控制流，也不限于调用栈深度。计数 `> max` 时拦截，`Goto`、`Call` 直接截断 | 保留显式项和 `None` 缺省。移除 property 固定值。计数溢出另见第 23 项 |
| 5. `executor/execution_limits.rs:146,744`、`isla/isla-lib/src/config.rs:1916` | `max_fork_pct_per_branch` | `None`，缺省不生效。配置允许 `0.0..=1.0` | 比较 fork 前的分支计数和路径全部 fork 数，超过比例才拦截。具体化 fork 会增加总数，具体化入口自身不做比例检查 | 保留显式项和 `None` 缺省。比例值域可保留 |
| 6. `executor/execution_limits.rs:147,744–747` | `max_fork_pct_check_delay` | `None`。只配置比例时隐式为 `0` | 仅当累计 fork 数严格 `> delay` 才检查比例。单独设置延迟不截断 | 保留 `None`。将省略 delay 表达为显式比例项的无宽限规则 |
| 7. `executor/execution_limits.rs:148,246,300–312,413` | `regions`、`kind = "limit_filter"` | `None`。缺省无筛选。显式规则解析成空列表时无位置命中 | 只限定分支点、比例和回跳预算的作用范围。设入筛选时先清空调用方预设的两组区域预算，再应用 TOML 的显式预算 | 保留为显式预算的筛选项。删除 workaround 里的执行限制筛选 |
| 8. `executor/execution_limits.rs:149,313–324,419` | `branch_region_limits`、`kind = "branch_limit"` | 空列表，缺省不生效 | 命中多个规则取最小值，覆盖通用分支点上限。每个分支点各有预算，普通分支和具体化均可受限 | 保留空列表缺省。移除 workaround 中同类规则 |
| 9. `executor/execution_limits.rs:150,326–343,436,768,811` | `region_fork_limits`、`kind = "fork_limit"` | 空列表，缺省不生效。现有 workaround 有 129 条 | 按路径、规则序号和分支点计数，任一命中预算用尽即拦截。`0` 从首次 fork 就拦截，`1` 允许首次 fork | 移除 workaround 中整条 `fork_limit` 规则，含预算和偏置。运行时保留空列表缺省 |
| 10. `executor/execution_limits.rs:151,487–490,923–940` | `call_context_depth` | `None`。缺省省略调用上下文，单独无截断 | 在启用预算时，省略上下文或显式保留最近 N 个调用点，会让不同调用链共用部分分支或回跳计数 | 保留显式项。只在启用相关预算或抽样时使用此键 |
| 11. `executor/execution_limits.rs:152,890–900` | `branch_sampling_seed` | 写死 `0x4953_4c41_5f4c_494d`。仅在触发抽样时使用 | 与路径签名、分支作用域和采样序号一起决定优先方向。固定值只影响被选中的臂，无独立计数门槛 | 随显式抽样策略保留。无预算时无需进入此分支 |
| 12. `executor/execution_limits.rs:58,449,901–918`、`isla/isla-lib/src/config.rs:1761` | `sample_bias`、`sample_bias_direction` | 无偏置时成对交替。显式偏置分母必须 `>= 2` 且能装入 `u32` | 被压制方向获得 `1 / denominator` 的采样机会。偏好方向不可满足时可试另一侧，两侧都可满足时仍只走一侧 | 删除 workaround 的偏置。仅作为显式抽样的从属设置保留 |
| 13. `executor/execution_limits.rs:163,613,851–887`、`executor.rs:2125,2265,3131`、`executor/symbolic_length.rs:499,536` | `on_limit_reached`、`ExecutionLimitDecision` | `Truncate` 仍是缺省策略。缺省无预算时不触发。78 份 workaround 改为 `Concretize` | `Truncate` 终止当前路径。`ConcretizeBranch` 选一个守卫，`KeepCurrentModel` 丢掉剩余候选。两种采样都会标记执行域，后续可触发 `SamplingState` 拒绝合并 | 用 `Option<LimitBehavior>` 表达省略。仅在显式有限预算生效时解析处理策略，旧显式预算省略策略可沿用原行为。删除 workaround 的处理策略 |
| 14. `executor/execution_limits.rs:157,281`、`executor.rs:2030` | `path_merge.step_budget` | `None`，显式 `-1` 同样不限。旧默认 `8192` 已由 `0c985a9f` 取消 | 有预算时，普通区域可共享计数，按轮折叠可续配。耗尽可拒绝、切段或回落，影响进入区域合并记录的范围 | 保留缺省不限。配置仅接受省略、`-1` 或可表示的正数，无需恢复有限默认值 |
| 15. `executor/execution_limits.rs:156,284`、`isla/isla-lib/src/config/path_merge.rs:85`、`executor/region_merge.rs:768` | `path_merge.max_fragments` | `None`，显式 `-1` 同样不限。有限上限当前缺省不生效 | 有限值给根区域共享的额外片段留 `limit - 1` 个名额。内层汇合失败时，达到上限会拒绝继续保留片段，降低外层继续汇合的机会 | 保留缺省不限。正值仍作为显式运行选项 |
| 16. `executor/speculation.rs:32`、`isla/isla-lib/src/config/region_options.rs:59`、`executor/region_merge.rs:508` | `path_merge.max_merge_depth` | `None`，显式 `-1` 同样不限。旧默认深度 `16` 已取消 | 有限值下，候选深度 `> limit` 返回 `NestingLimit`。可达臂可能由普通分叉继续，但少一层区域汇合机会 | 保留缺省不限。正值仅显式启用 |
| 17. `executor/execution_limits.rs:252–255`、`isla/isla-lib/src/config.rs:1908–1911` | `execution_limits.enabled = false` | 省略时继续解析配置。显式 `false` 直接返回整份运行时默认，且配置表不允许其他字段 | 关闭整个表，连同 path merge 配置一道失去。用于清理 workaround 会把合并设置一并丢掉 | workaround 逐键删除执行限制。兼容保留旧总开关的显式语义 |
| 18. `executor/execution_limits.rs:153,349–379`、`executor.rs:2218–2249` | 全局 `path_merge.enabled`，局部 `Off`、`Adaptive` | **缺省 `false`，全局走 `Off`**。无局部规则。开启后全局默认 `Adaptive`，局部区域、函数和继承策略仍可覆盖 | `Off` 下普通分叉继续，两侧可达路径仍可运行，但省略区域汇合和守卫记录。区域内命中 `Off` 会拒绝当前推演。`Adaptive` 可按区域准入结果回落，在这五个文件里没有独立的固定数字阈值 | `isarch` 的 DAG 主入口缺省允许 `Adaptive`，库与调用方的接线一起核对。`Off` 仅显式启用。保留回落时的两侧守卫 |
| 19. `executor/execution_limits.rs:159`、`executor.rs:3216–3223`、`isla/src/isarch/exec.rs:1301–1302` | `region_loop_analysis` | 库缺省 `false`，直接调用库只打开 `path_merging` 后仍为 `false`。`isarch` 开合并会联动开启 | 影响回边区域分析、断言失败臂处理及区域活跃性。普通路径可继续，关闭时减少循环区域进入合并的机会 | 路径合并默认配置与循环区域分析一同接线。保留必要的可行性判定 |
| 20. `executor.rs:1578–1610,2618–2644`、`executor/task.rs:134,145` | 架构 `pc_limit` | `None`。核对到的直接启用者是测试 | 同一架构 PC 公告次数 `> limit` 时终止。符号 PC 会先分成唯一值，区域内可能因此拒绝推演 | 保留显式调试接口和 `None` 缺省。DAG 入口省略此项 |
| 21. `executor.rs:2791–2806`、`executor/frame.rs:652` | `StopConditions`、`--kill-at`、`--stop-at` | 缺省无停止规则。后两个选项由 `execute-function`、`footprint` 显式传入 | `Kill` 终止路径。`Abstract` 记录抽象调用后以 `Poison` 结束执行，省略被调函数及该路径之后的行为 | 保留定向调试用途，缺省不下发规则 |
| 22. `executor.rs:1621–1637,2692–2721,2740`、`executor/task.rs:136,154` | `zero_announce_exit` | **缺省 `true`**。到达指令公告且编码为零时生效 | 零编码臂以 `Run::Exit` 提前结束，省略指令事件及后续行为。符号编码先尝试分离零和非零两臂 | DAG 入口缺省关闭提前退出。若调用方把零当作结束哨兵，明确开启并保留其协议 |
| 23. `executor/execution_limits.rs:502,541–543`、`executor.rs:2120,2370,2583` | `control_flow_steps` 溢出 | **`u32`，无预算也递增**。由 `4,294,967,295` 再加一时 panic | 单路径可因表示范围结束，未完成的后续守卫无法进 DAG。`max_path_depth` 是 `u64`，目前先以 `u32` 计数再转宽 | 分离诊断计数和预算比较。纯诊断值可饱和，显式阈值比较用足够宽的实际数值，并避免先溢出再判限 |
| 24. `executor/execution_limits.rs:503,546–549`、`executor/frame.rs:416,684` | `total_forks` 与 fork ID 溢出 | **`u32`，无预算也分配**。同一逻辑路径由最大值再加一时 panic | 普通分支及具体化重试共享该 ID。溢出会在提交子路径前中断，当前候选和剩余子域都可能未完成 | 拓宽路径计数和 fork ID，同步检查 `Event::Fork`、分支轨迹及缓存编码。ID 不能饱和或复用 |
| 25. `executor/execution_limits.rs:504–507,560–573,652,691,782,822` | 局部预算计数和采样序号溢出 | `u32`。启用相应预算或采样后才使用 | 回跳先加后比较，极端 `u32::MAX` 可先 panic。比例跟踪和采样序号也有溢出终止点。常规有限分支预算已有先判限保护 | 先检查有限预算，再做递增。仅为确定性采样使用的序号可用定义明确的宽计数 |
| 26. `executor.rs:1142–1147,2220–2224`、`executor/speculation.rs:154,178–225` | `Force` 失败退出 | 显式规则触发，固定退出码 `86`。缺省不生效 | 校验失败或强制区域与 `Off` 冲突时整个进程退出，尚在队列中的可达路径一并失去 | 完整 DAG 探索默认使用 `Adaptive`。`Force` 保留给显式校验任务，退出码 `86` 保留为该协议的诊断值 |
| 27. `executor.rs:2999–3015`、`executor/symbolic_length.rs:89–92` | `no_smt` 的具体值要求 | `false`。缺省不生效 | 显式开启后，`Monomorphize` 仅接受可结构化确定的值。符号长度重试在候选生成前报错，相关可达子域不能继续 | 保持缺省关闭。对明确可展开的输入实现结构化完整拆分。无法继续的守卫留作未认证前沿 |
| 28. `isla/isla-lib/src/config.rs:1599,1924`、`isla/src/isarch/exec.rs:1261–1293,1352,2920,2951` | `case_quota` | `None`。两份 workaround 显式配 `Illegal_Instruction = 2` | 由 `isarch` 收尾按指令与返回类别分桶，`0` 丢整桶，超额按签名等间距取样。它减少 testcase 输出。缓存 DAG 从独立的 `resident_paths` 写出 | 取消两份 workaround 的配额。可保留显式的输出层配额，运行时 `ExecutionLimits` 无需接入 |

## 枚举、求解与支持边界

| 文件:行号 | 名称或键 | 缺省值或写死值，是否生效 | 对探索及 DAG 的影响 | 去除方案 |
| --- | --- | --- | --- | --- |
| `executor.rs:3052–3174`、`executor/symbolic_length.rs:394–449,519–535` | 具体值候选数、`finite_domain_max` | 五个文件和当前 Isla HEAD 的已跟踪 Rust、TOML 中均无 `finite_domain_max` 命中。未查到默认 `64` 的候选数上限 | 每步取一个求解模型值，剩余可满足时继续提交不等式子路径。普通执行可以重复到只剩唯一候选。显式 fork 预算仍可截断该过程 | 保留“当前值加剩余域”的递进枚举。候选分支另有实现时需按其实际提交核验 |
| `executor/symbolic_length.rs:93–122,245–347,469–486`、`executor.rs:1920–1944,2465–2492,3111–3119` | 重试支持域及区域内多候选拒绝 | 支持的算子与操作数位置为固定列表。区域内出现两个可行重试子域会拒绝当前推演。地址按访问区间、内存区域和 ITE 守卫分割，拆不动会返回原错误 | 两个可行子域可在普通执行中继续，但失去当前区域记录。未在列表的算子及无法表达的地址域会直接停在错误上 | 在区域内保留两个带守卫的片段，无法汇合时把完整前沿交给普通执行。扩展重试覆盖时保留准确的访问区间与内存分派语义 |
| `executor.rs:2195–2213,3111–3115`、`executor/symbolic_length.rs:123,424–432`、`isla/isla-lib/src/smt.rs:2292–2308` | 求解结果 `Unknown`、`rlimit`、`bool_proof_rlimit` | 这五个文件无直接 `rlimit` 默认值。相邻求解层的 `bool_proof_rlimit` 缺省 `0`，可选布尔证明不限。必需查询真返回 `Unknown` 时，`is_sat()?` 或 `is_unsat()?` 会报错 | 未证明不可行的路径可能以错误终结。跳过普通分支查询返回 `None` 时，分支入口会继续保留两侧。可选证明预算耗尽可保留原符号关系 | 维持资源预算缺省不限。必需查询未判定时保留守卫及未认证状态。Z3 的查询资源参数由求解区域复核 |
| `executor.rs:294,336,472,514,3063–3104`、`executor/symbolic_length.rs:179,196,209–242,270–278` | 位宽、索引、访问长度表示 | `64`、`128` 涉及位向量或宿主移位，访问字节数要求能装入 `u32`。`Val::Bits` 还有后端 `B::MAX_WIDTH` | 向量长度边界把合法和非法索引分开，地址投影按 64 位内存地址语义。模型宽值转换失败、访问长度不可表示时可能错误终止。源码不足以确认真实 DAG 输入是否会越过这些表示边界 | 保留索引和地址的模型语义。若实际支持域需要更宽值，应扩展表示或保留带守卫前沿。`Monomorphize` 中 `n <= 64` 注释不能当作候选数上限 |
| `executor/frame.rs:562,620,641–644`、`executor/merge_record.rs:276`、`isla/src/isarch/exec.rs:1895` | `merge_enumeration`、`collect_merge_definitions` | 两开关缺省关闭。写路径缓存时，`isarch` 会开启纯计算定义来源收集 | 表达式求值照常执行。采集开关影响 DAG、缓存与枚举能找到的定义来源。`class_cap`、`path_cap` 等后置投影额度由枚举区域审计 | DAG 路径继续保留纯计算定义来源。输出规模控制独立核对 |
| `executor.rs:957–1008,3194–3229,3838–3869` | 中断注入、Sail 终止、footprint 投影 | 中断列表缺省为空。显式注入时，同一 `TaskId` 和中断 ID 只触发一次。Sail `Exit`、`Arbitrary` 及 footprint 返回条件按各入口语义处理 | 注入器按列表顺序处理，已注入的第一个匹配项可提前返回并挡住后续项。Sail 和 footprint 的分流决定各自结果。当前没有依据把这些语义统一改成无限重试 | 保留现有模型终止与 footprint 契约。若需要探索连续或多源中断，单独明确注入模型的重复与优先级语义 |

`min_split(6)` 只调整父子任务的进度份额，两条路径都保留。线程槽满时任务进入队列。`500ms` 分支中的求解器 reset 已注释，当前仅更新时间戳。路径签名的固定位宽和哈希常量用于路径标识及抽样偏好。上述固定数值没有候选数量截断逻辑。[任务份额](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/fraction.rs:59) · [任务排队](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:1240) · [计时分支](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:2066)

## 时间、内存和诊断

| 文件:行号 | 名称或键 | 缺省值或写死值，是否生效 | 对探索及 DAG 的影响 | 处理 |
| --- | --- | --- | --- | --- |
| `executor.rs:2051–2063,3313–3319,3416–3427`、`executor/path_timing.rs:109–125` | 逐路径 `--timeout`、程序及 scheduler 外限 | 单线程库入口传 `None`，多线程入口接受可选秒数。外层时间由调用者设定 | 路径活跃墙钟到限时在下一条 IR 指令前停止，队列等待时间不计入。程序外限可终止整批 | 保留时间限制 |
| `executor.rs:1809–1835`、`isla/src/isarch_main.rs:449,546` | `--smt-timeout` | 可选。未传时该 CLI 不设单次操作限时 | 单次 Z3 操作可能因墙钟时间中断，调用点可返回求解超时 | 保留时间限制，并保留超时和未认证语义 |
| `executor.rs:2029,1404–1415` | RSS、scope 上限及内存监测 | 五个文件无 RSS 或 scope 强制阈值。限制由外层配置 | 外层内存上限可以终止进程。核心中的 `poll` 和队列采集用于观测 | 保留外部内存限制和观测 |
| `executor.rs:1840–1881,1404–1408`、`executor/speculation.rs:89–110` | `record_execution_limit`、拒绝统计、队列采样 | 限制记录受 `tracetool` 功能控制。拒绝计数受 `ISLA_STATS=1` 控制。队列诊断等待 `15s` 后继续轮询 | 记录限制原因和动作，采集队列及拒绝次数。拒绝统计自身有 `usize` 溢出断言，当前没有固定条目上限 | 诊断保留。若调整计数溢出行为，只改诊断计数 |
| `executor/frame.rs:380–385`、`executor.rs:1809–1835` | 路径超时报告及 SMT 转储符号名 | 仅在对应超时和诊断入口触发。五个文件未设置转储份数上限 | 添加诊断信息，执行终止由超时或求解错误决定 | 诊断保留。转储器或 probe 缓冲的实际上限由其所在区域核对 |

## 建议的改动清单

1. 清除默认入口对探索预算的实际注入。删除 `isla/src/property.rs:73–78` 的三个固定值。移除 `sail-riscv/configs/isla/workarounds/*.toml` 的执行预算、`on_limit_reached`、相关区域预算及偏置。删除 `vvtype.toml:32–33`、`vxsg.toml:22–23` 的输出配额。逐项编辑可保留各条配置的其他语义。
2. 将 `executor/execution_limits.rs:136,163,294,851–887` 的 `on_limit_reached` 改为显式可选策略。在 `executor.rs:2111,2252,3119` 与 `executor/symbolic_length.rs:489` 核对普通分支、具体化和重试都能在无预算时继续提交剩余域。现有采样路径的 `SamplingState` 标记仍需准确反映已发生的覆盖收缩。
3. 在 `isla/src/isarch/exec.rs:1296–1302` 为 DAG 入口接通缺省 `Adaptive` 和循环区域分析。检查 `executor/execution_limits.rs:374–379,457–468` 的默认策略和活动判断能让此配置真正进入执行器。显式 `Off`、`Force` 保留原有用途。`step_budget`、`max_fragments`、`max_merge_depth` 继续缺省不限。
4. 在 `executor/task.rs:136`、`executor.rs:1621–1637,2692–2721` 将零编码公告提前退出交给显式入口选择。需要结束哨兵的调用方通过 `with_zero_announce_exit(true)` 开启。
5. 在 `executor/execution_limits.rs:500–573,646–655,684–695` 处理计数上限。先消除无配置的控制流步数及 fork ID 溢出终止，再检查有限回跳预算的先递增后比较。fork ID 的类型改动须覆盖 `executor/frame.rs:416,684`、`Event::Fork` 与缓存消费者。
6. 在 `executor/symbolic_length.rs:89–122,324–347,469–486` 和 `executor.rs:2999–3015,3111–3119` 补齐剩余前沿交付。优先复用普通执行已有的互补守卫分叉，使一次局部推演拒绝仍能保住所有候选。无 SMT 模式保留未认证标记。
7. 保留 `executor.rs:2051–2063` 的时间安全点和外层内存上限。留用 `executor.rs:1840–1881` 与 `executor/speculation.rs:89–110` 的诊断记录，便于区分超时、配置截断和区域回落。

## 检索与复核

- 对五个文件的生产区检索 `limit|quota|budget|depth|sampling|truncate|timeout|unknown`，并检查 `take(`、`truncate(`、`MAX_`、`CAP`、`checked_add`、`saturating_`、`wrapping_`、`process::exit` 和返回错误的调用点。测试区用于定位显式配置示例。
- 顺着 `ExecutionLimits::default`、`with_config`、`is_active`、`ExecutionLimitDecision`、`record_execution_limit`、剩余候选的 `submit` 和样本输出调用点核对行为。对 workaround 的有效赋值逐键计数，用 `run.mk` 核对加载入口。
- 使用 `git rev-parse`、`git ls-tree`、`git status --short`、`git diff`、`git show 0c985a9f` 和 `git grep finite_domain_max HEAD` 核对版本、工作树、旧默认预算及当前字段存在性。本报告的结论来自源码与配置静态检查。
