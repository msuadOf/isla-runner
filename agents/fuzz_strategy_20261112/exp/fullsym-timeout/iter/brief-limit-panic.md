# 简报：逐路径时限和 Z3 超时一律 panic 退出（开发阶段缺省），不再静默丢路径

## 用户的明确要求（2026-11-21）
开发和排查阶段，**单条路径达到逐路径时间限制**或**Z3 对一个问题超时／返回 unknown**，都代表 isarch 执行失败，必须 **panic 并以非零状态退出**，附带能定位问题的诊断；**不许静默放弃该路径**。目前缺省是“路径作废（dead）并最终返回 66”，这在排查时会掩盖缺口（long8 有 73 条、long9 有 84 条路径这样被放弃，DAG 实际不完整）。

## 现状线索（请先自己核对源码再动手）
- `result.md` 章节“求解器超时：路径直接 dead”（约 12227 行）：缺省 `[execution_limits.solver] on_unknown = "dead"`，CLI `--solver-on-unknown=dead|error`，另有 `error` 模式“遇到真实失败后停止探索，按旧错误码非零退出”。逐路径记录了 IR 函数、PC、Sail 位置、用途、耗时、限额。
- 逐路径时限（实验里设为 1,200 秒）到点后，路径被记为“最终逐路径到限”（日志里的 `timeout_final_sites`、`path_account_events`、`terminal_log_counts`），探索继续，其他路径照常跑。请在源码里找到这个机制（`isla-lib/src/executor.rs` 及相关）和退出码处理（scheduler 侧也有分类，见 `scheduler/`）。
- 区域合并里的区域尝试超时、`solver_unknown`（日志的 `ARM_UNSUPPORTED_SNAPSHOT`、`root_outcomes`）是**区域退回普通分叉**，没有丢路径，**本任务不改它们的行为**，只在报告里列清它们和“路径丢弃”的区别。

## 要做的
1. 新增（或改造）配置：`[execution_limits.solver] on_unknown` 增加 `panic` 取值并作为**缺省**；`panic` 下遇到“路径边界处的真实 Z3 Unknown／线程中断超时”时 `panic!`，信息含 IR 函数、PC、Sail 位置、用途、耗时、限额、当前路径深度。原 `error` 模式合并进 `panic`（不留旧字段兼容：遇到旧值 `error` 报配置错误并说明改用 `panic`）。保留 `dead` 作为显式选择，用于需要容忍丢路径的场景。CLI `--solver-on-unknown=panic|dead` 同步。
2. 逐路径时限到点：缺省同样 `panic!`（诊断同上），新增显式配置项允许切回“放弃该路径并记录”。找准“时限”的现有配置名并沿用，不新造重复项。
3. 无 SMT 路径与有 SMT 路径共用同一份逻辑；递归与平铺区域同一份代码；不用环境变量；配置走 TOML／CLI。
4. scheduler／采集器：panic 退出要被归为 `error`（不是 partial、不是 completed），并保留 panic 信息到结果 JSON。核对 `scheduler/` 里 66 的分类逻辑是否需要同步。
5. 文档：`specs/isarch-cli.md`、README 里相关缺省说明、`STATUS.md`／`specs/TODOs.md` 的缺省说明同步。

## 约束与验证
- TDD：先写红灯测试（`isla-lib/src/executor/tests/` 里“路径策略”相关测试，含：普通分支一侧 Unknown 时 panic；两侧都 Unknown；区域内死臂；逐路径时限到点；`dead` 显式选择仍旧；旧值 `error` 被拒绝）。
- 验证：`cargo fmt --all`；`cargo test -p isla-lib --lib`、`cargo test -p isla-lib --tests`、`cargo test -p isla --lib` 全部 0 失败；`python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug` 退出 0 且无新增 FAIL／XPASS；既有依赖旧缺省 `dead` 的测试和场景需要显式写 `on_unknown="dead"`，并在报告里列出改了哪些。
- 工作树 `.worktree/isla-limit-panic-20261121`，分支 `fix/limit-panic-20261121`，基于 Isla 当前 `isarch`。cargo 用 `-j 4` 以内。**本机正在跑 long10，占大量内存：不要跑全符号 LOAD 或其他大内存 isarch 任务，只做编译和小测试。**
- git 写操作只在你的分支（`git add` 指定文件，不 `commit -a`，不 push），合并由 Claude 做；不留脱离进程；中文。

## 汇报
`result.md` 追加“逐路径时限与 Z3 超时 panic”一节：先结论后例子，写清缺省怎么变、哪些行为没变、改了哪些既有测试。
