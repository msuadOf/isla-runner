# scheduler 派发策略对齐（2026-11-14）

## 简化版交付（2026-11-14，m-dispatch4）

本节取代下方旧交付中“等待尚未到达的 proxy 请求”的顺序规则；下方 205 项结果保留为历史，只适用于当时实现。取消会话留下的 `queue_order`／submitted 顺序维护、未知字段严格校验、扩展外限优先级和额外监控字段已移除；原冷却、轮询、skip_blocked_head、共享追加入口保留。

当前实施：

1. driver 每次提交和接收完成结果前重读实际队列文件。controller 每选一个 WAITING 预约对象都直接重读同一文件，采用现有 QueueState 规范化与稳定 priority 降序；同级按文件顺序，不按 proxy 接收顺序，不等待尚未到达的 proxy。`queue-policy.json` 仅补实际文件路径与初始模板，未新增行号或另一套排序身份。非法修订仍沿用现有拒绝与保留最后有效值规则。
2. A 运行、B/C 等待时，将文件改为 A/C/B，接下来派 C；删 B 后 B 被取消、不会预约；把 B 的 priority 提到 9，则 B 先于 priority 0 的 C。同一 schedule 调用内，每次预约前也会重读，前次预约后删掉的 B 不会继续派发。已预约／运行项不因删行或重排重启；停止在途项仍须显式 cancel。
3. 队列项 `{"id":"C","clause":"C","timeout":"90m"}` 将原有包装命令的时长设为 90m；未写 timeout 的项沿用公共 `--timeout`。模板上的 timeout 不隐式传播给没有写 timeout 的新行。`apply_wall` 和 `freeze_job_policy` 已恢复基线原样，wall-timeout.json 的既有热改仍可覆盖启动前外限；没有更改 timeout 机制、强杀或退出码判定。
4. controller 用约二十行状态写入逻辑，在既有队列循环、完成和取消处理时原子发布 `RUN/queue-status.json`；每项仅 id/state/node/result。状态为 queued/running/finished/cancelled，预约与 staging 归入 running；详细阶段仍看既有 job state。完成、取消和已知被删除项保留；未知执行结果的 finished 项须继续查看 result.execution_confirmed。没有新增线程或轮询。

本轮只运行 scheduler 单测，不连远端、不运行真实 isarch、不碰在途 controller，不改 driver.py、不执行 Git 写操作。按仓库规则仅同步全仓状态、验证索引与可复用发现，既有实现改动保留。

### 本轮验证

- TDD 首次运行新增 7 项未通过，暴露文件改行／改 priority／删行／同轮重读与状态差异；日志 `scheduler/runtime/dispatch4-red.log`。其中 timeout 测试最初缺监督器夹具，已补齐，不能把该错误当成产品缺陷。
- 定向单测 7/7，0.071 秒；日志 `scheduler/runtime/dispatch4-green.log`。
- 真实本机进程测试 2/2，34.299 秒：一个 controller、两个追加提交进程，以及 A 运行期间把 C 移到 B 前面的热修改。完成顺序 A/C/B，C 实际命令 90m、B 公共值 60s，最终状态和结果完整。日志 `scheduler/runtime/dispatch4-process.log`。
- 首次全套 214 项，213 通过、1 项错误，186.353 秒：旧 timeout 测试仍要求已移除的 request.timeout、outcome/cores/elapsed_seconds 字段；实际 124 超时已经通过。已改为核对真实命令时长及最终 result.return_code/execution_confirmed，不恢复多余字段。日志 `scheduler/runtime/dispatch4-full.log`。
- 收尾补齐了完成／显式取消前的实际文件重读，以及 driver 循环入口重读，随后重新跑全套。
- **最终全套 214/214 PASS，退出 0，187.211 秒**；日志 `scheduler/runtime/dispatch4-final.log`。`git diff --check` 通过，收尾未发现本候选工作树的残留测试进程。命令如下，仍只向单测及其子进程临时注入 eatmydata：

```bash
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" \
  python3 -m unittest discover -s scheduler/tests -v \
  > scheduler/runtime/dispatch4-final.log 2>&1
```

适用对象为本候选工作树 `be23ccae` 加当前未提交修改；环境变量只读复用主工作区监督脚本，其余 scheduler 代码和快照来自候选树。不外推真实节点性能或断电持久性。旧 controller 使用已冻结代码，本轮源码修改不会替换它们，下一批启动才取得新行为。

### 增量检查

