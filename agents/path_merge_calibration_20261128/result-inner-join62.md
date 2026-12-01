# 循环、普通返回和变宽操作的内层汇合

**六个场景的 48 个 XFAIL 全部转为 PASS。** 私有交付头 `8df2f834` 已 rebase 到本次交付时的 isarch 最新头 `6bd6abcb`。全矩阵 2,340/2,340 PASS，库测试 1,637 项通过。循环正常出口、透明包装的普通返回、抽象调用和变宽读取后的公共续接都按原探针期望只执行一次。 [矩阵核对](../../output/inner-join62/matrix-forward/summary.json) · [六个场景的交付证据](../../output/inner-join62/matrix-forward/target-results.json)

冻结 SD、LOAD 在 600 秒内均恢复主线达到的最大共同访存区域，候选分别早 8.81、64.37 秒到达；两项的成功汇合数也都增加。SD 最初两个译址点分别晚 1.14、0.47 秒，LOAD 峰值 RSS 增加 0.19 GiB。两侧均因限时写出部分 DAG。这些数字支持该窗口内的访存进度验收，完整求解耗时仍未知。三个 120 秒短例的逐项结果见下文。 [冻结负载逐点对照](../../output/inner-join62/frozen-forward/comparison.json)

## 六处续接为什么重复执行

下表中的 Sail 行号取自基线 `6bd6abcb`；交付版每个文件删去六行过期登记，调用行号相应减六。Rust 行号取自私有候选，以 Isla 仓库为根。花括号表示同一次探针调用覆盖的输入。基线的外层路径数在这些场景中已经正确，以下分组取自内层探针。 [基线逐格结果](../../output/inner-join62/red/scenes/results.json) · [基线 IR、配置和交付迹](../../output/inner-join62/red/scenes/)

| Sail 场景、基线调用行 | 基线的实际处理路径 | 修改及逐输入语义 |
| --- | --- | --- |
| `loops/loop-split-shared-exit.sail:58` | `walk@43` 按控制量拆成 1、2 轮。提前返回也通往外层出口 `@120`，正常片已在 `@113` 相遇，却各自执行 `@116` 的探针。只设暂停点仍会因拆片前已有的局部槽 `$17.last` 不同而拒绝合并。 | 从自然循环的回边提取共同正常后继，进入该位置时按活跃性排除已无读取的局部槽。正常出口一次覆盖 {0,1}。输入 2、3 仍提前返回 0xff，各输入此前发生的访问照常交付。`isla-lib/src/ir/regions/loop_control.rs:1073`、`isla-lib/src/executor/region_merge/normal_continuation.rs:150`。 |
| `loops/split-count-then-remerge.sail:54` | 调用方 `prop@13` 对参数拆片，原汇合点是调用后的 `@14`。被调函数 `write_segments` 的出口探针依次看见 {0}、{1,3}、{2}。 | 同一次直接调用有共同的调用者快照。三片各自以具体段数进入，在被调函数正常出口 `@146` 恢复共同作用域、按到达守卫合并，随后一次执行 `@149` 的探针。入口仍观测到 1、2、4，写的地址、数据与字节数须逐输入相符。`isla-lib/src/executor/region_merge/loop_control.rs:327`、`isla-lib/src/executor.rs:3812`、`isla-lib/src/executor/region_merge/normal_continuation.rs:133`。 |
| `control/transparent-exception-wrapper.sail:54` | `finish_catch` 对每个普通 `End` 和异常 `Arbitrary` 分别执行透明包装和调用者，原先到捕获区出口才汇合。两个普通输入在同一 `dispatch@55` 返回。 | 先对普通返回做同位置状态合并，再推进包装与捕获处理。普通续接覆盖 {0,1}，处理器只见 {2}，捕获后的检查见 {0,1,2}。输入 3 带 F(0xf3) 继续抛出。`isla-lib/src/executor/region_merge/exception_continuation.rs:168`。 |
| `values/symbolic-bitwidth-abstract.sail:40,50` | `run_special_primop` 在产生事件前要求实参具有具体位宽。原抽象调用没有保存本条消费者的实参快照，有界宽度走模型取值时会拆整条任务；即使在此建立局部区域，原效应检查也会以 `static_primitive` 拒绝。 | 在本条调用复用操作数，对已证有界的模型取值在消费者出口汇合。无序模式允许在事务中产生抽象事件，事件携带到达守卫。0、9、18、27 位的输入各交付一次正确实参，原语之后和调用方两个探针各只执行一次。`isla-lib/src/executor.rs:1872,3518`、`isla-lib/src/executor/symbolic_length.rs:729,889`、`isla-lib/src/executor/region_summary.rs:321`、`isla-lib/src/smt.rs:854`。 |
| `merge-everything/symbolic-read-width-high-byte.sail:50` | 消费者路径优先执行到固定宽度才做状态合并，把读后的探针也按 1、2 字节各推演一次。 | 当读取结果均可由 Sail bits 表示，直接在读指令出口进入普通状态合并。`sym_bits::merge` 用同一个守卫选择长度和数据。读后、扩展前一次覆盖 {(1,0),(1,1)}，高字节依次是 0x00、0xb2。`isla-lib/src/executor/region_merge/consumer_continuation/width_closed.rs:312`、`isla-lib/src/primop/sym_bits.rs:648`。 |
| `merge-failures/symbolic-read-width.sail:51` | 同一条提前执行到固定宽度的路径，使低字节即使相同，两个输入在读后的续接仍分开。 | 同一修改使探针一次覆盖 {(1,0),(1,1)}。两者低字节均为 0xa1，但逐输入的读取事件仍然分别是一个字节 0xa1、两个字节 0xb2a1。 |

