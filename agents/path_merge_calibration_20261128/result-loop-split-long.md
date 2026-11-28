# 真实 SD／LOAD 拆片长测

**SD 段数在提前汇合时重新变为带符号守卫的多值，触发简报的停止条件。** 四片由 worker 0 串行推进，首档把仍停在 `vmem_write_addr@106` 的四片提前汇合，随后报 `Variable $42 not found`。汇合并未到达 `@298`，也未走到同片后续段，R7 的 1.5 倍门槛及 RAM 写后读待验。扩档确认挂起原因后取消，LOAD 未运行。 [首档交付与报错](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-delivery.log) · [扩档挂起证据](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1800-target-control.jsonl)

## SD 首档实测

在 `public-4090server` 用 `-T 32`，程序限时 1200 秒、调度外限 1260 秒。指令为 `sd x2, 0(x1)`（`0x0020b023`）。沿用定域实验的冻结 RV64D IR 和 `scenario.toml`。运行的是 `perf/loop-split-20261128@f5e11553` 加临时探针，Rust 1.93.1，Z3 `d6c9b4fbb`。调度器确认实际运行 893.317 秒、退出 1，无内存限额触发。排队约 20 分钟，系其他控制器持有 4090 租约。 [冻结输入来源](result-loop-split-domain.md#冻结-sd-复验) · [首档命令](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/queue-sd1200.json) · [探针](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/long-probe.patch) · [调度结果](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/scheduler-sd1200.jsonl)

表内时间以第一条计时探针为零点。写侧 PMP 取 `translateDataAddr@35 → phys_access_check → pmpCheck@0` 从入口到返回的墙钟。PTE 检查耗时为同片页表读取的 PMP 耗时之和。共享节点负载会影响单次计时。

| 段数 `n` | 单片入队（秒） | worker 0 领取（秒） | 首段到达 `@72`（秒） | PTE 检查（秒） | 首段写侧 PMP 起止（秒）／耗时 | 片段挂起（秒） |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 7.888 | 7.888 | 7.889 | 31.597 | 69.466 → 77.735／**8.269** | `@106`，79.835 |
| 2 | 79.839 | 79.839 | 79.842 | 43.273 | 189.835 → 201.691／**11.857** | `@106`，208.199 |
| 4 | 208.199 | 208.199 | 208.200 | 57.142 | 360.683 → 376.900／**16.217** | `@106`，389.672 |
| 8 | 208.199 | 389.672 | 389.673 | 65.269 | 590.289 → 607.383／**17.094** | `@106`，622.823 |

四片在 `@72` 的循环下标均为 0。第一笔 PTE 读取的 `Select` 均使用入口 RAM 版本 `0`，各片尚未到达实际的 `Store`、写成功分支 `@231` 或回边 `292→72`。因此无首段写版本可与后续段的 `Select` 比较。四片在 `@106` 挂起后，组织者开始认证 616 条延迟断言。第 889.242 秒记录 `merged`，交付 PC 仍为 `106`，随后因读取不到 `$42` 退出。该变量在冻结 IR 编码为 `zz442`，保存 `@94` 的译址结果，`@106` 正要检查它的联合构造器。 [逐片事件](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-focus.log) · [计时和 RAM 明细](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-summary.json) · [冻结 IR](../../.worktree/isla-loop-split-20261128/artifacts/sd-120/rv64d.ir#L58839)

## SD 扩档复验

保持同一冻结输入、节点和线程数，程序限时 1800 秒、调度外限 1860 秒。第二版探针补记 `pending_branch`、片段交付 PC、`@106` 的段数和调用者继续点。 [扩档命令](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/queue-sd1800.json) · [扩档探针](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/long-probe-r2.patch)

| 段数 `n` | 首段到达 `@72`（秒） | 首段写侧 PMP（秒） | `@106` 挂起帧交付（秒） |
| ---: | ---: | ---: | ---: |
| 1 | 8.729 | 7.718 | 80.721 |
| 2 | 80.724 | 11.084 | 201.408 |
| 4 | 201.410 | 15.189 | 373.824 |
| 8 | 373.824 | 18.056 | 606.402 |

四片都把 `@106` 的译址成败分支登记为 `pending_branch`，分支目标是 `@119`，区域汇合点是 `@298`。交给组织者时，四片仍保留 `pending_branch=true`。余集最后交出的三个片段 PC 均为 `106`。这条挂起通路只在普通有环组织者中有消费者。通用组织者把挂起帧送到汇合规划器，而规划器在两侧 PC 相等且调用帧一致时允许配对，即使 PC 仍在区域内。这里按 `@298` 的活跃性裁剪，导致在 `@106` 还要读取的 `$42` 被删除。 [扩档调度及挂起证据](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1800-target-control.jsonl) · [汇合配对](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_engine.rs#L793) · [局部变量裁剪](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_engine.rs#L901)

段数的判定来自运行记录与汇合代码。扩档探针在四个 `@106` 挂起点分别读到 `zz418 = 1、2、4、8`。`zz418` 在区域入口已有绑定，提前汇合时仍参与合并。合并逻辑将不同的 `I64` 收为带符号守卫的 `Val::Guarded`。首档的实际交付发生在 `@106`，因此具体段数在循环区域内就被合回。没有采到合并后的槽值，也没有观察到该值驱动回边。 [扩档变量快照](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1800-focus.log) · [首档实际交付](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-delivery.log) · [不同具体值的合并](../../.worktree/isla-loop-split-20261128/isla-lib/src/primop_util.rs#L968)

扩档仍在认证 616 条延迟断言时，已有证据足以解释首档报错和段数丢失，遂主动取消。调度器记录 1265.269 秒、退出 143、`cancelled=true`、`execution_confirmed=true`。两档调度器均已退出。 [末次认证阶段](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1800-obligation.log) · [扩档退出记录](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/scheduler-sd1800.jsonl)

## 串行原因

四片始终属于 task 275、worker 0（`ThreadId(4)`）。`n=1` 挂起后，worker 约 1.5 毫秒就领取余集。之后 `n=2`、`n=4` 挂起，worker 各在约 0.07 和 0.06 毫秒内领取下一项。调度耗时主要来自每片的译址和权限检查。上次短测从前片循环头到后片循环头的 72.635、119.244、167.508 秒中，前片的 `translateDataAddr@6` 区域结束后只剩 0.095、0.121、0.116 秒。 [本轮调度事件](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/sd1200-focus.log) · [上次事件对照](../../.worktree/isla-loop-split-20261128/artifacts/evidence/long/previous-transitions.log)

循环控制量拆片经 `concrete_consumer` 调用 `execute_region`，并行入口参数为 `None`。外层使用本 worker 的 `ReadyFragments`，余集按相同方式二分，然后由 `advance_region_arm` 在同一求解器里逐片打开带守卫的保存点。常规区域臂的 worker 入口排除有回边的区域，交付也拒绝未消费的循环分支、多个到达片段或含内存写入的事务。直接把 SD 片段送到现有 worker 无法沿用原交付语义。 [消费者入口](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L2603) · [本地片段调度](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L1378) · [worker 准入](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/parallel_arms.rs#L53) · [worker 交付](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/parallel_arms.rs#L196)

## 修复和并行方案

1. 先在串行组织者中修复挂起到交付的边界。普通有环区域由 `execute_loop_region` 消费 `pending_branch`，循环控制量拆片走 `execute_region` 的通用路径。优先让同出口的内层有环分支仅在调用方能消费它时交回上层，否则用普通的嵌套区域入口继续。只有到达本区域的真实汇合点才能按汇合点活跃性裁剪局部变量，已认证切点仍沿用原有交付。用带异常出口和跨段 RAM 读写的小 IR 核对具体段数、回边、写后读、汇合后的返回及事件顺序。 [登记挂起分支](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L752) · [有环组织者选择](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L1483) · [消费挂起分支](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge.rs#L2263) · [按区域出口裁剪局部变量](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_engine.rs#L883)
2. 并行复用现有区域臂队列与 worker 的独立求解器，固定一个组织者按原逻辑臂顺序导入。需要明确定义带守卫的 RAM 读写事件、版本、断言与错误前沿如何随片段交付，如何在导入时重命名符号，以及祖先回滚和取消时如何撤销。异常返回与不可用结果仍由原事务边界处理。先核对并行和串行的返回、条件 RAM 与事件顺序，再测真实输入的逐段耗时。 [当前交付数据](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_arm.rs#L294) · [当前导入逻辑](../../.worktree/isla-loop-split-20261128/isla-lib/src/executor/region_merge/parallel_arms.rs#L578)

## LOAD 与提交

已找到同源 LOAD 冻结输入，选用 `stop-rebase/load/scenario-B-retry.toml` 和 `ld x2, 0(x1)`（`0x0000b103`）。该 IR 与 SD 逐字节相同，场景只多两项显式的无上限设置 `step_budget=-1`、`max_merge_depth=-1`。SD 触发停止条件后，LOAD 的 600／630 秒作业未提交，`vmem_read_addr@94` 的拆片和首段耗时均待实测。 [冻结 LOAD 场景](../../.worktree/isla-stop-simplify-20261125/artifacts/stop-rebase/load/scenario-B-retry.toml) · [IR 站点](../../.worktree/isla-loop-split-20261128/artifacts/evidence/frozen-ir-sites.log)

受测提交为 Isla `f5e11553e92edcdcead01538601e634d0d83f0fa`。两版探针仅用于构建实验副本。本轮无生产源码改动或新提交，简报第 4 步的回归与格式化未触发。
