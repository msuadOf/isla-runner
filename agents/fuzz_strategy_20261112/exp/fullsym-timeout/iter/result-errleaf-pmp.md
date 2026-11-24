# 必死 PMP／PTE 错误叶与重放开销

候选在冻结场景中把 Sv39 首个 `translateAddrWithPBMT@13` 根的提交时间从 **21.61 秒降到 0.21 秒**。该根的 NA4／PTE 错误叶认证分别从 192／3 次降到 0／0。明确允许 `pmpcfg=0x10` 的 Rust 夹具仍得到可达、已认证的断言失败叶。 [Sv39 基线][base-sv39] · [Sv39 候选][cand-sv39] · [可达叶回归][lib]

## 源码与旧数据核实

- `ArmErrorReplay` 原来准备了断言向量，创建认证求解器时漏设 `replaying_arm_entry`。该标志原已控制断言化简与 `ConstBinding` 的原始 AST 读取。红测重放同一小前缀得到 5 次化简，候选为 0 次。单测逐项以 Z3 证明重放前后公式等价，继续覆盖了重新绑定、枚举、位向量标记与检查点复用。原并行实现每个线程创建本地 Context，每段内已经复用相邻叶的 SMT 前缀。冻结场景使用串行错误叶认证，不能从本轮计时推算跨 Context 重译的成本。 [实现与测试][replay] · [并行认证][parallel] · [红测][red]
- 冻结 TOML 中的 64 项约束保留了 `G < 1` 析取。前态注入把该场景的 `G=10` 换成具体常量。模型从每个 PMP 配置项取 `[4:3]`，以 `0b10` 进入 NA4，再在 `pmp_control.sail:77` 要求 `G < 1`。本轮 Sv39 实测 192 个 NA4 叶，每首轮全模式翻译实测 320 个。历史 448／3,584 是每轮七次扫描及八轮的计数估算，本轮预算内未达八轮。 [冻结前态][scenario] · [模型断言][pmp] · [历史分析][carbon]
- 冻结模型先从正常页表路径排除 `W=1, R=0`，权限检查又断言 `W ⇒ R`。历史 Sv39 最慢的 PTE 叶原生查询为 7.23／9.21 秒，当前 `e900dacf` 的 Sv39 基线为 10.53 秒。历史 SB 约 50 秒提交在本轮再次出现，STORE 同批四个首轮翻译根提交 51.97–60.75 秒。NA4 单次原生查询在本轮 Sv39 平均约 0.24 毫秒，相邻完成查询间隔中位数约 23 毫秒，全模式 LOAD／STORE 则约 42／43 毫秒。间隔包括重放、公式构造等提交期开销。历史 19.76 GiB 来自较早版本逐叶事件向量的存活堆，本轮同快照函数口径另见下表。 [页表有效性][pte-valid] · [权限断言][pte-assert] · [基线汇总][base-summary] · [历史堆采样][old-heap]

## 实现

- 错误叶认证重放启用既有原始 AST 模式，交给同一认证入口检查完整的冻结失败公式。 [重放][replay]
- `PrefixIndex` 登记已经发布的窄位切片排除值。对带析取的前态，只在另一侧可直接归约为假时登记。分支遇到同一切片的等值比较即可判死。缓冲的带守卫断言在发布后按实际公式处理，索引随发布前缀撤回，重新绑定沿用原有限域的停用条件。 [有限域索引][prefix] · [有限域分支][fd]
- 入队前用完整失败守卫和当前活动守卫做有界布尔传播。只有推出矛盾才跳过快照，其他错误叶走原认证。传播只读取布尔结构和定义。回归覆盖短路 ITE、同一位的相反比较、作用域结束后恢复可达。 [入队][engine] · [布尔传播][guard] · [回归][branch-tests]

## 性能

