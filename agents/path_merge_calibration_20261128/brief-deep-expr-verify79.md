# 验收：deep-expr-iterative64 深层表达式迭代化（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-stack-overflow-20261201`，分支 `fix/stack-overflow-20261201`，HEAD `ede7a05d`。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。
- **构建目录**：`/var/tmp/codex-scratch/isla-stack-overflow-20261201/target`。
- **已有报告**：`codex-out/result-deep-expr-iterative64.md`。Astra 已完成实现：显式工作栈遍历、有限域算术图、标量守卫、枚举 ITE 相等。但它最后三个修复（`28a1a1c6`、`16034fc2`、`271aca49`）还没做合入验收。

本任务只做验收，不新增功能：

1. isla-lib 库单测，全部通过。
2. `make test-path-merge` 全矩阵，6–8 片并行，只构建一次，不得有 FAIL。
3. 冻结 SD/LOAD 跑 600 秒，与 isarch `1fcdba53` 同机同时对照，交 scheduler 执行，`-T 32`。对比墙钟、CPU、峰值 RSS 和完成性，不能明显变慢。
4. 以上有失败的：
   - 本分支引起的，小修后重跑；
   - 修不动的，写清原因后停下。
5. 把验收结果追加到 `codex-out/result-deep-expr-iterative64.md` 的结论部分，中文，先写结论。
6. 报告中列出仍保留递归的位置（`path_cache/expr.rs:478、899` 等），作为后续事项；本任务不做这部分。
