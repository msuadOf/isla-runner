# 按值局部拆分与符号字符串

## 本轮交付

私有分支 `perf/value-split51-20261201` 的 `641be3d0` 已基于 `isarch@44d18864`。新主线的 28 个已知 FAIL 全部转绿，M5/M6 的 120 格、组合的 12 格及新增立即续接的 12 格全部 PASS。全矩阵 2,304 格中 2,296 PASS、8 FAIL；8 格都来自旧前缀回退场景，四个输入的结果正确，实际合为一条路径并保留两次合并记录。保留原期望，由 Claude 裁定。库单测 1,634 项通过。 [最终矩阵](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/results.json) · [逐格差异](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/changes-tests-fix56.md) · [前缀场景独立核对](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/prefix-outcomes.json)

两条 CSR 已消除 set_X 的延后查询，分段指令的 read_vreg_seg 仍有循环控制量拒绝，按分工保留。冻结 SD 和 LOAD 在 600 秒窗口内，基线与候选均完成同样 5 个区域，逐区域步数一致。各指令的全部拒绝原因、实际耗时及受测版本见文末。[同机对照](../../.worktree/isla-value-split51-20261201/output/r2/latest-perf/comparison.json)

## 第一轮记录

三个原失败场景均达到一条合并路径、一次续接和目标原因零拒绝。全符号 CSRImm、CSRReg 的拒绝分别从 85,109、100,861 降到 1,749。三个拒绝原因在整个执行器中仍有触发位置，向量算术和分段访存的短档仍需具体化。冻结 SD／LOAD 在 600 秒内两侧都完成了相同的四个区域，完整指令耗时仍待验证。

## 实现与场景

