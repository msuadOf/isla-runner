# 区域两臂作为任务：固定 A 存活者的 help-first 设计（只读）

## 结论

这个方向可行，但不能把区域内的 B 臂直接交给现有 `ForkSink::submit`。
它需要一个独立的区域任务协议、汇合表和确定性的符号命名方案。否则，两个从同一
checkpoint 恢复的 Solver 都会从相同的 `next_var` 开始分配 `Sym`，B 的定义在
A 的 Solver 中回放时会与 A 的定义冲突。

建议采用用户补充的 help-first 语义：入口把 B 放入可领取队列，当前线程继续 A。
存活者永远是 A。B 到达时只交付数据并退出；A 是唯一可以导入 B 后缀、构造
`JoinPlan` 和继续执行的线程。没有空闲线程时，A 在汇合点取回尚未领取的 B，按
当前的单线程顺序执行。因此不发生额外前缀回放，也不改变短区域的主要成本。

第一版必须限制为：最外层、两个臂、无嵌套、无错误叶、无延后义务，且开关默认关闭。
在先解决符号重命名和可移交到达包后，再扩展到延后义务、错误叶和嵌套。把这些情况
一并放进第一版，会让“任务能跑”掩盖汇合语义错误。

本报告只读当前 `isla/` 源码和既有实验报告；没有运行 cargo、isarch 或 scheduler，
没有计算哈希，也没有修改已有文件。已有 `result-full1h-attr.md` 的 29.00%“求解器
设置”仅是成本背景，不是本设计的性能结果。

## 现有边界和必须保留的事实

当前 `execute_region` 在一个线程和一个 `Solver` 内依次处理两个初始臂，再调用
`finish_arrivals`。区域内继续分裂的片段也由 `advance_region_arm` 的本地
`ReadyFragments` 顺序推进，并按逻辑路径排序。这正是当前 ITE 构造和历史关系稳定的
来源。

普通 `Task` 的冻结帧、`Checkpoint` 和 fork 条件可以跨线程。`start_multi` 的 worker
会新建 `Context`，用 `Solver::from_checkpoint` 回放，再运行任务。`Solver` 和
`Context` 本身不能移交：它们持有 Z3 对象和 Context 本地缓存。

区域内不能直接调用通用 `checkpoint(solver)`。该函数断言
`transaction_depth()==0`，而区域臂位于事务中。现有 `region_group_checkpoint` 和
`arm_error_snapshot` 可构造局部回放资料，但它们分别服务于组发布和错误叶认证，不能
单独充当完整的跨线程区域协议。

`freeze_frame` 和 `LocalFrame::clone` 都要求 `region_arrivals` 为空。这个限制是合理的：
挂起片段目前只允许在区域调用栈内移动。新协议不能绕过断言；它必须在 B 的所有内层
汇合已完成后，将 B 的到达帧转换为一个没有 `region_arrivals` 的冻结到达包。

当前最外层延后区域在全部臂处理完成后，先检查 `check_deferred_assertions`，再执行
`check_candidate_sat`。错误叶也由 `ArmErrorSink` 缓冲，直到根区域提交后才发布。并行
方案必须保留这个出口顺序。

## 推荐的运行模型

### 区域身份和汇合表

不要使用 `NEXT_RECORD` 或任务创建次序作为区域 id。它们在并行调度下会随抢占改变。
每个区域入口应从父路径派生稳定的 `RegionId`：

```text
RegionId {
  root_path: CanonicalTaskPath,
  ancestors: [(function, branch_pc, call_instance, occurrence)],
}

JoinKey { region_id: RegionId, join_pc: RegionPoint }
```

`occurrence` 必须来自该逻辑臂内的程序顺序计数，而不是全局原子计数。`ArmPath` 是从
根到当前片段的侧号和局部片段号序列。它沿用现有 `ReadyFragments` 使用的词典序；0 是
A，1 是 B。这样，同一输入重复运行时，区域键、到达排序和最终 DAG 都与线程调度无关。

