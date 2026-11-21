# 简报：把 isarch 合进 perf/loops-calls-20261119 并解冲突、验证

## 目标
`perf/loops-calls-20261119`（`.worktree/isla-loops-calls-20261119`，isla 仓库）是在旧 `isarch@92945c96` 上做的：被调函数写寄存器（B8）、不等次循环（B10）、捕获异常（B12）、B11 错误叶。此后 isla `isarch` 已合入 JoinPlan（`join_plan`/`join_terms.rs`/`merge_terms.rs`，汇合先在只读计划中确定分组，再一次构造）、旧审计移植（逐根诊断 `diagnostics::note_failure_phase`、线性化策略、见证随机化）、可回滚内存写汇合、Z3 链接修复。现在 `git merge isarch` 进该分支有冲突。你的任务：在该工作树里把当前 `isarch` 头合进去，保持两边语义，解决冲突，验证后提交，Claude 之后会把该分支 `--ff-only` 合回 isarch。

## 步骤
1. 在 `.worktree/isla-loops-calls-20261119` 中 `git merge isarch`（merge，不 rebase）。冲突文件：`isla-lib/src/executor/region_engine.rs`（3 处）、`isla-lib/src/executor/region_merge.rs`（1 处）、`src/property/paths.rs`（3 处）、`src/property129.rs`（1 处）、`test/path-merge/run_scenarios.py`（2 处）。
2. 解冲突的原则：
   - JoinPlan 的契约保持：规划阶段无真实 SMT 查询、无符号登记、无事件发布；构造阶段对批准的分组恰好一次。通过 `MergeTerms` trait（`primop_util/merge_terms.rs`）定义/声明符号，不要在规划阶段直接用 `Solver`。
   - loops-calls 新增的能力（被调函数寄存器写的汇合、不等次循环出口、捕获异常的共同后继、`arm_error_leaf` 缺省等）要接到 JoinPlan 的计划/构造两段上，而不是绕过计划；若某项在计划中难以表达，写明原因并保持该分支原有行为，不删功能。
   - 诊断：isarch 的 `diagnostics::note_failure_phase` 等逐根诊断保留。
   - 配置布局不兼容旧字段；所有探索限制默认不限；不用环境变量做配置。
3. 禁止：不改 Sail 标准行为；不加 RISC-V/函数名/PC 特判；不为过测试关掉合并能力；不 `git commit -a` 以外的……（用 `git add` 指定文件）；不 push。
4. 验证（本机，`-T 2` 即可；Z3 已由构建固定为官方 5.4，直接运行无需 LD_PRELOAD）：
   - `cargo fmt --all`，`cargo build --locked --release --bin isarch` 通过。
   - `cargo test --locked -p isla-lib --lib` 全量 0 失败（当前 isarch 基线 1218 通过、20 忽略）。
   - `python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug`：入口退出 0，无 FAIL/XPASS；B8、B10、B12 应为 1 条，B11 按原报告；与 isarch 基线（A1–H2 除 loops-calls 范围外全 PASS）无新增偏差。
   - `ruby test/run_tests.rb --property-filter '^nested_merge_' --property-bin-dir target/debug` 通过。
   - 语义签收：PMP=2 judge（沿用 result.md「PMP=2 语义签收」同一输入与口径，原 rv64d.ir、冻结 pmp2.toml、LOAD 0x00008103、两份 r4 输入，逐路径 600 秒），结果须与最近签收（2,174 条路径、样例 1 唯一接纳、101 位守卫一致）逐项一致。可用 `--path-cache-only` 探索再判定的分段办法。
5. 提交：合并提交留在该分支；若修了额外问题另提交。

## 资源与停止条件
单步 30 分钟无进展就停下写报告；本机可能并行有其他任务，耗时只作参考。长命令用前台或本回合内等待，不留脱离进程；不使用 scheduler，不加 flock 锁。

## 汇报
在 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 末尾追加一节「loops-calls 与 isarch 合并」：先结论（冲突怎么解、验证是否全过），再给每处冲突的取舍例子、验证命令与结果、遗留问题。中文。
