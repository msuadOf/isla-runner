# 路径合并回归与代码编号清理（2026-11-30）

已改名 **110 个场景和 130 个形状文件**，按功能分到 8 个子目录。两轮矩阵各 **1,320 PASS**，按新旧名称对照后 **1,320 格逐格一致**。两个提交共涉及 347 个文件，其中 297 个改名、50 个原位修改。 [逐格对照](../../output/path-merge-scenario-names/matrix-comparison.tsv) · [文件清单](../../output/path-merge-scenario-names/changed-files.tsv)

## 实施与提交

- 场景分组来自直接上级目录，场景名来自文件名，保留现有正则筛选入口。目录负责表达功能分组，已有输出仍按场景名索引。运行器拒绝重复场景名，避免共用输出目录。循环元数据、诊断和逐格期望由 `loops` 分组启用。两项新增单测分别覆盖元数据与路径名一致性，以及分组发现、筛选和重名。
- 除这 240 个场景文件之外，还改名了 34 个内层合并夹具文件和 23 个带批次编号的 Rust／Python 文件。110 个 Sail 场景的执行代码及行数相同，130 个守卫规格文件字节一致。34 个内层合并夹具字节一致，共用 Sail 夹具只改注释。README 已补齐 110 个场景索引。
- 工作树为 `.worktree/isla-label-cleanup26-20261129`，分支为 `perf/label-cleanup26-20261129`。基线是当时 isarch 的头 `918de317`。场景提交为 `52bcb175`（`refactor(path-merge): 回归场景按功能命名与分组`），代码清理提交为 `96f0b872`（`refactor(test): 测试名与注释改用功能描述`）。两笔均在私有分支。

## 验证

| 验证 | 结果 |
| --- | --- |
| 从两个冻结工作树的上层运行 `make -C isla -j4 test-path-merge` | 基线 `918de317` 用时 623.61 秒，改名提交 `52bcb175` 用时 632.02 秒。均退出 0。每轮覆盖 110 场景 × B64／B129 × default／long × off／recursive／flat，全部通过。 |
| `cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` | 最终提交 `96f0b872` 退出 0。库单测 1,587 通过、27 忽略、3 按命令过滤，另有 54 项集成测试和 3 项文档测试通过。 |
| `python3 -m unittest discover -s test/path-merge` | 最终提交 35 项通过。 |
| `ruby test/run_tests.rb --property-filter '^nested_merge_' --property-bin-dir <测试二进制目录>` | 54 项通过，覆盖两个位宽和三种模式，包含预期找到反例的规格。 |
| `cargo fmt`、`cargo fmt --check`、`git diff --check 918de317 HEAD` | 全部退出 0。 |

两次矩阵都由 scheduler 派到本机，以复用本机 Sail 0.20.1（`446fb477`）、Z3 `d6c9b4fbb` 和 Cargo 构建缓存。每次 property 运行使用 `-T 2`，每条外部命令限时 30 秒，每轮 scheduler 外限 1,800 秒。逐格比较了完整 `results.json` 记录，包括完成路径数、错误、路径断言、诊断、执行计数和已登记的循环观测。静态循环报告的 12 格含源文件路径，按对照表统一路径后逐字段比较，源码行号原样核对。库测试使用同一 Z3。本机 scheduler 后续被另一项长任务占用，已取消本任务未派发的库测试项。暖编译实测 54.51 秒，随后在本机用 120 秒外限运行正式库测试，库单测用时 75.44 秒。 [基线原始结果](../../output/path-merge-scenario-names/baseline/results.json) · [改名原始结果](../../output/path-merge-scenario-names/candidate/results.json) · [基线调度](../../output/path-merge-scenario-names/baseline/scheduler-results.jsonl) · [改名调度](../../output/path-merge-scenario-names/candidate/scheduler-results.jsonl) · [IR 来源哈希](../../output/path-merge-scenario-names/matrix-ir-sha256.tsv) · [库测试](../../output/path-merge-scenario-names/rust-library.log) · [库测试取消记录](../../output/path-merge-scenario-names/rust-library.scheduler.log) · [Python 红测](../../output/path-merge-scenario-names/unit-red.log) · [Python 绿测](../../output/path-merge-scenario-names/unit-final.log) · [Ruby 复验](../../output/path-merge-scenario-names/nested-property.log)

## 附录一　旧编号与新文件名