汇合表是 `Mutex<HashMap<JoinKey, JoinCell>>`。锁只保护状态转换和到达包移动；它不在锁内
回放 trace、调用 Z3 或构造 ITE。

```text
JoinCell {
  a_owner: WorkerOrContinuationId,
  a_state: ARunning | AWaiting | AMerging | Done | Cancelled,
  b_state: Queued | Claimed | Running | Arrived | Failed | Cancelled,
  arrival_count: AtomicU8,             // 仅记录 A、B 是否已到达
  a_arrival: Option<LocalArrival>,
  b_arrival: Option<RemoteArrival>,
  notify: Condvar,                     // 只唤醒 A；A 不作阻塞等待
  cancel: AtomicBool,
}
```

`arrival_count` 用于诊断和“两个到达均已登记”的快速判断。它不决定谁执行汇合。B 即使是
最后到达者，也只把 `RemoteArrival` 放入格子、递增计数、通知 A，然后结束线程。A 使用
一次受锁保护的 `take_ready()` 原子取走两个到达包，把状态改为 `AMerging`，在锁外完成
导入和 `finish_arrivals`。这满足“固定 A 存活”和“取走全部到达”的要求。

### help-first 调度和无死锁条件

区域入口执行以下步骤。这里的 `offer_b` 不是当前 `ForkSink::submit(Task)` 的别名。

```text
enter_region(base, branch):
    key = stable_region_id(base, branch)
    cell = join_table.insert(key, owner = current_continuation)
    b_job = make_arm_job(base, side = B, key)
    arm_queue.offer_b(key, b_job)       // 先可领取，状态为 Queued
    run_A_in_current_thread(key)        // help-first：当前线程不离开 A

arrive_A(key, arrival):
    if arm_queue.claim_if_queued(key) is Some(b_job):
        run_B_in_current_thread(b_job)  // 无空闲线程时，退化为原有顺序执行
    while !join_table.b_arrived(key):
        if runtime.help_one_except(key):
            continue                    // 运行别的可领取工作，不空等
        join_table.wait_briefly(key)    // 仅在队列确实为空时等待通知
    merge_in_A(key)

arrive_B(key, remote):
    join_table.publish_B_and_notify(key, remote)
    return                              // B 不汇合，也不继续区域后缀
```

空闲 worker 可在 `Queued -> Claimed` 的 CAS 中领取 B；A 在汇合点可在相同 CAS 中取回 B。
只有一个赢家。若 B 已是 `Running`，A 不占着槽位做条件变量阻塞，而是运行别的队列项。
若所有槽位都走到等待点，至少存在两种可推进工作之一：尚未领取的 B 由某个等待 A 领取，
或已经运行的 B 能发布到达后退出。因此不存在“所有 worker 等同一汇合而没有执行者”的环。

这个结论依赖两个规则：B 永不等待自己的外层 A；等待 A 必须可帮助执行队列中的任务。
取消、panic 和超时也必须把 `BState` 变成终态并通知 A，不能只让线程消失。

现有 `MultiRuntime` 尚不具备这个接口。它的 `submit` 有空槽就立即创建线程，满额才压入
`VecDeque<Task>`；运行中的 `run` 也没有“挂起当前 continuation 后帮助一个 job”的入口。
实现时应引入 `WorkItem::{NormalTask, RegionArmJob}`、按键认领和 `help_one_except`，而不是
让 B 冒充普通终态 `Task`。`ForkSink` 可以新增受限的 `submit_region_arm`，但其实现必须把
arm job 接入上述状态机和运行时待完成计数。

### B 领取条件和工作量门槛

B 从入口起一直留在 arm 队列，直到 A 或其他 worker 的 CAS 领取它。可被其他 worker
领取的条件应同时满足：区域开关开启、形状在受支持范围内、没有取消、运行时有可用槽位，
并且 B 的静态估计工作量达到门槛。门槛防止极短臂因 Context 建立和 trace 回放而变慢。

