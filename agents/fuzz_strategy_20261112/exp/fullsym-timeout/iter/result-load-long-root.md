# 主线 LOAD 三个长根的耗时定位与优化

**一小时内，最终候选的三个 LOAD 长根全部越过 100 万 IR 步，基点只有两个。** 对两边都到达该位置的根，task 275 从约 57 分钟缩至 34 分钟（1.7 倍），task 278 从约 51 分钟缩至 27 分钟（1.9 倍）。task 274 在候选上约 35 分钟到达，基点到限为 685,778 步。各窗均保住相同的 33 个成功根。三个目标根到限都仍在途，尚无整根十倍加速或完整 LOAD DAG 的证据。候选在私有分支 `perf/load-long-root-20261126`，基点 `f0d13cf2`，最终提交 `35e64943`。[简报](brief-load-long-root.md) · [同窗逐根记录][hoursteps] · [成功根匹配][hourroots]

## 一小时结果

| 长根 | 基点到 100 万步，根内秒 | 最终候选到 100 万步，根内秒 | 基点最后步数 | 最终候选最后步数 |
| --- | ---: | ---: | ---: | ---: |
| 274 | 窗内未到 | 2106–2121 | 685,778 | 1,006,377 |
| 275 | 3431–3446 | 2021–2036 | 1,006,034 | 1,006,265 |
| 278 | 3037–3052 | 1596–1611 | 1,006,034 | 1,006,361 |

最初的主要耗时来自整数窄化和 RAM 读长。基点在半小时内，仅三根的窄化联合投影就估计有 118,950 次原生化简，累计 1,381 秒。候选先检查所有候选值是否都能用 i64 表示，必要时由区域出口检查原到达域中的溢出。读长则利用独立析取项的见证，省掉不能排除候选的断言投影。

一小时候选最后一次快照中，274、275、278 的根龄分别约为 3,502、3,342、3,232 秒，均登记在 `vmem_read_addr@257 / finish_arrivals`。程序第 2820 和 3180 秒各取一次三线程栈，6 份都在 `sym_bits::concrete_length`。峰值 RSS 基点 14.76 GiB、候选 13.44 GiB。旧两小时场在 4090 节点，表中的加速比仅用本轮同机数据。此次一小时窗已能在两个相同入口对齐 100 万步，并确认后续停顿的调用方，至此收尾。[末次快照][hourmarks] · [后段线程栈][hourstacks] · [历史两小时结果](result-long-2h-mainline-1126.md)

## 调用方与消耗

600 秒基线中，task 275 在第 72.33 秒进入 `vmem_read_addr@149`。一次 30 秒中段采样得到 767 条有效 CPU 栈，其中 752 条经过 `Z3_simplify`。同线程 GDB 栈把其中一次调用连到 `read_mem_byte_count → proven_symbolic_i128_in_scope → scalar_upper → excludes_branch_candidate → project_assertion → structural_bool → Z3_simplify`。期限检查已开启，此版本对应用节点的代入走 Isla 的可中断子图重建。旧版报告中的原生 `Z3_substitute` 热度需按版本解读。[CPU 样本][perf600] · [完整栈][gdb] · [旧采样](result-load-read-length-profile.md)

对同一线程，仅统计长根活动期间的原生调用。整数窄化经 `scalar_domain_within_i64 → combined_values → Rewrites::narrow` 发起的化简抽中 363 次，估计约 22,143 次、累计 201.05 秒。读长经 `project_assertion` 发起的化简抽中 276 次，估计约 16,836 次、累计 121.36 秒。每线程每 61 次化简、每 17 次原生代入取一次完整调用栈，单次用时测量原生入口至返回的墙钟。估算随调度和采样相位波动。不同线程累计耗时可以超过实验墙钟。[按调用方分账][cost600]

## 实现与范围

- `0de37342` 复用选择图检查候选上界。若所有赋值产生的数都能用 i64 表示，窄化立即得到范围证明。遇到越界候选、未知值或用完已有上界预计算预算，首版继续原完整推导。一个同时约束两个自由输入的加法测试，基点投影两条路径断言，候选跳过两条，回滚后恢复对溢出的检查。[红测][r1] · [绿测][g1]
- `50b10cac` 在构建候选排除索引时检查析取项。若有一项与被替换的表达式无关，而且有具体赋值使它为真，任何候选都不能单靠这条断言被排除。例子是 `¬(g ∧ x=1)`，取 `g=false` 就适用于所有 `x`。同一路径的其他断言和守卫仍独立检查。该见证只用于排除单个候选，整条路径仍按原流程认证。[红测][r2] · [库测试][lib]

