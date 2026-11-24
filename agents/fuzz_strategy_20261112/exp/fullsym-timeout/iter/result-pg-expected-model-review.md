# P-G 并行分叉与汇合评审

**A 自己取回 B 时，共用原求解器；显著退化集中在另一线程认领 B 之后。** 本机 LOAD、`-T 64`、300 秒，关闭并行有 **53,535 次**合并尝试。强制把 B 入队再由 A 取回，实际取回 **24,318 次**、远端认领 **0 次**，仍有 **53,531 次**尝试。恢复原版名额 64 后，远端认领 **6,248 次**，合并尝试降至 **13,701 次（−74.4%）**，CPU 从 **2,034.26 增至 4,057.40 秒（1.995 倍）**。三组都结束 31 个短根；7 个翻译根中跑完正文的依次为 **7、5、0** 个。 [关闭][off] · [A 自取][one] · [名额 64][full]

用户预期里，一处成立：A 抢先取回后，B 正文走串行路径。两处有实质差异：**分叉时要先为可能跨线程的 B 准备检查点；A 真正睡眠时仍占全局名额**。而解释本次 CPU 增量的首要原因，是已认领的 B 在自己的 Z3 Context 中重建 A 已有的入口状态。名额 64 没有记录到因“无名额且无帮手”而退回串行的 `no_slot`，每秒采样的进程线程数峰值是 62。因此，等待者保留名额确实偏离预期，但本轮没有证据把主体损失归给名额耗尽。 [线程预算][budget] · [名额 64][full]

## 名额从 1 增加到 64

| 辅助名额设置 | 300 秒合并尝试 | 结束／成功根 | 翻译正文结束／启动 | CPU 秒 | 峰值 RSS（GiB） | B 认领／A 取回／导入／重跑 | 一分钟负载 前 → 后 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [关闭](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-off/summary.json) | 53,535 | 31／31 | 7／7 | 2,034.26 | 8.04 | 0／0／0／0 | 135.64 → 131.41 |
| [1，强制排队](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-reclaim1/summary.json) | 53,531 | 31／31 | 5／7 | 1,784.11 | 6.56 | 0／24,318／0／0 | 113.47 → 87.22 |
| [2](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap2/summary.json) | 48,605 | 31／31 | 6／7 | 2,077.10 | 7.43 | 484／0／479／2 | 85.36 → 43.49 |
| [4](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap4/summary.json) | 43,491 | 31／31 | 5／7 | 2,310.60 | 6.68 | 1,485／2／1,466／12 | 43.49 → 38.72 |
| [16](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap16/summary.json) | 18,498 | 31／31 | 0／7 | 3,382.31 | 2.97 | 5,724／54／5,628／59 | 38.72 → 37.81 |
| [64，原版](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap64/summary.json) | 13,701 | 31／31 | 0／7 | 4,057.40 | 3.47 | 6,248／33／6,097／98 | 34.51 → 34.14 |
| [1，原版无帮手路径](../../../../../.worktree/isla-pg-model-20261124/artifacts/m-native1/summary.json) | 53,535 | 33／33 | 7／7 | 2,074.20 | 8.24 | 0／0／0／0 | 34.14 → 51.90 |

“翻译正文结束”取 `translateAddrWithPBMT@13` 的 `execute_end`；关闭、强制自取及名额 2 至 64 的运行均未在 300 秒内提交翻译根。保留现版无帮手快路径的名额 1 对照记录了 24,323 次 `no_slot`、0 次远端认领及 0 次取回，实际提交了 2 个翻译根。该场负载不同，根数优势未作因果归因。两个关闭／强制取回的 300 秒对照，已结束根都持平，合并尝试分别差 22 次、4 次（0.041%、0.007%）。复跑中，两组都跑完正文的 5 个同任务翻译根，耗时比的中位数为 **1.006**，逐根范围 **0.878–1.082**。另 2 个取回侧的正文在边界被截断。名额 1 在简报指定的根数与尝试数口径落在 5% 内；仍不足以断言每个长根都在 5% 内，或把某场较低的 CPU 解读为自取有加速。 [配对前][offphase] · [配对后][onephase] · [首轮基线][pilot0] · [首轮取回][pilot1]