首版采用保守门槛：只有区域的静态 IR 指令数达到可配置的最小值，且 B 到汇合点的控制流
不含调用、回边、嵌套区域或已知错误出口时，其他 worker 才可领取。无法可靠估计的区域
留在 `Queued`，由 A 到汇合点取回。后续可用已收集的“入口到汇合 IR 步数、前缀事件数、
重放时间”替换该静态门槛；不能用线程空闲时间本身改变语义。

## 求解器、trace 和帧的移交

### 两种成本路径

设 `P` 是分叉前缀的事件回放成本，`S_B` 是 B 从分叉到汇合的事件回放成本，`T_A`、`T_B`
是两个臂的解释、合并和查询成本，`J` 是最终汇合成本。

| 情形 | 墙钟近似 | 新增 CPU / 内存成本 | 说明 |
| --- | --- | --- | --- |
| A 取回未领取 B | `T_A + T_B + J` | 接近 0 | 同一线程、同一 Solver 连续推进；没有前缀或 B 后缀回放。 |
| worker 领取 B | `max(T_A, P + T_B) + S_B + J` | 至少 `P + S_B`，外加一个 Context/Solver 峰值 | B 先从入口 checkpoint 建立私有 Solver；A 在汇合时只导入 B 后缀。 |

这不是性能承诺。既有全场分账中“求解器设置”占 29.00%，所以 `P` 可能显著；但该类别不等于
一次 checkpoint 回放，不能直接把 29% 当成每臂开销。报告指标应分别记录 `P`、`S_B`、
事件数、定义数和峰值并发 Solver，才可判断门槛是否合适。

### 入口和 worker 的 Solver

在开始根区域事务之前，A 生成 `RegionEntryCheckpoint` 和冻结入口帧。B worker 用它新建
`Context` 和 `Solver::from_checkpoint`，然后只执行 B 的 guard 和 B 臂。这样避免在
`transaction_depth()!=0` 时调用通用 `checkpoint`。

`region_group_checkpoint` 只能用于已形成的本地组快照，`arm_error_snapshot` 只能用于带
guard 的错误叶认证。二者应继续服务原用途；不要把它们当作任意活动事务的可迁移保存点。

到达时 B 不发送 `Solver`、`Context`、Z3 AST 或模型。它发送下列纯 Rust 数据；所有表达式
都以 Isla 的 `Exp<Sym>`、`Val`、事件和冻结帧表示。

| 交付项 | B 如何产生 | A 如何接收和使用 |
| --- | --- | --- |
| 冻结到达帧 | 内层区域全部闭合后，确认 `region_arrivals` 为空，再 `freeze_frame` | 解冻为 B 的到达帧，作为 `finish_arrivals` 的 B 侧成员。 |
| 新增 trace 片段 | 记录入口 checkpoint 之后的事件、事件 guard、周期和符号定义 | 在 A 的根事务中，以 B 的逻辑臂标签导入；不重放公共前缀。 |
| 到达 guard | 从 B 的 `speculative_access.guard` 导出 | 以 B 的重命名后 guard 建立/验证 B 臂事务条件。 |
| 逻辑臂路径 | `ArmPath`，含嵌套侧号和片段号 | 作为唯一排序键；A 在前，B 在后，片段再按字典序。 |
| 读取、写入和内存足迹 | 冻结帧的 `LocalState`、访问日志、合并历史和带 guard 的 memory 事件 | 随帧进入现有 `JoinPlan`；不能用“B 已跑完”省略读事件。 |
| 延后义务 | B 导出义务、输入事实、出口标记和依赖定义 | A 导入定义后，将义务合入根的延后义务集合，仍在根出口统一认证。 |
| 错误叶缓冲 | B 的私有 `ArmErrorSink` 转为冻结错误叶包 | A 仅在根区域成功并通过出口认证后，按现有发布逻辑转交真实 sink。 |

### 必须先解决的符号冲突

当前 `Solver::fresh()` 只递增本地 `u32 next_var`。A 与 B 都从相同 checkpoint 恢复时，
两侧第一个新符号都有相同 id。直接把 B 的 trace 接到 A 后面，会把不同定义当作同一
`Sym`，即使 Z3 Context 从未跨线程也会产生错误约束。

