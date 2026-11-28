# S1 与合并条件选边的合并准备（2026-11-28）

**可以合入。** 候选 `381ea4c4` 完成了简报规定的验收。C15 的八个合并格转为 PASS，H5 的四个长跑合并格保持 PASS，其余各格与 `isarch@9b21fb84` 一致。实际合入由 Claude 执行，STORE／LOAD 长跑按简报留给后续安排。

## 合并版本

| 项目 | 提交 |
| --- | --- |
| 私有分支 | `perf/s1-merge-isarch-20261128` |
| 合并提交 | `381ea4c421e1f5466f951c418e0cee50423f4db9` |
| 第一父提交 | `6bcca9638c83e10936c1dafda5e7fd5ed525bd02` |
| 第二父提交 | `9b21fb84d0f5f324c70a0629ba09f16ffdf46a9b` |
| 额外修正 | 无 |

在 `.worktree/isla-s1-effect-defer-20261128` 从 `perf/merge-cond-specialize-20261128` 开分支，执行 `git merge isarch` 无冲突。候选包含 S1 的 `35d657f6`、`71ffd582`、`438662e3`，合并条件选边的 `528aab60`、`6bcca963`，以及 isarch 基点的 H5／E5 修复和符号位宽切片。工作树保留已有 `artifacts/`。 [合并记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/source.txt)

## 测试结果

| 验收 | 结果 |
| --- | --- |
| `cargo fmt --check` | 退出 0。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/fmt.log) |
| `cargo test -p isla-lib -- --test-threads=16 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | 退出 0。单元测试 1,514 项、集成测试 54 项、文档测试 3 项通过。27 项沿用库内忽略标记，按简报跳过 1 项基点已知失败。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/isla-lib.log) |
| `cargo build --release` | 退出 0，生成可运行的 `target/release/isarch`。使用 Rust 1.93.1 和官方 Z3 `d6c9b4fbb`。 [构建日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/release.log) · [二进制版本](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/isarch-version.txt) |
| `make -C isla test-path-merge` | 退出 0，逐格结果见下表。 [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix.log) |
| `make solve-MRET THREADS=64 SOLVE_TIMEOUT=60s OUTER_TIMEOUT=75s` | 退出 0，求解批报告 `status=finished` 并生成用例。使用冻结的 `rv64d.ir`、`configs/riscv64_difftest.toml` 和 Make 默认的 `smt-thread-interrupt` 构建特性。冒烟在独立目录运行，保留工作树已有的 MRET 日志。 [命令日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/mret.log) · [求解日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/mret/output/log/MRET.log) · [IR 与配置来源记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/mret-inputs.sha256) |

矩阵、构建和 MRET 任务均由本机 scheduler 确认退出 0，调度器也已结束。选择本机是为了使用已有的 Sail、Rust 和官方 Z3，并复用基点的执行环境。 [逐项终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/scheduler/queue-status.json) · [调度结束记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/scheduler/ended.json)

## 全矩阵逐格对照

候选从上层运行 `make -C isla test-path-merge`。两版均覆盖 88 个场景、1,056 格，包括 B64／B129、缺省／长跑配置和关闭／递归／平铺三种模式。两版均在本机 scheduler 执行，使用同一套 Sail 和官方 Z3 `d6c9b4fbb`。两版的矩阵每条外部命令限时 30 秒，调度外限 900 秒。 去掉工作树路径后，1,044 份生成配置内容逐份相同。基点直接复用独立工作树 `9b21fb84` 的完整结果，核对了源码版本、干净的跟踪文件和已确认的退出码 0。基点耗时 538.69 秒，候选耗时 477.02 秒。 [基点任务与终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/baseline/queue-status.json) · [基点矩阵](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/baseline/results.json) · [候选矩阵](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix/scenarios.md) · [配置对照](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix-config-comparison.json)

| 场景 | 位宽 | 配置 | 模式 | 基点 `9b21fb84` | 候选 `381ea4c4` |
| --- | --- | --- | --- | --- | --- |
| C15 | B64 | 缺省 | 递归 | XFAIL | PASS |
| C15 | B64 | 缺省 | 平铺 | XFAIL | PASS |
| C15 | B64 | 长跑 | 递归 | XFAIL | PASS |
| C15 | B64 | 长跑 | 平铺 | XFAIL | PASS |
| C15 | B129 | 缺省 | 递归 | XFAIL | PASS |
| C15 | B129 | 缺省 | 平铺 | XFAIL | PASS |
| C15 | B129 | 长跑 | 递归 | XFAIL | PASS |
| C15 | B129 | 长跑 | 平铺 | XFAIL | PASS |
| H5 | B64 | 长跑 | 递归 | PASS | PASS |
| H5 | B64 | 长跑 | 平铺 | PASS | PASS |
| H5 | B129 | 长跑 | 递归 | PASS | PASS |
| H5 | B129 | 长跑 | 平铺 | PASS | PASS |

基点有 1,020 PASS、24 XFAIL、12 TODO，候选有 1,028 PASS、16 XFAIL、12 TODO。除 C15 的八项预期变化外，其余 1,048 格状态一致，两版均无 `FAIL`、`XPASS` 或矩阵执行错误。B15 和 I8 各保留八格 XFAIL，D2 保留十二格 TODO。 [全部 1,056 格](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix-cells.tsv) · [差异记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix-comparison.json)

场景验收依据是求解完整退出，以及测试对寄存器结果、访存事件和异常等可观测结果的核对。C15 的两个输入分别得到 `out_value=1` 和 `out_value=0`，均无写事件。H5 的四个输入均得到预期的有序写入及返回寄存器值。逐格脚本只比较状态与错误字段。 [C15 语义检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix/C15-unreachable-reset/B64-default/recursive.log) · [H5 原始输出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/s1-merge-prep/matrix/H5-split-store-loop)
