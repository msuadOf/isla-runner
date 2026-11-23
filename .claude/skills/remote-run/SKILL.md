---
name: remote-run
description: 用 scheduler 的 Python 与 SSH 入口把 isarch clause 分发到本机、preston、4090，只收退出状态、超时、错误和统计快照，保留节点产物。需要多机求解、看进度、取消或清理缓存时使用。
---

# 三节点 isarch 实测

从仓库根执行。先读 scheduler/README.md 和本轮实测目录 status.md／rounds.md，核对二进制、IR、配置及已确认清单。旧轮次 PASS 不自动覆盖新 IR。

## 派发命令与批次

先用 uptime／top 观察各节点他人负载，更新 scheduler/nodes.conf 的 external_cores。不要调整他人进程。T32 为正常需求，单任务诊断允许 T64；QoS 按动态半数门槛预约，静态扣除后允许有限超售。同一节点不能同时给多个 controller 使用。

二进制、IR、配置使用绝对路径；输出使用 cwd 内相对路径。cwd 必须存在且在 workspace 内。以下在仓库根展开 $PWD：

```bash
mkdir -p .worktree/integration-run-20261110/remote-validation/manual
python3 scheduler/scripts/run_remote.py \
  --cwd "$PWD/.worktree/integration-run-20261110/remote-validation/manual" \
  --cache-root "$PWD/.worktree/integration-run-20261110" \
  --timeout 650s --threads 32 -- \
  "$PWD/.worktree/integration-run-20261110/isarch-current" \
  -A "$PWD/.worktree/pathmerge-ir-20261110-round2/rv64d.ir" \
  -C "$PWD/.worktree/integration-run-20261110/configs/riscv64_difftest.toml" \
  --verbose -D s -T 32 --path-merging --timeout 120m \
  --tastic default --path-cache-write cache/C_ADD --path-cache-format both \
  solve-state --clause=C_ADD
```

可加 `--node preston`、`--node public-4090server` 或 `--node public-Super-Server` 分别验收；省略则自动选节点。`--run-dir <新目录>` 固定主控记录位置，已有目录拒绝覆盖。路径缓存写出目录必须不存在。

批量用 `--batch batch.json`，不再传单条命令。JSON 顶层为数组，每项为：

```json
{"id":"C_ADD","cwd":"/实际工作区/本轮/C_ADD","argv":["/实际工作区/isarch","-A","/实际工作区/模型.ir","-C","/实际工作区/配置.toml","-T","32","--path-merging","--timeout","120m","--tastic","default","--path-cache-write","cache/C_ADD","--path-cache-format","both","solve-state","--clause=C_ADD"]}
```

从当前队列生成数组，每个 clause 独立 cwd，只放尚未确认的条目。默认 queue-depth=16 保留排队请求，实际并发由 QoS 决定，结束后自动补位。文件版本未变不重传；远端缓存二进制、IR、TOML和 ELF 运行库。local 原地执行。

## 只拿运行结果

默认不 fetch。stdout 每结束一项输出一行结果，主控目录 results.jsonl 保留 return_code、timed_out、outcome、summary、cases、snapshots、errors、execution_confirmed 和节点路径。snapshots 保存最后一条 MERGE_STATS_SNAPSHOT／FORK_STATS_SNAPSHOT／ARM_UNSUPPORTED_SNAPSHOT；短任务未产生快照时允许为空，不编造零值。

finished 要求退出 0、summary 完整且无错误、超时或未完成路径；not-applicable 必须有编码域等模型证据。取消不算 2h 超时；UNKNOWN 不自动重跑，先核对节点退出证据。摘要不证明旧样本仍有效，IR／相关代码变化后按任务要求做 --check-samples。

生成 JSON、样本和路径缓存留在节点；不创建本地占位产物。主控 jobs/<job-id>/stream.log 是持续尾部，progress.json 有最新快照，tail.log 是最终尾部。local 完整日志在 clients/<id>/console.log。不要调用 fetch，除非用户另行要求。

## 进度、取消与保护

入口打印主控目录。查看 status.json（队列与预约）、progress.json（快照、RSS、日志时间）、storage.json（空间／缓存）、problem.json（全停原因）及 results.jsonl。人工至少每 5 分钟检查合并率、拒绝原因、fork 趋势和 RSS；拒绝多或进度慢本身只记录，继续到外限。

