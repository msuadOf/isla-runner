# Isla 区域合并架构独立审查

**优先处理宽度变化后过早离开区域的问题。** SW 和 SD 的正常宽度写都能在区域内通过。已有诊断显示，随后的本地重试选到了零位长，RAM 写因此被拒绝。下一步应核验这个候选的完整守卫。两小时 STORE 中，SD、SW、SH 在后续子访问重复译址，分别有 3、2、1 条路径到限。LOAD 的首要机会则是减少求具体位长时重复遍历的定义。[STORE 逐叶清单](result-store-leaf-inventory.md) · [LOAD 逐入口对照](result-concrete-length-slice.md)

| 优先级 | 结论 | 建议首先取得的结果 |
| ---|---|---|
| 1 | STORE 的 30 次拒绝集中在 6 个位置。11 次操作数重试，6 次写原语相关的状态效应记录，另有 13 次是普通 STORE 到不了的保留检查。单独放行这 13 次已有大根仍然超时的先例。 | 在写原语处用完整守卫核验零位长候选，只剪去已证不可达的片段，把可共享的后续计算放回共同区域。对保留检查单独修正准入。 |
| 2 | LOAD 有直接测到的数量级机会。独立切片候选在相同完整入口把定义展开从 35,272,264 次降到 1,623,315 次，约 21.7 倍。入口墙钟从 154.498 秒降到 133.095 秒。 | 保留这项局部收益。下一步按目标符号、锚点和前缀的有效期核对重复建表与化简，两场 600 秒的成功根均为 33。 |
| 3 | 外层汇合已经能寻找当前到达片段的最少组。根一旦把组发布为普通任务，下一个顺序区域就各自执行。已有反例预期两组、得到四叶。 | 延迟交付到一个可证明共同的后续位置，先覆盖只有两个顺序分支的反例。 |
| 4 | STORE 回到普通路径后，慢 SMT 查询值得单独处理。已有短窗见证能覆盖部分 Sat 查询。 | 从可核验的完整见证着手，以实际省去的原生检查时间衡量。Unsat 仍需证明。 |
| 5 | 循环折叠、异常捕获和严格事件顺序已有实现，也各有明确形状限制。入口分析有一处独立的复用缺陷：Force 预检和实际执行可能用同一个缓存键装入不同的常量信息。 | 共享区域分析的构造。按下面的最小场景分别扩大可合并范围，保留原有执行限制与事件语义。 |

开始审查时，Isla 子模块为干净的 `isarch@e80727c4`。审查期间主线另有更新，本文仍以指定提交核对源码与缺省。后续提交 `9a5576c9` 已合入 LOAD 锚点切片，`01027dac`、`56e7e796` 分别开启十项部分提交和跨宽度延续，`c21020be` 修订相关回归夹具。下表中的旧缺省及试验失败均有版本边界。以下源码定位以 `isla/isla-lib/src/` 为共同前缀，`executor/` 下的文件用文件名表示。实验数字来自注明的已有运行，本次只读源码、配置、场景和日志，交付这一份报告。私有候选的结果单独注明。[评审简报](brief-pm-arch-review-astra.md) · [两小时冻结实参](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/command.json)

## 从符号分支到可发布的路径

```mermaid
flowchart TD
    A[符号 Jump 或需要具体操作数] --> B[选择区域和汇合点]
    B -->|准入| C[根或子事务内建立两个互补的逻辑臂]
    B -->|准入失败| R[父臂局部拆分或根按普通分叉执行]
    C --> D[推进臂并记录寄存器、RAM 版本、事件和待证义务]
    D -->|有回边| L[分别保留已退出和仍继续的前沿]
    L --> D
    D -->|到达同一出口| J[准备汇合计划并构造一帧或多组]
    D -->|可恢复拒绝| P[撤销失败指令并保留互补前沿]
    J --> V[检查本层负责的义务和出口]
    P --> V
    V -->|成功| E[子层交给父臂，根投影事件并发布]
    V -->|未能认证| R
```

