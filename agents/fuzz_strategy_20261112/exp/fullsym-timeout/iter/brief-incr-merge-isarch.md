# 简报：把你的增量重写（原生化加 Z3_simplify 剩余调用点）合入最新 isarch

工作树 `.worktree/isla-incr-rewrite-20261124` 现在处于 `git merge isarch` 的冲突中间状态（已提交你的工作为 `2f2ceb72`，基于 `ee7db87e`）。isarch 当前是 `0a962545`，里面已有：增量重写的**早期快照**（六个开关缺省开的版本，`32028a56`）、SymBits 原生化、P-G 入口优化、V（读长域保留 `scalar_domain_persist` 已改原生）、EL（错误叶／PMP NA4：`arm_error_replay.rs`、`finite_domain/guard_conflict.rs`、`prefix_index.rs` 的窄位切片排除、`region_engine.rs` 入队前守卫传播）。

## 要做
1. 解决冲突文件：`isla-lib/src/smt.rs`、`smt/finite_domain.rs`、`smt/finite_domain/incremental_rewrite_tests.rs`、`smt/finite_domain/prefix_index.rs`、`smt/finite_domain/rewrites.rs`、`smt/no_smt.rs`。原则：增量重写部分以**你的原生化版本为准**（六个开关已删、旧字段报错），保留你新增的 Z3_simplify 优化（小式缓存、构造期折叠、Jump 判定合并）；同时**完整保留** isarch 上 V 的标量上界（`scalar_domain_persist` 逻辑已原生，复用 `excludes_branch_candidate`）、EL 的三项改动（ArmErrorReplay 的 `replaying_arm_entry`、窄位切片排除、守卫矛盾传播）、SymBits 与 P-G 入口的相关代码。两边在 `prefix_index.rs` 的 `excludes_branch_candidate`、`ExcludedAt`、缓存分层处语义必须同时成立。
2. 解完提交（本次允许你在该分支上提交合并）。回归：isla-lib release 全库（已知 `i128_to_i64` 除外）、区域臂组、isla 套件、Sail I1–I6、MRET、`cargo fmt`；V 的两轮夹具（第二轮联合枚举 1→0）和 EL 的可达错误叶回归夹具必须仍通过；增量重写的 768 组随机等价与六项红测仍通过。
3. 本机 `-T 64` LOAD 600 秒一场（不用对照）：确认无 panic、根数同量级、`Z3_simplify`／`Z3_substitute` 调用数仍在你报告的水平（记录即可）。
4. 追加报告 `result-incremental-rewrite.md`「合入 isarch」一节。不改 STATUS.md。
