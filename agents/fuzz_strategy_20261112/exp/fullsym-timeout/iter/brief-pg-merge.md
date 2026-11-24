# 简报：把 P-G 候选合到最新 isarch（解冲突）

工作树 `.worktree/isla-pg-fix-20261124`，分支 `perf/pg-overhead-20261124`（已提交 `00d88aa6`，基于 `231c36c3`）。`isarch` 已前进到 `f3f3da2e`（含阶段 3 `coi`、`IncrementalChoiceDag`、`PrefixIndex` 的 `incremental_choices`／`remove_suffix(publishing)`、阶段 2）。

## 做法
1. 在该工作树里 `git merge isarch`（把 isarch 合进候选分支，不在主 isla 目录合）。冲突已知两处：
   - `isla-lib/src/smt.rs`：`mod coi;` 与 `mod arm_replay;` 都要保留；`Solver` 字段同时保留 `replaying_arm_entry`、`arm_body_enums` 和 `coi`、`choice_dag`。
   - `isla-lib/src/smt/finite_domain/prefix_index.rs`：候选把 `remove_suffix` 拆为 `remove_suffix` + `rewind(segment, start, reversed)`（供增量重放回滚用）；isarch 版 `remove_suffix` 多了 `publishing` 参数、`incremental_choices` 下对 `choice_assertions` 截断、`choice_binding_revision`、`joined_choices` 清理、`clear_candidate_caches(preserve)`。合并后 `rewind` 必须保留 isarch 的全部新增语义（含 `publishing`），`remove_suffix` 薄封装它；候选的增量重放入口调用要补上 `publishing` 等新参数，语义与候选原行为一致。
   保持两边的语义不变；不加静默兜底。
2. 编译后全库测试：区域臂组 `--test-threads=1`；`RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 -p isla-lib --release --lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`；isla 套件；Sail I1–I6（`arms_as_tasks` 关和强制并行各一遍，参见既有 I1–I6 运行方式）；`cargo fmt`；release `isarch` 构建；MRET 冒烟（见 result-pg-finish.md）。
3. 补一条针对合并交叉处的测试：P-G 开启 + 阶段 3 的 `incremental_choice_dag` 与 `coi_query_slicing` 同时开启时，区域臂夹具结果与关闭时一致。
4. 不 git 提交、不改 STATUS.md；报告写 `result-pg-merge.md`（先结论后例子：怎么解的、测试证据）。LOAD 长跑不做。
规矩：中文；TDD；输出放 /data1；不留脱离进程。
