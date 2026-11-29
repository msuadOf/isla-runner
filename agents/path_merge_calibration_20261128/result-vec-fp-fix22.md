# vec-fp-fix22 向量与浮点热点

三个向量站点的目标计数均降到 0。浮点站点的位域见证试改仍有 9 次原生查询，已撤回。三个修复分别提交在 `perf/vec-fp-fix22-20261129`，基点为最新 isarch `bf1a85fa`，分支头为 `f676ccf8`。

| Clause | Sail 位置和函数 | 30 秒档站点 | 基线次数／累计秒 | 候选次数／累计秒 |
| --- | --- | --- | ---: | ---: |
| `MVVMATYPE` | `core/arithmetic.sail:93:12`，`mult_to_bits_half` | Low 范围证明 | 884／124.40 | 0／0 |
| `RIVVTYPE` | `vext_utils_insts.sail:438:11`，`init_masked_source@58` | 成功区域独占墙钟 | 555／105.43 | 0／0 |
| `VAESDM` | `vext_regs.sail:244:30`，`set_V_bits`，`execute@45240` | `UnknownDeferredMode` 写回拒绝与区域独占墙钟 | 33／34.87 | 0／0 |
| `F_MADD_TYPE_D` | `fdext_regs.sail:523:6`，`accrue_fflags` | 已返回的原生布尔查询 | 9／119.92 | 9／127.11（试改） |

前三行的目标开销减少 100%，候选为零。各线程的累计时长可超过程序墙钟。`RIVVTYPE` 的 `init_masked_source:434` 循环头布尔查询另从 599 次、37.71 秒降为 0。`VAESDM` 达到写回拒绝不超过 3 次的目标，同一循环区域另有 12 次到限中止，停止前累计 267.16 秒，短档未观测到该区域成功汇合。四个 clause 均到程序限时，DAG 为 `partial`，执行错误路径为 0。共享机负载下，本档只签收局部计数。 [原始日志和实际参数](../../output/vec-fp-fix22-20261129/probes/) · [同站点统计](../../output/vec-fp-fix22-20261129/probe-comparison.json)

## 实现与提交

| Clause | 实现和边界 | 提交 |
| --- | --- | --- |
| `MVVMATYPE` | Low 使用同宽 `@bvmul`。High 仍对两参数按各自符号性转换、计算宽乘积并取高半。已有 `const_primops` 只返回配置常量，因此扩展通用配置装载，解析带参 Jib 函数体并保留原函数签名。模型绑定仅在全符号 TOML 中。 [配置:79][mul-config] · [解析:1363][loader] · [装载:240][init] · [原语:1216][mul] | `c1e042ae` |
| `RIVVTYPE` | 配置替换体沿用 Sail 参数检查、`vstart`、`vl-1` 和 LMUL 对实际元素数的计算，调用已有的 `isla_init_mask` 一次生成全部掩码位。 [配置:108][mask-config] | `c622a7df` |
| `VAESDM` | 截断前由原始表达式的无符号上界证明索引有效。32 项覆盖零扩展前的完整 5 位值域，允许带守卫写回。范围未证明时沿用原边界检查。单测覆盖全部 32 个写回结果、31 项向量和符号扩展越界。 [写回:591][write] · [范围:101][upper] · [单测:252][write-test] | `f676ccf8` |
| `F_MADD_TYPE_D` | `neq_bits` 为具体化布尔值查询 `old == (old | flags)` 的两种取值。基线 9 个完成的慢查询均返回 SAT，另有 6 个查询在程序到限时中止。试改在已有见证中用位域全 1／全 0 试值，只有完整路径前提和查询条件都满足才接受。它用 14 次位域修补替换了已有见证命中，仍未减掉慢查询。仅改旧位域不能补出所需的浮点输入见证，因此撤回试改。 [布尔检查:145][bool] · [试改与红绿测试][float-patch] | 诊断完成 |

## 回归

- Rust 定向首轮为 4 红，含浮点试改的候选为 4 绿。最终 `cargo test -p isla-lib -- --skip i128_to_i64` 的单测为 1576 通过、27 忽略、3 筛除，集成测试通过。`python3 -m unittest discover -s test/path-merge` 的 22 项通过。已运行 `cargo fmt` 和 `cargo fmt --check`。 [红档](../../output/vec-fp-fix22-20261129/rust-red-r3.log) · [试改绿档](../../output/vec-fp-fix22-20261129/rust-green-r3.log) · [最终 Rust](../../output/vec-fp-fix22-20261129/rust-green-final.log) · [Python](../../output/vec-fp-fix22-20261129/python.log)
- 在冻结 IR 上直接调用两个实际替换函数。乘积的四种符号性组合各查 High 和 Low，源掩码查实际元素截断和 `vl=0`。基线与候选均通过。 [基线](../../output/vec-fp-fix22-20261129/base-config-smoke/smoke-r2.log) · [候选](../../output/vec-fp-fix22-20261129/candidate-config-smoke/smoke-r2.log)
- 从两个工作树的上层分别执行 `make -C isla test-path-merge`。最终 1308 格逐格一致，含 1296 PASS、12 TODO，覆盖 B64／B129、default／long 和三种模式。基线 `A13` 首次 Sail 转 IR 到 30 秒外限，12 格定向重跑通过。结果比较含状态、路径数和形状检查，12 格诊断的源路径前缀随工作树而异。 [矩阵对比](../../output/vec-fp-fix22-20261129/matrix-comparison.json) · [候选矩阵](../../output/vec-fp-fix22-20261129/candidate-matrix_final/scenarios.md) · [基线补跑](../../output/vec-fp-fix22-20261129/base-matrix-retry-A13.log)

