# Make solve 的纯 Python + SSH 调度

直接运行原生 Make 时仍全部在本机执行。只有通过 `make_solve.py` 才启用分布式调度；不修改 `isla/` 的 Makefile、监督脚本或二进制。

调度到 `local=true` 节点的任务直接在请求的原 cwd（例如 `isla/`）执行原命令，使用 `sys.executable` 和原环境。跳过输入冻结、缓存、stage 与 SSH，不建立 `attempt/work/root`，不注入 `_runtime/` loader 或 TMPDIR。JSON、trace、process、status 和 outputs 等产物原地生成，完整 stdout/stderr 直接继承原 recipe 的日志重定向。本地仍受相同 QoS 预约、等待、释放与取消逻辑管理。远端继续使用 SSH、增量缓存和独立 attempt。

```bash
# 方式 A：从仓库根目录启动分布式调度。
python3 scheduler/scripts/make_solve.py -- \
  -C isla -f scripts/run.mk solve -j208 THREADS=32

# 方式 B：在 isla/ 中原生本机运行。
make -f scripts/run.mk solve
```

分布式入口也接受 `solve-memory`、`solve-fd-float`、`solve-fd-nonmem` 和单个 `solve-<clause>`。本地由原程序检查输入，远端分发前检查输入；目前工作区默认 `isla/rv64d.ir` 缺失，实际运行须准备 IR 或传入有效的 `IR_FILE=...`。

初始本地及模拟验证见 [RESULTS.md](RESULTS.md)，全面评审与修复见 [REVIEW.md](REVIEW.md)。2026-11-10 已完成三节点真实 C_ADD 求解，后续通用入口与验收见下节。

## 直接 isarch 与批量实测（2026-11-10）

```bash
python3 scheduler/scripts/run_remote.py --cwd <已存在的任务目录> --threads 32 --timeout 120m -- \
  <绝对路径/isarch> -A <绝对路径/模型.ir> -C <绝对路径/配置.toml> \
  -T 32 --path-merging --timeout 120m \
  --path-cache-write cache/CLAUSE --path-cache-format both solve-state --clause=CLAUSE
```

`--timeout` 在分隔符两侧分别设置进程外限和 isarch 单路径预算。单次 Z3 操作缺省不限，需要时可给 isarch 显式传 `--smt-timeout 1m`。

`--batch <JSON数组>` 接受每项 `{id, cwd, argv}`；未完成请求数缺省不限，`--queue-depth` 接受显式正整数或表示不限的负数，0 非法；设为 1 会把整个批次串行化。实际并发仍按 QoS。`--node` 可指定验收节点。`--run-dir` 必须是新目录；任务 cwd 在 workspace 内，输出参数使用其内的相对路径。路径缓存目录由 isarch 新建，调度器只创建父目录。默认外限 120m，入口核对线程需求，不改写 isarch 参数。

复用 Make 后端的主控、缓存、监督器和取消。local 原地运行；远端缓存二进制与其 ELF 依赖，通过同套 loader 执行。isarch 的 solve-state 不使用汇编工具，所用二进制须支持工具路径惰性解析；调度器不缓存工具链。只回传 summary、用例数、退出码、超时、错误行、持续日志尾部和最后 MERGE/FORK/ARM_UNSUPPORTED 快照；不 fetch JSON、样本或路径缓存，不逐文件回传大产物索引。快任务可能没有周期快照，保留空集合。`results.jsonl` 记录完成项，`progress.json`／`status.json`／`storage.json` 记录进行中状态。

入口默认清理继承的 ISLA_* 并设置 ISLA_STATS=1；批次可用 `environment.ISLA_EXPORT_SAMPLES` 指定 cwd 内相对样本输出。`--cache-root` 可重复，用于把旧本地缓存计入总量。任一节点空间低于 10 GiB 或缓存／输出合计超过 150 GiB 时默认告警。日志停写时长持续记录，停写终止须显式配置正数 `log_stall_seconds`。RSS 超限或本任务 scope OOM 只终止该项，节点低可用内存仅作诊断。资源查询遇到权限、I/O 或 SSH 错误时暂停该节点的新派发并退避。du 遇临时文件消失时最多完整重扫三次。Ctrl-C、TERM 或创建 `<run>/stop` 取消本轮所有任务。

需要达到磁盘阈值时停批的运行可用独立的 `--config` 文件，在已有 `[native]` 表中显式设置 `storage_threshold_action = "stop"`。主控将 10 GiB 空闲空间和 150 GiB 缓存／输出阈值告警记录在 `storage.json` 的 `warning` 字段，worker 将任务所在文件系统的低水位告警记录在任务进度的 `storage_warning` 字段。已有运行按启动配置执行。任务日志明确报告磁盘写满、超配额或 I/O 错误时，仍按基础设施故障停止。用以下命令让已确认的单项执行错误和纯外部墙钟超时仅影响该项，逐项结果见 `results.jsonl`。

```bash
python3 scheduler/scripts/run_remote.py --config nodes-dag.conf --batch tasks.json \
  --continue-on-error --continue-on-timeout
```

```bash
python3 scheduler/scripts/manage_data.py --node preston --job-id <job-id> delete
python3 scheduler/scripts/manage_data.py --node preston prune-cache
```

先删除不再需要的已确认任务，再回收无 attempt 引用的缓存对象。prune-cache 持 owner 锁，有活动主控或未确认 attempt 时拒绝。完整操作步骤见项目 [remote-run skill](../.claude/skills/remote-run/SKILL.md)。

## 网络恢复（2026-11-12）

默认启用节点恢复。owner 预检在各节点后台独立进行，`ready.json` 表示主控可以收请求；节点是否可派发看 `preflight.json` 和 `status.json`，首次完整资源报告前仍不派发。单节点握手失败仅停派该节点，其他节点继续。尚未发起任务启动请求的 staging 连接失败也会释放预约、换 attempt_id，让该任务重新等待并派给其他健康节点；失败节点继续按原预检周期重试恢复。以下配置放在 nodes.conf 的 `[native]` 后、`[[nodes]]` 前：

```toml
[native.resilience]
enabled = true
preflight_attempts = 3
preflight_timeout = 20
retry_backoff = 2
probe_interval = 10
grace_seconds = 180
rpc_timeout = 15
```

一轮预检最多3次，超时依次20／40／60秒，失败间隔2／4秒；仍失败后每10秒再做一轮。`rpc_timeout` 限制单次 attempt 查询及请求写入。远端 owner 按 controller 随机身份续租，其他主控仍不能共享节点；本地保留原管道持锁和原地执行方式。

当前默认值不是“5次、每次20秒”：运行中 attempt 的单次 RPC 默认15秒，连续失败后按4／8／10秒封顶退避，在180秒失联宽限内持续取证；次数由失败耗时和宽限决定，没有固定5次上限。SSH 自身连接超时10秒，keepalive 每5秒、最多3次无响应。本轮不改这些参数。

远端监督器与 SSH 查询通道分离，任务仍由原监督器执行。每次查询更新 attempt 租约；断连不会立即杀任务，worker 在最后一次续租180秒后才转交 TERM 清理。主控保留原预约，在失联宽限内继续查询同一 attempt；恢复后沿用原结果。持续失联超过宽限后，把旧 attempt 留为 LOST，换 attempt_id 重排 job 到健康节点。旧节点确认其旧 attempt 清理完成前继续隔离；迟到结果只保存在旧 attempt 目录，不覆盖最终 clause 结果，迟到执行错误默认仍全停，开启 `--continue-on-error` 后只隔离已确认的任务错误。显式取消与磁盘保护保持；RSS／scope OOM 仅结束本任务，节点内存指标仅诊断。

对目录已缺失的 LOST attempt，worker 在原 owner 租约失效或旧代次被替换后，锁定该 attempt ID，拒绝迟到的 launch。锁定后等满一段原 attempt 租约，再通过远端进程的工作目录、标准流和 `TMPDIR` 确认没有残留。证据不足时继续隔离。清理确认写入旧 attempt 的 `cleanup.json`，并记录 `late_attempt_cleanup_confirmed`。它只用于恢复节点派发，真实执行结果仍由原 attempt 的监督器确认。热替换继承待确认记录，节点预检会自动继续取证。