只有 1 个额外名额时（表中 2），21,601 次合格请求遇到无名额、无帮手，走直接串行，只有 484 次 B 被认领。到名额 16，认领增为 5,724 次，`no_slot` 降为 2,664 次。名额 64 时，6,248 次认领中已有 6,097 次成功导入、98 次记为重跑；还有 53 次在窗口内未用这两类结果配对。大量成功交付也要付重放成本。 [名额 2][two] · [名额 16][sixteen] · [名额 64][full]

[off]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-off/summary.json
[one]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-reclaim1/summary.json
[two]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap2/summary.json
[sixteen]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap16/summary.json
[full]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-cap64/summary.json
[offphase]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-off/root-phases.json
[onephase]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-reclaim1/root-phases.json

## 约 30% 的下降来自哪里

历史 600 秒里，增量重放候选从 46 个成功根降到 31 个，少 **32.6%**；再早的 Super-Server 原版对照，合并尝试从 62,847 降到 13,879，翻译根从 7 降到 0。根完成数、合并尝试和 CPU 时间各有自己的分母。下面按同一提交的实测 CPU 定位成本；同一条重放调用栈也可能命中锁或分配器，不能把各占比加成历史根数下降的百分比。 [600 秒增量候选][fix] · [600 秒原版对照](result-load-pfpg-600.md)

| 成本 | 本次数据 | 如何解释 |
| --- | --- | --- |
| A 侧准备、排队和取回 | 名额 1 的 90 秒窗，申请名额、捕获入口、构造任务、派发入队、尝试取回、收尾六段合计 **19.15／605.80 CPU 秒（3.16%）**。其中捕获占 **18.36 秒**。每次 CPU 中位数依次是 **1.49、729.27、2.62、2.52、1.18、6.40 微秒**。名额 64 同一组计时点合计 **1.08／1,127.14 CPU 秒**。 | 可优化的是嵌套快照。名额 1 的 40 秒采样窗中，139／3,267 栈落在捕获，132 条经过 `visit_logical_arm` 扫描事务。首次直接写盘场第 60 秒也有 169／3,035 条捕获栈，其中 152 条经过该函数。六段只覆盖所列操作，未单独计入诊断打印、准入扫描和所有析构。 [逐段计时][time1] · [本轮 perf][stack1] · [首轮 perf][pilotperf] |
| B 创建私有 Context、建立 Solver 和重放入口 | 名额 64 的 90 秒窗，3,929 次 Context 构造合计 **8.51 CPU 秒**，中位 **1.99 ms**。3,915 次在限时前结束的入口重放合计 **1,016.05／1,127.14 CPU 秒（90.14%）**，中位 **210.86 ms**。第 40 秒起独立采的 5,515 条 CPU 栈中，**5,336 条（96.75%）**直接回到 `run_b → Solver::from_checkpoint`。 | 当前原版的主因。真正并行要隔离可变求解状态，但每次从头翻译公共前缀可以避免。历史 6,360 个完整臂的重放／正文中位分别为 196.44／2.90 ms，98.7% 的认领从另一 B 发起，一段公共前缀可能重复解释多次。 [当前计时][time64] · [当前 perf][stack64] · [历史逐臂计时][old] |
| A 导入、重命名、恢复义务与初值 | 名额 64 计到 **3,857 次**成功接收后的导入区段，合计 **2.00 CPU 秒（0.18%）**，每次 CPU 中位 **0.142 ms**。名额 1 实测为 **0 次**。 | 跨命名空间交付时须保持符号和事件语义。按需重命名已生效，在这个 LOAD 窗口单独优化导入收益有限。 [逐段计时][time64] · [导入实现][receive] |
| A 睡眠与 Z3 锁竞争 | 名额 64 计到 **20,648 段**队列条件变量等待，跨线程合计 **1,721.37 墙钟秒，0.324 CPU 秒**。perf 有 **1,082／5,515** 条可识别的锁栈，其中 **1,077** 条在重放内，**870** 条同时经过重放与 Z3 符号表锁。 | 等待次数包含唤醒后复查又睡眠，同一 A 可计多段；墙钟可跨线程重叠。睡眠确实省 CPU，唤醒也没有释放全局名额。锁争用消耗的部分 CPU 已计入重放；减少重复翻译也会减少对共享表的访问。 [等待计时][time64] · [锁栈][stack64] |
| 内存、缓存与分配 | 名额 64 的 6 秒 perf 窗，331／5,515 条栈包含分配或释放，292 条在重放内。相同起始时刻的硬件采样中，名额 1／64 分别为 **6.28／3.45 次 cache-misses／千条指令**；300 秒 RSS 分别为 **6.56／3.47 GiB**，两场走到的阶段不同。 | 当前窗口看不到随名额增加而升高的每指令缓存未命中率。硬件计数只覆盖采样线程与窗口，不能从 RSS 或这两个比率给根数下降分配份额。旧线程池候选的持久缓存另有内存代价：600 秒达 41.90 GiB；短窗回收前后，Z3 分配估计从 14.93 降到 9.08 GiB。 [名额 1 硬件计数][pmu1] · [名额 64 硬件计数][pmu64] · [缓存回收候选][fix] |
| 其他执行、丢弃和认证 | 名额 64 的 90 秒窗，在上述互不嵌套的线程 CPU 计时区段之外余 **99.18 CPU 秒**，含 A/B 正文、未单列的回滚析构、日志和到限未结束的区段。300 秒有 **98 次**已认领后转本地重跑，约占认领 **1.57%**；主表各场均未记录完成的并行错误叶认证批次。 | 重跑次数不能换算成损失 CPU。旧的逐臂跟踪中，103 个直接丢弃的 B 用了 4.16 CPU 秒，占该批完整 B 的 0.29%。认证在更长窗口可能发生成本，尤其是已压低 B 认领数的候选。 [当前全程][full] · [计时区段][time64] · [历史丢弃跟踪][old] |

