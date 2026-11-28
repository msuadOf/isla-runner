# 有限域首个上界提前返回

## 结论

**简报的正确性检查触发停止条件。** 有限域上界即使覆盖全部可行值，额外的越界候选也可能让 `resolve_scalar_choice` 在拆分前拒绝整个候选集。无 SMT 执行器会直接返回有限域错误，从而丢失原本可继续执行的路径。工作树仍在基点 `e9cec8de`，生产源码保持原扫描。复现测试通过，测试补丁保存在实验产物中。

| 验收项 | 结果 |
| --- | --- |
| LOAD 600 秒基线与候选同窗 | 因正确性停止条件未提交。成功根数、未完成路径数、CPU、峰值 RSS、最慢五次入口、共同收尾根和发布签名均无本轮对照数据。 |
| LOAD 7200 秒及每叶一个样本的 `--check-samples` | 未启动。候选未通过调用方核对，且无 600 秒候选结果验证一秒门槛。 |
| STORE 300 秒 | 未启动。 |
| 本地验证 | 定向复现 1 项通过，`cargo fmt --check` 和 `git diff --check` 通过。两套全量测试及 MRET 冒烟因停止条件未执行。 |

## 调用方核对

- `compute_finite_domain` 经 `finite_domain` 和 `resolve_scalar_in_scope` 到达 `resolve_scalar_choice`。切片、扩展等重试入口可以传入 `RequireWithin`。候选中如有越界值，标量选择会尝试用活动守卫收窄，仍无法证明整组在范围内且不能登记延后证明时，直接返回 `SmtError::FiniteDomain`。执行器在无 SMT 模式传播该错误。逐候选可行性检查位于标量选择成功的分支，无法排除触发提前拒绝的那个不可行值。 [标量选择](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain/scalar.rs#L341) · [执行器](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/executor/symbolic_length.rs#L689) · [无 SMT 判定](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/no_smt.rs#L41)
- `sym_bits::concrete_length` 经 `proven_symbolic_i128` 消费单值上界。多值时保留符号，由长度边界使用 `Established` 范围重试。整数窄化根据候选是否全部可表示决定能否省去范围检查，相关切片端点根据候选数量与逐项边界选择具体化和检查方式。到达事实摘要将 `Known` 与 `Bounded` 都作为候选集交给路径合并。反例针对上面的 `RequireWithin` 准入，两个扫描结果均为 `Bounded`。 [符号位向量长度](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/primop/sym_bits.rs#L7) · [整数具体化](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/primop.rs#L1444) · [整数窄化](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain/scalar.rs#L528) · [相关切片端点](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/primop.rs#L1899) · [到达事实](../../.worktree/isla-anchor-first-bound-20261128/isla-lib/src/smt/finite_domain/arithmetic.rs#L532)

## 定向复现

用 8 位输入 `x ∈ {0, 1}`，目标为 `ite(x = 0, 4, ite(x = 1, 5, 12))`。独立约束 `y < 7`（无符号）让投影保留 `Bounded`。用生产投影分别取得两个锚点结果，随后按 `RequireWithin(1..=8)` 调用生产标量选择。反例通过测试缓存注入实测首锚点上界来模拟提前返回，验证范围止于标量选择函数，执行器的错误传播由源码核对。

| 注入给标量选择的结果 | 候选 | 结果 |
| --- | --- | --- |
| 原实现完整扫描，与上游锚点相同 | `Bounded({4, 5})` | 接受两个候选 |
| 首锚点（目标本身） | `Bounded({4, 5, 12})` | 拆分前返回 `SmtError::FiniteDomain` |

另用同版 Z3 检查前缀，`t = 4` 和 `t = 5` 可满足，`t = 12` 不可满足。用 `git apply` 在基点应用复现补丁后，运行 `cargo test -p isla-lib first_anchor_upper_bound_can_block_valid_scalar_choices -- --nocapture` 可复跑。复现后已将测试撤回至产物补丁，补丁通过 `git apply --check`。 [复现补丁](../../.worktree/isla-anchor-first-bound-20261128/artifacts/caller-dependency-test.patch) · [测试日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/caller-dependency-test.log) · [Z3 输入](../../.worktree/isla-anchor-first-bound-20261128/artifacts/caller-dependency-witness.smt2) · [Z3 日志](../../.worktree/isla-anchor-first-bound-20261128/artifacts/caller-dependency-witness.log)

## 遗留问题

本轮采用简报要求的停止方案，保留完整扫描及其范围证明能力。若继续优化，可限定提前返回的调用范围，先证明该调用允许保守上界通过准入，再复测；或者先调整范围证明接口并用本反例验证可行路径。没有提交 scheduler 任务，定向验证进程均已结束。
