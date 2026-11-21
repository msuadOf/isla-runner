# 2026-11-19 工作树清理

已移除 **55 个 Git 工作树**，删除 **37 个已并入分支**，保留 **46 个附加工作树**。 /data1 在清理后复测的可用空间净增 **139.26 GiB**（137.47 GiB → 276.73 GiB）。

`target-pma-query` 构建目录已删除。

删除的已并入分支

- .。`feat/codex-supervisor-20261119`、`docs-evidence-cleanup`、`fix/solver-timeout-exit-code-20261118`。
- isla。`perf/bv-rewrite-default-20261119`、`perf/candidates-20261119`、`perf/concrete-default-on-20261119`、`perf/consumer-no-split-20261119`、`perf/defaults-batch2-20261119`、`perf/fd-prefix-20261119`、`perf/filtered-exception-isarch-20261118`、`perf/finite-domain-enum-20261118`、`perf/group-merge-20261119`、`perf/load-dag-20261119`、`perf/load-inflight-20261119`、`test/merge-fill-20261119`、`test/merge-runner-events-20261119`、`test/merge-satp-20261119`、`test/merge-scenarios-20261119`、`test/merge-tighten-20261119`、`fix/no-limits-final-20261119`、`perf/nosmt-long-20261119`、`perf/nosmt-long2-20261119`、`perf/nosmt-long3-20261119`、`perf/pmpcheck-cost-20261119`、`perf/pmpcheck-cost2-20261119`、`perf/read-size-20261119`、`fix/region-read-event-20261119`、`test/sail-nested-merge-20261118`、`perf/slice-endpoints-20261119`、`perf/smt-rewrite-20261118`、`perf/solver-timeout-dead-20261118`、`perf/state-effect-20261119`、`fix/fullsym-timeout-20261115`、`fix/fullsym-segment-profile-20261116`、`perf/union-width-20261119`。
- sail-riscv。`primitive/abc-model-20261112`、`fix/sail-revert-symbolic-patterns-20261118`。

## 判定依据

- 读取三个仓库的 Git 工作树清单。用提交祖先关系核对是否已并入父仓 master 或子模块 isarch，逐一检查 detached HEAD 是否有本地分支包含。
- 监督器列出的在运行任务为 `worktree-cleanup`。按任务记录的路径核对候选，用 pgrep 及可读的进程工作目录、打开文件和映射查本机占用。
- 扫描 scheduler 当前队列、历史和运行目录中的文本，以及 scheduler 配置、提交请求和队列文件。嵌套路径同时检查外层工作树名。发现引用即保留，删除前再次检查当前队列和运行文件。
- 核对暂存、工作区、未跟踪和被忽略的文件。按构建规则识别 Python 缓存、Sail 插件和测试生成的 IR，以及带 Cargo 缓存标记的两个自定义 target。未知文件和仍待审的工作树保留。
- 证据通过同盘重命名移回原路径。根目录 Markdown、日志、JSON 及报告引用的旧头证据 artifacts-old-eb34aa2a 一并保留。对指向待删除内容的有效证据软链接，保留整个工作树。
- 父仓 float、memory、T2 工作树与产物，以及 target-isarch-check、isla/target、target-ablation、target-judge-cost 受保护。

## 逐项清单

