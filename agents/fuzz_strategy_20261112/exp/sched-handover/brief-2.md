# 第 2 步：实现 scheduler 在途任务换 controller（阶段 1、2、3 全做）

先读 `.claude/skills/use-codex/SKILL.md`，再读你上一步的 `agents/fuzz_strategy_20261112/exp/sched-handover/design.md`（含文件:行与分阶段方案）。工作树 `.worktree/sched-handover-20261116`（分支 feat/sched-handover-20261116）。中文，先结论后细节，白话。

## 目标
按 design.md 把阶段 1、2、3 全部实现：
1. 阶段 1：交接记录与检查能力（稳定 run/session 身份、持久化 owner session、交接协议版本、只读的 attempt 探测），不改变现有执行行为。
2. 阶段 2：driver 不换、只换 controller 时，远端任务在租约内被新 controller 按原 attempt id、原 owner session 接管，结果只登记一次。
3. 阶段 3：本机任务的 proxy 独立于 controller 存活并可被新 controller 重新认领（含 owner 管道锁、结果写回的交接事务）。
**不做**阶段 4（整个共享 daemon 热切换/systemctl 替换）。每阶段独立提交友好，便于单独评审。

## 技术路径与范围
- TDD；验证只用隔离的 scheduler home（临时目录）里的假任务（sleep），把"换 controller 期间任务不被打断、结果登记一次、超过租约则按原规则处理"写成测试；既有 scheduler 测试要继续通过（先跑与你改动相关的）。
- 可改：`scheduler/` 下源码与测试、`scheduler/README.md`（写清新能力、限制、"当前运行的旧 daemon 没有这些能力"）。
- 不改：`scheduler/runtime/` 下任何目录；不启动、不停止、不重启共享 daemon；不碰现有队列；不动其他工作树。
- 不 commit、不 merge、不 push（由 Claude 评审后在该分支上提交；用户要求做完先放着不合入）。

## 硬性规则
- 不得留下会话结束后仍在运行的后台进程，也不自写排队/等待脚本；测试进程自己清理干净。
- 中文注释；`cargo`无关，Python 按仓库既有风格；不为"核对"算哈希；不要过度测试。
- 单步 30 分钟无进展就停下汇报。评审只限本次改动，发现问题当轮直接修。

## 交付
`agents/fuzz_strategy_20261112/exp/sched-handover/result.md`：顶部白话结论（三个阶段各做到什么程度、怎么验证、剩余风险、怎么在真实 daemon 上首次部署），然后细节与测试清单。

## 追加（2026-11-16 用户要求）：阶段 4 也要做
阶段 1–3 完成后接着做阶段 4（整个 daemon/driver 替换及崩溃恢复：持久化 driver 队列与 proxy 客户端身份，摆脱仅依赖 Popen.wait；处理 systemd cgroup/KillMode、包装进程退出、旧 controller 暂停后复活的代次校验、结果导出中崩溃的补账）。同样 TDD、只在隔离 scheduler home 用假任务验证、不碰共享 daemon、不提交、不 merge。result.md 里阶段 4 单独成节。
