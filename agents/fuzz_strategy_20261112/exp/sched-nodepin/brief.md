# scheduler 支持指定节点（队列项可选 nodes）

先读 `.claude/skills/use-codex/SKILL.md`、`GIT.md`、`scheduler/README.md`、`scheduler/native/queue.py`、`scheduler/native/controller.py`（派发逻辑）、`scheduler/nodes.conf`。中文，先结论后细节，白话。

## 目标
队列项可选字段 `"nodes": ["preston"]`（节点名白名单）：该任务只允许被派发到列出的节点；省略则行为与现在完全一致。用途：把某个任务钉在指定机器（如内存较小的 preston 或较强的 4090），不再靠"本机没余量自然落过去"。

## 要求
- 校验：`nodes` 必须是非空字符串数组、每个名字必须在 `nodes.conf` 里存在（热重载时不合法按现有方式拒绝并写 reload-events，保留旧队列）；与 `cancel`、`priority`、`timeout` 等现有字段并存。
- 派发：只在白名单节点里按现有准入（核数、内存、优先级、权重）选择；白名单节点都不可达/无余量时任务继续排队等待，不得溢出到别的节点；其他任务不受影响。
- 实际运行的节点要在任务状态/结果里已有的 `node` 字段体现（沿用现有，不新增格式）。
- 向后兼容：不写 `nodes` 的旧队列、旧 `queue.json`、在途任务全部原样工作。
- TDD：先在 `scheduler/tests/` 写测试（校验、白名单派发、无余量时排队不溢出、不写 nodes 时行为不变），再实现；`scheduler/README.md` 补 `nodes` 字段说明。不要过度测试。

## 工作方式与边界
- 在新工作树 `.worktree/sched-nodepin-20261116`、新分支 `feat/sched-nodepin-20261116` 上做（从当前 master 起），**不要重启正在运行的 scheduler daemon**，不动 `scheduler/runtime/` 下任何运行目录、队列、其他工作树、`.worktree/atomic-20261115`。共享 daemon 正在跑别人的任务；新功能在 daemon 下次重启后才生效，报告里写明。
- review 只针对本次改动，发现问题当轮修。完成后按 `GIT.md` commit，并 merge 进 master（用户已授权）；**不 push**。提交说明中文白话，带前后对比例子，末尾加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`，用用户自己的 git 配置，只提交本次改动文件，别人未提交的改动保持原样。合并后删除该工作树和分支（先确认队列未引用其中文件）。
- 硬性规则：不得留下脱离会话的进程（nohup、setsid、&、自写等待脚本）；单步 30 分钟无进展停下汇报；不要过度测试。

## 交付
`agents/fuzz_strategy_20261112/exp/sched-nodepin/result.md`：顶部白话结论（合了没有、提交哈希、怎么用、什么时候生效、遗留）。
