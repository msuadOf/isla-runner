# 简报：add_to_TLB 里 sail_ones@1 → zeros(shift) 的 solver_unknown（续 fd-project2）

上一轮结果：已合入 isarch（merge 自 perf/finite-project2-20261123，提交 456d6dcd）。切片边界已降到秒级；七个 LOAD 长根都走完第五次 PMP 扫描，随后全部在 `add_to_TLB` 构造 `levelMask` 时被拒绝：`sail_ones@1` 内部 `zeros(shift)` 记录 `solver_unknown`。成功汇合 0 根。证据见 result-fd-project2.md。

目标：让这一处不再产生 solver_unknown（做通用的有限域/位向量推导，不加步数/嵌套限制，不屏蔽，不改模型）。
路径：
1. 新建分支 perf/ones-shift-20261123（工作树 .worktree/isla-ones-shift-20261123，基于 isarch 当前 HEAD）。
2. 先看上次 zeros@0 的修复（提交 01849c22 按当前臂层号重算守卫）作参照；用 gdb/日志或已有 artifacts 定位 shift 的符号来源（由 level 派生，应落在有限域 {…}），弄清是哪一步判定 Unknown（长度候选推导、有限域上界、还是 Z3 超时）。
3. 先写红测试（小夹具复现 zeros(shift)/ones 的 shift 由 level 经 ITE/乘法得出），再修；老实现与新实现做等价对照。
4. 用 LOAD 600 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB）验证：七根不再因此拒绝；报告它们之后的下一个阻塞或汇合情况。
规矩：中文；cargo fmt；输出放数据盘；不跑 cargo 的重活以外不留脱离进程；Codex 不自己 commit，改动留工作树；结果写 result-ones-shift.md（先结论后例子）。回合内等 scheduler 结果再结束，不要中途结束回合。
