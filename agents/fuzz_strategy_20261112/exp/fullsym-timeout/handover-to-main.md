# 全符号 LOAD/STORE 超时攻坚：移交给主 Agent（2026-11-16，用户决定）

用户分工：全符号 LOAD/STORE 的生成与超时攻坚移交主 Agent（T1 话题）负责；T2 话题专注“反馈引导 fuzz 的消融实验”和“loop 相关探索”。以下是移交时的完整现状。

## 一句话现状
全符号 LOAD/STORE（现行基础配置 `isla/configs/riscv64_xiangshan_fullsym.toml`，PMP64/32/10、非对齐、九段 PMA）在 path merging 下仍跑不完（9 小时+）。用户明确：**全符号化是目标，不能关特性、减条目、改模型写法；只能靠 Isla 通用机制（path merging 等）降拒绝率、降每次尝试成本，语义完全保持。** 问题性质：循环次数由配置常量界定（可穷尽的 DAG），属 path merging 能解决的一类。

## 已有结论（证据在 iter/result.md、fable-advice.md、advice-brief.md）
- 成本：94.57% 已结束根区域成本是 `step_budget` 失败；热点 `pmpCheck@76` 约 53.8%，其余 `pt_walk@157/210/226`。8192 步预算只够 pmpCheck 的 64 轮循环走完约 13 轮（每轮约 626 步、75 次查询）；一次失败约 985 次 SMT 查询（分支可行性 355、其他布尔恒值证明 353、臂收尾/兜底 277）。
- 失败的优化（成功合并/终态未过门，不要再做同类）：undo、A（失败记忆）、B（短预算）、C（证明复用）、D（合取包含）、E（延迟分支可行性）。
- 配置二分只作诊断：符号 PMP 是主因，非对齐放大（不是解决手段）。
- Fable 顾问意见（推断，非实测）：首推**轮次边界分段合并**（预算耗尽时在回边处切一刀，已到出口的分支合并，未走完的当普通路径继续，下一段重新拿预算）；其次**查询去重**（比较原语的双侧 SAT 结论传给跳转、臂收尾按“已知可满足”跳过）；E 搁置。先补测量：按轮号记累计 SMT 秒、失败起始轮号分布。

## 正在跑的 Codex（都用仓库自带 `tools/codex-companion/`，经 `scripts/codex_guard.py`）
| 路 | job id | 会话（thread） | 日志 | 工作树 / 分支 |
| --- | --- | --- | --- | --- |
| 主线：轮次边界分段合并 | task-mwj0qwf4-nwrsjh | 01a1e2e2-2307-76f3-9c6b-32dca1c2fb0f | iter/codex.log | `.worktree/isla-timeout-iter-segment`（`fix/fullsym-loop-segment-20261116`）及 `-segment-profile` |
| 并行：SMT 查询去重 | task-mwj3pyt0-noytxy | 01a1e3d5-0d1a-76c2-9707-977a7075abde | codex-dedup.log | `.worktree/isla-timeout-iter-dedup`（`fix/fullsym-iter-dedup-20261116`） |
简报：`brief-iter.md`（含“目标约束”“问题性质”）、`brief-dedup.md`。交付：`iter/result.md`、`iter-dedup-result.md`。看/控制：`node tools/codex-companion/scripts/codex-companion.mjs status --json | steer <job-id> "…" | cancel <job-id>`；查 scheduler 探针：`python3 scripts/sched_probes.py`。用法见 `.claude/skills/use-codex/SKILL.md`。
- 这两个 Codex 的 guard 是前一个会话（T2）的 Claude 后台命令；Codex 任务本身在托管 app-server 上，不依赖那个会话；接手后用 `status`/`steer`/`cancel` 控制即可，需要时用 `codex_guard.py` 重新续接（会话报 “active writer” 时对该会话 `thread/fork` 再续）。
- 旧的探索分支/工作树（iter-undo/proof/subset/defer/memory/probe/query 等）是已失败候选或诊断用，未合入，需要时清理（先确认 scheduler 队列未引用）。主分支 `fix/fullsym-timeout-20261115@9b182bdd`（内存分账）未合并。

## 规矩（已写入 AGENTS.md「实验规矩」）
- 定位问题的实验：10、20 分钟起步（程序限时 10–20m，外限只多 5–8 分钟），不够再 30、40 分钟，已证有效才 60 分钟以上，最长 2 小时；数据够就提前取消。探针一律 `-T 32`，对照时基线与候选同一个 `-T`。
- 节点：少放 preston，多放 4090；需要钉就 `nodes:["public-4090server"]`。
- 评判门槛：pmpCheck 区域能完整合并的比例（走完 64 轮的区域数/尝试数）显著上升，每次 pmpCheck 调用吐出的路径数下降，且成功合并/终态不降；语义用既有 judge 小规模检查。

## 重要教训（scheduler daemon）
共享 daemon 必须带 `--continue-on-timeout --continue-on-error` 启动，否则任何一个任务启动失败（如漏了输入链接）都会触发**全局停止并取消所有人的在途任务**。2026-11-16 18:19 因我重启时漏了这两个参数，消融正式实验被连带取消（已重新提交）。当前 daemon 正在“排空后重启”以带上这两个参数（等待脚本在跑，见状态）。提交队列项前请确认输入/目录齐全。

## 未决
- 用户需删除 `.worktree/isla-fullsym-diag-20261114`（3.3G，我这边被权限拦截）。
- 查询去重与分段合并两路都改了 Isla 通用代码，结果出来后要评审、决定是否合入 isla 主线；合入前别动配置、别砍语义。