后台执行已由现有 `launch` 路径提供：远端 worker fork 后执行 `setsid`、忽略 SIGHUP，并将标准输入输出重定向到 `/dev/null`；业务输出保存在 attempt 日志。它启动原监督器后通过控制文件接收续租与取消，不依赖持续 SSH 会话。首次 launch 请求发出后若确认响应丢失，controller 仍按原失联规则查询同一 attempt，不把它当作“未启动”立即重派。本轮补了此阶段的故障注入回归，没有另造后台监督器。后台任务仍受180秒租约保护，不代表无限期离线运行。

失联期间若已显式取消该项，宽限结束仍无可信退出证据时记 UNKNOWN，保留预约并隔离节点，不走 LOST 重排。即使其余节点健康，run_remote 仍按 UNKNOWN 规则停止整批；daemon 随 run_remote 退出。这与已确认结束的逐项取消不同。

全部节点只因预检／staging 失败而不可达，且没有在途或待确认的旧 attempt 时，队列持续 WAITING，daemon／run_remote 不因等待超过180秒退出；恢复后按原资源准入和派发轮询继续。存在已启动任务、LOST 待清理证据或 UNKNOWN 时，连续所有执行节点不可用超过180秒仍按原规则基础设施全停。资源查询失败按单节点暂停与退避规则处理。完整报告命中磁盘阈值时由 `storage_threshold_action` 决定停止或告警。超时任务是否继续由 `--continue-on-timeout` 决定。

`infrastructure-events.jsonl` 逐条记录重试、节点恢复、失联和重排；`infrastructure-summary.json` 汇总事件数。`summary.json` 分开列出最终 job 的 outcomes、solver_errors、resource_problems 与 infrastructure；真实错误按 job 去重，包含迟到错误。开启 `--continue-on-error` 后，已确认的迟到任务错误也只保留在对应 attempt 结果与 solver_errors 中，不全停；须结合逐项结果和 attempt 证据查看。LOST attempt 不写入 `results.jsonl`；SQLite 的 attempts 表及 `jobs/<job>/attempts/<id>/` 留存各次状态。结束时仍取不到证据的旧 attempt 列入 `infrastructure.unresolved_attempts`，不能据最终 job 成功推断它已清理。未启用 `--durable` 的普通主控不支持崩溃续跑；独立执行管理进程模式见后文。

`node_unreachable_skipped` 表示节点不可达已跳过，记录 `node`、`error`、`timestamp`，同一次不可达期间只记一次；恢复后再次失败会重新记录。`dispatch_waiting` 的中文 `reason` 说明全节点不可达、队列继续等待，同一等待期间也只记一次。逐次预检失败仍写 `preflight_retry`。

`enabled=false` 使用原预检／SSH EOF 取消／UNKNOWN 停止路径。此前 README 中“远端控制 EOF 立即取消、有限取证后 UNKNOWN”的描述适用于该旧路径；默认已由本节替代。入口异常退出也会正确记录 ended.return_code=125，避免预检失败留下0。

## 运行中热重载（2026-11-12）

新启动的 run 自动监视其 `--config` 文件（默认 nodes.conf）以及 run 下的 `queue.json`、`resource-limits.json`、`wall-timeout.json`、`control.json`。解析或验证失败时保留最后一次已接受配置，在 `reload-events.jsonl` 写拒绝原因。修改请使用临时文件＋rename；Python 可用 `scheduler.native.common.atomic_json`。删除配置文件不会清空已接受值；恢复默认请写空对象或明确的新值。

```bash
python3 scheduler/scripts/run_remote.py --batch batch.json --run-dir RUN --watch-queue
python3 scheduler/scripts/reload.py --run RUN pause
python3 scheduler/scripts/reload.py --run RUN resume
python3 scheduler/scripts/reload.py --run RUN reload
python3 scheduler/scripts/reload.py --run RUN --job <job-id或队列id> cancel
```

`--watch-queue` 让空队列继续等待新任务；写 `{ "clauses": [], "closed": true }` 后等在途任务完成退出。默认仍是有限批次，队列和在途任务都完成就退出。`--queue-file FILE` 可直接监视外部队列，`--batch` 或直接命令提供初始 argv 模板；不指定时创建可编辑的 `RUN/queue.json`，后续修改原 batch 文件不影响该副本。

队列兼容原 `{id,cwd,argv}` 数组，也接受 `{clauses:[...]}`。已知模板允许只写 `{clause:"VVMTYPE",priority:10}`，新 clause 会替换模板的 clause 和按 clause 分目录的 path-cache-write；配置和策略可用原 `config`／`tastic` 字段。首次启动必须有完整 argv 模板，含 check-samples 的模板不能跨 clause 复用。`priority` 越高越先派；给条目固定 `id`，重排时保留它。删除未派发项会取消等待请求，已运行项继续；停止在途项必须写该项 `cancel:true` 或使用 cancel 命令。完成的 id 本轮不再提交，重跑须使用新的明确 id。不同 id 可以表示同 clause 的不同独立实验。

每次提交、选下一个预约对象、完成或取消时都重读队列文件。WAITING 任务按当前文件顺序选择，`priority` 降序采用稳定排序；不保存另一套同级行号。例如 A 正在运行，B、C 在等待，把 C 挪到 B 前面后先派 C；删掉 B 就不再派 B；给 B 更高的 priority 则先派 B。已预约或运行的任务保持原执行状态。

队列项可选 `"timeout":"90m"`；省略时使用公共 `--timeout`（缺省 `120m`）。例如 `{"id":"C","clause":"C","timeout":"90m"}` 使用节点命令中的 `timeout --signal=TERM --kill-after=30s 90m isarch ...`。这只选取原有命令的时长，`wall-timeout.json` 的既有热改与冻结规则保持原样。

队列项可选 `"nodes":["preston"]`，表示只允许派到这些节点。例如 `{"id":"load-preston","clause":"LOAD","nodes":["preston"],"timeout":"90m","priority":10}` 只等 preston；`"nodes":["preston","public-4090server"]` 则在这两台里沿用原核数、资源准入、节点优先级和权重规则选择。`nodes` 必须是非空字符串数组，名字与 `nodes.conf` 中的 `name` 完全一致；非法修订写入 `reload-events.jsonl` 并保留旧队列。白名单节点离线或没有余量时继续排队，不派到其他节点。全局 `--node` 会进一步缩小候选，无交集时也等待。

