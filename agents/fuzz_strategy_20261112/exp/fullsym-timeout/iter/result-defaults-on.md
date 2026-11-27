# 路径合并缺省开关实测

**A 组十项部分提交不能整组缺省开启。** 基点的 `isla-lib` 全库 1,473 项通过。单独开启 A 后新增 7 项失败，其中操作数重试进入嵌套分片时触发祖先逻辑臂不变量的 panic。性能矩阵的四臂均开启 A，因此 A 的判断来自逐组功能回归。[基点全库][base-lib] · [A 组全库][a-lib] · [panic 调用栈][backtrace]

- **B 组定长汇合续接不能缺省开。** A+B 的 STORE 少 8 个成功根、9 个完成根。LOAD 根数相同，仍多用 285.83 CPU 秒和 57.97 墙钟秒。
- **C 组增量选择图与约束依赖切片不能缺省开。** A+C 的 STORE 少 11 个成功根、12 个完成根，多用 433.52 CPU 秒。LOAD 的 `vmem_read_addr@246` 操作数重试拒绝由 15 次增至 16 次。

## 四臂对照

| 臂 | 指令 | 成功／完成／启动根 | CPU 秒 | 墙钟秒 | 峰值 RSS GiB | 发布叶数 | `dto_equal` | 拒绝与退出 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 基线 A | LOAD | 33／35／38 | 3,006.31 | 605.89 | 7.255 | 6 | `true` | 19 个推演拒绝，程序到限 124 |
| A+B | LOAD | 33／35／38 | 3,292.14 | 663.87 | 7.150 | 6 | `true` | 19 个推演拒绝，程序到限 124 |
| A+C | LOAD | 33／35／38 | 2,947.50 | 604.10 | 6.798 | 6 | `true` | 20 个推演拒绝，程序到限 124 |
| A+B+C | LOAD | 33／35／38 | 2,796.10 | 604.49 | 6.797 | 6 | `true` | 19 个推演拒绝，程序到限 124 |
| 基线 A | STORE | 67／73／74 | 2,941.09 | 608.40 | 6.075 | 7 | `true` | 11 个推演拒绝，程序到限 124 |
| A+B | STORE | 59／64／65 | 3,162.24 | 604.50 | 6.078 | 3 | `true` | 5 个推演拒绝，程序到限 124 |
| A+C | STORE | 56／61／61 | 3,374.61 | 610.61 | 5.915 | 2 | `true` | 5 个推演拒绝，程序到限 124 |
| A+B+C | STORE | 60／66／66 | 3,160.22 | 604.30 | 5.860 | 7 | `true` | 10 个推演拒绝，程序到限 124 |

八场均由程序主动到限，退出 124，随后发布部分缓存。逐路径超时和 SMT 超时均为 0，未出现 panic 或栈溢出。表中的推演拒绝排除整场停止时的 `ProgramStopped` 收尾事件。八份缓存用各自的二进制和场景读回，3.60–5.73 秒内完成 `dto_equal=true` 校验，读回命令均退出 0。[性能调度结果][perf-results] · [读回调度结果][readback-results] · [逐场汇总][summary]

### LOAD 长根推进

三个到限在途根均从 `vmem_read_addr@149` 进入。末次位置取四场相同编号的截止采样。不同分支可能重复进入同一函数，位置用于说明已观测到的推进。

| 任务 | 基线 A | A+B | A+C | A+B+C |
| --- | --- | --- | --- | --- |
| 274 | `vmem_read_addr@231` 交付汇合 | `vmem_read_addr@231` 交付汇合 | `pmpCheck@83` 交付汇合 | `pmpCheck@80` 折叠出口 |
| 275 | `pmpRangeMatch@16` 交付汇合 | `pmpCheck@80` 折叠出口 | `vmem_read_addr@257` 交付汇合 | `vmem_read_addr@257` 交付汇合 |
| 278 | `vmem_read_addr@231` 交付汇合 | `vmem_read_addr@231` 交付汇合 | `vmem_read_addr@257` 交付汇合 | `vmem_read_addr@231` 交付汇合 |

- A+B 的整体 CPU 增加 285.83 秒（9.5%），墙钟增加 57.97 秒（9.6%）。从探索起算，基线在第 600.24 秒收齐执行结果，A+B 在第 654.50 秒收齐。两场任务 274、278 的最后位置相同，三条长根均在途。
- A+C 的 CPU 减少 58.81 秒（2.0%），峰值 RSS 减少 0.457 GiB。任务 278 最后位置由 `vmem_read_addr@231` 推进到 `@257`，任务 274 的最后位置仅到 `pmpCheck@83`。操作数重试拒绝集中在 `vmem_read_addr@246`，计数由 15 增至 16。逐条拒绝诊断有采样上限，能定位到区域与拒绝位置，无法把多出的事件唯一归到某个任务编号。
- A+B+C 的 CPU 减少 210.21 秒（7.0%），峰值 RSS 减少 0.458 GiB。任务 274 在截止采样中的根内历时由 250.02 秒减至 33.54 秒，只登记到 `pmpCheck@80`。四臂的成功根、完成根和 6 叶签名逐项一致。

