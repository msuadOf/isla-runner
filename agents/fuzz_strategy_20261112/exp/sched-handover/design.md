# scheduler 在途任务换 controller：可行性与最小方案

可行，但现有代码还不能直接接管。远端任务已经能脱离 SSH 存活，新 controller 有条件继续查询原 attempt；本机任务则会在旧 controller 消失后主动清理。两边还共同缺少“旧 controller 停写、新 controller 接手、结果只登记一次”的交接步骤。

**推荐先做阶段 1：补齐交接记录和检查能力，保持现有执行行为。** 随后先支持“driver 不换、只换 controller”的远端交接，再支持本机任务。直接重启整个共享 daemon 风险最高，应放最后。当前已经运行的共享 daemon 没有这些能力，不能靠替换磁盘上的 Python 给它补上；首次部署仍需等旧轮正常收尾。

本文件是源码设计结论，未做动态验证，没有运行 PASS。2026-11-16 核对主工作区及 `.worktree/sched-handover-20261116`：均为父仓库 `ac22d46053b3cff07572c3f3e6422a816755d804`，后者分支为 `feat/sched-handover-20261116`，工作树干净；本次所读 scheduler 文件相对 HEAD 无改动，两处版本一致。行号均引用仓库根目录下的文件。本轮只新增本文件，不修改源码、状态表或工作树，不启动 scheduler、后台进程或测试，不访问 `scheduler/runtime/` 中的运行数据。

## 1. 当前启动、停止会发生什么

这里有三层进程，换 controller 不等于重启 daemon：

```text
sched_ctl 的服务包装进程
  └─ run_remote（driver，持有队列状态和 proxy 子进程）
       ├─ controller（资源预约、owner、任务状态、远端续租）
       └─ 每项任务的 proxy
            └─ 本机监督器及业务进程（远端任务由独立 worker 启动）
```

| 路径 | 当前行为与依据 | 对交接的影响 |
| --- | --- | --- |
| daemon 启动 | `scheduler/scripts/sched_ctl.py:253–287` 先检查旧进程并调用 `prepare_home`；`:137–163` 会拒绝可能活动的 controller，归档旧 run，并移除已返回结果的队列项 | 普通 start 是新轮次入口，不能拿来恢复同一个 run |
| driver 启动 | `scheduler/scripts/run_remote.py:160–181` 要求 run 目录不存在，并冻结代码、写 invocation；`:193–200` 从快照启动 controller；`:243–249` 启动并持有 proxy | 新开一个 driver 不能直接指向旧 run；proxy 的 `Popen` 和队列 active/done 也不能凭空恢复 |
| controller 退出 | `scheduler/scripts/run_remote.py:218–224` 将退出当成停止；`:282–286` TERM 活动 proxy；`:300–316` 收尾写 stop、终止 proxy、写 ended | 只让 controller 退出，driver 就会取消任务，包括远端任务的 proxy |
| controller 正常清理 | `scheduler/native/controller.py:833–864` 设置 stopping、写 stop、等任务、关闭本机 owner 管道、释放远端 owner | TERM 或直接走 `close()` 都不是“留任务交接” |
| daemon 停止/重启 | `scheduler/scripts/sched_ctl.py:290–325` 默认关闭队列并等待收尾；`--now` 写 stop；尚未退出时 restart 拒绝另起 | 默认停止可等待现有任务做完，但不能保留正在执行的任务换进程 |
| 服务包装 | `scheduler/scripts/sched_ctl.py:197–229` 绑定一个 driver 子进程，收到停止信号就写 stop；`:272–274` 的 systemd 服务为 `KillMode=mixed` | 替换整个服务还涉及 driver 监管与服务内所有进程的生命周期，不能直接用 systemctl restart 做交接 |

README 对代码冻结和当前拒绝交接的说明见 `scheduler/README.md:172`；当前租约、断线恢复说明见 `:59–69`；本地清理与不支持崩溃续跑见 `:268–270`。后文设计不改变这些现行保证。

