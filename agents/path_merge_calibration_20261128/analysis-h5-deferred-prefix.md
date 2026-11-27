# H5 在长跑配置下异常退出：根因（Claude，2026-11-28）

**现象。** 第 0 阶段的 H5（迭代次数随符号写宽变化的写循环）在长跑配置（`test/path-merge/long.toml`，含 `defer_exit_check`、`partial_commit_*`）下，B64、B129 的 recursive 和 flat 都异常退出（`SIGABRT`，线程栈耗尽）；通用缺省配置下两种合并模式都正常得到 1 条路径。

**复现条件。**
- 必须带 `--sequential-ram`（场景声明了 `sequential_ram = true`）；不带时直接运行能正常结束，这也是我第一次没复现的原因。
- 只在 debug 构建出现；release 构建同样参数正常结束，退出 0。
- 用测试运行器跑能稳定复现。

**调用栈**（gdb，debug 构建，`-T 2 --sequential-ram`）：
`advance_arm → run_loop_inner → primop::subrange → sym_bits::subrange → sym_bits::require → Solver::range_check_handled → defer_safety_check → defer_assertion → preceding_assertions（deferred_assertions.rs:236）→ Exp::map_var × 75 层以上`。

**根因：`preceding_assertions`（`isla-lib/src/smt/deferred_assertions.rs:228`）。** 每记一条延后义务都会：
1. 遍历事务里从 `event_start` 起的**全部**断言事件，拼成一条左深 `And` 链，再 `define_const` 成该义务的前缀。断言数为 n、义务数为 m 时，总工作量是 O(n·m)，每条前缀定义的深度是 O(n)。
2. 为判断断言是否引用出口约束变量，对每条断言调用 `map_var`。这会递归地**重建整棵表达式**，只为了做一次成员检查；断言本身越深，递归越深。

H5 的循环里，每轮都有写宽与切片的范围义务，断言和义务都随轮数增长，debug 的大栈帧先撑不住。release 本次未溢出只是余量够；O(n·m) 的工作和内存在真实 LOAD／STORE 的长根上同样存在（STORE 一个写根有 27 条延后义务）。

**修法（精确等价，交 Codex 实现）：**
1. 成员检查改为迭代遍历变量（复用现有的变量迭代接口，例如 `Exp::variables` 或已有的迭代式遍历），不重建表达式。
2. 前缀增量化：维护“截至第 k 个断言事件的前缀符号” `prefix_k = define_const(And(Var(prefix_{k-1}), a_k))`，以事件下标为键缓存。新义务只把上次之后新增的断言接上，前缀定义深度恒为 2，总工作量 O(n + m)。必须保持的不变量：
   - 被排除的“引用出口约束变量的断言”，判定要随 `exit_constraints` 的变化失效重算：缓存键带上出口约束集合的版本，或者集合变化时作废缓存；
   - 保存点回滚、提交时缓存随事件截断；
   - 每条义务的前缀在语义上与原实现逐条相同。
3. 测试：构造上千条断言与上百条义务的事务，断言前缀语义与原实现逐条等价（Z3 判等价），并在一个小线程栈（如 256 KiB）下运行不溢出；H5 场景在 debug 构建、长跑配置下 PASS。