路径以 `test/path-merge/scenarios/` 为基准。同一场景的 `.shape` 和 `.off.shape` 随 Sail 文件移动，沿用新文件的主名。基线有两个不同的 I7 场景，按旧文件名分别列出。基线没有 L18 文件。

| 旧文件名 | 新文件名 |
| --- | --- |
| `A1-concrete-diff-bits.sail` | `values/value-concrete-diff-bits.sail` |
| `A2-equal-int.sail` | `values/equal-int.sail` |
| `A3-concrete-diff-string.sail` | `values/concrete-diff-string.sail` |
| `A4-distinct-int.sail` | `values/distinct-int.sail` |
| `A5-equal-string.sail` | `values/equal-string.sail` |
| `A6-two-symbols.sail` | `values/two-symbols.sail` |
| `A7-mixed-bits.sail` | `values/mixed-bits.sail` |
| `A8-boolean.sail` | `values/boolean.sail` |
| `A9-distinct-width.sail` | `values/distinct-width.sail` |
| `A10-struct.sail` | `values/struct.sail` |
| `A11-vector.sail` | `values/vector.sail` |
| `A12-list.sail` | `values/list.sail` |
| `A13-option-tag.sail` | `values/option-tag.sail` |
| `A14-union-equal.sail` | `values/union-equal.sail` |
| `A15-union-payload.sail` | `values/union-payload.sail` |
| `A16-union-tag.sail` | `values/union-tag.sail` |
| `A17-union-width.sail` | `values/union-width.sail` |
| `A18-union-string.sail` | `values/union-string.sail` |
| `A19-enum.sail` | `values/enum.sail` |
| `A20-init-slot.sail` | `values/init-slot.sail` |
| `A21-mixed-int.sail` | `values/mixed-int.sail` |
| `A22-equal-symbol.sail` | `values/equal-symbol.sail` |
| `A23-symbolic-level-mask.sail` | `values/symbolic-level-mask.sail` |
| `A24-symbolic-bitwidth-abstract.sail` | `values/symbolic-bitwidth-abstract.sail` |
| `A25-callee-result-match.sail` | `values/callee-result-match.sail` |
| `B1-nested-diamond.sail` | `control/nested-diamond.sail` |
| `B2-diamond.sail` | `control/diamond.sail` |
| `B3-implicit-else.sail` | `control/implicit-else.sail` |
| `B4-three-match.sail` | `control/three-match.sail` |
| `B5-one-inner.sail` | `control/one-inner.sail` |
| `B6-early-return.sail` | `control/early-return.sail` |
| `B7-pure-call.sail` | `control/pure-call.sail` |
| `B8-write-call.sail` | `control/write-call.sail` |
| `B9-read-call.sail` | `control/read-call.sail` |
| `B10-unequal-loops.sail` | `control/unequal-loops.sail` |
| `B11-assert-leaf.sail` | `control/assert-leaf.sail` |
| `B12-caught-exception.sail` | `control/caught-exception.sail` |
| `B13-loop-early-store-return.sail` | `control/loop-early-store-return.sail` |
| `B14-bounded-loop-common-tail.sail` | `control/bounded-loop-common-tail.sail` |
| `B15-transparent-exception-wrapper.sail` | `control/transparent-exception-wrapper.sail` |
| `C1-same-register-diff-value.sail` | `state-events/same-register-diff-value.sail` |
| `C2-different-memory-events.sail` | `state-events/different-memory-events.sail` |
| `C3-symbolic-memory-read.sail` | `state-events/symbolic-memory-read.sail` |
| `C4-disjoint-writes.sail` | `state-events/disjoint-writes.sail` |
| `C5-register-read.sail` | `state-events/register-read.sail` |
| `C6-store-same.sail` | `state-events/store-same.sail` |
| `C7-store-address.sail` | `state-events/store-address.sail` |
| `C8-load-same.sail` | `state-events/load-same.sail` |
| `C9-load-address.sail` | `state-events/load-address.sail` |
| `C10-load-conditional.sail` | `state-events/load-conditional.sail` |
| `C11-memory-order.sail` | `state-events/memory-order.sail` |
| `C12-local-reassign.sail` | `state-events/local-reassign.sail` |
| `C13-let-scope.sail` | `state-events/let-scope.sail` |
| `C14-register-order.sail` | `state-events/register-order.sail` |
| `C15-unreachable-reset.sail` | `state-events/unreachable-reset.sail` |
| `C16-shared-fault.sail` | `state-events/shared-fault.sail` |
| `C17-register-ram-order.sail` | `state-events/register-ram-order.sail` |
| `D1-four-fragments.sail` | `join-grouping/four-fragments.sail` |
| `D2-five-fragments.sail` | `join-grouping/five-fragments.sail` |
| `D3-i64-bridge.sail` | `join-grouping/i64-bridge.sail` |
| `D4-union-bridge.sail` | `join-grouping/union-bridge.sail` |
| `D5-overlap.sail` | `join-grouping/overlap.sail` |
| `D6-four-register-reads.sail` | `join-grouping/four-register-reads.sail` |
| `D7-five-labels.sail` | `join-grouping/five-labels.sail` |
| `D8-permute-five.sail` | `join-grouping/five-leaves-ready-order.sail` |
| `D9-union-other-tree.sail` | `join-grouping/union-other-tree.sail` |
| `E1-match-width.sail` | `width/match-width.sail` |
| `E2-mapping-width.sail` | `width/mapping-width.sail` |
| `E3-extend-width.sail` | `width/extend-width.sail` |
| `E4-vpn-index.sail` | `width/vpn-index.sail` |
| `E5-translate-result.sail` | `width/translate-result.sail` |
| `E6-two-consumers.sail` | `width/two-consumers.sail` |
| `F1-union-width-tag.sail` | `width/union-width-tag.sail` |
| `F2-union-width-append.sail` | `width/union-width-append.sail` |
| `G1-affine-slice.sail` | `width/affine-slice.sail` |
| `G2-chosen-slice-size.sail` | `width/chosen-slice-size.sail` |
| `G3-descending-index.sail` | `width/descending-index.sail` |
| `H1-symbolic-read-size.sail` | `symbolic-width/symbolic-read-size.sail` |
| `H2-symbolic-write-size.sail` | `symbolic-width/symbolic-write-size.sail` |
| `H3-symbolic-store-or-device.sail` | `symbolic-width/symbolic-store-or-device.sail` |
| `H4-translate-store-exit.sail` | `symbolic-width/translate-store-exit.sail` |
| `H5-split-store-loop.sail` | `symbolic-width/split-store-loop.sail` |
| `H6-positive-width-common-tail.sail` | `symbolic-width/positive-width-common-tail.sail` |
| `H7-device-access-width.sail` | `symbolic-width/device-access-width.sail` |
| `I1-two-level-inner-incompatible.sail` | `incompatible/two-level-inner-incompatible.sail` |
| `I2-four-level-middle-incompatible.sail` | `incompatible/four-level-middle-incompatible.sail` |
| `I3-fewest-paths-equivalent-fragments.sail` | `incompatible/fewest-paths-equivalent-fragments.sail` |
| `I4-no-over-merge-distinct-labels.sail` | `incompatible/no-over-merge-distinct-labels.sail` |
| `I5-prefix-kept-after-midregion-failure.sail` | `incompatible/prefix-kept-after-midregion-failure.sail` |
| `I6-coi-independent-assertion.sail` | `incompatible/coi-independent-assertion.sail` |
| `I7-overlay-vector.sail` | `incompatible/overlay-vector.sail` |
| `I7-top-level-dead-string-split.sail` | `incompatible/top-level-dead-string-split.sail` |
| `I8-sequential-top-level-product.sail` | `incompatible/sequential-top-level-product.sail` |
| `L1-fixed-loop-body-merge.sail` | `loops/fixed-loop-body-merge.sail` |
| `L2-split-count-then-remerge.sail` | `loops/split-count-then-remerge.sail` |
| `L3-same-control-diff-data.sail` | `loops/same-control-diff-data.sail` |
| `L4-control-and-data.sail` | `loops/control-and-data.sail` |
| `L5-nested-inner-count.sail` | `loops/nested-inner-count.sail` |
| `L6-decided-merge-condition.sail` | `loops/decided-merge-condition.sail` |
| `L7-round-guard-no-growth.sail` | `loops/round-guard-no-growth.sail` |
| `L8-bounded-early-exit.sail` | `loops/bounded-early-exit.sail` |
| `L9-unbounded-symbolic-count.sail` | `loops/unbounded-symbolic-count.sail` |
| `L10-reassigned-loop-control.sail` | `loops/reassigned-loop-control.sail` |
| `L11-prior-write-controls-exit.sail` | `loops/prior-write-controls-exit.sail` |
| `L12-reused-control-and-exit-data.sail` | `loops/reused-control-and-exit-data.sail` |
| `L13-while-zero-repeat-first.sail` | `loops/while-zero-repeat-first.sail` |
| `L14-finite-recursion.sail` | `loops/finite-recursion.sail` |
| `L15-split-loop-shared-exit.sail` | `loops/loop-split-shared-exit.sail` |
| `L16-shared-first-read.sail` | `loops/loop-split-shared-first-read.sail` |
| `L17-descending-first-read.sail` | `loops/loop-split-descending-first-read.sail` |
| 新增（无旧编号，原为 `comparison-guarded-merge.sail`） | `control/comparison-guarded-merge.sail` |