循环出口必须由分析得到唯一正常后继。循环内按各自控制值执行，合并时使用完整到达守卫；延迟的循环出口认证将联合到达条件与每片的入口条件相交。若正常出口只包含局部声明、局部值传递或 union 返回值包装，直到 `End`，则直接用已有的返回汇合。这个判断在 `isla-lib/src/executor/region_merge/loop_control.rs:350`，普通函数调用、寄存器读写和计算会结束这段扫描。它保住了冻结负载原有的内层循环汇合。 [死槽诊断](../../output/inner-join62/walk-detail.log) · [抽象调用的效应拒绝](../../output/inner-join62/abs3.log)

## 交付提交

| 提交 | 范围 |
| --- | --- |
| `bc05f66d` | 变宽读取结果在读后汇合，两个读取场景 |
| `1ee7fbf0` | 包装前的普通返回汇合，异常场景 |
| `c172ced3` | 带守卫的抽象事件和消费者重试，变宽抽象调用场景 |
| `8df2f834` | 同函数和直接调用的循环正常出口，两个循环场景 |

各提交只删除相应场景的 `capability_xfails` 登记，Sail 函数、逐输入期望和 `join_probes` 均沿用基线。所有实现位于 `.worktree/isla-inner-join62-20261201` 的 `perf/inner-join62-20261201` 分支。 [六个文件逐字核对](../../output/inner-join62/source-check.json)

## 验证结果

交付版 195 个场景 × 2 种位向量 × 2 套配置 × 3 种模式，**2,340 PASS，0 FAIL、0 XFAIL、0 XPASS**。完整键集无重复、无缺项、无过期登记。目标六例的 24 个 off 格和 48 个合并格全部通过。与基准逐格对齐后，恰为 48 个 XFAIL 转 PASS，其余 2,292 格保持 PASS。 [矩阵核对](../../output/inner-join62/matrix-forward/summary.json) · [六例 72 格的探针分组、执行模式及结果](../../output/inner-join62/matrix-forward/target-results.json) · [各片配置、交付迹与日志](../../output/inner-join62/matrix-forward/)

- 局部红测在 B64、default／long、off／recursive／flat 上复现六个场景的 12 PASS、24 XFAIL。红测复用第二父提交的属性程序，第二父提交与主线合入提交的 Git 树相同。全矩阵对照沿用该探针分支留存的逐格结果。 [本次局部红测](../../output/inner-join62/red/scenes/results.json) · [全矩阵基准](../../output/tests-review61/results.json)
- 每个受测版本先用 `cargo build --offline --config profile.dev.debug=0 -j14 --bin isla-property --bin isla-property129` 构建一次。八个 scheduler 任务复用这对程序和同版本 Sail 插件，通过 `make -o isla-sail -o build-path-merge-property test-path-merge` 分别传入场景选择器和独立输出目录；每片程序限时 1,500 秒、外限 1,530 秒。核对键是场景、位向量、配置、模式，同时检查过期登记。 [最终构建命令及日志](../../output/inner-join62/build-forward/) · [八片分配](../../output/inner-join62/matrix-forward/assignment.json) · [逐格核对脚本](../../output/inner-join62/audit.py)
- `cargo test -p isla-lib --offline --config profile.test.debug=0 -j12 --lib` 在交付源码上通过 1,637 项，0 失败，28 项标记为 ignored。 [完整库测试日志](../../output/inner-join62/library-forward/run-0.log)

## 性能对照

基线和候选均以 `cargo build --release --locked --offline --config profile.release.debug=false --bin isarch` 构建。每案两侧共用 IR、TOML、Z3 和节点，在同一个 scheduler 任务中同时启动。冻结输入沿用 SD 的 STORE `0x0020b023` 和 LOAD `0x0000b103`，程序限时 600 秒、外限 675 秒。三个短例使用原 RV64D IR 与全符号配置，程序限时 120 秒、外限 185 秒。墙钟包括启动和写出 DAG；所有时刻从该侧进程启动计起。 [基线构建](../../output/inner-join62/bench-base-build/) · [按案配置和程序参数](../../output/inner-join62/diag-confirm-local/) · [冻结配置](../../output/inner-join62/frozen-forward/)

### 曾经出现的冻结负载退化

