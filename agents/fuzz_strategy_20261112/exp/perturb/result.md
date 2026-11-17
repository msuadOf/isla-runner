# 本机 emu 耗时与变异敏感度结果（2026-11-13）

单例串行平均 **2.738 秒**（LOAD/STORE 各 30 例，共 60 例）；四并行 **76.3 cases/分钟**，按本批吞吐折算 **4,578 cases/小时**（200 个不同输入，157.267 秒）。emu 占单例总耗时 **88.8%**，是构建→硬件执行这一段的主要开销。能支持每小时数千例的本机 fuzz 循环；达不到每秒数十例。完整循环是否受 judge 限制，本轮没有同时测量。

全部 **330/330 次**执行通过；100 个父 corpus entry 各执行两次，**22,593 个计数器无一出现重复差异**（100 对）。保守确认并保留 **388 个脉冲计数器**，其中 **155 个**响应了至少一个 mutant，整向量响应 **93/100（93.0%）**。但保留的 **83 个 MMU 计数器只有 `ptw_ppn_af_count` 变化，响应 7/100**；其余变化主要在前端、执行和缓存通路。当前结果不能证明 PERF 能提供丰富的访存覆盖。

以下是按父 corpus entry 取值熵排序的前 20 个计数器，每项均有 100 个父项、100 个 mutant 配对；LOAD/STORE 各 50 对，A/B 各 51/49 对。熵越高，表示对本批不同父项的区分越细；它不等于新的硬件行为覆盖。完整名称、全部保留项及字段交叉表见 [counter-response.csv](counter-response.csv)。`FE` 是前端，`INT` 是整数执行数据通路；完整模块路径保存在 CSV。

| 排名 | 计数器 | 父项不同取值数 / 熵 bit（n=100） | 总响应（n=100） | A（n=51） | B（n=49） |
| --- | --- | --- | --- | --- | --- |
| 1 | `FE.bpu.abtb.banks_2: read` | 21 / 3.606 | 66/100（66.0%） | 35/51（68.6%） | 31/49（63.3%） |
| 2 | `INT: INT_ExuId4_src1_dataSource_imm` | 13 / 3.339 | 70/100（70.0%） | 44/51（86.3%） | 26/49（53.1%） |
| 3 | `INT: INT_ExuId2_src1_dataSource_imm` | 13 / 3.339 | 70/100（70.0%） | 41/51（80.4%） | 29/49（59.2%） |
| 4 | `INT: INT_ExuId8_src1_dataSource_imm` | 13 / 3.272 | 55/100（55.0%） | 35/51（68.6%） | 20/49（40.8%） |
| 5 | `INT: INT_ExuId8_src0_dataSource_forward` | 12 / 3.246 | 69/100（69.0%） | 38/51（74.5%） | 31/49（63.3%） |
| 6 | `INT: INT_ExuId6_src1_dataSource_imm` | 14 / 3.242 | 57/100（57.0%） | 34/51（66.7%） | 23/49（46.9%） |
| 7 | `INT: INT_ExuId7_src0_dataSource_forward` | 11 / 3.173 | 67/100（67.0%） | 35/51（68.6%） | 32/49（65.3%） |
| 8 | `INT: INT_ExuId0_src1_dataSource_imm` | 10 / 3.152 | 64/100（64.0%） | 34/51（66.7%） | 30/49（61.2%） |
| 9 | `FE.ftq: total_fetch` | 12 / 3.098 | 62/100（62.0%） | 36/51（70.6%） | 26/49（53.1%） |
| 10 | `INT: INT_ExuId7_src1_dataSource_imm` | 12 / 3.048 | 62/100（62.0%） | 32/51（62.7%） | 30/49（61.2%） |
| 11 | `FE.bpu.abtb.banks_1: read` | 17 / 3.022 | 63/100（63.0%） | 32/51（62.7%） | 31/49（63.3%） |
| 12 | `INT: INT_ExuId6_src0_dataSource_imm` | 9 / 2.892 | 71/100（71.0%） | 40/51（78.4%） | 31/49（63.3%） |
| 13 | `FE.ftq: 1fetch` | 11 / 2.853 | 67/100（67.0%） | 41/51（80.4%） | 26/49（53.1%） |
| 14 | `FE.bpu.abtb.banks_3: read` | 16 / 2.830 | 58/100（58.0%） | 29/51（56.9%） | 29/49（59.2%） |
| 15 | `INT: INT_ExuId0_src0_dataSource_forward` | 9 / 2.777 | 71/100（71.0%） | 39/51（76.5%） | 32/49（65.3%） |
| 16 | `INT: INT_ExuId6_src0_dataSource_forward` | 10 / 2.755 | 67/100（67.0%） | 38/51（74.5%） | 29/49（59.2%） |
| 17 | `FE.bpu.abtb.banks_0: read` | 14 / 2.688 | 71/100（71.0%） | 40/51（78.4%） | 31/49（63.3%） |
| 18 | `INT: INT_ExuId4_src0_dataSource_forward` | 10 / 2.670 | 76/100（76.0%） | 39/51（76.5%） | 37/49（75.5%） |
| 19 | `INT: INT_ExuId2_src0_dataSource_forward` | 7 / 2.659 | 65/100（65.0%） | 36/51（70.6%） | 29/49（59.2%） |
| 20 | `FE.icache.missUnit: enqPrefetchReq` | 9 / 2.639 | 36/100（36.0%） | 21/51（41.2%） | 15/49（30.6%） |

