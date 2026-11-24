# P-G 嵌套臂并行的 LOAD 开销审查

**用户对实现开销的怀疑成立。** A 已经翻译过的路径前缀，每个认领 B 的线程都从头翻译一次。对本机 T64 的 6,360 次完整 B 执行逐臂计时，创建 Z3 Context、建立求解器并重放入口、执行 B 正文的 CPU 中位数依次为 **2.83、196.44、2.90 毫秒**。逐臂计算，重放与正文的比值中位数为 **63.7 倍**。在 120 秒窗口，成功导入的 B 单是入口重放就用了 **1,385 CPU 秒**。这解释了为什么多用了线程，翻译根反而迟迟不能汇合。 [逐臂计时][timing] · [冻结版 CPU 栈][cpu]

**处置为保留 P-G 缺省关闭，交付诊断与修法。** 已有本机 600 秒对照中，关闭并行完成 44 个根，其中 7 个是翻译根，用了 4,066 CPU 秒。原版 P-G 和阶段 4 都完成 31 个根、0 个翻译根，分别用了 7,021 和 8,041 CPU 秒。阶段 4 已将认领数减少 41%，仍超过基线 CPU 的 1.3 倍。要保留臂内并行并取回这部分成本，需改变执行线程持有求解器的方式。本轮在独立的诊断源码副本加入计时点，产品代码未改，600 秒修复验收、整库与 Sail I1–I5 没有新的通过结论。 [同机对照](result-stage4-nested-parallel.md) · [诊断差异][patch]

## 1. 一个 B 在执行第一条指令前做了多少工作

A 在调度前调用 `capture_arm_entry_checkpoint`。顶层冻结当前迹，已在逻辑臂内时则用 `arm_error_snapshot` 取已发布事件、本臂可见的事务事件和从外到内的活动条件。冻结后的 Rust 事件段可以用 `Arc` 共享。B 在 `run_b` 中新建私有 Context 和 Solver，`Solver::replay` 沿所有段走到最早入口，再正序访问每个事件。SMT 声明重建符号表，`DefineConst` 翻译并绑定表达式，`Assert` 在新求解器上生效。启用有限域索引时还逐事件重建索引。最后恢复下一符号号和周期，才开始 B 的事务。 [入口冻结][capture] · [事务快照][snapshot] · [恢复求解器][replay]

| 每次 B 认领后的操作 | CPU P10／中位／P90（毫秒） | 墙钟中位（毫秒） |
| --- | ---: | ---: |
| 创建 Context | 1.90／2.83／5.73 | 2.93 |
| `Solver::from_checkpoint`，含创建空 Solver 和完整重放 | 40.32／196.44／426.55 | 201.65 |
| B 正文，含臂内事务、执行和结果打包 | 1.07／2.90／7.24 | 2.98 |
| 回滚、析构及返回至调用点 | 0.85／1.89／3.10 | 1.92 |

表中 CPU 是执行 B 的线程 CPU，扣除它在等待时替别的 B 做的工作。正文不含 A 侧导入，也不累加另一线程的子臂 CPU。独立计算的逐臂重放／正文比值 P10、P90 为 19.7、119.5 倍。计时包含相邻标记的开销，完整执行的分位数不含到限仍在途的长臂。 [计时点][patch] · [原始记录][timed-raw] · [统计][timing]

每 32 个调度编号抽一份入口，共 200 份。每份中位有 **4,132 个事件、2,571 个常量定义、134.5 条断言、288 个声明或枚举定义**。每份平均另有约 1,086 个非 SMT 事件。对断言及常量定义的右侧表达式逐节点计数，中位 **15,680.5 个 AST 节点**，P10–P90 为 4,492–32,670。这里按 Isla 表达式树中的出现次数计，变量引用算一个节点。Z3 内部共享后的唯一节点数和占用字节另有口径。抽样遍历在 Context 计时前完成。 [入口分布][timing] · [计数实现][patch]

