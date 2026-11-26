# 简报：量 `concrete_length` 重复度，为负缓存定键（只加计数器，不做缓存）

## 背景与目标

主线 LOAD 三个 `vmem_read_addr@149` 长根到限仍在途，末段瓶颈是 `concrete_length → proven_symbolic_i128_in_scope`。3600 秒窗三根合计 393,267 次调用、1367.3 秒，占全部消费者 45.5%。按站点拆（`artifacts/exit3600/costs.json`）：调用次数大头在 `project_finite_definition`（27.7 万次、70%，单次 0.96 ms），耗时大头在 `other`（591 秒）与 `AnchorProjection::project_assertion`（463 秒，单次 12–14 ms）。

已有只读调查结论（**先读**）：负缓存方向可行，但有三条硬约束——
1. `resolve_scalar_in_scope`（`isla-lib/src/smt/finite_domain/scalar.rs:556`）产出 `Bounded(values)` **不依赖 Z3 AST 引用计数**，走的是 Rust 侧 `Exp<Sym>` 求值；引用计数风险只属于 `project_finite_definition` 的**正**缓存（`finite_domain.rs:746-748` 已有 `varies()` 守着）。
2. `arm_facts`（`scalar.rs:177-186`）**已是增量缓存**，只处理新增后缀，所以 39 万次的重复开销不在这一层。
3. 现成的前缀世代判废点在 `prefix.index.domains`（`prefix_index.rs:117`，键 `(Sym, bool, bool)`）与 `symbol_upper_bounds`（`prefix_index.rs:745-753`，键 `(sym, 定义位置, proof_assertions 计数)`，容量 64）；新增断言/守卫即清空。

**你的任务：只加一次性计数器，量清"同世代同键的重复度"，给出缓存键建议和预期命中率。不要实现缓存本身。**

## 为什么必须先量

如果 39 万次调用里同一 `(sym, site)` 在同一 `domains` 世代内重复的比例不高（比如 <50%），负缓存就省不到东西，应该改做别的（例如压 `project_finite_definition` 的调用量）。这个比例决定下一步做什么，所以必须先有数字。

## 做法

工作树 `.worktree/isla-load-long-20261126`（分支 `isarch-tip-2h-20261127`，即 `isarch@e80727c4`，与主线一致）。已构建的 release 二进制在 `target/release/`，build-id `4b069a5c780a6761fb77fb4b78e52f4d86ceb9bf`。

1. 在 `proven_symbolic_i128_in_scope`（`isla-lib/src/primop.rs:1443`）**入口**加计数器（用 `std::cell::Cell`／thread_local 或与现有统计同族的机制，不要引入锁）。统计：
   - 总调用次数；
   - 按 `(sym, site)` 分组的调用次数分布（同一 `(sym, site)` 被问多少次）；
   - **世代号**：取 `prefix.index.domains` 那一家族的失效计数器（如果 `prefix_index.rs` 里有现成的 generation／epoch 字段就用它；没有就用一个"新增断言/守卫时 +1"的自建计数器，挂在与 `arm_facts`/`domains` 相同的失效点上）。按 `(sym, site, 世代)` 分组再统计一次。
   - 分别统计走 `return Ok(None)` 早退分支（`primop.rs:1476-1482`，即延迟事务多值上界）与走到出口认证的次数——早退的那部分才是负缓存能省的。
2. 计数器用现有的诊断输出通道（例如 `ISLA_STATS`／`merge_diagnostics` 一族的 JSON 行）在**程序退出前**打一次汇总，不要每调用都打。汇总内容：总调用、早退次数、按 `(sym, site)` 的 top 20 重复组（含次数）、按 `(sym, site, 世代)` 的 top 20 重复组、以及"若按 `(sym, site, 世代)` 缓存能省掉多少次调用"（= 总调用 − 不同键数）。
3. **不要改变任何行为**：计数器只读，不能改控制流、不能提前返回、不能动 Z3 查询。这是纯观测补丁。
4. 红测先行：加一个单测，构造同一符号在同一事务内被重复询问的场景，断言计数器记录了预期的重复次数（数字按你的实现定，但测试要能区分"缓存前"与"重复调用"）。

## 复测与验收

- `cargo test --release --offline --locked -j16 -p isla-lib --lib -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`
- 用冻结输入跑一个 600 秒 LOAD 窗拿汇总：复用 `.worktree/isla-load-long-20261126/artifacts/fix600/` 的 `command.json`、`run.py`、`rv64d.ir`、`scenario.toml`（都是符号链接，直接可用），只需把 `command.json` 里的 `commit` 改成你的新提交、`isarch` 指向你新构建的二进制。经 scheduler 提交，节点 `public-Super-Server`，`timeout` 690 秒。命令形态参考同目录已有的 `fix600/batch.json`。
- 600 秒窗里三个长根未必都入场，能拿到部分数据即可；如果 600 秒不够，加到 1800 秒（外限 1890 秒）。

## 汇报（先结论后例子，中文）

写到 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-concrete-length-probe.md`（相对主仓库根）：

1. **一句话结论**：负缓存预计能省掉百分之多少的调用、值不值得做。
2. 实测数字：总调用、早退次数、top 重复组、不同键数、"可省调用数 = 总调用 − 不同键数"、对应估计秒数（用 costs.json 的单次中位耗时估）。
3. 缓存键建议（含世代字段怎么取）与失效点。
4. 如果重复度低，说明为什么，并给出替代方向（例如压 `project_finite_definition` 调用量的思路）。
5. 你的提交 hash，以及计数器补丁是否已验证不改行为（根结果与 33 成功根/2 部分提交/6 已认证终态一致）。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；`cargo fmt --all -- --check` 与 `git diff --check` 必须通过；在私有分支按功能拆中文提交；**不改 STATUS.md、不 push、不合入 isarch、不改子模块指针**；输出放 /data1；长任务交 scheduler 并在本回合内等到结果；终态数不作判据；**总时长上限 3 小时，单步 30 分钟无进展就先交报告**；不要提需要改 Sail 模型或平台配置的方案；不要加任何开关（计数器是临时观测，但也先用 TOML/诊断通道，不要用环境变量）。
