# 循环与跨段状态的路径合并回归

L 组 168 格实测 **100 PASS、64 XFAIL、4 FAIL**。64 格已核对逐输入语义和最终路径数，差距出在循环入口分组、回边判断或读时选择等内部指标。4 个 FAIL 全在 L14 有限递归的长跑配置：两个位宽的 recursive、flat 都以信号 11 退出，没有可核验的路径。此处保留真实失败，Make 退出 2。

本轮在独立工作树以启动时的 `isarch@9b21fb84` 为基点，新增 L1–L14。13 个场景检查 78 组有限输入及其后态和访存；L9 单独检查无界循环的静态诊断。原有 88 场景单独在基点复跑。 [定义](loop-capability/capability.md) · [评审与逐项修订](loop-capability/review-astra.md)

## 能力清单

| 条款 | 本轮验收对象 |
| --- | --- |
| R1 | 每个有限输入的值、有序写入和与 off 对照的读写事件 |
| R2 | 固定次数循环每轮及时汇合，L1 四轮分别留下可观察的公共调用 |
| R3 | 入口只按可行次数分组，计数分支直接判定 |
| R4 | 只差数据的输入共同执行同一个循环入口 |
| R5 | 各种展开长度的出口汇合，保留各自的写前缀 |
| R6 | 后续已经决定的合并选择能从当前状态收回；矩阵只直接观察读时表达式 |
| R7 | L7 四轮同一位置路径断言图的最大／首轮比值 ≤ 1.5 |
| R8 | 有限上界内按新读取的数据提前退出 |
| R9 | 报告可能无限继续的符号循环；L9 核验守卫不变的可证子类 |
| R10 | 真实写根各段 PMP 单次 ≤ 首段 × 1.5，STORE 与 LOAD 各在两小时内交付完整 DAG |
| R11 | 在循环体内重写控制量后，下一轮按新值决定是否继续 |
| R12 | 上一轮写入影响后续读与有界退出 |
| R13 | 两个循环共用计数，出口还能把该值用作数据 |
| R14 | while 零轮、repeat 必做首轮与固定 foreach 的边界 |
| R15 | 递减参数控制的有限递归、逐层写入与回程返回值 |

入口分组用循环入口函数实际收到的参数多重集核验。例如 L4 有 8 组输入，低位 1 与 3 的写入都拆为四段；按两种数据分开会有 6 条关闭合并路径，按段数归组则期望入口实际收到 1、2、4 各一次。L6 把成功条件和选择字节的条件放在两个独立输入位上，能区分必须收回的选择与仍应保留的数据差异。


## L 组逐格结果

每个单元按 **off／recursive／flat** 排列。P、X、F 分别表示 PASS、XFAIL、FAIL，括号中为可满足的正常完成路径数。L9 只执行静态诊断，F(—) 表示 property 退出前未交付路径。 [正式 L 矩阵及逐格诊断](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/l-final/results/results.json)