已核对本轮增量，未发现未关闭的致命问题；apply_wall／freeze_job_policy 的语法树与基线完全一致。排序仅作用于 WAITING，取消先于资源重试门槛处理，预约与在途任务保留原资源保护。未知字段保持宽松处理，监控只用既有原子写函数。

### 建议（未实现）

- 未知字段继续按现有规则保留；如以后需要抓拼写错误，可单独讨论字段校验。
- 如以后需要细分 timeout 强杀退出码，可单独完善结果归类，本轮保持原判定。

## 先前交付与验证（历史）

在 `.worktree/sched-dispatch-20261114`、分支 `sched-dispatch-20261114` 的 `be23ccae` 基础上实施。仅修改候选树的 `scheduler/`，另按简报新增本报告；不修改主工作区、T1 driver、运行目录或在途 controller，不提交或合并。

## 现状与差距

| 简报要求 | 修改前核对结果 | 本次处理 |
| --- | --- | --- |
| 1. 队首、节点 priority 顺序 | 节点选择已满足：QoS 从可准入节点选最高 priority，同级平滑加权；任务 priority 已有，但请求按随机 UUID 文件名入库，同级不保证队列文件顺序 | 保留节点策略；controller 按队列策略中的 priority 和文件顺序派发，前项 proxy 请求未到时也等待 |
| 2. 沿用原有准入 | 已满足：动态他人占用、reserved_cores、预约与实测取 max、max_jobs、drain／资源暂停及原任务资源保护均已有 | 用户在本会话确认：任务调度阈值为 `max(1, cores // 2)`，预约仍为完整 cores；不改门槛或重写资源判断 |
| 3. 立即处理下一任务、节点冷却 | 异步执行并继续扫描已满足；节点冷却缺失，连续请求可全部预约到同一节点 | 补节点冷却，全局默认 5 秒，0 关闭，节点可覆盖；冷却中的高优先级节点让位给其他节点 |
| 4. 全满轮询、严格队首 | 原控制循环约 50ms 都尝试预约，且队首不可接时继续扫描后项 | 增加默认 10 秒准入重试，默认队首阻塞，开关允许跳过；取消、配置监视和结果收集仍持续 |
| 5. queue-depth 负数不限 | 已满足，来自基线提交 be23ccae | 保留，不重做；README 补充 1 会将批次串行化 |

多个提交方：已有 `--queue-file` 热队列和 `--watch-queue`，单个所有者启动一次 driver/controller 即可；但 `atomic_json` 单独使用没有读改写锁，并发追加会丢更新。新增锁内合并入口，并让初次初始化使用同一把锁。保留每节点单个 controller 的 owner 约束，不尝试共享节点 owner 或在途接管。

## 实施方案与范围

1. 先写失败测试，再补实现；模拟时钟覆盖冷却、重试、队首与热改。
2. `native/qos.py` 只在原准入条件上增加冷却过滤，成功预约时记录单调时钟；不等待实际 CPU 展开。
3. `native/controller.py` 保存最近准入失败时刻，按队列顺序扫描；取消优先处理，避免队首阻塞延迟取消后项。
4. `native/common.py` 验证配置，`native/live.py` 按原热更事务发布。`nodes.conf` 显式列出默认值。
5. `native/queue.py` 提供带锁追加和初始化；`scripts/append_queue.py` 提供只写文件的 CLI。`scripts/run_remote.py` 只调整队列初始化。
6. 运行 scheduler 单元测试并检查本次增量中的致命问题。验证结果另记下节，不将实施完成写作测试通过。

## 最终配置与行为

配置名字沿用简报，无改名：

- `[native].dispatch_cooldown_seconds`：缺省 5，有限非负秒数；`[[nodes]].dispatch_cooldown_seconds` 覆盖全局，0 表示关闭。
- `[native].poll_interval_seconds`：缺省 10，有限正秒数。
- `[native].skip_blocked_head`：缺省 false，布尔值。

以上均可热改。调短或调长间隔从最近失败时刻计算，冷却从节点最近成功预约时刻计算，原预约和在途 attempt 不变。全节点冷却也视为本次无节点可接，按 poll_interval_seconds 重试；不会在冷却结束时额外提前唤醒。完成释放容量、资源恢复也不绕过该重试间隔。poll_interval_seconds 只控制资源准入重试，主循环仍约 50ms 处理取消、队列和配置。

