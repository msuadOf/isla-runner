# 路径合并配置单份定义

路径合并的 TOML 字段、区域与求解器运行时选项、isarch 的 CLI 覆盖已由同一份类型化声明生成。方案 4.2 所指的十项部分提交与定长汇合续接都存在关闭侧回归。扩展盘点的其余 11 项缺省开启布尔字段也有测试使用非缺省值。保留这些字段及其执行分支。增量选择图与约束依赖切片继续缺省关闭。

基点为启动时本地 `isarch@9b21fb84`。代码提交为 `106d9380aab4e1f79591e8a2ae37b6fa028abfc5`，实现位于 `.worktree/isla-config-single-def-20261128`，分支 `perf/config-single-def-20261128`。使用现行 `[execution_limits.path_merge]` 及其子表，区域规则仍在 `[[execution_limits.path_merge.regions]]`。本轮无需迁移长跑配置、测试场景或 Makefile 引用的 TOML。

## 字段盘点

表中缺省以基点源码为准。部分提交组的历史对照将十项组合开启，验证范围不能拆算到单个字段。定向测试和有限输入签收的范围分别见证据链接。

| 字段 | 缺省 | 处理方式 | 非缺省用法与证据 |
| --- | --- | --- | --- |
| `partial_commit_prefix` | `true` | 保留 | `region_prefix_commit_tests.rs` 关闭后检查根重放。十项从 `01027dac` 起缺省开启。[A 组与关闭侧回归][defaults-a] |
| `partial_commit_finite_domain` | `true` | 保留 | `verified_prefix_requires_master_and_the_specific_reason_category` 逐项切换，核对有限域拒绝能否恢复。[拒绝分类回归][reason-test] |
| `partial_commit_unknown_z3` | `true` | 保留 | 两个嵌套 Z3 未判定用例显式关闭，分别核对丢弃行为及 panic 策略。[A 组与关闭侧回归][defaults-a] |
| `partial_commit_z3_timeout` | `true` | 保留 | 拒绝分类回归逐项切换。历史版本将 Z3 超时与未判定、资源耗尽分别分类。[拒绝分类回归][reason-test] · [求解失败分类][unknown] |
| `partial_commit_z3_resource_exhausted` | `true` | 保留 | 拒绝分类回归逐项切换。历史测试覆盖真实 `rlimit=1` 查询。[拒绝分类回归][reason-test] · [求解失败分类][unknown] |
| `partial_commit_deferred_mode` | `true` | 保留 | 拒绝分类回归逐项切换，核对延后模式拒绝的恢复策略。[拒绝分类回归][reason-test] |
| `partial_commit_retry_operand` | `true` | 保留 | 有限域回归关闭该项并检查重试被拒，准入夹具也有显式关闭。[有限域关闭侧][finite-test] · [A 组与关闭侧回归][defaults-a] |
| `partial_commit_structure` | `true` | 保留 | 拒绝分类回归逐项切换。深度限制夹具在关闭后核对结构拒绝后的多路径形态。[拒绝分类回归][reason-test] · [A 组与关闭侧回归][defaults-a] |
| `partial_commit_state_effect` | `true` | 保留 | 拒绝分类回归逐项切换，核对状态效应恢复是否启用。[拒绝分类回归][reason-test] |
| `partial_commit_control` | `true` | 保留 | 局部合并策略回归显式关闭，保留局部 `off` 用例的 3 条路径。[A 组与关闭侧回归][defaults-a] |
| `width_closed_continuation` | `true` | 保留 | `region_consumer_closes_widths_through_wrappers` 有关闭侧红测，检查纯包装后是否出现定长汇合记录。历史两组织者定向等价测试通过。[宽度续接夹具][width-test] · [宽度对照][width] |
| `symbolic_scalar_resolver` | `true` | 保留 | 有限域、重试与撤销用例显式关闭。历史测试保留两侧查询与推进断言。[标量和循环选项][scalar-loop] |
| `defer_range_proofs` | `true` | 保留 | `region_util_defer_range_obligation_preserves_error_domain` 执行关闭侧。历史范围义务验证覆盖出口检查和 PMP=2 两份输入。[范围用例][range-test] · [范围义务验证][obligations] |
| `defer_ctor_checks` | `true` | 保留 | `region_util_defer_ctor_obligation_checks_original_guard` 执行关闭侧。历史验证覆盖标签不匹配后回滚并保留错误。[构造子用例][ctor-test] · [范围义务验证][obligations] |
| `merge_poison_slots` | `true` | 保留 | `region_merge_poison_slots_local_overwrite_and_default` 关闭后核对局部槽的处理差别。历史验证覆盖活跃读取和联合标签。[局部槽用例][poison-test] · [第二批缺省开启][batch2] |
| `prune_constant_branches` | `true` | 保留 | `prune_constant_disabled` 核对关闭后无预折叠且可达返回值正确。历史固定 LOAD 对照对删去的恒假出口作过 Z3 核验。[恒值分支回归][prune-test] · [第二批缺省开启][batch2] |
| `merge_concrete_values` | `true` | 保留 | I1–I4、I8 的场景元数据设为 `false`，用于保留字符串差异和相应的分组。历史 PMP=2 签收覆盖两份输入。[第 0 阶段矩阵][phase0] · [具体值合并验证][concrete] |
| `defer_call_effect_checks` | `true` | 保留 | 区域测试显式比较 TOML `false` 和 `true`，核对独立调用的效应拒绝位置。[调用效应夹具][call-test] · [第二批缺省开启][batch2] |
| `finite_domain_enumeration` | `true` | 保留 | `symbolic_finite_domain_matches_smt_enumeration` 关闭后用 Z3 枚举作对照。历史验证覆盖完整前缀约束下的有限域候选。[有限域回归][finite-test] · [第二批缺省开启][batch2] |
| `finite_domain_ground_eval` | `true` | 保留 | `incremental_rewrite_tests.rs` 关闭它来测 Z3 原生改写。历史验证覆盖 4,096 个差分样本，4090 复测含开关两侧。[原生改写夹具][ground-test] · [候选直接求值][ground] · [4090 复测][ground-remeasure] |
| `prefix_compact` | `true` | 保留 | 循环段历史测试显式关闭，比较 4／16 轮保活记录并核对输入与返回值关系。[标量和循环选项][scalar-loop] |
| `loop_fold_shapes` | `true` | 保留 | 循环出口及准入夹具显式关闭，以保持原分段、守卫与访存断言。[标量和循环选项][scalar-loop] |
| `solver.bv_rewrite` | 全部等价改写规则 | 保留 | CLI 回归显式关闭并选择规则子集，历史 PMP=2 judge 有前后态对照。[改写对照][rewrite] |
| `path_merge.enabled` | TOML 省略，完整符号 DAG 入口启用 | 保留 | 全矩阵显式跑关闭模式。isarch 也保留互斥的启用和关闭参数。[第 0 阶段矩阵][phase0] · [isarch 入口][main] |
| `incremental_choice_dag` | `false` | 保留缺省和实现 | Rust 有启用侧选择图差分，I6 场景也启用。4090 两项一起开启后 LOAD 完成根 33→34，STORE 仍为 22。该对照的分支检查累计时间上升，单项收益未测。[选择图与切片对照][stage3] |
| `coi_query_slicing` | `false` | 保留缺省和实现 | I6 递归与平铺各执行 3 次切片，另有 128 组随机约束与完整查询对照。两项一起开启的 4090 窗口没有覆盖历史根外查询最重阶段。[第 0 阶段矩阵][phase0] · [选择图与切片对照][stage3] |