两个 90 秒诊断窗的 uptime 一分钟负载分别为 51.90 → 41.51、38.50 → 35.38。CPU 分段使用线程 CPU 时钟，按限时前已结束的调用累加；很短的区段接近计时器自身开销。两场均在第 40 秒对已存活超过 3 秒的线程采样 6 秒，调用栈采集继承新线程，perf 及硬件计数命令均退出 0。指标分别取并行等待的墙钟、线程 CPU 或硬件事件；锁、缓存未命中与分配属于成本成因，不能再从剩余 CPU 中重复扣除。 [采集器][runner] · [名额 1 采样设置][perf1] · [名额 64 采样设置][perf64]

**已经减少重放的候选要单独解释。** 缓存前缀后，中位重放降到 31 个事件／13.78 ms，正文中位变为 10.81 ms；600 秒却认领了 23,610 次，CPU 为关闭的 1.549 倍。该版本的 2,083 条采样栈中有 446 条经过增量重放，333 条 push 和 88 条 pop 与重放重叠，还有 1,376 条化简栈未显示增量重放帧。再加调用点门槛与缓存回收后，只认领 47 次，复跑 CPU 为 1.200 倍，翻译根全部完成，但 `translateDataAddr@6` 少 4 个成功根。**本轮测得的 90.14% 只适用于原版的完整重放，不能把这 4 个根也归因于它。** [候选逐步对照][fix]

[time1]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time1/summary.json
[time64]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time64/summary.json
[stack1]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time1/profile-40/stack-summary.json
[stack64]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time64/profile-40/stack-summary.json
[pmu1]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time1/profile-40/stat.log
[pmu64]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time64/profile-40/stat.log
[perf1]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time1/profile-40/metadata.json
[perf64]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/m-time64/profile-40/metadata.json
[pilotperf]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/reclaim1/profile-60/stack-summary.json

## 从分叉到汇合，对照三条预期

| 预期 | 判断 | 当前代码实际做什么 |
| --- | --- | --- |
| 1．A 继续，B 排队，有空位就立即跑 B | **A 继续一致，队列和准入偏离。** | `try_region` 在公共事务开始前调用 `parallel_arms::entry`。它检查开关、可移交帧、事务归属、回边、预算及默认 32 条 IR 指令的门槛。通过后先申请名额。有名额时捕获检查点，克隆 B 的入口帧，直接 `spawn_scoped`，给新线程交付任务。无名额时仅在**本普通任务**的等待者数量大于队列长度时准备并入队；否则记 `no_slot` 并就地串行。A、B 也可递归走同一套准入。 [准入][entry] · [分叉][fork] · [派发][dispatch] |
| 2．A 先到，未被领取的 B 由 A 自己跑 | **B 正文一致，派发前的准备有额外成本。** | A 拿自己这次分叉的 `JoinCell`，用互斥锁把 `Queued` 改成 `Reclaimed`。不需要在队列中搜索；已创建但尚未认领的新线程也可能输掉这次竞争。`receive` 随即返回 `Retry`，A 在原 Solver、原 Context 上执行 B，使用串行路径本来就有的逻辑臂和守卫事务。此分支在任何重命名或导入前返回。收尾时 `retire` 从队列移除对应项；若曾成功创建线程，离开线程作用域还要等它退出。名额 1 强制排队组没有创建 B 线程。 [状态机][cell] · [接收][receive] · [串行正文][local] |
| 3．B 已在途，A 睡眠、释放全局名额，醒来合并 | **睡眠和唤醒一致，释放名额偏离。** | A 若提升了初值或有多个到达片段，先取消 B 并本地重跑。入口兼容时，A 暂停路径活动计时，先帮做同一普通任务队列里的其他 B；队列为空才在 `Condvar::wait` 睡眠。B 在锁内发布结果、唤醒 cell 和队列；A 检查谓词后取结果。等待计数只增加该队列的可帮忙人数，全局 `active_threads` 保留原值。 [等待循环][queue] · [交付和唤醒][dispatch] · [接收][receive] · [全局计数][budget] |

