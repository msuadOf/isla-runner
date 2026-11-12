# scheduler 网络故障恢复交付（2026-11-12）

候选已在独立副本实现：单节点预检失败先重试和隔离，其他节点继续；远端任务断连后保留宽限，超期换 attempt 重排。真实求解错误和资源停止规则保持原口径。最终148项测试全部通过（126.613秒），源码编译检查通过。根目录 scheduler 与第82轮工作区未替换，由 Claude 在第82轮结束后合并。

## 本次改动

| 场景 | 原行为 | 候选行为 |
| --- | --- | --- |
| owner 20秒无响应 | 单次预检失败；单节点 run 返回125，外层整批停止 | 默认最多3次，20／40／60秒，间隔2／4秒；仍失败只停派该节点，每10秒重新预检 |
| 一个节点慢 | 启动等待全部预检完成 | 主控先 ready，各节点独立预检及恢复；只向已通过预检和资源准入的节点派发 |
| 远端 SSH 短断连 | worker 因 EOF 立即取消；短暂取证后 UNKNOWN | 监督器独立于 SSH 通道；每次查询续租，默认180秒内可继续收取同一 attempt 的进展和结果 |
| attempt 持续失联／退出证据缺失 | UNKNOWN/125 交给入口停止 | 宽限内保留预约；超期归档 LOST、释放逻辑预约并换 attempt_id 重排；旧节点保持隔离 |
| 旧 attempt 迟到 | 无自动重排 | 单独保存旧结果，不覆盖最终 job、不释放新预约；迟到的真实错误仍全停 |
| 所有执行节点不可用 | 启动立即125或等待任务失败 | 连续超过默认180秒才写基础设施全停证据并退出125 |
| 预检异常 ended | 可能 return_code=0、controller_return_code=125 | 入口和 ended 都记125 |

新增 `[native.resilience]`：`enabled=true`、`preflight_attempts=3`、`preflight_timeout=20`、`retry_backoff=2`、`probe_interval=10`、`grace_seconds=180`、`rpc_timeout=15`；均检查类型和数值范围。`enabled=false` 使用旧网络处理路径。默认启用恢复是本次有意改变的基础设施行为，正常调用参数和结果接口兼容。

没有修改 QoS 半数门槛、节点优先级、线程参数、Isla／IR／Z3、求解结果判定或 `--continue-on-timeout` 规则。本地任务继续原地执行，本地 owner 保留原管道锁。RSS、磁盘、OOM、停写、panic、Poison、unknown_extern、未完成路径及其他真实错误继续按原规则停止；资源查询失败继续原单节点暂停／退避，完整报告确认触线仍全停。

## 记录和一致性

- `infrastructure-events.jsonl`：带时间、节点及适用的 job/attempt ID，记录预检／资源重试、节点降级／恢复、任务断连／重连、重排、迟到结果和全不可用停止。
- `infrastructure-summary.json`：按事件类别汇总；`summary.json` 分开保存 outcomes、solver_errors、resource_problems 与 infrastructure。outcomes 只计算最终 job；真实错误按 job 去重，包含迟到错误。
- SQLite 增加 attempts 表；`jobs/<job>/attempts/<id>/` 保留每次状态和结果。LOST 不发布为 job 最终结果，proxy 继续等待新 attempt，`results.jsonl` 仍只收一项最终 job。
- 旧节点确认旧 attempt 结束前不得接新任务。没有退出证据的记录继续隔离；结束时未确认的旧 attempt 明列 `infrastructure.unresolved_attempts`，不假称清理成功。
- 远端 owner 使用每个 controller 的随机身份，持独占锁并续租；身份检查、续租和接单通过独立文件锁串行，其他 controller 不能借重连共享节点。主控正常结束主动释放，异常退出后按租约清理。

## 验证

开发副本为 `.worktree/scheduler-resilience-20261112/`，复制时根仓 HEAD 为 `b2ffd540d41d904c82e5debd21424cfd8b1affdd`，并完整保留当时 scheduler 的未提交和未跟踪文件。比较基线是副本内 `baseline-scheduler/`，不是仅相对 HEAD；已有约535行未提交改动不算本次新增。

