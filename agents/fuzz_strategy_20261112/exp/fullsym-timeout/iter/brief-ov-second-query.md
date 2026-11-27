# 简报：OV 合入后第二次 `lookup_TLB` 原生查询没提速的原因（只读分析）

背景：OV（符号下标向量写日志表示，[result-overlay-vector.md](result-overlay-vector.md)）把 LOAD 的向量 `DefineConst` 从 7,559 降到 414（18×），但同一冻结输入上第二次 `lookup_TLB` 原生查询耗时 8.25→9.74 秒，没有变快，原因没查清；Carbon 点子的原始动机正是这次查询（1.74→10.92 秒）。

目标：用现成数据和短复现回答“为什么向量定义变少了、查询却没变快”，给出下一步能让这类查询降一个量级的通用改法。

1. 读 OV 工作树 `.worktree/isla-overlay-vector-20261125` 的报告和 `artifacts/`，找到那次查询的 SMT 输入（或在复现脚本里重放）：对比 OV 前后查询断言的规模、`ite` 嵌套深度、数组/`store` 链长度、未解释函数个数。
2. 判断瓶颈是 Z3 内部（如 ite 链展开、`select` 在 `store` 链上的读、位向量范围）还是传入前的重写。必要时用 Z3 的 `-st` 统计或 `Z3_solver_get_statistics` 看冲突数、决策数、`mk-bool-var` 等。
3. 做 1–2 个最小对照实验（把等价但不同形的输入喂给同一个 Z3 版本）：例如写日志收口时机提前/推后、把读展开为 `ite` 链还是保留 `select`、先 `Z3_simplify` 再检查。本机 -T 16 足够，单次不超过 10 分钟。
4. 只提通用改法（不特化 TLB，不改 Sail 模型）。

规则：中文；只读代码与数据；不改仓库代码、不提交、不改 STATUS.md；输出放 /data1；磁盘卡住的命令直接重试；报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ov-second-query.md`，先结论后例子。
