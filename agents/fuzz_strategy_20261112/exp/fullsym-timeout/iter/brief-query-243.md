# 简报（Astra，只读调查＋短实验）：STORE 里 `vmem_utils.sail:243:9` 那笔 6926 秒的带假设检查是什么

## 依据
[result-long-1125b.md](result-long-1125b.md) STORE：查询日志最大耗时位置 `sys/vmem_utils.sail:243:9`，14 次 `Z3_solver_check_assumptions` 累计 25,195 秒，最长一笔 6926 秒；perf 里 63.65% 在带假设检查。LOAD 同期 `vmem_utils.sail:183:6` 3 次累计 1266 秒、最长 555 秒。
## 任务
1. 在 `.worktree/isla-long-1125b-20261125/artifacts/store/` 的日志与 manifest 中定位这些查询（路径条件规模、断言数、假设个数、是否有 dump），说明它们分别在检查什么（该行 Sail 语义：`assert(res == is_store_conditional(access))` 一带的分支可行性）。
2. 取最长的一两笔，若能导出 SMT 查询，用 Z3 不同策略做短实验（先 30 秒、1–2 分钟，再放宽）：简化后重查、拆分假设、加已知有限域上界、换 tactic；判断是求解器本身难（位向量乘/PMP/页表算术）还是路径条件里冗余冗长。
3. 结论要回答：能否在 Isla 通用层降低（如更早剪枝、分支可行性查询前先用已知域/语法判定、增量求解复用），给出数量级预期；不改 Sail 模型，不加专用旁路。
## 规则
只读调查与短实验，不改源码、不提交、不改 STATUS.md；不跑超过 30 分钟无进展的任务；长任务交 scheduler。中文；报告 result-query-243.md，先结论后例子。