因此，`RemoteArrival` 必须携带确定性的 `SymRemap`。推荐在 B 到达后对 B 的新增符号做
alpha 重命名，目标编号由 `(RegionId, ArmPath, B-local ordinal)` 的稳定顺序分配。A 在导入
前一次性重写 B 后缀、冻结帧中的 `Val`/表达式、guard、访问日志、义务、错误叶和合并
历史。随后 A 为这些编号预留连续范围，再导入 B 的事件。

不能使用“谁先领取 B 谁先从全局原子取编号”。那会让 DAG 的符号名和 trace 顺序随调度改变。
也不能为 B 猜一个固定大编号区间：它既没有可证明的上界，也会与嵌套任务冲突。重命名范围
必须在 A 按 `ArmPath` 排序后确定。这个全对象重写是首版开始编码前的 P0；没有它，不应
启动跨线程 B。

### A 的导入和现有汇合复用

导入操作需要新接口 `Solver::import_arm_suffix`，语义如下：把已重命名的 B 定义、断言和
非 SMT 事件加入 A 正在进行的根事务，并以 B 的 `LogicalArm` 记录事件归属。它不能仅调用
`Solver::from_checkpoint`，也不能把 B 的事件无条件 append 到 A 的普通 trace；当前
`finish_arrivals`/`JoinPlan` 依赖事务事件、guard 和逻辑臂归属来生成确定的 ITE。

导入完成后，A 构造 `[a_arrivals, b_arrivals]`，每侧按 `ArmPath` 排序，并调用现有
`finish_arrivals`。该函数仍负责 `JoinPlan::prepare`、`JoinPlan::construct`、局部独立组
和已批准的 ITE 发布。保持这一边界可减少重写汇合语义的范围。

## 确定性

固定 A 存活并不自动保证确定性；必须固定所有可观察顺序。

- `RegionId`、`JoinKey`、`ArmPath` 和符号重命名只依赖程序路径，不依赖 worker id、到达顺序或原子计数。
- A 永远先导入自己的路径，再导入 B。B 的多片段按 `ArmPath` 字典序导入。
- `JoinPlan` 的输入源键保持现有 `(side, index)` 语义：A 为 side 0，B 为 side 1；每侧 index 来自排序后的片段位置。
- 读事件、内存事件和错误叶都随该同一键排序。不得把 `Mutex` 中的插入顺序当作事件顺序。
- 每个 `JoinCell` 只接受每个 `ArmPath` 一次到达。重复交付、已取消交付和错误的区域键属于不变量违反，应直接 panic，而不是静默覆盖。

测试中应在相同输入上至少重复运行，并在规范化符号名后比较 region DAG、合并记录、
guard、读写事件和终态集合。不同线程数也必须得到同一 DAG；性能可不同。

## 延后义务、出口认证和局部失败

每臂的义务不能在 B 的 worker 内独立用“当前 B Solver 可 SAT”认证。它们依赖入口事实、
该臂 guard 和定义顺序，且当前语义要求最外层区域先检查全部义务、后检查候选可行性。

正确顺序是：B 导出构成义务的定义和原始义务表达式；A 完成符号重命名和 trace 导入；A 将
义务、输入事实和出口标记并入根区域的 `DeferredAssertions`；A 执行 `finish_arrivals`；仅在
最外层 A 统一调用 `check_deferred_assertions`，再调用 `check_candidate_sat`。`Unsat`、
`Unknown`、SMT 错误和 no-SMT 的 `None` 必须沿用当前区域结果规则，不能由并行路径放宽。

第一版禁用延后义务，正是为了先验证导入后的普通汇合。第二版应先做两个臂、单个义务的
导入测试，再允许真实配置。

这也为后续 P2/P3 留出边界。P2 的内层降级应把失败局限在该内层 `JoinCell`：向其 A 返回
“需要串行重放”的结果，而不是提前提交外层 A 或 B。P3 的分治检查可按固定 `ArmPath` 切分
义务集合；每次仍在原入口域认证。二者都不能把某一 worker 的局部 SAT 当作整个区域的出口
认证。