[LOAD 基线][load-base] · [LOAD A+B][load-b] · [LOAD A+C][load-c] · [LOAD 全开][load-all]

### STORE 长根推进

- A+B 比基线少 8 个成功根、9 个完成根，多用 221.15 CPU 秒（7.5%）。任务 273、274 都完成了 `pmpCheck@80`，基线在这两个任务上各进一步完成 `range_subset@13`、`matching_pma_bits_range@22`、`pmaCheck@3` 和 `phys_access_check@5`。A+B 的任务 275 在 `phys_access_check@5` 到限。发布叶数从 7 减至 3，保留的 3 个签名都在基线中。
- A+C 比基线少 11 个成功根、12 个完成根，多用 433.52 CPU 秒（14.7%）。任务 273、274、275 都只完成到 `pmpCheck@80`。基线任务 273、274 各继续完成四个根，任务 275 又完成 `range_subset@13`、`matching_pma_bits_range@22`、`pmaCheck@3`。发布叶数从 7 减至 2，两个签名均在基线中。
- 全开比基线少 7 个成功根和 7 个完成根，多用 219.13 CPU 秒（7.5%）。任务 273 和 274 在基线走到 `checked_mem_write@6`，分别在 `clint_store@119` 交付汇合处分片和到限在途。全开时两者最后登记的根均为 `pmpCheck@80`。全开的任务 275 则走到 `checked_mem_write@6` 并保留前缀，基线该任务最后登记到 `pmaCheck@3`。已发布 7 叶中有 6 个签名与基线相同。

[STORE 基线][store-base] · [STORE A+B][store-b] · [STORE A+C][store-c] · [STORE 全开][store-all]

## 功能回归

| 检查 | 结果 |
| --- | --- |
| TDD 与格式 | A 的配置测试 5 项预期失败，改缺省后配置模块 82 项通过。B 的配置快照 1 项先失败后通过。C 的 TOML 与求解选项 2 项先失败后通过。`cargo fmt --check` 通过。[测试日志][regression] |
| `isla-lib` | 只过滤已知 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。基点 1,473 通过、0 失败。A 和 A+B 均为 1,466 通过、7 失败。全开为 1,468 通过、相同 7 项失败，包含 C 新增的两项通过用例。各版本 27 项原有忽略。 |
| `isla` | `cargo test -p isla --no-fail-fast` 首轮 7 项编码测试缺根目录 `rv64d.ir`。链接冻结 IR 后完整复跑退出 0，共 372 项通过，其中入口库 306 项、`isarch` 二进制 26 项。 |
| Sail I1–I8 | B64、B129 各跑关闭合并、递归、平铺，共 48 格。基线与全开均 44 格通过。I8 的两种位宽在递归和平铺模式均预期 2 叶、实得 4 叶，守卫形状也与基点的失败一致。48 份路径 JSON 按路径排序后逐字段相同。 |
| `make solve-MRET` | 基点、全开均退出 0，`finished`，未完成路径为 0。均生成 `Retire_Success` 和 `Illegal_Instruction` 各一条。 |

本工作树包含 I1–I7。I8 使用上轮审查冻结的 `I8-sequential-top-level-product` 源码与形状夹具，两侧使用同一份 Sail 场景、Sail 插件、Sail 0.20.1 与 Z3 5.4.0.0。[Sail 基点][sail-base] · [Sail 全开][sail-all] · [I8 夹具][i8] · [isla 首轮][isla-first] · [isla 完整复跑][isla-all] · [MRET 基点][mret-base] · [MRET 全开][mret-all]

MRET 两轮试跑均显示 A 开启时样例次序与路径签名互换，非法指令样例的 `vl` 从 15 变为 0。候选单关 B、C 后仍复现，两侧的返回值覆盖和运行摘要相同。候选显式关闭 A、B、C 后恢复基点的样例签名、次序与 `vl`。[仅开 A][mret-a] · [显式关闭 A、B、C][mret-off]

### A 组新增的七项失败

