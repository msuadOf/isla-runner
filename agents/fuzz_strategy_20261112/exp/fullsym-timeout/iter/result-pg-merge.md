# P-G 候选合并 isarch 回归

**已在候选工作树解完两处冲突，验收通过。** `perf/pg-overhead-20261124` 的 `00d88aa6` 已合并 `isarch@f3f3da2e` 的内容。解冲突结果都在 Git 暂存区，`HEAD` 仍为 `00d88aa6`，`MERGE_HEAD` 为 `f3f3da2e`，等待提交。P-G、增量选择图和查询切片仍缺省关闭，根错误叶缺省串行认证。 [合并日志][merge] · [合并父节点][parents] · [暂存摘要][stat]

## 冲突处理

- `smt.rs` 同时保留 `arm_replay` 和 `coi` 模块。求解器字段和构造器同时保留 B 臂入口回放标志、正文枚举，以及阶段 3 的 `coi`、`choice_dag`。 [求解器][smt]
- `PrefixIndex::remove_suffix` 把反序的单段事件交给 `rewind`，跨段的 B 臂入口回滚也走同一个入口。回滚同步截断断言和选择图版本，撤销符号绑定时更新 `choice_binding_revision`。发布时保留 `joined_choices`，回滚时清理被移除符号的候选；启用增量选择图时按保留的断言范围清理投影缓存。B 臂切换入口传 `publishing = false`，丢弃分歧后缀，再增量载入新后缀。 [前缀索引][prefix] · [B 臂重放][replay]
- 新增区域臂用例先于冲突修复写入，首次构建在合并标记处失败。修复后，测试在独立子进程开启 `incremental_choice_dag`、`coi_query_slicing`，用 T2 强制两个连续区域的 B 臂由同一工作线程认领，并要求两个后缀都成功导入。它与相同阶段 3 配置下关闭 P-G 的基线逐项比较合并记录、带守卫事件和可达返回值。 [新测试][fixture] · [首次构建][red] · [区域臂回归][arms]

## 验证

| 项目 | 命令或设置 | 结果 |
| --- | --- | --- |
| 区域臂 | `cargo test --offline --locked -j 12 -p isla-lib --release --lib region_arm_runtime_tests -- --test-threads=1` | 29 项通过，1 项忽略。 [日志][arms] |
| isla-lib release | `RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 -p isla-lib --release --lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | 1,403 项通过，25 项忽略，按简报排除已知失败 1 项。 [日志][lib] |
| isla release | `RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 -p isla --release --lib` | 302 项通过。 [日志][isla] |
| Sail I1–I6 | Sail 0.20.1、B64、T2，每组比较区域合并 off／recursive／flat。P-G 关闭和 `arms_as_tasks=true`、两个 B 臂门槛为 0 各跑一遍。 | 两组各 18 项通过，逐场结果相同。I6 的两种组织者在两组各实际切片 3 次，每次省略 1 条断言。 [关闭组][sail-off] · [强制组][sail-on] · [运行器][sail-run] |
| 格式与构建 | `cargo fmt`、`cargo fmt --check`、`git diff --cached --check`，release 构建 `isarch`、`isla-property`，启用 `smt-thread-interrupt`。 | 通过。 [格式][fmt] · [构建][build] |
| MRET | 冻结 RV64D IR、`riscv64_difftest.toml`，`make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s`，使用本轮 release 构建和独立输出目录。 | 退出 0，产出 2 条用例。 [Make 日志][make] · [求解日志][mret] |

本轮验收范围为合并与功能回归，LOAD 数据沿用 [先前的隔离对照](result-pg-fix.md#astra-审查后)。

[merge]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/merge.log
[parents]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/final-parents
[stat]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/merge-stat.log
[smt]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/smt.rs#L1343
[prefix]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs#L234
[replay]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/smt/arm_replay.rs#L128
[fixture]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L909
[red]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/red.log
[arms]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/region-arms.log
[lib]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/isla-lib-release.log
[isla]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/isla-release.log
[sail-off]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/sail-off/scenarios.md
[sail-on]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/sail-on/scenarios.md
[sail-run]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/run-sail-forced.py
[fmt]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/format.log
[build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/build.log
[make]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/mret-make.log
[mret]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-merge/mret/output/log/MRET.log