跨线程共享 A 的活动 Solver 会让两臂同时操作同一 Z3 Context、断言栈和 Isla 的事务状态。Z3 要求同一 Context 的操作由调用者同步，Isla 的常量绑定也会在首次取值时就地替换 AST。复制 AST 指针或增加引用计数，只能延长它在原 Context 中的寿命。`Z3_translate` 和 `Z3_solver_translate` 可以在源、目标都独占时搬运 AST 或原生求解器，但同样要遍历对象，还要恢复 Isla 自己的绑定、编号、有限域索引和事务条件。只复用空 Context 主要省去表中约 3 毫秒。可行的增量方案见第 5 节。 [Z3 接口及并发约定][z3api] · [Isla 常量绑定][binding] · [有限域索引][index]

## 2. 为什么有一万多次 B 启动

`try_region` 每次动态遇到符合条件的区域分叉，就有一次调度机会。原版先检查开关、区域可移交性、事务与逻辑臂是否匹配，排除回边区域等，再检查线程名额或同任务的等待者。认领后的 B 又把调度器传给内层执行。于是函数被反复调用时，同一 PC 会反复启动 B；嵌套层也可各启动自己的 B。一个静态分叉、一次合并尝试、一次成功认领是三种计数。阶段 4 在冻结前另设默认 32 条 IR 指令的静态门槛，估算可包括直接被调函数的长度。阶段 4 的另一项改动在 `parallel_errors.rs` 按连续区段并行认证根错误叶，已有 600 秒 LOAD 记录为 0 次该类并行认证。 [错误叶调度](../../../../../isla/isla-lib/src/executor/region_merge/parallel_errors.rs) · [原版与阶段 4](result-stage4-nested-parallel.md#实现) · [当前准入与递归执行][arms]

- 既有 Super-Server 窗内，仅 P-G 启动 13,947 次 B，最后快照有 13,879 次合并尝试。两次同节点基线均完成 7 个翻译根，仅 P-G 完成 0 个。本机原版 600 秒的 `range_subset@13`、`matching_pma_bits_range@22`、`range_subset@19` 单点分别启动 1,487、1,483、1,481 次。 [同节点原数](result-load-pfpg-600.md) · [本机逐点日志][oldraw]
- 本次 120 秒的 6,393 次认领中，**6,309 次（98.7%）由另一 B 的执行上下文发起**。同时沿父 B 链计层，中位 3 层、最多 6 层。编号 6336 的链是 `1646 → 1662 → 6320 → 6336`。末次入口共有 6,506 个事件，其中 6,504 个已经在此前的迹段，当前段只增加 2 个事件。新 Solver 仍访问全部 6,506 个。这组条数说明重复访问的规模，未对两臂的 AST 做内容去重。 [父子关系与入口原数][timed-raw] · [分布][timing]
- 公共前缀的重复成本按各 B 所见前缀长度**求和**。同一批祖先事件被多少个子孙认领者继承，就可能被重新翻译多少遍。深度本身不等于倍数，分叉宽度、剪枝和准入都会改变实际次数。 [重放循环][replay]

## 3. CPU 用在重放、锁还是等待

第一列使用冻结二进制的长窗。第二列用同一二进制在另一次 180 秒 LOAD 的约第 126 秒复采，覆盖当时已存在超过 8 秒的 23 个线程及其新后代。每列分母为该窗展开的所有用户态 CPU 样本。行按调用栈归属，有包含关系，两列也覆盖不同执行阶段。 [长窗明细][cpu] · [短窗明细][cpu2] · [长窗细分][detail] · [短窗细分][detail2]

| 命中的调用栈 | 长窗，8,514 条 | 短窗，12,024 条 |
| --- | ---: | ---: |
| B 入口 `run_b → from_checkpoint → replay` | 7,050（82.80%） | 11,667（97.03%） |
| 其中处理 `DefineConst` | 6,381（74.95%） | 10,544（87.69%） |
| 其中处理 `Assert`，含翻译、化简和提交 | 620（7.28%） | 1,015（8.44%） |
| 仅取上述 `Assert` 内可见 `translate_exp` 的栈 | 377（4.43%） | 597（4.97%） |
| B 重放中的 `Z3_simplify` | 5,505（64.66%） | 7,875（65.49%） |
| B 新建 Context | 0 | 48（0.40%） |
| 可识别的锁、futex 等待／唤醒函数，在 CPU 上 | 1,044（12.26%） | 2,627（21.85%） |
| 分配／释放调用链 | 529（6.21%） | 636（5.29%） |
| 可识别的条件变量等待调用，在 CPU 上 | 0 | 1（0.01%） |

**主要开销是旧定义再次触发首次取值化简。** 长窗有 5,093 条栈同时命中 B 重放、`ConstBinding::ast` 和 `Z3_simplify`。例如 B 重建后一条定义，需要读取先前定义的变量，新绑定仍标记为待化简，于是同一工作在新的 Context 再做一次。长窗 1,044 条锁栈中，1,028 条也在 B 重放内；最近调用者分别有 817 条来自 Z3 的字符串符号表，159 条来自全局参数模块，57 条来自 2 的幂的共享缓存。Z3 源码中三处都有锁，符号表按哈希分表。各 Context 的查询可以并行，仍会竞争这些共享结构。分配／释放行含正常分配成本，无法据此将该行全部归为分配器锁。 [绑定实现][binding] · [长窗锁调用者][cpu] · [符号表][z3sym] · [全局参数][z3params] · [幂缓存][z3rat]

Isla 的线程名额用原子计数，普通任务队列、每个任务的臂队列、每次汇合的 `JoinCell` 各有同步点；领取者离开队列锁后才执行。日志输出会同步，`merge_timing` 有共享统计锁，`region_cost` 的计时状态则在线程本地。长窗仅 7 条栈经过打印入口，2 条叶帧落在可识别的原子操作，未看到 Isla 统计锁成为上述锁栈的主要调用者。CPU 采样看不到睡眠时间。补测每约两秒读一次线程等待点，60 次快照共有 2,434 个线程观测，其中 1,635 个在 `futex_do_wait`（67.17%）。等待和额外计算同时存在，睡眠观测无法区分每个 futex 的所有者。 [队列与汇合][cell] · [线程名额][threads] · [等待点][wchan]

17 Hz 很难命中短操作。另用 2 毫秒 CPU 周期采样，将 591,806 个采样点按线程 ID 和单调时钟匹配到诊断标记。**90.22% 在 B 入口恢复，1.36% 在创建 B 的 Context，0.011% 在 A 已明确决定重跑后的本地 B 执行区间**。串行路径与重跑共用同一段机器码，因此用决策标记区分。三项比例的分母均为这次补测的全进程用户态采样点。 [分段明细][timing] · [匹配程序][agg]

## 4. 哪些 B 的工作会白费

| 已有本机 600 秒对照 | 认领 | 成功导入 | 认领后转串行／占认领 | 未认领先取回 |
| --- | ---: | ---: | ---: | ---: |
| 原版 P-G | 14,478 | 13,601 | 824／5.69% | 40 |
| 阶段 4 | 8,578 | 8,430 | 97／1.13% | 12 |

`try_reclaim` 只允许 `Queued → Reclaimed`，因此 A 先取回的条目上，B 线程尚未重放或执行；A 侧已经付了冻结和派发成本。B 已认领且入口仍兼容时，A 帮做其他工作或等待交付。若 A 提升初值或交付多个片段，可以取消旧 B；若 B 执行后无法导出兼容结果，A 也会重跑。取消标志沿祖先传递，已付的重放和执行成本无法收回。600 秒窗口中认领减去导入与重跑分别余 53、51，不能把这些未配对计数全算成取消。 [既有统计](result-stage4-nested-parallel.md#load-600-秒对照) · [认领状态机][cell] · [接收与重跑][receive]

本次 120 秒中有 48 次未认领取回，103 次因 B 交回空结果而串行重跑，观测到的 A 入口不兼容重跑为 0。按结局回配，直接丢弃的 103 个 B 共用 **4.16 CPU 秒**，其中 3.17 秒花在入口恢复，占完整 B 合计 1,448.93 CPU 秒的 **0.29%**。把已经导入、后来随祖先失败的后代也计入，已知白费的 B CPU 为 5.34 秒。用全进程 perf 采样点作分母，直接丢弃占 0.27%，连同后代占 0.35%。到限未确定的祖先单列为未知。历史两次 600 秒只有次数，不能用 5.69% 或 1.13% 代替浪费的 CPU 比例。 [逐臂结局与 CPU][timing]

## 5. 修法与验收边界

**改动应让处理相关 B 的线程保有已经翻译的公共前缀。** 本轮选择只交付设计。当前一次拿到名额通常就 `spawn_scoped` 一个线程；仅加线程本地缓存会随短命线程一并销毁。把 Solver 换成可长期使用的执行求解器，同时保留错误叶、嵌套帮忙和所有状态回滚，是跨越调度和 SMT 的改动。 [线程生命周期][worker] · [已有错误叶增量验证器][error-replay]

1. 在 `parallel_arms::with_worker` 和 `ArmQueue` 之间复用固定数量的执行线程。每个线程独占 Context 和对应 Solver，优先领取同一任务、同一不可变前缀的 B。保留全局线程预算，以及 T1 串行、T2 父线程帮忙的活性。帮忙者已有悬挂的父臂时，须用独立的求解状态，或在帮忙后完整恢复父臂。
2. 在 `Solver::replay` 旁维护按不可变迹段记录的恢复位置。新入口与旧入口先找顺序及事件身份均一致的最长公共前缀，回滚旧后缀，再仅翻译新增事件。保留旧段的强引用用于比较，命中条件还包括求解选项。没有公共前缀时完整重建。已有 `ArmErrorReplay::restore` 可复用比较与撤销的思路；它为验证器单独保管断言，而执行 Solver 还要恢复原生断言作用域、重绑定、枚举成员编号、下一符号号、周期、有限域索引和活动条件。
3. B 只导出本地后缀，A 按逻辑臂顺序重命名、导入。寄存器读取次序、延后义务、错误叶可达条件、初值提升及取消传播须与串行一致。首次实现先用相同长前缀、不同后缀的兄弟臂写红测，再覆盖改绑、嵌套帮忙和取消。短探针先量每次实际重放条数及 B 正文 CPU，确认省下重放后才做同机 LOAD 600 秒开／关对照。验收仍要求开启时完成根数不低于同机关闭值、CPU ≤ 1.3 倍，并通过整库（简报列明的已知失败除外）和 Sail I1–I5。

增量方案的实际收益还取决于一个线程先后收到的 B 有多少公共前缀。若只能冷启动，可在 `entry` 冻结前按同调用点的已测正文成本与前缀规模决定是否派发，让小臂继续使用 A 的 Solver。阶段 4 的指令数门槛已有同机负结果，现有数据也不足以选定一个保证根数达标的阈值。 [阶段 4 对照](result-stage4-nested-parallel.md)

## 运行与证据边界

三场均在本机 `public-Super-Server` 前台运行，T64，沿用冻结 `load2h-defchain` 的 `argv.json`、环境、RV64D IR 与 B-retry。三场均保留逐路径限时 3,600 秒、程序限时另由采集器执行。仅在配置副本的 `[execution_limits.path_merge]` 增加 `arms_as_tasks = true`，缓存及输出写入各自目录。冻结二进制为 Isla `33d18fcc`，Z3 `d6c9b4fbb`（5.4.0），Rust 1.93.1；当前审查的 `isarch` 为 `d861e248`，阶段 4 在 `3db6b6bf` 合入。计时版从 `33d18fcc` 独立检出，只加观测点，以 `cargo build --offline --locked --release -j 6 --bin isarch` 构建。原有 600 秒各臂沿用报告数据，本次短窗用于定位成本。 [冻结输入来源](result-load-pfpg-600.md#运行与退出) · [实参][argv] · [运行器][runner] · [计时版构建][build]

| 前台运行 | 程序／外限 | 前／后 uptime 一分钟负载 | 结果与适用范围 |
| --- | ---: | ---: | --- |
| 冻结版，17 Hz，全进程用户态 CPU，DWARF 32,760 字节 | 210／235 秒 | 40.04／53.79（后值为解码后补记） | 可解码 8,514 栈，首末采样相距 193.89 秒。采集器等待 perf 收尾超过 12 秒，首轮缺进程退出摘要，即时结束负载也未落盘。 |
| 诊断版，逐臂线程 CPU、事件抽样、2 毫秒 CPU 周期 | 120／165 秒 | 40.40／53.04 | 程序到限 TERM，退出 −15。perf 正常结束，记录长度分布、配对耗时、丢弃与重跑。 |
| 冻结版复核，4 毫秒 CPU 周期，DWARF 32,760 字节 | 180／210 秒 | 47.92／44.40 | 程序到限 TERM，退出 −15。计划第 50／150 秒按 PID 附着时遇短线程退出，两窗未用于统计。运行中另按稳定线程 ID 附着 5 秒且继承新线程，取得 12,024 栈，perf 退出 0。 |

计时与复核运行的负载在同机其他任务运行时记录。短窗只代表其线程与时段；三种采样的重放占比均高，精确比例随时段和采样周期而变。调用栈用原始寄存器、用户栈和 ELF CFI 展开，再用 llvm-symbolizer 补出内联帧，按最近的 B 调用点区分入口重放和臂内其他求解。原始 perf、源码差异、运行日志及计数程序均保存在 `.worktree/pg-overhead-review-20261124/`。 [首轮采集器][runner1] · [长窗记录][run1] · [诊断运行][run2] · [冻结复核][run3] · [复核窗口实参][stable]

[timing]: ../../../../../.worktree/pg-overhead-review-20261124/timed/summary.json
[cpu]: ../../../../../.worktree/pg-overhead-review-20261124/perf/stack-count-new.json
[cpu2]: ../../../../../.worktree/pg-overhead-review-20261124/windows/stack-count-new.json
[detail]: ../../../../../.worktree/pg-overhead-review-20261124/perf/detail.json
[detail2]: ../../../../../.worktree/pg-overhead-review-20261124/windows/detail.json
[timed-raw]: ../../../../../.worktree/pg-overhead-review-20261124/timed/raw.log
[wchan]: ../../../../../.worktree/pg-overhead-review-20261124/timed/wchan.jsonl
[patch]: ../../../../../.worktree/pg-overhead-review-20261124/diagnostic.patch
[agg]: ../../../../../.worktree/pg-overhead-review-20261124/timing-summary.py
[argv]: ../../../../../.worktree/pg-overhead-review-20261124/perf/argv.json
[runner1]: ../../../../../.worktree/pg-overhead-review-20261124/run-first.py
[runner]: ../../../../../.worktree/pg-overhead-review-20261124/run.py
[build]: ../../../../../.worktree/pg-overhead-review-20261124/build.log
[run1]: ../../../../../.worktree/pg-overhead-review-20261124/perf/
[run2]: ../../../../../.worktree/pg-overhead-review-20261124/timed/
[run3]: ../../../../../.worktree/pg-overhead-review-20261124/windows/
[stable]: ../../../../../.worktree/pg-overhead-review-20261124/windows/stable-argv.json
[oldraw]: ../../../../../.worktree/isla-stage4-20261124/artifacts/load-pg-600/raw.log
[capture]: ../../../../../isla/isla-lib/src/executor/region_arm.rs#L260
[snapshot]: ../../../../../isla/isla-lib/src/smt/transaction.rs#L707
[arms]: ../../../../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L47
[worker]: ../../../../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L395
[receive]: ../../../../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L437
[cell]: ../../../../../isla/isla-lib/src/executor/region_arm.rs#L71
[threads]: ../../../../../isla/isla-lib/src/executor.rs#L1371
[replay]: ../../../../../isla/isla-lib/src/smt.rs#L3662
[index]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L13
[binding]: ../../../../../isla/isla-lib/src/smt/const_binding.rs#L18
[error-replay]: ../../../../../isla/isla-lib/src/smt/arm_error_replay.rs#L25
[z3api]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/z3_api.h#L1683
[z3sym]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/util/symbol.cpp#L55
[z3params]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/util/gparams.cpp#L494
[z3rat]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/util/rational.cpp#L45
