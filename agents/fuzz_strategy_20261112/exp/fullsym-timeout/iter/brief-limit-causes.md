# 简报：调查 73–84 条逐路径到限路径与 128 次 solver_unknown 根区域回退的原因（只读）

## 背景
带 SMT 的全符号 LOAD：long8（Isla `71626c6a`）有 73 条、long9 有 84 条“最终逐路径到限”的路径（每条跑满 1,200 秒被放弃，DAG 因此不完整）；long7 还记录 128 次根区域 `solver_unknown` 回退、12 次原生 Z3 超时回退（区域退回普通分叉，丢的是合并收益，路径本身没丢）。用户要求**查清原因**，方向是增强 path merge，不是调高时限。

数据（只读）：`.worktree/isla-long8-20261121/artifacts/A/`、`.worktree/isla-long9-20261121/artifacts/A/`（`summary.json` 的 `timeout_final_sites`、`z3_check_positions`、`root_outcomes`、`rejection_site_rows`；`raw.log` 里的 `[ARM_UNSUPPORTED_SNAPSHOT]`、逐路径到限诊断、`MERGE_STATS_SNAPSHOT`），以及 `result.md` 的 long7 长尾归因、smt-long3 查因 A／A2／C、long8／long9 各节。冻结 IR 与 scenario 在 long8 工作树的 artifacts 下。

## 要回答（每项给数据与源码位置，先结论后例子）
1. **逐路径到限的路径分类**：按站点（IR 函数:PC → Sail 文件:行）汇总（`pt_walk` 的 `:529 :237 :221 :180 :168`、`translateDataAddr:67`、`zeros:0`、`vmem_read_addr:277`、`checked_mem_read` 等），每类说明：这条路径在做什么、为什么跑 1,200 秒（是在等一次或几次 Z3？还是在 Isla 自己的枚举／合并／翻译里花时间？用日志里的“受保护 SMT 调用占时”区分；`result.md` 里 A2 一节提到旧账会少计，注意口径）、路径条件／符号表达式为什么大、有无反复求解同一守卫。
2. **solver_unknown 回退的原因**：`ARM_UNSUPPORTED_SNAPSHOT` 里 solver_unknown／timeout／union_payload 三类各自对应的函数与 branch_pc；这些“unknown”是 Isla 内部推迟查询的返回值（原生 Z3 调用数为 0）还是 Z3 真的没答出来；对应的 Sail 语句是什么、为什么这里合并需要判定而判不出（比如需要证明某个整数范围、某个标签、某个切片端点范围）。
3. **每类的改进方向**：能否用有限域／结构性判定／沿路径携带已证守卫／让合并更宽（而不是限制）解决；预计影响多少条；排序。
4. 如果需要实验验证某个假设，**现在不要跑**：本机正在跑 long10（占大量内存）。在报告里写出实验方案（命令、预算由小到大、判据），由 Claude 在 long10 结束后安排。可以读已有的 SMT2 导出和日志做冷重放分析，只限单线程小任务。

## 约束
- 只读代码和日志；**不改源码**；不跑 isarch。可写：`result.md` 末尾追加一节“逐路径到限与 solver_unknown 归因”，以及议题目录下新文件。
- 不留脱离进程；git 写操作由 Claude 做；中文；先结论后例子；单步 30 分钟无进展停下。
