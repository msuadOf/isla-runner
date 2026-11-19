# 语义签收：区域合并利用率分支（深度默认不限、步数预算默认关闭）

## 目标
`perf/region-utilization-20261118@d9491ef9`（已并入 isarch@fc7cc763）把两个默认值改了：区域嵌套深度默认不限（原写死 16）、`path_merge.step_budget` 默认关闭（原 8192）。用户要求这是默认行为，合入前需 PMP=2 两输入 judge 语义签收：放宽后探索到的路径，judge 结果与已签收结果逐字段一致。两个延后候选（`defer_range_proofs`、`defer_ctor_checks`）默认关闭，签收时**保持关闭**。

## 做法（只跑实验，不改源码）
- 受测：`.worktree/isla-region-util-20261118`，HEAD `d9491ef9`（已提交），release 构建（独立 target，RUST_MIN_STACK=67108864、官方 Z3 5.4.0）；若现有二进制不是该提交构建则重建。
- 任务写法沿用 raw/owed-verify-20261118/（本机任务 + scheduler.conf/batch.json）：PMP=2、两份 r4 输入、defer/lazy/witness、不开 no_smt、T32、逐路径 30 秒、程序 900 秒、scheduler 外限 1000 秒、本机，scope 96 GiB；配置用**新结构** `[execution_limits.path_merge]`（字段映射见 result.md「配置统一迁移」），**不写 `max_merge_depth` 和 `step_budget`**（吃新默认）。另跑一份对照：显式 `max_merge_depth=16`、`step_budget=8192`（旧默认）同输入，用来区分差异来源。
- 比对：与 raw/owed-verify-20261118 已签收结果逐字段（接纳情况、唯一性、148 前态/147 后态寄存器、内存、终态、result、ret_val、isa_state；guard 编号按顺序对齐比赋值，复用其 analyse.py）。再核对新默认下实际最大区域深度。结论只写有限语义签收（窗口内探索，partial≠全域）。

## 规则
- 只读：不改源码/配置/模型，不提交 git；实验走 scheduler（本机），不指定 preston；本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「区域默认值语义签收」，原始数据 raw/region-defaults-signoff-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