## 耗时构成

下表每种访问各含 15 个 corpus entry、15 个 mutant；wall time 包含 Rust L1 进程、GCC/链接、nm/objdump、emu、PERF 解析和日志压缩。

| 项目（秒，周期除外） | LOAD（n=30） | STORE（n=30） | 合计（n=60） |
| --- | --- | --- | --- |
| 单例总耗时均值 | 2.718 | 2.757 | 2.738 |
| Rust L1 与 ELF 构建均值 | 0.146 | 0.123 | 0.135 |
| emu 进程耗时均值 | 2.400 | 2.464 | 2.432 |
| 启动到首条指令提交均值 | 0.272 | 0.279 | 0.276 |
| 启动到预热完成均值（累计） | 2.125 | 2.176 | 2.150 |
| 启动到 GOOD TRAP 均值（累计） | 2.329 | 2.388 | 2.358 |
| 仿真总周期均值 | 2929.200 | 2914.400 | 2921.800 |

串行 60 例的平均构成：构建 0.135s → 启动到首条提交 0.276s → 初始化/预热 1.875s → 预热后到 GOOD TRAP 0.208s → 退出 0.074s → Python 解析、写表和压缩等 0.171s。最大头是初始化/预热阶段，占总耗时 68.5%；该阶段也包含仿真，并非单纯 emu 启动。预热 dump 的输出开销落在相邻计时段，不能单独拆出。

串行总耗时中位数 2.651s、P90 3.062s、范围 2.354–3.568s；总周期范围 2846–2974（均 n=60）。四并行的单例总耗时均值 3.121s、P90 3.948s，总周期范围 2795–2975（均 n=200）。吞吐按整个四并行批次实际 wall time 计算，含每例构建及结果处理，不是用单例时间除以四。

## 算子与字段变化的响应

这些算子是在解空间中重新取点，会同时改变多个字段。下表表示“包含该变化的 mutant 有多少出现计数变化”，不能解释成单字段因果；同一个 mutant 可以进入多行。保留计数器的完整响应率、LOAD/STORE 分组和 A/B×字段交叉分组均在 CSV。

| 分组 | 任一保留脉冲变化 | 发生响应的计数器数（共 388） | MMU 变化（共 83 个计数器） |
| --- | --- | --- | --- |
| A，同类 | 50/51（98.0%） | 154 | 2/51（3.9%） |
| B，邻类 | 43/49（87.8%） | 151 | 5/49（10.2%） |
| 页内偏移 | 60/63（95.2%） | 153 | 5/63（7.9%） |
| 指令宽度 | 未覆盖（n=0） | 0 | 未覆盖（n=0） |
| 叶 PTE 非 PPN 位 | 63/67（94.0%） | 155 | 5/67（7.5%） |
| 是否存在叶 PTE | 1/1（100.0%） | 27 | 0/1（0.0%） |
| 页表路径 PPN | 91/98（92.9%） | 155 | 7/98（7.1%） |
| 样本内存数据 | 12/12（100.0%） | 134 | 0/12（0.0%） |
| STORE 数据寄存器 | 45/49（91.8%） | 133 | 3/49（6.1%） |
| 虚拟页号 | 93/98（94.9%） | 155 | 7/98（7.1%） |
| 任一级 PTE 非 PPN 位 | 76/83（91.6%） | 155 | 5/83（6.0%） |

各字段分组响应率最高的两个具体事件如下；同样只表示伴随变化。