**冻结在哪一侧付费。** 未过准入的路径不做 B 的检查点。准入成功之后，即使 B 最后被 A 取回，A 也已尝试申请名额、捕获入口，并在建立任务时额外克隆帧、建立汇合对象及派发。顶层检查点冻结迹段；嵌套臂的 `arm_error_snapshot` 要从事务里选出该逻辑臂可见的事件并附上活动条件，代价可随前缀增长。此外，遇到捕获函数异常的区域，`execute_region` 会晚一步过滤已捕获的入口，连 B 任务都可能没建。普通串行分支自身的区域帧准备和事务开销仍两边共有。 [检查点选择][capture] · [嵌套事件投影][snapshot] · [构造任务][job]

**名额上限管什么。** 普通任务、另起的 B 和根错误叶并行认证共用预算。领取用原子比较交换，帮做在现有线程上运行。普通任务在结束时减计数，B 在 `ThreadSlot` 析构时减计数并尝试补普通任务。由调度器计费的执行名额合计最多 `-T`；正常睡眠者占着名额会降低可运行并发度。进程还含协调、诊断等线程，退出交接期间也可能有新旧 OS 线程同时存在，不能用 `/proc` 的线程总数判定超额。单独把等待处改成减一会让醒来的 A 和新领名额的线程同时运行；若要实现全局借出，唤醒和帮忙执行前均须重新取得运行资格。 [名额释放][budget] · [普通任务补位][refill] · [错误叶认证][cert]

**真正发生远端认领时。** `execute_job` 先争用同一个 cell，胜者才进入 `run_b`。它创建私有 Context，从空 Solver 恢复检查点，正序重新解释各段事件、建立绑定及有限域索引，然后执行 B，导出仅含 Rust 数据的帧、后缀、错误叶和延后义务。A 成功接收后为新符号保留编号；仅当 B 有新符号且起号已与 A 冲突时才执行整包重命名。即使编号已一致，A 仍须导入后缀和义务。已认领后因入口或交付不兼容而重跑，会丢掉部分远端工作；A 抢先取回时，B 尚未进入求解器。 [B 的恢复与执行][runb] · [完整重放][replay] · [A 的接收][receive] · [后缀导入][import]

## Z3 的三个替代方案