| 阶段 | 代码入口 | 数据与边界 |
|---|---|---|
| 选择入口 | `executor.rs:2780` → `region_merge.rs:667` 的 `try_region`，需要具体值时走 `symbolic_length.rs:838`、`concrete_values.rs:110` → `region_merge.rs:2411` 的 `concrete_consumer` | 普通符号跳转取最近公共后支配点，即两条可继续路径都要经过的位置，也可取虚拟函数出口。操作数消费者一般把当前指令到下一 PC 当作小区域，两臂在同一 PC 带不同守卫重试。`ir/regions.rs:692`、`region_merge.rs:2441`。 |
| 准入 | `region_summary.rs:67` 的 `function_effect_summaries`、`region_summary.rs:274` 的 `instruction_effect`、`region_merge.rs:748`、`region_merge.rs:433` 的 `preflight` | 按调用图强连通分量计算传递效应与终止摘要，入口扫描候选节点，执行前再检查实际内存、远程臂、调用与原语条件。结构分析按函数和循环模式缓存，任务保存摘要、拒绝缓存和限额（`task.rs:88`）。 |
| 臂推演 | `region_merge.rs:1190` 的 `prepare_region_base`、`region_merge.rs:1376` 的 `execute_region`，`region_engine.rs:26` 的 `branch_arm`、`region_engine.rs:45` 的 `advance_arm`、`region_engine.rs:147` 的 `close_arm` | 在保存点内运行同一个解释器。逻辑臂记录父臂、分支条件及其合取。帧通过共享数据和写时复制派生，冻结与恢复见 `frame.rs:332`、`frame.rs:203`。实际执行错误可冻结为独立错误叶，死臂撤销效果，延后模式下存活臂仍待认证。 |
| 调度与循环 | `region_engine/organizer.rs:13` 的 `ReadyFragments::new`、`region_merge.rs:1873` 的 `execute_loop_region`、`region_engine/dependencies.rs:45` 的 `attach` | recursive 和 flat 分别用栈和队列取就绪片段，共用准入和汇合。循环另有显式父子依赖、退出与继续前沿。可选的线程内外 B 臂交付经 `region_merge/parallel_arms.rs:53`、`region_arm.rs:285`、`arm_workers.rs:154`、`region_merge/parallel_arms.rs:507`，成功包的符号、义务、事件须导入父求解器。 |
| 汇合 | `region_engine.rs:373` 的 `finish_arrivals` → `region_engine/join_groups.rs:392` 的 `JoinPlan::prepare` → `region_engine/join_groups.rs:492` 的 `construct` | 先在临时符号空间准备，选定后才发布定义。状态匹配与合成在 `region_engine.rs:775` 的 `prepare_state`，使用 ITE 按守卫选择寄存器和 RAM 版本，`region_engine.rs:1284` 的 `assemble_state` 接历史后缀。不能全部合在一起时，Adaptive 可交付多个互补组。 |
| 认证和部分提交 | `region_merge.rs:825`、`region_merge.rs:888`、`region_merge.rs:912`，`region_merge/prefix_commit.rs:56`、`region_merge/prefix_commit.rs:162` | 开启延后作用域的一层负责检查义务的反例不可满足，再检查正常出口可达。部分提交在失败指令前恢复，对本段义务和每组完整守卫认证，保留 Sat 组，丢弃 Unsat 组。未判定不等于死臂。普通即时模式在臂关闭时检查，无 SMT 探索产生的候选另有语义。 |
| 发布及下游 | `region_merge/delivery.rs:5` 的 `finish`、同文件 `publish_join_groups`（52 行），`smt/transaction.rs:531`、`region_engine.rs:250`、`region_merge.rs:1134` | 嵌套组仍归父臂。根按组投影事件、补寄存器写、交付错误叶，最后一组沿当前帧继续，其余组用检查点进入普通任务队列。合并历史共享后缀（`merge_history.rs:208`），发布记录见 `merge_record.rs:125`。终态守卫枚举、并行枚举、分量分析、预测、依赖诊断、代表值选择分别在 `merge_enumeration.rs:220`、`merge_parallel.rs:44`、`merge_components.rs:167`、`merge_predict.rs:205`、`merge_glue.rs:151`、`merge_representative.rs:6`。这些模块消费已形成的路径。 |

## 哪些路径还能合并

排序优先采用真实 LOAD／STORE 的发生次数及后续代价。后四项的依据是定向场景或源码边界，没有全指令频率统计。

**1．符号写宽拆开之后，宽度无关的后续执行也被复制。** 两小时 STORE 有 `sail_mem_write@44` 6 次、`clint_store@454` 5 次 `RetryOperand`。另有 `checked_mem_write@6/@13` 各 3 次指向同一写原语的 `StateEffect`。外层日志会记录子层的拒绝，例如 SW 的根 37979 同时指出内层 37982，外层保住了已完成前缀，不能把 6 条记录都算成独立的设备写失败。SB 只写 1 B，三片叶覆盖译址异常、访问异常和成功。SD、SW、SH 的子访问宽度分别可能是 1/2/4/8、1/2/4、1/2 字节。SD 的 L17/L06 都是同一虚址表达式的访问异常且无 RAM 写，L13/L01 则分别更新 CLINT 寄存器和写 8 B RAM，只有在两种效果各自受守卫保护时才能共享成功叶。[拒绝计数](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300837) · [SW 嵌套拒绝](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92370) · [逐叶核查](result-store-merge-write.md)

