# 拒绝原因六类归类与统计

六类归类、统计和部分提交开关汇总已交付。Sail I1–I5 的 15 项全部通过，Rust 整库验收仅复现简报列明的 `i128_to_i64` 旧失败。

Isla 的两种拒绝原因枚举共 57 个变体已归入六类。新增变体时必须声明类别，编译器会检查归类用的 `match`。例如，有限域未判定 2 次、Z3 未判定 3 次、Z3 超时 4 次，汇总输出为 `{"Indeterminate":5,"Limit":4}`，三项原计数仍可按完整原因名读取。

实现位于 `feat/reason-category-20261124`，基于 Isla `33d18fcc`，未提交。 [工作树][worktree] · [归类宏][error] · [推演原因][reject] · [统计入口][stats]

## 归类总表

表内各项省略各自的类型前缀，JSON 的原因键仍为 `类型名::变体名`。

| 类别 | `SpeculativeRejectReason`（51 项） | `SmtError`（6 项） |
| --- | --- | --- |
| `Indeterminate` 未判定 | `UnknownFiniteDomain`、`UnknownZ3`、`UnknownDeferredMode` | `FiniteDomain`、`DeferredQuery`、`NoSmt`、`Z3Unknown` |
| `Limit` 限额 | `Z3Timeout`、`Z3ResourceExhausted`、`PathTimeout`、`StepBudget`、`NestingLimit`、`FragmentLimit`、`LimitSampling`、`LimitTruncation` | `Z3Timeout`、`Z3ResourceExhausted` |
| `NeedsConcretization` 需要具体化 | `Monomorphize`、`ExpressionRetry`、`UnaryRetry`、`BinaryRetry`、`VariadicRetry`、`SpecialCallRetry`、`IntegerConversion`、`RetryCondition`、`SymbolicValueEnumeration`、`RetryOperand`、`AnnouncePc` | — |
| `StateIncompatible` 状态不兼容 | `StateEffect`、`CalleeStateWrite`、`RegisterReadAfterWrite`、`RepeatedRegisterWrite`、`RegisterReadWrite`、`RegisterSequence`、`RelaxedRegister`、`IncompatibleState`、`UnionPayload`、`DepthMismatch`、`LoopHistoryMismatch`、`SamplingState` | — |
| `Unsupported` 结构不支持 | `NoJoin`、`HasBackEdge`、`ExceptionCheck`、`RegionEscaped`、`StackEscaped`、`UnknownExtern`、`RecursiveEffect`、`SymbolicJump` | — |
| `SemanticPolicy` 语义与策略 | `ExitUnsat`、`SymbolicAssertion`、`PolicyOff`、`Interrupt`、`ZeroInstruction`、`Assume`、`Assert`、`Arbitrary`、`Exit` | — |

## 待复核的归类

| 变体 | 本轮选择及依据 |
| --- | --- |
| `SmtError::NoSmt`、`UnknownDeferredMode` | 归入未判定。配置可以关闭或延后求解，错误在当前查询无法得出答案时产生。 |
| `NestingLimit`、`LimitSampling`、`LimitTruncation` | 归入限额。嵌套深度上限和限额命中后的采样、截断都由执行限额触发。 |
| `RetryCondition`、`IntegerConversion`、`ExpressionRetry`、`UnaryRetry`、`BinaryRetry`、`VariadicRetry`、`SpecialCallRetry` | 归入需要具体化。重试入口通常处理符号长度或操作数，其中条件和转换重试也可能只拆成成功、失败两侧。 [重试入口][retry] |
| `AnnouncePc` | 归入需要具体化。PC 限额触发查询，拒绝点随后按符号 PC 的候选值分叉。 [公告入口][exec] |
| `StateEffect`、`DepthMismatch`、`LoopHistoryMismatch`、`SamplingState` | 归入状态不兼容。前者也用于循环前沿无法汇合，后三者涉及臂间的执行历史或 PC 状态。`SamplingState` 也会在区域入口因已有采样记录触发。 [区域入口][merge] · [汇合入口][engine] |
| `ExceptionCheck`、`RegionEscaped`、`StackEscaped`、`SymbolicJump` | 归入结构不支持。拒绝点分别涉及异常控制流、区域边界、调用栈边界，以及普通推演边界上的符号跳转。 [区域入口][merge] · [执行入口][exec] |
| `RecursiveEffect` | 归入结构不支持。当前源码中有枚举和恢复匹配，未找到活跃的产生位置，按递归调用形态归类。 [推演原因][reject] |
| `ExitUnsat`、`SymbolicAssertion`、`Interrupt`、`ZeroInstruction` | 归入语义与策略。出口不可满足、断言保护、模型中断及零指令停止分别触发语义或策略保护。`Interrupt` 和 `ZeroInstruction` 的入口也可能需要按条件拆分。 [执行入口][exec] · [前缀认证][prefix] |

## 输出和现有开关