| 仓库 | 路径 | 分支或提交 | 清理前占用 | 结果 | 依据 |
| --- | --- | --- | ---: | --- | --- |
| . | `.` | `master` | — | 保留 | 主检出 |
| . | `.worktree/atomic-20261115` | `feat/atomic-20261115`（未并入，保留） | 0.35 GiB | 保留 | STATUS.md 列为三仓原子特性待审，含 testcase 前置 LR 缺口。含另一个登记的子模块工作树 |
| . | `.worktree/codex-supervisor-20261119` | `feat/codex-supervisor-20261119` | 0.25 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| . | `.worktree/docs-evidence-cleanup` | `docs-evidence-cleanup` | 0.25 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| . | `.worktree/int-vector-r84` | `codex/int-vector-r84`（已并入，保留） | 1.03 GiB | 保留 | 有未提交或忽略的非证据文件。scheduler 引用。命中 166 份 scheduler 文件。非证据文件 347 项，含 `?? bin`、`?? integration-v1`、`?? ir-carry-v1`、`?? model-carry-v1`、`?? run`、`?? unconfirmed-audit` |
| . | `.worktree/parent-sched-sessions-20261119` | `feat/scheduler-sessions-20261119`（已并入，保留） | 0.35 GiB | 保留 | STATUS.md 列为待审文档差异。有未提交或忽略的非证据文件。非证据文件 1 项，含 `!! scheduler/runtime` |
| . | `.worktree/parent-solver-timeout-20261118` | `fix/solver-timeout-exit-code-20261118` | 0.25 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| . | `.worktree/runner-no-limits-20261118` | `fix/runner-workaround-refs-no-limits-20261118`（已并入，保留） | 0.25 GiB | 保留 | STATUS.md 列为待核对工作区文档差异。有未提交或忽略的非证据文件。非证据文件 1 项，含 `!! scheduler/runtime` |
| . | `.worktree/runner-no-limits-final-20261119` | `fix/no-limits-final-20261119`（已并入，保留） | 0.25 GiB | 保留 | STATUS.md 列为待审文档差异。有未提交或忽略的非证据文件。非证据文件 1 项，含 `!! scheduler/runtime` |
| isla | `.git/modules/isla` | `isarch` | — | 保留 | 主检出 |
| isla | `.worktree/atomic-20261115/isla` | `feat/atomic-20261115`（未并入，保留） | 0.00 GiB | 保留 | STATUS.md 列为三仓原子特性待审，含 testcase 前置 LR 缺口。有未提交或忽略的非证据文件。非证据文件 1 项，含 `!! .tmp` |
| isla | `.worktree/fuzz-exp-loop-20261119` | `fuzz/exp/loop-feedback-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/fuzz-feat-domain-20261119` | `fuzz/feat/common-input-domain-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/fuzz-feat-initobs-20261119` | `fuzz/feat/initial-observation-reuse-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/fuzz-feat-ptrecord-20261119` | `fuzz/feat/pt-construction-record-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/fuzz-feat-witness-20261119` | `fuzz/feat/loop-witness-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/fuzz-loop-observer-20261119` | `fuzz/feat/ablation-observer-agreement-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/isla-ablation-20261114` | detached `4c3557c4` | — | 保留 | T2 排除项 |
| isla | `.worktree/isla-ablation-judge` | `fuzz/feat/ablation-base-20261119` | — | 保留 | T2 排除项 |
| isla | `.worktree/isla-bvrewrite-default-20261119` | `perf/bv-rewrite-default-20261119` | 7.17 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-cachefuzz-20261112` | `feat/cache-fuzz-20261112` | — | 保留 | T2 排除项 |
| isla | `.worktree/isla-candidates-20261119` | `perf/candidates-20261119` | 0.09 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-concrete-default-20261119` | `perf/concrete-default-on-20261119` | 6.82 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-consumer-no-split-20261119` | `perf/consumer-no-split-20261119` | 6.32 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-defaults-batch2-20261119` | `perf/defaults-batch2-20261119` | 7.58 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-fd-prefix-20261119` | `perf/fd-prefix-20261119` | 0.54 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-filtered-exc-isarch-20261118` | `perf/filtered-exception-isarch-20261118` | 5.01 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-filtered-exc-isarch-baseline-20261118` | detached `77cc26fe` | 3.25 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-finite-domain-20261118` | `perf/finite-domain-enum-20261118` | 11.19 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-flat-merge-20261118` | `exp/flat-merge-20261118`（已并入，保留） | 3.22 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 1 项，含 `!! .cargo` |
| isla | `.worktree/isla-group-merge-20261119` | `perf/group-merge-20261119` | 5.16 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-int-vector-r84` | `codex/int-vector-memory-r84`（已并入，保留） | 0.09 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 54 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`、` M docs/RESULTS.md` |
| isla | `.worktree/isla-integration-20261110` | `feat/isarch-integration-20261110`（已并入，保留） | 31.96 GiB | 保留 | 有未提交或忽略的非证据文件。scheduler 引用。命中 1 份 scheduler 文件。非证据文件 141 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`、` M docs/RESULTS.md` |
| isla | `.worktree/isla-load-dag-20261119` | `perf/load-dag-20261119` | 6.53 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-load-inflight-20261119` | `perf/load-inflight-20261119` | 1.05 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-loop-merge-20261110` | `feat/loop-region-merge`（已并入，保留） | 1.09 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 2 项，含 `!! agents/loop_region_merge/smoke-m2/output`、`!! outputs` |
| isla | `.worktree/isla-merge-all-20261118` | `exp/merge-all-candidates-20261118`（未并入，保留） | 7.94 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-merge-fill-20261119` | `test/merge-fill-20261119` | 2.10 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-merge-runner-events-20261119` | `test/merge-runner-events-20261119` | 2.25 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-merge-satp-20261119` | `test/merge-satp-20261119` | 2.10 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-merge-scaffold-20261119` | `test/merge-scenarios-20261119` | 0.09 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-merge-tighten-20261119` | `test/merge-tighten-20261119` | 2.11 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-no-limits-final-20261119` | `fix/no-limits-final-20261119` | 12.54 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-nosmt-long-20261119` | `perf/nosmt-long-20261119` | 1.19 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-nosmt-long2-20261119` | `perf/nosmt-long2-20261119` | 1.38 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-nosmt-long3-20261119` | `perf/nosmt-long3-20261119` | 2.48 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-on-demand-20261118` | `exp/on-demand-solve-20261118`（未并入，保留） | 0.09 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 2 项，含 `?? agents/on_demand_solve_20261118`、`?? isla-lib/src/smt/on_demand_tests.rs` |
| isla | `.worktree/isla-on-demand-retest-20261119` | `exp/on-demand-retest-20261119`（未并入，保留） | 6.97 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-path-cache-20261110` | `feat/isarch-path-cache`（已并入，保留） | 7.79 GiB | 保留 | 证据软链接 output/path-cache/acceptance/make/scripts 仍依赖待删路径 |
| isla | `.worktree/isla-pma-query-20261117` | `fix/fullsym-pma-query-20261117`（未并入，保留） | 0.09 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-pmp-judge` | `fix/pmp-judge-samples-20261117`（未并入，保留） | 2.37 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-pmpcheck-cost-20261119` | `perf/pmpcheck-cost-20261119` | 7.11 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-pmpcheck-cost2-20261119` | `perf/pmpcheck-cost2-20261119` | 10.91 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-progress-metric-20261118` | detached `220d30c1` | 1.14 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-quickfail-20261110` | `fix/isarch-quick-failures`（已并入，保留） | 19.61 GiB | 保留 | 有未提交或忽略的非证据文件。本机进程引用。进程 PID 827305 fd。非证据文件 251 项，含 `?? diag`、`!! diag/ADDIW/default/output`、`!! diag/ADDIW/qfaufbv/output`、`!! diag/ADDIW/vs-default/output`、`!! diag/ADDIW/vs-qfaufbv/output`、`!! diag/BITYPE/qfaufbv/output` |
| isla | `.worktree/isla-randfill-20261112` | `feat/random-fill-20261112`（已并入，保留） | 9.94 GiB | 保留 | STATUS.md 列为与 T3 testcase 一起待审的随机填值候选。有未提交或忽略的非证据文件。非证据文件 39 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M agents/path_merge_call_support/fuzz-architecture.md`、` M agents/path_merge_call_support/fuzz-step3.md`、` M agents/path_merge_call_support/fuzz-step4.md`、` M agents/path_merge_call_support/fuzz-step8.md` |
| isla | `.worktree/isla-read-size-20261119` | `perf/read-size-20261119` | 6.19 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-readevent-20261119` | `fix/region-read-event-20261119` | 3.14 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-region-filtered-exc-20261118` | `perf/region-filtered-exception-20261118`（未并入，保留） | 5.74 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-sail-nested-old-20261118` | detached `966486b7` | 2.29 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 4 项，含 ` M isla-lib/src/smt.rs`、` M src/property.rs`、` M src/property129.rs`、`?? src/property`。HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-sail-nested-regression-20261118` | detached `1fa5b060` | 2.00 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-sail-nested-tests-20261118` | `test/sail-nested-merge-20261118` | 4.60 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-sail-revert-recheck-20261119` | `exp/sail-revert-recheck-20261119`（未并入，保留） | 0.09 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-sail-xfail-base-20261118` | detached `77cc26fe` | 2.02 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-slice-endpoints-20261119` | `perf/slice-endpoints-20261119` | 6.30 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-smt-rewrite-20261118` | `perf/smt-rewrite-20261118` | 0.09 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-solver-timeout-baseline-20261119` | detached `08585f92` | 0.09 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-solver-timeout-dead-20261118` | `perf/solver-timeout-dead-20261118` | 0.09 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-state-effect-20261119` | `perf/state-effect-20261119` | 0.77 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-summary-reuse-20261117` | `exp/pure-summary-20261117`（未并入，保留） | 0.09 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-testcase-20261112` | `feat/rust-testcase-20261112`（已并入，保留） | 5.65 GiB | 保留 | STATUS.md 列为 T3 未提交候选，并直接链接工作树中的交付报告。有未提交或忽略的非证据文件。非证据文件 21 项，含 ` M Cargo.lock`、` M Cargo.toml`、` M agents/findings.md`、` M docs/RESULTS.md`、` M specs/TODOs.md`、` M specs/isarch-cli.md` |
| isla | `.worktree/isla-timeout-20261115` | `fix/fullsym-timeout-20261115` | 4.66 GiB | 检出已移除，证据原位 | 非证据文件 59 项，含 `?? target-timeout`、`!! target-timeout/debug/.fingerprint`、`!! target-timeout/debug/build/ahash-64901e69e0362faf/out`、`!! target-timeout/debug/build/crossbeam-utils-85ecef43930cddb1/out`、`!! target-timeout/debug/build/crunchy-b1849b72281280e2/out`、`!! target-timeout/debug/build/indexmap-fe1384be5ba84399/out`。已用 git branch -d 删除 |
| isla | `.worktree/isla-timeout-assert-tip-20261117` | detached `96c41a82` | 0.09 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-timeout-exit-check-20261117` | `fix/fullsym-defer-exit-check-20261117`（未并入，保留） | 0.09 GiB | 保留 | 有未提交或忽略的非证据文件。scheduler 引用。命中 14 份 scheduler 文件。非证据文件 12 项，含 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/stats/region_progress.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/primop.rs`、` M isla-lib/src/primop_util.rs` |
| isla | `.worktree/isla-timeout-exit-check-baseline-20261117` | detached `26f76c97` | 0.09 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/isla-timeout-iter-defer` | `fix/fullsym-iter-defer-20261116`（已并入，保留） | 4.68 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 66 项，含 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/stats.rs`、` M isla-lib/src/executor/stats/merge_timing.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/smt.rs` |
| isla | `.worktree/isla-timeout-iter-memory` | `fix/fullsym-timeout-iter-memory-20261116`（已并入，保留） | 4.61 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 67 项，含 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/task.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/transaction.rs` |
| isla | `.worktree/isla-timeout-iter-probe` | `fix/fullsym-timeout-iter-probe-20261116`（已并入，保留） | 4.59 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 67 项，含 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/task.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/transaction.rs` |
| isla | `.worktree/isla-timeout-iter-proof` | `fix/fullsym-timeout-iter-proof-20261116`（已并入，保留） | 9.32 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 120 项，含 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/query.rs`、` M isla-lib/src/smt/transaction.rs`、`?? target-iter-proof`、`!! target-iter-proof/debug/.fingerprint`、`!! target-iter-proof/debug/build/ahash-64901e69e0362faf/out` |
| isla | `.worktree/isla-timeout-iter-query` | `fix/fullsym-iter-query-20261116`（已并入，保留） | 4.68 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 64 项，含 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/stats.rs`、` M isla-lib/src/executor/stats/merge_timing.rs`、` M isla-lib/src/smt.rs`、`?? isla-lib/src/executor/stats/region_progress.rs`、`?? target-iter-query` |
| isla | `.worktree/isla-timeout-iter-segment-dedup` | `fix/fullsym-segment-dedup-20261116`（已并入，保留） | 0.09 GiB | 保留 | scheduler 引用。命中 58 份 scheduler 文件 |
| isla | `.worktree/isla-timeout-iter-segment-profile` | `fix/fullsym-segment-profile-20261116` | 4.69 GiB | 检出已移除，证据原位 | 非证据文件 59 项，含 `?? target-segment-profile`、`!! target-segment-profile/debug/.fingerprint`、`!! target-segment-profile/debug/build/ahash-64901e69e0362faf/out`、`!! target-segment-profile/debug/build/crossbeam-utils-85ecef43930cddb1/out`、`!! target-segment-profile/debug/build/crunchy-b1849b72281280e2/out`、`!! target-segment-profile/debug/build/indexmap-fe1384be5ba84399/out`。已用 git branch -d 删除 |
| isla | `.worktree/isla-timeout-iter-subset` | `fix/fullsym-timeout-iter-subset-20261116`（已并入，保留） | 9.18 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 120 项，含 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/query.rs`、` M isla-lib/src/smt/transaction.rs`、`?? target-iter-subset`、`!! target-iter-subset/debug/.fingerprint`、`!! target-iter-subset/debug/build/ahash-64901e69e0362faf/out` |
| isla | `.worktree/isla-timeout-iter-undo` | `fix/fullsym-timeout-iter-undo-20261116`（已并入，保留） | 5.68 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 80 项，含 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/transaction.rs`、`?? target-iter-undo-cold`、`?? target-iter-undo`、`!! target-iter-undo-cold/debug/.fingerprint`、`!! target-iter-undo-cold/debug/build/ahash-64901e69e0362faf/out` |
| isla | `.worktree/isla-translate-stats-20261119` | `exp/translate-stats-20261119`（未并入，保留） | 1.68 GiB | 检出已移除，证据原位 | 通过预检 |
| isla | `.worktree/isla-translateaddr-20261119` | `perf/translateaddr-20261119`（已并入，保留） | 4.32 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 1 项，含 ` M isla-lib/src/executor/tests/region_merge_tests.rs` |
| isla | `.worktree/isla-union-width-20261119` | `perf/union-width-20261119` | 8.93 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| isla | `.worktree/isla-verify-20261118` | detached `fe2c9e08` | 0.09 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| isla | `.worktree/pathmerge-all-20261110/isla` | `exp/pathmerge-all-20261110`（已并入，保留） | 1.18 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 129 项，含 `?? agents/pathmerge_all_clauses_20261110`、`!! agents/pathmerge_all_clauses_20261110/runs/ADDIW/output`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32DSI/output`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32DSMI/output`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32ESI/output`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32ESMI/output` |
| isla | `.worktree/primop-20261112/isla` | `primitive/abc-20261112`（已并入，保留） | 1.80 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 87 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`、` M docs/RESULTS.md` |
| isla | `.worktree/seg-fix-20261112` | `fix/seg-20261112`（已并入，保留） | 16.85 GiB | 保留 | 有未提交或忽略的非证据文件。scheduler 引用。命中 157 份 scheduler 文件。非证据文件 85 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`、` M docs/RESULTS.md` |
| isla | `.worktree/wmvv-20261112` | `fix/wmvv-20261112`（已并入，保留） | 3.09 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 52 项，含 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`、` M docs/RESULTS.md` |
| sail-riscv | `.git/modules/sail-riscv` | `isarch` | — | 保留 | 主检出 |
| sail-riscv | `.worktree/atomic-20261115/sail-riscv` | `feat/atomic-20261115`（未并入，保留） | 0.00 GiB | 保留 | STATUS.md 列为三仓原子特性待审，含 testcase 前置 LR 缺口 |
| sail-riscv | `.worktree/fpexc-20261112/sail-riscv` | detached `0082b1bf` | 0.01 GiB | 保留 | detached HEAD 无本地分支包含 |
| sail-riscv | `.worktree/model-visg-lookup-r85` | `codex/visg-lookup-r85`（未并入，保留） | 0.01 GiB | 检出已移除，证据原位 | 通过预检 |
| sail-riscv | `.worktree/pathmerge-all-20261110/sail-riscv` | detached `cbb4766f` | 0.01 GiB | 检出已移除，证据原位 | HEAD 由 `isarch` 包含 |
| sail-riscv | `.worktree/primop-20261112/sail-riscv` | `primitive/abc-model-20261112` | 0.01 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| sail-riscv | `.worktree/sail-reserved-classify-20261117` | `fix/sail-reserved-classify-20261117`（未并入，保留） | 0.12 GiB | 保留 | STATUS.md 列为保留值分级待审 |
| sail-riscv | `.worktree/sail-revert-patterns-20261118` | `fix/sail-revert-symbolic-patterns-20261118` | 1.43 GiB | 检出已移除，证据原位 | 已用 git branch -d 删除 |
| sail-riscv | `.worktree/sail-riscv-ir-20261110` | `feat/sail-riscv-ir-20261110`（已并入，保留） | 0.01 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 8 项，含 ` M model/core/sys_regs.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail`、`?? model/extensions/FD/softfloat_symbolic.sail`、`?? model/extensions/FD/softfloat_symbolic_f16.sail`、`?? model/extensions/FD/softfloat_symbolic_f32.sail` |
| sail-riscv | `.worktree/seg-model-20261112` | `fix/seg-model-20261112`（已并入，保留） | 0.01 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 10 项，含 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail`、`?? model/extensions/FD/softfloat_symbolic.sail` |
| sail-riscv | `.worktree/seg-model-counter-20261114` | `fix/seg-model-counter-20261114`（已并入，保留） | 0.01 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 11 项，含 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_mem_insts.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail` |
| sail-riscv | `.worktree/seg-model-loop-20261114` | `fix/seg-model-loop-20261114`（已并入，保留） | 0.01 GiB | 保留 | 有未提交或忽略的非证据文件。非证据文件 11 项，含 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_mem_insts.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail` |
| 构建目录 | `target-pma-query` | — | 4.06 GiB | 构建目录已删除 | 通过预检 |

## 证据目录与文件

以下为执行前清点，完成后标明已恢复的条目数。

- `.worktree/codex-supervisor-20261119`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`GIT.md`、`GPT_SAY.md`、`README.md`、`STATUS.md`、`TRANSLATOR.md`、`USE_CODEX.md`。
- `.worktree/docs-evidence-cleanup`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`GIT.md`、`GPT_SAY.md`、`README.md`、`STATUS.md`、`TRANSLATOR.md`、`USE_CODEX.md`。
- `.worktree/parent-solver-timeout-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`GIT.md`、`GPT_SAY.md`、`README.md`、`STATUS.md`、`TRANSLATOR.md`、`USE_CODEX.md`。
- `.worktree/isla-bvrewrite-default-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-candidates-20261119`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-concrete-default-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-consumer-no-split-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-defaults-batch2-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-fd-prefix-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-filtered-exc-isarch-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-filtered-exc-isarch-baseline-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-finite-domain-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-group-merge-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-load-dag-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-load-inflight-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-merge-all-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-merge-fill-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。内含构建项 `output/target`。
- `.worktree/isla-merge-runner-events-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。内含构建项 `output/target`。
- `.worktree/isla-merge-satp-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。内含构建项 `output/target`。
- `.worktree/isla-merge-scaffold-20261119`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-merge-tighten-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。内含构建项 `output/target`。
- `.worktree/isla-no-limits-final-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-nosmt-long-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-nosmt-long2-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-nosmt-long3-20261119`（已核对 10 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`artifacts-old-eb34aa2a`、`inrange.log`、`oob.log`。
- `.worktree/isla-on-demand-retest-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-path-cache-20261110`。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-pma-query-20261117`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-pmp-judge`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-pmpcheck-cost-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-pmpcheck-cost2-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-progress-metric-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-read-size-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-readevent-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`target/readevent-evidence`。
- `.worktree/isla-region-filtered-exc-20261118`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-sail-nested-regression-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-sail-nested-tests-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-sail-revert-recheck-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`experiments`、`inrange.log`、`oob.log`。
- `.worktree/isla-sail-xfail-base-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-slice-endpoints-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-smt-rewrite-20261118`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-solver-timeout-baseline-20261119`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-solver-timeout-dead-20261118`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-state-effect-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-summary-reuse-20261117`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-timeout-20261115`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-timeout-assert-tip-20261117`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-timeout-exit-check-baseline-20261117`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-timeout-iter-segment-profile`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/isla-translate-stats-20261119`（已核对 9 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。
- `.worktree/isla-union-width-20261119`（已核对 10 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`、`output`。
- `.worktree/isla-verify-20261118`（已核对 8 项）。`AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`。
- `.worktree/model-visg-lookup-r85`（已核对 4 项）。`CODE_STYLE.md`、`CONTRIBUTING.md`、`README.md`、`isla-changelog.md`。
- `.worktree/pathmerge-all-20261110/sail-riscv`（已核对 4 项）。`CODE_STYLE.md`、`CONTRIBUTING.md`、`README.md`、`isla-changelog.md`。
- `.worktree/primop-20261112/sail-riscv`（已核对 4 项）。`CODE_STYLE.md`、`CONTRIBUTING.md`、`README.md`、`isla-changelog.md`。
- `.worktree/sail-revert-patterns-20261118`（已核对 4 项）。`CODE_STYLE.md`、`CONTRIBUTING.md`、`README.md`、`isla-changelog.md`。

## scheduler 命中

每个工作树最多展示四份命中文件。

- `.worktree/int-vector-r84`。`scheduler/runtime/daemon/history/20261114-130234-a6fd7961/jobs/04e4adf0bed44a58a1c1c747eecad5dc/attempts/db2542c69a784befb22a4630ec4a2a05/state.json`、`scheduler/runtime/daemon/history/20261114-130234-a6fd7961/jobs/04e4adf0bed44a58a1c1c747eecad5dc/state.json`、`scheduler/runtime/daemon/history/20261114-130234-a6fd7961/jobs/20364fc765844151b420f16b3e7208ed/attempts/b33b7f6e6f2b4abd801579433ccf74b2/state.json`、`scheduler/runtime/daemon/history/20261114-130234-a6fd7961/jobs/20364fc765844151b420f16b3e7208ed/state.json`。
- `.worktree/isla-integration-20261110`。`scheduler/evidence/real-nodes-20261110.json`。
- `.worktree/isla-timeout-exit-check-20261117`。`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/1bfbc65deaad4882826e97c752aa9d09/console.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/832ff0d7a5684af5b4a06509364f058f/console.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/jobs/04ab6098ef7d41739f32ab9bab01511c/attempts/69bcd4c15bdc48bdb364b787eac9ee9b/result.json`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/jobs/04ab6098ef7d41739f32ab9bab01511c/attempts/69bcd4c15bdc48bdb364b787eac9ee9b/state.json`。
- `.worktree/isla-timeout-iter-segment-dedup`。`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/24d16bb193f649efb301bfc869453efb/console.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/51fe9943da594e46b38882e071602cf1/console.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/be631558acf14797a695c3f4af6b7012/console.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/dc4f8bfdf5074433a2e254dd6b4a2c58/console.log`。
- `.worktree/seg-fix-20261112`。`scheduler/runtime/daemon/history/20261115-040453-a9366170/clients/0962dc5efdd1438784e35a7e4f005bf1/entry.json`、`scheduler/runtime/daemon/history/20261115-040453-a9366170/clients/35158a7272fe46be96ed3a520e37da92/entry.json`、`scheduler/runtime/daemon/history/20261115-040453-a9366170/clients/3cb65c6ef25a475d92cd4d1af90bc509/entry.json`、`scheduler/runtime/daemon/history/20261115-040453-a9366170/clients/45f0b5d8d8ef4659b8f183763faad8b9/entry.json`。

