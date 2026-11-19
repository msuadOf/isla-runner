# 简报：无 SMT 串行长跑（LOAD 然后 STORE）

在 isla 子模块当前 `isarch` 头上建工作树 `.worktree/isla-nosmt-long2-20261119`（分支 `perf/nosmt-long2-20261119`）。用 release 构建，原 IR，全符号前态，无 SMT，本机 T32，不用 scheduler。

1. 先 LOAD，程序限时 2 小时、外限 2 小时 10 分钟，退出后看是否生成完整 DAG；再 STORE 同样。串行，不并行。
2. 每 30 分钟记录一次 RSS、区域根成功数、在途区域数到 `artifacts/progress.tsv`。
3. 结果写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节"无 SMT 长跑（合入后）"，先结论：是否完成、耗时、终态数、拒绝分布。
4. 启动前确认没有其他重实验在跑，用 `flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock` 包住运行。回合内等到结束；中途无进展 30 分钟以上则停下写报告。
规矩同 `brief-load-inflight.md`（中文、不留脱离进程、git 只提交工作树分支）。
