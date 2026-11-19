# 只读评估：全符号 LOAD/STORE 的规模是否真的需要 32GiB 内存

只读咨询：不改任何文件、不跑 cargo/isarch、不提交；结论直接在最终消息里给出（我会转录）。先读 `.claude/skills/use-codex/SKILL.md`、`exp/fullsym-timeout/result.md`、`raw/` 下的运行记录与 RSS/诊断数据、`exp/fullsym-diag/impl-3d-result.md`、`exp/fullsym-diag/impl-3b-evidence` 里 3a 的 RSS 保护记录。中文，先结论后细节，白话。

## 背景
香山全符号基础配置下，LOAD 约 109 分钟、STORE 约 66 分钟后因 RSS/scope 超过 32GiB 被终止，没有 DAG。此前 3c 在旧场景下 LOAD 46 分钟、STORE 17 分钟能跑完。当前 T32、path merging、DAG-only。

## 要回答
1. 内存主要花在哪（按数据说，不要猜）：已有终态数、路径状态/SMT 上下文（每线程）、DAG/缓存节点数、事务模型缓存、diagnostics 等。能量化的给出数字，不能量化的写“缺数据”并指出缺哪项测量。
2. 这个规模是否本质上就要 32GiB：对照 3c 旧场景（能跑完时的峰值 RSS、终态数）估算全符号终态数/路径数，判断 32GiB 是“必须”还是“可通过通用手段压缩（如更早写盘、分片、降低每线程状态、缩小 T、释放死路径、增量落盘 DAG）”。
3. 给出 2～3 个按预期收益排序的通用降内存方向，每个写预期收益、风险、需要先补的测量。不得涉及 RISC-V 特例。
4. 是否值得放宽内存上限（机器实际内存多少、preston／4090 余量）而不是改代码，给出建议。

## 规则
只读；不留进程；看不清的就写看不清，不要编数字。