## 保留的分支

- .。`codex/int-vector-r84`、`feat/atomic-20261115`、`feat/scheduler-sessions-20261119`、`fix/no-limits-final-20261119`、`fix/runner-workaround-refs-no-limits-20261118`、`master`。
- isla。`codex/int-vector-memory-r84`、`exp/flat-merge-20261118`、`exp/merge-all-candidates-20261118`、`exp/on-demand-retest-20261119`、`exp/on-demand-solve-20261118`、`exp/pathmerge-all-20261110`、`exp/pure-summary-20261117`、`exp/sail-revert-recheck-20261119`、`exp/translate-stats-20261119`、`feat/atomic-20261115`、`feat/cache-fuzz-20261112`、`feat/isarch-integration-20261110`、`feat/isarch-path-cache`、`feat/loop-region-merge`、`feat/random-fill-20261112`、`feat/rust-testcase-20261112`、`fix/fullsym-defer-exit-check-20261117`、`fix/fullsym-iter-defer-20261116`、`fix/fullsym-iter-query-20261116`、`fix/fullsym-pma-query-20261117`、`fix/fullsym-segment-dedup-20261116`、`fix/fullsym-timeout-iter-memory-20261116`、`fix/fullsym-timeout-iter-probe-20261116`、`fix/fullsym-timeout-iter-proof-20261116`、`fix/fullsym-timeout-iter-subset-20261116`、`fix/fullsym-timeout-iter-undo-20261116`、`fix/isarch-quick-failures`、`fix/pmp-judge-samples-20261117`、`fix/seg-20261112`、`fix/wmvv-20261112`、`fuzz/exp/loop-feedback-20261119`、`fuzz/feat/ablation-base-20261119`、`fuzz/feat/ablation-observer-agreement-20261119`、`fuzz/feat/common-input-domain-20261119`、`fuzz/feat/initial-observation-reuse-20261119`、`fuzz/feat/loop-witness-20261119`、`fuzz/feat/pt-construction-record-20261119`、`isarch`、`perf/region-filtered-exception-20261118`、`perf/translateaddr-20261119`、`primitive/abc-20261112`。
- sail-riscv。`codex/visg-lookup-r85`、`feat/atomic-20261115`、`feat/sail-riscv-ir-20261110`、`fix/sail-reserved-classify-20261117`、`fix/seg-model-20261112`、`fix/seg-model-counter-20261114`、`fix/seg-model-loop-20261114`、`isarch`。
- 父仓独立议题分支 float、memory 一并保留。其余条目为本次列出的工作树对应分支。