## 实现位置

- 沿用仓库 `define_log_flags!` 的声明与生成方式。字段集中在 `define_path_merge_fields!`，TOML 类型、缺省值、区域及求解器选项和 CLI 覆盖均从声明生成。求解器选项原有的 Rust 导入路径可继续使用。[字段声明][schema] · [现有宏][log-macro]
- isarch 从生成的选项描述注册参数，并只应用用户显式传入的 CLI 覆盖。合并开关、区域步数预算、策略、访问偏序和求解器选项都经过这条入口。配置读入后统一校验 CLI 覆盖，`--region-step-budget` 的语法校验随之移至这一步。逐路径到限处置是 `execution_limits` 的公共字段，仍由原有策略解析。[CLI][cli] · [isarch 入口][main]
- TOML 继续严格检查未知字段。测试覆盖此前已删除的 `region_options`、`sym_bits`、`scalar_domain_persist` 与 `partial_commit_solver_unknown`。README 和 CLI 规范同步修正了基点上十项部分提交和宽度续接的缺省说明。[配置回归][config-tests] · [README][isla-readme] · [CLI 规范][isla-cli-doc]

## 验证

- TDD 先添加 TOML 与 CLI 对照、旧字段拒绝及缺省值检查。单独运行对照用例时，基点编译因缺少新的 `SolverOptions::from_config` 退出 101。该用例还检查四个求解字段从配置进入运行时选项。[红测][red]
- `make -C isla test-path-merge` 覆盖 88 个场景、两套配置、两种位宽及三种模式，共 1,056 格。与同基点留存的矩阵逐格对比，状态、完成路径数、错误详情、守卫分组差异及诊断计数全部一致。两侧均为 1,020 PASS、24 XFAIL、12 TODO。工作树数据盘出现 Btrfs 元数据写入等待后，复用已构建的 property 二进制和 Sail 插件，在内存盘重新执行同一 Make 目标，保留每格 30 秒外限。复跑退出 0。[基点矩阵][baseline] · [候选矩阵][matrix] · [逐格比较][comparison]
- `cargo test --locked --no-fail-fast -p isla-lib -p isla -- --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check --test-threads=12` 退出 0。`isla-lib` 通过 1,509 项单元测试、54 项集成测试、3 项文档测试，27 项按既有标记忽略，1 项基点已知失败按简报跳过。`isla` 通过 374 项，含 26 项 isarch 二进制测试。[Rust 日志][rust]
- `make solve-MRET THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s SOLVE_TOTAL=1` 的首次冒烟在终值求解触及逐路径限时。复用同一发布构建，运行 `make -o build-isarch solve-MRET THREADS=32 SOLVE_TIMEOUT=60s OUTER_TIMEOUT=75s SOLVE_TOTAL=1`，退出 0。约 3 秒完成，产出 `Retire_Success` 和 `Illegal_Instruction` 各一条。执行错误、求解超时和未完成路径均为 0。[首轮日志][mret-first] · [结果及输入来源][mret]
- 已执行 `cargo fmt`。`cargo fmt --check` 和 `git diff --check 9b21fb84..HEAD` 均通过。[格式日志][fmt]