源码有两个容易混淆的量。`primop.rs:4953` 的普通写把数据操作数交给 `frame.rs:637`，`memory.rs:1280` 从**数据位长**算字节数，`primop_util.rs:102` 对 `SymBits` 还要求实际长度。只把请求的 size 绑定为常量不保证数据位长已解析。现有 `symbolic_length.rs:838` 已尝试消费者事务，再由 `symbolic_length.rs:897` 在父臂保留等值和余集，或按普通分叉交付。直线代码可在最后一次使用临时值后再汇合，跨纯包装调用另有 `width_closed_continuation`，受控制流、父出口和跟踪函数限制。建议先把同一次重试的宽度、数据位长、余集和拒绝出处对齐，保留每次实际子访问，再让后面的定宽计算共享。`region_merge/consumer_continuation.rs:29`、`region_merge/consumer_continuation/width_closed.rs:180`。[模型中的拆分与子访问](../../../../../sail-riscv/model/sys/vmem_utils.sail#L226)

**诊断把拒绝定位在数据位长为零的本地重试。** 同输入诊断提交 `5d0a15aa` 记录 SW 首次选 32 位、4 B 放行，SD 首次选 64 位、8 B 放行，两者再选 0 位时均有 `operand_replay=true`、`remote=false`、`ram_version=true`，最终在 `memory.rs:366` 的零字节检查返回 false，经 `frame.rs:645` 报拒绝。SB 的 8 位成功，该探针未为 SH 复现同一拒绝。模型约定正宽，子访问切片实际长为 8 × bytes，通用变长位向量则允许空值。延后推演的 `region_merge.rs:273` 可暂时接受尚未检查的分支。应先在该完整守卫下证明长度是否可为零，优先沿切片与请求传递精确关系，仍不确定时只对会阻断合并的候选查可行性，真实可达的零宽保持原语行为。不能从“执行过推演臂”推出存在合法零宽 STORE。[SW 原始诊断](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L92771) · [SD 原始诊断](../../../../../.worktree/isla-store-merge-write-20261128/artifacts/store-merge-write/diagnosis/raw.log#L94957) · [切片契约与诊断边界](result-store-merge-write.md)

**冻结配置排除了远程臂假设。** `path_merge.arms_as_tasks` 在基点缺省为 false，冻结 TOML 和命令均未启用，`execution_limits.rs:191`、`region_merge/parallel_arms.rs:62` 要求显式启用才能分发。消费者重试本身还向 `execute_region` 传空的远程入口（`region_merge.rs:2477`）。`transferable_instruction` 确实挡住远程写，但这条假设不能指导这次 STORE 的修复。本地条件包括没有 RAM 版本、零字节、访问可能覆盖不透明区等（`region_merge.rs:484`、`memory.rs:356`）。这些条件应各自带上拒绝出处，便于区分路径条件和设备契约。[冻结配置](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml#L284) · [启动实参](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/command.json)

**2．入口会因当前调用到不了的操作拒绝整个区域。** 普通 STORE 传 `res=false`，模型在 `res & not(match_reservation(...))` 短路。冻结配置把该原语设为 `undefined : %bool`，每次调用会产生独立的符号。配置未初始化值和任意 reset 闭包使用保守效应，见 `primop/effects.rs:337`、`primop/effects.rs:347`。入口 `region_merge.rs:765` 扫描候选全部节点，遇拒绝后还可按函数和 PC 缓存（`region_merge.rs:790`），`region_summary.rs:290` 的延后检查只针对普通函数的传递效应，未覆盖当前函数中的直接原语。这解释 `@106/@218 → @135` 的 10+3 次记录。建议把依赖当前输入的拒绝留到可达指令的 preflight，任意闭包仍按其真实契约处理，生成新符号的配置值须保留每次调用的新鲜性。共享缓存只存与路径无关的结论。旧放行候选的三条大根推进约 102 万步仍未结束，减少这 13 条记录不能直接换算成完成时间。[模型条件](../../../../../sail-riscv/model/sys/vmem_utils.sail#L246) · [配置](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml#L61) · [放行前后定位](result-store-write-root-locate.md)

**3．外层最少路径数取决于哪些片段还在同一个组织者里。** `region_engine/join_groups.rs:326` 先贪心折叠，多组且未达到已证下界时，`feasible_blocks`（233 行）试不同顺序的逐个折叠，`minimum_cover`（118 行）在可行块内求最少组。它优化的是当次到达项、当前状态表示和可尝试的折叠顺序。Rust 对照穷举至 6 个成员的子集、排列与划分（`tests/region_join_plan_tests.rs:223`），没有覆盖任意二叉树或任意未来程序位置。I3 的共同外层可把四个片段收为两个标签组。冻结 I8 在严格字符串模式先按 a 发布两组，随后各按 b 保持或翻转标签，最终实得四叶，期望按 a=b 与 a≠b 分成两叶。两个普通任务已无共同的到达集合（`region_merge/delivery.rs:107`）。优先试在已知相同调用实例和后续 PC 内延迟发布，证明旧槽已死以后才丢弃，保留输入相关的返回值和轨迹。I8 没有证明需要跨任意任务、求解上下文做全局合并。[I3 形状](../../../../../isla/test/path-merge/scenarios/I3-fewest-paths-equivalent-fragments.shape) · [I8 源码](../../../../../.worktree/isla-load-long-20261126/artifacts/extra-scenes/I8-sequential-top-level-product.sail) · [I8 已有结果](result-defaults-on.md)

**4．子区域失败有三种恢复位置。** 汇合不兼容可直接交付多个组（`region_engine.rs:396`）。准入拒绝时，父臂可从原分叉点继续互补片段，子事务已执行后，能局部回滚的原因集合更小（`region_merge.rs:992`、`speculation.rs:130`、`speculation.rs:216`）。另一路在已有存活合并、有效指令边界、允许相应原因时固化前缀（`region_merge/prefix_commit.rs:29`），某些效果须沿祖先带着互补前沿交回普通执行。未产生存活合并、父层不能恢复、达到片段配额、严格事件写序等都可能迫使更早重放。建议保留原因、发生阶段、最内可恢复层和实际重放的指令数，优先减少已经完成的昂贵子调用的重放。错误叶、断言义务、超时和采样额度继续由原所有者处理。[嵌套拒绝对照](../../../../../isla/isla-lib/src/executor/tests/nested_merge_failure_tests.rs#L468) · [前缀认证对照](../../../../../isla/isla-lib/src/executor/tests/region_prefix_commit_tests.rs#L468)

**5．不同迭代次数可以合并，快路径只接纳部分循环形状。** 普通汇合仅在配置真正观察深度或回跳次数时比较相应计数（`region_engine.rs:825`）。逐轮折叠要求无限制的 Adaptive 执行和 End／函数出口，退出脊柱要求各层已有一个退出、一条继续且没有额外待处理片段（`region_merge.rs:557`、`region_merge.rs:1892`、`region_merge.rs:2121`）。已积累退出前缀又遇不支持的形状也可能报 `StateEffect`（2326 行）。未命中快路径时仍有普通有界展开，预算接近不足时部分形状可分段。建议先推广到定长后续计算前的共同内部 PC，分别保留已退出与继续组，在每个输入上核对迭代次数、首个异常、写的条数和次序。不同地址的子访问仍须执行其译址。[Rust 已有 64 轮对照](../../../../../isla/isla-lib/src/executor/tests/region_loop_segment_tests.rs#L495) · [已有 RAM 和寄存器循环形状](../../../../../isla/isla-lib/src/executor/tests/region_loop_shapes_tests.rs#L255)

**6．早返回和异常的边界取决于能否找到同一延续。** 虚拟函数出口允许同一调用的两个不同 End 汇合，函数、指令体或调用者续点不匹配时拒绝（`region_engine.rs:789`）。捕获路径支持普通返回与异常分别沿真实调用者执行后再汇合，但 `find_catcher` 要求直接调用者下一条是可识别的异常检查、有显式清异常操作和具体共同 PC，`finish_catch` 要求每个存活片段已清标志（`region_merge/exception_continuation.rs:12`、同文件 149 行）。插入透明包装、重抛至祖先或不同类异常有不同处理边界。建议先穿过已证透明的包装或转发块到同一捕获点，未捕获异常、错误终态与正常完成仍各有守卫。函数未返回也不能一律剪掉，过滤的终止调用另有白名单证明（`region_summary.rs:343`）。[返回与捕获场景](../../../../../isla/test/path-merge/scenarios/B12-caught-exception.sail) · [调用者作用域检查](../../../../../isla/isla-lib/src/executor/tests/region_exception_catch_tests.rs#L79)

**7．事件差异可以表达，强制顺序和外部回调仍会阻断汇合。** 根按逻辑臂投影访存和寄存器读取，保留逐事件守卫（`smt/transaction.rs:549`、同文件 813 行），左右 RAM 版本可用 ITE 选择（`region_engine.rs:803`）。严格寄存器顺序下，共同读序列不符、写偏序成环、relaxed 寄存器或有旧写都会被拒（`region_engine.rs:1010`、同文件 1109 行）。须严格保持顺序时，可为两种次序保留各自带守卫的事件序列，再检验每个输入只激活其原序列，不透明设备在获得可回滚的回调契约前仍应在普通执行中访问。异步臂还有独立的可转移条件：启用后若 B 含写、多个到达项、不可移交的后缀或 A 改变了基态，会转为本地处理，这是额外开销的候选来源。`region_merge/parallel_arms.rs:17`、同文件 201、528、565 行。[条件读场景](../../../../../isla/test/path-merge/scenarios/C10-load-conditional.sail) · [设备边界对照](../../../../../isla/isla-lib/src/executor/tests/region_memory_write_tests.rs#L192)

**8．Force 预检可以先装入缺少常量返回摘要的区域分析。** 普通入口在 `region_merge.rs:509` 生成缓存条目时调用 `with_constant_returns`，`validate_force_regions` 在同文件 1605 行用相同的函数／循环键插入条目，构造时只传终止调用。默认构造的常量表为 None，只有 Some 才会在完整图和裁剪图上排除常量边（`ir/regions.rs:552`、同文件 613 行）。isarch 入口确实会预检（`isla/src/isarch_main.rs:843`）。这会让有 Force 规则的函数在后续分析里保留本可消掉的边，能否因此错拒具体模型取决于 CFG，未测到错误后态。建议复用同一个按函数构造缓存条目的入口，没有 Force 规则时可在扫描全 IR 之前返回。

## 性能与重复工作

| 证据强度 | 重复在哪里，影响有多大 | 建议与判据 |
|---|---|---|
| 同键实测，LOAD | `smt/finite_domain.rs:583` 枚举投影来源，`smt/finite_domain.rs:818` 尝试候选，基点在 926 行新建单候选表，654 行从目标向下访问定义，940 行再遍历原始断言。已有 Z3 表达式投影索引（`smt/finite_domain/projection.rs:20`）与原始定义链是两层工作。原本机 600 秒探针中，71 次入口耗 488 线程秒，最慢 5 次占 345 秒，未发生原生 Z3 check。另一次 4090 对照中，同一完整入口切片后定义阶段仍耗 58.671 秒，断言投影只耗 0.215 秒。 | 切片已进入后续主线 `9a5576c9`。下一步在同一具体化入口统计 1,267 次投影调用的不同锚点数、相同子图重建数、化简独占时间，按不可变定义共享依赖顺序，对候选赋值和路径条件另行求值。复用须尊重符号重绑、保存点撤销和守卫变化（`smt/finite_domain/prefix_index.rs:335`、同文件 406 行）。不能把 95.4% 的展开降幅套到总时间，也没有数据把“其他”全部归给断言扫描。[本机测量](analysis-load-concrete-length-1128.md) · [4090 同键明细](result-concrete-length-slice.md) |
| 真实运行与局部试验，STORE | 两小时返回的 397 次原生检查合计 41,472 线程秒，另有 6 次在途，译址结果分派、PMA 区间检查、译址成功臂分别累计 11,476、8,884、6,628 线程秒。多个普通任务在非对齐子访问处重走译址。基点 `smt/witness_shadow.rs:494` 对普通深度零查询提前返回，入口分支例外。 | 先修减少重复路径的原因。对仍有必要的查询，只在池内模型满足当前全部断言和假设时交付 Sat，失败沿原策略求解。已有 850 秒左右诊断中，A 的 136 次区域外原生检查有 46 次可命中，计 685.906／4,045.716 线程秒，B 实际新增普通命中 46 次，这批任务提前取消，缺正式清单。此数是 A 已到达查询的可省上界，不能外推两小时，也不能用池未命中判 Unsat。[位置分账](analysis-store-bottleneck-1128.md) · [诊断与限制](result-store-witness-depth0.md) |
| 算法上界，汇合分组 | `region_engine/join_groups.rs:233` 会从多个起点扩展成功的有序前缀，试配时实际构造候选状态，回溯后撤销。极端情况下，多个相容成员之间的许多排列都可走完，到最后才遇到不能共存的成员，试配数可随成员数按阶乘增长。`minimum_cover` 有剩余集合记忆，它没有消除前一阶段的排列。当前未测出这占 STORE 主耗时。 | 先用已有 `FOLD_ATTEMPTS` 区分贪心、补搜、重建。扩充可证明的分组下界，或记住“活跃状态表示相同且守卫／历史对后续兼容性等效”的前缀。单按成员集合去重会漏掉顺序相关的桥接。快路径若已一组或碰到严格下界就停。保留穷举对照，在同一批片段上同时看试配数和实际输出组数。`region_engine/join_groups.rs:273`、`tests/region_join_plan_tests.rs:365`。 |
| 代码可见的全扫描，未计时 | ① 命中结构缓存的成功候选仍在 `region_merge.rs:765` 扫节点。② 每次试配在 `region_engine.rs:856` 重新收集左右所有局部量和 let 的键、排序，再比较，寄存器已有写集。③ 根一次发布 G 个组时，`smt/transaction.rs:539` 为每个组投影，556 行又遍历事务事件，共享长前缀时，读取工作可接近 G 次全迹。 | ① 静态准入结果按模型与策略缓存，动态约束仍在实际 PC 判断。② 先用共享指针相等、再用改变的槽位和已证活跃集合筛选，保留未初始化槽、可能逃逸的地址、初态与可导出的输入。③ 共同 SMT 定义保持原顺序，按逻辑臂给事件位置建索引，以共享前缀加各组后缀交付。分别计节点、槽位、事件的扫描／输出数，组数大或改动槽位很少时才有十倍空间。 |
| 保存点和循环组织，未计时 | `region_merge/prefix_commit.rs:56` 在已有有效合并且允许切点后，对合格指令建保存点、克隆帧、再提交。帧重数据已共享，不能按深复制估算。`region_merge.rs:2121` 反复沿祖先链计数并检查退出脊柱，深且未及时折叠时累计可呈平方增长。 | 先数保存点、真实切点、祖先访问量。只对经证明不可能拒绝且能整体回退的连续指令合并保存点，若祖先遍历确实昂贵，在工作节点维护深度和可折叠前缀信息，随 attach、complete 和 drain 更新。观察失败 PC、循环预算和错误叶守卫是否一致。 |

## 简洁性、复用与配置取舍

1. **让同一事实只有一个构造入口。** Force 与运行期应共用带常量返回信息的函数分析，捕获延续另用一套 CFG 选项（`region_merge/exception_continuation.rs:33`），复用必须带上分析选项。效应摘要在 `region_summary.rs:195` 手工枚举操作数、目的槽和隐式读取，`ir/regions.rs:507` 已有 `instruction_operands`。先核对隐式读、地址及 Monomorphize 的差异，再共用提取，摘要自己的效应规则仍独立。
2. **两条具体化路径共享“拆分后如何交付”。** `concrete_values.rs:173` 与 `symbolic_length.rs:897` 都有双守卫可行性、缓存重试操作数、嵌套交付、普通任务冻结。前者还记录具体选择，遇当前模型采样会报错，后者能用当前模型决定范围谓词。可复用互补片段和检查点交付，分别保留候选含义、采样语义、错误诊断。现有 `separate_nested_fragments` 就是共享入口。
3. **缩小区域协调函数的职责。** `try_region`（`region_merge.rs:667`）混合准入、计量、事务所有权、认证、交付和拒绝恢复，`concrete_consumer`（2411 行）有相似的保存点、前缀认证、回滚和交付，但有不同的候选与返回语义。优先共用“已到达的候选如何认证、何时提交”，保留根和子层的义务所有权。把 `execute_loop_region`（1873 行）中的逐轮折叠和分段从通用协调逻辑移到已有 `region_merge/loop_fold.rs:25` 所在模块。保留 `JoinPlan::prepare/construct`、`delivery::finish` 和共用解释器，它们已经把尝试与对外可见副作用分开。
4. **每个配置字段只维护一份含义。** TOML、冻结运行时快照和 CLI 手工映射多份相同字段（`config/path_merge.rs:112`、`config/region_options.rs:96`、`isla/src/isarch/region_options.rs:97`）。`RegionOptions::configure` 将一部分参数按进程冻结，`TaskState` 又持有执行策略。建议先复用同一份类型化的字段映射和缺省定义，进程级求解器选项与每任务额度保持各自生命周期。拒绝原因到恢复动作的映射已有 `speculation.rs:130`、149、216 行，可用“发生阶段＋是否已回滚＋可在哪一层重试”解释这些动作，减少分散的布尔判断。

下表列出指定基点的 `[execution_limits.path_merge]` 字段。**原生化**指实现自动选择已证明等价的做法，待显式旧配置和测试能迁移后再移除公开开关。默认值来自配置本身，冻结 STORE 有显式覆盖。[字段与缺省值](../../../../../isla/isla-lib/src/config/path_merge.rs#L112) · [运行时映射](../../../../../isla/isla-lib/src/config/region_options.rs#L96)

| 基点配置 | 缺省与作用 | 处置建议 |
|---|---|---|
| `enabled`、`strategy`、`ordered_events` | 三者均可省略，完整符号 DAG 缺省开启合并，库通用入口可关闭，策略缺省 recursive，严格事件序缺省关。 | 保留启停和可观察的顺序语义。两种组织者保留为调度与对照选项，共用同一语义实现。 |
| `max_merge_depth`、`max_fragments`、`step_budget`、`regions` | 缺省不设对应上限或区域规则。区域规则有 limit_filter、branch_limit、fork_limit、merge_policy 四种。 | 保留用户额度和局部 force/adaptive/off 语义。 |
| `partial_commit_finite_domain`、`partial_commit_unknown_z3`、`partial_commit_z3_timeout`、`partial_commit_z3_resource_exhausted`、`partial_commit_deferred_mode`、`partial_commit_retry_operand`、`partial_commit_prefix`、`partial_commit_structure`、`partial_commit_state_effect`、`partial_commit_control` | 十项在基点均关，冻结 STORE 十项全开。前五种可允许嵌套事务回滚拆分，prefix 及各原因决定已完成前缀能否保留，操作数还有独立的局部重试入口。 | 建议把相应的安全恢复变成常规路径，旧键逐步退为兼容／故障隔离选项。A 组历史试验暴露了手工夹具不变量和旧缺省断言，后续 `c21020be` 已调整夹具。手工夹具直接设置 `region_execution`（`tests/symbolic_finite_domain_tests.rs:213`），正常 `branch_arm` 安装 owner（`region_engine.rs:34`），局部拆分要求它存在（`region_merge.rs:605`）。应保留真实臂入口的 owner 不变量和显式关闭的对照。 |
| `width_closed_continuation` | 关，仅扩展已证明的纯延续。 | 按合并能力原生化。副作用、跟踪、栈边界及活跃性仍须检查。 |
| `symbolic_scalar_resolver`、`finite_domain_enumeration`、`finite_domain_ground_eval`、`merge_poison_slots`、`prune_constant_branches`、`defer_call_effect_checks` | 全开。控制标量解析、精确域、具体求值、已证无用载荷、常量边和被调函数效应延后。 | 逐项原生化已证明等价的能力，诊断保留关闭路径的对照。尤其只删除已证明不可观察的槽。`merge_concrete_values` 也缺省开，但严格值表示被 I3/I4 显式使用，先保留严格对照。 |
| `defer_exit_check`、`defer_range_proofs`、`defer_ctor_checks`、`lazy_z3_scope` | 依次为关、开、开、关。中间两项只在延后推演下产生出口义务，最后一项控制求解器作用域。 | 保留即时／延后的认证策略，范围、标签义务及惰性作用域可逐步内化为该策略的实现。撤销与出口认证须保持一致。 |
| `prefix_compact`、`loop_fold_shapes` | 均开，控制历史压缩和扩展循环折叠。 | 原生化有语义对照的形状，历史压缩保留测试参照。 |
| `arm_error_leaf` | 关，影响是否独立保留特定执行错误叶。 | 保留明确的错误输出策略。 |
| `witness_eval`、`incremental_choice_dag`、`coi_query_slicing` | 均关。后两项是选择图与约束依赖切片。 | 暂保留为性能开关，逐项证明代价和完整求解等价后再内化。见证命中必须交付可用模型。 |
| `arms_as_tasks`、`parallel.min_arm_instructions`、`parallel.arm_cost_ratio_percent`、`parallel.min_error_leaves`、`solver.arm_error_batch_size` | 并行缺省关，门槛依次 32、200%、isize 最大值，错误认证批量 64。 | 保留资源策略，可按现有成本采样自适应，不把这些门槛用作语义可合并的条件。 |
| `diagnostics` | `witness_shadow`、`witness_local_shadow`、`bool_proof_profile`、`progress`、`native_snapshot`、`call_census`、`probe_round_cost`、`probe_query_timings` 缺省关，`query_dump_sites`、`same_context_sites` 为空，`query_dump_dir`、`obligation_dump_dir` 省略。 | 保留独立的观测配置，报告可复用已有事件加拒绝出处。 |
| `enumeration` | 省略，下游有 enabled、mode、class_cap、path_cap、sample_stride、enumeration_threads、outputs、max_output_bytes、predict_probes、predict_seed、predict_domain_cap（`config.rs:1614`）。 | 保留终态输出与预测策略。枚举上限不应决定区域准入。 |

A/B/C 缺省试验的 600 秒 STORE 成功根为 A 67、A+B 59、A+C 56。A 是十项部分提交，B 是跨宽度延续，C 是选择图及查询切片。以同一语义能力为目标，A、B 有内化理由，后续主线已先开启缺省，这组数字没有证明 C 提速。A 的七个新增测试失败含依赖旧缺省的断言及上述夹具 panic，MRET 有相同的两种终态，样本次序及 `vl` 的变化仍应按语义核对。共享机计时有波动，十项同时打开无法归因到单项。[缺省试验](result-defaults-on.md) · [策略决定](analysis-defaults-on-1128.md)

## 测试覆盖与最小补例

基点 `test/path-merge/scenarios/` 有 **79 份 Sail、14 份同名 .shape**。D2 标为 TODO，运行器直接跳过，D8 另有五片段与置换覆盖。其余文件数表示仓库内的场景定义。运行器默认检查关闭、递归、平铺三种模式，支持 B64/B129，为每个有限输入重放守卫，检查返回值、声明的后态、实际生效的事件及其值是否唯一，有 .shape 时核对输入怎样分组，指定反序的场景还比较两种就绪顺序。只数叶子会漏掉错误的守卫、额外写入和错误异常。[运行器的逐输入检查](../../../../../isla/test/path-merge/run_scenarios.py#L157) · [形状与模式比较](../../../../../isla/test/path-merge/run_scenarios.py#L371)

| 场景组 | 已有覆盖 |
|---|---|
| A1–A24 | 等宽／异宽位向量、符号与具体整数、字符串、容器、联合、未初始化槽和符号长度。A23 检查定宽结果，A24 要求抽象原语按四个可行宽度保留四路。 |
| B1–B12 | 菱形、match、早返回、纯调用及寄存器读写调用、两臂固定但不同的循环次数、断言失败和捕获异常。 |
| C1–C14 | 条件及异址 RAM 读写、事件数量不同、两次写的次序、寄存器前后态与局部作用域。C14 检查独立寄存器逆序写的后态，未启用严格寄存器事件顺序。 |
| D1–D9 | 四／五片段、整数及联合桥接、重叠标签、条件读取、排列及不同树形。D2 的 TODO 不能计入运行覆盖。 |
| E1–E6、F1–F2、G1–G3、H1–H2 | 宽度经 match、包装、联合载荷、拼接和切片传给消费者，H1/H2 是单次一或两字节 RAM 访问。 |
| I1–I7 | 内层不兼容只拆局部、四片段最少两组及三标签反例、已完成前缀、约束切片、向量覆盖写。I8 在工作树外部冻结夹具中，基点场景目录止于 I7。 |

下列是可复现能力差距的最小输入设计。期望合并的例子都应与 off 模式逐输入核对，终态、事件顺序或额度对程序可见时也应比较。需要执行器控制的配置或探针，在表中注明，普通 Sail 本身无法设置求解器超时或制造非纯宿主回调。

| 缺口 | 最小 Sail 思路与能判定的结果 |
|---|---|
| 未到达的效应／真实效应 | helper 接受 `res` 并在 `res & reservation()` 后写 R。用一个自由位形成包含该条件的区域，分别传 false 和自由位。把 reservation 配成未初始化布尔原语，false 时两臂在公共出口成一叶且调用次数为零。可达时保留新鲜取值，另用带宿主计数的不可回滚原语验证推演不会提前调用。 |
| 符号宽度、零候选与共同后续 | 扩展 H2，用两个输入位决定对齐及 RAM／寄存器模拟的 MMIO，取 1 或 2 B 数据，非对齐时拆成两次 1 B。让请求 size 与切片得到的数据实际长度来自不同表达式。逐输入核对地址、宽度、数据、先后和异常，实际可达的零长访问另作负对照。对不可达零候选要求先证明其完整守卫不可满足，并记录公共后续进入次数。 |
| 不同迭代数与内部出口 | 一个 2 位上界控制同一循环执行 0–3 次，各轮写一个字节，循环后执行有观测寄存器写的公共尾段。每个输入应得到相应条数和地址，公共尾段可汇合。另设回跳额度，使一次输入恰好触限，比较原有截断。B10 只在两臂各写一个固定次数的循环。 |
| 早返回、跨层捕获及重抛 | 内层函数按两位输入提前返回、正常返回或抛 E/F，中间包装只转发，外层只捕获 E。两个正常返回与已捕获 E 在清标志后的同一位置可分组，F 保留未捕获终态，逐输入核对处理者写的寄存器与异常载荷。 |
| 带守卫的相反事件次序 | 复用 C14 的 R/S 逆序写，打开 ordered_events，在两写间插入可辨认的内存读。每个输入得到自己的顺序且恰好一次读，先保留两叶作为基准。运行器当前分开比较内存与寄存器读，缺少寄存器写与内存读之间的顺序观测，应由导出的完整迹或 Rust 对照补足（`test/path-merge/run_scenarios.py:180`）。 |
| 嵌套失败后哪一层继续 | 外层一个互补臂，另一臂先用一个菱形写寄存器，再进入 helper，helper 中先重试符号长度，再触及不可推演操作。观察外层两种输入均覆盖，前缀只执行一次，失败指令在普通执行中恰好一次，事件无重复。I5 只有一次延后模式拒绝，超时／资源耗尽另用 Rust 注入，核对义务与错误叶。 |
| 外层最少组与顺序区域 | 直接采用 I8 及其 .shape。严格字符串模式把 p/q 在第二个 if 中保持或交换，期望两组分别覆盖 a=b、a≠b，输出仍含 a。另用 3 位输入构造 6–8 个片段、一个符号桥接值和一个不能兼容的标签，更换就绪顺序，比较分组及试配数。 |
| Force 和 Adaptive 的常量信息一致 | 让纯函数恒返 false，其不可达臂有回边或不可推演原语，并在同函数另设一个可合并的符号分支。用相同模型及额度分别对该点指定 force/adaptive，核对识别到的节点与汇合点，未配置函数假设时两者应得到相同常量裁剪。需给场景运行器注入局部规则或在现有 Rust 准入夹具中核对。 |
| 并行传输与发布投影 | 同一输入的一臂写 RAM，另一臂先创建初始寄存器值，然后计算共同结果。以 arms_as_tasks 两档对照，Rust 钩子强制 B 实际被领取，比较本地重试次数、RAM 版本和单次生效的事件。再用多个片段共享同一条件读，逐组核对共同前缀和各自后缀，量化每组扫描事件数。 |

对真实 STORE，最终判据应是相同输入的异常号、故障地址、CLINT 后态、已提交 RAM 写一致，同时看新完成的子访问和未完成路径。对 LOAD，固定根、符号、世代，分别报告展开次数、入口时间与根是否完成。现有报告都没有给出基点上完整 LOAD／STORE 的新验收，本次也没有运行 cargo、isarch 或调度任务。