Isla 基线为 `e900dacf`，候选为同一提交加指定工作树的未提交差异。使用冻结 RV64D IR、Sail 0.20.1 `446fb477`、模型 `2edce019`、官方 Z3 5.4.0 `d6c9b4fbb`。两组均为本机 T64、不绑核。Sv39 指令为 `ld x7, 0(x6)`，程序／外限 90／110 秒。全符号 LOAD／STORE 两项同批启动，程序／外限分别为 600／620 和 400／420 秒。程序参数 `--timeout` 是逐路径活跃限时。全模式两组都以 jemalloc 平均每 1 MiB 采样，15 秒取一次存活堆。共享盘和 CPU 负载会影响墙钟。 [命令][runner] · [IR 与配置来源][inputs] · [聚合脚本][summarizer]

提交时间按同一任务的首个 `translateAddrWithPBMT@13` 根，从 `commit_start` 到 `commit_end`。LOAD 七个根和 STORE 四个根均能逐任务配对。错误叶计数汇总整个观测窗内相应源码点完成的认证查询。堆列是采样中可归属到 `arm_error_snapshot` 调用栈的存活分配峰值估计。

| T64 对照 | 配对根 | 提交中位数，秒 | NA4／PTE 认证叶 | 快照堆峰，GiB | 进程 RSS 峰，GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sv39 90 秒 | 1 | 21.61 → 0.21（102 倍） | 192／3 → 0／0 | 未采样 | 0.747 → 0.579 |
| LOAD 600 秒 | 7 | 54.06 → 0.87（62 倍） | 2,688／49 → 0／0 | 0.91811 → 0.04984 | 8.111 → 6.099 |
| STORE 400 秒 | 4 | 56.02 → 0.87（64 倍） | 1,472／28 → 0／0 | 0.47648 → 0.00098 | 4.291 → 3.850 |

每个基线全模式首轮翻译根认证 320 个 NA4 叶、7 个 PTE 叶，候选对应 11 个根均为 0。LOAD 另有四个无源码位置的错误叶认证查询，两组数量相同，原生查询合计 3.55 → 6.39 秒。采样归属的错误叶快照堆峰下降约 94.6%／99.8%，整进程 RSS 峰下降约 24.8%／10.3%。短窗各五个成功根。全模式 LOAD 整窗成功根 47 → 45，STORE 30 → 29。两组全模式均未完成 DAG。整场 CPU 时间在 LOAD 为 4,477 → 2,459 秒，在 STORE 为 1,762 → 1,149 秒。共享盘等待和执行进度差异都会影响整场 CPU 数字。 [全量逐根与堆摘要][summary] · [LOAD 基线][base-load] · [LOAD 候选][cand-load] · [STORE 基线][base-store] · [STORE 候选][cand-store]

Sv39 两场及长测两场基线由外层限时退出 124。候选长测在 620／420 秒外限后继续等待 5 秒并收到 KILL，退出 137。候选 Sv39 的复制等待外壳在运行已开始时被取消，退出码由独立的 `time.txt` 确认。候选长测期间共享盘出现内核 I/O 等待，故局部提交的成对结果和整窗根数分别报告。六场进程均已回收。 [候选短窗退出][sv39-time] · [候选 LOAD 退出计时][load-time] · [候选 STORE 退出计时][store-time]

## 验证

