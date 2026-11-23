# 简报：事务断言重译的缓存（表达式翻译／化简热点）

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-engine-profile.md`（已完成的剖析，事实以它为准）。要点：整场 LOAD 的长尾根在带诊断的局部轮次里，`Ast::simplify` 44.01%、`Solver::translate_exp` 35.29%、解释器 18.11%，保存点与 `LocalFrame::clone` 都不是热点；每个活动根持有约 27 MiB 缓冲事件、9.4 MiB 事件守卫、26–28 层保存点；`transaction_assertions` 在实际查询时遍历 `transaction_events` 并逐项 `translate_exp`，重译全部尚未发布的断言。`lazy_z3_scope=true`，`replay_assert` 近零。

## 目标
减少 `translate_exp`／`Ast::simplify` 的重复工作，不改变任何语义（模型引用、回滚、trace 顺序、DAG 与 judge 结果）。

## 工作区
`.worktree/isla-translate-cache-20261122`（分支 `perf/translate-cache-20261122`，起点 isla `isarch` 当前 HEAD）。只在这里改；git 写操作由 Claude 做。不要碰 `executor/region_merge.rs`、`region_engine.rs`（另一个任务正在改）。

## 做法（按顺序，每步先量后改）
1. 读 `isla-lib/src/smt/transaction.rs` 的 `transaction_assertions`、`start_transaction_with_guard`、`rollback_transaction`，`smt.rs` 的 `translate_exp`、`Ast::simplify` 调用点。弄清：同一事务内同一未变更事件前缀会被重复翻译几次（每次查询一次？每次 `check_sat` 一次？）；翻译结果依赖什么（声明版本、guard、Z3 context）。把结论写入 `result-translate-cache.md` 的设计一节。
2. 先加只读计数（仅在已有统计开关下启用，零默认开销，不新增 env 变量）：每次 `transaction_assertions` 翻译的事件数、命中可复用前缀的事件数、`translate_exp` 的表达式节点数分布。TDD：写测试固定"事务内连续两次查询，第二次应复用第一次已翻译的前缀"的预期（先红）。
3. 实现候选1：在事务查询边界缓存"未变更事件前缀已翻译（及化简）的 AST"，只翻译新增后缀或守卫变化的部分。失效边界：事务回滚、声明重绑、guard 改写、跨 solver Context 不得复用裸 AST（缓存挂在 Solver/事务上，随事务释放）。若第 1 步证明重复翻译并不存在（例如已缓存），如实写明并停止，改查 `simplify` 的重复调用来源。
4. 候选3（若候选1之后 `translate_exp`/`simplify` 仍是主热点）：事务内对合并后反复出现的 `Exp` 做结构化翻译缓存，限定同一 solver context 与同一声明版本。
5. 不做“区域深度或缓冲大小上限”（用户原则：默认不限制探索）。

## 验证
- 单元测试：`cargo fmt`；只跑相关测试（`cargo test -p isla-lib transaction`、`smt`、`region`、`merge_diagnostics`），不跑全量。缓存前后同一输入的查询结果与终态必须相同（用现有测试夹具比较）。
- 探针（探索性，预算从小到大）：release 构建后，把 `.worktree/isla-slice-enum-20261122/artifacts-engine-profile-600s-t64-20261122/` 里的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md`、`rv64d.ir`（符号链接）复制到新目录，`isarch.bin` 换成你新构建的二进制并用自包含环境（`ISLA_DIAG_SELF_CONTAINED=1 ISLA_DIAG_BINARY=isarch.bin`）；先跑 **180 秒 `-T 64`**（task 的 cores 64），与剖析的基线同口径对比：局部逐轮成本计数器中 translate/simplify 占比、14 个根的在途区域数与保存点深度、root success、normal 终态数、峰值 RSS。看不到差别再放宽到 600 秒，不要更长。task 的可执行文件写绝对路径（如 `/usr/bin/env`）；`scheduler/runtime/daemon/run/resource-limits.json` 的 `jobs` 里给每个新 id 加 `rss_limit_bytes` 68719476736；节点固定 `public-Super-Server`；队列 id 唯一；`python3 scheduler/scripts/append_queue.py --batch` 提交，本回合内轮询 `results.jsonl`。本机已有其他 Codex 任务的探针时先等候，不要并行抢核。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；汇报先结论后例子；结果写入 `result-translate-cache.md`。