## 2. 远端：180 秒内能否接管原 attempt

**协议基础够用，但当前启动流程做不到。** 默认启用 resilience，任务从最后一次成功续租起允许失联 180 秒；不是从准备换代码时重新送一个完整的 180 秒。

### 已具备的部分

- `scheduler/native/worker.py:483–511` 的 `launch` 为原 job/attempt 建立目录和控制文件，再 fork 分离执行；`:413–427` 建立独立 session、忽略 SIGHUP、重定向标准流。因此 SSH 断开本身不会结束这个任务。
- `scheduler/native/transport.py:243–245` 的 `observe` 用节点配置、job_id、attempt_id 就能请求原 attempt；`scheduler/native/worker.py:528–563` 更新控制文件并返回进度、worker 身份或最终结果。**当前 observe 没有校验 controller session，也不是只读查询。** 接管程序不能把它当成无副作用的探测。
- worker 在 `scheduler/native/worker.py:653–685` 读取续租并检查超时，超时后交给原监督器 TERM 清理；`:753–754` 将这类结果标为 `infrastructure_lost`。一旦清理已经触发，之后补续租不会撤销清理。
- 同一 controller 内的断线恢复已查询原 attempt，见 `scheduler/native/controller.py:172–228`；这证明可以复用查询机制，不代表跨进程恢复已实现。

要保持求解进程不断，必须在 worker 认定租约超时**之前**完成成功续租，并保证没有旧 controller/driver/proxy 发出取消。若任务已自然结束，则可以继续收原结果，毋须重新执行。

### 任务租约与 owner 租约分开处理

| 项目 | 默认时间及续期方式 | 交接要求 |
| --- | --- | --- |
| attempt | 180 秒；`controller.py:646–653` 将启动时的 grace 写入请求，observe 更新控制文件 | 优先续所有活跃 attempt；保留各 attempt 启动时的预算，不按新配置擅自放宽 |
| 远端节点 owner | 默认 240 秒；`controller.py:434–435` 使用 grace + 60，预检续 owner | 复用原 session 续期；不能生成新 session 后抢节点 |

默认 grace 的来源是 `scheduler/native/resilience.py:4–5`。owner 的锁与 session 检查在 `scheduler/native/worker.py:438–480`：锁已占用时只有相同 session 可以续；锁空闲时若仍有未确认 attempt，也拒绝新占用。`observe` 并不续 owner，`resilient-owner` 也不续 attempt。

因此“仍在 180 秒内”只是必要时间条件之一。还需确认 owner 没过期、任务没被取消、worker 没开始清理，以及剩余时间足够覆盖新 controller 的启动和 RPC。若旧轮已改过 grace，就不能套用默认 180/240 秒。

### 缺少哪些记录和步骤

| 必需内容 | 当前记录情况 | 最小补充 |
| --- | --- | --- |
| run 身份、远端 owner session | `controller.py:49` 每次随机生成 session，没有持久化恢复入口 | 保存稳定 run/session、主机 boot 身份、交接协议版本；同一 run 的新 controller 复用 session |
| 队列项 → job → 当前 attempt → node | requests、jobs、attempts 已有记录，见 `controller.py:77–98`；但 `:64` 初始化空 jobs，`:719–734` 会为旧 request 再分配 attempt | 先加载当前 job 和全部历史 attempt，再接纳新请求；不能重新 ingest 在途 request |
| 已预约核数、任务数、节点隔离状态 | `scheduler/native/qos.py:7–12` 预约只在内存；LOST 历史在 DB，`controller.py:150–169` 的 retired 在内存 | 恢复预约、LOST 待清理列表、UNKNOWN 隔离、drain 状态后才开放派发，防止重复计算容量 |
| 活跃 attempt 的原 manifest、冻结参数和资源策略 | job record 有 manifest/remote_manifest；控制策略见 `scheduler/native/live.py:22–40,73–87` | 保存并核对最终启动参数、原租约、policy_frozen、资源策略版本；新配置只按现有热更规则应用 |
| 续租时间与查询进度 | 远端 control 有单调时钟时间；transport 的日志 offset/sent 在内存，见 `transport.py:248–263` | 保存本机成功续租时间及剩余预算估计、日志 offset/额度；远端单调时钟不能直接与本机相减 |
| 旧、新 controller 的写权限 | 当前只有进程内 RLock，见 `controller.py:61,86–98` | 增加 run 级跨进程独占锁和交接代次；新旧 controller 不得同时改状态、续租、取消或释放 owner |
| 完成登记 | `controller.py:335–351` 先提交 DB，再写若干 JSON；driver 在 `run_remote.py:257–270` 另行标 done、追加结果 | 用稳定身份唯一登记最终结果，并允许启动时补写 JSON/导出；不能把几个 atomic rename 当成交接事务 |