内层合并夹具位于 `test/property/`。每项的 Sail 文件、模式选项和已有形状文件使用同一个新主名。

| 旧主名 | 新主名 |
| --- | --- |
| `nested_merge_s1` | `nested_merge_shared_pair_tags` |
| `nested_merge_s1_control` | `nested_merge_uniform_c_tag` |
| `nested_merge_s2` | `nested_merge_uniform_b_tag` |
| `nested_merge_s3` | `nested_merge_distinct_tags` |
| `nested_merge_s4` | `nested_merge_three_levels` |
| `nested_merge_s5` | `nested_merge_callee_tags` |
| `nested_merge_s6` | `nested_merge_wrapped_middle_tags` |
| `nested_merge_s6_boundary` | `nested_merge_middle_tags` |

## 附录二　代码中的编号清单

从基线用 `git grep -nIE` 搜索编号、批次词、方案步骤和任务名，再按命中的位置检查语义。搜索结果包含寄存器、位宽、符号变量、日志数据和版本号。 [基线逐行搜索清单](../../output/path-merge-scenario-names/code-grep-baseline.txt) · [补充搜索](../../output/path-merge-scenario-names/code-number-audit.txt) · [全部 Rust／Python 改动逐行对照](../../output/path-merge-scenario-names/code-cleanup.diff)