初次基线测试缺少副本外的 run.mk／run_ctrl_c.mk 测试夹具，11项报缺文件；补入这两份只读源文件副本后，未改实现的基线123项全部通过，99.799秒，日志 `baseline-tests-fixed-fixtures.log`。另复制 solve_process.py 供真实短监督器测试使用，不修改其实现。

测试先行记录：`resilience-red.log`、`resilience-red-2.log`、`resilience-cli-red.log`、`rpc-write-red.log`、`unknown-exit-red.log`、`resource-summary-red.log`、`late-summary-red.log`。分别证明缺少恢复接口、UNKNOWN／取消处理、异常退出码与摘要、写入截止时间、缺失退出证据宽限、资源分类和迟到错误计数的问题。中间失败日志保留，不当作最终 PASS。

新增25项测试：13项状态／配置／审计测试，3项入口测试，2项完整双节点调度注入，7项真实短进程测试。覆盖握手超时后成功、单节点隔离／恢复、断连保留同一执行、超期重排到健康节点、迟到结果不重计、迟到真实错误全停、全部节点不可用、显式取消、owner 互斥／释放、租约清理后代、半条 JSON／请求写入超时、实时有界日志和失败退出码。

双节点测试先顺序取得真实临时 owner，随后只对指定的握手／查询注入故障；任务、监督器、worker、缓存、重排、SQLite 和结果回收均实际执行。早期把真实 Python 启动预算设为0.2秒，在共享机负载下误报全不可用；改用确定的故障注入及秒级进程预算，日志 `dispatch-debug.log` 和 `dispatch-final.log` 保留原因，不据此放宽生产默认值。

最终命令（在开发副本执行）：

```bash
python3 -m unittest discover -s scheduler/tests -v
python3 -m py_compile scheduler/native/common.py scheduler/native/controller.py scheduler/native/resilience.py scheduler/native/transport.py scheduler/native/worker.py scheduler/scripts/run_remote.py scheduler/scripts/make_solve.py
```

最终结果：148/148 PASS，126.613秒；包括原有123项和新增25项。最终源码 py_compile 通过。日志位于开发副本 `final-validation.log`。未进行生产 SSH 验证，未启动真实 isarch 大任务，也未争用4090／preston当前 owner；本次 PASS 的范围是单测、模拟传输及真实本机短监督器。

## 合并方式

交付 `scheduler-resilience.patch` 与 `changed-files.json` 位于开发副本根目录。补丁仅包含相对复制基线的源码、配置、4个新增测试文件及 scheduler 文档，不包括 runtime、缓存、日志、基线副本或既有未提交改动。不要整目录覆盖根 scheduler。

第82轮结束后，在根仓执行：

```bash
git apply --check .worktree/scheduler-resilience-20261112/scheduler-resilience.patch
git apply .worktree/scheduler-resilience-20261112/scheduler-resilience.patch
python3 -m unittest discover -s scheduler/tests -v
```

如 --check 发现其他会话新增改动，按补丁逐文件合并，保留原改动，再跑全套。合并前重新核对根 scheduler 当前差异和活动任务；本会话 `git apply --check` 已通过；16个文件，1154行新增／32行删除（含测试和文档）。根 scheduler 的非运行文件与复制基线逐字节比较无变化，记录在开发副本 `root-preservation-check.json`。不执行 apply、不提交。

## 实际边界

主控崩溃后的自动续跑仍不支持。远端不可达时无法证明旧进程已经停止；超期后可把逻辑 job 调到其他节点，但旧节点继续隔离，旧执行最多等本地租约及原监督器清理。若节点到批次结束仍未恢复，未确认旧 attempt 明确列入 summary，后续须取回其证据；最终 job 成功不代表这些旧 attempt 已核实。

本次没有修改正在运行的第82轮驱动。其外层对 controller 异常仍保留自己的停止规则；候选合入后，默认短暂故障由 native 层恢复，真正全不可用超宽限仍向外层返回125。