## 嵌套、错误叶、取消和逐路径超时

嵌套区域采用分层汇合表。外层 B 被 worker 领取后，B 内部的第一臂 B1 是该内层的固定
存活者，B2 是可领取任务。B1 完成内层汇合后才构成外层 B 的到达包，随后交给外层 A。
内层 `JoinKey` 的 `RegionId` 以外层 B 的 `ArmPath` 为父前缀，所以不会与 A 内部的区域混淆。

错误叶不能在 B 线程退出时直接 `ForkSink::submit`。它们与根事务一起延后，故 B 交出冻结
错误叶包，A 将其保留在该根 `JoinCell` 的缓冲中。根出口认证成功后，A 才按现有
`publish_arm_errors` 时机发布；拒绝、取消或超时则丢弃整包。首版不支持错误叶，遇到它即
关闭本次区域任务化并走现有串行/拒绝路径。

`PathTimeout` 是逐路径 `active_wall` 预算。B 的计时快照必须随冻结帧移交，不能在 A 端
归零；B 发布到达后其计时停止。A 等待或帮助其他 job 的时间不能算作 A 路径的 active
时间。需要在 continuation 进入 help/wait 前暂停 A 的 `PathTiming`，恢复 A 后再开始；否则
help-first 会错误地把排队时间计入 A 并提前超时。

取消令牌应在每个 IR 指令边界、SMT 调用前后、领取 job 前和发布到达前检查。B 在 Z3 调用中
不被另一线程强拆；它返回后发现取消就丢弃尚未发布的数据，并以 `Cancelled` 通知 A。A 收到
`Failed`、`Cancelled` 或 `PathTimeout` 时按现有根区域拒绝路径处理，首版不尝试部分提交。

## 与 `start_multi` 的接口结论

`ForkSink::submit` 证明当前运行时能安全接收普通冻结任务，但它不足以完成本设计：

- 它提交的是会运行到普通 `run` 返回的 `Task`，不是“到汇合点即回交 A”的 `RegionArmJob`。
- 它有空槽时立即 spawn，不能让 A 和 worker 对同一 B 做按键 CAS 领取。
- 当前 worker 没有可重入的 `help_one`；一个在 `run` 中等待的 A 无法帮助队列。
- `pending_tasks` 和 `active_threads` 只跟踪完整任务。区域 job 必须在领取、到达、取消和 panic 时各归还一次账，不能误触发 `wait_until_finished`。

因此可复用的是 `Context + Solver::from_checkpoint` 的 worker 启动方式、冻结帧和普通队列的
互斥/计数模式；不能直接复用 `submit` 作为完整实现。建议先给 `MultiRuntime` 加内部
`WorkItem` 和领取 API，再由新的区域 sink 调用它。保持普通 `Task` 的路径不变，开关关闭时
不创建 `JoinCell` 或 arm job。

## 最小可验证第一步

第一步只证明“B 可被异线程执行、回交 A、由 A 用现有汇合完成”，不追求真实 LOAD 提速。

范围：最外层、二臂、无嵌套、无循环、无 consumer、无错误叶、无 `region_arrivals`、无
延后义务；只支持一个 B 到达帧。配置项暂定为
`[execution_limits.path_merge].arms_as_tasks`，默认 `false`。仅当静态工作量越过门槛时允许
worker 领取；否则 A 取回 B，结果必须等同关闭开关。

```text
测试 1：双臂都正常到达。T1 和 T2 的终态、guard、寄存器、内存、读取事件和合并记录相同。
测试 2：强制 B 留队。A 取回 B，断言没有创建第二个 Context，也没有 B 后缀导入。
测试 3：强制空闲 worker 领取 B。断言 B 在线程外运行、B 退出、A 是唯一汇合者。
测试 4：让 B 先到和 A 先到各一次。规范化 DAG 和 ITE 顺序必须相同。
测试 5：让两臂各创建新符号。断言重命名后无重复定义，语义等同串行基线。
测试 6：多次运行及 T1/T2/T4 比较。规范化 DAG、事件和终态集合相同。
测试 7：B 超时、B panic 和取消。A 被唤醒，运行时账目归零，并走现有拒绝路径。
测试 8：冻结帧含 `region_arrivals`。首版必须拒绝任务化并走原路径，不能触发 freeze 断言。
```