矩阵使用 Sail 0.20.1（`446fb477`）、Dune 3.20.2、Rust 1.93.1 和官方 Z3 5.4.0（`d6c9b4fbb`）。MRET 使用冻结的 RV64D IR（Sail-RISC-V `2edce019`、VLEN=128、ELEN=64，SHA-256 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`）及工作树的 `configs/riscv64_difftest.toml`。[IR 来源][stage3] · [MRET 实参][mret]

本轮验收范围为 Rust、Sail 矩阵和 MRET。所有本任务进程已退出。代码提交保留在本地私有分支。

[schema]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/config/path_merge.rs
[log-macro]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/log.rs#L54
[cli]: ../../.worktree/isla-config-single-def-20261128/src/isarch/region_options.rs
[main]: ../../.worktree/isla-config-single-def-20261128/src/isarch_main.rs
[config-tests]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/config.rs
[isla-readme]: ../../.worktree/isla-config-single-def-20261128/README.md
[isla-cli-doc]: ../../.worktree/isla-config-single-def-20261128/specs/isarch-cli.md#探索路径的限时与求解失败
[reason-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/speculation.rs#L386
[finite-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs#L136
[width-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/region_consumer_tests.rs#L353
[range-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/smt/dedup/tests.rs#L358
[ctor-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/symbolic_ctor_unwrap_tests.rs#L56
[poison-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/region_poison_slots_tests.rs#L30
[prune-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/prune_constant_branch_tests.rs
[call-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/executor/tests/region_merge_tests.rs#L6824
[ground-test]: ../../.worktree/isla-config-single-def-20261128/isla-lib/src/smt/finite_domain/incremental_rewrite_tests.rs#L13
[defaults-a]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on.md
[unknown]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-split.md
[width]: ../../docs/RESULTS.md#2026-11-24-纯包装调用后的定长汇合
[scalar-loop]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on-1124.md
[obligations]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#范围义务的延后证明
[batch2]: ../../docs/RESULTS.md#2026-11-19-第二批路径合并缺省开启
[phase0]: result-phase0.md
[concrete]: ../../docs/RESULTS.md#2026-11-19-具体值合并缺省开启
[ground]: ../../docs/RESULTS.md#2026-11-24-有限域候选直接求值
[ground-remeasure]: ../../docs/RESULTS.md#2026-11-24-有限域候选直接求值的-4090-复测
[stage3]: ../../docs/RESULTS.md#2026-11-24-增量选择图与根出口约束切片
[rewrite]: ../../docs/RESULTS.md#2026-11-19-全符号-load-的载荷拒绝与-pma-对照
[red]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/tdd-red.log
[mret-first]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/mret-30s.log
[mret]: ../../.worktree/isla-config-single-def-20261128/output/rv64_zMRET.json
[fmt]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/fmt.log
[baseline]: ../../.worktree/isla-loop-capability-matrix-20261128/baseline/results/results.json
[matrix]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/matrix-final/results.json
[comparison]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/matrix-comparison.json
[rust]: ../../.worktree/isla-config-single-def-20261128/artifacts/config-single-def/rust-tests.log
