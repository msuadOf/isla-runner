# 标量候选上界跨内层合并复用

**暂不建议合入。** 两轮夹具逐项一致，Sv39 短测的五个长根均把第二轮联合枚举从 1 次降到 0 次，求域耗时中位数从 11.98 秒降至 5.28 秒。整配置 LOAD 两组各五个长根的第二轮求域均到限未返回，短测全程 CPU 又增加 4.1%。现有证据不足以确认目标场景提速。候选的合并基线是 Isla `32028a56`。 [原生夹具][native-fixture] · [Sv39 对照][short-compare] · [整配置关闭][latest-baseline] · [整配置开启][latest-candidate]

## 核实

- 源码中 `defer_scalar_range` 先冻结原前缀下的反例，再在当前臂暂时加入范围和成员约束。首轮内层提交把断言改写为 `¬g₁ ∨ c`，保存点上的 `OperandBound` 随保存点移除。析取两侧只有 `c` 能提供有限集合，所以普通上界查询不能从该断言推出四值上界。夹具在第一轮同一前缀独立验证义务为 UNSAT，随后实际提交并在独立首轮和次轮守卫下再次消费同一符号。 [范围义务][scalar] · [提交包装][guard] · [夹具][fixture]
- 历史 `33d18fcc` 的五个长根各对同一根内读长符号两次输出 65 个候选、36 个越界、拟保留 4 个。阶段 1 的完整读长前缀回放各自排除了这四值之外的取值。本轮从首份回放另外抽取了读长定义和输入宽度类型域，去掉 RAM、翻译、PMP 等其余断言。读长定义单独允许四值之外的解，加入输入宽度类型域后可满足性检查为 UNSAT。模型早期前缀因此已有一条可独立验证的四值上界依据。带上拆分乘积断言时前缀本身仍可满足。 [阶段 1 回放](result-stage1.md#五个真实读请求的越界证明) · [本轮回放脚本][replay] · [五条查询结果][replay-log]
- Carbon 给出的约 2,800 秒对应 `checked_mem_read@13` 臂内推演最后一段。根日志从位置更新到最终拒绝历时这么久，CPU 采样在实际第二轮读长前就结束了。夹具确认重复枚举的机制，历史记录无法确定这 2,800 秒中有多少由 `combined_values` 消耗。原生 Z3 可满足性查询的历史分账为零。 [长根分账](result-vmem-read-roots-analysis.md) · [CPU 采样窗](result-load-read-length-profile.md)
- 冻结 RV64D IR 的 `zis_aligned_vaddr` 使用 `zrem_positive_round_zzero` 和整数零比较，`zsplit_misaligned` 把它与 `zallowed_misaligned` 汇合。运行时 `smt_ctz` 递归比较低半块是否为零，并在末端比较单比特。简报中的低位提取谓词配逐比特链与这一形状不符，本轮省去位掩码剪枝。 [冻结 IR 对齐函数][alignment] · [拆分][split] · [ctz 原语][ctz]

## 实现

初次多值求域走原入口。额外上界只读取目标定义之前的普通断言，并要求定义早于当前内层保存点。选择图在这一步忽略活动守卫和从汇合臂导入的窄化，因此循环前已经成立的约束可复用，首轮 RAM 臂的范围义务仍由原有出口认证处理。上界筛选直接复用增量重写的 `excludes_branch_candidate`，沿用它的普通断言水位、独立活动守卫缓存和稀疏代入。普通排除的 `ExcludedAt` 记录首条排除断言的位置，回退越过该位置即恢复候选。回退或守卫包装越过证明前缀时丢弃该上界，重绑时清空。缓存满或额外遍历预算用尽时继续使用原求域入口。 [标量入口][scalar] · [前缀索引][prefix] · [值图][graph]

读取字节数的原语和需要范围的消费重试共用这一上界入口。普通求值及已有精确域沿用原入口。交付版本把优化作为内部行为，移除了实验 TOML 字段和 CLI 参数；两种旧写法都会被配置解析拒绝。夹具通过调用内部参照入口保留原实现对照。 [内存读取原语][primop] · [旧写法拒绝测试][native-reject]

## 合并增量重写

按追加指令，在独立分支 `perf/scalar-persist-20261124` 将原候选提交为 WIP `f9ef63d4`，再执行 `git merge isarch`。合并提交 `6c4bec2e` 的第二父提交为 `32028a56`。唯一的文本冲突是 `prefix_index.rs` 的 `excludes_branch_candidate`。保留主线的普通与活动守卫双层缓存、稀疏代入、AST 持有和回退逻辑，标量候选只新增按定义与证明前缀存放的超集。标量查用直接调用共同排除入口，合并后共用主线的 `ExcludedAt`，因此去掉原候选自身维护的重复排除进度。`arithmetic.rs` 的选择图入口和 `config/path_merge.rs` 合并了双方增量。`smt.rs` 和 `rewrites.rs` 沿用 `32028a56` 的实现。移除开关的后续改动留在同一工作树，交由用户决定是否合入。 [合并后前缀索引][prefix] · [两轮关][merge-fixture-off] · [两轮开][merge-fixture-on] · [区域臂复验][merge-arms]

## 验证

在 `6c4bec2e` 上完成全量复验。移除公开开关后，两轮内部参照、区域臂组和旧写法拒绝测试再次通过。两轮夹具关／开仍分别得到第二轮 1／0 次联合枚举。isla-lib release 1417 通过、25 忽略、按简报跳过已知旧失败 1 项。isla release 303 通过。区域臂 29 通过、1 忽略。Sail I1–I6 两组各 18 项通过，MRET 生成 2 条用例。合并前后沿用下表命令和测试设置。 [isla-lib][merge-lib] · [isla][merge-isla] · [区域臂][merge-arms] · [Sail 关][merge-sail-off] · [Sail 开][merge-sail-on] · [MRET][merge-mret] · [原生夹具][native-fixture] · [原生区域臂][native-arms] · [旧写法拒绝测试][native-reject]

两轮夹具在首轮共 1 次联合枚举，开启和关闭时均如此。原先第二轮再枚举 1 次，候选开启后为 0。两个消费点共 0 次原生 Z3 可满足性查询，义务认证和逐值语义核对单独执行。回退和守卫包装都能恢复暂时排除的 16 字节，兄弟臂五个值均有 SAT 见证。 [红测][red] · [定向回归][green]

| 项目 | 命令或设置 | 结果 |
| --- | --- | --- |
| isla-lib release | `cargo test --offline --locked -j 8 -p isla-lib --release --lib -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | 1405 通过，25 忽略，跳过已知旧失败 1 项。开关关／开的单项日志确认次轮为 1／0 次。 [整库][lib] · [关闭][fixture-off] · [开启][fixture-on] |
| isla release | `cargo test --offline --locked -j 8 -p isla --release --lib -- --test-threads=8` | 首跑发现工作树缺本地 IR，另修正本轮开关测试对参数和 TOML 小节的预期。接入冻结 IR 后整组 302 通过、1 项旧进程取消测试触及 5 秒断言。该项单独复跑通过，303 项均取得通过记录。 [首跑][isla-first] · [第二次][isla] · [单项][isla-timing] |
| Sail I1–I6 | Sail 0.20.1，B64，T2。每组运行 off、recursive、flat，TOML 分别设 `scalar_domain_persist=false` 和 `true`。 | 两组各 18 项通过，路径数逐项相同。关闭组首跑 I2 recursive 超过 30 秒外限，随后整组复跑通过。 [首跑][sail-first] · [关闭复跑][sail-off] · [开启][sail-on] |
| 区域臂 | `cargo test --offline --locked -j 8 -p isla-lib --release --lib region_arm_runtime_tests -- --test-threads=1` | 29 通过，1 忽略。 [日志][arms] |
| 格式与构建 | `cargo fmt`、`cargo fmt --check`、`git diff --check`。`cargo build --offline --locked --release --features smt-thread-interrupt --bin isarch --bin isla-property -j 12`。 | 通过。 [构建][build] |
| MRET | 冻结 RV64D，`riscv64_difftest.toml`，`make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s`，独立输出目录，用已构建的 release。 | 退出 0，生成 2 条用例。 [Make][mret-make] · [求解][mret] |

## LOAD 对照

以 `32028a56` 为基线。使用同一个基于候选合并提交 `6c4bec2e` 的 release 观测二进制，只有当时保存在观测版里的标量持久化开关取值不同。交付源已删除该开关，原生逻辑等价于开启组。观测版在冻结 IR 的 `sail_mem_read@78` 读长求域入口与出口记时和计数，观测代码只在实验构建目录。复用冻结 RV64D 与 `scenario-B-retry.toml`，本机 `public-Super-Server`、`taskset -c 32-63`、`-T 32`。这组是独立 NUMA 节点的 32 个物理核，启动时另一场已有 LOAD 占用 0–31。每场程序墙钟限时 2400 秒，外限 2460 秒，保留原命令单路径活跃限时 3600 秒，Z3 为官方 `d6c9b4fbb`。先关闭后开启，逐场收尾后再启动下一场。 [包装器][runner] · [基线参数][latest-argv] · [探针源码][load-probe]

关闭组的五个长根在 2034.12–2090.14 秒进入第二轮的读长求域，到限仍在其中。按收到入口到 2400 秒计算，每根至少停留 309–365 秒。首轮在同站点每根联合枚举 1 次，完成的调用耗时合计为 78.36–96.73 秒／根。 [最新关闭摘要][latest-baseline] · [最新关闭退出][latest-baseline-exit]

开启组五个长根在 1959.11–2395.75 秒进入第二轮的读长求域，均到限未返回。最早一根 task 278 已停留至少 440 秒。关闭组同一 task 到限至少等了 365 秒，两场都只得到耗时下界。计数只在调用返回时写出，因此这十次第二轮求域的联合枚举次数未知。最后一次在途快照仍显示入口前的 `MemoryOpResult_add_meta<b>@1`，实际已进入读长求域由独立探针记录确认。尝试补取短调用栈时，主机 `perf_event_paranoid=4` 拒绝采样。现有数据尚不能区分缓存入口未命中、取缓存后筛选过慢，或求域入口中的其他工作。 [开启摘要][latest-candidate] · [采样拒绝][perf-reject]

| 整配置 LOAD | 程序及收尾墙钟（秒） | 累计 CPU（秒） | 采样峰值 RSS（GiB） | 结束根 |
| --- | ---: | ---: | ---: | --- |
| 关闭 | 2402.66 | 12440.74 | 14.62 | 49（47 成功、2 部分提交） |
| 开启 | 2403.02 | 10707.70 | 14.65 | 49（47 成功、2 部分提交） |

CPU 记录下降约 13.9%，峰值 RSS 增加约 0.02 GiB。共享主机的两场负载不同，各根首轮进度分布也有差异。两场目标根完成数相同，均未生成完整 DAG，不能把全程 CPU 变化当作第二轮读长加速。关闭组启动／结束的 1、5、15 分钟 load average 为 `29.61/23.31/24.23 → 29.98/43.59/54.60`，开启组为 `29.98/43.59/54.60 → 48.52/72.38/71.11`。两场均由包装器在墙钟限时发出 TERM，退出记录为 -15，对应进程都已回收。 [关闭资源][latest-baseline-mon] · [开启资源][latest-candidate-mon] · [关闭退出][latest-baseline-exit] · [开启退出][latest-candidate-exit]

首轮进入和回边使用执行器探针时钟，读长检查及出口收到时刻使用包装器时钟。无回边的两条短根用根退出记录。时间单位为秒，执行器探针从执行器的计时起点算，包装器从子进程启动前算。求域耗时来自读长探针，次轮未返回时表内是截止 2400 秒的保守下界。

| 组别 | task / attempt | 首轮进入 | 首轮结束／第二轮进入 | 第二轮结束 | RAM 读长检查收到时间 | 读长求域耗时（枚举数） | 结束结果／末次位置 |
| --- | --- | ---: | ---: | ---: | --- | --- | --- |
| 关闭 | 274 / 67480 | 599.67 | 853.98 | — | 739.21 | 轮 1 78.359s（1 次），轮 2 ≥365s，调用未返回，收到入口 2034.12s | `MemoryOpResult_add_meta<b>@1` |
| 关闭 | 275 / 70572 | 854.04 | 1135.99 | — | 1031.51 | 轮 1 82.187s（1 次），轮 2 ≥309s，调用未返回，收到入口 2090.14s | `MemoryOpResult_add_meta<b>@1` |
| 关闭 | 276 / 53537 | 367.68 | — | — | — | 轮 1 0.046s（0 次） | success（结束收到于 457.60s，根耗时 88.39s） |
| 关闭 | 277 / 69022 | 739.38 | 1029.77 | — | 933.36 | 轮 1 78.830s（1 次），轮 2 ≥329s，调用未返回，收到入口 2070.13s | `MemoryOpResult_add_meta<b>@1` |
| 关闭 | 278 / 62847 | 554.80 | 854.73 | — | 739.21 | 轮 1 96.734s（1 次），轮 2 ≥365s，调用未返回，收到入口 2034.12s | `MemoryOpResult_add_meta<b>@1` |
| 关闭 | 279 / 55081 | 444.53 | — | — | — | 轮 1 0.059s（0 次） | success（结束收到于 528.67s，根耗时 83.23s） |
| 关闭 | 280 / 62977 | 557.99 | 853.12 | — | 739.21 | 轮 1 91.878s（1 次），轮 2 ≥352s，调用未返回，收到入口 2047.13s | `MemoryOpResult_add_meta<b>@1` |
| 开启 | 274 / 74333 | 786.37 | 973.11 | — | 888.01 | 轮 1 75.361s（1 次），轮 2 ≥4s，调用未返回，收到入口 2395.75s | `MemoryOpResult_add_meta<b>@1` |
| 开启 | 275 / 69026 | 679.35 | 862.07 | — | 775.87 | 轮 1 74.325s（1 次），轮 2 ≥100s，调用未返回，收到入口 2299.72s | `MemoryOpResult_add_meta<b>@1` |
| 开启 | 276 / 54611 | 370.84 | — | — | — | 轮 1 0.043s（0 次） | success（结束收到于 459.67s，根耗时 87.21s） |
| 开启 | 277 / 67467 | 584.52 | 766.71 | — | 683.81 | 轮 1 75.384s（1 次），轮 2 ≥209s，调用未返回，收到入口 2190.12s | `MemoryOpResult_add_meta<b>@1` |
| 开启 | 278 / 64396 | 516.67 | 709.33 | — | 625.79 | 轮 1 81.596s（1 次），轮 2 ≥440s，调用未返回，收到入口 1959.11s | `MemoryOpResult_add_meta<b>@1` |
| 开启 | 279 / 53537 | 355.89 | — | — | — | 轮 1 0.040s（0 次） | success（结束收到于 442.64s，根耗时 85.83s） |
| 开启 | 280 / 65938 | 564.35 | 749.36 | — | 667.81 | 轮 1 75.376s（1 次），轮 2 ≥298s，调用未返回，收到入口 2101.02s | `MemoryOpResult_add_meta<b>@1` |


## 缩小场景短测

不重建 IR。由冻结配置派生两个前态，PMP 的条目总数和可用条目数都设为 0，并移除仅用于已删条目的 NA4 前态断言。固定 `mstatus.MPRV=0`，Bare 方案固定 Machine 和 `satp=0`，Sv39 方案固定 Supervisor 和 `satp.MODE=8`，Sv39 的 ASID 和 PPN 仍为符号。沿用原 LOAD clause、符号地址、指令访问宽度、平台 PMA、Sail 拆分逻辑与 RAM 消费者，未把读长钉为常量。Sv39 保留真实页表翻译，因此作为主对照。使用 `-T 64`、不设 CPU 亲和性，实测调度范围 0–127。整配置已先结束，使用 `-T 32` 及 32–63。 [派生脚本][short-config-script] · [Sv39 配置][short-config]

先用 45 秒程序限时、65 秒外限试探。Bare 关闭组五个根第二轮求域完成，每根一次联合枚举，耗时 0.67–0.91 秒。Bare 开启组在外限收尾前记录三次完成，枚举均为 0，耗时 0.45–0.47 秒。此次在高 I/O 等待时缺完整退出记录，后续核对该 PID 已消失，未将它列入资源对照。Sv39 的 45 秒关闭探针已有四个第二轮完成。60 秒／80 秒配对中，关闭组启动较慢，未到第二次求域，开启组五次均完成。因 60 秒组没有配对点，再放宽到 120 秒程序限时、140 秒外限。两场顺序运行，探针分别约每 0.25 秒接收日志。 [Bare 关][short-bare-off] · [Bare 开][short-bare-on] · [Sv39 45 秒][short-45] · [Sv39 60 秒][short-60]

120 秒正式短测按同一 LOAD task 对齐，同一读长符号在首个回边后的第一次求域记为第二轮。本表的入口是包装器收到日志的时间，耗时由 Rust 单次计时。同一轮的后续重试及第三轮保留在原始记录。 [逐根计数][short-compare] · [关闭摘要][short-off] · [开启摘要][short-on]

| task | 关闭入口（秒） | 开启入口（秒） | 关闭耗时（秒） | 开启耗时（秒） | 关闭枚举次数 | 开启枚举次数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 274 | 39.89 | 43.10 | 12.0656 | 5.7518 | 1 | 0 |
| 275 | 27.86 | 28.82 | 10.7976 | 5.0337 | 1 | 0 |
| 277 | 33.88 | 34.59 | 12.2857 | 5.3651 | 1 | 0 |
| 278 | 28.61 | 28.57 | 11.1151 | 5.0150 | 1 | 0 |
| 280 | 36.89 | 39.34 | 11.9841 | 5.2754 | 1 | 0 |

关闭组五个根第二轮耗时中位 11.98 秒，开启组为 5.28 秒，下降 56.0%。两组 5 个长根均走完第二轮回边，整轮结束时刻的中位数从 68.15 秒到 65.79 秒。第三轮仍未走完，完整退出根均为 35 个。

| Sv39 短测 | 程序及收尾墙钟（秒） | 累计 CPU（秒） | 采样峰值 RSS（GiB） | 已结束根 |
| --- | ---: | ---: | ---: | ---: |
| 关闭 | 120.94 | 577.26 | 3.02 | 35 |
| 开启 | 120.84 | 600.71 | 2.94 | 35 |

开启组的程序总 CPU 增加 4.1%，RSS 略降。单次求域收益未转化为 120 秒窗口内更多已结束根。两场均到限退出，所有本轮 LOAD 执行器均已回收。已取得五个配对点，未升 5 分钟档，也未补新的长测。 [关闭退出][short-off-exit] · [开启退出][short-on-exit]

建议暂缓合入这版。夹具和缩小场景证明缓存机制能正常工作，且保留兄弟臂和回退后的候选。整配置 LOAD 的目标读点没有看到返回，短测的全程 CPU 也没有下降。后续如要推进，优先在读长求域内部分别记录上界生成、命中及增量排除的时间，确认长前缀下慢在哪一步，再决定改缓存范围还是缩减筛选开销。

### 合并前的历史对照

`ee7db87e` 加原候选的关闭组已走满程序预算，2402.44 秒完成收尾。结束根 49 个，其中成功 47 个、部分提交 2 个。CPU 为 10492.18 秒，最高采样 RSS 为 9.80 GiB。两个目标根成功结束，五个长根进入第二轮后均停留在页表遍历，只记录一次目标读长范围检查。旧开启组在收到追加合并指令后于 1049.25 秒收尾，结束根 49 个，CPU 为 6895.02 秒，进程峰值 RSS 为 8.94 GiB。两个旧进程均已回收。旧开启组保留为部分窗口记录，两组性能结论以合并后的同版本对照为准。 [旧关闭摘要][baseline-summary] · [旧关闭退出][baseline-exit] · [旧开启退出][old-candidate-exit]

[red]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-red.log
[green]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-green.log
[fixture]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/tests.rs#L1318
[scalar]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/scalar.rs
[guard]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/transaction.rs#L813
[prefix]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs
[graph]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs
[ctz]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/primop.rs#L5136
[primop]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/primop.rs#L4840
[cli]: ../../../../../.worktree/isla-scalar-persist-20261124/src/isarch/region_options.rs
[replay]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/replay-split-prefix.py
[replay-log]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/split-prefix.log
[alignment]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir#L53552
[split]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir#L58249
[runner]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/run-load-pair.py
[baseline-argv]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-baseline/argv.json

[lib]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/isla-lib-release.log
[fixture-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-release-scope.log
[fixture-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-release-persist.log
[isla-first]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/isla-release.log
[isla]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/isla-release-retry.log
[isla-timing]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/isla-release-difftest-retry.log
[sail-first]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/sail-false.log
[sail-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/sail-false-retry/scenarios.md
[sail-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/sail-true/scenarios.md
[arms]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/region-arms-release.log
[build]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/build.log
[mret-make]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/mret-make.log
[mret]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/mret/output/log/MRET.log

[baseline-summary]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-baseline/summary.json
[baseline-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-baseline/exit.json
[baseline-monitor]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-baseline/monitor.jsonl

[merge-fixture-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/two-round-scope.log
[merge-fixture-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/two-round-persist.log
[merge-arms]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/region-arms.log
[merge-lib]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/isla-lib.log
[load-probe]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/install-load-observer.py
[old-candidate-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-candidate/exit.json

[merge-isla]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/isla.log
[merge-sail-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/sail-false/scenarios.md
[merge-sail-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/sail-true/scenarios.md
[merge-mret]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/mret/output/log/MRET.log

[latest-baseline]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-baseline/summary.json
[latest-baseline-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-baseline/exit.json

[native-fixture]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/native/two-round.log
[native-arms]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/native/region-arms.log
[native-reject]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/native/reject-obsolete.log
[latest-candidate]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-candidate/summary.json
[latest-candidate-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-candidate/exit.json
[latest-baseline-mon]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-baseline/monitor.jsonl
[latest-candidate-mon]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-candidate/monitor.jsonl
[perf-reject]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/load-candidate-late-perf.log
[short-config-script]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/make-short-config.py
[short-config]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/scenario-short-sv39.toml

[latest-argv]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-baseline/argv.json
[short-bare-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-bare-45-baseline/summary.json
[short-bare-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-bare-45-candidate/summary.json
[short-45]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-sv39-45-baseline/summary.json
[short-60]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/short-sv39-60.log
[short-compare]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/short-sv39-120-comparison.log
[short-off]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-sv39-120-baseline/summary.json
[short-on]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-sv39-120-candidate/summary.json
[short-off-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-sv39-120-baseline/exit.json
[short-on-exit]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/short-sv39-120-candidate/exit.json