冻结 SD 和 LOAD 分别用 120 秒程序限时、145 秒外限、`-T 32`。两版都完成前两个区域窗口，窗口步数逐项相同，均进入第三片。四项均随程序限时结束，执行错误路径为 0。共享首段耗时未见退化，整场墙钟含到限收尾。

| 冻结 Clause | 完成窗口步数 | 首段共享墙钟／秒，基线 → 候选 | 整场墙钟／秒，基线 → 候选 |
| --- | --- | ---: | ---: |
| `STORE / 0x0020b023` | 46179、371061 | 27.80 → 25.63 | 121.85 → 136.36 |
| `LOAD / 0x0000b103` | 44367、365057 | 27.29 → 26.83 | 122.57 → 126.07 |

[SD 基线](../../output/vec-fp-fix22-20261129/probes/base-STORE/run.json) · [SD 候选](../../output/vec-fp-fix22-20261129/probes/candidate-STORE_final/run.json) · [LOAD 基线](../../output/vec-fp-fix22-20261129/probes/base-LOAD/run.json) · [LOAD 候选](../../output/vec-fp-fix22-20261129/probes/candidate-LOAD_final/run.json)

## 复现

Sail 行号对应诊断所用的 Sail-RISC-V `2edce019`。向量及浮点用 clause-screen2 的冻结 RV64D IR，来源 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。两版使用 Rust 1.93.1 和 Z3 5.4.0.0 `d6c9b4fbb`。4090 的调度资源不足以接另一项 32 线程探针，选择本机做同节点对照。短档程序限时 30 秒、外限 55 秒。最终 `MVVMATYPE` 首轮外限打断写出，原预算复跑，外限放宽为 65 秒。 [冻结输入来源](../../output/clause-screen2b-20261129/provenance/sha256.txt) · [诊断](result-vec-loop18.md) · [浮点诊断](result-float-sym18.md) · [调度终态](../../output/vec-fp-fix22-20261129/local-scheduler/queue-status.json)

在仓库根目录执行。以下命令使用已构建的基线与最终候选，并生成新的输出目录。

```bash
evidence="$PWD/output/vec-fp-fix22-20261129"
tag="_repro_$(date +%s)"
python3 "$evidence/prepare-validation.py" "$tag"
python3 scheduler/scripts/run_remote.py --execution-backend process \
  --session t1 --node public-Super-Server \
  --run-dir "$evidence/scheduler$tag" --batch "$evidence/probe$tag-batch.json" \
  --continue-on-error --continue-on-timeout
python3 "$evidence/summarize.py"
```

需要重建时，在对应 Isla 工作树运行下列命令。浮点试改的日志由最终候选加 [试改补丁][float-patch] 后按同一命令构建和运行得到。

```bash
cargo --config "env.ISLA_Z3_PREFIX=\"$HOME/.local/opt/z3-official-d6c9b4fbb\"" \
  --config profile.release.debug=0 build --offline --locked --release \
  --bin isarch --target-dir target/release-build -j 12
cargo --config "env.ISLA_Z3_PREFIX=\"$HOME/.local/opt/z3-official-d6c9b4fbb\"" \
  test -p isla-lib -- --skip i128_to_i64
python3 -m unittest discover -s test/path-merge
cargo fmt --check
```

[mul-config]: ../../.worktree/isla-vec-fp-fix22-20261129/configs/riscv64_xiangshan_fullsym.toml#L79
[mask-config]: ../../.worktree/isla-vec-fp-fix22-20261129/configs/riscv64_xiangshan_fullsym.toml#L108
[loader]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/config.rs#L1363
[init]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/init.rs#L240
[mul]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/primop.rs#L1216
[write]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/executor.rs#L591
[upper]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/smt/no_smt.rs#L101
[write-test]: ../../.worktree/isla-vec-fp-fix22-20261129/isla-lib/src/executor/tests/boundary_regression_tests.rs#L252
[bool]: ../../isla/isla-lib/src/primop.rs#L145
[float-patch]: ../../output/vec-fp-fix22-20261129/fflags-witness-trial.patch
