# 基线回归核对：PMP 64 轮提交次数在新 isarch 上为何是 0

## 目标
两份数据口径不一致，需要确认新 isarch 基线有没有回归：
- 旧：`isarch@fe2c9e08`，LOAD/STORE 整条 clause 120 秒（defer＋lazy，T32，4090），**PMP 64 轮目标成功提交 32 次**（result.md「表达式化简与共享」采样表 LOAD 32／STORE 32，以及「整条 clause 运行」「延迟 Z3 作用域」）。
- 新：平铺合并第二轮报告（result.md「平铺合并第二轮」）里**递归策略**在 `fc7cc763` 之后的基线上 120 秒 LOAD/STORE "最远区域轮号 47/46、PMP64 提交 0"。
可能原因：口径不同（诊断字段/表的统计方式）、或配置迁移/无 SMT 合入/终态保存共享历史/配置默认值（例如预算默认）引入的真实回归。

## 做法（只跑实验，不改源码）
1. 只读：对比两处"PMP64 提交"口径：ast-simplify 报告（raw/ast-simplify-20261118/）里的"PMP 64 轮成功提交"来自哪个日志字段/事件，平铺报告里的 PMP64 提交来自哪个字段，写清是否同一定义。
2. 同输入同 T32 的两个二进制各跑 LOAD 一次，120 秒（程序 120 秒、包装 130 秒、scheduler 外限 150 秒），defer＋lazy＋witness，沿用 raw/ast-simplify-20261118/capture-batch.json 或 raw/whole-clause-20261117 任务写法：A = `isarch@fe2c9e08` 的已冻结构建（`.worktree/isla-verify-20261118` 的 target 里，或 raw/ast-simplify-20261118 复制的 `artifacts/isarch-baseline`）；B = 当前 isarch tip 的 release 构建（`.worktree/isla-ctor-unpack-20261118` 基线是 fc7cc763，已含新配置结构；B 用与其相同提交的构建，不含 ctor 候选开关打开）。A 用旧配置写法，B 用新结构 `[execution_limits.path_merge]`（字段映射见 result.md「配置统一迁移」），**其余语义设置逐项相同**，并核对两边 `step_budget` 实际值（新 isarch 默认 8192，旧一样 8192）。
3. 比较：PMP 64 轮提交次数（用同一口径）、最远轮号、`range_subset` 已返回次数与耗时、终态/分钟、RSS。若 B 比 A 明显差，二分定位引入点（提交粒度：配置迁移 ae8db4b3 / 无 SMT 与终态保存 fc7cc763 / 之前），用 30–60 秒小跑缩小，找到具体改动。

## 规则
- 只读运行，不改源码/配置/模型，不提交 git；可建临时副本配置。实验走 scheduler（4090 优先，不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，不自行改 -T；不过度测试。
- 报告追加到 iter/result.md 新章节「基线回归核对」，原始数据 raw/baseline-regress-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