## 普通目录与文件占用

.worktree 下另有 **69 项，共 95.35 GiB**。仅统计清理前占用。 如果其下另有已登记的子模块工作树，测量值包含该子目录。

| 路径 | 清理前占用 |
| --- | ---: |
| `.worktree/isla-fflagscond-20261112` | 24.71 GiB |
| `.worktree/integration-run-20261110` | 16.34 GiB |
| `.worktree/target-isarch-check` | 9.10 GiB |
| `.worktree/isla-fullsym-20261113` | 5.90 GiB |
| `.worktree/isla-ctor-unpack-20261118` | 3.71 GiB |
| `.worktree/primop-run-20261112` | 3.68 GiB |
| `.worktree/target-fuzz-initobs-20261119` | 3.43 GiB |
| `.worktree/isla-fullsym-diag-20261114` | 3.22 GiB |
| `.worktree/target-fuzz-witness-20261119` | 2.94 GiB |
| `.worktree/cache` | 2.66 GiB |
| `.worktree/isla-loopregion-20261111` | 2.50 GiB |
| `.worktree/fpexc-20261112` | 2.50 GiB |
| `.worktree/loopregion-bin-20261111` | 1.92 GiB |
| `.worktree/primop-20261112` | 1.81 GiB |
| `.worktree/target-fuzz-domain-20261119` | 1.71 GiB |
| `.worktree/target-fuzz-loop-20261119` | 1.70 GiB |
| `.worktree/target-fuzz-ptrecord-20261119` | 1.63 GiB |
| `.worktree/pathmerge-all-20261110` | 1.21 GiB |
| `.worktree/amo-baseline-20261110` | 0.96 GiB |
| `.worktree/integration-bin-loopregion-20261111` | 0.82 GiB |
| `.worktree/primop-bin-20261112` | 0.69 GiB |
| `.worktree/t1-shared-20261114` | 0.63 GiB |
| `.worktree/z3-lock-20261111` | 0.51 GiB |
| `.worktree/amo-judge-20261110` | 0.38 GiB |
| `.worktree/pathmerge-cache-all-20261110` | 0.25 GiB |
| `.worktree/fpexc-bin-20261112` | 0.14 GiB |
| `.worktree/scheduler-hotreload-20261112` | 0.05 GiB |
| `.worktree/seg-diag-20261112` | 0.05 GiB |
| `.worktree/scheduler-resilience-20261112` | 0.05 GiB |
| `.worktree/pathmerge-ir-20261110-round2` | 0.02 GiB |
| `.worktree/xs-r001-20261112` | 0.02 GiB |
| `.worktree/primop-ir-20261112-r2` | 0.02 GiB |
| `.worktree/primop-ir-20261112-r3` | 0.02 GiB |
| `.worktree/primop-ir-20261112-r4` | 0.02 GiB |
| `.worktree/primop-ir-20261112-r5` | 0.02 GiB |
| `.worktree/primop-ir-20261112` | 0.02 GiB |
| `.worktree/bf16-judge-20261110` | 0.01 GiB |
| `.worktree/bf16-regression-20261110` | 0.01 GiB |
| `.worktree/out-merge-runner-check` | 0.01 GiB |
| `.worktree/fcvmod-judge-20261110` | 0.00 GiB |
| `.worktree/fcvmod-regression-20261110` | 0.00 GiB |
| `.worktree/fmaxms-semantic-20261110` | 0.00 GiB |
| `.worktree/fminmd-semantic-20261110` | 0.00 GiB |
| `.worktree/fence-judge-20261110` | 0.00 GiB |
| `.worktree/fence-regression-20261110` | 0.00 GiB |
| `.worktree/float18-daemon-20261114-r1` | 0.00 GiB |
| `.worktree/fmaxmd-judge-20261110` | 0.00 GiB |
| `.worktree/fmaxmd-regression-20261110` | 0.00 GiB |
| `.worktree/ecall-judge-20261110` | 0.00 GiB |
| `.worktree/ecall-regression-20261110` | 0.00 GiB |
| `.worktree/codex-supervisor-smoke.Uz0JaT` | 0.00 GiB |
| `.worktree/float18-manual-20261114` | 0.00 GiB |
| `.worktree/early-smoke-supervisor.mmfvRd` | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test.log` | 0.00 GiB |
| `.worktree/monitor-20261110` | 0.00 GiB |
| `.worktree/fuzz-domain-module-tests-20261119.log` | 0.00 GiB |
| `.worktree/fuzz-domain-red-20261119.log` | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-build.log` | 0.00 GiB |
| `.worktree/dagcache-all-20261110` | 0.00 GiB |
| `.worktree/early-smoke-detached.xOAvQM` | 0.00 GiB |
| `.worktree/fuzz-domain-build-20261119.log` | 0.00 GiB |
| `.worktree/fuzz-domain-classifier-tests-20261119.log` | 0.00 GiB |
| `.worktree/fuzz-domain-input-tests-20261119.log` | 0.00 GiB |
| `.worktree/fuzz-domain-sampling-tests-20261119.log` | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-build-final.log` | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test-final.log` | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test-green.log` | 0.00 GiB |
| `.worktree/manual-claims` | 0.00 GiB |
| `.worktree/local-heavy.lock` | 0.00 GiB |

## 分批空间记录

df 记录整个 /data1 的实测净变化，包含并发写入和 Btrfs 共享区块的影响。

**开始** · 可用 137.47 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.5T  138G  97% /data1
```