首版 `4bf6194e` 已通过 2,340 格。它在正常回边后的局部返回包装也设置暂停点，导致跨过暂停点的嵌套分支展开。`vmem_read_addr@94` 仍拆出 1、2、4、8 段，但候选重复执行 `pmpCheck` 和译址。首轮 4090 的 600 秒内，主线完成了两个 `vmem_read_addr@149` 区域和两个 `vmem_write_addr@106` 区域，候选在两项中均为零。本机 LOAD 的 120 秒诊断也复现了第一个 44,321 步读区域消失。修订后，120 秒对照的两侧均完成该区域，分别用时 93.20、96.79 秒。 [首轮 600 秒](../../output/inner-join62/perf/comparison.json) · [首版短诊断](../../output/inner-join62/diag-load-local/LOAD/evidence/) · [修订后短诊断](../../output/inner-join62/diag-confirm-local/LOAD/evidence/)

### 交付版的冻结 SD／LOAD

SD 在 4090 上使用 T32，LOAD 在本机使用 T64；同一负载的两侧启动差均小于 1 毫秒。两侧使用同一指令和前态，按函数、PC、区域步数与成功状态配对。表中是从该侧进程启动到区域完成的墙钟秒。 [逐点时间、原生查询和 manifest](../../output/inner-join62/frozen-forward/comparison.json) · [scheduler 记录](../../output/inner-join62/frozen-forward/scheduler/results.jsonl)

| 区域 | SD 步数 | SD 主线 → 候选（秒） | LOAD 步数 | LOAD 主线 → 候选（秒） |
| --- | ---: | ---: | ---: | ---: |
| translateAddrWithPBMT@13 | 229,902 | 186.81 → 187.95 | 229,865 | 103.40 → 67.97 |
| translateDataAddr@6 | 44,505 | 193.13 → 193.60 | 44,103 | 114.40 → 81.84 |
| 第一段访存 | 46,139 | 201.08 → 200.39 | 44,321 | 126.23 → 97.36 |
| 第二段访存 | 370,034 | 305.04 → 296.23 | 364,022 | 179.01 → 166.20 |
| 第三段访存 | — | 两侧均未在窗口内完成 | 1,002,634 | 499.88 → 435.51 |

访存点分别是 SD 的 `vmem_write_addr@106` 和 LOAD 的 `vmem_read_addr@149`。SD 成功汇合 49,046 → 50,248 次，LOAD 为 62,990 → 69,997 次；两侧各留 1 条 ProgramStop，执行错误均为 0。SD 峰值 RSS 为 1.55 → 1.56 GiB，实际 Z3 查询为 9 → 9 次、累计 10.57 → 10.60 秒；LOAD 分别为 1.96 → 2.15 GiB、9 → 9 次、9.37 → 3.45 秒。含收尾墙钟分别为 603.84 → 604.06 秒和 606.63 → 606.77 秒。 [SD 原始记录](../../output/inner-join62/frozen-forward/SD/evidence/) · [LOAD 原始记录](../../output/inner-join62/frozen-forward/LOAD/evidence/)

### 三条 120 秒负载

以下均为本机 T64，箭头从 `6bd6abcb` 指向 `8df2f834`。原生查询取实际完成的 Z3 check 事件，累计秒数可超过进程墙钟。三案六个进程都因程序限时写出 partial manifest，执行错误均为 0。CSRImm 虽然在 `execute` 完成了相同的 173 条路径，最终 manifest 仍为 partial。 [原生查询、签名、RSS 和全部共同区域](../../output/inner-join62/diag-confirm-local/comparison.json)

| clause | 相同函数、PC、步数和结果的区域，首次到达秒 | 完成的 execute 路径 | manifest 中 ProgramStop | 峰值 RSS（GiB） | 原生查询次数／累计秒 | 含收尾的墙钟秒 |
| --- | --- | --- | --- | --- | --- | --- |
| RIVVTYPE | execute@36608，1,868 步，10.38 → 11.37 | 20 → 24 | 12 → 8 | 3.19 → 3.13 | 1,938 → 2,173／935.51 → 757.02 | 134.00 → 133.97 |
| CSRImm | doCSR@29，44,705 步，107.68 → 104.45 | 173 → 173 | 0 → 0 | 3.85 → 3.95 | 8,670 → 8,670／21.75 → 18.61 | 151.30 → 151.41 |
| VSXSEGTYPE | execute@31908，543 步，46.16 → 57.36 | 0 → 0 | 288 → 288 | 10.49 → 10.47 | 7,460 → 7,406／2,602.87 → 2,430.09 | 126.53 → 126.54 |

每案从共同区域里选步数最大的一项，同一形状出现多次时取首次到达。三案分别配对 8、101、64 项。RIVVTYPE 该区域两侧均因状态效应拒绝，VSXSEGTYPE 两侧均提交前缀，CSRImm 两侧均成功。VSXSEGTYPE 的该项晚 11.20 秒，同时查询累计耗时减少 172.78 秒；两侧在限时内完成的 execute 路径都是零。共享机负载和并行调度会影响墙钟，单项时差和整案完成性分别列出。