| 方案 | 可行性与代价 | 对 LOAD 的判断 |
| --- | --- | --- |
| 共享同一个 Context，给各项操作上锁 | Z3 要求同步同一 Context 上的操作，连创建 AST、引用管理和化简都要覆盖。仅给不同 Solver 各设一把锁不能保护共同的 Context。即便原生调用逐次串行，如果还共享一个活动 Solver，A/B 的断言作用域、可变绑定和事务依然会互相干扰。可以用一个受保护的 Context 加两套求解状态，但频繁进出锁会把两臂的 Z3 段串行化。 | 不宜作为此负载的首选。历史两窗中，B 重放内的 `Z3_simplify` 就占全进程用户态 CPU 样本 64.66%／65.49%。 [官方线程契约][z3] · [历史调用栈][old] |
| 以 `Z3_translate` 复制 AST，或用 `Z3_solver_translate` 复制原生 Solver | 接口可用，须在复制期间协调源、目标 Context。分叉时在 A 线程复制，A 要等复制结束；交给 B 复制期间，A 也不能无同步地改源 Context。翻译可以复用已化简的表达式，目标端仍须建立自己的对象。只复制原生断言不能恢复 Isla 的符号绑定、枚举、有限域索引、逻辑臂投影、活动条件和下一符号号。 | 适合独立原型比较“复制一个公共前缀”与“重放该前缀”的耗时；没有现成的零拷贝分叉，也没有该方案的 LOAD 收益数据。历史独立候选已证明线程独占 Context 并增量恢复可把中位重放降到 13.78 ms，但仍未过整程验收。 [Z3 AST 接口][z3ast] · [求解器复制][z3solver] · [候选数据][fix] |
| A 挂起，将 Solver 独占交给 B | 执行可串行化，必须保证同一时刻只有一个所有者，在嵌套和取消时按原顺序恢复事务、帧和符号编号。若 A 仍有正文待执行，这会放弃 A、B 的求解重叠；若 A 已到汇合点且 B 尚未执行，直接由 A 在原线程跑 B 已具备这项收益，交接线程还要增加同步。 | 廉价或无法获益的 B 适用当前本地路径。必须同时推进两个求解分支时，各自隔离可变求解状态是必要条件；每次从头解释全部 Rust 事件是当前实现选择。 [本地执行][local] · [求解器恢复][replay] |

[entry]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge/parallel_arms.rs#L49
[fork]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge.rs#L812
[dispatch]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge/parallel_arms.rs#L364
[cell]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_arm.rs#L137
[receive]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge/parallel_arms.rs#L439
[local]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge.rs#L1432
[queue]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_arm.rs#L71
[budget]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor.rs#L1368
[refill]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor.rs#L1496
[cert]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge/parallel_errors.rs#L11
[capture]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_arm.rs#L260
[snapshot]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/smt/transaction.rs#L707
[job]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge.rs#L1406
[runb]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/executor/region_merge/parallel_arms.rs#L93
[replay]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/smt.rs#L3675
[import]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/source/isla-lib/src/smt/transaction.rs#L588
[z3]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/z3_api.h#L1681
[z3ast]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/z3_api.h#L5807
[z3solver]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/z3_api.h#L7237
[old]: result-pg-overhead-review.md
[fix]: result-pg-fix.md

## 修复判断与验收

本轮交付诊断与方案。独立分支 `perf/pg-model-20261124` 只含可复现实验的名额控制、强制排队和计时点。现有取回路径已经复用 A 的 Solver。改成等待者全局归还名额，需要同时改睡眠、帮忙、唤醒重新领名额和取消；冷启动 B 的重放仍会发生，且更多在途 B 可能扩大代价。单改等待处的计数缺乏性能依据。 [隔离补丁][patch] · [调度与等待][queue]