恢复时走专门的“observe 已有 attempt”路径，不调用会先 `launch` 的 `execute_resilient`（`transport.py:248–249`），也不调用重新 stage/分配 attempt 的普通 `perform`。STARTING 请求已发出但确认丢失时，先核对原 attempt，不能凭本机没有 RUNNING 就重派。第一版可在交接前等这些过渡状态确定下来；等不下来就拒绝交接，保留旧 controller 运行。

## 3. 本机：绑定点与最小改法

本机 proxy 已经由 driver 以 `start_new_session=True` 启动（`run_remote.py:243–247`），监督器也独立建立 session（`local.py:29–30`）。缺的不是再加一次后台启动，而是改变失联判定、owner 生命周期和恢复监视方式。

| 绑定点 | 文件:行 | 要改的最小行为 |
| --- | --- | --- |
| proxy 只认首次 controller 的 PID/start | `scheduler/native/proxy.py:53–57` | 改为识别稳定 run 身份和受独占锁保护的 controller 代次，接纳明确的交接窗口与新代次确认；不能只改 ready.json 的 PID |
| 失联时拒绝启动/终止监督器 | `scheduler/native/proxy.py:59–63`；`scheduler/native/local.py:23–26,72–83` | 计划交接窗口内继续监督、采样、保留结果；显式取消、stop、资源保护仍立即有效。无人接管超过有限宽限后仍清理 |
| 远端任务的 proxy 也认旧 PID | `scheduler/native/proxy.py:93–95` | 阶段 2 就要支持交接等待，否则即使远端 worker 活着，proxy 仍退出 125，driver 会判失败 |
| driver 会在 controller 退出时杀 proxy | `scheduler/scripts/run_remote.py:218–224,282–286,300–316` | 显式 handover 状态走专门替换分支，保留现有 proxy 的 Popen、日志 FD、队列 active/done；正常退出/取消仍走现有收尾 |
| controller 用 proxy 启动身份判断是否还受监督 | `scheduler/native/controller.py:573–595` | 新 controller 认领原 proxy PID/start、原监督器 PID/start，恢复“等结果”的监视线程；不能再写 local.json 触发启动 |
| proxy 死亡后的 recover 是取消清理 | `scheduler/native/local.py:118–181` | 保留其语义。不能拿 recover 当无损接管；第一版本机交接要求原 proxy 健在 |
| 本机 owner 是 controller 持有的 worker 管道 | `scheduler/native/controller.py:413–419,462–477,844–854`；`scheduler/native/worker.py:385–409` | 让本轮稳定存活的 driver 持有本机 owner 进程及管道，controller 仅使用其授权状态。交接期间不断管、不释放 flock |
| 全局停止和轮次结束标记 | `scheduler/native/controller.py:838`；`scheduler/scripts/run_remote.py:301,315`；`scheduler/native/proxy.py:56` | handover 不能写 stop/ended。它们继续表示真正结束或取消，不能靠删标记“恢复”旧任务 |

**本机最小落地范围：保留 driver 和原 proxy，移动本机 owner 的持有者，给 proxy 加有期限的交接等待，给 controller 加只认领、不启动的恢复路径。** 无需第一版增加一套本机后台 worker，也无需搬输入、日志或重新执行业务命令。

