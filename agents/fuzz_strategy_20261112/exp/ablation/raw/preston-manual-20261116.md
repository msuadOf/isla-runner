# 2026-11-16 preston 手动 LOAD：节点忙，未启动

结论：未在 preston 启动 LOAD 314159。preston 已在运行正式消融 STORE 42；按 [简报](../brief-preston-manual.md) 第2条“不空闲就停下报告”，本轮停止于只读预检。没有拷贝输入、创建远端任务目录、执行 smoke 或启动后台进程。

## 占用证据

采样时间：2026-11-16 03:16:28（北京时间；远端 UTC 为 2026-11-15 19:16:28）。通过 `scheduler/scripts/common.py::run` 连接 `preston`（`baiyifan@192.168.103.89`），沿用 `-F /dev/null`、`BatchMode=yes`、`StrictHostKeyChecking=yes`、`ConnectTimeout=10`，未修改主机密钥检查。

- 活跃任务：`scheduler-formal-store-42-r1`，`--clause=STORE`、`--fuzz-scenario fullsym-store`、T32、每臂预算2000。
- 主进程 PID：`1680758`；父 PID：`1680757`；采样时已运行 `02:40:50`，`ps` 累计 CPU 为 `1462%`。第一次预检还观测到其活动 emu 子进程。
- 用户 scope：`run-rd3c602f3b3a740878eb6a0946b676efd.scope`，`ActiveState=active`，`MemoryMax=25769803776`（24GiB）、`MemorySwapMax=0`。
- 全机32个逻辑CPU；2秒采样忙碌率15.93%，首次 load average 为17.59／17.19／17.81。瞬时CPU未满不能替代“同时只能跑一个任务”的限制。
- 现有任务位置（相对远端 `~/isla-runner/scheduler/runtime/`）：`native/jobs/8c804cf21c05430db4c580af02558116/attempt-0004adcc9b0f47488850e40e4ff941f1/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/scheduler-formal-store-42-r1`。

完整命令行、cgroup、时间及scope属性见 [预检数据](preston-manual-20261116-preflight.json)。上述数据仅说明本次预检时节点占用，不代表现有STORE已经完成或通过。

## 本轮交付与下一步

本次 LOAD 没有远端目录、PID、scope、日志或结果，因此没有可取回的 LOAD 结果；不提供指向现有STORE的取回命令。待节点空闲后，重新执行本简报的依赖检查、全部输入映射拷贝、小规模smoke及原argv正式运行；成功启动后再登记实际路径和可复制的取回命令。依赖完整性本轮未验证，不记PASS。

本机任务、scheduler队列和daemon均未修改，未操作其他工作树；没有取消LOAD r3，也没有停止或抢占现有STORE。本轮未留下新增进程，未进行Git写操作。