- `35e64943` 将已有的区域出口范围检查接回主线窄化入口，复用 `96c9722a` 的办法及其反例测试。只在活动 SMT 延迟事务、允许延迟范围证明、符号有定义且快速证明未决时返回原始窄化条件。主线先在原到达域登记溢出反例，再将条件用于正常路径。无 SMT 模式继续原推导。测试令两个有界数相乘，允许 `i64::MAX × 4` 时出口反例为 Sat，加约束排除该值后为 Unsat。旧实现额外调用一次完整联合枚举，改后为零。首次候选只包含前两项。[回归红测][exitred] · [最终库测试][exitlib]

## 600 秒的同根对照

在 task 275 首次报告 365,000 步时，两次实际登记都是 **365,035 步**。基点从根入场计 304–319 秒，首版候选 180–195 秒。到这份快照，求读长引发的单候选断言投影，从估计 16,836 次、121.36 秒降至 2,379 次、15.94 秒，约少 7.1 倍调用。同期整数窄化的联合投影为 2,623 → 2,989 次、13.5 → 15.8 秒，随后仍长时间停在窄化。它促使本轮另测第三项改动。两场成功根均为 33、部分提交均为 2。基点 274 尚未入场，278 最后 276,494 步，首版三个根均已登记超过 365,000 步。15 秒快照间隔和各根入场先后均保留在逐根对照中。[基点分段计量][b6marks] · [首版分段计量][c6marks] · [逐根进度][c6steps]

## 1800 秒的三根进度

下表的区间是根从入场到首次登记超过 680,000 步的前后两次快照。末列是程序限时前最后一次登记的步数。三种版本均有 33 个成功根、2 个部分提交的根，三个目标根都在途。

| 根（编码） | 基点，根内秒 | 首版，根内秒 | 出口检查版，根内秒 | 基点 → 出口检查版，最后登记步数 |
| --- | ---: | ---: | ---: | ---: |
| 274（0/3） | 1224–1239 | 1059–1074 | 668–683 | 685,522 → 685,778 |
| 275（1/4） | 981–996 | 895–910 | 571–586 | 685,583 → 685,687 |
| 278（6） | 932–947 | 843–858 | 495–510 | 685,657 → 908,651 |

在三根活动期间，`scalar_domain_within_i64 → Rewrites::narrow → Z3_simplify` 基点共抽中 1,950 次，估计 118,950 次调用、1,381 秒。出口检查版此调用链抽中 0 次。固定间隔抽样不能证明原生调用绝对为零。按相同消费者，三根的读长投影约从 99,613 次、1,016 秒降到 16,592 次、161 秒。各根到限的推进量不同，次数和耗时均保留这一差别。[基点分账][b18cost] · [出口检查版分账][e18cost] · [逐根快照][e18steps]

到达 68 万步后，首版的 15 份定点栈全在整数窄化，13 份经过 `combined_values`。出口检查版的 15 份定点栈全在 `sym_bits::concrete_length → proven_symbolic_i128_in_scope`，其中 9 份经过 `project_finite_definition`。该入口需要证明长度唯一，单纯证明落在合法范围还不足以返回具体位宽。长窗末段的 CPU 样本中，经过原生 `Z3_simplify` 的比例从基点 2,427/2,501（97.0%）降到 812/1,718（47.3%）。[首版定点栈][c18stack] · [出口检查版定点栈][e18stack] · [末段 CPU 样本][e18perf]

## 表达式重复与功能对照

1800 秒内三个长根都已入场。按入口编码和调用栈核对，274 是共享编码 0/3，275 是 1/4，278 是编码 6，入口均为 `execute@802 → vmem_read@22 → vmem_read_addr@149`。同位置的 276 和 277 在约 4.4 万步完成，单列为成功根。基线长窗中，275、278、274 三根的窄化化简分别估计为 47,702、39,345、31,903 次，耗时 635、457、289 秒。三个根的读长投影另耗 332、334、350 秒。275 的窄化样本平均 13.31 ms，中位 10.56 ms。抽到的 809 个 `Rewrites::narrow` 化简输入全部返回不同 AST，最耗时的浅层轮廓 `or(not(and(and,not)),or(not(not),or(not,or)))` 约占该站点 642 秒中的 464 秒。原有重写缓存已经按断言及代入值查找。这些数据支持优先省掉整次投影，浅层轮廓相同不足以当作缓存键。[逐根调用耗时][b18cost] · [表达式抽样][shapes] · [15 份定点栈][stack18]

首版候选和基点都运行本树 79 个 Sail 场景，另取冻结的 I7 顶层死分支和 I8 连续顶层乘积。81 个场景 × 两种位宽 × 三种模式共 486 格，两侧均为 472 PASS、6 TODO、8 FAIL。484 份路径 JSON 按路径顺序无关逐字段比较，全部一致。两个外部场景在 recursive、flat 下原有的 8 格叶数失败仍在，I7 期望 1 实得 2，I8 期望 2 实得 4。MRET 用 `make -f scripts/run.mk -o build-isarch solve-MRET` 和冻结 IR，基点、首版均为 2 条、0 错误，完整 JSON 一致。[逐格和路径比较][suite] · [I7 输出][i7] · [I8 输出][i8]