| 旧编号或批次名 | 位置与处理 |
| --- | --- |
| A–I、L 组 | `test/path-merge/run_scenarios.py` 和单测。组别取目录，场景名取文件名，循环判据按 `loops` 启用。 |
| D8 | `region_join_plan_tests.rs` 的用例改为 `region_join_plan_groups_five_leaves_equally_in_stack_and_fifo_order`。 |
| A1 | `config.rs`、`merge_predict.rs`、`sample_budget.rs`、`src/isarch/samples.rs`。测试名直接描述终值查询限时、无预算缺省、大分量精确预测、流式输出和预算停止。 |
| F2、F4、F5、F9、E1、E2、I1、I2–I5、M0–M2、C1、C4、G3、L2 | 区域合并、准入、事件、守卫类枚举、预测、形状统计、样本与原语。测试、子进程参数、临时文件和诊断改为描述具体功能，例如 `global_state_vector_update_out_of_bounds_keeps_error_leaf`、`filtered_join`、`ISLA_REGION_FORCE_CASE`。测量脚本的环境变量沿用原参数含义，名称改为 `ISLA_REGION_MEASUREMENT_*`。 |
| W2、W3、W5–W10、W13、W17、W21、W22、W24 campaign、F3/F4、B2/B3、P1–P3、S1/S2 | `config.rs`、`executor.rs`、数组内存、求解入口、CSR、PMA、编码分片和候选值说明。用固定大小或符号 PMA、判死区域、派生位、寄存器写回等实际概念表述。 |
| `phase0`、`step1`、`step2`、步骤说明 | 准入夹具改为按强制准入、常量可达性和回边命名。汇编名称转换的两个 Rust 辅助函数改为 `symbolic_execute_assembly_names` 和 `merge_assembly_name_results`，仓内调用同步，外层转换入口沿用原名。 |
| `review3`–`review37` 中出现的编号 | 改名执行器测试模块、Rust 集成测试、合成夹具符号、独立 Python 回归运行器和运行器原有日志目录变量。测试模块按位向量边界、合并后读取、候选相关性、构造子错误等功能命名。已有 Isla 验证记录中的命令继续对应原受测提交。 |
| `fuzz-step2`、`fuzz-step4` 的新建测试目录及备份 Python 的 `step4`、`step5`、`step7`、`step8`、`e2_campaign` | Rust 测试目录改为 `output/fuzz-unit/`。Python 备份脚本只改文件名、导入、测试名、说明和临时目录名。改名后的 PPN 偏好单测 2 项通过。 [日志](../../output/path-merge-scenario-names/legacy-python.log) |

