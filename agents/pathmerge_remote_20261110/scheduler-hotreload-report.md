# scheduler 热重载与动态核数交付（2026-11-12）

**已在独立副本完成配置／队列热重载、节点 drain、运行期 RSS 更新和动态 CPU 准入。** 在途任务保留原执行，不因改节点排序、增删队列而重启。支持暂停／恢复派发；真正执行错误、RSS／内存／OOM／磁盘保护继续按原规则停止。

**不支持在途 driver/controller 接管。** 本轮代码被冻结，后续 proxy 使用同一快照；代码在批间切换。已有进程的线程、IR、二进制、argv 和墙钟外限不能热改。补丁相对交付时根仓当前 scheduler 生成，`git apply --check` 已通过；没有应用补丁，没有修改根 scheduler、第83轮目录或其进程。

## 能改什么、如何使用

- nodes.conf：priority、weight、external_cores、reserved_cores、enable_gpus；新增节点先预检和采样，删除节点 drain，保留在途预约至确认结束后释放 owner。
- 资源：默认、按 clause、稳定队列 id 或内部 job_id 的 RSS／可用内存／停写／OOM 配置；主控接受后通过本地文件或远端续租传给 worker，通常下一个5秒资源检查周期生效。接受与 worker 已观察分开审计。
- 队列：原 batch 数组和 `{clauses:[...]}` 均可用；追加、删除未派发项、优先级及显式 cancel。完成 id 不再提交，在途项被移出队列仍继续运行，改在途 argv 会记录忽略提示。
- 外限：run/wall-timeout.json 的 wall_timeout_seconds／可选 cap_seconds；在发起监督器启动请求时冻结，已运行任务不改。重试／退避在后续操作采用新值；新失联取证窗口和新 attempt 采用新宽限，现有 worker 的启动租约保持原值。

```bash
python3 scheduler/scripts/run_remote.py --batch batch.json --run-dir RUN --watch-queue
python3 scheduler/scripts/reload.py --run RUN pause
python3 scheduler/scripts/reload.py --run RUN resume
python3 scheduler/scripts/reload.py --run RUN reload
python3 scheduler/scripts/reload.py --run RUN --job VVMTYPE cancel
```

默认监视 RUN/queue.json、resource-limits.json、wall-timeout.json、control.json 和启动时的 --config；--queue-file 可指定外部队列。原子写入用 `scheduler.native.common.atomic_json`，或临时文件后 rename。坏修订保留旧值并写拒绝事件。多文件更新不是跨文件事务；可先 pause，再按配置、队列顺序更新并确认 applied 后 resume。

例如 resource-limits.json：

```json
{"updated_by":"operator","default":{"rss_limit_bytes":34359738368},"clauses":{"VVMTYPE":{"rss_limit_bytes":103079215104}}}
```

`--watch-queue` 空队列继续等待；写 `{"clauses":[],"closed":true}` 后在途任务自然结束退出。默认有限批次仍在完成后退出。磁盘／缓存全局门槛保持原值。enable_gpus 仅保留 native 元数据接口，不新增 GPU 任务调度。

地址、SSH用户、work_dir、local、cpus、backend、resilience.enabled 等本轮固定；冷字段变更拒绝整个配置修订。`handover` 明确拒绝并返回2，不发信号、不创建 stop。现有 proxy 绑定 controller PID，owner 与结果提交缺少交接事务，不能把失联取证机制当成可靠的进程接管。

原 remote_driver／第83轮专用 driver 仍有自己的白名单、排序、结果校验和独立本机入口，本次不修改它们。新批次应让通用入口持有队列，或由外层传 --queue-file 并接纳新结果；旧的在途第83轮不会追溯获得热重载。

## 动态核数与迁移

每节点约5秒读 /proc/stat，至少30秒差分、最多45秒窗口平滑；按 PID＋启动身份汇总本轮 worker、监督器及后代的 CPU 用量，避免重复扣除自己的任务。

```text
他人占用 = max(0, 同窗口总占用 − 本轮进程树占用)
准入余量 = max(0, cpus − 他人占用 − reserved_cores
                  − max(本轮预约核数, 本轮实测占用))
```

保持原半数线程接单门槛、预约完整 cores。1核迟滞减少抖动；动态占用增加只限制新派发，不取消在途任务。数据不足、计数器重置、查询失败或非有限值走保守回退，写基础设施事件。

reserved_cores 表示想保留的静态余量。旧 external_cores 若保留，成为动态他人占用的下限／回退，启动和重载提示语义变化。副本将旧数值56／12／10迁为显式预留，保留4090优先；这些值不再表示当前他人负载，真实他人用量另扣，应按希望保留的余量热调。不要把同一个预留值同时留在两个字段里。临时实验禁放本机属于上层派发策略，本次未实现。

## 测试及致命问题 review

开发位置 `.worktree/scheduler-hotreload-20261112/`；复制时根 HEAD 为 b2ffd540d41d904c82e5debd21424cfd8b1affdd，并保留完整 dirty scheduler。原先148项断言和超时门槛未修改。

| 验证 | 结果与证据（开发副本内） |
| --- | --- |
| 未修改的隔离复制基线 | 148/148，152.083秒；baseline-isolated.log |
| 热重载／动态CPU候选全套，收尾修补及并行合流前 | 178/178，230.603秒；final-validation-2.log |
| 最后一次核心单测：坏配置、热字段、drain、队列取消、CPU升降／回退／迟滞／有限非负余量 | 26/26，25.084秒；core-final.log |
| 保留并行通用命令接口后的定向输入校验及本地短命令兼容 | 2/2，18.633秒；command-compatibility.log |
| 最终源码 py_compile、补丁根仓 --check | 通过；未 apply |

