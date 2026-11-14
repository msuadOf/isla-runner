# command_task 内存隔离与 daemon 停止调查（2026-11-14）

## 结论

本轮在 `.worktree/sched-memscope-20261114`、分支 `sched-memscope-20261114` 实施，基线为 master `25a35b3d`。仅修改 `scheduler/` 和本报告；未执行 Git 写操作，提交及合并交给 Claude。现有主工作区未提交内容保留；按简报限定，不修改全仓状态表或其他议题文档。

已让 command_task 使用节点配置的 systemd scope，监督器仍在 scope 外，scope OOM 仅结束本任务。沿用已有资源覆盖，不增改 command_task 字段。以下结论限于本机替身验证，未进行真实远端或真实 scope OOM 压测。

**本次事故不是“单节点失联必然全停”。** 默认 resilience 原本会在失联宽限后把旧 attempt 标为 LOST，并将 job 重排到健康节点。本次在失联期间收到了该任务的显式取消请求；宽限结束时进入“取消、退出证据未确认 → UNKNOWN”分支，入口按 UNKNOWN 全停规则取消了其他 22 项。这是现行保护规则的组合行为，README 原文没有把这个例外说清楚。本轮保留停止规则，只补充说明与改法建议。

**32GiB 也不是事故任务的实际限额。** 只读历史中，run 的 job 覆盖已把它改为 `274877906944` 字节，即 **256GiB**。最后一次进展显示 RSS `43771445248` 字节，约 40.765GiB，资源上限仍为 256GiB。因此缺少 scope 是漏洞，但不能把 RSS 轮询未在 32GiB 终止全归因于轮询间隔；即便采用本轮 scope，实现也会按已有优先级使用 256GiB。若要让该任务限于 32GiB，后续需由运行负责人调整对应 run 覆盖；本轮没有修改它或 nodes.conf。

## 范围与步骤

1. 先补 scheduler 回归测试，使用本机短命令、已有监督器及 systemd 命令替身，不启动真实 isarch，不连接远端。
2. 移除 command_task 的 scope 排除条件，沿用节点模式、资源优先级及 OOM 取证；拒绝无法识别的启动包装，不静默回退。
3. 更新 scheduler README 的内存保护和失联取消例外说明。
4. 用简报指定的全套 unittest 命令验收，检查本次差异；事故历史仅只读。

热点：`scheduler/native/live.py`（配置冻结、资源覆盖）、`scheduler/native/worker.py`（scope 包裹及证据）、`scheduler/native/commands.py`（通用命令启动协议）、`scheduler/tests/test_memguard.py` 和 `scheduler/tests/test_command_tasks.py`。本地及远端执行均复用 MemoryGuard，不另建调度路径。

## command_task 命令前后

以下省略每次生成的唯一 scope unit，只列节点默认 32GiB、没有更具体资源覆盖时的示例：

```sh
# 修改前
python3 solve_process.py run --clause TASK -- \
  timeout --signal=TERM --kill-after=30s 120m \
  python3 commands.py task.json

# 修改后
python3 solve_process.py run --clause TASK -- \
  timeout --signal=TERM --kill-after=30s 120m \
  systemd-run --user --scope --quiet --unit=isla-isarch-<唯一标识>.scope \
    -p MemoryMax=34359738368 -p MemorySwapMax=0 -- \
    python3 commands.py task.json
```

`commands.py` 在 scope 内建立声明的链接、合并任务环境，再 exec 原始 argv，因此 shell、显式 loader、包含空格的参数和环境值沿用原语义，实际命令及其普通后代处于 scope 内。监督器和 timeout 在 scope 外。`memory_guard=none` 保留原命令和 RSS 轮询；启用 scope 时非正 RSS 上限拒绝。systemd-run 启动失败保留非零退出证据，不再次无保护启动。scope OOM 仍只按该 scope 的 memory.events 或 `Result=oom-kill` 识别，不凭裸 137 或全机 OOM 计数推断。

资源沿用现有实现：节点 RSS 覆盖 native default，native clause 可再覆盖；run 文件再覆盖配置，run 内 job > clause > default，内部 job_id 比稳定队列 id 更具体。正上限热更沿用 `set-property` 和 RSS 轮询；本轮不改变原有更新延迟及失败诊断。

## 事故取证

