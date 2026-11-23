# 简报：给延后模式的"首个未判定查询"加关联诊断（不改求解语义）

## 背景

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-sites.md`（上一轮只读调查）。核心问题：long11 B-retry 里被拒的根区域累计浪费 13,721 秒，其中 `pt_walk` 根站点 pc167/220/236 占 61%；区域内部的强制查询（`general`／`model_or_general`）在延后模式下直接返回 Unknown 导致拒绝（`isla/isla-lib/src/smt.rs:3458`、`:3630`、`:3766`；记录入口 `smt/deferred_assertions.rs:60 note_deferred_mandatory_query` → `executor/stats/merge_diagnostics.rs:722 record_deferred_query`）。但现有日志无法把"被拦的查询"唯一关联到"最终拒绝的根区域"，所以无法判断改哪里能省时间。本任务只补诊断，**不改任何求解或合并语义**。

## 工作区

使用 Claude 已建好的独立工作树 `.worktree/isla-diag-20261122`（分支 `perf/unknown-diag-20261122`，起点 isla `017fd324`）。只在这里改；不动主 `isla/` 工作树，不动其他 `.worktree`。git 写操作（add/commit/merge）由 Claude 做，你只改文件。

## 要实现

1. **关联信息**：在根区域尝试（attempt）的上下文里记录该区域内"第一个返回 Unknown 的强制查询"的：类别（`general`／`model_or_general`／`range_proof`／其他）、`SourceLoc`、当前函数名与 pc、嵌套深度。起点：`merge_diagnostics.rs` 里已有 `ATTEMPTS` 线程局部栈和 `attempt.root`（见 `propagated()` 一带，约 740 行）；`record_deferred_query` 当前只累计计数，请同时把"首个"信息挂到栈顶 attempt 的根上（仅 `enabled()` 时，保持零开销）。
2. **输出**：在 `merge_root_end`（`merge_diagnostics.rs:645` 一带的 JSON）里新增字段 `first_unknown`：`{purpose, location, function, pc, depth}`，在该根被拒绝且原因为 solver_unknown 时填写，其他情况为 null。同时在 `region_deferred_exit` 的诊断（`smt/deferred_assertions.rs:43` 附近）里加根 `attempt` id，便于连接。字段新增，旧字段不动，schema 号若有约定则按其约定（先读 `merge_diagnostics_tests.rs` 看现有断言方式）。
3. **来源计数**：在 `summary` 能看到的统计里（沿用现有 `merge_timing_site` 或 `blocked_queries` 的输出方式，先读代码选最贴合的），按 `(根站点 function/pc, first_unknown.purpose, first_unknown.location)` 汇总被拒绝根的次数与根墙钟，便于直接排出"哪个位置浪费最多"。

## 约束与禁止

- 不得改变 Unknown 的返回、拒绝与回退行为；开关关闭时（`!enabled()`）零额外开销，不得新增 env 变量作配置，复用现有 `--merge-diagnostics` 开关。
- 复用现有结构（`ATTEMPTS`、`emit`、`json!`），不新造并行机制；代码和注释用中文；变量名遵循既有风格；新增未用变量不加下划线。
- TDD：先在 `merge_diagnostics_tests.rs`（或同目录既有测试文件）写测试，构造一个延后区域内先触发 `general` 查询再被拒绝的最小场景，断言 `merge_root_end.first_unknown` 的内容；再写实现。参照 `merge_diagnostics_tests.rs:221` 一带现有断言风格。
- `cargo fmt`；只跑与本改动相关的测试（`cargo test -p isla-lib merge_diagnostics`），不要跑全量。

## 探针（验证诊断能用，短时间预算）

用 long11 的同一套命令和场景：`.worktree/isla-long11-20261121/artifacts/B-retry/argv.txt`、`scenario-B-retry.toml`、`rv64d.ir`、`observe-z3.so`；二进制自己在新工作树里 `cargo build --release`（用 `--package isarch` 的现有方式，参考 `.worktree/isla-long11-20261121/artifacts/build-command.txt`）。**先只跑 10 分钟**：`--timeout 600s`（程序限时 600 秒，外限 720 秒），`-T 32`，缓存写 `--path-cache-format bin`，输出放 `.worktree/isla-diag-20261122/artifacts/probe/`，**不要写超过 5 GB 的缓存**（到时间就停）。提交走 scheduler（`remote-run` 技能的入口，本机优先；节点是否空闲交给 scheduler），Codex 在本回合内轮询到结果再汇报；不得留下脱离会话进程（不用 nohup、setsid、&）。

探针结束后从 `raw.log`/summary 统计 `first_unknown` 的分布（按根站点 pc 与 `purpose`/`location`），写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-diag.md`（中文，先结论后例子）：被拒根区域里，第一个未判定查询分别落在哪些 Sail 位置、什么类别，各自对应多少根墙钟。如果 10 分钟内没有出现足够的 solver_unknown 拒绝，如实写明，再放宽到 20 分钟重跑一次，不要更长。

## 硬性规则

中文；输出放数据盘（仓库内 `.worktree/isla-diag-20261122/` 下）；不删除任何文件；不要为核对算哈希；单步 30 分钟无进展就停下并写明卡点；不要过度测试。

## 汇报格式

先给结论（改了哪些文件、测试结果、探针里"首个未判定查询"的分布和最浪费的前 3 个位置），再给证据与例子。