| 场景 | B64 缺省 | B64 长跑 | B129 缺省 | B129 长跑 |
| --- | --- | --- | --- | --- |
| [L1](loop-capability/L1-fixed-loop-body-merge.sail) | P(16) / P(1) / P(1) | P(16) / P(1) / P(1) | P(16) / P(1) / P(1) | P(16) / P(1) / P(1) |
| [L2](loop-capability/L2-split-count-then-remerge.sail) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) |
| [L3](loop-capability/L3-same-control-diff-data.sail) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| [L4](loop-capability/L4-control-and-data.sail) | P(6) / X(1) / X(1) | P(6) / X(1) / X(1) | P(6) / X(1) / X(1) | P(6) / X(1) / X(1) |
| [L5](loop-capability/L5-nested-inner-count.sail) | P(4) / X(1) / X(1) | P(4) / X(1) / X(1) | P(4) / X(1) / X(1) | P(4) / X(1) / X(1) |
| [L6](loop-capability/L6-decided-merge-condition.sail) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) | P(3) / X(1) / X(1) |
| [L7](loop-capability/L7-round-guard-no-growth.sail) | P(5) / X(1) / X(1) | P(5) / X(1) / X(1) | P(5) / X(1) / X(1) | P(5) / X(1) / X(1) |
| [L8](loop-capability/L8-bounded-early-exit.sail) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| [L9](loop-capability/L9-unbounded-symbolic-count.sail) | P(诊断) / P(诊断) / P(诊断) | P(诊断) / P(诊断) / P(诊断) | P(诊断) / P(诊断) / P(诊断) | P(诊断) / P(诊断) / P(诊断) |
| [L10](loop-capability/L10-reassigned-loop-control.sail) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) |
| [L11](loop-capability/L11-prior-write-controls-exit.sail) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| [L12](loop-capability/L12-reused-control-and-exit-data.sail) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) |
| [L13](loop-capability/L13-while-zero-repeat-first.sail) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) | P(2) / X(1) / X(1) |
| [L14](loop-capability/L14-finite-recursion.sail) | P(4) / P(1) / P(1) | P(4) / F(—) / F(—) | P(4) / P(1) / P(1) | P(4) / F(—) / F(—) |

## XFAIL 及执行失败

| 场景 | 哪项能力没有达到 | 实测 |
| --- | --- | --- |
| L2、L4 | R3 入口未按 1、2、4 分组，L4 同时检查 R4 的数据维度 | 每次只进入一次 write_segments，段数是一个带守卫的值；有 3 次符号循环判断。L4 的 8 项数据与写序列、R5 的 1 条末叶均正确。 |
| L5 | R3 嵌套循环内层次数仍被合并 | 期望内层入口的多重集为 1、1、2、2；两次实际调用各收到一个带守卫的值，共 2 次符号循环判断。 |
| L6 | R6 已定选择仍出现在读时表达式 | 两种位宽、两套配置均计到 1 个残留引用；成功字节与联合返回载荷逐输入一致。 |
| L7 | R6 跨轮读取有已定选择，R7 后轮超出首轮 × 1.5 | 读时累计 5 个已定引用。缺省四轮为 1、14、29、48 节点，长跑为 1、14、55、94。两位宽和两种合并策略一致。 |
| L10 | R11 首轮改写控制量后，后续判断仍走符号分支 | 1 次符号循环判断；输入对应的 2 笔或 3 笔写入均正确。 |
| L12 | R13 两个循环未分别按复用的段数分组 | 两处入口都只收到一个带守卫的值，而各自应收到 1、2；共 2 次符号循环判断，中间的公共写与出口值正确。 |
| L13 | R14 两个循环的界限在入口仍是符号值 | while、repeat 各调用一次，实参均为符号，共 2 次符号判断；零轮与必做首轮的实际写序列均正确。 |
| L14 | R15 长跑配置无法交付有限递归的路径 | off 的 4 叶、缺省合并的 1 叶通过。长跑的两个合并策略均退出 −11，没有后态，不能作语义签收或登记为已核验的 XFAIL。 |

L7 统计的是观测点上**全部活动路径断言**的原生 DAG，后轮到达时确实需要保留前轮成功的约束。48 倍和 94 倍说明该夹具超出规模门槛；无法仅凭这个比值把增长全归因于 RAM 中的冗余选择。L6 和 L7 的读时计数只识别与显式事实结构一致的 ITE。寄存器、返回槽、嵌套标签的一般条件蕴含仍待单独验证。

L9 在静态诊断中定位到 spin 的第 11 行及形参 keep_going；为真时一直继续，为假时执行零轮。两种位宽均对 L8 的有界提前退出和 64 位递减至零的负例仅返回检查完成。R9 的证据限于这个可证明的子类。本轮没有运行 R10 的真实 STORE／LOAD 性能验收。 [负对照](../../.worktree/isla-loop-capability-matrix-20261128/countdown-negative) · [历史 STORE 证据](result-merge-cond-specialize.md)

## 版本与运行条件

