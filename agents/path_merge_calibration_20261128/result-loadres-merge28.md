# 活动惰性作用域守卫复用交付

**私有分支 `perf/loadres-merge28-20261130` 的头为 `68abac84`，可从当前 isarch `89b0135e` 快进。** 分支只有一个功能提交。回归测试在两个子进程中分别开启和关闭惰性作用域，覆盖正反守卫、嵌套臂、提交、回滚及 `with_transaction_condition`。路径合并矩阵定向复跑后 **1,308 格逐格一致，1,296 PASS、12 TODO**。完整库测试 **1,582 项单测通过**，集成测试和文档测试也通过。 [矩阵逐格对照][comparison] · [库测试][lib]

生产改动沿用 `256e098e` 的实现，留在 `check_sat_with_strategy` 的延迟布尔证明分支。只有查询目标的原生否定与活动惰性作用域中某一冻结守卫的 AST 完全相同，才直接判为 `Unsat`。守卫随作用域退出、提交或回滚弹出。这段逻辑只有一个调用点，保留内联可以直接看到判定条件和后续有限域路径。

## 验证证据

- 子进程各自配置进程级 `RegionOptions`，两侧都关闭 `finite_domain_enumeration`。开启时，重算的余数使用新符号，仍能得到同一对齐条件的具体布尔值。较新的内层守卫与对齐无关，外层守卫仍可命中。关闭时、提交或回滚后、临时条件退出后，重算结果保留为符号值。每次重算均检查原生求解次数为 0。在 `79d97c83` 上移除快路时，红测在首个正臂得到符号值，而预期为 `Bool(true)`。 [红测][red]
- 在交付头运行 `cargo test -p isla-lib -- --skip i128_to_i64`，单测 1,582 通过、27 忽略、3 筛除，退出码为 0。`cargo fmt` 已运行，变基后的 `cargo fmt --check`、`git diff --check` 均通过。 [库测试][lib]
- 从工作树的上层入口运行 `make -C isla -j4 test-path-merge`，覆盖 B64／B129、缺省／长跑、关闭合并／递归／平面三种模式。基线复用合入前 `fc9ebfbe` 的完整矩阵，Git 确认它与 `89b0135e` 的源码树相同。逐格核对全部字段，包括路径数、能力判据和原生 Z3 查询计数。12 格诊断只需统一源码路径的工作树前缀，文件名和行号均保留。候选和基线使用 Sail 0.20.1 与 Z3 `d6c9b4fbb`。 [基线版本][baseline] · [矩阵日志][matrix-log] · [场景结果][matrix] · [逐格对照][comparison]
- 首跑 `B13-loop-early-store-return` 的 B129 长跑关闭合并格在 `isla-property129` 的 30 秒外限到期，同组两个合并格因此也记为 FAIL。保持原参数，按 `PATH_MERGE_FILTER=^B13-loop-early-store-return$` 复跑，场景的 12 格全部通过并与基线一致。最终比对只用复跑结果替换首跑受影响的 3 格。 [首跑对照][first-comparison] · [定向复跑][retry-log]
- 验证由本机 scheduler 执行。变基前第一次完整验证在 controller 启动阶段以 125 退出，未派发任务。变基后完成库测试和全矩阵，随后完成定向复跑。库测试、全矩阵和复跑的调度外限分别为 900、1,800 和 240 秒，各场景命令仍用 30 秒外限。 [启动记录][startup] · [完整验证终态][jobs] · [复跑终态][retry-jobs]

工作树为 `.worktree/isla-loadres-merge28-20261130`。`isarch...perf/loadres-merge28-20261130` 的两侧独有提交数为 `0 / 1`。按简报交付私有分支，由 Claude 执行 `--no-ff` 合入。

[red]: ../../output/loadres-merge28-20261130/lib-red.log
[lib]: ../../output/loadres-merge28-20261130/lib.log
[baseline]: ../../output/loadres-merge28-20261130/baseline-provenance.json
[matrix-log]: ../../output/loadres-merge28-20261130/matrix.log
[matrix]: ../../output/loadres-merge28-20261130/candidate/results.json
[comparison]: ../../output/loadres-merge28-20261130/matrix-comparison.json
[first-comparison]: ../../output/loadres-merge28-20261130/matrix-first-comparison.json
[retry-log]: ../../output/loadres-merge28-20261130/matrix-retry.log
[startup]: ../../output/loadres-merge28-20261130/scheduler-verification.log
[jobs]: ../../output/loadres-merge28-20261130/scheduler-final/results.jsonl
[retry-jobs]: ../../output/loadres-merge28-20261130/scheduler-retry/results.jsonl