本机 owner 锁位于配置的 `<work_dir>/native/owner.lock`。当前本机即使开启 resilience 也走 legacy owner 管道，不是远端 session 租约（`controller.py:413–419`）。让旧 controller 关闭管道、再由新 controller 重抢，会留下可被其他轮次占用的间隙；不能这样交接。driver 持锁方案只保证换 controller，不能保证 driver 崩溃后仍持锁。

## 4. 分阶段实施与推荐边界

以下阶段分别提交、分别可合并；每阶段未覆盖的交接请求明确拒绝，维持现行停止语义。首次部署都采用批间切换，不注入当前正在运行的共享 daemon。

| 阶段 | 独立交付内容 | 是否实际交接共享 daemon 的在途任务 | 风险与合并条件 |
| --- | --- | --- | --- |
| **1，推荐先做** | 增加版本化 run/session 记录、跨进程 controller 独占锁、交接前检查及一致性检查；整理最终结果唯一登记与可重做导出。仅新增能力，不启用交接 | **否**。不退出 controller，不认领任务；已运行旧 daemon 不受影响 | 低。验证普通启动/停止和重复登记行为；恢复检查不能调用会续租的 observe 来冒充只读 |
| **2，远端计划交接** | 稳定 driver 加替换 controller 分支；proxy 识别交接窗口；新 controller 恢复 job/attempt、预约、隔离和策略，复用原远端 session，只续租/观察原 worker。建立新代码快照代次 | **是，第一阶段真正碰在途任务**，但只限预先部署支持版本的新轮次，且在途/待确认执行均为远端 resilience 路径 | 中。存在本机任务、legacy 远端、UNKNOWN 或无法确定的启动状态就拒绝；不支持旧 daemon 原地升级 |
| **3，本机计划交接** | 本机 owner 由 driver 持有；proxy 的本地监督循环容忍有期限交接；新 controller 恢复原 proxy/监督器的观察与结果收取 | **是，增加本机及混合任务** | 较高。必须证明 owner 锁不断、监督器 PID/start 不变、没有重复启动；proxy 已死或身份不明时拒绝无损交接 |
| **4，整个 daemon/driver 替换及崩溃恢复** | 持久化 driver 队列及 proxy 客户端身份，摆脱仅依赖 Popen.wait；使用稳定生命周期监管持有本机 owner/执行进程，补服务边界、故障后的独占恢复和结果补账 | **是，扩大到外层进程也退出的场景** | 最高，另立实现任务。尤其处理 systemd cgroup、包装进程退出、旧 controller 暂停后复活、恢复失败后的清理；不能沿用阶段 2 的承诺 |

阶段 2/3 换的是调度 controller 代码。在途 proxy、监督器、远端 detached worker 继续运行原代码，业务 argv/输入保持原值；新旧协议必须兼容。不承诺把正在运行的全部 Python 进程一起升级。driver 自身的队列解析或调度入口代码要升级，需批间切换或阶段 4；例如功能若位于 run_remote 的入队准备环节，仅换 controller 不足以让它生效。

### 阶段 2/3 共用的最小交接顺序