**. 批次（清理 3 项）** · 可用 137.47 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.5T  138G  97% /data1
```

**isla 批次（清理 48 项）** · 可用 262.17 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  263G  93% /data1
```

**sail-riscv 批次（清理 4 项）** · 可用 271.28 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  272G  93% /data1
```

**构建目录 批次（清理 1 项）** · 可用 271.28 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  272G  93% /data1
```

**结束** · 可用 271.28 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  272G  93% /data1
```

## 清理后复核

已复核三个仓库的 Git 登记、分支和恢复后的证据路径。证据移回时核对了文件系统身份，暂存目录已清空。
文档引用的 316 个既有证据路径逐一回查，均指向原文件或目录。清单中的检出和构建产物移除后，历史文本里指向这些源码或二进制的路径随之失效。

**清理后复测** · 可用 276.73 GiB

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  277G  93% /data1
```

## 2026-11-19 21:34 CST 复查

按同一简报重新做了三仓预检。**本轮删除 0 个工作树、0 个分支，清理释放 0 GiB**。仍有 47 个附加工作树，分别为父仓 5 个、Isla 35 个、Sail-RISC-V 7 个。当前 /data1 可用 276.63 GiB。

- 上轮保留的工作树和分支仍在。新增的 `.worktree/isla-smt-long-20261119` 及其分支 `perf/smt-long-20261119` 正用于监督器中的 `smt-long`，本机运行进程的工作目录和映射也指向该工作树，因此保留。
- `.worktree/isla-quickfail-20261110` 复查时已无匹配进程。其未跟踪的 `diag/` 等本地内容仍需保留。
- scheduler 仍引用 5 个附加工作树。它们在上文均有逐项记录。T2 的 9 个附加工作树继续排除。
- `target-pma-query` 仍处于上轮删除后的状态。上轮记录的 316 个文档证据路径逐一回查，文件系统身份均一致。
- 普通目录和文件现有 122 项，占用 124.46 GiB。统计包含上一轮留下的普通证据目录。

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  277G  93% /data1
```

## 2026-11-20 01:51 CST 复查预检

预检时 /data1 可用 **216.43 GiB**。三仓登记中有 50 个附加工作树，拟移除 4 个。监督器运行中为 smt-long、smt-long2、worktree-cleanup2。按任务简报和进程占用核对工作树。

用固定路径名扫描 scheduler，覆盖当前队列、历史和运行目录中的文本，以及其余 scheduler 下不超过 16 MiB 的文本文件。候选的目录、分支祖先关系、本机占用及未提交内容在执行前重查。

| 仓库 | 路径 | 分支或提交 | 预检决定 | 依据 |
| --- | --- | --- | --- | --- |
| . | `.` | `master` | 跳过 | 主检出 |
| . | `.worktree/atomic-20261115` | `feat/atomic-20261115（未并入）` | 跳过 | 三仓原子特性仍待审，父检出包含两个登记的子检出 |
| . | `.worktree/int-vector-r84` | `codex/int-vector-r84（已并入）` | 跳过 | scheduler 引用 177 份文件。有 347 项未提交或忽略的非证据内容。例如 `?? bin/`、`?? integration-v1/`、`?? ir-carry-v1/`、`?? model-carry-v1/`、`?? run/`。例如 `scheduler/runtime/cache/95b92e408d5dd1b86c9594ea/objects/007671810f2ec1b91fd2103e06ef0da83e1591083502f94148514b2ae75e373f-r`、`scheduler/runtime/cache/95b92e408d5dd1b86c9594ea/objects/26ab400faae98be4980f2cbc5a34111fc15727533ef1eee00297263fec143947-r` |
| isla | `.git/modules/isla` | `isarch` | 跳过 | 主检出 |
| isla | `.worktree/atomic-20261115/isla` | `feat/atomic-20261115（未并入）` | 跳过 | 三仓原子特性仍待审。有 1 项未提交或忽略的非证据内容。例如 `!! .tmp/` |
| isla | `.worktree/fuzz-exp-loop-20261119` | `fuzz/exp/loop-feedback-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/fuzz-feat-domain-20261119` | `fuzz/feat/common-input-domain-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/fuzz-feat-initobs-20261119` | `fuzz/feat/initial-observation-reuse-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/fuzz-feat-ptrecord-20261119` | `fuzz/feat/pt-construction-record-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/fuzz-feat-witness-20261119` | `fuzz/feat/loop-witness-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/fuzz-loop-observer-20261119` | `fuzz/feat/ablation-observer-agreement-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/isla-ablation-20261114` | `detached 4c3557c4` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/isla-ablation-judge` | `fuzz/feat/ablation-base-20261119` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/isla-cachefuzz-20261112` | `feat/cache-fuzz-20261112` | 跳过 | T2 或受保护构建目录 |
| isla | `.worktree/isla-flat-merge-20261118` | `exp/flat-merge-20261118（已并入）` | 跳过 | 有 1 项未提交或忽略的非证据内容。例如 `!! .cargo/` |
| isla | `.worktree/isla-int-vector-r84` | `codex/int-vector-memory-r84（已并入）` | 跳过 | 有 54 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml` |
| isla | `.worktree/isla-integration-20261110` | `feat/isarch-integration-20261110（已并入）` | 跳过 | scheduler 引用 1 份文件。有 140 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`。例如 `scheduler/evidence/real-nodes-20261110.json` |
| isla | `.worktree/isla-joinplan-20261119` | `perf/joinplan-20261119（已并入）` | 删除检出及分支 | 通过逐项预检 |
| isla | `.worktree/isla-loop-merge-20261110` | `feat/loop-region-merge（已并入）` | 跳过 | 有 2 项未提交或忽略的非证据内容。例如 `!! agents/loop_region_merge/smoke-m2/output/`、`!! outputs/` |
| isla | `.worktree/isla-loops-calls-20261119` | `perf/loops-calls-20261119（已并入）` | 删除检出及分支 | 通过逐项预检 |
| isla | `.worktree/isla-memory-writes-20261119` | `perf/memory-writes-20261119（已并入）` | 删除检出及分支 | 通过逐项预检 |
| isla | `.worktree/isla-old-branches-20261119` | `chore/old-branches-20261119（已并入）` | 删除检出及分支 | 通过逐项预检 |
| isla | `.worktree/isla-on-demand-20261118` | `exp/on-demand-solve-20261118（未并入）` | 跳过 | 有 2 项未提交或忽略的非证据内容。例如 `?? agents/on_demand_solve_20261118/`、`?? isla-lib/src/smt/on_demand_tests.rs` |
| isla | `.worktree/isla-path-cache-20261110` | `feat/isarch-path-cache（已并入）` | 跳过 | 证据软链接依赖待删路径 output/path-cache/acceptance/make/scripts |
| isla | `.worktree/isla-quickfail-20261110` | `fix/isarch-quick-failures（已并入）` | 跳过 | 有 252 项未提交或忽略的非证据内容。例如 `?? diag/`、`!! diag/ADDIW/default/output/`、`!! diag/ADDIW/qfaufbv/output/`、`!! diag/ADDIW/vs-default/output/`、`!! diag/ADDIW/vs-qfaufbv/output/` |
| isla | `.worktree/isla-randfill-20261112` | `feat/random-fill-20261112（已并入）` | 跳过 | T3 随机填值候选仍待审。有 39 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M agents/path_merge_call_support/fuzz-architecture.md`、` M agents/path_merge_call_support/fuzz-step3.md`、` M agents/path_merge_call_support/fuzz-step4.md` |
| isla | `.worktree/isla-sail-nested-old-20261118` | `detached 966486b7` | 跳过 | 有 4 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/smt.rs`、` M src/property.rs`、` M src/property129.rs`、`?? src/property/` |
| isla | `.worktree/isla-smt-long-20261119` | `perf/smt-long-20261119（已并入）` | 跳过 | 监督器运行中 smt-long、smt-long2。本机进程占用 3713370 cwd、3713947 cwd、3713947 命令行、3713948 cwd、3713948 命令行 |
| isla | `.worktree/isla-smt-long-20261120` | `perf/smt-long-20261120（已并入）` | 跳过 | 监督器运行中 smt-long2。本机进程占用 105643 cwd、105828 cwd、105828 命令行、105829 cwd、105829 命令行 |
| isla | `.worktree/isla-testcase-20261112` | `feat/rust-testcase-20261112（已并入）` | 跳过 | T3 候选仍待审。有 21 项未提交或忽略的非证据内容。例如 ` M Cargo.lock`、` M Cargo.toml`、` M agents/findings.md`、` M docs/RESULTS.md`、` M specs/TODOs.md` |
| isla | `.worktree/isla-timeout-exit-check-20261117` | `fix/fullsym-defer-exit-check-20261117（未并入）` | 跳过 | scheduler 引用 15 份文件。有 12 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/stats/region_progress.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/primop.rs`。例如 `scheduler/runtime/daemon/daemon.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/1bfbc65deaad4882826e97c752aa9d09/console.log` |
| isla | `.worktree/isla-timeout-iter-defer` | `fix/fullsym-iter-defer-20261116（已并入）` | 跳过 | 有 7 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/stats.rs`、` M isla-lib/src/executor/stats/merge_timing.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs` |
| isla | `.worktree/isla-timeout-iter-memory` | `fix/fullsym-timeout-iter-memory-20261116（已并入）` | 跳过 | 有 8 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/task.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/smt.rs` |
| isla | `.worktree/isla-timeout-iter-probe` | `fix/fullsym-timeout-iter-probe-20261116（已并入）` | 跳过 | 有 8 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/region_merge.rs`、` M isla-lib/src/executor/task.rs`、` M isla-lib/src/executor/tests/region_merge_tests.rs`、` M isla-lib/src/smt.rs` |
| isla | `.worktree/isla-timeout-iter-proof` | `fix/fullsym-timeout-iter-proof-20261116（已并入）` | 跳过 | 有 3 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/query.rs`、` M isla-lib/src/smt/transaction.rs` |
| isla | `.worktree/isla-timeout-iter-query` | `fix/fullsym-iter-query-20261116（已并入）` | 跳过 | 有 5 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor.rs`、` M isla-lib/src/executor/stats.rs`、` M isla-lib/src/executor/stats/merge_timing.rs`、` M isla-lib/src/smt.rs`、`?? isla-lib/src/executor/stats/region_progress.rs` |
| isla | `.worktree/isla-timeout-iter-segment-dedup` | `fix/fullsym-segment-dedup-20261116（已并入）` | 跳过 | scheduler 引用 59 份文件。例如 `scheduler/runtime/daemon/daemon.log`、`scheduler/runtime/daemon/history/20261117-135136-2973f438/clients/24d16bb193f649efb301bfc869453efb/console.log` |
| isla | `.worktree/isla-timeout-iter-subset` | `fix/fullsym-timeout-iter-subset-20261116（已并入）` | 跳过 | 有 3 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/query.rs`、` M isla-lib/src/smt/transaction.rs` |
| isla | `.worktree/isla-timeout-iter-undo` | `fix/fullsym-timeout-iter-undo-20261116（已并入）` | 跳过 | 有 2 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/smt.rs`、` M isla-lib/src/smt/transaction.rs` |
| isla | `.worktree/isla-translateaddr-20261119` | `perf/translateaddr-20261119（已并入）` | 跳过 | 有 1 项未提交或忽略的非证据内容。例如 ` M isla-lib/src/executor/tests/region_merge_tests.rs` |
| isla | `.worktree/isla-z3-tests-20261119` | `fix/z3-link-tests-20261119（已并入）` | 跳过 | 有 19 项未提交或忽略的非证据内容。例如 `?? target-negative/`、`!! target-negative/debug/.fingerprint/`、`!! target-negative/debug/build/ahash-46983483745e01d7/out/`、`!! target-negative/debug/build/crossbeam-utils-5c6cb1cd4c25cf1d/out/`、`!! target-negative/debug/build/crunchy-6c36c0a316dcf65f/out/` |
| isla | `.worktree/pathmerge-all-20261110/isla` | `exp/pathmerge-all-20261110（已并入）` | 跳过 | 有 129 项未提交或忽略的非证据内容。例如 `?? agents/pathmerge_all_clauses_20261110/`、`!! agents/pathmerge_all_clauses_20261110/runs/ADDIW/output/`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32DSI/output/`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32DSMI/output/`、`!! agents/pathmerge_all_clauses_20261110/runs/AES32ESI/output/` |
| isla | `.worktree/primop-20261112/isla` | `primitive/abc-20261112（已并入）` | 跳过 | 有 87 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml` |
| isla | `.worktree/seg-fix-20261112` | `fix/seg-20261112（已并入）` | 跳过 | scheduler 引用 170 份文件。有 87 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml`。例如 `scheduler/runtime/cache/95b92e408d5dd1b86c9594ea/objects/0995aaacfd96d43d258336672cf9f1e52f1450be1a52bef80fec118f88cd58e7-r`、`scheduler/runtime/cache/95b92e408d5dd1b86c9594ea/objects/37aff94d9e11122e6a7ece8973f92ed97b98143c0ebfd3fb069ae510ffdde4db-r` |
| isla | `.worktree/wmvv-20261112` | `fix/wmvv-20261112（已并入）` | 跳过 | 有 52 项未提交或忽略的非证据内容。例如 ` M agents/findings.md`、` M agents/overview.md`、` M configs/riscv64_difftest.toml`、` M configs/riscv64_difftest_fd.toml`、` M configs/riscv64_difftest_vabs_v.toml` |
| sail-riscv | `.git/modules/sail-riscv` | `isarch` | 跳过 | 主检出 |
| sail-riscv | `.worktree/atomic-20261115/sail-riscv` | `feat/atomic-20261115（未并入）` | 跳过 | 三仓原子特性仍待审 |
| sail-riscv | `.worktree/fpexc-20261112/sail-riscv` | `detached 0082b1bf` | 跳过 | detached HEAD 无本地分支包含 |
| sail-riscv | `.worktree/sail-reserved-classify-20261117` | `fix/sail-reserved-classify-20261117（未并入）` | 跳过 | 保留值分级仍待审。有 1 项未提交或忽略的非证据内容。例如 `!! build/` |
| sail-riscv | `.worktree/sail-riscv-ir-20261110` | `feat/sail-riscv-ir-20261110（已并入）` | 跳过 | 有 8 项未提交或忽略的非证据内容。例如 ` M model/core/sys_regs.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail`、`?? model/extensions/FD/softfloat_symbolic.sail`、`?? model/extensions/FD/softfloat_symbolic_f16.sail` |
| sail-riscv | `.worktree/seg-model-20261112` | `fix/seg-model-20261112（已并入）` | 跳过 | 有 10 项未提交或忽略的非证据内容。例如 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project`、`?? model/core/ieee_fp_exceptions.sail` |
| sail-riscv | `.worktree/seg-model-counter-20261114` | `fix/seg-model-counter-20261114（已并入）` | 跳过 | 有 11 项未提交或忽略的非证据内容。例如 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_mem_insts.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project` |
| sail-riscv | `.worktree/seg-model-loop-20261114` | `fix/seg-model-loop-20261114（已并入）` | 跳过 | 有 11 项未提交或忽略的非证据内容。例如 ` M model/core/sys_regs.sail`、` M model/extensions/V/vext_mem_insts.sail`、` M model/extensions/V/vext_regs.sail`、` M model/extensions/V/vext_utils_insts.sail`、` M model/riscv.sail_project` |

### 拟原位保留的证据

- `.worktree/isla-joinplan-20261119`（8.42 GiB）保留 `AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。构建路径 `target`、`target-release`
- `.worktree/isla-loops-calls-20261119`（12.65 GiB）保留 `AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`。构建路径 `target`、`target-release-verification`
- `.worktree/isla-memory-writes-20261119`（6.17 GiB）保留 `AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`artifacts`、`inrange.log`、`oob.log`、`output/path-cache`。构建路径 `target`
- `.worktree/isla-old-branches-20261119`（4.01 GiB）保留 `AGENTS.md`、`CLAUDE.md`、`README.md`、`Report.md`、`THIRD_PARTY_FILES.md`、`TRANSLATOR.md`、`inrange.log`、`oob.log`、`output/old-branches`。构建路径 `output/baseline-release-target`、`target`

Cargo 自定义 target 以缓存标记和 Rust 编译元数据识别。相同规则适用于 `output/` 中的旧分支编译缓存。保留普通目录中的证据文件及完整证据子树。

### 独立构建目录

- `target-pma-query`。已不存在。
- `.worktree/target-pma-query`。已不存在。

### 普通目录与文件大小

以下为 `.worktree/` 顶层 119 项，合计 **118.80 GiB**。包含既有普通证据目录。使用 `du -sx -B1` 统计分配空间。

| 路径 | 字节 | 占用 |
| --- | ---: | ---: |
| `.worktree/isla-fflagscond-20261112` | 26,536,271,872 | 24.71 GiB |
| `.worktree/integration-run-20261110` | 17,548,087,296 | 16.34 GiB |
| `.worktree/target-isarch-check` | 9,772,961,792 | 9.10 GiB |
| `.worktree/isla-concrete-default-20261119` | 7,218,999,296 | 6.72 GiB |
| `.worktree/isla-pmpcheck-cost2-20261119` | 6,791,708,672 | 6.33 GiB |
| `.worktree/isla-fullsym-20261113` | 6,335,156,224 | 5.90 GiB |
| `.worktree/isla-ctor-unpack-20261118` | 3,982,856,192 | 3.71 GiB |
| `.worktree/primop-run-20261112` | 3,955,916,800 | 3.68 GiB |
| `.worktree/target-fuzz-initobs-20261119` | 3,677,904,896 | 3.43 GiB |
| `.worktree/isla-fullsym-diag-20261114` | 3,457,789,952 | 3.22 GiB |
| `.worktree/target-fuzz-witness-20261119` | 3,156,705,280 | 2.94 GiB |
| `.worktree/cache` | 2,858,844,160 | 2.66 GiB |
| `.worktree/isla-loopregion-20261111` | 2,688,622,592 | 2.50 GiB |
| `.worktree/isla-defaults-batch2-20261119` | 2,630,512,640 | 2.45 GiB |
| `.worktree/isla-union-width-20261119` | 2,437,853,184 | 2.27 GiB |
| `.worktree/loopregion-bin-20261111` | 2,063,998,976 | 1.92 GiB |
| `.worktree/target-fuzz-domain-20261119` | 1,841,307,648 | 1.71 GiB |
| `.worktree/target-fuzz-loop-20261119` | 1,830,109,184 | 1.70 GiB |
| `.worktree/isla-pmpcheck-cost-20261119` | 1,775,091,712 | 1.65 GiB |
| `.worktree/target-fuzz-ptrecord-20261119` | 1,746,243,584 | 1.63 GiB |
| `.worktree/isla-nosmt-long3-20261119` | 1,403,072,512 | 1.31 GiB |
| `.worktree/isla-group-merge-20261119` | 1,301,098,496 | 1.21 GiB |
| `.worktree/isla-slice-endpoints-20261119` | 1,284,157,440 | 1.20 GiB |
| `.worktree/isla-load-dag-20261119` | 1,118,023,680 | 1.04 GiB |
| `.worktree/amo-baseline-20261110` | 1,030,377,472 | 0.96 GiB |
| `.worktree/isla-load-inflight-20261119` | 1,027,485,696 | 0.96 GiB |
| `.worktree/isla-consumer-no-split-20261119` | 914,878,464 | 0.85 GiB |
| `.worktree/integration-bin-loopregion-20261111` | 884,514,816 | 0.82 GiB |
| `.worktree/isla-read-size-20261119` | 833,429,504 | 0.78 GiB |
| `.worktree/primop-bin-20261112` | 737,529,856 | 0.69 GiB |
| `.worktree/isla-state-effect-20261119` | 731,136,000 | 0.68 GiB |
| `.worktree/t1-shared-20261114` | 675,151,872 | 0.63 GiB |
| `.worktree/z3-lock-20261111` | 542,334,976 | 0.51 GiB |
| `.worktree/isla-fd-prefix-20261119` | 480,292,864 | 0.45 GiB |
| `.worktree/amo-judge-20261110` | 407,613,440 | 0.38 GiB |
| `.worktree/isla-on-demand-retest-20261119` | 385,978,368 | 0.36 GiB |
| `.worktree/isla-readevent-20261119` | 340,455,424 | 0.32 GiB |
| `.worktree/pathmerge-cache-all-20261110` | 263,942,144 | 0.25 GiB |
| `.worktree/isla-nosmt-long2-20261119` | 219,815,936 | 0.20 GiB |
| `.worktree/fpexc-bin-20261112` | 147,804,160 | 0.14 GiB |
| `.worktree/isla-bvrewrite-default-20261119` | 118,976,512 | 0.11 GiB |
| `.worktree/scheduler-hotreload-20261112` | 52,457,472 | 0.05 GiB |
| `.worktree/seg-diag-20261112` | 51,847,168 | 0.05 GiB |
| `.worktree/scheduler-resilience-20261112` | 49,782,784 | 0.05 GiB |
| `.worktree/isla-translate-stats-20261119` | 25,194,496 | 0.02 GiB |
| `.worktree/isla-nosmt-long-20261119` | 21,647,360 | 0.02 GiB |
| `.worktree/pathmerge-ir-20261110-round2` | 18,141,184 | 0.02 GiB |
| `.worktree/xs-r001-20261112` | 16,531,456 | 0.02 GiB |
| `.worktree/primop-ir-20261112-r2` | 16,408,576 | 0.02 GiB |
| `.worktree/primop-ir-20261112-r3` | 16,404,480 | 0.02 GiB |
| `.worktree/primop-ir-20261112-r4` | 16,400,384 | 0.02 GiB |
| `.worktree/primop-ir-20261112-r5` | 16,396,288 | 0.02 GiB |
| `.worktree/primop-ir-20261112` | 16,171,008 | 0.02 GiB |
| `.worktree/isla-merge-runner-events-20261119` | 13,148,160 | 0.01 GiB |
| `.worktree/isla-merge-fill-20261119` | 13,123,584 | 0.01 GiB |
| `.worktree/isla-merge-tighten-20261119` | 8,450,048 | 0.01 GiB |
| `.worktree/bf16-judge-20261110` | 6,594,560 | 0.01 GiB |
| `.worktree/bf16-regression-20261110` | 6,496,256 | 0.01 GiB |
| `.worktree/out-merge-runner-check` | 6,053,888 | 0.01 GiB |
| `.worktree/fcvmod-judge-20261110` | 3,559,424 | 0.00 GiB |
| `.worktree/fcvmod-regression-20261110` | 3,371,008 | 0.00 GiB |
| `.worktree/fmaxms-semantic-20261110` | 3,293,184 | 0.00 GiB |
| `.worktree/fminmd-semantic-20261110` | 3,244,032 | 0.00 GiB |
| `.worktree/fence-judge-20261110` | 2,940,928 | 0.00 GiB |
| `.worktree/fence-regression-20261110` | 2,678,784 | 0.00 GiB |
| `.worktree/isla-merge-satp-20261119` | 2,248,704 | 0.00 GiB |
| `.worktree/float18-daemon-20261114-r1` | 1,720,320 | 0.00 GiB |
| `.worktree/fmaxmd-judge-20261110` | 1,638,400 | 0.00 GiB |
| `.worktree/fmaxmd-regression-20261110` | 1,605,632 | 0.00 GiB |
| `.worktree/ecall-judge-20261110` | 1,306,624 | 0.00 GiB |
| `.worktree/ecall-regression-20261110` | 1,208,320 | 0.00 GiB |
| `.worktree/isla-no-limits-final-20261119` | 241,664 | 0.00 GiB |
| `.worktree/isla-sail-revert-recheck-20261119` | 221,184 | 0.00 GiB |
| `.worktree/parent-solver-timeout-20261118` | 184,320 | 0.00 GiB |
| `.worktree/isla-smt-rewrite-20261118` | 151,552 | 0.00 GiB |
| `.worktree/isla-solver-timeout-dead-20261118` | 139,264 | 0.00 GiB |
| `.worktree/isla-candidates-20261119` | 118,784 | 0.00 GiB |
| `.worktree/isla-filtered-exc-isarch-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-filtered-exc-isarch-baseline-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-finite-domain-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-merge-scaffold-20261119` | 118,784 | 0.00 GiB |
| `.worktree/isla-region-filtered-exc-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-sail-nested-tests-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-sail-xfail-base-20261118` | 118,784 | 0.00 GiB |
| `.worktree/isla-solver-timeout-baseline-20261119` | 118,784 | 0.00 GiB |
| `.worktree/isla-merge-all-20261118` | 114,688 | 0.00 GiB |
| `.worktree/isla-progress-metric-20261118` | 114,688 | 0.00 GiB |
| `.worktree/isla-sail-nested-regression-20261118` | 114,688 | 0.00 GiB |
| `.worktree/isla-pma-query-20261117` | 110,592 | 0.00 GiB |
| `.worktree/isla-pmp-judge` | 110,592 | 0.00 GiB |
| `.worktree/isla-summary-reuse-20261117` | 110,592 | 0.00 GiB |
| `.worktree/isla-timeout-20261115` | 110,592 | 0.00 GiB |
| `.worktree/isla-timeout-assert-tip-20261117` | 110,592 | 0.00 GiB |
| `.worktree/isla-timeout-exit-check-baseline-20261117` | 110,592 | 0.00 GiB |
| `.worktree/isla-timeout-iter-segment-profile` | 110,592 | 0.00 GiB |
| `.worktree/isla-verify-20261118` | 110,592 | 0.00 GiB |
| `.worktree/codex-supervisor-20261119` | 81,920 | 0.00 GiB |
| `.worktree/codex-supervisor-smoke.Uz0JaT` | 81,920 | 0.00 GiB |
| `.worktree/docs-evidence-cleanup` | 69,632 | 0.00 GiB |
| `.worktree/float18-manual-20261114` | 69,632 | 0.00 GiB |
| `.worktree/model-visg-lookup-r85` | 36,864 | 0.00 GiB |
| `.worktree/sail-revert-patterns-20261118` | 36,864 | 0.00 GiB |
| `.worktree/early-smoke-supervisor.mmfvRd` | 32,768 | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test.log` | 28,672 | 0.00 GiB |
| `.worktree/monitor-20261110` | 24,576 | 0.00 GiB |
| `.worktree/fuzz-domain-module-tests-20261119.log` | 20,480 | 0.00 GiB |
| `.worktree/fuzz-domain-red-20261119.log` | 20,480 | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-build.log` | 20,480 | 0.00 GiB |
| `.worktree/dagcache-all-20261110` | 16,384 | 0.00 GiB |
| `.worktree/early-smoke-detached.xOAvQM` | 16,384 | 0.00 GiB |
| `.worktree/fuzz-domain-build-20261119.log` | 16,384 | 0.00 GiB |
| `.worktree/fuzz-domain-classifier-tests-20261119.log` | 16,384 | 0.00 GiB |
| `.worktree/fuzz-domain-input-tests-20261119.log` | 16,384 | 0.00 GiB |
| `.worktree/fuzz-domain-sampling-tests-20261119.log` | 16,384 | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-build-final.log` | 16,384 | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test-final.log` | 16,384 | 0.00 GiB |
| `.worktree/target-fuzz-ptrecord-20261119-test-green.log` | 16,384 | 0.00 GiB |
| `.worktree/manual-claims` | 4,096 | 0.00 GiB |
| `.worktree/local-heavy.lock` | 0 | 0.00 GiB |

### 预检空间

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.5T  217G  95% /data1
```


