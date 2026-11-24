# P-G 收尾 · 根错误叶缺省串行认证

**开启 P-G 后，根错误叶缺省走串行认证。** `min_error_leaves` 从 64 改为 `isize::MAX`，在 64 位平台为 `9223372036854775807`。仍可显式设置小阈值启用并行认证。P-G 总开关 `arms_as_tasks` 的缺省值为 `false`。本轮在 `perf/pg-overhead-20261124` 的 `231c36c3` 未提交候选上实施。区域臂回归、isla-lib release 库测试（按简报排除 1 项已知失败）及 MRET 冒烟通过。

| 文件 | 本轮改动 |
| --- | --- |
| [`isla-lib/src/config/path_merge.rs`][config] | 沿用 `NonZeroUsize`，将根错误叶并行认证的缺省阈值设为 `isize::MAX`，配置注释记录 LOAD 的 CPU 对照。 |
| [`README.md`][readme] | 说明 P-G 总开关、认证阈值和性能依据。显式开启示例是在 `arms_as_tasks = true` 时设置 `[execution_limits.path_merge.parallel].min_error_leaves = 64`，达到叶数且有可用线程时可并行认证。 |
| [`isla-lib/src/executor/tests/region_arm_runtime_tests.rs`][tests] | 复用阶段 4 的 72 叶夹具，比较省略认证阈值与显式设置 16。两种配置交付相同的 48 个有序、已认证错误叶。阶段 4 原有测试用显式阈值 64 保留发布次序、超时、取消和 panic 回归。 |

此前两轮本机 LOAD（`-T 64`、600 秒）以 P-G 关闭组为基线。开启 P-G 且并行认证时，CPU 为基线的 1.200／1.190 倍，成功根为 46／45 个。开启 P-G 并串行认证时，CPU 为 1.022／1.002 倍，成功根为 47／47 个，比同轮基线多 1 个／持平。按全部已结束根计，反序复跑的串行认证组仍少 2 个部分提交前缀。这些数据来自此前显式设大阈值的对照。 [LOAD 对照](result-pg-fix.md#astra-审查后)

## 验证

- **红测**。旧缺省 64 下，测试观察到 1 个认证线程，断言期望 0，退出 101。修改后，同一测试确认省略门槛时没有启动认证线程，显式设为 16 时有认证线程工作。 [红测日志][red] · [区域臂日志][arms]
- `cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。 [格式检查][fmt]
- `cargo test --offline --locked -j 12 -p isla-lib --release --lib region_arm_runtime_tests -- --test-threads=1`。28 项通过，1 项忽略。 [区域臂日志][arms]
- `RUST_TEST_THREADS=16 cargo test --offline --locked -j 12 -p isla-lib --release --lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。1,389 项通过，24 项忽略，按简报过滤已知失败 1 项。 [整库日志][lib]
- 单独构建 release `isarch`（`smt-thread-interrupt`），在独立输出目录用既有冻结 RV64D IR、`riscv64_difftest.toml` 和 `make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` 冒烟。退出 0，产出 2 条用例。 [构建日志][build] · [Make 日志][make] · [MRET 日志][mret]

[config]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/config/path_merge.rs#L95
[readme]: ../../../../../.worktree/isla-pg-fix-20261124/README.md#L828
[tests]: ../../../../../.worktree/isla-pg-fix-20261124/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L1144
[red]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/red.log
[fmt]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/format.log
[arms]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/region-arms.log
[lib]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/isla-lib-release.log
[build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/mret-build.log
[make]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/mret-make.log
[mret]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/pg-finish/mret/output/log/MRET.log