1. **预备，不动旧任务。** driver 验证新代码/协议及状态版本，把新快照放独立代次目录；不覆盖 `run/code/scheduler`。当前快照写入方式见 `scheduler/native/snapshot.py:9–22`，没有多代次保护。目标代码先在无执行权限的模式完成加载检查。旧 controller 继续续租。
2. **暂停新提交和派发。** driver 保留 active/proxy，暂停产生新请求；controller 暂停预约，等待正在 stage/launch 的操作确定结果。等待期间照常续租、处理真正的取消和资源故障；不兼容状态直接拒绝。先不承担任意瞬间接管所有状态。
3. **准备交接。** 旧 controller 保存完整恢复记录，立即更新 attempt 和 owner 租约，确认有足够切换余量；写带唯一 token、代次和截止时间的 PREPARED 记录，proxy 确认进入交接窗口。缺任一确认就保持旧 controller。
4. **停止旧 controller 的控制与写入。** 专用退出路径结束并 join 所有任务观察、owner 续租、资源采样及 drain 等线程，关闭 DB，释放 controller 独占锁；不调用会取消任务的普通 close，不释放节点 owner，不写 stop/ended。不能把 `stopping=True` 当成交接开关，因为 `controller.py:484–487` 会把它当作取消。
5. **新 controller 独占认领。** 验证旧进程已退出、token 和代次匹配，取得独占锁；先恢复所有预约、隔离、最终结果和在途状态，再及时续 attempt/owner。本机只恢复观察原 proxy，不重新调用 perform_local。新代次 ready 必须与本次 token 对应，不能复用旧 ready 文件判断就绪。
6. **确认后恢复服务。** 新 controller 完成所有必需认领才写 COMMITTED/ready；proxy 切到新代次，driver 替换所监视的 controller 子进程后恢复入队与派发。交接前后都允许任务自然完成，结果通过同一唯一登记流程收取。

任一步超过剩余预算或遇到无法确认的执行身份，停止继续交接。旧 controller 尚未退出时由它恢复正常运行；已退出时，只能在取得独占锁并核对代次后用兼容旧代码恢复控制，不能同时启动两个 controller。若仍无法恢复，就进入既有有期限清理/UNKNOWN 隔离并保留预约，不能当作成功切换或立即重派。

首次实现不允许新旧 controller 同时控制同一 attempt。现有 observe 没有 session/代次校验，稳定 session 也不能阻止旧进程复活写控制文件；因此阶段 2/3 只承诺旧进程已确认退出的计划交接。若要支持“旧进程可能只是卡住”的强制接管，须在 worker 的续租、取消、owner 释放和所有结果写入入口校验新代次，并单独验证旧协议兼容；不能靠 PID 文件解决。

### 结果登记如何最小闭环

SQLite 应作为最终登记依据：同一事务核对 run/队列项/job/当前 attempt，插入唯一最终完成记录并更新 job/attempt 状态。已经登记同一结果时幂等返回；旧 LOST attempt 的迟到结果只进历史，不覆盖当前最终结果。UNKNOWN 与 LOST 不混用。

controller 的 JSON 和 driver 的 results.jsonl 从登记结果补写；JSON 可重做，results.jsonl 应按稳定唯一记录导出或在独占恢复时重建，不能对已登记项无条件再 append。这样才能处理“DB 已提交但 JSON 没写”“结果已写但队列 done 未保存”“driver append 后退出”等窗口。当前 SQLite 是状态留存，既没有这条唯一完成事务，也没有启动恢复流程，不能直接视为现成检查点（`controller.py:77–98,335–351`，`run_remote.py:257–270`）。

## 5. 隔离验证办法（后续实施时执行，本轮不运行）

### 测试环境

- 在测试 checkout 的 `output/` 下用 `mktemp -d` 建立专用根目录，以下记作 `$TASK_ROOT`。scheduler home、run、队列、配置、任务 cwd、输入输出、本机及模拟远端 work_dir 全放其下；不使用任何默认 runtime 路径。
- 配置从零生成，仅列 `lab_local` 和/或 `lab_remote`，不读取或复制生产 nodes.conf，不出现真实共享节点名。每个 case 的 home/work_dir 都独立，唯一的物理工作是短 sleep。
- 远端分支优先在测试 harness 中把 SSH transport 替换为本机 worker 子进程，保留 `local=false` 和完整 owner/launch/observe 协议；这能测试租约及交接，不算真实 SSH 验证。需要验证 SSH 边界时另用专用 loopback SSH 测试配置与独立 work_dir，不连现有执行节点。
- 使用现有 command_task 入口，避免伪装 isarch；格式与执行方式依据 `scheduler/native/commands.py:18–68,100–109`。仍经过原监督器，sleep 自己记录开始次数、PID 和完成标记，供判断是否重跑。