Ctrl-C／向入口 PID 发 TERM，或 `touch <主控目录>/stop`，会取消本轮全部已提交与等待任务。确认 ended.json、节点退出证据、预约归零后再改代码或续跑。不要全局 pkill。入口不自动续跑，外层驱动按最新结果过滤确认项，未完成项使用新目录。

自动全停：任一节点可用空间低于 80GiB，三节点缓存／输出合计超过 150GiB，单任务 RSS 超过 32GiB，日志 30 分钟不更新，错误／Poison／SpeculativeRejectReason::UnknownExtern／未完成路径。资源查询失败仅暂停该节点新派发并退避，详见下节。用 --cache-root 把旧本地实测缓存加入总量，避免漏计。

## 清理节点

本轮结束后，只读检查或删除确认完成且不再需要的任务：

```bash
python3 scheduler/scripts/manage_data.py --node preston list
python3 scheduler/scripts/manage_data.py --node preston --job-id <32位job-id> summary
python3 scheduler/scripts/manage_data.py --node preston --job-id <32位job-id> delete
python3 scheduler/scripts/manage_data.py --node preston prune-cache
```

4090 使用 --node public-4090server。delete 只清理该任务日志与产物；prune-cache 仅删无剩余 attempt 引用的输入对象，有活动主控或未确认 attempt 时拒绝。完全清理先逐项删除已确认旧 job，再 prune。local 就地产物按 cwd 单独清理，管理命令不会删除原工作目录。

## 故障处理

- Tool not found：只在真正使用汇编／链接功能时解析所需工具；solve-state 不依赖它们。若启动求解就报缺工具，核对是否仍在用旧二进制，不向节点复制工具链。
- glibc／libz3：检查 remote_manifest／effective_argv 的 _runtime loader 和 --library-path。本方案缓存同套 loader／运行库，远端系统版本可不同；隐藏 dlopen 依赖须另外诊断。
- 缓存目录 already exists：目录由 isarch 新建，重跑换新 cwd／attempt；不覆盖旧证据，不由调度器预建缓存目录。
- owner 锁冲突：先查旧主控，不删锁文件绕过。UNKNOWN 核对 supervisor PID、启动身份及完成证据后再处理记录。
- SSH 中断：EOF／租约会触发 worker 清理，但必须核对 result.json；SSH 退出本身不证明 isarch 已结束。


- du资源扫描失败：原子更新的临时文件可能在扫描中消失，入口仅对明确ENOENT最多完整重扫3次，不采用部分计数。仍失败时看storage.json的checks.last_error及resource-warnings.json；该节点暂停新派发并退避，已有任务继续，完整报告确认空间触线才全停，不关闭空间／缓存门槛。

## 接续本项目队列

现行驱动为 `.worktree/integration-run-20261110/remote_driver.py`，它读取最新results并跳过当前IR已确认项，调用本入口自动补位，统一写rounds／final-status。historically_confirmed只记旧IR历史；current_ir_confirmed记本IR实证，不能混算。

标量见证数变化先用旧样本做成员检查。`prepare_scalar_regression.py`可为已核实的minm/maxm按相同IR参数类型复用typed形状，`--samples-map`接入驱动；`semantic_probe_remote.py --scalar-rv64`复用格式转换及节点检查，所有旧行为完整接纳且后态一致才修订期望数。类型非法旧见证另记Sail类型与参数位置依据，保留旧计数；不因文件或二进制哈希变化作废结果。


## 默认策略与外部墙钟

先核对二进制来源。原生默认实现使用 `Z3_mk_solver`，与旧 `default` tactic 包装器不同；不要只看参数同名就认为实现相同。用官方Z3先做默认策略对照，有效时保留官方库，不能跳过用户给定的候选采用条件。

本项目驱动支持 `--tastic default` 统一本轮策略，不设置单次 `--smt-timeout`；`--wall-timeout-seconds <秒>` 仅传给调度器外层 timeout，不是 execution limit。取值先用 `derive_wall_timeout.py --node <参考节点> --ir <当前IR>`，只统计该节点T32、当前IR、完整且已确认的实际执行时间，按最长者×1.5向上取整、上限7200秒。报告保留每个数据来源；没有合格记录就停止计算，不能把取消时长、排队、传输或另加旧样本检查的验证工作量混入。