| 字段变化 | 计数器及响应率 |
| --- | --- |
| 页内偏移 | `INT: INT_ExuId4_src0_dataSource_forward` 55/63（87.3%）；`INT: INT_ExuId0_src1_dataSource_imm` 50/63（79.4%） |
| 指令宽度 | 未覆盖（n=0） |
| 叶 PTE 非 PPN 位 | `INT: INT_ExuId4_src0_dataSource_forward` 52/67（77.6%）；`INT: INT_ExuId4_src1_dataSource_imm` 50/67（74.6%） |
| 是否存在叶 PTE | `FE.bpu.abtb.banks_2: read` 1/1（100.0%）；`INT: INT_ExuId4_src1_dataSource_imm` 1/1（100.0%） |
| 页表路径 PPN | `INT: INT_ExuId4_src0_dataSource_forward` 75/98（76.5%）；`INT: INT_ExuId6_src0_dataSource_imm` 70/98（71.4%） |
| 样本内存数据 | `INT: INT_ExuId2_src1_dataSource_imm` 12/12（100.0%）；`INT: INT_ExuId8_src1_dataSource_imm` 12/12（100.0%） |
| STORE 数据寄存器 | `FE.bpu.abtb.banks_1: read` 40/49（81.6%）；`INT: INT_ExuId0_src0_dataSource_imm` 36/49（73.5%） |

`页内偏移` 取有效地址的低 12 位；宽度固定 8 字节，本批没有宽度变异。PPN 按页表遍历次序比较，路径长度改变也计入；叶 PTE 指实际遍历中 V=1 且 R/W/X 至少一位为 1 的项，只有父与 mutant 都有叶时才比较其非 PPN 位。无叶→有叶另列。`样本内存数据` 比较排除 PTE 字节后的输入字节，STORE 数据寄存器另列。字段证据见 [pair-fields.json](raw/pair-fields.json)。

MMU 唯一响应项为 `MEM.ptw.ptw.ptw: ptw_ppn_af_count`：LOAD 4/50、STORE 3/50；A 2/51、B 5/49。`llptw_in_count`、`llptw_mem_req_count`、`ptw_mem_req_count` 和 PageCache 的 `access` / `l1_hit` 均为 0/100 响应。MMU 子向量对 100 个父项具有一定区分度，但对这 100 个 mutant 的变化敏感度很低。

## 方法与证据

输入读取 `.worktree/isla-randfill-20261112/output/pathid-free-x1/` 的两个 corpus、`after/fuzz/` 与 `after-store/fuzz/`。每场景完整使用既有 50 个 mutant，父项均为该场景 corpus 的 sample_id 0–49；LOAD 为 A22/B28，STORE 为 A29/B21。父项映射核对 `mutations.jsonl` 的 input_id、path_signature、guard_vector，使用已有 `corpus-judged.jsonl` / `certified.jsonl` 中 guard_unique 与 post_unique 均为 true 的样本；本轮没有重新运行 judge。

首次准备时，直接把 corpus 导出行送给 L1，被其完整性检查拒绝，尚未启动 emu。随后改用已有 judge 完整输出，并逐项确认原 corpus 的 pre_registers、pre_memory、post_registers、post_memory、result 均一致；没有改标记绕过 L1。原失败见 [preflight-truncated.log](preflight-truncated.log)。该失败不计入 330 次 emu。

L1 使用 E2 的只读 `raw/l1-builder` 可执行文件，源码入口是 [l1_builder.rs](../e2/l1_builder.rs)，模块来自 `.worktree/isla-testcase-20261112` 的未提交实现。LOAD/STORE 使用相同物理区域与固定 Supervisor/mstatus 场景，指令域分别为 `0x0000b103` / `0x0020b023`。profile 的旧来源哈希不用于输入有效性判定；实际版本记录见 [provenance.json](raw/provenance.json)。

实际 XiangShan 为 `3f20ac89e9310aa36a4cbc29160bdf6f1a878671`，运行 banner 同样报告 `3f20ac89e9, dirty: 0`；生成模型 `threads()` 返回 4。GCC：`riscv64-unknown-elf-gcc (14.2.0+19) 14.2.0`。运行前可用内存约 212GiB、128 CPU、load average 约 19；没有 CPU 绑定。两场景合计 200 个不同输入，串行测其 60 个；四并行完整执行 200 个，再四并行补 70 个父项重复，总计 330 次。

warmup 沿用 E2：反汇编统计 `_start` 到 `payload_ins` 之前的指令数，加 `(初始化写入字数-1)×5` 条循环指令，再加 6 条 boot 指令。每例断言前缀只有初始化循环一个分支。emu 原生命令如下，`stdbuf` 只让 stdout 逐行输出，便于记录首条提交、预热和退出的时间；stderr 单独保存，避免 PERF 行交织。