代码在 Isla 私有分支 `perf/loop-capability-tests-20261128`，基点 `9b21fb84`，最终提交 `cb5667755f360401358f2d18ad137b4b3f0e49bf`。各阶段提交依次为 `33494a21`（只读循环诊断）、`bab4356b`（夹具与运行器）、`61d50393`（执行中取数）、`8695f312`（合取事实与真实 RAM 读测试）、`a8fa52cc`（带守卫实参的表示）和 `cb566775`（逐项 XFAIL）。

调度器使用 t1 本机工具链，Sail 0.20.1（446fb477）、Dune 3.20.2、官方 Z3 5.4.0（d6c9b4fbb）、Rust/Cargo 1.93.1。每次 property 使用运行器固定的 `-T 2`，每条外部命令墙钟 30 秒。初次候选的磁盘冷构建耗尽了整批 600 秒，当次没有场景结果。正式确认在 tmpfs 的冻结源码及构建缓存上执行，结果归档到原工作区。L 专项、全矩阵、单测分别设 600、900、900 秒批次外限。 [基点记录](../../.worktree/isla-loop-capability-matrix-20261128/baseline) · [正式候选归档](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775)

## 全矩阵与基点

| 运行 | 场景 | 格数 | PASS | XFAIL | TODO | FAIL | XPASS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 基点全矩阵 | 88 | 1,056 | 1,020 | 24 | 12 | 0 | 0 |
| 候选中的原有场景 | 88 | 1,056 | 1,020 | 24 | 12 | 0 | 0 |
| 候选 L 专项 | 14 | 168 | 100 | 64 | 0 | 4 | 0 |
| 候选全矩阵 | 102 | 1,224 | 1,120 | 88 | 12 | 4 | 0 |

在冻结的上层目录分别执行 `make -C isla test-path-merge PATH_MERGE_FILTER='^L'` 和 `make -C isla test-path-merge`。候选专项与全矩阵中的 168 格状态、叶数、错误、能力断言及全部 L 组新诊断逐格一致，均因 L14 的四格失败退出 2。基点全矩阵退出 0。基点 24 个 XFAIL 分别来自 B15、C15、I8，12 个 TODO 来自 D2；H5 的 12 格全通过。 [基点矩阵](../../.worktree/isla-loop-capability-matrix-20261128/baseline/results/results.json) · [候选全矩阵](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/full/results/results.json)

原有 1,056 格的状态、路径数、形状差异、报错及原有诊断字段逐格一致。正序原生 Z3 检查均为 6,560 次，区域尝试均为 1,624 次；逆序分别均为 144、72 次。1,044 份实际生成的 TOML 配置及两份引入文件内容一致。跳过的 D2 未生成运行配置。 [逐格对照](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/full/comparison.json)

## 单测

在私有 Isla 工作树执行 `cargo fmt`，冻结快照的 `cargo fmt --check` 和 `git diff --check` 均通过。`python3 -m unittest discover -s test/path-merge` 通过 21 项。`cargo test --locked -p isla -- --test-threads=8` 通过，含双位宽的静态报告单测。10 项循环诊断 Rust 库测试通过。 [运行器自测](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/tests/unittest.log) · [property 与根 crate](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/tests/cargo-isla.log)

完整 `cargo test --locked -p isla-lib -- --test-threads=8` 未排除任何项，库单测为 1,517 通过、1 失败、27 忽略。相同工具链在冻结基点单跑同项，也在 primop.rs:7245 失败。唯一失败项为 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。 [完整库日志](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/tests/cargo-isla-lib.log)

同一最终提交另跑 `loop_observations` 10 项和两份 property 的 `loop_report` 各 1 项，均通过。 [相关测试与基点单项对照](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/targeted) · [L 专项与全矩阵对照](../../.worktree/isla-loop-capability-matrix-20261128/candidate-cb566775/full/l-replay-comparison.json)

调度队列已关闭，控制器退出 0，节点预约归零。上文 Make 与 Cargo 退出码分别反映各自的测试结果。 [调度终态](../../.worktree/isla-loop-capability-matrix-20261128/scheduler-watch/ended.json)
