# 第78轮：用户授权2h批量与常驻监控

**收尾状态**：第78轮因VFUNARY1内部SMT超时提前全停，新增0，仍284/347；尚无clause跑满2h。下文保留启动时授权及验收记录，现行结论见[监控收尾](round78-monitor-results.md)。

第78轮`round78-two-hour-bulk-20261112-061821`已于06:18:21启动，当前确认284/347，以progress.json为准。本轮62＝47项最新timeout＋15项第77轮取消；排除已知真错误RFWVVTYPE，284项已确认不重跑。使用冻结round9＋atomic、原IR与vstart配置，原生default／T32；第十一轮的新二进制不在本轮采用。

用户2026-11-12明确授权每个未确认clause放宽到2h，外部墙钟统一7200秒，不乘系数、不是execution limit。来源wall-timeout.json，原1699秒依据保留wall-timeout-before-round78.json。旧STOP仅按“排除RFWVVTYPE、继续其余62项”的用户授权归档，该错误仍待修；证据round78-stop-authorization.json。

本轮7项用例数／状态与第77轮一致，53旧具体行为全部接纳且后态一致，证书round78-round9-semantic-certificate.json（CSR代表8，F32全24）。[62项范围](../../.worktree/integration-run-20261110/round78-unconfirmed-status.json)及[排序依据](../../.worktree/integration-run-20261110/round78-queue-order.json)：先历史较短失败／超时与拒绝少者，原14项重浮点／MVVCOMPRESS后置，MVVCOMPRESS末尾。历史超时为截尾观测，仅用于排序，不视为真实完成时间。

三节点本机→4090→preston实际2＋1＋1，预约64／32／32、external56／12／10、priority100／50／10。driver PID/SID3265846、PPID1，run_remote3265848、controller3265849各独立SID，stdin=/dev/null、文件日志；maps均确认atomic库，证据round78-launch-verification.json。未改变调度规则或削减外部预留；监控另外记录同用户循环专题的isarch进程，仅观察并发压力，不干预它。

主Codex常驻，不在启动后退出。每周期shell sleep300，采集三节点并调用codex exec -s read-only -m gpt-6.1-terra；每周期一行追加monitor-20261112.log，快照／只读报告在monitor-round78-20261112/。2h内无新结果本身不是卡死；看真实progress.updated、driver与同进程CPU计数差分。实际progress文件30分钟不更新或需Claude判断的异常时交接，不自动修复／切版本／重跑。单任务32GiB RSS、磁盘80GiB、三节点实测缓存150GiB保护保持；真错误、panic、Poison、unknown_extern及未完成路径全停，普通拒绝和纯7200秒超时记录后继续。

[逐周期监控](../../.worktree/integration-run-20261110/monitor-20261112.log)。

## 开跑前语义回归

round78-round9-seven-regression的入口和controller均exit0，7项用例数／状态与round77一致，53个旧具体行为全部接纳且后态一致。

| clause | 用例数 | 旧行为检查数 | 节点 | 含检查秒数 |
| --- | ---: | ---: | --- | ---: |
| ADDIW | 1 | 1 | preston | 2.508 |
| JALR | 1 | 1 | public-Super-Server | 4.699 |
| C_LD | 8 | 8 | public-Super-Server | 5.715 |
| VSETVLI | 3 | 3 | preston | 3.110 |
| FLI_S | 16 | 8 | public-4090server | 11.114 |
| CSRReg | 847 | 8 | public-Super-Server | 64.225 |
| F_BIN_RM_TYPE_S | 24 | 24 | public-Super-Server | 176.384 |

本轮未改Rust、Z3源码、IR或ISA配置，未重复编译。监控适配的五项单测真实red（2失败／2错误）后green全通过，覆盖30分钟门槛、无新结果但CPU活跃、进程身份差分、RSS与driver消失保护；py_compile通过。新入口强制7200秒政策且禁止队列包含RFWVVTYPE，旧入口脚本保留restart_atomic_bulk-before-round78.py。后续若本轮真错误全停，不能通过重启绕过新STOP；RFWVVTYPE这次仅因用户明确授权排除，未宣称已修。

重启入口仍为仓库根`python3 .worktree/integration-run-20261110/restart_atomic_bulk.py`，当前活动时拒绝重复。用户要求主Codex常驻到本轮结束或异常交接；第十一轮产物只供后续仍失败项另轮使用，不在本轮中途替换。大产物留节点，只收退出、错误与统计摘要。
