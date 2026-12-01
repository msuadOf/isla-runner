# 浮点向量逐元素循环到限复测（2026-12-01）

**12 条 clause 中，4 条从 600 秒到限转为完整 DAG。** 本机用时分别为 `VFWCVTBF16_F_F_V` 26.87 秒、`RFWVVTYPE` 457.01 秒、`FVVMTYPE` 503.27 秒、`FWVVMATYPE` 595.24 秒。4 项均已认证，错误与未完成路径均为 0。其余 8 条仍到限。私有分支候选为 `c49aff90`，基于 `d77c384c`，库测试和全矩阵通过。 [600 秒逐项证据](../../output/vec-fp54-20261201/results-600.tsv) · [矩阵结果](../../output/vec-fp54-20261201/matrix-summary.json)

## 实现与测试

- 逐元素合并会让多个 ITE 值臂引用同一旧值。有限域上界原来逐臂递归，同一个共享定义在一轮查询中被多次展开。现在在一次上界查询内按定义身份复用值臂结果，包括未能给出上界的结果。需要结合断言和活动守卫的结果再按输入符号区分，作用域随本次查询结束。原有候选顺序、断言交集和守卫约束照常参与计算。选择这个改法是因为调用栈直接命中该遍历，在合并后共享值的所有模型上通用，改动只涉及有限域上界计算。 [实现](../../.worktree/isla-vec-fp54-20261201/isla-lib/src/smt/finite_domain.rs#L292)
- 12 轮、36 个共享 ITE 定义的 Rust 红测在基线访问值臂 12,285 次，候选访问 36 次，约 **341 倍**。另一组输入域由断言约束，候选仍只访问 36 次 ITE，执行 62 次带上下文的上界计算，进入和回退活动臂时均得到对应候选集。最小 Sail 场景核对多轮标志累积的 8 组输入、输出标志和最终比较结果，关闭合并为 8 条路径，recursive、flat 各为 1 条。 [定向测试](../../.worktree/isla-vec-fp54-20261201/isla-lib/src/smt/finite_domain/tests.rs#L20) · [红测](../../output/vec-fp54-20261201/red-rust.log) · [绿测](../../output/vec-fp54-20261201/green-rust.log) · [Sail 场景](../../.worktree/isla-vec-fp54-20261201/test/path-merge/scenarios/loops/shared-flag-value-arms.sail#L1)
- 完整 `cargo test -p isla-lib --locked --offline --config profile.dev.debug=0 --config profile.test.debug=0 -j12` 通过，1,629 项主库单测通过、28 项按仓库标记忽略，集成和文档测试全部通过。`make test-path-merge` 以六组覆盖 154 个场景，共 1,848 格全部通过。新场景首次制单缺少观测字段声明，补齐后重新运行该组，另五组结果沿用同一 Rust 源码。与同树基线 `55e23ac1` 的既有矩阵对照，规范化诊断中的工作树路径后，1,836 格逐格一致。运行二进制来自中间提交 `4ae83d7e`，最终提交只补充了 Sail 场景的观测字段声明。 `cargo fmt --all --check` 和 `git diff --check` 通过。 [库测试日志](../../output/vec-fp54-20261201/lib.log.gz) · [全矩阵结果](../../output/vec-fp54-20261201/matrix-results.json.gz)

## 短档热点

30 秒档五项均写出 `partial` DAG。120 秒档基线只有 FVVTYPE 在外限内写出 `partial` DAG，其余四项由外限收尾。候选的五项 120 秒档均写出 `partial` DAG，错误为 0。下表是最后可用合并计时快照中的原生 SMT check 数，含区域内外已返回的查询。秒数为各工作线程的累计墙钟。拒绝计数优先取最终 `SPECULATION_REJECT_STATS`，外限项用最后可用周期快照。 [逐站点原始汇总](../../output/vec-fp54-20261201/baseline-probe-analysis.json) · [候选短档](../../output/vec-fp54-20261201/candidate-probe-analysis.json)

| Clause | 30 秒原生次数／线程秒 | 120 秒原生次数／线程秒 | 30 秒拒绝 U／R／P | 120 秒拒绝 U／R／P | 120 秒主要在途函数与 Sail 行 |
| --- | ---: | ---: | ---: | ---: | --- |
| FVFMTYPE | 1,387／30.02 | 1,415／15.26 | 18／109／95 | 18／165／0 | `fp_gt`、`fp_ge`，`vext_fp_utils_insts.sail:258、270` |
| FVFMATYPE | 1,575／25.27 | 1,774／22.43 | 24／0／218 | 24／0／0 | `riscv_f32_symbolic_bits`、`riscv_f16MulAdd`，`softfloat_symbolic_f32.sail:12`、`softfloat_symbolic_f16.sail:43`，另有 `accrue_fflags` |
| FVVTYPE | 2,285／19.96 | 2,297／16.90 | 27／0／152 | 27／0／68 | `riscv_f64_result_bits`、`accrue_fflags`，`softfloat_symbolic_f64.sail:12`、`fdext_regs.sail:522–523` |
| FVFTYPE | 1,793／8.75 | 1,803／24.37 | 32／0／254 | 32／0／0 | `_get_Fcsr_FFLAGS`、`riscv_f16Sub`、`riscv_f64_result_bits`，`fdext_regs.sail:522`、`softfloat_symbolic_f64.sail:12` |
| VFUNARY0 | 1,635／15.90 | 1,598／31.74 | 18／0／187 | 18／0／0 | `ieee_has_overflow`、`ieee_pack_shared_flags`，`ieee_fp_exceptions.sail:73–80` |

30 秒档已结束区域的主要热点也集中在元素循环。FVFMTYPE、FVFTYPE 的 mask 区域分别位于 `vext_fp_vm_insts.sail:131`、`vext_fp_insts.sail:983`。FVFMATYPE、FVVTYPE 的 `ieee_operand_invalid` 均在 `ieee_fp_exceptions.sail:56`，FVVTYPE 与 VFUNARY0 还多次在 `accrue_fflags` 的 `fdext_regs.sail:523` 准入等待。短档按区域独占时间排序，避免重复累计嵌套区域。 [分站汇总](../../output/vec-fp54-20261201/baseline-probe-analysis.json)

U、R、P 分别为 `UnknownFiniteDomain`、`RetryOperand`、`ProgramStopped`。五项 U 均落在 `read_vreg_extra` 的 `vext_control.sail:357–369`。FVFMTYPE 的 R 在 `vext_fp_vm_insts.sail:140` 的结果位写回。120 秒档的 0 项 P 只表示截止外限前最近一次周期快照尚未记录该计数。30 秒与 120 秒部分运行换了节点或并行负载，快照数字按各自观测值记录。

| Clause | 120 秒窗最耗时的已返回查询站点 | 次数／线程秒 | 出口义务批次／前缀重放线程秒 | 30 → 120 秒回边样本 |
| --- | --- | ---: | ---: | ---: |
| FVFMTYPE | `execute` 的 mask 比较，`vext_fp_vm_insts.sail:131` | 75／7.37 | 428／38.43 | 18 → 18 |
| FVFMATYPE | `execute` 的 mask 比较，`vext_fp_insts.sail:1081` | 57／11.61 | 434／78.03 | 24 → 24 |
| FVVTYPE | `execute` 的 mask 比较，`vext_fp_insts.sail:65` | 30／5.68 | 453／49.71 | 27 → 27 |
| FVFTYPE | `assert_vector_num_elem_upto_128`，`vext_control.sail:124` | 122／3.42 | 466／92.47 | 192 → 240 |
| VFUNARY0 | `execute` 的 mask 比较，`vext_fp_insts.sail:439` | 70／18.31 | 410／50.40 | 18 → 18 |

## 原因

- **共享 ITE 值臂的重复展开覆盖逐元素比较、FMA、普通浮点算术和转换。** `FVFMATYPE` 与 `FVVTYPE` 在 43 秒调用栈中分别有 26、29 个线程落在 `value_bound`，分别有 29、32 个线程在计算有限域上界。汇合后的浮点标志和其他逐轮状态会持续积累带守卫的值。标志累积是形成共享值的实际途径之一，当前计数覆盖所有到达上界分析的共享 ITE。 [调用栈样本](../../output/vec-fp54-20261201/stack-samples.tar.gz) · [标志更新](../../sail-riscv/model/extensions/FD/fdext_regs.sail#L520)
- **逐元素认证与有限域投影仍消耗大量时间。** `FVFMATYPE` 在 18 秒调用栈中有 23 个线程位于单锚点候选排除，7 个位于出口义务重放，部分线程在 Z3 内等待锁。基线五项的 120 秒窗出口义务批次均返回 `Unsat`。候选在同一窗口处理了更多批次，分别为 FVFMTYPE 982、FVFMATYPE 554、FVVTYPE 877、FVFTYPE 619、VFUNARY0 1,026 批。前缀重放也随进度增长，仍占 610–1,532 个线程秒。浮点算术、比较与 FMA 在冻结 IR 中已接入 Isla 的原生 FP 运算。观测到的 SoftFloat 站点多在包装结果或汇合，当前证据指向通用执行成本。 [上界投影](../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L973) · [出口义务重放](../../isla/isla-lib/src/smt/deferred_assertions.rs#L571) · [浮点结果、FMA 与转换](../../sail-riscv/model/extensions/FD/softfloat_symbolic_f32.sail#L11)
- **循环控制仍有限域缺口。** 五项的 30 秒和 120 秒档均未记录 `loop_control_partition`、`loop_control_fragment` 或 `loop_control_unproven`。可见回边主要归属于各自的寄存器读取入口区域，FVFTYPE 另有 `execute@29015` 的连续元素循环回边。Sail 的元素次数由 SEW／LMUL 派生的 `num_elem` 决定，活动元素由 mask 决定，子运算枚举每轮使用。缺少分片事件以及读寄存器宽域拒绝说明存在可继续定位的控制开销。当前样本无法量化按 `num_elem` 或运算枚举拆片的收益。 [FVVTYPE 循环](../../sail-riscv/model/extensions/V/vext_fp_insts.sail#L64) · [FVFMATYPE 循环](../../sail-riscv/model/extensions/V/vext_fp_insts.sail#L1080) · [FVFMTYPE 循环](../../sail-riscv/model/extensions/V/vext_fp_vm_insts.sail#L130)

## 600 秒复测

两版同 clause 固定同一节点，使用相同 IR、TOML、Z3、`-T 32`。程序限时 600 秒，scheduler 外限 630 秒。表内取 isarch 启动到退出的实际墙钟，含初始化和清单写出。外限处理或共享机停顿会使实际退出时间越过 630 秒。只有退出 0、清单为 `complete/checked`、执行错误和未完成均为 0 才计为完成。 [逐项计时、路径、RSS 与调度终态](../../output/vec-fp54-20261201/results-600.tsv)

| Clause | 基线状态／秒 | 候选状态／秒 | 候选正常／未完成路径 |
| --- | --- | --- | ---: |
| `FVFMTYPE` | 外限／630.36 | 程序到限／616.80 | 84／6 |
| `FVFMATYPE` | 外限／630.61 | 外限／648.31 | —／— |
| `FVVTYPE` | 外限／630.47 | 外限／646.92 | —／— |
| `FVFTYPE` | 外限／630.33 | 程序到限／604.70 | 50／67 |
| `VFUNARY0` | 外限／630.48 | 程序到限／607.94 | 84／6 |
| `VFWCVTBF16_F_F_V` | 外限／630.05 | 完成／26.87 | 4／0 |
| `FVVMATYPE` | 外限／630.46 | 程序到限／611.33 | 96／24 |
| `RFVVTYPE` | 外限／630.52 | 程序到限／608.13 | 64／8 |
| `FWVVMATYPE` | 外限／630.25 | 完成／595.24 | 32／0 |
| `VFWUNARY0` | 程序到限／611.45 | 程序到限／604.65 | 16／43 |
| `RFWVVTYPE` | 外限／629.56 | 完成／457.01 | 24／0 |
| `FVVMTYPE` | 外限／630.39 | 完成／503.27 | 60／0 |

## 冻结 SD／LOAD

两版均以 600／630 秒执行冻结输入。SD 是 STORE `0x0020b023`，LOAD 是 `0x0000b103`。首轮四项均为已认证的 `partial` DAG，错误为 0，未完成路径为 1。同一指令的两版在 600 秒时观察到相同的访存回边数及最后回边上的 IR 步数，两版也都拆出 1／2／4／8 四片。

| 冻结指令及节点 | 共享首段译址，基线 → 候选（秒） | 访存回边数，基线 → 候选 | 最后一条回边 IR 步数 |
| --- | ---: | ---: | ---: |
| SD，本机 | 56.01 → 26.33 | 13 → 13 | 320,306 |
| LOAD，4090 | 47.64 → 71.14 | 6 → 6 | 44,234 |
| LOAD，本机并跑复核 | 245.55 → 247.41 | 2 → 2 | 44,248 |

4090 上 LOAD 首段单次慢了 49%。本机并跑同一阶段相差 1.86 秒，两版到达同一回边，首轮差异未稳定复现。本机复核两项均由外限收尾，缺最终清单。600 秒对照的可见执行进度持平，完整 DAG 用时待长档验证。SD 首轮峰值 RSS 从 2.72 增至 3.16 GiB，LOAD 首轮从 2.08 降至 1.86 GiB。共享节点的负载差异会影响绝对耗时。 [逐项进度和退出记录](../../output/vec-fp54-20261201/case-results.json.gz) · [两轮冻结日志](../../output/vec-fp54-20261201/solve-logs.tar.gz)

## 版本与复现

- Isla 基线 `d77c384c`，私有提交 `c49aff90`，分支 `perf/vec-fp54-20261201`，独立工作树 `.worktree/isla-vec-fp54-20261201`。Rust 1.93.1，Z3 5.4.0 `d6c9b4fbb`。两版均用 `cargo build --release --locked --offline --config profile.release.debug=false -j12 --bin isarch`。 [构建与队列证据](../../output/vec-fp54-20261201/)
- 12 条向量使用 RV64D、VLEN 128、ELEN 64 的 ir-regen27 IR 和 `VSXSEGTYPE/scenario.toml`，IR SHA-256 为 `9df191a643bd5b8dee7a13086d81469534a5a7ed95a9c4be3d5eca1ac0b5cd27`。SD／LOAD 使用原冻结 IR 和各自 TOML，IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [IR 来源](result-ir-regen27.md) · [冻结验收输入](result-arm-error-fix48.md#正式验收)
- 运行核心参数为 `-T 32 --tastic default --path-merging --path-cache-only --program-timeout <秒> solve-state --clause=<clause> --timeout 7200s`。短档程序限时／调度外限为 30／60、120／150 秒，采调用栈补跑 60／90 秒。用已有的 `--merge-diagnostics detail --region-progress true --probe-query-timings true` 采样。调度节点优先 4090，长档和候选短档按对应基线节点固定。追加的本机 LOAD 复核在独立工作树内求解，调度器首次在数据盘控制目录启动时预检未完成，改用原调度控制目录后两项均启动。 [完整实参和退出记录](../../output/vec-fp54-20261201/case-results.json.gz) · [调度运行脚本](../../output/vec-fp54-20261201/run.py)