依赖诊断看 loader `--list` 与活动进程 `/proc/<pid>/maps`，确认映射的是指定缓存Z3而非系统库，同时核对IR和配置。`isarch --version` 输出可能在stderr，必须合并两个流读取；采样期间正常退出不属于缺依赖。FWVVTYPE三节点专用审计入口为实测目录 `audit_comparison_dependencies.py`，运行映射由 `default-fwvvtype-nodes.json` 提供。

本项目当前二进制／外限以专题status及实测wall-timeout.json为准；驱动续跑显式传 `--tastic default --wall-timeout-seconds <wall-timeout.json中的当前值>`，第68轮按新增已确认完整耗时校准为650秒。旧样本自己在旧二进制也不通过时，先核对完整初态和模型合法非确定性，不直接放宽检查。CSR的实际处理与证据见 `agents/pathmerge_remote_20261110/csr-old-samples.md`；严格成员和完整结果关系证明分别保留。


## 第69轮起的停止与待修规则

高比例SpeculativeRejectReason::IncompatibleState／SpeculativeRejectReason::HasBackEdge／SpeculativeRejectReason::RetryOperand不再全停，只保存快照。项目驱动显式向通用入口传`--continue-on-timeout`：只有确认纯外部墙钟timeout/124才继续，timeout项写known-slow.json（category=待修项、status=超时待修、deferred=true），保留三类最后快照、拒绝原因、源位置和退出证据，不计确认。原15已知慢项在同文件；observations的RMVVTYPE只是旧拒绝记录，本轮仍派发。groups按根因列出待修项，队列结束后据此汇总；无证据时注明尚无根因证据。

批次exit0表示调度完成，各clause仍须看结果；不得把超时计为finished。重启用实测restart_official_bulk.py，驱动自动跳过确认项与known-slow中deferred项；先修复、语义验证并明确解除该项deferred后才重跑。错误／panic／未完成路径／SpeculativeRejectReason::UnknownExtern／Poison和资源异常仍全停，global problem优先于143取消。循环区域和Z3候选另有独立副本，本会话不改或部署。


## 第70轮起资源查询失败的处理

资源查询改为每节点独立轮询；首次完整报告前不派新任务。查询异常或单次60秒超时时，仅暂停该节点的新预约，不取消运行任务、不释放其预约、不把节点改成执行身份未知；5／10／20／40／60秒退避，后续封顶60秒，连续5次失败写resource-warnings.json告警，仍不全停。完整报告恢复后清零失败并恢复该节点资源准入，但不会解除执行身份未知等其他隔离。storage.json的checks标记paused／last_error／next_check／last_success，旧资源数值仅作诊断，不能据其向暂停节点派单。其他节点继续。查看storage.json的checks与resource-warnings.json；告警不是problem，不应据此人工取消全批。最后阶段显示“SSH／Python启动或读取请求”说明尚未收到worker进度；“du完整缓存扫描”说明已通过启动和free读取。单次查询60秒、du总扫描45秒有界；timings给出free／du耗时，不使用部分扫描。

实际磁盘不足、总缓存超限、RSS异常、日志30分钟停写和执行错误仍全停。满载SSH慢不再导致全队取消。外限由wall-timeout.json实时校准，第70轮为909秒；原650秒仅适用此前已确认数据。


## 第71轮起的日志停写判据与盘点

日志文件在排队阶段可能已创建。不要用提交时间或mtime判断运行／停写时长：progress.running_seconds是Popen后的时长，log_idle_seconds是实际观察到输出后无新字节的时长，首条输出前为null。仅已启动且曾有输出后1800秒无增长触发停写；从未输出的任务仍受外部墙钟、RSS、空间保护。monitor_once.py显示实际elapsed，并用submitted_age另列排队总龄。第70轮VAESKF2_VI误报证据见round70-log-stall-timeline.json。

盘点应互斥分列：超时待修、原已知慢、曾启动取消待续、当前IR无实际启动记录。等待取消不算已跑，原已知慢中的历史超时不重复计数。第71轮恢复前为8／15／5／91，共119未确认；恢复5＋91共96普通项。新主控采用本机→4090→preston，外限按最新derive为910秒。
