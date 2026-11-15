# 全符号 LOAD/STORE clause 超时攻坚

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`、`exp/fullsym-plat/result.md`、`exp/fullsym-diag/impl-3d-result.md`、`exp/pma-target/semantics.md`。中文，先结论后细节，白话。

## 目标
让基础配置 `isla/configs/riscv64_xiangshan_fullsym.toml`（香山全符号，非对齐开启）下的 LOAD、STORE clause 能在合理时间内跑完，不再超时/panic。

## 已知卡点
1. PMP 检查（pmpCheck@76）撞 step_budget。
2. 非对齐终态 SC/CheckSat 求解 60s 超时，在 `isla/src/isarch/exec.rs:2010` panic；应改为：丢弃该路径并计数（诊断输出可见），不 panic。
3. 通用合并剩余拒绝（region_escaped、step_budget、pt_walk init_mismatch）见 impl-4 简报思路。

## 原则
- Isla 通用：代码/日志/测试不出现 RISC-V 具体名（模型相关发现单列"模型侧建议"）；不改 Sail 已实现的标准行为。
- 先用诊断数据定最大耗时块再改，不盲优化；保护性拒绝不放宽。
- 工作在新独立工作树 `.worktree/isla-timeout-20261115`（isla 从当前主线起），独立 CARGO_TARGET_DIR；不动其他工作树、T1 运行目录、`.worktree/atomic-20261115`。
- 本机 CPU 与消融实验共用：长跑走 scheduler append_queue（全局唯一 id），回合内等结果，不留脱离进程；不过度测试，不为核对算哈希。
- 遵循 TDD、cargo fmt、中文注释。

## 步骤
1. 在基础配置上跑 LOAD/STORE，定位耗时与失败构成（可用 --merge-diagnostics）。
2. 修 panic→丢弃并计数；再按数据攻最大一块（PMP 步数预算、查询复用等通用手段）。
3. 重跑对比；语义用 judge 小规模检查（≥6 份）。
4. 评审只限本次改动，发现问题当轮修。

## 交付
不 push、不 merge；提交到分支后在 `exp/fullsym-timeout/result.md` 顶部写白话结论（是否跑完、耗时、改了什么、遗留与模型侧建议）。

## 硬性规则（use-codex 规矩）
- 不得留下脱离会话的进程（nohup、setsid、&、自写排队/等待脚本）。长任务交给 scheduler 的 append_queue 提交，在本回合内轮询状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息写明还有哪些进程在跑、结果写到哪。
- 节点往哪台派全交给 scheduler，不自己写调度逻辑。
- 输出放数据盘；git 写操作（提交到本任务分支除外）不做；单步 30 分钟无进展就停下汇报；汇报先结论后例子，白话。