节点顺序继续按 priority 降序；同 priority 保留原权重轮询，不人为改成文件顺序。队列顺序为条目 priority 降序、同级文件顺序。非共享队列的 Make 请求保留原接收顺序。`skip_blocked_head` 只扫描已进入 controller 的任务；`--queue-depth 1` 无论如何仍然串行，允许并发须由队列所有者使用大于 1 或负数的深度。

## 共享队列追加方法

所有者只启动一次：

```bash
python3 scheduler/scripts/run_remote.py --batch initial.json --queue-file shared-queue.json --watch-queue --queue-depth -1 --run-dir NEW_RUN
```

`initial.json` 提供已有格式的命令模板。共享文件接受 `{id,cwd,argv}` 数组或 `{ "clauses": [...], "closed": false }`。每项必须有明确且全队列唯一的字符串 id；T1／T2 分别使用自己的前缀。新增项有完整 argv 时可直接使用；有初始模板时也可使用 `{id,clause}`。

```bash
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --batch t1-additions.json
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --batch t2-additions.json
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --close
```

新增文件为 JSON 数组。Python 调用 `scheduler.native.queue.append_queue(path, entries)`。函数在独立的 `<queue-file>.lock` 上持 `flock(LOCK_EX)`，锁内读旧文件、保留已有条目与对象元数据、按 id 合并，再调用唯一临时文件＋rename 的 `atomic_json`。相同 id 同内容重试不重复追加；冲突、旧文件重复 id、关闭后追加均拒绝。锁文件不能删除，手工修改也须遵守同一把锁。单独原子替换整个文件无法防止并发丢更新。

`--watch-queue` 在空队列继续等待，closed=true 后等现有任务排空退出。追加不启动 controller，也不查询节点。共享方式始终是多个提交方、一个队列所有者／driver／controller；不允许提交方另起 controller 争同一节点。原 owner 冲突拒绝机制不变：冲突节点不准入；若所有候选节点都不可用，默认恢复模式经过既有宽限后以基础设施错误 125 结束，不承诺立即退出。

## 验证

测试输出仅写候选树 `scheduler/runtime/`（位于 /data1）；不连接真实远端，不运行真实 isarch。候选树没有初始化 Isla 子模块，使用既有 `ISLA_SCHEDULER_SOURCE_ROOT` 环境变量只读复用主工作区的监督脚本；scheduler 的模块、快照和子进程入口仍全部来自候选树。测试任务使用临时创建的小程序，模拟 SSH 也在本机执行。

| 阶段 | 命令／结果 | 日志 |
| --- | --- | --- |
| TDD 先失败 | `python3 -m unittest discover -s scheduler/tests -p test_dispatch_policy.py -v`；实现前 10 项，4 失败、5 错误，缺行为／接口按预期暴露 | `scheduler/runtime/dispatch-red.log` |
| 共享队列真实提交进程 | `python3 -m unittest discover -s scheduler/tests -p test_shared_queue_process.py -v`；1/1，27.495 秒；两个提交进程只追加、一个 controller 执行，空队列等待与关闭均覆盖 | `scheduler/runtime/dispatch-shared-process.log` |
| 首次全套 | 204 项，201 通过、3 失败，692.972 秒；不作为 PASS | `scheduler/runtime/dispatch-full.log` |
| 网络注入失败定向复核 | `python3 -m unittest discover -s scheduler/tests -p test_resilience_dispatch.py -v`；2/2，11.708 秒，原 25 秒断言未放宽 | `scheduler/runtime/dispatch-resilience-recheck.log` |
| 第二次普通全套 | 205 项，3 个 failure、5 个 error（含同项清理错误），981.787 秒；不作为 PASS | `scheduler/runtime/dispatch-final.log` |
| 同步落盘隔离定向测试 | 只对测试进程使用 `LD_PRELOAD=libeatmydata.so.1`；原容量测试 1/1，2.280 秒，原 35 秒断言不变 | `scheduler/runtime/dispatch-capacity-no-sync.log` |
| 首次限定环境全套 | 205 项，203 通过、2 个夹具配置错误，175.696 秒；不作为全套 PASS | `scheduler/runtime/dispatch-final-no-sync.log` |
| 修正夹具后的 CLI 定向 | 3/3，2.784 秒，原断言不变 | `scheduler/runtime/dispatch-cli-fixture.log` |
| 最终行为全套 | **205/205 PASS，173.198 秒，退出 0**；仅适用于上述临时测试环境 | `scheduler/runtime/dispatch-final-verified.log` |

