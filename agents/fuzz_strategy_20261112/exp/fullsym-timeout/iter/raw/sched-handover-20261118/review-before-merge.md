# 调度器热交接合并前复核

复核对象为 `feat/sched-handover-20261116@4e7718af` 相对共同祖先的 23 个文件（+2703/−105）。复核时 `master@ca9f84c1` 比共同祖先前进 84 个提交。

- 已实现稳定 run ID、owner session、controller 独占写锁和代次。计划交接冻结候选代码，落盘检查点，远端按原 session／attempt 认领。本机 proxy 沿用原监督进程和 owner，交接窗口到期仍清理。独立执行管理进程持有 controller 和客户端，driver 能恢复队列登记；SQLite 唯一完成表可重新生成导出。
- 提交说明列出首次部署要等待旧批次结束、真实 SSH 和真实 systemd cgroup 未验、当时分支未合入。README 另列出以下边界：legacy 远端在途无法交接，过渡状态须先稳定，UNKNOWN、身份缺失、租约过期或清理已开始时拒绝接管；新代码启动失败只在原预算内尝试回原代码；管理进程及其 unit 必须存活，不承诺主机重启、断电、存储损坏或跨协议升级的恰好一次执行；systemd 安装、自启和 linger 生命周期未验。默认路径与 durable 的行为分别验证。
- 发现两处实质默认变更。新 daemon 默认追加 `--durable`；systemd 包装无条件使用 `KillMode=process`，会改变普通 unit 停止的清理边界。分支另以新环境变量选择独立执行 unit。应以 daemon 显式 `--durable` 选择生命周期，并用 driver 参数选择执行后端。候选的两段重复 README 应合为一段。只读检查入口当前主要报告文件，部署指引需要说明如何判断实际可用。
- 共同祖先已包含节点白名单与队首策略。master 中 scheduler 的后续改动涉及 TOML 输入识别、该识别的测试及在版本控制中的节点配置文档。三方合并预演无冲突；仍须跑现有测试核对 TOML 路径、nodes 与 skip_blocked_head。主工作区 nodes.conf 的未提交差异不在合并输入范围。
- 实机优先用独立配置和 work_dir，只取真实节点的身份、地址和 SSH 用户。远端保持严格主机密钥校验，本机用独立 user unit 与单任务 scope；每次仅一个假任务、预约 1 核。未部署，不使用共享队列或运行状态。