假任务示例，任务文件与记录文件均置于独立 cwd：

```json
{
  "id": "handover_sleep",
  "argv": ["/bin/sh", "-c", "printf '%s\\n' \"$$\" >> starts.txt; sleep 20; printf '%s\\n' done > done.txt"],
  "cores": 1,
  "inputs": {},
  "outputs": ["starts.txt", "done.txt"],
  "environment": {}
}
```

队列使用一项 `{id, command_task, cwd}`，路径由 harness 展开为本次测试的真实路径，`closed=false`。配置包含 `[native.resilience] enabled=true`，实验用短 grace（如 8 秒）并相应缩短 RPC/probe 时间；不能让单次 RPC 比租约还长。节点配置的 address/ssh_user 只填测试值，cpus/weight/priority 明确给定，work_dir 绝不省略。需要确认短时间测试稳定后，再补一次默认 180 秒下的正常交接，不必为所有 case 等完整默认超时。

后续可通过 `sched_ctl.py start --backend daemon --home "$TASK_ROOT/home" --config "$TASK_ROOT/nodes.conf"` 建立隔离 daemon。测试 checkout 须能找到原监督器，任务 cwd 须落在 workspace 内。harness 在自身测试会话内监管整个进程树和期限，结束前通过同一明确 home 停止并确认退出；不写 nohup/setsid/`&` 来遗留进程。上面没有给出 handover 命令行，因为其新接口尚未实现，不能把设计命令当作当前可执行用法。

### 有限验收矩阵

| 对应阶段 | 操作 | 必须观察到的结果 |
| --- | --- | --- |
| 1 | 正常 sleep 完成；重复投递同一完成登记；在 DB 提交与导出之间注入中断 | 一次业务启动、一个最终登记；导出能补全，不重复结果；正常 stop 语义不变 |
| 2 | 远端 RUNNING 时计划切到带不同版本标记的 controller | controller PID/代码代次变化；job_id、attempt_id、worker/监督器 PID/start 不变；starts.txt 一行、最终结果一条；无 TERM/取消证据 |
| 2 | 交接窗口内自然完成；launch 响应丢失；有待清理 LOST 或 UNKNOWN | 完成只登记一次；启动不明时等待或拒绝，不重 launch；UNKNOWN 阻止无损交接；LOST 的历史和节点隔离不丢 |
| 2 | 两个接管请求并发；新代码加载失败；旧 controller 退场后新 controller 启动失败 | 独占锁只允许一个；失败在退场前拒绝或按上述恢复路径处理；不双写、不重复预约、不误报成功 |
| 2 | 断开续租超过测试租约；测试取消与交接同时发生 | worker 仍按租约清理、保留真实退出证据；取消不被交接窗口吞掉；未确认结束保持 UNKNOWN/隔离，不立即重派 |
| 3 | 本机 sleep 中换 controller，随后再提交第二项 | 原 proxy/监督器 PID/start 不变，starts.txt 一行；整个交接期间测试竞争者拿不到同一 work_dir 的 owner.lock；预约未丢，max_jobs/核数限制不被绕过 |
| 3 | 本机 proxy 死亡、交接窗口超时、显式 stop，各测一次 | 仍走原清理和证据核对；无人认领不能无限存活；不把已终止任务报告成无损接管 |
| 4 | driver/服务包装也退出、旧 controller 暂停后复活、结果导出中崩溃 | 独立阶段验收；不能用阶段 2/3 的成功代替，特别核对服务进程组、owner 持有者和重复结果 |

每例只记录必要证据：隔离路径、代码代次、run/entry/job/attempt 身份、进程启动身份、租约时间线、owner 锁竞争结果、启动次数、最终登记和清理证据。测试结束确认该 case 所有进程已退出；不对生产进程做扫描式清理，不操作生产队列。本步没有执行这些测试，所有动态结果均待后续实现验证。
