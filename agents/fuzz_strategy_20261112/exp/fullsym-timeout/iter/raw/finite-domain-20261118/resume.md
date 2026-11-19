# 恢复检查点

- 恢复时分支 `perf/finite-domain-enum-20261118` 在 `966486b7` 且无修改。未发现已有同任务队列或结果。
- 源码、README、测试增量保存在指定 Isla 工作树。基线 HEAD 未变。发布候选构建为该树的 `target/official/release/isarch`。
- 发起批次见 `batch-local-first.json` 与 `batch-remote-120.json`。恢复应按任务 ID 查询共享控制器的 `queue-status.json`，已有 ID 不重复提交。
- 本机控制器 run 目录为 `.worktree/isla-ctor-unpack-20261118/output/ctor-unpack-20261118/scheduler`，4090 run 目录为 `raw/progress-metric-20261118/scheduler-4090`。
- 红测见 `red.log`，最终检查见 `test-*.log`、`cli-final.log`、`release-final.log`。固定 ITYPE 默认关闭样本已比对，各 41,513 字节，逐字节相同。

- 追加验证两条红测已复现并转绿。最终候选由 `release-addition.log` 定位；追加任务统一以 `finite_domain_20261118_add_` 命名。原 12 个任务已结束并确认。追加恢复时先核对 `local-queue-status.json` 和共享控制器实时记录；已提交 ID 不重复执行。

当前任务 20 项均确认退出。最终完整计数在 `metrics.json`，结论已写入共享 `result.md` 的「有限域符号量枚举」。