证据根目录为 `scheduler/runtime/daemon/history/20261114-130234-a6fd7961/`，下列时间统一为 UTC+8。调查只读取文件、只读 SQLite 和 daemon 状态，没有改历史文件、控制文件或在途进程。历史冻结代码的 controller、run_remote、live、worker 与本轮修改前基线内容逐字节相同，无需从其他旧报告推断行为。

| 时间 | 已记录事实 | 证据 |
| --- | --- | --- |
| 12:28:43.330 | 接受 fflags 五项 job 的 RSS=256GiB、可用内存诊断=2GiB 覆盖 | `reload-events.jsonl`、`resource-limits.json`，updated_by 为 `fflags-own-jobs-available2GiB-policy` |
| 12:31:09.744 | RFWVVTYPE 已 RUNNING | `state.sqlite` 的 events 表 |
| 12:31:14.684 | worker 确认资源 revision=2，RSS 上限=256GiB | `reload-events.jsonl` 的 worker_applied |
| 12:42:44.533 | 最后进展 RSS≈40.765GiB，available≈3.2GiB，无执行错误、problem=null | `jobs/a483580c2df8410faa70c437c9b7cf38/progress.json` |
| 12:42:58.145 | 4090 SSH banner 超时，attempt DISCONNECTED | `infrastructure-events.jsonl`，attempt `106acb2138ce46d488f7ac77d2b21cb9` |
| 12:44:13.404 | 接受只取消该任务的 control.json | `reload-events.jsonl`、`control.json`，updated_by 为 `fflags-memory-pressure-ssh-unresponsive` |
| 12:46:10.432 | 宽限后最终 UNKNOWN，return_code=125、execution_confirmed=false | `state.sqlite`、该 job 的 `result.json` |
| 12:46:29 | run_remote 最终 130，controller 0；unknown=1、interrupted=22 | `ended.json`、`summary.json` |

最终 `status.json` 显示本机及 preston 仍 online；4090 为 offline、execution_unknown，保留 32 核预约。没有 `all_nodes_unavailable` 或 `attempt_requeued` 事件，没有 `problem.json`；因此不能解释成“所有节点失联”或真实求解错误引发全停。历史只有节点无响应与内存使用的关联证据，未获得内核现场，不能据这些文件确认整机 OOM 的具体机制。

## 全停的代码路径

以下行号按本轮交付源码；对应历史代码另在上述冻结目录留存。

- `scheduler/native/live.py:104` 的 `apply_control` 将稳定队列 id 写入 cancel 文件；`scheduler/native/controller.py:441` 的 `cancelled` 同时识别内部 job_id 与队列 entry_id。
- `scheduler/native/controller.py:206`：`recover_remote` 宽限结束后，若已取消或已有全局 stop，调用 `finish(..., release=False)`；仅未取消时进入 `requeue_lost`。故取消任务不被自动重排。
- `scheduler/native/controller.py:304`：`finish` 在不能确认退出时保留预约并设置 execution_unknown，任务状态成为 UNKNOWN。`reconcile_node:214` 拒绝重新准入这种未知节点。
- `scheduler/scripts/run_remote.py:52`：`stops_batch` 第一条规则即 `not execution_confirmed → True`。它比逐项取消继续规则优先；收取 UNKNOWN 后在 `run_remote.py:264` 创建全局 stop。
- `scheduler/native/controller.py:765`：serve 看到 stop 设置 stopping；schedule 取消其余等待项。`run_remote.py:264` 每遇一个终止结果都重新赋 `code = result['return_code'] or 1`，后续 22 项取消的 130 覆盖最初 UNKNOWN 的 125。因此最终 130 不证明收到了外部 SIGINT；此处返回码会掩盖最先的停止原因。
- `scheduler/scripts/sched_ctl.py:216`：daemon 服务包装只等待 run_remote，并原样保存其退出码；没有自动重启或故障节点独立运行策略。退出的是 run_remote，daemon 随之结束；不是 controller 崩溃。

README 的失联宽限／LOST 重排适用于未取消且无真实执行错误的任务；UNKNOWN 全停和“不自动重跑 UNKNOWN”是已有安全策略。此次未改变。另有诊断缺口：`scheduler/native/resilience.py:63` 的 unresolved_attempts 只枚举 LOST，故历史摘要为 `[]` 不能证明这个 UNKNOWN 已清理；应以 job 证据和 execution_unknown 为准。

