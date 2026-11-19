# translateAddr 调查计划

在 `.worktree/isla-translateaddr-20261119` 从 `c652949e` 建立 `perf/translateaddr-20261119`。沿用原 IR 和上一轮全符号 LOAD 配置，只迁移当前解析器已移除的键，保留模型异常过滤、match 失败过滤、有限域枚举和无 SMT。先跑 30 秒，外限 40 秒，本机 T32 串行。

定位时以 `translateAddr` 区域为外层边界，核对实际报错指令的操作数、符号定义及约束；修复前用最小样例复现。改动局限在通用执行器或表达式处理，依次复测首发错误及 PMP=2 的两份 judge 输入。judge 的逐路径限时至少 120 秒。证据与汇总写入同级 `result.md` 的「translateAddr 调查」，保留独立分支。