| 测试 | 变化与定位 |
| --- | --- |
| `verified_prefix_requires_master_and_the_specific_reason_category` | 夹具借全关缺省构造开关组合。开启 A 后从 `UnknownFiniteDomain` 起命中应拒绝的断言。 |
| `unknown_z3_nested_arm_keeps_root_and_survivor` | 注入 Z3 未判定后，旧测试要求丢掉未判定臂并返回 `false`。开启部分提交后，返回值断言失败。单关 `partial_commit_unknown_z3` 恢复通过。 |
| `unknown_z3_nested_arm_panics_in_both_organizers` | 同一类注入在测试的 panic 策略下得到可继续的部分提交，预期的 panic 没有出现。单关 `partial_commit_unknown_z3` 恢复通过。 |
| `region_merge_policy_inheritance_and_global_off` | 局部 `off` 组合的输出由 3 路径变 1 路径。单关 `partial_commit_control` 恢复旧分组。 |
| `prefix_disabled_by_default_replays_the_root` | 此测试依赖关闭前缀提交后的整根拒绝及重放。显式关闭 `partial_commit_prefix` 恢复通过。 |
| `region_util_depth_above_sixteen_keeps_all_input_behavior` | 深度 16 时，逐输入等价检查已通过，最大深度仍是 16，合并路径数变为 1，触发原来的多路径断言。单关 `partial_commit_structure` 恢复通过。 |
| `symbolic_finite_domain_region_preserves_retry_and_rollback` | 手工夹具设置了嵌套区域执行状态，未建立祖先逻辑臂。开启 `partial_commit_retry_operand` 后，互补守卫分片在 `separate_nested_fragments` 触发不变量 panic。单关该开关恢复通过。 |

逐项复核通过临时检出修改测试夹具完成。实验分支保留上表的原始回归结果。[A+B 全库][ab-lib] · [全开全库][all-lib] · [单项关闭记录][regression] · [操作数重试单项关闭][retry-off]

## 版本、输入与计数

- 私有分支 `perf/defaults-on-20261128`，基点 `e80727c4`。A、B、C 组依次为 `6a35b1b3`、`8d2ec01d`、`4a4388b9`。三个提交分别修改配置缺省及对应测试，`arms_as_tasks=false`。仍可通过 TOML 或命令行关闭受测选项。
- 基线保留冻结 TOML 中显式为 `true` 的 A 组配置，场景副本省去 B、C 项。候选三臂均省去 A、B、C 项，A、B、C 的开启由代码缺省提供。A+B 臂用命令行显式关闭 C，A+C 臂显式关闭 B。两种指令的冻结 IR 和原场景分别逐字节相同。[任务参数][batch] · [版本与输入哈希][hashes]
- 两个二进制使用同一套编译参数和官方 Z3 5.4.0.0（`d6c9b4fbb`）。每场 `-T 64`，整场及逐路径限时各 600 秒，外限 690 秒，逐路径到限策略为缺省 `panic`，进程栈软限 64 MiB。scheduler 按本机余量派发，待提交深度为 4。提交时另一个 LOAD 探针持有本机预约锁，本批排队到锁释放。基线和全开 LOAD 同时运行，之后各场顺序运行。各场启动和退出处的一分钟负载均值介于 42.29 与 71.38，LOAD A+B 从 50.06 升到 71.38。资源差值为这八场的实测。[调度日志][scheduler]
- 成功根取 `merge_root_end` 中的 `success`。完成根包含已收尾的成功、拒绝和部分提交前缀。到限在途根单列。按指令编码入口、调用栈、区域函数与 PC 配对。CPU 秒为进程用户态与内核态用量之和，峰值 RSS 来自进程回收时的资源用量。叶数以缓存清单的全部路径签名计数。

[regression]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/
[base-lib]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/lib-matrix-baseline.log
[a-lib]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/lib-matrix-A.log
[ab-lib]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/lib-matrix-AB.log
[all-lib]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/candidate-lib-exact-filter.log
[backtrace]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/finite-domain-backtrace.log
[retry-off]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/A-retry-opt-out.log
[isla-first]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/candidate-isla.log
[isla-all]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/candidate-isla-with-ir.log
[sail-base]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/sail-baseline.md
[sail-all]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/sail-candidate.md
[i8]: ../../../../../.worktree/isla-load-long-20261126/artifacts/extra-scenes/I8-sequential-top-level-product.sail
[mret-base]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/mret-baseline/output/rv64_zMRET.json
[mret-all]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/mret-candidate/output/rv64_zMRET.json
[batch]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/batch.json
[hashes]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/checksums.sha256
[scheduler]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/scheduler.log
[mret-a]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/mret-A/output/rv64_zMRET.json
[mret-off]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/regression/mret-all-disabled/output/rv64_zMRET.json
[load-base]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-baseline-LOAD/measurements.json
[load-b]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-B-LOAD/measurements.json
[load-c]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-C-LOAD/measurements.json
[load-all]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-all-LOAD/measurements.json
[store-base]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-baseline-STORE/measurements.json
[store-all]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-all-STORE/measurements.json
[store-b]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-B-STORE/measurements.json
[store-c]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/defaults-on-C-STORE/measurements.json
[perf-results]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/scheduler-run/results.jsonl
[readback-results]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/readback-scheduler-run/results.jsonl
[summary]: ../../../../../.worktree/isla-defaults-on-20261128/artifacts/defaults-on/summary.txt
