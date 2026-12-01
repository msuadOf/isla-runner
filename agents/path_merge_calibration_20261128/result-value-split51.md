# 按值局部拆分与符号字符串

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