- `MERGE_STATS_SNAPSHOT` 的总计和逐规则对象追加 `category_counts`，原键为 `failure_reasons`。`ARM_UNSUPPORTED_SNAPSHOT`、`SPECULATION_REJECT_STATS` 和推演计数 JSON 在各自的 `reason_counts` 旁追加同一字段。类别计数在输出时从原因计数求和，无记录时输出空对象。 [统计入口][stats] · [推演统计][reject]
- 收尾日志 `[PARTIAL_COMMIT_CATEGORIES]` 打印六个布尔值。某类至少有一个原因受当前配置允许恢复时，该类为 `true`。例如，仅开启 `partial_commit_z3_timeout` 也能让 `Limit` 为 `true`，因为嵌套求解拒绝已有独立入口。需前缀总开关的恢复继续经过原入口判定，操作数拆分也按其独立开关计入。汇总只读取原开关。 [配置汇总][options] · [原恢复判定][reject]
- 执行用的 `is_indeterminate()` 继续负责既有查询拒绝处理，分类用的 `category()` 将其中的超时与资源耗尽统计为限额。 [推演原因][reject]

## 验收

本机使用 Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）和 Sail 0.20.1（`446fb477`）。Rust 整库使用 16 个测试线程，`isla` 的真实 IR 用例和 MRET 共用阶段 1b 已验收的冻结 RV64D IR（Sail-RISC-V `2edce019`，SHA-256 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`）。MRET 使用工作树自带的 `configs/riscv64_difftest.toml`。Sail I 组使用 B64 及各场景自带配置。 [IR 来源](result-stage1b.md#合并-isarch-后的整库测试)

| 验收 | 结果 |
| --- | --- |
| 先写测试，在实现前运行 `cargo test --offline --locked -j 16 -p isla-lib --lib -- category categories` | 预期编译失败，缺少类别类型和接口。 [日志][red] |
| 实现后运行 `cargo test --offline --locked -j 16 -p isla-lib --lib -- category categories speculation_stats every_rejection_reason_uses_its_variant_name` | 15 项通过，含穷举表、统计求和、开关汇总和原完整名称测试。 [日志][green] |
| `RUST_TEST_THREADS=16 cargo test --offline --locked -j 16 --release --no-fail-fast -p isla-lib -p isla --lib` | `isla` 300 项通过。`isla-lib` 1,379 项通过，24 项按既有标记忽略，唯一失败为 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。同一有限域断言已在既有基线复现，命令因此退出 101。 [整库日志][rust] · [既有基线](../../../../../.worktree/isla-stage1b-pe-poison-20261123/artifacts/post-isarch/known-isarch.log) |
| `cargo build --offline --locked -j 16 --release --bin isla-property --bin isarch` | 两个二进制构建通过，release 采用直接链接的默认模式。 [日志][build] |
| `run_scenarios.py --bitvector 64 --path-merge-filter '^I[1-5]-'` | 15 项通过。按 off／recursive／flat 计，I1–I5 分别为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2，与上一轮相同。 [逐项日志][sail] · [上一轮](result-stage1b.md#合入阶段-1-后) |
| `ISLA_STATS=1 make -o build-isarch solve-MRET THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s Z3_TIMEOUT_IMPL=direct` | 复用本轮已构建的 release `isarch`。逐路径限时 30 秒，进程外限 45 秒，make 包装外限 65 秒。退出 0，产出 2 条用例。日志实际打印六项开关均关闭，以及 `StateIncompatible: 1`。 [Make 日志][mret-make] · [求解日志][mret] |
| `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` | 通过。 |

简报跳过 LOAD／STORE，本轮仅运行上述验收。临时 IR 链接已移除，构建产物和日志保存在独立工作树。根仓 `STATUS.md` 未编辑，待 Claude 复核表中的归类。

[worktree]: ../../../../../.worktree/isla-category-20261124/
[error]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/error.rs
[reject]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/speculation.rs
[stats]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/stats.rs
[options]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/config/region_options.rs
[retry]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/symbolic_length.rs
[exec]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor.rs
[engine]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/region_engine.rs
[merge]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/region_merge.rs
[prefix]: ../../../../../.worktree/isla-category-20261124/isla-lib/src/executor/region_merge/prefix_commit.rs
[red]: ../../../../../.worktree/isla-category-20261124/artifacts/red.log
[green]: ../../../../../.worktree/isla-category-20261124/artifacts/green.log
[rust]: ../../../../../.worktree/isla-category-20261124/artifacts/rust-release.log
[build]: ../../../../../.worktree/isla-category-20261124/artifacts/binaries-release.log
[sail]: ../../../../../.worktree/isla-category-20261124/artifacts/sail/scenarios.md
[mret-make]: ../../../../../.worktree/isla-category-20261124/artifacts/mret-make.log
[mret]: ../../../../../.worktree/isla-category-20261124/output/log/MRET.log
