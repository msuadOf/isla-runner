# scheduler 指定节点交付

已合入本地 `master`，功能提交 `a14ed5480165a7041f173930dc7e2bd34fbf19bd`。队列项写 `"nodes":["preston"]` 就只等 preston；省略仍按原规则选节点。共享 daemon 未重启，**本功能在 daemon 下次重启后才生效，当前运行实例不能依赖 nodes 限制派发**。本次代码无未关闭问题；指定工作树和分支已删除，没有 push，没有新增遗留进程。

## 怎么用

```json
{"id":"load-preston","clause":"LOAD","nodes":["preston"],"timeout":"90m","priority":10}
```

这是已有完整命令模板时的简写；完整 `argv` 条目和 `command_task` 条目同样可以加 `nodes`。白名单可列多台，如 `["preston","public-4090server"]`；名字须与 `scheduler/nodes.conf` 中的 `name` 完全一致。空数组、非字符串元素、空名字和未知名字都会拒绝整次队列修订，记录 reload-events 并保留上次队列。

白名单只缩小候选，原核数、资源暂停、冷却、max_jobs、节点优先级和权重准入均保留。白名单全部离线或没有余量时等待，不派到其他节点。全局 `--node` 再取交集，没有交集也等待。默认队首阻塞保留；已有 `skip_blocked_head=true` 才允许后项先派。实际执行节点仍用原状态／结果的 `node` 字段。

等待项可改或删除 `nodes`；已预约和在途任务不迁移。命令模板不会把自己的节点限制隐式传给省略该字段的新条目。已有旧队列、完成记录和其他任务沿用原行为。

## 实施与验证

- 基线：父仓库 `8d56be9d07e7983a3c627912c88241f7d8e87e58`；Python 3.13.9。实施于 `.worktree/sched-nodepin-20261116`、分支 `feat/sched-nodepin-20261116`，未进入或修改子模块。
- 先写测试再实现：`python3 -m unittest discover -s scheduler/tests -p test_nodepin.py`，旧实现运行11项，出现12个失败断言／2个错误（含子测试）；确认会错误外派、接受错误字段、继承模板节点限制。
- 实现后新增13项测试通过。最终在隔离工作树运行：

```bash
PYTHONPATH=scheduler/tests python3 -m unittest test_nodepin test_hotqueue test_queue_extensions test_dispatch_policy test_qos test_cpu_admission test_queue_status test_hotreload
```

最终 **74项通过，9.729秒**，包含13项新测试。覆盖字段校验与现有字段并存、优先级／权重、满载／离线／资源暂停／max_jobs不外派、恢复后准入、取消、队首阻塞与跳过、热改／拒绝保留旧值、模板兼容、全局节点交集，以及真实 driver 准备阶段保留两种任务的 nodes。

测试只用独立临时目录及模拟任务线程；driver 测试在启动 controller 前截断，没有执行 isarch、SSH 或业务任务。既有测试所需 runtime 临时目录仅位于本次独立工作树，收尾随工作树删除；生产 `scheduler/runtime/` 只读。未做真实节点端到端运行，不把这些测试当作生产派发实测。

本次 diff 审查及 `git diff --cached --check` 通过，未发现阻塞问题。名称校验保留完整配置中的节点名，全局 `--node` 只限制实际候选；节点被 drain 后不会因旧已接受队列里仍有该名字而抛异常。

## 合入与清理

`master` 已从 `8d56be9d` 快进到功能提交 `a14ed548`。合入前后原有 staged／unstaged diff 完全一致；后续状态同步使用独立暂存区，仅提交本次插入和交付记录，既有修改继续保留。

删除前只读检查生产 runtime 中18份队列／策略／启动配置，无 `sched-nodepin-20261116` 引用；确认临时工作树干净后，删除该工作树及分支。没有修改队列、nodes.conf、共享 daemon、其他工作树或 `.worktree/atomic-20261115`。

只读状态核对时，共享 daemon PID 为1301381，仍在运行，两个任务在途；未发送重启、停止或取消。实际生效需要未来按原运维流程重启，本次不执行。