```sh
stdbuf -oL -eL difftest-xiangshan/xiangshan/build/emu \
  -i <L1生成的program.elf> \
  --diff difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so \
  -C 100000 -W <逐例计算的N> --force-dump-result
```

每例限时 120 秒，要求退出码 0、唯一 GOOD TRAP 且地址等于 L1 的 good_trap_ins、出现 Warmup finished，两个 PERF dump 各有 22,593 项。只使用清零后的最终 dump；同模块同名计数器用出现次序保留。330 次均满足这些条件，没有超时。

全部 22,593 项均计算父/子变化次数，审计表见 [counter-semantics.json](raw/counter-semantics.json)。筛选保守处理：7,794 项名称含 cycle/latency/occupancy/histogram/stall 等，直接剔除；仅保留源码 `XSPerfAccumulate` 明确由 `.fire` 握手事件门控的累加，以及逐项追踪到 `io.resp.fire` 的 PageCache 事件。其余 14,411 项无法由此简化规则确认语义，单列为“未证实”，也排除，并不声称它们都是 level。通用名称有多个定义时须全部满足判据；PageCache 按模块路径匹配其自身定义。保留项共 388 个，其中 171 个在父项间取不同值、155 个有变异响应。

确定性逐父项比较两个完整向量：前 15 个/场景比较串行与四并行，其余 35 个/场景比较两次四并行。100/100 对的所有计数器都相等；因此本轮无需因不确定性剔除任何计数器。它只支持同二进制、同默认随机数种子 0、同一批输入的重复性，不证明跨种子或跨版本确定性。

信息量定义为父项计数取值的经验 Shannon 熵 `H=-Σ p(v)log2 p(v)`，样本数固定为 100。按熵降序、再按响应率降序排序。未合并完全相同的计数器，因此前 20 中存在冗余，不能把各项熵相加。

可复现入口（从仓库根运行）：

```sh
python3 agents/fuzz_strategy_20261112/exp/perturb/run.py
python3 agents/fuzz_strategy_20261112/exp/perturb/analyze.py
python3 agents/fuzz_strategy_20261112/exp/perturb/report.py
```

`run.py` 会复用已有逐例结果；本次吞吐来自没有缓存命中的首次 parallel4 批次。串行首例先做准备验证，随后串行调度读取其结果，故 serial-summary 的批次 wall 不含首例；报告的串行指标全部来自 60 份逐例实测时间。若要重新测量，应在本目录另建新输出目录，不拿复用缓存的时间算吞吐。原始 stdout、压缩 PERF stderr、L1 元数据、每例时间和命令均保留于 `raw/<phase>/<case>/`；总体进度与阶段 wall 见 [run.log](run.log)。

## 局限与实际含义

1. 吞吐是约 157 秒的实测批次折算每小时，包含每例两次 PERF dump 和日志处理；不是持续一小时压力实验，也不是关闭 PERF 时的性能。共享机器负载、文件缓存和无 CPU 绑定会影响 wall time。
2. 样本来自每场景最先被选作父项的 50 个 corpus entry，所有指令均为 ld/sd、固定宽度、固定 Supervisor；未覆盖完整 corpus，更没有对所有指令或所有页表形态取样。多字段共同变化，样本组也互相重叠，响应率仅为描述性统计，不能归因于单字段或比较算子的普遍优劣。
3. `-W` 按退休指令数触发，并不提供严格的单条指令微架构观测窗口。乱序执行可使目标访存在清零前已经发生部分事件；清零后仍含结果检查、内存检查及退出代码。此前初始化也会改变缓存/预测器。高熵 FE/INT 计数器可能主要区分骨架与检查路径，0 响应也不能证明目标访存的真实硬件行为相同。
4. 只保留已确认的事件脉冲，使结论稳妥但并不完备；83 个 MMU 项的低响应只适用于该筛选子集和当前窗口。其余 14,411 项是未确认，不是全无信息。报告没有把旧 E2 未完成结果当成功证据。
5. 判断完整 fuzz 的瓶颈还要同时测量 Rust 取点、judge 与执行的流水线。本轮可以确认：减少 GCC 开销最多省约 0.13 秒/例，而初始化/仿真占大头；保留当前独立 emu 进程方式时，本机四并行硬件执行预算约为每小时 4.6k 例。

本轮只写本实验目录；未修改 Rust 主线、E2、输入 corpus、scheduler、T1、其他工作树或 emu 源码，也未执行 Git 写操作。报告与脚本由 Codex 生成；没有提交上游 issue/PR。
