# scheduler 队列节点白名单计划

目标：队列项可选 `nodes`，只在所列节点中沿用原准入和选择规则；省略保持原行为。

范围：`scheduler/native/queue.py`、`qos.py`、`live.py`、`controller.py`、`scheduler/scripts/run_remote.py`、`scheduler/tests/test_nodepin.py` 与 README；不改 nodes.conf、生产 runtime、其他工作树和 daemon。

基线：父仓库 master `8d56be9d`；工作树 `.worktree/sched-nodepin-20261116`、分支 `feat/sched-nodepin-20261116`。

步骤：
1. 先写校验、白名单准入、无余量／离线等待、热重载拒绝、旧队列兼容测试并确认失败。
2. 队列归一化验证字段与节点名称，模板不得隐式继承 nodes；等待项每次预约读取最新 nodes；QoS 只过滤候选，保留现有准入、优先级和权重。
3. 定向测试与本次 diff 审查，当轮修复；同步使用文档、发现及结果。
4. 只提交本次修改，合入 master；只读核对队列无本树引用后删除本树和分支，不 push、不重启 daemon。

验证：新测试使用独立临时目录及模拟线程，不连 SSH、不执行 isarch。必要的既有队列／QoS／派发回归也仅运行本地夹具；不做长实验。

边界：默认队首阻塞仍保留，只有 skip_blocked_head=true 才允许后项越过；全局 --node 与逐项 nodes 取交集，无交集仍等待。在途任务不迁移；已有 daemon 使用冻结源码，下次重启才生效。
