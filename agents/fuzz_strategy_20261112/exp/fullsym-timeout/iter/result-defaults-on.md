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

## A、B 组合入准备

按后续决定，在 `perf/defaults-a-20261128` 准备开启 A 组十项部分提交与 B 组定长汇合续接。分支基点为 `6a35b1b3`，B 组摘取提交为 `82ef8bad`，回归夹具提交为 `acbe29d7`。C 组提交 `4a4388b9` 仍在原实验分支，本分支的增量选择图和约束依赖切片均沿用缺省关闭。

### 七项回归及处理

A+B 修订前的 `isla-lib` 全库复现原来的 7 项失败，未出现新增 B 组失败。修订后的全库 1,474 项通过、0 失败，原有 27 项忽略，仅过滤指定的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。新增一个显式关闭操作数部分提交的用例，用于保留原来的拒绝断言。[修订前][ab-prep-red] · [修订后][ab-prep-green]

| 用例 | 处理与验证 |
| --- | --- |
| `verified_prefix_requires_master_and_the_specific_reason_category` | 测试初始配置显式关闭十项部分提交，再逐项开启总开关与拒绝类别，保留原判定矩阵。 |
| `unknown_z3_nested_arm_keeps_root_and_survivor` | 独立测试进程关闭 `partial_commit_unknown_z3`。保留仅余一条返回 `false` 的路径、根仍合并、丢弃一条未判定路径的断言。 |
| `unknown_z3_nested_arm_panics_in_both_organizers` | 独立测试进程关闭同一选项。保留两种组织方式触发分支可行性 panic、丢弃路径数仍为 0 的断言。 |
| `region_merge_policy_inheritance_and_global_off` | 独立测试进程关闭 `partial_commit_control`。保留局部 `off` 的 3 条路径，以及继承和强制模式各 1 条路径。 |
| `prefix_disabled_by_default_replays_the_root` | 改名为 `prefix_replays_the_root_when_disabled`，显式关闭 `partial_commit_prefix`，保留整根重放断言。 |
| `region_util_depth_above_sixteen_keeps_all_input_behavior` | 验收新的单路径结果。普通执行始终为 41 条路径，合并后为 1 条。缺省、16、32、64、−1 模式的记录最大深度依次为 40、16、32、40、40。Z3 核对输入覆盖和返回值等价均通过，说明父区继续汇合可减少路径且遵守深度上限。[逐模式结果][ab-prep-depth] |
| `symbolic_finite_domain_region_preserves_retry_and_rollback` | 使用生产区域入口建立带守卫的祖先逻辑臂。缺省开启时校验两个互补片段、各自逻辑臂和完整守卫。显式关闭时保留 `RetryOperand` 拒绝断言。两种模式均保留有限域、唯一值、回滚和零查询断言。[定向回归][ab-prep-retry] |

### 祖先逻辑臂不变量

原夹具手工写入 `RegionExecution` 后直接重试，缺少的祖先逻辑臂在真实执行到达分片入口时不可达。沿调用链核对如下。

- `region_merge.rs:598–621` 的分片入口取父臂，用它分配互补子臂。`region_merge.rs:652–664` 的操作数重试与 `region_merge.rs:993–1017` 的内层拒绝均使用该入口。长度与具体值重试分别在 `symbolic_length.rs:898–910`、`concrete_values.rs:192–200` 检查当前区域执行状态后进入分片。
- `region_merge.rs:1190–1266` 先建立区域入口帧和访问记录。常规区域在 `region_merge.rs:1491–1526` 分配逻辑臂、建立带守卫的保存点并激活该臂。循环组织在 `region_merge.rs:2139–2152` 做同样的分配和激活。`region_engine.rs:26–40` 在构造可执行臂时写入 `region_arm`。普通调用和汇合恢复分别在 `frame.rs:771–778`、`region_engine.rs:626–635` 同时传递区域状态和臂归属。
- 定长汇合续接在 `region_merge/consumer_continuation/width_closed.rs:355–366` 继承并要求到达项已有逻辑臂，激活后才推进。消费者续接的临时聚合帧带着待交付片段进入组织器（`region_merge/consumer_continuation.rs:98–114`）。执行循环在解释指令前先挂起该帧（`executor.rs:2460–2462`），组织器再按每个片段的逻辑臂继续（`region_merge.rs:1295–1317`）。根交付仅在外层区域状态为空时清除逻辑臂（`region_merge/delivery.rs:66–89`）。
- 两份 2 小时历史场景的十项 A 配置均为 `true`，文件哈希与历史缓存清单一致。LOAD 和 STORE 分别在 7,207.56 秒和 7,216.11 秒主动到限，日志均未出现该 panic。此次修订复用了 `prepare_region_base`、`branch_arm` 和求解器逻辑臂作用域，原不变量检查保持生效。[LOAD 长跑][ab-prep-long-load] · [STORE 长跑][ab-prep-long-store]