保留实际对象中的数字，例如 `B64`、`I128`、`Sv39`、页表级别 `L1/L2`、两阶段翻译 `S1/S2`、寄存器名、Sail 函数、指令名和字节值。旧日志中的 `M1/M2/M5` 与 `m2_mode` 是重放输入的格式，Python 备份入口的 `--e2-experiment`、`E2.toml`、`-e2` 配置标识及 `fuzz-step*` 输入路径指向现有接口或归档。保留这些引用以便验证与读取既有材料。

## 变基与补充复验（2026-11-30）

分支 `perf/label-cleanup26-20261129` 已变基到交付时的 isarch 头 `d1092d0d`，提交为 `282afcff`（回归场景按功能命名与分组）和 `8f8ff189`（测试名与注释改用功能描述）。先在 `3c8a80b2` 解决运行器冲突，场景分组仍从目录读取，同时保留上游 `expect_native_checks` 的元数据校验、诊断开关和逐行计数判据。新场景及守卫规格放入 `control/`，README 已补索引与字段说明。Sail 执行代码、守卫规格内容和判据对应的第 28 行相同。随后变基到 `d1092d0d` 时两笔补丁均一致，逐项核对见范围差异。另已核对 `ok-branch34` 工作树的基点是 `d1092d0d`。 [首次冲突及场景迁移差异](../../output/path-merge-scenario-names-current/range-diff.txt) · [第二次变基差异](../../output/path-merge-scenario-names-current/range-diff-latest.txt)

| 验证 | 实测结果 |
| --- | --- |
| 完整矩阵 | `d1092d0d` 与 `8f8ff189` 各有 1,332 PASS。111 个场景覆盖两种位宽、两套配置、三种模式。按对照表统一场景名和静态诊断中的源码路径后，1,332 格的所有字段逐格相同。新场景 12 格通过，off 有两条完成路径，recursive 和 flat 各有一条。八个合并格均满足第 28 行原生查询为零。 |
| `cargo test --offline --locked --no-fail-fast -p isla-lib` | 退出 0。1,594 项库单测、54 项集成测试和 3 项文档测试通过，27 项按项目标记忽略，0 项过滤。`i128_to_i64` 匹配的三项也在 `d1092d0d` 单独复验通过。 |
| `python3 -m unittest discover -s test/path-merge` | 35 项通过。 |
| `cargo fmt --check`、`git diff --check d1092d0d HEAD` | 均退出 0。 |

两轮矩阵各先构建一次工具，再从上层用 `make -C isla test-path-merge` 的筛选入口分四组并行运行，合并时核对 1,332 个不同的场景、位宽、配置与模式组合。工具为 Sail 0.20.1（`446fb477`）和 Z3 `d6c9b4fbb`。每次 property 使用 `-T 2`，每条外部命令限时 30 秒。常用本机调度器当时已有其他任务，故沿用仓库已有的独立本机调度配置。两轮矩阵和库测试均由 scheduler 收尾，矩阵外限各 1,800 秒，实测 252.41 秒和 264.78 秒，库测试外限 600 秒。前一个基点 `3c8a80b2` 的 1,332 格基线通过，基点更新后结束其候选运行，以 `d1092d0d` 的新对照作为交付证据。 [逐格对照](../../output/path-merge-scenario-names-current/matrix-comparison.tsv) · [基线结果](../../output/path-merge-scenario-names-current/baseline/results.json) · [候选结果](../../output/path-merge-scenario-names-current/candidate/results.json) · [IR 来源哈希](../../output/path-merge-scenario-names-current/matrix-ir-sha256.tsv) · [库测试](../../output/path-merge-scenario-names-current/library.log) · [基线库定向复验](../../output/path-merge-scenario-names-current/library_baseline.log) · [Python 单测](../../output/path-merge-scenario-names-current/python.log) · [调度终态](../../output/path-merge-scenario-names-current/scheduler-results.jsonl)