省略队列项的 `nodes` 时使用其会话名单。复用命令模板时，节点名单与会话名均由新条目及默认配置决定。等待项修改或删除 `nodes` 会影响下一次预约；已预约和在途任务保留原节点，`cancel`、`priority`、`timeout` 仍可照常使用。详见[会话与节点分配](#会话与节点分配)。

`RUN/queue-status.json` 随现有队列处理和完成／取消操作原子写回，数组每项包含 `id`、`state`、`session`、`node`、`result`、`outcome`、`return_code`。状态仍为 `queued`、`running`、`finished` 或 `cancelled`；预约和 staging 归入 running，详细阶段仍看原 `jobs/*/state.json`。`finished` 表示任务已收尾，不代表成功；求解错误、非零退出和超时均归入 finished。`cancelled` 表示取消命令、队列取消／删除或整批停止导致的取消；任务自身已有错误时优先记 error。

| 任务结果 | state | outcome | return_code |
| --- | --- | --- | --- |
| 正常完成 | finished | success | 0 |
| 执行错误、SMT 超时、未完成路径、样本检查失败 | finished | error | 保留实际退出码（也可能为 0） |
| RSS／scope OOM、基础设施错误 | finished | error | 保留实际退出码 |
| 会话配置错误 | finished | error | 125 |
| 外层墙钟超时 | finished | timeout | 通常为 124；143 需明确的 timed_out 记录 |
| 真正取消且无任务错误 | cancelled | cancelled | 保留实际退出码，通常为 130／143 |
| 尚未提交就取消／删除 | cancelled | cancelled | null |
| 等待／运行中 | queued／running | null | null |

执行器的 `result.cancelled=true` 也可能表示因错误触发保护而终止进程；不能单凭它判断用户取消。143 只表示 TERM，缺少错误、取消或超时记录时按 error 处理。SMT 超时归 error，外层墙钟超时归 timeout；同时存在执行错误时优先 error。原始 `result` 和内部 job 状态保持原样，停止策略、调度策略和 timeout 语义不变。内部 UNKNOWN 沿用 finished 视图并标 error，不能据此认定后代进程已结束；仍需查看 `result.execution_confirmed`。

完成和取消项保留结果，尚无结果时 `result` 为 null；没有新增线程或轮询。队列文件仍是调整任务的入口，状态文件供观察。上述 `outcome` 是状态视图的四值分类，`results.jsonl` 继续使用既有的结果分类。

### 队首、冷却与轮询

在 nodes.conf 的 `[native]` 内配置以下热字段；节点可覆盖全局冷却：

```toml
[native]
dispatch_cooldown_seconds = 5
poll_interval_seconds = 10
skip_blocked_head = false

[[nodes]]
# 其余节点字段照旧。
name = "example"
dispatch_cooldown_seconds = 2
```

`dispatch_cooldown_seconds` 是同一节点两次成功预约之间的最短秒数，允许 0；省略节点字段时继承全局，省略全局时为 5。预约后立刻记录时间，即使任务仍在 STAGING，也不能在冷却期再次接单。冷却期间试下一个可准入节点，不等待前一个任务展开。冷却不代替完整核数预约，也不保证任务已用满 CPU。

队列先按任务 `priority` 降序，同级按最新文件顺序；controller 只在已收到的 WAITING 请求中选择，不等待尚未到达的 proxy。节点先按节点 `priority` 降序，同级沿用平滑加权轮询。默认队首无节点可接时阻塞同一会话的后项；`skip_blocked_head=true` 允许扫描同会话后项。有限 `--queue-depth` 仍限制 controller 可见的请求范围。

`poll_interval_seconds` 是同一会话资源准入失败后再尝试派发的间隔，须为有限正数，默认 10；候选节点全部处于冷却时也用此间隔。完成释放容量或节点恢复不会绕过该间隔。配置、队列、取消和结果收集仍沿用约 50ms 控制循环，不因满载暂停；实际重试可能稍晚于设定值。热改间隔从该会话最近失败时刻重新计算，热改冷却从该节点最近成功预约时刻计算，不清空预约、不停止在途任务。两个时长与 `skip_blocked_head` 都可热改；非法修订整体拒绝。

### 多个提交方共用队列

只由一个队列所有者启动 `run_remote.py --queue-file shared-queue.json --watch-queue --queue-depth -1`。T1、T2 只追加该文件，不再各起 controller。现有节点 owner 锁仍排斥第二个 controller；全部候选节点只在分派前不可达时持续等待，有在途或待确认旧 attempt 的全节点失联仍沿用原宽限规则，最终以基础设施错误 125 结束。

共享文件用数组或 `{ "clauses": [...], "closed": false }`。每项使用全队列唯一的明确字符串 `id`，建议 `T1_001`、`T2_001`；首次模板要求与前文相同。提交方使用：

```bash
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --batch t1-additions.json
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --batch t2-additions.json
# 所有提交方结束后，队列所有者关闭接收；在途任务完成后退出。
python3 scheduler/scripts/append_queue.py --queue-file shared-queue.json --close
```

`t1-additions.json` 是新增条目的数组，例如 `[{"id":"T1_001","clause":"C_ADD"}]`；也可给完整 `{id,cwd,argv}`。Python 提交方调用 `scheduler.native.queue.append_queue(path, entries)`。函数先锁独立的 `<queue-file>.lock`，在锁内读取、合并，再用唯一临时文件和原子 rename 发布。启动时初始化队列也用同一把锁。已有条目和对象元数据会保留；相同 id、相同内容的重试不重复追加，内容冲突或向关闭队列追加会报错。

所有并发写者都必须遵守这把读改写锁。单独调用 `atomic_json` 只能防止读到半个文件，不能防止两个提交方互相覆盖。手工重排、删除或修改已有项时也应先持 `queue_lock(path)` 再读取并发布；不要删除锁文件。`--watch-queue` 在空队列等待后续追加，`closed=true` 且任务排空后退出；不加该开关的有限批次可能在追加前已经退出。此追加入口只写队列，不启动进程或查询节点。

### 会话与节点分配

T1 和 T2 共用一个 daemon、一份队列和一份 `nodes.conf`。daemon 持有各节点排他的 owner 锁，并统一核算预约、预留核数和 QoS。另一个 daemon 若申请同一节点，会被 owner 锁拒绝。

在 `nodes.conf` 同目录的 `sessions.toml` 里填写各会话的节点名。daemon 启动时可用 `--sessions-config FILE` 指定其他路径。节点名须与 `nodes.conf` 的 `name` 完全一致，节点属性统一在 `nodes.conf` 配置。

```toml
[sessions.default]
nodes = ["public-Super-Server", "public-4090server", "preston"]

[sessions.t1]
nodes = ["public-Super-Server"]

[sessions.t2]
nodes = ["public-4090server", "preston"]
```

旧条目省略 `session` 时归入 `default`。省略 `[sessions.default]` 时，默认会话可使用 `nodes.conf` 的所有节点，仓库自带的配置采用这个默认值。节点名单里的排列顺序不表示优先级。T2 的两个节点同时满足准入条件时，按 `nodes.conf` 的优先级和权重选择。

```bash
python3 scheduler/scripts/append_queue.py --home "$SCHED_HOME" --batch t1-additions.json --session t1
python3 scheduler/scripts/append_queue.py --home "$SCHED_HOME" --batch t2-additions.json --session t2
python3 scheduler/scripts/sched_ctl.py status --home "$SCHED_HOME" --session t2 --json
```

条目可直接写 `"session":"t2"`，`--session` 只补齐省略该字段的条目。Python 对应入口是 `append_queue(path, entries, session="t2")`。使用自定义配置时，`--home` 从 daemon 启动记录读取配置路径。直接指定 `--queue-file` 或调用 Python API 时，可显式给出同一份配置，CLI 用 `--config` 和 `--sessions-config`，API 用 `config_path` 和 `sessions_path`。提交助手检查磁盘上的配置，遇到未知会话或无效配置时拒绝本次追加。`run_remote.py --session` 可用于初始批次或直接命令。

派发取会话名单与队列项可选 `nodes` 的交集。两份名单无交集时结束该项，`queue-status.json` 记 `finished / error`，`results.jsonl` 记 `config-error`，原因见 `config_error`。通过手工编辑队列写入未知会话也按单项配置错误处理。全局 `--node` 还会进一步限缩候选，仅因这一步失去候选的项继续等待。资源不足或冷却造成的队首阻塞和重试间隔只影响同一个会话。例如 4090 已满，队首 T2 条目只等 4090 时，后面的 T1 条目仍可派到本机。

`queue-status.json` 和 `results.jsonl` 记录 `session` 与实际 `node`，未派发时节点为空。`status --session` 过滤队列计数和运行项，JSON 的 `queue` 列出该会话条目。节点预约数是 daemon 的总预约。

运行中新建或替换 `sessions.toml` 会热重载。非法 TOML、未知节点以及删除已接受的文件均会保留上一份已接受配置，并在 `reload-events.jsonl` 记录原因。用临时文件写完再原子替换。改动作用于后续预约，已预约和在途任务保留原会话和节点。

首次启用需要更新启动时冻结的 driver 和 controller 代码。已启用且支持完整热交接的持久模式使用 [daemon／driver 替换](#daemondriver-替换与崩溃恢复)；普通模式待当前批次正常退出后用新版启动。新版实例运行后，修改会话名单无需重启。

节点 `priority`、`weight`、`external_cores`、`reserved_cores`、`enable_gpus` 可热改。新增节点先预检、采样，移除节点先 drain，已有任务及预约保留，确认全部结束后释放本轮 owner。配置更新和资源预约共用锁。地址、SSH用户、work_dir、local、cpus、backend、resilience.enabled、lease_seconds 等执行接口本轮固定；冷字段变动拒绝整个修订并给出字段名。enable_gpus 仍仅是 native 节点元数据，本版本没有 GPU 任务预约接口。
节点可热改 `max_jobs`（正整数；缺省或0表示不限），同时限制运行中及已预约未启动的任务数；调低只限制后续派发、不取消在途任务，并继续遵守现有核数准入和资源保护。

资源覆盖写入 `RUN/resource-limits.json`，单位为字节／秒，例如：

```json
{
  "updated_by": "operator",
  "default": {"rss_limit_bytes": 34359738368},
  "clauses": {"VVMTYPE": {"rss_limit_bytes": 103079215104}},
  "jobs": {}
}
```

也可在 nodes.conf 中使用 `[native.direct_resource_limits]` 和 `[native.task_resource_limits.VVMTYPE]`。覆盖顺序从高到低为内部 job_id、稳定队列 id、clause、default。run 文件覆盖 nodes.conf。RSS、min_available_memory_bytes、log_stall_seconds、stop_on_oom 通过本地控制文件或远端续租查询送达 worker，通常在下一个 5 秒资源检查周期生效。主控接受和 worker 观察分别记事件。`storage_threshold_action` 由批次启动配置决定。资源热更面向直接入口，启用 scope 的 Make/isarch 任务使用同一内存保护，其他 Make recipe 沿用原监控方式。

`RUN/wall-timeout.json` 使用现有 `wall_timeout_seconds`／可选 `cap_seconds` 字段，只影响还未发起监督器启动请求的任务。STAGING 中仍可更新，STARTING 请求发出后冻结；已运行 timeout 和 isarch argv 内部预算不改。线程数、IR、二进制、配置、策略等 argv 对在途任务固定；改队列中的在途 argv 会记录提示，不能借重载重启任务。重试次数／退避在下一次操作生效；新的失联取证窗口与新 attempt 使用新宽限值，已启动 worker 的租约保持启动值，不改变在途进程的保护预算。

每轮冻结 scheduler 的 Python 和集成入口；修改安装目录源码不会改变运行中的快照。新版 `run_remote.py` 支持保留原 driver、proxy、监督器和远端 worker，只计划替换 controller。新 controller 使用独立代码代次，在途任务继续使用原 argv、输入、attempt id 和 owner session。本机 owner 管道由 driver 持有，交接时不释放锁。`reload.py handover` 保留拒绝行为；实际交接使用下面的专用入口。

**当前运行的旧 daemon 没有这些能力。** 合入源码不会升级旧 driver/proxy；首次部署须等旧批次正常结束，再从新版代码启动下一轮。此处不要求也不执行共享 daemon 的重启。

先只读检查本轮记录，必要时增加 `--probe-remote` 查询原 attempt。远端探测不续租、不取消：

```bash
python3 scheduler/scripts/check_handover.py --run "$RUN"
```

向同一 driver 提交交接，新源码路径指向完整的 `scheduler/` 目录：

```bash
python3 scheduler/scripts/handover.py --run "$RUN" --source "$NEW_SCHEDULER" --timeout 30
```

命令先加载新代码检查协议，然后暂停入队与派发。旧 controller 等启动状态确定、确认 proxy 进入窗口，停止全部写线程并刷新原租约，再释放跨进程独占锁。driver 回收旧进程后才启动新 controller。新 controller 恢复预约、隔离、drain、资源策略和日志位置，认领原任务后以本次 token 确认 ready。SQLite 唯一完成记录是最终登记依据；JSON 可重做导出，`results.jsonl` 按 job 去重生成。

`COMMITTED` 表示新代码认领完成。预检或退场前失败会拒绝请求，旧 controller 继续工作；新 controller 已退出且仍在窗口内时，可以用原代码恢复，返回 `ROLLED_BACK`（命令非零退出）。无法恢复时按原停止／租约清理语义收尾，不能据此强制重派。交接请求只能有一个；窗口超时、UNKNOWN、legacy 远端在途任务、死亡的本机 proxy 或未确认的监督器均不允许无损交接。STARTING／DISCONNECTED 等过渡状态先等待，超时则拒绝。远端必须在原 attempt 和 owner 租约内完成认领，不用新配置延长原预算。 首次续租受原租约截止约束；已成功续租后的导出与就绪检查，受原请求总时限及同样长度的新续租截止约束。不能把旧续租截止继续当作整个收尾的截止，也不能因续租成功而忽略新的租约。

上述普通 `run_remote.py` 路径支持已部署兼容协议、原 driver 存活且旧 controller 确认退出的计划交接。独立执行管理进程模式见[热交接首次部署](#热交接首次部署)。未启用独立执行管理进程时，不支持旧 daemon 原地升级、整个服务／driver 替换、崩溃恢复或强制接管卡住的旧 controller。driver 的队列解析代码也不会随 controller 一起更新。

`reload-events.jsonl` 记录组件、文件、写文件UID／执行UID、操作者声明、字段差异、生效或拒绝；`reload-summary.json` 汇总，最终 `summary.json.reload` 列出计数。当前已有的外层 remote_driver／第83轮专用 driver 自己持有白名单、节点排序、旧结果校验及独立本机执行；本补丁不改它们。下轮要由本通用入口持有队列，或让外层将原队列传给 `--queue-file` 并接纳新增结果；旧外层不会自动获得其自身的热更新。正在运行的旧 run 也不会追溯获得本功能。

## 动态 CPU 准入与预留

`reserved_cores` 是希望始终保留给系统和其他工作的静态余量。每节点约5秒读取一次 `/proc/stat`，用最多45秒的窗口平滑；至少30秒差分后才采用动态值。CPU 总占用减去本轮 worker／监督器和后代进程的占用，得到他人占用；进程按 PID＋启动身份匹配，同一进程只计一次。

```text
他人占用 = max(0, 同窗口总占用 - 本轮进程树实测占用)
准入余量 = max(0, cpus - 他人占用 - reserved_cores
                   - max(本轮已预约核数, 本轮实测占用))
```

保留已预约核数可防止刚提交、尚未用满 CPU 的任务漏记；用 max 保证本轮实测占用与预约不重复扣除。动态值变化小于1核不改变准入估计，降低短时抖动。仍按原 `max(1, cores//2)` 门槛接单和预约完整 cores；实际他人占用增大只暂停新派发，不取消已运行任务。

旧 `external_cores` 若保留，现表示动态他人占用的下限，以及采样失败／数据不足时的回退值，启动和重载会提示。失败时至少保留旧下限与最近较高估计，不因一次失败突然增加派单；后续有效窗口恢复后可下调。每次回退写基础设施事件，status 中保留 external、other_cores、own_cores、window_seconds、cpu_fallback。读取是节点全机 CPU 视图，cpus 为调度上限；不提供 cgroup／独立 CPU affinity 隔离。

候选 nodes.conf 将原静态数值迁为 reserved_cores，保留4090优先；本机56、4090的12、preston的10现仅表示显式预留，实际他人负载另扣，可按所需余量热更。不要同时把同一个预留值留在 external_cores，否则它还会作为他人负载下限再扣一次。临时 isarch 实验放哪个节点仍由上层派发策略决定，本次未增加这条策略。

## 环境与节点

主控需要 Python ≥ 3.11、GNU Make、Bash、GNU timeout 和 SSH 客户端；节点需要 Linux、Python ≥ 3.10、Bash、GNU timeout。均只需普通用户权限，无 pip 包、容器、sudo 或常驻服务安装。首次连接前须在用户终端建立免密 SSH 和可信 known_hosts；程序启用严格主机密钥检查。

[nodes.conf](nodes.conf) 中的原生字段如下。旧 `[cluster]` 的容器字段只供历史入口使用，新入口不读取容器资源、UID 或镜像设置。

| 节点 | CPU 上限 | priority | weight | work_dir |
| --- | ---: | ---: | ---: | --- |
| public-Super-Server | 128 | 50 | 4 | `scheduler/runtime` |
| public-4090server | 48 | 100 | 1 | `~/isla-runner/scheduler/runtime` |
| preston（大小核，仅补位） | 32 | 10 | 1 | `~/isla-runner/scheduler/runtime` |

`work_dir` 优先于旧的 `remote_runtime`。本机相对路径以仓库根目录为基准，远端相对路径与 `~/` 在 SSH 用户主目录展开。本机 `work_dir` 仅保存节点管理锁等元数据，不作为任务 cwd；已有旧缓存与旧 attempt 保留，新的本地任务不使用它们。CPU 容量再受节点在线 CPU 和 affinity 限制。CPU准入改用本节上方的动态测量与 reserved_cores；旧 external_cores 仅作他人占用下限／回退。

任务通过 Make 的 `THREADS=32` 声明预计线程数；Make 将其传给 isarch 的 `-T 32`，`native/inputs.py` 自动提取为 `cores=32`。直接 argv 也支持 `--threads 32` 和 `--threads=32`。调度器按这份声明预约，不修改任务参数；声明是资源估计，不是线程数硬限制，`-j208` 只控制 Make 同时启动的 recipe 数。

先选最高优先级的可接单节点，同级按平滑加权轮询分配。当前顺序为4090（100）→本机（50）→preston（10）；不同优先级之间不按weight分摊，preston保留合法最小weight=1，仅补位。旧静态版本中4090为48核，external_cores=12后可用36核；按T32半数门槛先预约32核后余4核，因此最多1个T32。preston为大小核处理器，32核扣10核（16:32外部Python约8核及系统余量）后最多1个T32，不追求占满。本机参数不变。接单门槛按每个任务动态计算：

```text
free_cores = max(0, cpus - external - reserved_cores - max(reserved, own_cores))
threshold = max(1, cores // 2)
接单条件：节点 online，cores <= cpus，free_cores >= threshold
接单后：reserved += cores
```

| 声明线程数 cores | 动态门槛 threshold |
| ---: | ---: |
| 16 | 8 |
| 32 | 16 |
| 64 | 32 |

`//` 向下取整，1 线程和 3 线程任务的门槛均为 1。恰好达到门槛就允许派单，接单后仍预约完整 cores，可出现有限超售。例如 48 核节点可以接两个 T32 任务，预约余量显示为 -16。同一节点剩余 16 核时，可以接 T16 或 T32，不能接 T64；T64 还须满足节点总容量至少 64 核。

剩余核心低于本任务门槛时溢出给其他可接单节点；全部无法接单时 `reserve` 返回 None，任务保持 WAITING，并按 poll_interval_seconds 重试；容量释放后在后续重试中继续派发。`stop_free_cores` 已从 nodes.conf 移除，不再必填；旧配置中残留的同名字段只作兼容保留，不参与调度。

两种后端不能同时把同一组机器当作全部空闲。启用原生入口前应确认旧 HTCondor 无活动任务。

## Make 与输入

入口启动本轮 controller，再在用户 Makefile 后附加一个含 `-include scheduler/integration/solve.mk` 的 Makefile。只有 `solve-%` 使用适配 shell；编译和 `solve-pre`、`solve-kill` 等管理目标使用原 shell。原始 `mkdir`、`flock` 和 `[n/TOTAL]` 在主控执行；进度表示 recipe 已启动，不表示远端完成。proxy 一直等待真实退出证据，把任务退出码交给 Make；GNU Make 自身遇到任务失败通常返回 2。

适配器使用标准库 `shlex` 检查当前 recipe 的有限语法，再由 Bash 执行原文本并在 `exec` 函数处转交真实 argv。它接受当前计数器、进度、`RUST_BACKTRACE=1 exec python3 scripts/solve_process.py run` 和日志重定向结构。改成直接 isarch、`command exec`、其他监督器、动态 shell 参数或额外本地命令会被拒绝；显式 `SHELL`、`.SHELLFLAGS` 的各种赋值覆盖、`--eval`、从 stdin 读取 Makefile，以及 Make 参数内层的 `--` 也会被拒绝；继承 MAKEFLAGS/GNUMAKEFLAGS 的隐藏目录/文件参数同样拒绝。入口命令自身分隔 Make 参数的 `--` 正常使用。它不是通用 Bash 解析器。

排队时只识别原 cwd、监督命令和 `-T`，不读取输入内容或创建缓存。选中远端节点后，才从真实 argv 自动获取 isarch、IR、ISA 配置、显式指定的独立 TOML、编码片段配置、样本输入与输出参数。支持长参数的 `--key=value`，保留路径中的空格。自动镜像执行目录下的 `configs/` TOML。区域规则中的 `file` 表示 IR 源位置。只解释本任务实际使用 TOML 的已核实输出字段，未使用配置仍可镜像，但不影响本任务输出判定。配置符号链接保留逻辑目录名，冻结实际内容；输入和可写输出目录冲突会被拒绝。工作区外文件映射到 `_external/`；输出须位于 attempt 内。未知文件接口仍需增加角色识别，目录输入与未确认的配置 include 语义不在当前支持范围内。

远端输入按设备、inode、size、mtime、ctime 检查；变化时复制并校验内容，发布不可变对象。源工作文件不硬链接进缓存。本轮首次准备远端任务时发现的文件版本固定，后续运行感知修改。本地直接读取原文件，行为与原生 Make 相同。各节点以文件锁合并并发传输，只接收缺失对象；小 TOML 改动不会重传 IR 或二进制。这里的增量单位是文件版本，未实现同一大文件内部的 rsync 差量。

远端动态 ELF 的 loader 与 `ldd` 依赖会自动缓存，并在原 timeout 内通过缓存 loader 启动，不依赖远端绝对 Z3 RPATH。缓存ELF及真实isarch在preston／4090的glibc2.35上均已运行；跨版本loader／Z3的短clause验收通过。额外工具、动态打开的隐藏依赖不能由 `ldd` 自动证明完整。

## 状态、日志和结果

每轮入口在终端打印 `scheduler/runtime/native/runs/<run-id>/`。其中 `status.json` 为资源与状态摘要，`state.sqlite` 保存任务状态与状态事件，`jobs/<job-id>/` 保存参数和退出证据。本地额外保存启动/完成元数据，不复制产物或日志；远端另保存实时片段、最终 `tail.log` 与产物索引。

状态库统一通过 `open_state` 打开，写连接使用 WAL，所有连接的 `busy_timeout` 为 30 秒；避免直接对 `state.sqlite` 调用 `sqlite3.connect`。

远端任务的数据位于 `<work_dir>/native/`：

```text
cache/<workspace-id>/objects/                 # 不可变共享对象
cache/<workspace-id>/generations/<id>/READY    # 已发布 generation
jobs/<job-id>/attempt-<id>/work/root/isla/     # 独立执行目录
jobs/<job-id>/attempt-<id>/work/stdout.log     # 完整日志
jobs/<job-id>/attempt-<id>/result.json         # 退出证据、索引和尾部
```

本地任务的 `output/log/<clause>.log` 是完整原生日志，直接实时写入，没有调度器首部、截断或尾部重放。本地结果已在原 cwd，无需 fetch；其调度证据见 run/jobs 下的 `result.json`。

远端任务在主控原有的 `output/log/<clause>.log` 接收最多 1 MiB 实时片段（每任务约 4 KiB/s）及最终 64 KiB 尾部，并标明两者可能重叠。它不是完整远端日志。完整 JSON、trace、样本和 SMT dump 留在节点；自动回传监督器 process JSON、状态行、退出码及产物路径/大小。主控不伪造本地监督器 PID，不给大 JSON 写空占位文件。日志配额按任务控制，当前没有额外的全 run 带宽整形。日志通道停止读取不会阻塞 worker 的取消处理；已确认退出但尾部存储失败时单独记 retrieval=pending，仍释放 CPU。

```bash
python3 scheduler/scripts/manage_data.py --node preston list
python3 scheduler/scripts/manage_data.py --node preston --job-id <job-id> summary
python3 scheduler/scripts/manage_data.py --node preston --job-id <job-id> fetch
python3 scheduler/scripts/manage_data.py --node preston --job-id <job-id> delete
```

`fetch` 默认保存到 `scheduler/runtime/native/retrieved/`，也可指定 `--destination <archive.tar.gz>`。归档保留完整结果；其中输入符号链接引用节点缓存，不是可搬移的输入包。取数不会重新求解，删除拒绝未确认结束的 attempt。

Ctrl-C/TERM 只取消本轮任务。本地 proxy 直接启动原监督器，继承原日志文件与完整环境；收到取消或检测到主控退出时，把 TERM 交给原监督器清理 timeout 和后代；新版 driver 明确发布的有限交接窗口允许原 proxy 等待新 controller，窗口过期仍清理。proxy 意外退出时，controller 按保存的进程启动身份接管取消；主控异常退出时，包装入口结束本轮 Make，避免 proxy 等待 zombie 主控。部分主控 Python 缺少 pidfd 接口，接管助手使用原监督器同样要求的 `/usr/bin/python3` 验证身份并发信号。收取本地证据时按本次 clause 和 supervisor PID 精确读取 process JSON，保留历史状态行，不将同目录其他任务或旧结果计入完成证据。旧路径（resilience.enabled=false）：远端仍由 worker 监督，控制通道 EOF 或 60 秒租约失效也会触发清理。断线时短暂重连读取最终证据；无法确认则记录 UNKNOWN、返回 125、保留预约并隔离节点，不自动重跑。下一轮发现旧 attempt 未确认结束会拒绝该节点，须先查看节点 result.json 与进程证据。本地未确认任务另记录在 `<work_dir>/native/local-unknown/`，核实任务已结束后再人工处理该记录。普通路径的 SQLite 用于留存与核查；启用 `--durable` 时可通过后文入口恢复 controller／driver。

同一 cwd 有 Make 运行锁；每节点还持有主控独占锁，防止多个 controller 重复计算同一份容量。因此当前不同工作树也不能同时共享同一节点。此限制不影响单轮多机调度。原生模式不会申请这些锁。

## 验证与历史入口

```bash
python3 -m unittest discover -s scheduler/tests -v
```

测试使用 `scheduler/runtime/` 下的原生 Makefile 副本与短任务，覆盖两种模式、本地零缓存/零 stage/零 SSH、原地完整日志和产物、原环境、QoS、远端增量缓存、SSH 协议、退出码、租约、取消、取数及 ELF 运行库。实际验证范围和日志见 [RESULTS.md](RESULTS.md)，实现状态见 [NATIVE_STATUS.md](NATIVE_STATUS.md)。

旧容器部署与提交工具保留，历史记录见 [PLAN.md](PLAN.md)、[RESEARCH.md](RESEARCH.md)。读取旧 Condor 数据须显式使用 `manage_data.py --backend condor ...`；默认取数后端已经改为 native。旧验证不能作为原生三节点验收。

2026-11-11满载资源查询：transport.usage的15秒看门狗曾在preston真实F64验收时触发，导致全停；旧日志无法细分SSH启动／du等待原因。现最多等待60秒取得完整资源报告，deadline触发明确说明原因，仍全停、不复用旧值或部分计数、不自动重试。新增2项TDD，全套103项通过；后续真实满载复验见实测第62—63轮。


2026-11-11停止规则：普通合并拒绝的次数／占比仅作为观察，不自动停止；SpeculativeRejectReason::UnknownExtern仍为错误。直接入口加`--continue-on-timeout`时，仅监督器确认的纯外部墙钟timeout/124记录后继续派发，其他执行／资源错误默认仍全停；单项执行错误可另用 `--continue-on-error` 放行，资源保护不变。不加超时参数时保留原超时退出。启用后批次exit0只说明调度完成，必须逐项读取results.jsonl，timeout不等于finished。本项目remote_driver.py启用此参数，将超时待修及最后拒绝原因／源位置写known-slow.json，重启跳过其deferred项。

`run_remote.py --continue-on-error` 默认关闭；开启后只隔离已确认结束的单项求解／执行错误。运行中发现该项错误时仍终止该项并收取退出凭据，保留 `errors`、`error_count`、`problem`、路径统计和原始退出码；其最终 `outcome=error`，后续任务继续。批次退出0表示调度完成，必须逐项查看 `results.jsonl`；有错误不能据批次退出码判为全部成功。

| 情况 | 开启后的处理 |
| --- | --- |
| SMT timeout、panic、Poison、SpeculativeRejectReason::UnknownExtern；非零未完成路径统计；已确认的普通执行失败 | 该项 error，继续队列 |
| 外部墙钟 timeout／124 | 仍单独由 `--continue-on-timeout` 控制 |
| UNKNOWN／缺失退出凭据，或基础设施错误与求解错误同时出现 | 全停，保留未确认状态，不自动当作普通失败重跑 |
| 磁盘或缓存／输出达到预防性阈值 | 默认告警并继续，显式配置 `storage_threshold_action = "stop"` 时全停 |
| 显式配置的日志停写终止 | 全停 |
| 纯单任务 RSS／scope OOM | 沿用既有规则，仅停止该项 |
| 显式整批取消、controller 自身异常 | 全停 |

```bash
python3 scheduler/scripts/run_remote.py --batch tasks.json --continue-on-error --continue-on-timeout
```

逐项取消仍沿用原行为，不等于整批取消；`--continue-on-error` 不忽略用户创建的 run/stop 或信号。



2026-11-11第70轮资源查询修订：资源查询改为每节点独立轮询；首次完整报告前不派新任务。查询异常或单次60秒超时时，仅暂停该节点的新预约，不取消运行任务、不释放其预约、不把节点改成执行身份未知；5／10／20／40／60秒退避，后续封顶60秒，连续5次失败写resource-warnings.json告警，仍不全停。完整报告恢复后清零失败并恢复该节点资源准入，但不会解除执行身份未知等其他隔离。storage.json的checks标记paused／last_error／next_check／last_success，旧资源数值仅作诊断，不能据其向暂停节点派单。各节点并行，单次SSH查询仍60秒有界，du总扫描45秒有界；超时诊断包含最后阶段，完整报告含timings。实际磁盘／总缓存门槛仍全停，其他执行错误规则不变。


2026-11-11节点偏好调整：preston降为低优先级补位，优先使用4090。该历史版本controller仅启动时load_config并构造QoS，不支持热加载；修改nodes.conf不会改变已启动主控的内存配置。让当前批次自然结束，下次启动自动使用新顺序，不为切换配置取消运行任务。


2026-11-11第71轮停写保护修订：客户端日志可能在排队前创建，不能用文件mtime推断任务运行时长。仅实际Popen后且曾观察到字节输出的任务，按单调时钟计算1800秒无增长才停止；空日志由外部墙钟等保护。progress的running_seconds与log_idle_seconds为运行期指标，log_mtime仅供诊断。

第 70、71 轮的全停与停写缺省适用于当时版本。 [现行批次配置](#直接-isarch-与批量实测2026-11-10)

### 独立运行的资源例外

默认 RSS 上限为 32 GiB，停写终止关闭。独立运行可通过单独的 `--config` 文件设置 `[native].direct_resource_limits`，由本地及远端 worker 执行。`memory_guard=none` 时 `rss_limit_bytes=0` 显式取消 RSS 轮询门槛。`min_available_memory_bytes` 与 `stop_on_oom` 仅作诊断。`log_stall_seconds=1800` 启用 30 分钟停写终止。`log_stall_seconds=0` 或省略该项时关闭停写终止。

第79轮专用配置以可用内存20GiB底线和OOM全停替代32GiB RSS门槛，两个节点独立执行；该资源例外不代表主队列默认值变化。范围、授权与测试见[探针记录](../agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。

并行合并保留了通用命令／emu 的 `--command-task` 与 batch 条目接口；必须声明完整 command_task 任务文件，不能从任意命令自动推导新增 clause。该接口的实现和既有测试来自根仓并行会话，本补丁不删除其成果。

## 显式通用命令任务（2026-11-12）

`run_remote.py --command-task <JSON文件>` 可派发已部署的任意命令，不再要求命令名为 isarch，也不推断业务参数的文件角色。旧 isarch argv 与 Make 默认行为不变。任务示例：

```json
{
  "id":"EMU",
  "cores":4,
  "argv":["~/isla-runner/emu-bundle-3f20ac89e/run-emu.sh","-i","./program.elf","--diff","./observer.so","-C","100000"],
  "inputs":{"program.elf":"/本机任务目录/program.elf","observer.so":"/本机任务目录/observer.so"},
  "outputs":["native-nemu-trace.jsonl"],
  "environment":{"XIANGSHAN_DIFF_SO":"~/isla-runner/emu-bundle-3f20ac89e/riscv64-nemu-interpreter-so","PAYLOAD_PC":"0x80000100","EXIT_LOW":"0x80000200","EXIT_HIGH":"0x80000280"},
  "links":{"riscv64-nemu-interpreter-so":"~/isla-runner/emu-bundle-3f20ac89e/riscv64-nemu-interpreter-so"}
}
```

id 使用字母、数字和下划线，cores 为资源声明，`--threads` 如提供则必须与 cores 相同。inputs 显式映射 cwd 内相对名称到本机绝对文件路径；outputs 和 links 名称不能越出 cwd 或占用内部 `_scheduler` 目录，也不能覆盖输入。links 只用于引用节点上预先部署的文件。argv、环境值和链接目标的 `~/` 在执行节点展开，不经过 shell 拼接；其他字符串保持原样。

```sh
python3 scheduler/scripts/run_remote.py --config scheduler/nodes.conf \
  --workspace <工作区> --cwd <任务目录> --node public-4090server \
  --threads 4 --timeout 120s --run-dir <新主控目录> --command-task <任务.json>
```

改为 `--node preston` 即使用 nodes.conf 中 preston 的地址和资源配置。批量可使用 `--batch`，每项为 `{id,cwd,command_task}`；不能在同一项同时提供 command_task 和 argv。queue-depth 限制未完成请求数，包含运行中任务（负数表示不限，0 非法），实际执行沿用节点 owner、QoS 半数核门槛、reserved_cores、动态他人负载统计、兼容的 external_cores 以及资源保护与取消规则；不另建 SSH 连接层或槽位机制。同一节点仍不能由多个 controller 同时占用，不得删除 owner 锁绕过。

通用任务继续由原 solve_process 监督器和 timeout 运行，完整日志保存在 attempt/work/stdout.log，业务产物保存在 attempt/work/root/<cwd>/。返回码 0、执行证据确认且无日志/资源错误时 outcome 为 finished；不要求 isarch summary。磁盘阈值和停写终止采用本轮配置。stop 文件或 TERM 仍取消本轮，不能把入口退出本身当作远端退出证据。

默认仍不自动 fetch。需要完整日志和产物时，使用既有 manage_data.py 的 fetch 与 --destination；取数不会重跑，也不删除节点任务。显式业务客户端可按需调用 fetch，例如 Rust 差分执行器必须取得完整日志与 NEMU 追踪才能判定。清理仍由用户通过已确认 job 的 delete/prune-cache 完成。


## 单任务内存保护（2026-11-13）

不再因节点MemAvailable低于20GiB（或其他旧底线）／全机OOM计数变化取消整批。普通任务默认RSS32GiB，纯RSS触线只结束该job；结果为 `outcome=rss_resource_terminated`，不算求解错误、不重排该job、不取消其他节点或任务。批次退出0只表示调度完成，须逐项读取results.jsonl。若同时有panic、Poison、SpeculativeRejectReason::UnknownExtern、未完成路径或其他真实错误，默认全停；开启 `--continue-on-error` 后仅确认属于任务自身错误且未命中全局保护时继续。

节点可配置并热重载：

```toml
memory_guard = "systemd-run"   # 缺省 "none"，沿用RSS轮询
rss_limit_bytes = 34359738368  # 每任务32GiB，systemd-run模式必须为正数
```

节点RSS值覆盖native默认值，native.task_resource_limits和run/resource-limits.json的clause／job覆盖仍更具体。memory_guard切换对后续attempt生效；已有scope的正RSS阈值会在资源检查周期通过systemctl --user set-property更新。没有scope的旧任务不会被迁移或重启，继续RSS轮询。none模式的0表示明确放弃RSS轮询，不再用节点底线替代它。

启用时在原timeout内部以 `systemd-run --user --scope -p MemoryMax=<字节> -p MemorySwapMax=0` 包裹isarch／loader；原solve_process监督器留在scope外，保留退出证据。command_task 同样使用节点的 memory_guard：scope 包裹 `python3 commands.py task.json`，其在 scope 内设置任务环境、链接并 exec 原 argv，字段不变。本地与远端均适用；无法识别的启动包装明确拒绝，scope 启动失败不会回退到无保护执行。`none` 节点保留原启动方式和RSS轮询。

每个attempt独立scope，只根据其memory.events中的oom_kill／oom_group_kill或systemd Result=oom-kill确认scope OOM，并定向清理该scope，不把任意137退出或全机OOM增量冒充RSS。退出证据已确认且没有真实执行错误时，scope OOM 结果为 `rss_resource_terminated`，不重排、不写全局stop，队列继续。Make客户端仍可按recipe失败停止后续目标，批次级资源接续应使用run_remote。

command_task 的 MemoryMax 沿用现有资源覆盖：run 的 job > clause > default，内部 job_id 比队列 id 更具体；run 文件覆盖 nodes.conf，节点RSS覆盖native默认。32GiB只是节点默认值，例如 job 覆盖为256GiB时 scope 也会设为256GiB；不能把默认值当作不可提高的节点硬上限。启用scope时最终上限必须为正数，正上限热更沿用同一控制策略。

2026-11-14 的 command_task 扩展、替身测试和失联取消调查见[本轮报告](../agents/pathmerge_remote_20261110/scheduler-memscope-report.md)。

4090、preston已用64MiB短Python scope确认memory.max=67108864、memory.swap.max=0，当前均有有效user session，nodes.conf已启用。两节点Linger=no：须保留用户登录会话；无人登录的长期任务应由管理员先执行 `loginctl enable-linger <用户名>`，本次未修改linger。旧systemd不支持MemoryOOMGroup属性，本实现不传该属性，发现本scope OOM后定向kill其剩余进程。新节点应先做同样的小检查；user bus／memory委派不可用时保持none，不能静默降级为无界执行。运行证据和限制见[内存保护报告](../agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。

### earlyoom（可选，调度器不依赖）

共享服务器须先与管理员和其他使用者协商。Debian／Ubuntu可由管理员安装earlyoom，审核 `/etc/default/earlyoom` 的阈值／偏好规则后用 `sudo systemctl enable --now earlyoom` 启动，并查看 `journalctl -u earlyoom`；调度器不运行安装或服务管理命令。earlyoom可能杀机器上内存大／oom_score高的进程，包括他人的，不提供单任务隔离，也不等同于scope MemoryMax。它造成的外部SIGKILL没有本scope OOM证据时不会被伪报为RSS终止；按既有未知／执行错误规则处理。

MemoryMax是单任务上限，不预留整机内存；多任务／多人用量合计仍可能超过物理内存，应结合合适的RSS上限、max_jobs及管理员策略使用。

## 常驻 daemon 与启停（2026-11-14）

从仓库根目录执行。使用者通过 `append_queue.py` 提交任务；它只写共享队列，不新建 controller。

```bash
# 后台常驻，空队列会继续等待；也可指定 --node、--config、--timeout。
python3 scheduler/scripts/sched_ctl.py start --backend daemon
# tasks.json 是完整任务数组，条目格式见下例。
python3 scheduler/scripts/append_queue.py --batch tasks.json
python3 scheduler/scripts/sched_ctl.py status
python3 scheduler/scripts/sched_ctl.py status --json
# 关闭队列，等已接收任务做完；最多等待 60 秒，超时只报告仍在收尾。
python3 scheduler/scripts/sched_ctl.py stop --wait 60
```

`tasks.json` 示例（按实际工作区替换绝对路径，所有任务使用明确且不同的 id）：

```json
[
  {
    "id": "C_ADD-001",
    "cwd": "/path/to/workspace/isla",
    "argv": ["/path/to/isarch", "-A", "/path/to/model.ir", "-C", "/path/to/isa.toml", "-T", "32", "solve-state", "--clause=C_ADD"]
  }
]
```

daemon 的 `start`／`restart` 支持相同的 `--continue-on-error` 选项，默认关闭。两种后端及打印的 systemd unit 均透传；复用现有启动机制，实际选择保存在 `<home>/daemon.pid` 的 `command` 数组中。每次 start／restart 按命令行显式选择，不从上次运行自动继承，不需要新增运行目录配置。

```bash
python3 scheduler/scripts/sched_ctl.py start --continue-on-error --continue-on-timeout
python3 scheduler/scripts/sched_ctl.py restart --wait 60 --continue-on-error --continue-on-timeout
```

选项仅对新启动的运行生效。现有运行使用启动时冻结的代码与选项，不会因源码变化改变行为。

默认目录为 `scheduler/runtime/daemon/`，含共享队列 `queue.json`、当前运行 `run/`、JSON 格式的 `daemon.pid`、追加日志 `daemon.log` 和监督器退出记录 `exit.json`。`start`、`append_queue`、`status`、`stop`、`restart` 都接受 `--home DIR`；使用自定义目录时每次须传入相同值。默认目录已被 `scheduler/.gitignore` 的 `runtime/` 覆盖。不同 home 不改变每节点只能有一个 controller 的限制。

`daemon` 后端通过 setsid 脱离终端，标准输入关闭，日志写入固定文件。pid 文件记录 PID、进程启动时刻和机器启动身份；重复 start 会拒绝并给出现有 PID。进程身份不匹配时拒绝 start／stop，不向该 PID 发信号。包装进程只监督原 `run_remote.py --queue-file ... --watch-queue --queue-depth -1 --run-dir ...`，不改变 owner 锁、派发或失败规则。节点占用造成的实际退出 125 会原样返回，不重试。现有网络恢复模式的 ready 仅表示 controller 已可接收请求；节点是否能派发仍须看 status／preflight，start 不额外等待所有节点空闲。

`start` 默认最多等待就绪 40 秒，可用 `--startup-wait SEC` 修改；超时返回非零并提示查看 status，后台进程可能仍在启动。不要因此重复 start。任何时刻都不会用进程名匹配来停止其他进程。

```bash
# 立即请求取消本实例全部在途任务；仍须等待调度器清理。
python3 scheduler/scripts/sched_ctl.py stop --now --wait 60
# 优雅停止后重启；若 60 秒仍未退出，返回非零，不启动第二个进程。
python3 scheduler/scripts/sched_ctl.py restart --wait 60 --backend daemon
```

stop 默认等待 0 秒，只发布请求并报告是否仍在收尾。优雅停止会设置队列 `closed=true`，之后追加会被拒绝；`--now` 只创建本实例 `run/stop`。再次 start／restart 时保留原队列文件：旧 `run/results.jsonl` 中已有最终结果的 ID 从队列移除，其他条目保留原内容和顺序，队列重新开放；旧 run 移至 `history/`，保留结果和日志。失败或取消但已有最终结果的 ID 也不会自动重试；显式重跑请追加新 ID。没有最终结果的条目可能在重启后重新执行，这不提供跨崩溃的恰好一次执行保证。未退出的旧 controller 会阻止重用 run。

status 同时读取 `run/status.json` 和 `run/queue-status.json`，列出进程／unit、每节点预约核数与运行数、队列状态计数和最近错误。退出后保留的数字是最后一次快照；是否活动以进程启动身份和 unit 状态为准。

### systemd user 后端

```bash
# transient service；不修改用户服务或 linger 配置。
python3 scheduler/scripts/sched_ctl.py start --backend systemd
python3 scheduler/scripts/sched_ctl.py status
python3 scheduler/scripts/sched_ctl.py stop --wait 60
# 只输出可安装的 unit 文本，不启动服务或写运行目录。
python3 scheduler/scripts/sched_ctl.py start --print-unit > sched-daemon.service
```

transient unit 名为 `sched-daemon-<home 摘要>.service`，`Restart=no`，避免自动重启争抢 controller。两种后端的队列、日志、停止方式相同。systemd 后端要求当前用户的 user manager／DBus 可用；本入口不执行 `systemctl stop` 或修改 linger。普通 systemd unit 使用 `KillMode=mixed`，直接停止服务时由监督器取消在途任务并最多清理 300 秒。启用 `--durable` 的 unit 使用后文的停止方式。

长期使用者可把打印文本保存到 `~/.config/systemd/user/`，文件名采用输出首行建议的名字；确认路径、节点和 home 后，自行 `systemctl --user daemon-reload` 与 `systemctl --user enable --now <unit 名>.service`。安装的 unit 使用 `_service` 内部入口，每次启动均建立新运行并保留共享队列；不要同时启动另一种后端。unit 中使用生成时的 Python 和脚本绝对路径，移动 checkout 后须重新生成。

已核实的 4090／preston 为 `Linger=no`：无人登录时 user manager 可能被回收，用户服务不能保证持续运行或随机器启动。需要管理员先执行 `loginctl enable-linger <用户名>`。脚本不会修改这些设置。当前仅用 mock 验证 systemd 命令和 unit 文本，未实际启动服务或验证开机自启。

## 热交接首次部署

**首次部署须等旧批次正常结束。旧 daemon 启动时没有热交接所需的记录和独立执行管理进程。** 每轮使用启动时冻结的代码。请在计划内的批次边界部署。

1. 用旧版 `sched_ctl.py status --home "$SCHED_HOME" --json` 查看当前实例。暂停提交方追加，等 `queue_counts` 中没有 queued／running、所有节点的预约核数和运行数均为 0。状态数字可能是最后一次快照，须结合 `running` 和进程身份。
2. 用旧入口运行 `sched_ctl.py stop --home "$SCHED_HOME" --wait 60` 正常收尾，再用 status 确认 `running=false`、driver 与包装均已退出、旧 `run/ended.json` 存在且本轮正常退出。随后核对 `run/summary.json` 和最终退出记录中的 UNKNOWN、未清理 attempt 和错误。stop 在等待期限内仍可能报告「正在收尾」，此时继续检查，确认后再启动。旧证据由新版 start 归档。
3. 从新版 checkout 用同一 home、原实例的节点配置、后端、超时和错误处理选项启动，额外指定 `--durable`。下面示范 systemd 后端。原后端为 daemon 时使用 `--backend daemon`。安装型 systemd unit 可先用同样参数加 `--print-unit` 生成新版定义，等旧实例退出后再更新 user unit 并启动。

   ```bash
   python3 "$NEW_SCHEDULER/scripts/sched_ctl.py" start --home "$SCHED_HOME" \
     --config "$NODES_CONF" --backend systemd --durable
   python3 "$NEW_SCHEDULER/scripts/check_handover.py" --run "$SCHED_HOME/run" --require-durable
   ```

4. 确认检查命令退出 0，`durable_ready=true` 且 `problems=[]`。该检查核对执行管理进程、当前 controller 与当前 driver 的启动身份。节点能否派发另看 `preflight.json` 和 `status.json`。部署后可用独立短任务检查目标节点。在途远端任务可加 `--probe-remote` 查询原 attempt，该查询不写取消位或续租。

直接调用 `run_remote.py` 时，同样须显式加 `--durable`。需要用独立 systemd 用户服务承载执行管理进程时，再加 `--execution-backend=systemd`。

## daemon／driver 替换与崩溃恢复

独立执行管理进程持有 controller、proxy、日志和本机 owner 管道。`guardian-children.json` 保存原客户端的身份和退出码，driver 恢复时认领原客户端。SQLite 的唯一完成记录可补写 `results.jsonl`。

```bash
# 计划替换 daemon、driver 和 controller。
python3 scheduler/scripts/sched_ctl.py replace --home "$SCHED_HOME" --source "$NEW_SCHEDULER" --wait 60
# 原执行管理进程仍存活时，恢复异常退出的 daemon 或 driver。
python3 scheduler/scripts/sched_ctl.py recover --home "$SCHED_HOME" --source "$NEW_SCHEDULER" --wait 60
```

计划替换先预检新代码快照并交接 controller，再退出旧 driver 和包装进程，从原 run 启动新 driver。查看当前 `driver-ready.json`，也可用 `check_handover.py --require-durable` 核对新进程是否已就绪。恢复入口按保存的 PID 和启动身份结束旧 driver、controller 与包装进程。新 controller 先推进原 owner 的代次，再续原 attempt 的租约。远端拒绝旧代次的 launch、续租、取消、策略修改和 owner 释放。只有确认原 attempt 从未接纳时才允许重新派发。UNKNOWN 与 LOST 继续保留应有的预约和隔离。

直接 driver 模式可用以下命令重新连接或替换 driver。

```bash
python3 scheduler/scripts/run_remote.py --resume-run "$RUN"
python3 scheduler/scripts/replace.py --run "$RUN" --source "$NEW_SCHEDULER"
python3 scheduler/scripts/replace.py --run "$RUN" --source "$NEW_SCHEDULER" --recover
```

启用 `--durable` 后，systemd 外层包装 unit 使用 `KillMode=process`，独立的 `isla-execution-*.service` 使用 `KillMode=control-group`。包装收到 TERM 后可退出，执行进程和任务继续存活。停止任务使用 `sched_ctl.py stop` 正常收尾，或加 `--now` 取消本实例任务。计划更新使用 replace，崩溃恢复使用 recover。替换后的包装 unit 名可能变化，以 status 为准。

恢复须在本轮宽限期和原远端租约内完成，取更早的截止时间。已经开始清理、身份或检查点无法确认的任务拒绝无损认领。执行管理进程及其 unit 要保持存活；进程本身死亡、主机重启、执行 unit 被清空、磁盘损坏和跨协议版本升级超出无损恢复范围。legacy 远端仍不支持该模式。已停止或已结束的轮次不会复活。