最终版 600 秒末次快照中，274、275、278 分别为 430,457、365,109、365,157 步。三档同窗逐根比对都保留基点的全部 33 个成功根和 2 个部分提交。全部 8 场 LOAD 的 manifest 均为 `partial`，已认证正常路径 6 条，执行错误 0 条；与对应基点的已发布路径签名相同。8 场均按程序限时返回 124，外层没有发信号，manifest 已落盘，调度器完成收尾，运行进程已退出。3 项功能任务也已退出。作业、来源及对应窗口的退出记录均已核对。[逐作业验收][verify] · [600 秒逐根核对][e6roots] · [1800 秒逐根核对][e18roots]

## 配置、复验与计量口径

- 复用主线两小时第二轮的 `rv64d.ir`、`scenario.toml`、Z3 和原始 `solve-state --clause=LOAD --timeout 7200s`。本机 `-T 64`、默认 tactic、`--symbolic-scalar-resolver=true`。冻结命令自带 `--path-merging`，各场都沿用基点上的主线实现。每对窗口的 argv、环境和输入文件相同。基点沿用冻结 ELF，两侧都由各自 ELF 指定的加载器启动，使用同一个冻结 Z3 目录。首版两份 `command.json` 继承的 `commit` 指向冻结输入基点。实际执行的硬链接、构建 ID 和源码版本另有登记。[冻结命令][frozen] · [二进制来源][sources] · [全窗汇总][windows]
- 每个窗口都使用程序限时，600/1800/3600 秒对应 scheduler 外限 690/1890/3690 秒。600 秒窗每线程按固定间隔抽样，长窗另记录 Z3 返回值与输入是否同一 AST 以及前三层操作符。`perf` 是 CPU 栈采样，原生探针是调用计时，两类数值使用各自的分母。表中“根内秒”从对应入口开始。IR 步数取最后一次进度快照，复杂 Rust 操作中步数可以长时间不变。共享机负载及各根入场顺序影响墙钟。
- 私有树使用 `cargo build --offline --locked --release -j16 --bin isarch --bin isla-property --bin isla-property129`。`cargo fmt --all -- --check` 和 `git diff --check` 通过。最终 `cargo test --release --offline --locked -j16 -p isla-lib --lib -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 得 1,472 通过、27 忽略、1 过滤。最终版相对基点的 486 格、484 份路径文件及 MRET 完整 JSON 也一致。[构建][exitbuild] · [全库][exitlib] · [最终场景][exitsuite]

[frozen]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/command.json
[perf600]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base600/perf-summary.json
[gdb]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base600/middle.gdb
[cost600]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base600/costs.json
[r1]: ../../../../../.worktree/isla-load-long-20261126/artifacts/red.log
[g1]: ../../../../../.worktree/isla-load-long-20261126/artifacts/green.log
[r2]: ../../../../../.worktree/isla-load-long-20261126/artifacts/witness-red.log
[lib]: ../../../../../.worktree/isla-load-long-20261126/artifacts/lib.log
[b18cost]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base1800/costs.json
[shapes]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base1800/shapes.txt
[stack18]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base1800/stack-report.json
[suite]: ../../../../../.worktree/isla-load-long-20261126/artifacts/cand-suite/compare.json
[i7]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base-suite/I7-top-level-dead-string-split.log
[i8]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base-suite/I8-sequential-top-level-product.log
[exitred]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit-red.log
[exitlib]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit-lib.log
[b6marks]: ../../../../../.worktree/isla-load-long-20261126/artifacts/base600/milestones.json
[c6marks]: ../../../../../.worktree/isla-load-long-20261126/artifacts/cand600/milestones.json
[c6steps]: ../../../../../.worktree/isla-load-long-20261126/artifacts/cand600/steps-compare.json
[sources]: ../../../../../.worktree/isla-load-long-20261126/artifacts/build-sources.json
[windows]: ../../../../../.worktree/isla-load-long-20261126/artifacts/window-summary.json
[exitbuild]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit-build.log
[exitsuite]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit-suite/compare.json
[e18cost]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit1800/costs.json
[e18steps]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit1800/steps-compare.json
[c18stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/cand1800/stack-report.json
[e18stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit1800/stack-report.json
[e18perf]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit1800/perf-summary.json
[hoursteps]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit3600/steps-compare.json
[hourmarks]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit3600/milestones.json
[hourstacks]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit3600/stack-report.json
[hourroots]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit3600/root-matches.json
[verify]: ../../../../../.worktree/isla-load-long-20261126/artifacts/verified.json
[e6roots]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit600/root-matches.json
[e18roots]: ../../../../../.worktree/isla-load-long-20261126/artifacts/exit1800/root-matches.json