## 2026-11-20 01:58 CST 复查结果

本轮移除 **4 个工作树**、删除 **4 个已并入分支**，仍登记 **46 个附加工作树**。收尾复测时，/data1 可用空间比执行前净增 **23.80 GiB**（216.40 GiB → 240.20 GiB），使用率由 95% 降至 94%。`df` 包含同盘其他进程的写入。

| 路径 | 执行结果 | 已并入的提交 | 删除的本地分支 |
| --- | --- | --- | --- |
| `.worktree/isla-joinplan-20261119` | 已移除检出，恢复 9 项证据 | `9e848aff928894e744d749bd0a6871bae75b9cc1` | `perf/joinplan-20261119` |
| `.worktree/isla-loops-calls-20261119` | 已移除检出，恢复 9 项证据 | `f61bd2dc9b8fc77b2cd77cf26c420894ea08b4f2` | `perf/loops-calls-20261119` |
| `.worktree/isla-memory-writes-20261119` | 已移除检出，恢复 10 项证据 | `b294ea0e8bc1a30ab211ddc1729686d0397ce067` | `perf/memory-writes-20261119` |
| `.worktree/isla-old-branches-20261119` | 已移除检出，恢复 9 项证据 | `4a51c5c35e81071e983a89f770338a3b400bd670` | `chore/old-branches-20261119` |

