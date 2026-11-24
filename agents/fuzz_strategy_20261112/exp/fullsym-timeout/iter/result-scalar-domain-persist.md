# 标量候选上界跨内层合并复用

**两轮夹具中，第二轮求域的联合枚举从 1 次降为 0 次，两组的候选值排序后逐项一致。** 首轮 RAM 臂的四值义务随守卫提交，兄弟臂仍可取 16 字节。候选保留在独立分支，缺省开启。合并后的基线为 Isla `32028a56`，候选合并提交为 `6c4bec2e`。 [红测][red] · [合并后定向回归][merge-fixture-on]

## 核实

- 源码中 `defer_scalar_range` 先冻结原前缀下的反例，再在当前臂暂时加入范围和成员约束。首轮内层提交把断言改写为 `¬g₁ ∨ c`，保存点上的 `OperandBound` 随保存点移除。析取两侧只有 `c` 能提供有限集合，所以普通上界查询不能从该断言推出四值上界。夹具在第一轮同一前缀独立验证义务为 UNSAT，随后实际提交并在独立首轮和次轮守卫下再次消费同一符号。 [范围义务][scalar] · [提交包装][guard] · [夹具][fixture]
- 历史 `33d18fcc` 的五个长根各对同一根内读长符号两次输出 65 个候选、36 个越界、拟保留 4 个。阶段 1 的完整读长前缀回放各自排除了这四值之外的取值。本轮从首份回放另外抽取了读长定义和输入宽度类型域，去掉 RAM、翻译、PMP 等其余断言。读长定义单独允许四值之外的解，加入输入宽度类型域后可满足性检查为 UNSAT。模型早期前缀因此已有一条可独立验证的四值上界依据。带上拆分乘积断言时前缀本身仍可满足。 [阶段 1 回放](result-stage1.md#五个真实读请求的越界证明) · [本轮回放脚本][replay] · [五条查询结果][replay-log]
- Carbon 给出的约 2,800 秒对应 `checked_mem_read@13` 臂内推演最后一段。根日志从位置更新到最终拒绝历时这么久，CPU 采样在实际第二轮读长前就结束了。夹具确认重复枚举的机制，历史记录无法确定这 2,800 秒中有多少由 `combined_values` 消耗。原生 Z3 可满足性查询的历史分账为零。 [长根分账](result-vmem-read-roots-analysis.md) · [CPU 采样窗](result-load-read-length-profile.md)
- 冻结 RV64D IR 的 `zis_aligned_vaddr` 使用 `zrem_positive_round_zzero` 和整数零比较，`zsplit_misaligned` 把它与 `zallowed_misaligned` 汇合。运行时 `smt_ctz` 递归比较低半块是否为零，并在末端比较单比特。简报中的低位提取谓词配逐比特链与这一形状不符，本轮省去位掩码剪枝。 [冻结 IR 对齐函数][alignment] · [拆分][split] · [ctz 原语][ctz]

## 实现

初次多值求域走原入口。额外上界只读取目标定义之前的普通断言，并要求定义早于当前内层保存点。选择图在这一步忽略活动守卫和从汇合臂导入的窄化，因此循环前已经成立的约束可复用，首轮 RAM 臂的范围义务仍由原有出口认证处理。上界筛选直接复用增量重写的 `excludes_branch_candidate`，沿用它的普通断言水位、独立活动守卫缓存和稀疏代入。普通排除的 `ExcludedAt` 记录首条排除断言的位置，回退越过该位置即恢复候选。回退或守卫包装越过证明前缀时丢弃该上界，重绑时清空。缓存满或额外遍历预算用尽时继续使用原求域入口。 [标量入口][scalar] · [前缀索引][prefix] · [值图][graph]

读取字节数的原语和需要范围的消费重试共用这一上界入口。普通求值及已有精确域仍走原入口。可在 TOML 的 `[execution_limits.path_merge]` 中设 `scalar_domain_persist = false`，或传 `--scalar-domain-persist=false`。 [内存读取原语][primop] · [开关][cli]

## 合并增量重写

按追加指令，在独立分支 `perf/scalar-persist-20261124` 将原候选提交为 WIP `f9ef63d4`，再执行 `git merge isarch`。合并提交 `6c4bec2e` 的第二父提交为 `32028a56`。唯一的文本冲突是 `prefix_index.rs` 的 `excludes_branch_candidate`。保留主线的普通与活动守卫双层缓存、稀疏代入、AST 持有和回退逻辑，标量候选只新增按定义与证明前缀存放的超集。标量查用直接调用共同排除入口，合并后共用主线的 `ExcludedAt`，因此去掉原候选自身维护的重复排除进度。`arithmetic.rs` 的选择图入口和 `config/path_merge.rs` 合并了双方增量。`smt.rs` 和 `rewrites.rs` 沿用 `32028a56` 的实现。主仓分支头、状态总表与远端均保持独立。 [合并后前缀索引][prefix] · [两轮关][merge-fixture-off] · [两轮开][merge-fixture-on] · [区域臂复验][merge-arms]

## 验证

在 `6c4bec2e` 上复验通过。两轮夹具关／开仍分别得到第二轮 1／0 次联合枚举。isla-lib release 1417 通过、25 忽略、按简报跳过已知旧失败 1 项。isla release 303 通过。区域臂 29 通过、1 忽略。Sail I1–I6 两组各 18 项通过，MRET 生成 2 条用例。合并前后沿用下表命令和测试设置。 [isla-lib][merge-lib] · [isla][merge-isla] · [区域臂][merge-arms] · [Sail 关][merge-sail-off] · [Sail 开][merge-sail-on] · [MRET][merge-mret]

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

以 `32028a56` 为基线。使用同一个基于候选合并提交 `6c4bec2e` 的 release 观测二进制，只有标量持久化开关取值不同。观测版在冻结 IR 的 `sail_mem_read@78` 读长求域入口与出口记时和计数，观测代码只在实验构建目录。复用冻结 RV64D 与 `scenario-B-retry.toml`，本机 `public-Super-Server`、`taskset -c 32-63`、`-T 32`。这组是独立 NUMA 节点的 32 个物理核，启动时另一场已有 LOAD 占用 0–31。每场程序墙钟限时 2400 秒，外限 2460 秒，保留原命令单路径活跃限时 3600 秒。先关闭后开启，逐场收尾后再启动下一场。 [包装器][runner] · [基线参数][baseline-argv]

关闭组的五个长根在 2034.12–2090.14 秒进入第二轮的读长求域，到限仍在其中。按收到入口到 2400 秒计算，每根至少停留 309–365 秒。首轮在同站点每根联合枚举 1 次，完成的调用耗时合计为 78.36–96.73 秒／根。 [最新关闭摘要][latest-baseline] · [最新关闭退出][latest-baseline-exit]

<!-- 最新 LOAD 结果 -->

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
