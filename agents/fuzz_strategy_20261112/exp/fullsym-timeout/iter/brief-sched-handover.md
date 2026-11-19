# 调度器"在途任务换 controller／driver／daemon 不打断"：补完未实现部分并验收，随后合入

## 背景
父仓库分支 `feat/sched-handover-20261116`（提交 `4e7718af`，工作树 `.worktree/sched-handover-20261116`）实现了阶段 1–4：持久化稳定身份与 owner session，新 controller 可在租约内按原 attempt 接管远端任务；本机任务由独立守护管理进程持有可被重新认领；阶段 4 支持整个 daemon/driver 替换与崩溃恢复，结果只登记一次，旧代次被拒绝。验证只有隔离假任务测试（阶段 1–3 共 17 项、阶段 4 共 14 项、相关回归 47 项），提交说明写明"未做真实 SSH、真实 systemd cgroup 验收；首次部署仍需等旧批次正常结束（旧 daemon 没有这些能力）；本分支暂不合入主线"。分支落后 master 83 个提交（含我们刚加的队列、`nodes` 白名单、配置迁移相关的 scheduler 改动：`scheduler/native/inputs.py` 的 TOML 路径字段 `execution_limits.path_merge.enumeration.outputs[].path` 等）。用户要求：确认没有大问题，把没实现的部分实现并验收，之后合入。

**重要约束：当前有多个 Codex 实验任务正在通过正在运行的 scheduler controller/daemon 跑，不得影响它们。** 运行中的 daemon 使用启动时冻结的代码（README 第 97、172 行），所以改动磁盘上的 scheduler 源码不影响它，但**绝不能重启、替换、handover、取消或修改正在运行的 daemon/队列/节点配置（`scheduler/nodes.conf` 里有他人未提交改动，不要碰）**；所有验收用**独立的 run 目录与独立状态**，只调度极小的假任务（`sleep`、`echo`），不占用实验核数（本机用 1 核、4090 用 1 核，且设置节点白名单 `nodes` 到对应单节点）。

## 要做（详细）
1. **只读复核（先写一页）**：通读该分支 diff（`git diff master...feat/sched-handover-20261116 --stat` 约 23 个文件、+2703/−105；重点 `scheduler/native/{transport,worker}.py`、`scheduler/scripts/{run_remote,sched_ctl,handover,replace,check_handover,reload}.py`、`scheduler/tests/test_{durable,handover,handover_timing}.py`、`scheduler/README.md` 新增 89 行）。列出：已完成什么；提交说明与 README 里自述的限制与"未实现"项（逐条列）；有没有会改变**现有默认行为**的改动（必须不改变，除非显式开关/新入口）；有没有与当前 master 的 scheduler 改动冲突的地方。
2. **合并 master**：在该工作树里 `git merge master`（你可执行合并并提交，不 push、不动别的分支），解决冲突；保留两边功能（队列 `nodes` 白名单、`skip_blocked_head`、配置迁移后的 TOML 路径字段识别等）；合并后 scheduler 既有全套测试通过（先 `python3 -m pytest scheduler/tests -q`，记录数量；失败需区分"本分支引入"与"原本就失败"）。
3. **补完未实现部分**：
   a. **真实 SSH 验收**：在独立 run 目录用极小假任务（`sleep 30`），对本机之外的**真实远端节点 4090（`public-4090server`，按 `scheduler/nodes.conf` 的条目与现有 SSH 配置，只读取配置，不修改）**做：controller 被替换后任务不中断、按原 attempt 与 owner 租约认领、结果只登记一次、旧代次被拒绝；记录命令与证据。
   b. **真实 systemd cgroup 验收**：本机用 `systemd-run --user --scope`（与现有本机任务相同的资源隔离方式，参考 scheduler 里创建 scope 的现有代码并复用）验证本机任务由独立守护管理进程持有、controller 退出后任务不被清理、新 controller 重新认领、取消仍能清理整个 cgroup；用 `sleep` 假任务。
   c. **首次部署的限制**：README 明确"首次部署仍需等旧批次正常结束（旧 daemon 没有这些能力）"；补一份**部署步骤文档**（写进 `scheduler/README.md` 对应小节）：如何判断旧批次已空闲、如何用新代码启动、如何验证能力就绪（`check_handover.py`）；不执行部署。
   d. 阶段 4 的崩溃恢复：用独立 run 目录里**杀掉 controller 与 driver 进程**（只杀你自己启动的）验证恢复；记录。
4. **回归与规范**：新增/补充的代码先写失败测试（TDD）再实现；`python3 -m pytest scheduler/tests -q` 全部通过（数量写清）；不改变默认行为；文档中文；不用环境变量做开关（用配置或命令行参数）；不写 fallback，不变量违反直接报错。
5. 报告：复核结论（有无大问题，列出任何风险）、补了什么、验收证据（命令、日志位置）、与 master 的合并结果、**未验证项**、是否建议立即合入、合入对运行中 daemon 的影响分析（确认磁盘源码改动不影响已运行 daemon 的依据）。

## 规则
- 工作树 `.worktree/sched-handover-20261116`，分支 `feat/sched-handover-20261116`；只改此树；**不要碰正在运行的 scheduler、其队列、`scheduler/nodes.conf` 的现有改动、其他实验的 run 目录**；验收用的临时 run/state 目录放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/sched-handover-20261118/` 下；git 提交（合并提交、实现提交）由你在本分支内完成，不 push，不合入 master（我来合）。
- 验收任务一律只用假任务；节点资源占用要极小并在记录里声明；单步 30 分钟无进展停下汇报；不得 nohup/setsid/& 脱离进程（验收中必须启动的后台进程用完全部清理并核对无残留）。
- 报告追加到 iter/result.md 新章节「调度器热交接补完与验收」，写前重读、局部编辑；先结论后证据，写清未验证项。
