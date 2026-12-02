# 简报：表达式树遍历改为显式工作栈（续，sol high，2026-12-03）

这是一次代码重构任务：把 Rust 代码里按子节点递归的表达式树遍历改成用显式工作栈的循环，让很深的表达式也能稳定处理。上一会话已经做了大半，请从工作树现状接着做。

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-recursion94-20261203`，分支 `fix/recursion94-20261203`。上一会话的未完成改动已保存为提交 `800e357e`（wip），先 `git show --stat 800e357e` 看改了什么；中间产物在 `codex-out/rec94/`。
- **公共规则**：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建产物、临时文件、日志一律放本工作树内（`CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`），不用 `/tmp`、`/var/tmp`；需要跑长时间 cargo test 或 isarch 时交共享队列（home `scheduler/runtime/shared-20261203`，条目 id 以 `rec94-` 开头）。
- **原任务说明**：`agents/path_merge_calibration_20261128/brief-recursion94.md`（范围和验收以它为准）。

## 范围

把下列位置的树遍历改为工作栈循环（行号以 `dff5b8c7` 为准，需重新定位）：

1. `isla-lib/src/executor/path_cache/expr.rs`：缓存表达式转回核心表达式的两个 `From` 实现，以及缓存表达式类型的 `Clone`、`Debug`、`PartialEq`、Serde、`Drop`。
2. `isla-lib/src/executor/path_cache/validate.rs`：读回缓存时的校验遍历（上一会话发现的）。
3. `isla-lib/src/smt/smtlib.rs`：核心 `Exp` 的 `Debug`。
4. `isla-lib/src/primop_util.rs`、`isla-lib/src/ir.rs`：带守卫值的几个遍历函数。

## 要求

- 先有测试：每类构造 10,001 层的表达式，改前失败、改后通过；测试线程用默认栈大小。
- `Debug` 输出与原派生版逐字一致；Serde 格式不变，旧缓存文件能照常读回（golden 测试）。
- `Cargo.toml` 给 `serde_json` 加了 `raw_value` 特性：确认确实需要，不需要就去掉。
- 整理提交：把 wip 拆成按类别的正式提交（新提交，不 rebase、不改写历史；可以先 `git revert --no-commit 800e357e` 再分批提交，或在其上继续提交后用说明清楚的提交收尾）。说明用 `类型(英文模块): 中文描述`。
- 验收：isla-lib 全库、isla 库单测通过；`make -C <工作树> test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD（`output/frozen-v3-atomic-20261202/`）600 秒与 isarch 同机同时对照，不得变慢。
- 提交队列作业后在回合内等结果，不要结束回合去等。总时长上限 4 小时，单步 30 分钟没有进展就停下汇报。

## 报告

写到 `codex-out/result-recursion94.md`，中文，先写结论：改了哪些、留了哪些及理由，再写测试、证据和提交号。