### MRET 守卫类与样例

基点 `e80727c4` 和 A+B 使用同一冻结 IR、ISA 配置及 Z3。两份路径缓存都完整，各有两条路径。按返回值配对，从检查点重建路径断言和带父臂条件的规范守卫，用 Z3 分别核对路径断言的异或、五个对应规范守卫的异或，均为 UNSAT。穷举五位守卫的 32 种向量后，两边得到相同集合。[守卫类汇总][ab-prep-guards] · [Z3 判定记录][ab-prep-z3]

| 返回值 | 基点路径签名 | A+B 路径签名 | 两边的可行规范守卫类 | Make 样例 `vl` |
| --- | ---: | ---: | --- | --- |
| `Illegal_Instruction` | 10451216379200822465 | 16294208416658607535 | 空向量 | 15 → 0 |
| `Retire_Success` | 16294208416658607535 | 10451216379200822465 | `00111`、`10110`、`11000` | 15 → 15 |

普通 Make 输出有每条样例的 102 项展示前态与后态。原生 JSONL 导出会另取求解模型，因此使用同版本、同签名的原生样例作为带类型的框架，将 Make 的这 102 项前后态逐字段写入检查输入，其余带类型字段沿用导出值。四份这样转换的 Make 样例与四份原生样例一起交给两个版本的 `--check-samples`，两边均为 8/8 样例唯一接纳、0 不一致，而且 judge 对每份样例都确认守卫与后态唯一。基点的非法指令 `vl=15` 和候选的 `vl=0` 均可被对侧同一守卫类接纳。路径签名随拆分方向或发布组次序推进（`executor.rs:2861–2883`、`region_merge/delivery.rs:85–96`），这里签名互换未改变守卫划分。所见样例值差异是对同一可行域选择了不同的求解模型。[检查输入索引][ab-prep-samples] · [基点接纳报告][ab-prep-judge-base] · [候选接纳报告][ab-prep-judge-ab]

`cargo fmt --check`、`git diff --check` 均通过。`isla` 套件 372 项通过、0 失败。独立工作树执行 `make -j1 solve-MRET THREADS=64 TASTIC=default SOLVE_TIMEOUT=60s OUTER_TIMEOUT=75s` 退出 0，状态 `finished`，未完成路径为 0，产出两条样例。最终冒烟的样例及摘要与双向检查时的候选 Make 输出逐字段一致。[isla 全量日志][ab-prep-isla] · [Make 日志][ab-prep-make] · [最终 MRET 输出][ab-prep-mret]

[ab-prep-red]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/lib-red.log
[ab-prep-green]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/lib-green.log
[ab-prep-depth]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/depth-modes.log
[ab-prep-retry]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/finite-target.log
[ab-prep-long-load]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-load/exit.json
[ab-prep-long-store]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/exit.json
[ab-prep-guards]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/mret-guards-comparison.json
[ab-prep-z3]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/mret-guards-z3.log
[ab-prep-samples]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/mret-check-input-index.json
[ab-prep-judge-base]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/mret-check-baseline/report.json
[ab-prep-judge-ab]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/mret-check-candidate/report.json
[ab-prep-isla]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/isla.log
[ab-prep-make]: ../../../../../.worktree/isla-defaults-a-20261128/artifacts/defaults-ab/regression/mret-make-final.log
[ab-prep-mret]: ../../../../../.worktree/isla-defaults-a-20261128/output/rv64_zMRET.json
