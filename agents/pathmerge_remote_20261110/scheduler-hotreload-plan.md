# scheduler 热重载设计清单（2026-11-12）

目标：改节点调度参数、队列及任务保护配置时保留在途任务；坏配置拒绝整次更新，保留已接受版本，事件可审计。仅写独立副本 `.worktree/scheduler-hotreload-20261112/scheduler/`，基线完整复制当前 dirty scheduler。根 scheduler、第83轮目录及 PID3244561 不修改、不发信号。

## 设计及测试先行清单

- [x] 原有148项基线全跑，保留日志。
- [x] 文件监视与事件：轮询内容，解析／验证成功后整体发布；失败保留旧值；记录文件、操作人声明／文件UID、字段差异、生效范围和拒绝原因。新增 reload-events.jsonl／reload-summary.json，汇入最终 summary。
- [x] nodes.conf：priority／weight／external_cores／enable_gpus 热更；新增节点独立预检／资源采样，删除节点 drain，保留预约和在途监督器。配置发布与 reserve 同锁；地址、用户、work_dir、local、cpus、backend 等执行身份／容量接口改动拒绝，线程等 argv 不热改。
- [x] 暂停／恢复：run/control.json 的 paused 阻止新预约，不取消运行任务；显式 cancel 只作用指定 job／队列项；手动 reload 触发立即检查。
- [x] 每任务资源：默认及按 clause／id 覆盖；run/resource-limits.json 与 nodes.conf 共用验证规则。更新在主控、local proxy、远端独立 worker 间传递，在资源检查周期生效，事件区分主控已接受与 worker 已观察。默认保护与真实错误停止规则不变。
- [x] 外限：run/wall-timeout.json，兼容 wall_timeout_seconds／cap_seconds；只在任务执行启动边界冻结，不改变已启动 timeout 和 isarch argv。非法配置拒绝。
- [x] 队列：run/queue.json 或显式 --queue-file 支持原 batch 数组及 {clauses:[...]}；稳定 id，追加、删除未启动项、优先级；运行项删除／修改保留执行，仅显式 cancel 生效。新 clause 可从明确模板构造，单独 cwd／输出，拒绝歧义与危险接口；重复 reload 不重复提交／统计。--watch-queue 保持空队列服务，默认有限批次完成即退出。
- [x] 代码更新：每轮冻结 scheduler Python／集成代码，controller 和未来 proxy 均从该快照启动；修改根源码不影响在途批次。评估接管：当前本地 proxy 绑定 controller PID，owner 不能直接移交，外层 driver 的 Popen／结果提交无接管事务；本次采用冻结代码＋配置热更，不提供不可靠的进程接管。handover 命令明确拒绝且不触碰任务；批间切代码。
- [x] 故障注入：语法错误、运行中节点 drain、重载与派发竞态、运行中 RSS 更新、本地及远端真实短任务、队列重复更新／结果不重计、代码冻结、拒绝 handover 不杀任务。
- [x] 全套及编译验证，报告／相对复制基线补丁／根仓 --check；不实际应用。

## 实施边界和兼容

现有 remote_driver／第83轮专用 driver 只在启动时读自己的外层队列，且第83轮有本地绕过 scheduler 的执行入口；本次不修改它们。新通用入口接管队列所有权后才能热更该队列，旧外层的白名单／已确认过滤不会凭空获得热更新。README 给出连接方式与明确限制。

热点：native/hotreload.py、controller.py／qos.py、local.py／worker.py／transport.py、scripts/run_remote.py 和 reload.py、common.py 配置验证、测试与 scheduler 文档。每项先写失败测试，再实现；只审本次增量。

## 用户补充：动态 CPU 与预留（本轮一并实施）

- [x] reserved_cores 是静态预留，external_cores 兼容为动态他人占用下限／回退，启动及重载提示旧语义变化。
- [x] 约5秒采样一次 /proc/stat，至少30秒差分、最多45秒平滑；从总占用扣除 PID＋启动身份验证的本轮进程树占用，max(预约,实测本轮占用) 避免漏记排队启动和重复扣除。
- [x] 1核迟滞、计数器重置／数据不足／查询失败的保守回退及事件；仅限制新派发，不取消在途任务。
- [x] 原始模拟 /proc/stat／进程树、负载上升下降、回退、迟滞单测；未做真实节点压测，未实施“临时实验禁止本机”的上层派发策略。

隔离基线148/148通过（152.083秒）；首次全套174项发现旧夹具 state 缺省及故障注入顺序竞态，已修复，正在最终全套复验。旧模拟 SSH 的35秒超时未放宽，原命令复测24.102秒通过。

收尾：全套178项通过（230.603秒，最终修补／合流前），最后核心26项通过（25.084秒），并行通用命令接口定向2项通过（18.633秒），编译及根仓 --check通过。按用户要求不再扩大测试；限制与相对当前根仓补丁见[报告](scheduler-hotreload-report.md)。