- 基点为 Isla `d77c384c`。私有分支 `perf/value-split51-20261201` 包含正式运行器 `6db9e1af` 与场景 `d0ce68b2`。
- `isla-lib/src/executor/symbolic_length.rs` 的向量读取重试复用初次求值的向量和下标。每个合法下标持有等式守卫，保留可能越界的补集及错误语义。片段进入已有区域工作栈，在父区域内汇合。该实现支持普通二元向量读取，其他需要具体值的原语仍沿用各自的处理入口。冻结配置中的 64 位 RAM 地址保持符号。 [下标实现](../../.worktree/isla-value-split51-20261201/isla-lib/src/executor/symbolic_length.rs#L156)
- `isla-lib/src/primop/text.rs` 保存源符号、格式、承载宽度和可选的有效长度。按位格式采用 Sail 的 0b／0x 前缀。与字面量比较时先反解，再按同一格式重新渲染以检查宽度、前导零等条件。拼接保留两项，比较需要时才构造字节和长度谓词。最终求解模型可直接具体化整串。合并、缓存、符号重编号和变量依赖收集均处理新类型。打印符号项不分叉。 [格式化](../../.worktree/isla-value-split51-20261201/isla-lib/src/primop/text.rs#L17) · [模型具体化](../../.worktree/isla-value-split51-20261201/isla-lib/src/smt.rs#L2553)
- 移除已通过场景的待实现标记。额外变动的旧场景 `prefix-kept-after-midregion-failure` 也用格式化触发前缀提交，现四个输入共享一条路径，同时保留内外两次合并记录。逐输入寄存器值及访存判据保留。
- 反向名字映射场景四个输入逐项通过。已有配置替换 Sail 函数和回调的分派入口保留。普通字符串消费者中，要求具体宿主字符串的转换、截取等入口尚未全部接入局部拆分。这些入口收到新字符串类型仍可能报告类型错误。
- 实验在指定工作树内使用一份 target。配额写满曾使插件构建中断，另一轮引用了已被清理的旧二进制。两次均未纳入验证；重新编译插件、property 后，基线 B64 复现了三个场景在长跑配置中的错误。最终库测试与矩阵的 scheduler controller 两次在派发前退出（125），随后按追加指示在工作树内执行相同命令。 [基线红测](../../.worktree/isla-value-split51-20261201/output/evidence/red2/log) · [正式定向场景](../../.worktree/isla-value-split51-20261201/output/evidence/formal1/log)

## 实测

4090 上每项同一进程同时启动基线和候选，各用 -T 32。SD／LOAD 程序限时 600 秒，外限 665 秒；其余程序限时 120 秒，外限 165 秒。统计取最后一条 SPECULATION_REJECT_STATS 的完整 reason_counts。下表每项按基线→候选记录，仅列出现过的原因。压缩日志及包含实际命令、开始时间、退出码和节点的 result.json 见 [运行目录](../../.worktree/isla-value-split51-20261201/output/perf)。

| 指令 | 实测结果 | 拒绝次数 |
| --- | --- | --- |
| SD | 均到限，四个区域步数均为 229902、44505、46139、370034 | ProgramStopped 13→4 |
| LOAD | 均到限，四个区域步数均为 229865、44103、44321、364022 | ProgramStopped 5→5 |
| CSRImm | 均到限 | UnknownFiniteDomain 45629→0，UnknownDeferredMode 32886→318，StateEffect 1342→1431，ProgramStopped 5252→0 |
| CSRReg | 均到限 | UnknownFiniteDomain 58851→0，UnknownDeferredMode 35144→318，StateEffect 1352→1431，ProgramStopped 5514→0 |
| RIVVTYPE | 两侧完成，93.2→92.2 秒 | UnknownFiniteDomain 12→12，RetryOperand 336→336 |
| VSXSEGTYPE | 均到限 | RetryOperand 320→320，UnknownFiniteDomain 32→32，IncompatibleState 13→16，ProgramStopped 101→118 |
| VLSEGTYPE | 均到限 | UnknownFiniteDomain 32→32，IncompatibleState 16→16，ProgramStopped 103→108 |
| AMO | 均到限 | ProgramStopped 196→177 |

CSR 的延后查询仍发生在 set_X，向量指令仍在 init_masked_source、read_vreg_seg、read_vreg_extra 和 sail_ones 等位置触发重试或缺少有限域。SD／LOAD 短档未观测到完成区域数下降。共享机负载会影响到限时的在途臂数。clause-screen3 的 CSR 两项和 VSXSEGTYPE 同为到限，VLSEGTYPE 当时观测到 Sail 断言，本轮两侧均以到限退出。该差异不能证明断言已修复。性能数据使用本轮 release1 二进制，之后收窄了通用相等比较对新字符串类型的分派并调整测试，性能未在最终二进制复验。 [历史对照](result-clause-screen3.md) · [release 构建](../../.worktree/isla-value-split51-20261201/output/evidence/release1/log)

库测试使用 cargo test -p isla-lib -- --skip i128_to_i64（缺省测试并发），1,625 项库单测通过，28 项忽略，3 项按指定筛选跳过，集成与文档测试通过。 [完整库测试](../../.worktree/isla-value-split51-20261201/output/evidence/verifylib/log)

## 最终验收边界

- 实现提交为 `a6f01279`（区域内按下标拆片）和 `6bdd438b`（符号字符串）。交付时 isarch 仍在 `d77c384c`，已执行 rebase 核对。cargo fmt --all --check 和 git diff --check 通过。
- 六个正式场景共 72 格 PASS，其中包括此前存在逐输入错误的 `formatted-string-predicate`、256 个输入共用一条路径的拼接打印，以及反向映射。三个原失败场景的 36 格另有定向通过记录，两组含重叠场景。 [正式逐格结果](../../.worktree/isla-value-split51-20261201/output/formal1/results.json) · [原场景逐格结果](../../.worktree/isla-value-split51-20261201/output/probe2/results.json)
- 接入正式场景前，旧矩阵 1,836 格中 1,828 格 PASS。其余八格均为前述前缀场景的预期多合并，实测合并记录从两个组的 1／0 变为同组的 2。已更新这个旧场景。正式 2,172 格全矩阵与构建共用 1,000 秒外限，构建等待及重建消耗了其中 7 分 42 秒，分片运行在生成聚合文件之前以 124 退出。四小时上限已到，最终全矩阵、与正式基线的逐格比较、组合场景 `early-return-guarded-reference-format` 的长跑拒绝统计均未签收。后续可以用已建好的 property 直接运行矩阵分片。 [旧矩阵](../../.worktree/isla-value-split51-20261201/output/matrix1/results.json) · [最终矩阵日志](../../.worktree/isla-value-split51-20261201/output/evidence/verifygrid/log)

## 第二轮起点

已将分支 rebase 到 `281b06ac`，初始候选为 `b03541ca`。运行器冲突位于控制字段和结果读取处，保留最新主线的逐轮反证断言检查，并使用正式运行器的逐格能力判据。矩阵先构建一次 property，再并行运行八片，共用工作树内的二进制。正式基线有 2,172 格，新主线另有回归场景，单列新增格。 [构建日志](../../.worktree/isla-value-split51-20261201/output/r2/build.log) · [分片进展](../../.worktree/isla-value-split51-20261201/output/r2/start-grid.log)

起始八片均已汇总。2,196 格中 2,024 PASS、140 XFAIL、32 FAIL。正式基线的 2,172 格全部找到对应结果。新增的两个场景 24 格全部 PASS。状态或路径数有变化的旧格集中在八个场景，包含上一轮修复的格式化、下标和前缀。组合场景 early-return-guarded-reference-format 合并后暴露事件差异，在长跑配置里输入 (0,0,0) 少一次 S 的读取。保留原期望，按逐输入事件继续定位。 [逐格对照](../../.worktree/isla-value-split51-20261201/output/r2/start-grid/comparison.json)

### 寄存器下标

新单测在写 31 个寄存器之一时复现 general 查询受阻。读写现共用对原始位宽的边界检查，推演区域把边界交给出口，合法时保留 ITE 更新和其余寄存器，混合范围时出口拒绝。定向读写和单寄存器用例通过。按 register_vector_ 过滤时另有三个既有测试单独启动缺少 SMT 初始化，完整库测试另记。 [红测](../../.worktree/isla-value-split51-20261201/output/r2/red-write.log) · [定向测试](../../.worktree/isla-value-split51-20261201/output/r2/green-write.log)

### 向量位读写与填充

动态位宽的位读取现直接消费长度和承载数据。位写入沿用区间更新实现。检查使用有效位宽，移位在检查之后进行。单测覆盖同一下标在 4 位和 8 位时分别越界和合法，以及高位截断会伪装成合法的下标 256。符号位向量测试组 9 项通过。zeros 在只有当前臂约束 8 ≤ n ≤ 16 时原先要求选出一个宽度，现在按臂范围构造，取反得到宽度随 n 变化的全一向量。退出该臂后不复用范围。 [读写红测](../../.worktree/isla-value-split51-20261201/output/r2/red-mask.log) · [读写绿测](../../.worktree/isla-value-split51-20261201/output/r2/green-mask.log) · [填充红测](../../.worktree/isla-value-split51-20261201/output/r2/red-fill.log) · [填充绿测](../../.worktree/isla-value-split51-20261201/output/r2/green-fill.log)

正式测试提交 d0ce68b2、6db9e1af 及上一轮实现均已恢复为分支祖先。相同树内容的集成基点 2a745675 保留了它们的原提交号；随后同步 isarch 到 e7d670cd。join-relocate51 的联合验收已在两份实现上逐项确认组合场景全部 12 格通过，其中 8 个合并格各走一条路径，检查全部 16 个输入的读写顺序。 [联合验收报告](result-join-relocate51.md)

### 向量寄存器布局

在 isarch 93ea3c22 上重放本分支后，正式测试提交仍由主线保留。read_vreg 原语在延后模式下用一个符号元素数界定可见前缀。每个元素按原输入 SEW 从对应寄存器切片，区域出口同时验证 SEW、组容量和寄存器号。无需在四种 SEW 之间分派任务。长度、索引读写、模型具体化和合并均识别这个值。单测从原先的 SymbolicLength 转为通过；另核对 n=0、跨寄存器、符号索引、越界元素数、非法 SEW、越界寄存器号。8 项相关测试通过。 [原语红测](../../.worktree/isla-value-split51-20261201/output/r2/red-vreg.log) · [原语和边界测试](../../.worktree/isla-value-split51-20261201/output/r2/green-vreg-boundaries.log)

30 秒同机诊断中，FVFMTYPE 的 read_vreg_extra 拒绝 18→0，继续执行后在 write_vmask 和 init_masked_result_cmp 出现 66 和 36 次重试。RIVVTYPE 在 init_masked_source:444 的 336 次重试降至 0，sail_ones 中仍有不能确定承载容量的输入。正式 120 秒与冻结 600 秒对照单列。 [诊断数据](../../.worktree/isla-value-split51-20261201/output/r2/diag-vreg/summary.json)

### 小字段推导位宽

RIVVTYPE 的 `sail_ones` 接收由三位有符号字段计算的宽度。计算依次经过符号扩展、与零取大、左移、乘 128 和除 32。中间的整数转换使旧逻辑失去上界。现在只在延后模式下缺少填充容量时遍历已有运算图，在既有计算预算内完整枚举小字段，得到承载位宽。超过预算继续沿用原路径。红测复现未知有限域，绿测逐一核对八种输入的位宽和全一数据。较早的重型诊断被限时中止，原因定位采用随后完成的轻量诊断。 [红测](../../.worktree/isla-value-split51-20261201/output/r2/red-origin.log) · [绿测](../../.worktree/isla-value-split51-20261201/output/r2/green-origin.log) · [定位日志](../../.worktree/isla-value-split51-20261201/output/r2/diag-origin/RIVVTYPE/candidate.log.gz)

### 区域内的共同续接

新增场景在取引用之后、离开区域之前调用 `read_selected`。此前 8 个合并格的逐输入寄存器读写正确，但每格进入函数 2 次。现在普通向量读取在确认原始下标合法后，用候选下标守卫保存选中的值，解引用操作复用已求值的参数，只在实际读取处选择寄存器。新场景与原有下标、提前返回组合场景的 36 格均通过。新场景的 4 个关闭合并格保留 3 条路径，8 个合并格各走 1 条路径、进入读者 1 次。 [红测](../../.worktree/isla-value-split51-20261201/output/r2/index-red.log) · [逐输入验收](../../.worktree/isla-value-split51-20261201/output/r2/index-green/results.json)

以 `isarch@93ea3c22` 和合作分支的 `6c6bc00f` 为共同基点。单独移植记录读取的补丁补上了缺失的事件，组合场景仍有一次状态汇合失败，因此采用合作方同时含终止臂处理与读事件修复的完整版本。其上二轮实现依次为 `e76f7b3c`、`21d18d80`、`e81ac328`、`b49442c3`、`10f95c05` 和 `0c6c78ab`。中间集成矩阵共 2,244 格全部 PASS，但沿用了上一轮已改动的旧前缀场景期望。为遵守本轮“不得改期望”，`e9ea1f6b` 已恢复该场景在主线上的原始 .sail 与 .shape。原期望要求格式化触发一次 UnknownDeferredMode 并保留两条路径，而 M6 要求符号格式化且不拒绝。最终矩阵按主线原期望计数，交由 Claude 裁定。 [中间矩阵](../../.worktree/isla-value-split51-20261201/output/r2/integration-grid.log)

### 主线验收更新与格式化边界

已将分支 rebase 到 `isarch@82823b60`，共享运行器与场景提交仍为祖先。分支复用主线的读、寄存器与抽象调用多重集合检查，以及同字节地址内的写序检查。场景目录中已无 `ordered_memory_events` 或 `expect_native_checks` 字段。新增的下标回归同时提供了开启与关闭合并时的守卫形状。正式 M5、M6、组合场景的输入、输出、形状及事件期望均保留主线版本，去掉的登记只涉及原先待实现的能力。

在 Sail 解释器中复核 `bits_str(0b01)`、`bits_str(0xAB)` 及 129 位全一输入，分别得到 `0b01`、`0xAB` 及保留全部 129 位的二进制串。空位串是 `0x`。原实现借用了 SMT 位串的显示规则，在字母大小写和 129 位特例上仍有差异。已在具体渲染、符号谓词和拼接编码中统一。新增回归先复现了小写字母错误；随后 129 位拼接比较还暴露了栈溢出，已让每步的字节累积量形成独立定义。编译器内部原有两处位串单测使用 SMT 显示作期望，现按解释器的完整位串核对。这两项属于 Rust 单测，正式 Sail 场景的期望未作修改。另保留原有机器整数 hex_str 的补码表示契约，本次修复针对 bits_str。 [Sail 原始结果](../../.worktree/isla-value-split51-20261201/output/r2/bits-format-sail.log) · [空串与整数对照](../../.worktree/isla-value-split51-20261201/output/r2/num-format-sail.log) · [红测](../../.worktree/isla-value-split51-20261201/output/r2/format-red.log)

新基点上的实现提交依次为 `302c4f9d`（寄存器原始下标）、`4230fb2e`（符号位下标）、`224cf206`（路径内的填充容量）、`04e3076b`（向量寄存器布局）、`bbfa9fb5`（小字段容量）、`8dd59b30`（共享下标续接）和 `ee84a0ef`（Sail 位串格式）。`954ec2cd` 恢复旧前缀场景的主线期望。

`ee84a0ef` 的库测试按缺省并发运行 `cargo test -p isla-lib -- --skip i128_to_i64`，1,639 项库单测通过、0 项失败、28 项忽略、3 项按指定命令过滤，集成与文档测试通过。小写／大写、129 位和长拼接比较的新回归均在这次运行中通过。 [完整输出](../../.worktree/isla-value-split51-20261201/output/r2/delivery-lib.log)

最近的性能基点 `93ea3c22` 与中间候选 `10f95c05` 已完成十组同机对照，均有最终拒绝统计。两条 CSR 的 UnknownDeferredMode、UnknownFiniteDomain 均已降到零。RIVVTYPE 的 RetryOperand 为 336→0、UnknownFiniteDomain 为 12→0，余下 StateEffect 是 `init_masked_source` 中创建未定义值，另属效应处理。两条浮点指令均已通过 `read_vreg_extra`，随后到达掩码初始化和向量写入。冻结 SD、LOAD 在这次 600 秒档里，两侧均完成 5 个区域，逐区域步数一致。 [中间对照表](../../.worktree/isla-value-split51-20261201/output/r2/acceptance/comparison.md) · [完整统计](../../.worktree/isla-value-split51-20261201/output/r2/acceptance/summary.json)

配额故障有原始报错可核对：北京时间 09:09 的 Sail 插件构建在创建 Dune 的 `_build/log` 时收到 Disk quota exceeded，make 退出码为 2。该次构建与当时未生成汇总的矩阵均不计入 PASS。最后一次 property 构建使用当前工作树同一份 target 完成；后续八个矩阵分片均复用这两个位宽的 property。 [配额报错](../../.worktree/isla-value-split51-20261201/output/r2/plugin-quota-error.log.gz) · [最终 property 构建](../../.worktree/isla-value-split51-20261201/output/r2/delivery-property.log)

冻结 SD、LOAD 的程序／调度外限为 600／665 秒，其余八项为 120／165 秒。候选与 `82823b60` 分别从各自源码构建 release，每项的两侧由同一节点同时启动，各用 32 线程。最终批次首次启动因共享机负载超过 driver 的 35 秒启动窗口而在派发前结束。重跑仅将本次 driver 的 controller 启动等待放宽至 180 秒；所有实验的程序限时、外限、线程数和输入均与首次提交一致。此前已撤回的中间版本任务不参与最终对照。 [候选构建](../../.worktree/isla-value-split51-20261201/output/r2/delivery-release.log) · [基线构建](../../.worktree/isla-value-split51-20261201/output/r2/tests56-base.log) · [同机对照任务](../../.worktree/isla-value-split51-20261201/output/r2/delivery-perf/batch.json)

最终性能批次在本机运行时，scheduler 从任务原目录执行，两次冻结项与两条 CSR 在启动前因缺少任务输入链接退出 2。补齐任务清单中同一套输入后重新派发。VSXSEGTYPE、VLSEGTYPE、FVFMTYPE 的第一次同机对照触及调度外限，两侧均无最终统计。保留其压缩日志，按同一 IR、线程数和程序限时重跑；这些短项的调度外限放宽为 235 秒，覆盖共享机上的解释器初始化与收尾。没有把中途快照当成最终数据。

冻结 600 秒对照现已取回。SD 两侧各完成 5 个区域，步数依次为 229902、44505、46139、370034、1005510；LOAD 同为 5 个，依次为 229865、44103、44321、364022、1002634。两侧均到程序限时。SD 的实际耗时为 615.4→617.8 秒，LOAD 为 609.7→611.7 秒。该时间窗内进度相同，完整指令的完成时间未测到。RIVVTYPE 两侧均完成，耗时 81.3→93.6 秒；消除了 336 次操作数重试和 12 次未知有限域，实测耗时仍增加 12.3 秒。 [逐区域数据](../../.worktree/isla-value-split51-20261201/output/r2/delivery-perf/comparison.json)

### 新运行器全矩阵

在 `82823b60` 的运行器上，`ee84a0ef` 共 2,304 格。第一次使用默认 30 秒子命令外限，在当时的共享负载下有 285 格命令超时、40 格因此缺少关闭合并的基线。六片复验这 53 个场景，子命令外限 100 秒，636 格全部通过。汇总只替换第一轮未完成的 325 格。最终 2,296 PASS、8 FAIL。相对 tests-fix56 基线 2,280 格，2,096 个原 PASS 保持、148 个 XFAIL 和 28 个 FAIL 全部转 PASS，新增两个下标引用场景共 24 格均 PASS。相对 merge-tests53 的原始 2,172 格，1,936 个原 PASS 保持，188 个 XFAIL、40 个 FAIL 转 PASS，新增 132 格均 PASS。两份对照的 8 个 PASS→FAIL 均为上述旧前缀场景。它要求两组选路分别交付 1／0 条合并记录，实际四个输入共走一条路径，交付 2 条合并记录。 [tests-fix56 逐场景变化](../../.worktree/isla-value-split51-20261201/output/r2/delivery-grid/changes-tests-fix56.md) · [merge-tests53 逐场景变化](../../.worktree/isla-value-split51-20261201/output/r2/delivery-grid/changes-merge-tests53.md) · [超时复验](../../.worktree/isla-value-split51-20261201/output/r2/delivery-recheck.log)

分配的 10 个 M5／M6 场景共 120 格全部 PASS；组合场景和立即续接回归各 12 格全部 PASS。组合场景 4 个长跑合并格各只有 1 条正常路径，尾段执行 1 次，全部 16 种输入均按新判据核对。该场景头部关于路径数、守卫、尾段次数及拒绝原因的两个既有登记仍列为 XPASS。提交 `c3caaf2e` 删除了这两条登记，没有改动任何输入、路径形状、值、事件、调用次数或拒绝次数的期望。此提交只有 8 行测试元数据删除，受测 release 与 `ee84a0ef` 相同。 [正式逐格记录](../../.worktree/isla-value-split51-20261201/output/r2/delivery-grid/owned-cells.json)

清理登记后的 `c3caaf2e` 再次一次性跑完 192 个场景、8 个分片、2,304 格，B64 与 B129 共用先前构建的 property。为避开首轮的共享机启动延迟，逐命令外限 110 秒。本次直接汇总 2,296 PASS、8 FAIL，无命令超时、无 XFAIL、无待移除的能力登记；分配的 144 个正式、组合及新增续接格全部 PASS。对旧前缀场景另读这次运行的 12 组 path 文件，独立执行主线运行器的逐输入结果校验，每组四个输入均与原规格和关闭合并结果一致。原测试仍按其两组路径及合并记录要求记 FAIL。 [最终八片](../../.worktree/isla-value-split51-20261201/output/r2/confirm-grid.log) · [最终逐格结果](../../.worktree/isla-value-split51-20261201/output/r2/confirm-grid/results.json) · [负责场景](../../.worktree/isla-value-split51-20261201/output/r2/confirm-grid/owned-cells.json) · [前缀场景独立核对](../../.worktree/isla-value-split51-20261201/output/r2/confirm-grid/prefix-outcomes.json) · [分片原始记录压缩包](../../.worktree/isla-value-split51-20261201/output/r2/confirm-grid/shard-evidence.tar.gz)

### 82823b60 的完整同机对照

VSXSEGTYPE 与 FVFMTYPE 第一次放宽外限后运行到了收尾，基线和候选均因上次被中断的路径缓存目录已存在而退出。随后换到全新的任务目录，在相同节点同时运行各自的基线与候选，两项的四份最终拒绝统计均已取回。下表只取每项完成收尾的对照。程序限时以外的部分含初始化和收尾，表中耗时为秒。

| 指令 | 节点 | 基线→候选（秒） | 全部拒绝原因与计数 |
| --- | --- | --- | --- |
| CSRImm | public-Super-Server | 到限 133.3→完成 68.2 | UnknownDeferredMode 35810→0，UnknownFiniteDomain 319463→0，StateEffect 1353→1431，ProgramStopped 7576→0 |
| CSRReg | public-Super-Server | 到限 131.3→完成 59.8 | UnknownDeferredMode 35810→0，UnknownFiniteDomain 340461→0，StateEffect 1353→1431，ProgramStopped 7565→0 |
| VLSEGTYPE | public-Super-Server | 到限 130.0→到限 131.8 | UnknownFiniteDomain 32→32，IncompatibleState 19→19，ProgramStopped 148→162 |
| FVVTYPE | public-Super-Server | 到限 158.4→到限 153.3 | UnknownFiniteDomain 27→0，RetryOperand 0→191，ProgramStopped 141→71 |
| RIVVTYPE | public-Super-Server | 完成 81.3→完成 93.6 | UnknownFiniteDomain 12→0，RetryOperand 336→0，StateEffect 0→8 |
| AMO | public-Super-Server | 到限 123.7→到限 123.8 | ProgramStopped 298→308 |
| SD | public-Super-Server | 到限 615.4→到限 617.8 | ProgramStopped 6→3 |
| LOAD | public-Super-Server | 到限 609.7→到限 611.7 | ProgramStopped 3→14 |
| VSXSEGTYPE | public-Super-Server | 到限 131.2→到限 131.3 | UnknownFiniteDomain 32→32，RetryOperand 349→32，IncompatibleState 28→28，ProgramStopped 151→144 |
| FVFMTYPE | public-Super-Server | 到限 152.2→到限 124.4 | UnknownFiniteDomain 18→0，RetryOperand 462→199，ProgramStopped 22→27 |

[逐项对照](../../.worktree/isla-value-split51-20261201/output/r2/delivery-perf/verified-comparison.json) · [补跑压缩日志及退出码](../../.worktree/isla-value-split51-20261201/output/r2/clean-perf)

### 删除两个 SMT 优化开关后的复验

已把实现 rebase 到 `isarch@44d18864`，分支头为 `641be3d0`。唯一冲突在 `smt/finite_domain/arithmetic.rs` 的小字段容量证明入口。保留局部构建的算术图及其 `width_bounds` 模式，删除了旧的增量缓存参数；普通标量上界推导继续使用主线原模式。两项被移除的开关在源码检索中只出现于主线配置解析的“未知字段”负测；本分支场景和本轮十项性能探针的 TOML 均未使用这两个字段。已保留主线对 `coi-independent-assertion` 和 `loop-local-table-proof` 场景的更新。二轮功能提交现在依次为 `069b1533`、`fc687071`、`c3267045`、`41c59495`、`48ebc670`、`217e8e7b` 和 `a17d0544`。冻结对照继续使用 600 秒程序限时和 715 秒外限，另外八项为 120／235 秒。每项使用新目录和独立的基线／候选缓存。

### 44d18864 最终数据

缺省并发库测 1,634 项通过、0 项失败，28 项忽略、3 项按命令筛除。主线删除实现时一并移除了相应单测。 [库测试](../../.worktree/isla-value-split51-20261201/output/r2/latest-lib.log)

新基点八片共 2,304 格，2,296 PASS、8 FAIL。失败场景为 prefix-kept-after-midregion-failure（8 格）。 [逐格结果](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/results.json) · [从最初正式基线起的变化](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/changes-merge-tests53.md) · [与新运行器基线对照](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/changes-tests-fix56.md)

负责的正式 M5/M6、组合与新增立即续接回归共 144 格，144 格通过。 [逐格路径与调用次数](../../.worktree/isla-value-split51-20261201/output/r2/latest-grid/owned-cells.json)

在上述提交的 release 上，已取回 10/10 组两侧完整的最终拒绝统计。表中包括每项出现过的全部原因，未列原因在两侧均为零。 [原始运行与压缩日志](../../.worktree/isla-value-split51-20261201/output/r2/latest-perf) · [最终统计](../../.worktree/isla-value-split51-20261201/output/r2/latest-perf/summary.json)

| 指令 | 节点 | 基线→候选（秒） | 全部拒绝原因与计数 |
| --- | --- | --- | --- |
| CSRImm | public-Super-Server | 到限 199.9→到限 228.0 | UnknownDeferredMode 28026→0，UnknownFiniteDomain 136173→0，StateEffect 1256→1431，ProgramStopped 5023→0 |
| CSRReg | public-4090server | 到限 144.9→完成 99.2 | UnknownDeferredMode 32712→0，UnknownFiniteDomain 48800→0，StateEffect 1342→1431，ProgramStopped 5258→0 |
| VSXSEGTYPE | public-4090server | 到限 122.3→到限 122.9 | UnknownFiniteDomain 32→32，RetryOperand 226→32，IncompatibleState 11→12，ProgramStopped 110→93 |
| VLSEGTYPE | public-Super-Server | 到限 129.6→到限 129.3 | UnknownFiniteDomain 32→32，IncompatibleState 16→16，ProgramStopped 99→97 |
| FVFMTYPE | public-Super-Server | 到限 148.1→到限 140.7 | UnknownFiniteDomain 18→0，RetryOperand 457→198，ProgramStopped 40→42 |
| FVVTYPE | public-4090server | 到限 122.0→到限 121.9 | UnknownFiniteDomain 27→0，RetryOperand 0→234，ProgramStopped 43→136 |
| RIVVTYPE | public-Super-Server | 到限 129.6→到限 138.0 | UnknownFiniteDomain 12→0，RetryOperand 336→0，StateEffect 0→8 |
| AMO | public-Super-Server | 到限 128.0→到限 127.6 | ProgramStopped 253→260 |
| SD | public-Super-Server | 到限 631.8→到限 628.6 | ProgramStopped 3→3 |
| LOAD | public-Super-Server | 到限 627.5→到限 633.2 | ProgramStopped 4→8 |

SD 的 600 秒窗口内，基线／候选分别完成 5／5 个区域，步数按完成记录为 [229902, 44505, 46139, 370034, 1005510]／[229902, 44505, 46139, 370034, 1005510]。 [区域进度](../../.worktree/isla-value-split51-20261201/output/r2/latest-perf/comparison.json)

LOAD 的 600 秒窗口内，基线／候选分别完成 5／5 个区域，步数按完成记录为 [229865, 44103, 44321, 364022, 1002634]／[229865, 44103, 44321, 364022, 1002634]。 [区域进度](../../.worktree/isla-value-split51-20261201/output/r2/latest-perf/comparison.json)

在共享节点成对运行，实际耗时包含程序初始化和收尾。完整指令的耗时只对正常完成的项可比。

最新头的 RIVVTYPE 在 init_masked_source 的操作数重试 336→0，全部未知有限域 12→0，仍有 8 次创建未定义值的 StateEffect。FVFMTYPE、FVVTYPE 的未知有限域分别 18→0、27→0；两者均能通过 read_vreg_extra，后续掩码或向量写仍需重试，FVVTYPE 的 RetryOperand 为 0→234。SD、LOAD 均在限时内完成相同的五个区域，但未得到整条指令的完成时间。全部十对日志均有最终拒绝统计。