按用户收尾要求，不再全量重跑。178项是修补／合流前的全量证据，不冒充最终合流版的全量 PASS。实际短进程测试已覆盖坏配置后原 attempt 不变、运行中节点 drain／新节点准入、队列等待项取消／追加、外限冻结、本地及独立临时远端 worker 的运行期 RSS 更新；未做生产节点压测、未启动真实 isarch 大任务。

只 review 本次增量的致命问题：配置发布与 reserve 共锁；drain 不提前释放未确认任务；稳定 id 不自动重派；真实错误检查先于队列取消特例；CPU 扣除本轮进程树且余量非负。收尾补充了非有限 CPU 采样／差分结果拒绝，避免错误容量参与派发。并行合流保留 command_task 的识别、执行、结果标记与分类。当前未发现未关闭的致命问题；没有继续展开小问题或新增重型测试。

早期失败日志保留：旧本地夹具没有 state 已兼容；故障注入原先假设等优先级 proxy 按创建顺序到达，改为确认 A 已运行后再追加等待项。新测试启动等待预算与现有 CLI 的35秒预算对齐；旧模拟SSH 35秒门槛未放宽，原命令复测24.102秒通过。策略组合在首个 job 前也验证，避免空队列时接受非法资源覆盖；等号形式的 path-cache-write 模板已覆盖。

## 已知小问题／限制（本次不展开修）

- 回退采用静态下限与最近较高估计的较大值；比直接降回静态更保守，可能暂时少派任务。
- 跨窗口退出的进程尾部CPU计数无法完全取得，可能高估他人占用；全机视图不提供独立 affinity／cgroup 隔离。
- 文件按调度周期读内容，大队列或慢盘可能增加轮询延迟；节点 drain 后立即以同名重加可能等待下一次预检。
- 动态准入结合旧半数门槛仍允许有限超售；并非线程硬限额。
- 资源热更新面向 direct 任务；非 direct Make recipe 保留原监控方式。没有在途接管测试，因为该功能明确未实施；验证的是拒绝 handover 不杀任务，以及队列重载不重计结果。

## 合并、并行改动及文件清单

补丁：`.worktree/scheduler-hotreload-20261112/scheduler-hotreload.patch`。相对生成时根仓当前未提交内容，27个文件（具体行数以 git apply --stat 为准）。`changed-files.json`、`merge-audit.json` 与 root-reference/ 保存触及文件和生成基准。

根仓复制后新增了通用命令／emu接口，重叠5个文件：controller.py、local.py、proxy.py、worker.py、run_remote.py。已在副本三方合流，保留其功能并接入冻结代码和队列元数据。根仓仍在修改的 native/commands.py、tests/test_command_tasks.py 保持与根仓相同，不列入补丁，不删除其新增断言。提交时须保留这些并行依赖，不能用旧整目录覆盖。

补丁触及的完整清单（均以 scheduler/ 为前缀）：

```text
NATIVE_STATUS.md
README.md
RESULTS.md
REVIEW.md
native/common.py
native/controller.py
native/cpu.py
native/hotreload.py
native/live.py
native/local.py
native/proxy.py
native/qos.py
native/queue.py
native/resilience.py
native/snapshot.py
native/transport.py
native/worker.py
nodes.conf
scripts/make_solve.py
scripts/reload.py
scripts/run_remote.py
tests/test_code_snapshot.py
tests/test_cpu_admission.py
tests/test_hotqueue.py
tests/test_hotreload.py
tests/test_live_process.py
tests/test_live_remote.py
```

Claude 合并前先重新核对并行改动，再执行：

```bash
git apply --check .worktree/scheduler-hotreload-20261112/scheduler-hotreload.patch
git apply .worktree/scheduler-hotreload-20261112/scheduler-hotreload.patch
```

若 check 失败，不整树覆盖；对照 root-reference/、before-root-merge/ 和 merge-audit.json 三方合并，尤其保留通用命令接口。交付时 check 已通过，仅表示当时文本可应用；后续并行变动仍须重新 check。本会话未 apply、未提交，也未触碰根 scheduler 或第83轮工作区。

收尾复查时并行会话继续格式化 controller.py／run_remote.py，并新增“command_task 与 argv 不可同时给出”验证，曾使一次 --check 失败；已按最新内容保留该验证并重新生成补丁，最后一次 --check 通过。后续仍请按上述方式重新 check，勿整目录覆盖。

2026-11-12 合入后快速错误回归修复：热重载合流遗漏了通用命令退出后的最终日志扫描，已在根仓 native/local.py 和 native/worker.py 汇总前各恢复一行 summary.update()，未改测试、通用命令派发或其他逻辑；指定回归修前复现，修后完整 `python3 -m pytest -q scheduler/tests` 为183 passed、3 failed、133 subtests passed（398.08秒），其中 test_command_tasks.py 的5项全部通过；其余失败为批次接续和模拟SSH两项35秒超时、proxy死亡测试未在10秒内观察到监督器启动，不宣称全量通过，未扩大修复。日志：scheduler/runtime/hotreload-fast-error-pytest.log。
