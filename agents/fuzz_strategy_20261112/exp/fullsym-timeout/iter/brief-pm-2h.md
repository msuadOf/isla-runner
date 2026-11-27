# 简报：PM 分支（`perf/merge-complete-20261125@1ffb6e09`）整体 2 小时 LOAD 与 STORE 长跑（只跑实验）

目的：看 PM（路径汇合补完）能否在 2 小时内出完整 DAG；对比无 PM 的主线 2 小时结果（[result-long-2h-mainline-1126.md](result-long-2h-mainline-1126.md) 第二轮：LOAD 33／6、3 个 `vmem_read_addr@149` 根在途；STORE 141／23、仍剩 6 条路径）。工作树 `.worktree/isla-pm2h-20261126`（该分支的分离头）。

做法：`cargo build --release`；其余完全照 [brief-long2h-mainline.md](brief-long2h-mainline.md) 与主线第二轮的实参：`--timeout 7200s`（逐路径）、不用 `--on-path-timeout dead`、`--program-timeout 7200`、`-T 64`、外限 7500 秒，冻结 IR、场景相同，LOAD 放 4090、STORE 放本机（不指定 preston）。每 30 分钟记成功根、正常终态、RSS。

结论要回答：是否出完整 DAG；在途根与拒绝原因分布；StateEffect 拒绝是否清零；与主线并列；到限后 60 秒内是否发布。

规则：中文；只读，不改代码、不提交、不改 STATUS.md；输出放 /data1；长任务交 scheduler 并在本回合内等到结果（期间用 scheduler 状态轮询，不要提前结束回合）；报告写 `result-pm-2h-1126.md`，先结论后例子。