首次全套有一项旧测试要求两核同时出现两个预约；新增默认冷却使短任务峰值变成 1。旧 Make／直接入口兼容夹具显式设置 `dispatch_cooldown_seconds=0` 与 `poll_interval_seconds=0.05`，继续验证原两核准入、预约释放及退出清理；没有删除或放宽原并发断言。原 max_jobs 热改测试也明确关闭冷却，避免把新增间隔误当任务数上限。首次全套另外两项网络故障注入在原 25 秒内未取得最终结果，诊断分别停在重排后的 RESERVED 和首次 RESERVED；独立原命令复核 2/2 通过，未修改它们的实现、测试或超时。历史失败日志保留，不能把定向通过写成首次全套通过。

首次限定环境全套另外暴露了本次兼容夹具的字段位置错误：旧测试用字符串替换在 `backend` 后插入 resilience 子表，导致放在 backend 后面的新字段被误算进该子表。已把旧时序参数放到 backend 前面，保留原测试替换与断言；修后 CLI 三项通过。没有修改生产解析器来接纳错误配置。

### 文件系统影响与限定验证环境

普通测试在 `/data1` 的 Btrfs 上运行，分区当时使用率 98%。容量测试状态记录显示，多个 PREPARING／WAITING／RESERVED 转移各间隔约 1–6 秒，累计超过原 35 秒预算；到期清理临时目录后才产生额外的目录缺失错误。这些超时不能写成行为 PASS，也不能据此认定任务结果错误。

先对本候选树自建的 `scheduler/runtime/`、`scheduler/runtime/native/runs/`、`scheduler/runtime/cache/` 设置 Btrfs NOCOW，仍在原 35 秒预算超时；未触碰主工作区或生产运行目录。随后只向单测及其子进程临时注入系统已安装的 `libeatmydata.so.1`，绕过同步落盘。容量测试在保留原断言的条件下由超时变成 2.280 秒通过。源码、生产配置及测试超时均不因此改变。

最终全套命令（从本候选树执行，环境变量只读指向主工作区的既有监督脚本）：

```bash
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" \
  python3 -m unittest discover -s scheduler/tests -v \
  > scheduler/runtime/dispatch-final-verified.log 2>&1
```

最终全套 205/205 通过，退出 0；`git diff --check` 亦通过。此测试环境验证派发、资源预约、热重载、队列锁与原子可见性；不证明断电后的 SQLite 持久性，也不证明当前慢盘上的时限性能。默认冷却／轮询由新模拟时钟测试和使用默认配置的共享队列进程测试覆盖，没有用旧夹具的 0／50ms 设置代替验收。

## 本次增量检查

已检查本次实现，没有发现未关闭的致命问题。冷却只在成功预约时更新时间；预约释放不清空该时间，热更也不清空已有预约或时间。失败重试使用单调时钟，不受系统时钟调整影响。所有时间值须有限，非法配置不会发布半次修订。

严格队首同时处理 proxy 到达乱序；显式取消先于队首等待处理。新增冷却与原 CPU、max_jobs、节点 drain／资源暂停条件并列，不替换原准入。共享追加锁住整个读改写过程，锁文件与原子替换的队列文件分开，初始化也遵守同一把锁。追加 CLI 没有进程启动或节点查询接口。

纯 QoS 资源单测默认不附加时序，controller 显式传入实际缺省 5 秒；运行入口始终经过 controller。现有同优先级权重分配和半数门槛测试保留。未扩大审查到历史代码或生产环境。

## 对正在运行 controller 的影响

scheduler 每轮冻结代码，改源码不会替换已在跑的快照。现有 controller 不会追溯获得冷却、重试和队首策略；本次没有操作它们。新代码应在下一批启动时采用，不支持在途代码接管。使用本候选代码启动后，上述配置字段可以热改，不需重启；旧快照无法通过仅热改配置取得新实现。

## 边界与未验证项

单测及其子进程已全部退出；最后按本候选工作树路径检查无活动的孤立测试进程。已恢复三个测试目录原有的非 NOCOW 目录属性，不把测试期文件系统设置带入后续新目录；已有测试文件只作本轮证据保留。普通环境的全套未通过，最终 PASS 限定于临时跳过同步落盘的测试环境。

未做真实节点派发、动态负载压测或生产共享队列接入；T1 driver 的队列深度和接入改动由 Claude 另做。CPU 平滑窗口与采样频率保持原值，5 秒冷却不保证任务已经展开或窗口已经收敛。仅本报告例外写在 scheduler 外；依简报范围不修改全仓状态、findings 或既有议题历史。