用 `git branch -d` 删除表中的四个已并入分支。其余检出的跳过原因见本轮预检表。未并入的本地分支全部保留。

`isla-z3-tests-20261119` 的 `target-negative` 来自预期失败的 Z3 链接构建，留有 Cargo 缓存标记与部分 `debug` 产物。该检出的 `output/fuzz-step2`、`output/fuzz-step4` 和 `output/cache-fuzz-1936923-true-true` 另含 fuzz 回归输出。按 T2 保护范围，保留整个检出，避免移动这些目录。

- `target-pma-query`。已不存在。
- `.worktree/target-pma-query`。已不存在。

### 分批空间

| 批次 | CST | /data1 可用 | 相对执行前 | 使用率 |
| --- | --- | ---: | ---: | ---: |
| 执行前 | 01:57:57 | 216.40 GiB | +0.00 GiB | 95% |
| . | 01:57:57 | 216.40 GiB | +0.00 GiB | 95% |
| isla | 01:58:42 | 231.10 GiB | +14.69 GiB | 94% |
| sail-riscv | 01:58:42 | 231.10 GiB | +14.69 GiB | 94% |
| 独立构建目录 | 01:58:42 | 231.10 GiB | +14.69 GiB | 94% |
| 收尾 | 01:58:42 | 231.10 GiB | +14.69 GiB | 94% |
| 收尾复测 | 02:02:31 | 240.20 GiB | +23.80 GiB | 94% |

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.4T  241G  94% /data1
```

### 复核结果

- 同盘移回并核对 **37 项证据条目**的设备号、inode 与文件类型。复查文档中的 **63 个已存在证据路径**，保持同一文件系统身份。异常路径为零。
- 对照三仓工作树登记、主线和本地分支。预检后新登记工作树 无。预检后其他分支的新增不影响本轮，既有分支除上述删除之外的变动为 无。
- scheduler 当前队列通过 JSON 读取检查。每项执行前持队列读锁再查队列、历史和运行目录。历史记录中的源码引用可以按上表提交查询，构建产物可按原实验命令重建。

### 现存本地分支

- 父仓。`codex/int-vector-r84`、`feat/atomic-20261115`、`float`、`isarch`、`master`、`memory`
- Isla。`codex/int-vector-memory-r84`、`exp/flat-merge-20261118`、`exp/merge-all-candidates-20261118`、`exp/on-demand-retest-20261119`、`exp/on-demand-solve-20261118`、`exp/pathmerge-all-20261110`、`exp/pure-summary-20261117`、`exp/sail-revert-recheck-20261119`、`exp/translate-stats-20261119`、`feat/atomic-20261115`、`feat/cache-fuzz-20261112`、`feat/cow-local-frame`、`feat/isarch-integration-20261110`、`feat/isarch-path-cache`、`feat/linearize-tri-strategy-grafted`、`feat/loop-region-merge`、`feat/random-fill-20261112`、`feat/rust-testcase-20261112`、`feat/witness-randomization`、`fix/fullsym-defer-exit-check-20261117`、`fix/fullsym-iter-defer-20261116`、`fix/fullsym-iter-query-20261116`、`fix/fullsym-pma-query-20261117`、`fix/fullsym-segment-dedup-20261116`、`fix/fullsym-timeout-iter-memory-20261116`、`fix/fullsym-timeout-iter-probe-20261116`、`fix/fullsym-timeout-iter-proof-20261116`、`fix/fullsym-timeout-iter-subset-20261116`、`fix/fullsym-timeout-iter-undo-20261116`、`fix/isarch-quick-failures`、`fix/seg-20261112`、`fix/wmvv-20261112`、`fix/z3-link-tests-20261119`、`fuzz/exp/loop-feedback-20261119`、`fuzz/feat/ablation-base-20261119`、`fuzz/feat/ablation-observer-agreement-20261119`、`fuzz/feat/common-input-domain-20261119`、`fuzz/feat/initial-observation-reuse-20261119`、`fuzz/feat/loop-witness-20261119`、`fuzz/feat/pt-construction-record-20261119`、`fuzz/main`、`isarch`、`master`、`perf/smt-long-20261119`、`perf/smt-long-20261120`、`perf/translateaddr-20261119`、`primitive/abc-20261112`
- Sail-RISC-V。`codex/visg-lookup-r85`、`feat/atomic-20261115`、`feat/sail-riscv-ir-20261110`、`fix/sail-reserved-classify-20261117`、`fix/seg-model-20261112`、`fix/seg-model-counter-20261114`、`fix/seg-model-loop-20261114`、`fix/zvksha2-sew-assert`、`isarch`、`master`、`model-fix-vd-nf`、`primop-20261112`

