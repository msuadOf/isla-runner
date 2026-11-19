# 内存分账 + 最终提交版本 64GiB 复验（接续超时攻坚）

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`、`exp/fullsym-timeout/result.md`、`exp/fullsym-timeout/mem-eval-result.md`、`exp/fullsym-timeout/status.md`。中文，先结论后细节，白话。

## 背景
工作树 `.worktree/isla-timeout-20261115`，分支 `fix/fullsym-timeout-20261115`，提交 `11bc6c2b`（终态查询 panic 改丢弃计数、提交后模型复用及失效）。全符号 LOAD/STORE 在 32GiB 限制下分别 109/66 分钟被终止，无 DAG。评估结论：32GiB 只是当前实现的实测边界，各部分占用缺数据；本机总内存 247GiB、可用约 205GiB。用户要求**不降低性能**（不降 T、不落盘换内存）。

## 任务
1. **补通用内存分账**（flag 控制，关闭零开销，不得出现 RISC-V 具体名）：周期快照输出活动任务数、排队任务数及其执行帧/检查点估算字节、已完成终态保留字节、保存点深度与表容量、模型缓存数量。加单测。
2. **最终提交版本复验**：基础配置 `isla/configs/riscv64_xiangshan_fullsym.toml`、原 `exp/cache/inputs/rv64d.ir`（不用新非对齐 IR）、T32、path merging、DAG-only、merge diagnostics，各跑全符号 LOAD、STORE 一次；**只在本机、单任务内存上限 64GiB**；远端不提高上限。走 scheduler append_queue（全局唯一 id，外限 2 小时），回合内轮询到出结果，不留脱离进程。本机消融实验也在跑，不要影响它（不杀其进程、不占满内存）。
3. 无论跑完与否，如实写清：停在哪、RSS 峰值、内存分账各部分占多少、耗时。跑不完不要自行换方案。
4. 评审只限本次改动，问题当轮修。

## 交付
提交到同分支（不 merge、不 push）；在 `exp/fullsym-timeout/result.md` 顶部追加白话结论，注明这是最终提交版本的复验。

## 硬性规则
不得留下脱离会话的进程（nohup、setsid、&、自写等待脚本）；节点调度全交给 scheduler；输出放数据盘；单步 30 分钟无进展停下汇报；不要过度测试，不为核对算哈希。