只有这些测试通过后，才按顺序增加：延后义务导入、错误叶缓冲、单层嵌套、再递归嵌套。每加
一层都应重新比较不同线程数的规范化 DAG。

## 风险排序和实施决策

| 优先级 | 风险 | 控制措施 |
| --- | --- | --- |
| P0 | A/B 从同一 checkpoint 分配相同 `Sym`，导入后约束错误 | 先实现并测试确定性 alpha 重命名；没有它不允许异线程 B。 |
| P0 | B 的 trace 失去逻辑臂/事务归属，`JoinPlan` 构造错误 ITE | 新增 `import_arm_suffix`，将事件导入 A 的根事务和 B 的逻辑臂；复用 `finish_arrivals`。 |
| P0 | B 的定义、帧、义务或错误叶缺项 | 使用完整 `RemoteArrival`，按表逐项转移；交付后 B 不保留可发布状态。 |
| P1 | A 阻塞占满槽位，或 B 到达无人合并 | help-first 的取回、`help_one_except`、B 永不等待 A，以及终态通知。 |
| P1 | 调度改变 DAG、ITE 或读事件顺序 | 稳定 RegionId/ArmPath、A 固定先导入、所有列表显式排序。 |
| P1 | 重新回放前缀使短臂变慢或内存增大 | 默认关闭；门槛；记录 `P`、`S_B` 和峰值并发 Solver；A 取回保留零额外回放路径。 |
| P2 | 延后义务或错误叶在错误时机认证/发布 | 首版排除；随后仅由最外层 A 认证和发布。 |
| P2 | 嵌套任务化改变局部拒绝和超时语义 | 内层独立 JoinCell、逐层交付；先单层后递归。 |

最终选择是“固定 A 的 help-first fork-join”，而不是“最后到达者汇合”。理由是 A 的 Solver
已经含公共前缀和 A 后缀；B 只需导入其后缀，且 A/B 顺序天然固定。无空闲线程时它退化为
现有的单线程执行；有空闲线程时才承担 B 的 Context、前缀回放和后缀导入成本。

## 源码依据

- [普通任务和 MultiRuntime](../../../../../isla/isla-lib/src/executor.rs#L1315)：`ForkSink`、队列、worker 重建 Solver 与 `start_multi`。
- [冻结帧边界](../../../../../isla/isla-lib/src/executor/frame.rs#L128)：`Frame`、`freeze_frame` 及 `region_arrivals` 的断言。
- [checkpoint 与符号编号](../../../../../isla/isla-lib/src/smt.rs#L78)：`Sym`、`Checkpoint`、`Solver::from_checkpoint`、事务内 checkpoint 限制和本地 `fresh()`。
- [事务快照](../../../../../isla/isla-lib/src/smt/transaction.rs#L590)：`arm_error_snapshot`、`region_group_checkpoint` 和延后义务的事务边界。
- [当前区域顺序执行](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1067)：`advance_region_arm`、`execute_region`、根出口认证和错误叶发布。
- [当前汇合计划](../../../../../isla/isla-lib/src/executor/region_engine.rs#L313)：`finish_arrivals` 与 [JoinPlan](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L93)。
- [延后义务与候选认证](../../../../../isla/isla-lib/src/smt/deferred_assertions.rs#L91)：义务记录、出口标记、认证；[no-SMT 候选接口](../../../../../isla/isla-lib/src/smt/no_smt.rs#L39)。
- [现有并行度调查](result-parallelism.md) 和 [整场分账](result-full1h-attr.md)：任务空闲现象与 29.00% 求解器设置背景。