对生产改动，保留现有默认关闭。较小的下一项验证是使用已经有增量重放和调用点门槛的候选，在相同 LOAD 输入上固定 B 的派发策略，只改变根错误叶并行认证：可把已有 `min_error_leaves` 调高到超过该批叶数来保留顺序认证。记录每个翻译根与 `translateDataAddr@6` 的正文、认证、提交耗时。此前门槛候选仅认领 47 次却仍少 4 个成功根，复跑另起了 10 批并行认证；新试验可检验剩余差距是否来自这个独立入口。若要实行全局借出名额，应先用有积压普通任务的夹具检验等待后其他任务能启动、唤醒能重获名额、取消能退出，且总运行名额始终不超过上限。 [前一候选](result-pg-fix.md#续轮-load-600-秒) · [错误叶分批][cert]

| 简报验收 | 本轮状态 |
| --- | --- |
| 名额 1 开启与关闭差距 ≤5% | 两套 300 秒对照的已结束根数和合并尝试均满足；长根个体尾部仍有截断。 |
| 名额 64、600 秒，成功根不低于关闭、CPU ≤1.3 倍 | 本轮没有生产修复，未重跑 600 秒验收。冻结原版 300 秒已用 1.995 倍 CPU。已有独立候选的 600 秒结果是 43 对 47 根、CPU 1.200 倍，根数未达标。 |
| 整库（约定的 `i128_to_i64` 除外）、Sail I1–I5 常规／强制并行各 15 项 | 本轮验证了两个 release 构建、红测与名额隔离。未把旧候选的整库和 Sail 回归记作本轮通过。 |

## 输入、名额和计数口径

本机 `public-Super-Server`，128 个逻辑核。固定开工时 Isla `isarch@9f4a4c88a023bd42aa5379adf8d38ecdfe816b21`，Rust 1.93.1，Z3 5.4.0（`d6c9b4fbb`）。测试期间主分支另行合入有限域改动。所有对照都使用冻结版本；历史线程池、自适应派发与缓存回收候选在另一工作树。冻结输入沿用 RV64D IR、B-retry TOML、环境和 LOAD 实参，`-T 64`、逐路径 3,600 秒、默认 tactic、bincode 与详细诊断一致。每场独立缓存及输出目录，只在 TOML 副本显式设置 `arms_as_tasks`。IR 沿用来源记录，未重新生成。 [冻结实参][argv] · [环境][env] · [IR 来源](result-load-pfpg-600.md#设置和取证)

**名额如何隔离。** 原版没有独立的 B 名额选项。关闭组和名额 64 使用从该提交干净构建的 release。1、2、4、16 使用同一提交的 release 加实验开关：普通任务仍可使用全局 64 个名额；K 表示发起者加上至多 K−1 个全进程额外预留的执行名额，B 和根错误叶认证共用这一限制。原有全局名额检查仍生效，已有线程帮做队列内的 B 也沿用原规则。故 K=1 时多个普通 LOAD 任务仍能并发执行，各任务的 B 只能本地执行。强制排队场单独放宽“已有等待者”条件，用同一 `ArmQueue` 和 `JoinCell` 完成入队与取回。原版无帮手对照保留原条件。干净版上先运行取回断言，30 秒内看到 1,864 次远端认领，红测失败；加实验限制后，以“远端认领为零且实际取回大于零”核对两轮 300 秒日志。 [release 构建][stock] · [实验差异][patch] · [诊断版构建][build] · [红测][red] · [强制取回断言][test]

**300 秒如何对齐。** 主表各场顺序执行。程序限时 300 秒，外限 320 秒；短诊断窗 90／110 秒。独立计时线程在限时记录日志字节边界，向 LOAD 进程组发 TERM，另设 15 秒强制收尾。根对 `merge_root_end.attempt` 去重，严格截止在信号前。合并尝试使用收信号时 `merge_timing_summary.started`，含嵌套区域；它与 `try_region` 的正式尝试计数在相邻代码处登记。每场限时前最后的 `MERGE_STATS_SNAPSHOT.attempts` 及对应采样时段另存摘要。翻译正文按同一任务的 `translateAddrWithPBMT@13` 配对 `execute_start/end`，该阶段之后还有义务检查及提交。CPU 和峰值 RSS 用 `wait4` 只取 LOAD 进程，含信号收尾。主表关闭逐段计时及 perf；诊断窗另表给出。 [采集器][runner] · [顺序和开关][batch] · [统计程序][summary] · [翻译根阶段][phases]

**共享机噪声与复测。** 首轮直接写盘，关闭组 31 个成功根、53,535 次尝试、2,065.64 CPU 秒、8.23 GiB；强制取回组同为 31 根，53,513 次尝试、1,884.51 CPU 秒、5.12 GiB，取回 24,298 次。该对照的一分钟负载依次为 14.34 → 29.49 → 121.85。随后的名额 2 轮，采集器阻塞在 Btrfs `handle_reserve_ticket`，外限退出 137，缺少完整退出统计，残留测试进程已终止。该轮排除。主表从关闭重新开始，日志先记入匿名内存文件，到限再写回本工作树；名额 2 起在启动前预建空输出目录。主表每场都有前后 `uptime`，每秒记录 CPU、负载和系统 I/O 压力。复跑名额 1 的部分翻译根约第 44 秒才开始，即使最终合并数接近，也应结合根内耗时解释。 [首轮关闭][pilot0] · [首轮取回][pilot1] · [失效轮退出][pilotfail] · [复跑原始统计][rawdir]

[argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/argv.json
[env]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/task.json
[stock]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/build-stock.log
[patch]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/probe.patch
[build]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/build-probe.log
[red]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/red.log
[test]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/check-reclaim.py
[runner]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/run-buffered.py
[batch]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/grid-buffered.py
[summary]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/summary.py
[phases]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/root-phases.py
[pilot0]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/off/summary.json
[pilot1]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/reclaim1/summary.json
[pilotfail]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/batch.log
[rawdir]: ../../../../../.worktree/isla-pg-model-20261124/artifacts/
