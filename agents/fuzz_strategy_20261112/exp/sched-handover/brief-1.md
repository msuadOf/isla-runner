# 第 1 步（只读设计）：scheduler 在途任务热切换的可行性与最小方案

先读 `.claude/skills/use-codex/SKILL.md`，然后**只读下面列出的文件**，不要通读整个仓库。中文，先结论后细节，白话。本步只做设计，不改任何文件（除交付文件）。

## 背景
共享 daemon 的 Python 代码按“每轮冻结”，新代码（例如队列项 `nodes` 节点白名单）要重启才生效；`scheduler/README.md` 写明：不支持在途进程接管（本机 proxy 绑定 controller PID 与 owner 锁，结果写回没有交接事务）。目标：评估能否让 controller 换代码时在途任务不被打断。

## 只读范围（只看这些）
- `scheduler/README.md` 中带“代码在批间切换”“在途进程接管”“handover”“租约”的段落
- `scheduler/scripts/sched_ctl.py`、`scheduler/scripts/run_remote.py` 的启动与停止路径
- `scheduler/native/` 下处理 attempt、租约、本机 proxy、owner 锁、SQLite attempts 表的模块（先 `ls`，只读相关文件）
- 工作树 `.worktree/sched-handover-20261116`（分支 feat/sched-handover-20261116，从 master 起；本步不改）

## 要回答
1. 远端任务：新 controller 在租约（180 秒）内能否按原 attempt id 接管？缺哪些信息/步骤？
2. 本机任务：proxy 与 controller 的绑定点具体是哪几处（文件:行）？要让 proxy 独立于 controller 存活并可被新 controller 重新认领，最小改动是什么？
3. 给出分阶段方案（每阶段能独立合并、风险递增），并标注哪一阶段会碰到共享 daemon 的在途任务；推荐先做哪一阶段。
4. 验证办法：用假任务（sleep）在隔离的 scheduler home 里测试，**不碰现有 daemon 和队列**。

## 硬性规则
- 只读，不改源码；不启动 scheduler、不起后台进程；不动 `scheduler/runtime/` 下任何目录。
- 单步 30 分钟无进展就停下汇报。

## 交付
写 `agents/fuzz_strategy_20261112/exp/sched-handover/design.md`：顶部白话结论（可行吗、推荐哪个阶段、风险），然后细节，引用到文件:行。