| 验证 | 结果 |
| --- | --- |
| 三处定向红绿 | 旧版重放多 5 次化简，粒度为 10 时窄切片判定为未知，外层短路守卫未剪枝。候选三项通过。粒度为 0 时 NA4 可满足，带符号守卫的排除在守卫外无效。 [红测][red] · [守卫红测][red-guards] · [绿测][lib] |
| 可达错误叶 | 区域夹具排除 TOR 并保留 NA4，断言退出交付一条已认证失败叶。在冻结失败点对 `pmpcfg=0x10` 检查得到 SAT。 [路径夹具][live-fixture] · [日志][lib] |
| 真实模型正例 | 仅把首项前态约束换成 `pmpcfg_n[0].bits=0x10`。60／80 秒首跑只到 `split_misaligned`。120／140 秒复跑进入 `pmpCheck`，翻译根在臂执行阶段因逐路径超时被拒，到外限仍未交付可认证叶。正例的签收范围为上行 Rust 夹具。 [初态][live-config] · [复跑][live-rerun] |
| isla-lib release | 1,427 通过，26 忽略，跳过已知 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 一项。 [日志][lib] |
| isla release | 303 通过。旧错误叶缓存通过 schema 6／7、JSON／bincode 读回和逐输入 judge 核对。共享盘 I/O 等待使整组运行耗时约 27 分钟。 [日志][isla] |
| 区域臂 | 29 通过，1 忽略。 [日志][arms] |
| Sail I1–I6 | B64、T2 的 off／recursive／flat 共 18 项通过，18 份路径 JSON 与基线逐字节一致。 [基线][sail-base] · [候选][sail-cand] |
| 路径合并夹具 | `python3 -m unittest discover -s test/path-merge` 通过 5 项。 [日志][python] |
| MRET | 冻结 RV64D，`make -o build-isarch solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` 退出 0，生成 2 条用例。 [求解日志][mret] |
| 格式与构建 | `cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。两版 `cargo build --offline --locked --release --features smt-thread-interrupt --bin isarch --bin isla-property -j 12` 成功。 [验收命令][verify] |

交付形式为 `perf/errleaf-pmp-20261125` 的未提交工作树差异，基于 `e900dacf`。所有本次验证进程均已退出。配置继续沿用原入口，缓存格式、错误叶发布顺序及认证接口沿用现有实现。实际长窗未生成完整缓存，整条 LOAD／STORE 的样本验证未取得证据。

[summary]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/probe-summary.log
[base-load]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/baseline-LOAD/summary.json
[cand-load]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-LOAD/summary.json
[base-store]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/baseline-STORE/summary.json
[cand-store]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-STORE/summary.json
[sv39-time]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-sv39/time.txt
[load-time]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-LOAD/time.txt
[store-time]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-STORE/time.txt
[live-fixture]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/executor/tests/region_merge_tests.rs#L6402
[live-config]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/live-pmp/scenario.toml#L146
[live-rerun]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/live-pmp-retry/raw.log#L8659

[replay]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/smt/arm_error_replay.rs
[parallel]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/executor/region_merge/parallel_errors.rs
[prefix]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/smt/finite_domain/prefix_index.rs
[fd]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/smt/finite_domain.rs
[guard]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/smt/finite_domain/guard_conflict.rs
[engine]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/executor/region_engine.rs
[branch-tests]: ../../../../../.worktree/isla-errleaf-pmp-20261125/isla-lib/src/smt/finite_domain/branch_tests.rs
[pmp]: ../../../../../sail-riscv/model/pmp/pmp_control.sail#L77
[pte-valid]: ../../../../../sail-riscv/model/sys/vmem_pte.sail#L84
[pte-assert]: ../../../../../sail-riscv/model/sys/vmem_pte.sail#L143
[scenario]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/scenario-B-retry.toml#L146
[carbon]: ../agy/carbon-ideas-2.md
[old-heap]: result-store-rss.md
[base-summary]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/baseline-summary.log
[base-sv39]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/baseline-sv39/summary.json
[cand-sv39]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/candidate-sv39/summary.json
[runner]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/run-probe.sh
[summarizer]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/summarize.py
[inputs]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/inputs.sha256
[red]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/red.log
[red-guards]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/red-guards.log
[lib]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/isla-lib-release.log
[isla]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/isla-release.log
[arms]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/region-arms.log
[sail-base]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/sail-baseline/scenarios.md
[sail-cand]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/sail-candidate/scenarios.md
[python]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/path-merge-fixtures.log
[mret]: ../../../../../.worktree/isla-errleaf-pmp-20261125/output/log/MRET.log
[verify]: ../../../../../.worktree/isla-errleaf-pmp-20261125/artifacts/validate.sh