## “只隔离该节点、其余继续”的最小可行方向与风险

不能仅删除 `stops_batch` 中 UNKNOWN 的停止判断：那会放过本地未知进程、真实错误伴随证据缺失及主控异常等情况；还会失去当前 UNKNOWN 节点的后续错误取证。

建议限定为“resilience 开启、远端、基础设施断连、已显式取消、无已知执行错误”的 UNKNOWN：

1. 保持该 job 最终 UNKNOWN，保留原 attempt、预约和节点隔离，禁止重排；其余健康节点继续接队列。结果带控制器确认的隔离标记，入口只对此标记不全停，不泛化到其他 UNKNOWN。
2. 将这种 attempt 登记到独立的未决取证集合，持续只查询、续传取消并收取迟到结果；真实执行错误仍按原规则停止。取得可信结束证据后才允许释放原预约及节点隔离，不能靠预检成功释放。
3. 摘要纳入 UNKNOWN 未决 attempt，保留首次停止原因／返回码，确保用户可以看见未知任务；失去全部健康节点后仍按宽限全停。

风险包括：长期占用预约和隔离、远端残留直到租约／取消生效、迟到错误晚于其他任务完成、多个 attempt 证据归属及节点重新准入。现有 reconcile 只处理 LOST 且对 execution_unknown 直接返回，不能安全复用一个条件分支完成上述要求。**本轮不实现该策略；只写建议，交由用户决定。** 返回码首因和摘要 UNKNOWN 的问题亦仅报告，不扩展本次修复范围。

## 验证结果

受测版本：master `25a35b3d` 加本工作树所列未提交补丁；没有改真实 isarch、IR、节点配置或运行数据。

在任务工作树执行简报指定命令，日志落在 /data1 上的本工作树 `scheduler/runtime/`：

```sh
LD_PRELOAD=libeatmydata.so.1 ISLA_SCHEDULER_SOURCE_ROOT="$(realpath ../..)" \
  python3 -m unittest discover -s scheduler/tests -v \
  > scheduler/runtime/memscope-green.log 2>&1
```

| 阶段 | 结果 | 日志 |
| --- | --- | --- |
| RED：先加入5项回归，未改实现 | 235项，4失败／1错误，均来自新增回归；260.218秒，退出1 | `scheduler/runtime/memscope-red.log` |
| GREEN：修复后，另补远端 worker scope／OOM 回归 | **236项全部通过**，239.298秒，退出0 | `scheduler/runtime/memscope-green.log` |
| 收尾：资源策略测试改用内存中的远端 manifest 副本，避免测试生成持久缓存 | **7项通过**，0.020秒，退出0；无生产代码变化 | `scheduler/runtime/memscope-final-unit.log` |

收尾命令与全套相同，仅增加 `-p test_memguard.py`。没有重复全套测试或运行其他测试体系。

新增6项回归覆盖本地命令与远端 worker 的同一 scope 路径（远端协议通过本机 worker 替身执行，无 SSH）、命令插入位置、环境与退出证据、none 原行为、job/clause/default 覆盖及正上限热更、拒绝非标准启动包装、scope 启动失败不执行 payload，以及 scope OOM 后同一队列下一项正常完成、预约归零且节点 online。原有真实执行错误、未确认退出全停及 LOST 重排测试继续通过。

`git diff --check` 通过。仅审查本次差异：scope 不包含监督器，远端部署保持标准 launcher，OOM 标记不绕过证据和真实错误检查，无无保护回退，配置模式仅对新 attempt 冻结，未改变 UNKNOWN／真实错误停止规则。测试产生的独立工作树临时缓存已清理；结束时检查该工作树内无残留测试进程。

## 对 daemon 的影响

仅独立工作树改动，不影响主工作区代码或任何已有运行快照。`scheduler/native/snapshot.py:9` 的 freeze_code 为每轮复制代码，配置热更不热替换 Python 实现；需由 Claude 合入主工作区后，在负责人安排的停止／重新启动中创建新 run 才会生效。本轮没有启动、停止或重启 daemon。只读 status 在调查时返回 daemon 未运行（旧 PID 2379024），最近错误为 run_remote 130；这只代表该次查询现场，不能外推之后仍未运行。
