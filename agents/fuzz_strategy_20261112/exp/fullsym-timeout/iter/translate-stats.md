# 全符号 LOAD 的地址翻译路径统计

## 结论

- **PMP 64 项检查的出口已经收敛到 1 帧。** 当前 `isarch` 的 300 秒探针中，50 次已结束的 `pmpCheck@76` 全部成功，各向调用方交付 1 帧。其中 25 次有 `pt_walk` 调用祖先。一次这样的 PTE 检查仍要执行 **41,104 步，遇到 1,452 次双侧可继续的内层条件分支**。五分钟到限时，16 个 `translateAddr@102` 区域已经各执行约 8.1–9.3 万步，仍在途。10 个最后采样在 PMP 相关函数，另有 PMA、MMIO 和 PTE 合法性检查。主要重复发生在上游拆出的片段里。 [300 秒汇总](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json)
- **不合并的理论上界远大于实测工作量。** 按原 IR 保留的短路分支，单次 PMP 检查的宽松上界约为 `1.8×10^50`。五层分别乘这个因子的上界约为 `1.8×10^251`。再把 PMA、设备和 PTE 谓词按独立最坏情况乘入，下面定义的完整控制流包络约为 `8×10^360`。跨层共用 PMP 寄存器，失败也会提前返回，实际可行路径会少很多。
- **理想目标是每个固定页表宽度、每层至多 1 个继续帧，已经返回的结果另用 1 个带守卫的累积帧。** 同一个翻译调用在公共返回点可以交付 1 个带守卫的帧，前提是保留返回标签、原生位宽和按输入可投影的状态与事件。若暂时按模式和 `Ok/Err` 分开，配置所允许的 RV64 翻译粗分为至多 7 组。短测已经观察到局部达标，也观察到 `get_satp@31` 的 **2→2** 和 `pt_walk@157` 的 **3→2**。
- **先处理操作数重试与不同位宽的载荷（审计第 1、2 项），再处理页表返回载荷的初始化状态（第 4 项）。** 到限时还没有完整 LOAD DAG。新旧配置的入口行为不同，两个短窗用于定位执行形状。 [合并原则审计](merge-principle-audit.md#6-优先修复的十项及验收例)

## 1. 调用树和静态上界

Sail 工作区为 `8b454ed1`。测试使用早期归档的 `rv64d.ir`，沿用记录中的来源 SHA-256 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`。翻译主体在原 IR 里叫 `translateAddr`，其 `@13` 是 Bare 判定，`@102` 是虚拟地址符号扩展一致性判定。当前 Sail 将相应主体命名为 `translateAddrWithPBMT`，并在返回中带上 PBMT。以下 Sail 行号指当前源码，实测站点则按原 IR。IR 未重新生成。 [原 IR](../../cache/inputs/rv64d.ir#L58319) · [当前入口](../../../../../sail-riscv/model/sys/vmem.sail#L377)

```text
translateAddrWithPBMT (vmem.sail:377)
├─ effectivePrivilege → translationMode → satp_mode_width
│  ├─ Bare → 直接返回物理地址
│  ├─ 其他编码 → 模型错误
│  └─ Sv32 / Sv39 / Sv48 / Sv57 → 2 / 3 / 4 / 5 层
└─ 地址符合符号扩展规则 → translate (342)
   ├─ lookup_TLB 有命中 → translate_TLB_hit (234)
   │  └─ PTE 权限、A/D 更新判断 → Ok 或 Err，本配置关闭写回
   └─ lookup_TLB 未命中 → translate_TLB_miss (283)
      └─ pt_walk (72)，每层恰有一个 PTE 地址
         ├─ read_pte → mem_read_priv → mem_read_priv_meta
         │  └─ checked_mem_read → phys_access_check
         │     ├─ pmpCheck → 优先检查最多 64 项
         │     └─ pmaCheck → 匹配九段地图中的第一段或无匹配
         │     物理检查放行后 → RAM 或 mmio_read → CLINT / HTIF
         └─ PTE 失败则返回，合法非叶且还有下层则继续，
            合法叶检查权限与大页对齐后返回
```

| 决策位置 | 分支因子与约束 | 源码 |
| --- | --- | --- |
| SATP 模式和权限 | 通用映射有 4 种分页宽度，另有 Bare 与无效编码。RV64 配置固定 SXL=64，合法模式是 Bare、Sv39、Sv48、Sv57。M 态直接 Bare。模式各走自己的层数，路径上界相加。 | [effectivePrivilege](../../../../../sail-riscv/model/sys/sys_control.sail#L11) · [SXL](../../../../../sail-riscv/model/core/sys_regs.sail#L284) · [模式编码](../../../../../sail-riscv/model/core/types.sail#L367) · [模式转位宽](../../../../../sail-riscv/model/sys/vmem.sail#L335) |
| TLB | 64 槽按 VPN 低 6 位直接索引。固定下标后至多为空、表项不匹配、命中三个控制流结果，只有未命中走页表。初始 TLB 槽为空。即使将符号索引的 64 个候选计入，也只乘在翻译入口。 | [索引与初值](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L66) · [查找](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L115) · [命中和未命中](../../../../../sail-riscv/model/sys/vmem.sail#L234) |
| 页表层数与读宽 | `initial_level=1/2/3/4`，非叶才递减直到 0。Sv32 读 4 字节，其他读 8 字节。PTE 地址天然按该读宽对齐，读操作以 Supervisor 权限进行。原配置关闭 A/D 写回，LOAD 的 D 位不会触发更新。 | [初始层](../../../../../sail-riscv/model/sys/vmem.sail#L294) · [读宽与地址](../../../../../sail-riscv/model/sys/vmem.sail#L48) · [递归](../../../../../sail-riscv/model/sys/vmem.sail#L84) · [写回条件](../../../../../sail-riscv/model/sys/vmem.sail#L307) · [A/D 规则](../../../../../sail-riscv/model/sys/vmem_pte.sail#L193) |
| PTE 判定 | V、W/R、N、PBMT、软件保留位与扩展开关决定合法性。R/W/X 决定叶或非叶。G 传播到后态。合法叶还要过大页对齐、U/S/SUM 和 R/X/MXR。单层只有继续下探、成功返回、失败返回三类控制流出口，短路求值可在一类出口内形成多条路径。 | [无效与保留编码](../../../../../sail-riscv/model/sys/vmem_pte.sail#L68) · [权限](../../../../../sail-riscv/model/sys/vmem_pte.sail#L125) · [页表分支](../../../../../sail-riscv/model/sys/vmem.sail#L100) |
| PMP | 64 项按优先级查找，只有 `NoMatch` 进入下一项。OFF、倒序 TOR、区间不相交的 TOR 或 NAPOT 可以继续。部分覆盖直接拒绝，完整命中按 Load 权限允许或拒绝。grain=10 时 NA4 触发模型断言。32 个平台可写项限制 CSR 写入口，本次符号前态中扫描仍按 64 次上界计。 | [区间和 A 字段](../../../../../sail-riscv/model/pmp/pmp_control.sail#L39) · [优先级循环](../../../../../sail-riscv/model/pmp/pmp_control.sail#L99) · [地址寄存器读取](../../../../../sail-riscv/model/pmp/pmp_regs.sail#L70) · [写入限制](../../../../../sail-riscv/model/pmp/pmp_regs.sail#L135) |
| PMA、RAM、MMIO | 每次 PTE 读会执行 PMP 与 PMA，`phys_access_check` 先算两个结果再选错误优先级。PMA 是九段含空洞的固定地图，取第一个完整包含访问范围的段，或无匹配。放行后另按设备范围分流 RAM、CLINT 或 HTIF。CLINT 固定 4 字节最多 5 种成功偏移，固定 8 字节最多 3 种，各有失败出口。PMA 的 MMIO 属性与 Sail 的设备分派各有判定。 | [PMA 匹配](../../../../../sail-riscv/model/sys/pma.sail#L107) · [范围短路](../../../../../sail-riscv/model/core/range_util.sail#L12) · [权限与分派](../../../../../sail-riscv/model/sys/mem.sail#L169) · [设备分派](../../../../../sail-riscv/model/sys/platform.sail#L332) · [CLINT](../../../../../sail-riscv/model/sys/platform.sail#L72) · [HTIF](../../../../../sail-riscv/model/sys/platform.sail#L249) |

**上界算法。** 在一条无合并且满足前序守卫的路径中，给定 PMP 本项 A 字段就确定该项地址寄存器的读取方式。上一项 A 字段在此前扫描中已确定。对每项，OFF 有 1 种继续流，倒序 TOR 有 1 种，进入区间判定的 TOR 和 NAPOT 各有至多 2 种不相交的短路流，合计最多 6 种继续流。TOR/NAPOT 各最多有 2 种部分重叠流和 2 种完整命中后的权限流，共 8 种当场出口，再留 1 种给 NA4 断言。于是单次 PMP 最多 `6^64 + 9×(1+6+…+6^63) = 1.77×10^50`。只按语义类别合并不相交的两种短路写法时，继续因子为 4。原 IR 的 `pmpRangeMatch` 保留了两处分段求值，本报告采用 6。 [原 IR 区间与 PMP 检查](../../cache/inputs/rv64d.ir#L29182)

固定地图的每段范围谓词有 3 个可短路失败的子测试。每层 PMA 保守计 `1+3+…+3^9=29,524`。这已含全不匹配流，属性固定且 PTE 天然对齐，按 LOAD 权限选结果。RAM/MMIO 给 64 的宽松上限，覆盖 CLINT、HTIF 范围短路、固定宽度偏移和错误出口。PTE 后半段给 `2^48` 的宽松上限。原 IR 的 `pt_walk` 有 15 个非异常跳转，`pte_is_invalid` 10 个，保留编码 5 个，两处非叶检查各 2 个。权限代码里的访问类型匹配由 LOAD 决定，剩余跳转来自 U/S、SUM、R/X/MXR。额度还覆盖扩展条件、载荷标签和短路判断。 [原 IR PTE 规则](../../cache/inputs/rv64d.ir#L55798) · [原 IR 页表遍历](../../cache/inputs/rv64d.ir#L57226)

记每层上限 `K = 1.77×10^50 × 29,524 × 64 × 2^48 ≈ 9.43×10^70`。共同入口与出口另留 `2^20`，覆盖 MPRV、有效权限、SATP 编码、虚址检查、可能的 TLB 下标拆分和 A 位判断。把每种模式按最大层数计算，得到 `2^20 × (1+K²+K³+K⁴+K⁵) ≈ 7.83×10^360`。其中提前结束的流已被每层额度覆盖。这个数衡量按最坏独立分支相乘的空间。实际共享地址、PMP 配置和模式约束会剪掉大量组合，其中 Sv32 也应由 SXL 配置排除。它不能用来预测运行时间或可行路径数。

## 2. 原有长跑与探针

长跑 LOAD 的实际受测版本为 `4bb6a77b`，延后调用效应检查关闭。程序到限后退出，末次信号快照 `458` 有 **501,044 次结束、86 次在途，363 条正常但未经 SMT 认证的终态候选**。峰值 RSS 25.01 GiB。末次内存采样有 32 个活动任务、867 个待调度任务，队列与区域快照各自有采样年龄。真正 Z3 查询为 0，未发布完整 DAG。长跑原始日志没有 `merge_inflight` 逐实例行。256 条有回边的 `region_progress` 达到日志上限，其中 `translateAddr@13` 为 0 条。故长跑可确认累计站点成本，逐实例位置使用有在途快照的历史探针。 [长跑汇总](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/summary.json) · [原始日志](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log#L102267) · [提取结果](../../../../../.worktree/isla-translate-stats-20261119/artifacts/long-load-summary.json)

| 长跑站点 | 结束及结果 | 包含内层的线程墙钟合计 | 独占线程墙钟合计 |
| --- | ---: | ---: | ---: |
| `translateAddr@13` | 217 次 `state_effect`，成功 0 | 1.464 s | 1.464 s |
| `translateAddr@102` | 38 次 `state_effect`，成功 0 | 0.00095 s | 0.00095 s |
| `pmpCheck@76` | 312 次成功，其中 264 个为根区域，48 个嵌套 | 92,380.50 s | 8,089.38 s |
| `pmpCheck@79` | 20,332 次成功 | 14,508.72 s | 5,048.22 s |
| `matching_pma_bits_range@22` | 2,742 次成功 | 6,889.40 s | 641.98 s |
| `pt_walk@157` | 33 成功、44 `union_payload` | 29,701.58 s | 528.08 s |
| `pt_walk@210 / @226` | 各 33 成功、44 `union_payload` | 29,013.75 / 28,929.17 s | 52.27 / 1,090.17 s |
| `checked_mem_read@13` | 95 成功、131 `union_payload`、113 `retry_operand`、36 `smt_error` | 33,382.25 s | 10,340.80 s |
| `clint_load@38` | 83 成功、186 `union_payload`、225 `retry_operand` | 36,748.08 s | 35,918.69 s |

包含时间跨线程可超过程序墙钟，也会含表中其他站点的成本。判断谁自身耗时时用独占时间。长跑中 `state_effect` 预检用时短，重要影响是后续臂按普通分叉执行。独立调查把原 IR 的 `translateAddr@13` 传递摘要追到 `htif_store` 的打印。局部合并失败也可能保留分组继续，因此按结果标签数失败与实际任务回退数之间没有一一对应关系。 [长跑计时与拒绝键](../../../../../.worktree/isla-translate-stats-20261119/artifacts/long-load-summary.json) · [调用效应追踪](raw/state-effect-20261119/investigation.md#调用效应)

旧调用效应探针的 120 秒关闭侧在 `@13` 结束 47 次，全部是 `state_effect`。开启侧使翻译进入实际执行，120／300／600 秒的 `@13` 结束数均为 0，PMP 循环成功分别为 13／19／30，均来自内层。早期 45 次 SATP 位宽映射拒绝对应各 15 次 `@1/@6/@11` 的 I64 具体值差异。CLINT 零扩展单独定位到了 4／8 字节的动态长度。 [关闭侧汇总](../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-control-120s.json) · [开启侧五分钟汇总](../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-300s.json) · [位宽定义链](raw/state-effect-20261119/investigation.md#原始位宽定义链)

长跑的回边样本中，35 个带编号的 `pmpCheck` 调用共记录 1,972 次回边、2,048 次折叠。完整采到的单调用有 64 个回边、最多 63 次折叠，折叠每次为 2 个逻辑前沿，返回侧记录数曾到 39,458。131 条结束的 PMP 进度记录分成两组，19 个调用各 41,104 步及 1,452 个双侧可继续分支，112 个各 42,705 步及 1,517 个双侧可继续分支。264 条 `loop_call_return` 各有独立调用编号，该诊断只在相应路径上见过循环尝试时发出。记录数衡量累计守卫和合并历史，出口帧数另计。 [逐轮及结束记录](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log) · [循环采样计数](../../../../../.worktree/isla-translate-stats-20261119/artifacts/long-load-summary.json)

| T32 历史档 | `@13` 结束 / 在途 | 每个在途 `@13` 步数 / 待继续或汇合前沿 | `pmpCheck@76` 已结束成功 | `@13` 末次位置 |
| --- | ---: | ---: | ---: | --- |
| 声明撤销 600 s | 0 / 15 | 150,801–162,450 / 16–20 | 45，均嵌套 | 15 个均在 PMP 相关函数，12 个在汇合 |
| 有限域前缀复用 600 s | 0 / 15 | 129,542–133,814 / 12–18 | 37，均嵌套 | PMP 8、PMA/范围 6、物理检查 1，15 个均在汇合 |

历史实例的步数约相当于 **3.15–3.95 次**完整的 PTE PMP 检查，以 41,104 步为一个同口径单位，包含其他翻译工作。历史快照未对仍在途的 `@13` 保留累计分支计数和已关闭子区域的父链，45/37 次完成数属于全进程。五分钟声明撤销前的样本也可看到同一实例中的 `@13 → @102 → pmpCheck`，当时每个 `@13` 有 10–15 个前沿。GDB 单次快照中，保存点版 15 个执行线程里 8 个在有限域判定，复用前缀的早期候选 15 个线程里 7 个在表达式大小诊断、7 个在 Z3 化简、1 个在保存点提交。它们是站点解释和瞬时分布。 [声明撤销快照](../../../../../.worktree/isla-load-inflight-20261119/artifacts/savepoint-600/summary.json) · [五分钟快照](../../../../../.worktree/isla-load-inflight-20261119/artifacts/diagnostic-300/summary.json) · [前缀复用快照](../../../../../.worktree/isla-fd-prefix-20261119/artifacts/candidate-600/summary.json) · [历史 GDB](../../../../../.worktree/isla-load-inflight-20261119/artifacts/profile-savepoint/gdb.log) · [前缀索引 GDB](../../../../../.worktree/isla-fd-prefix-20261119/artifacts/profile-index/gdb.log)

## 3. 当前 isarch 的本机短探针

以启动时 `isarch@963cf729` 新建隔离工作树，在 `exp/translate-stats-20261119@abfc6bdf` 加只读诊断。现有 `progress` 加 detail 才输出，针对翻译、页表和 PMP 站点，补调用编号、PTE 的模式与层号、累计分支、到达片段和交付帧。调用实例取 Isla 的诊断编号，区域尝试取独立编号。同一个调用冻结分叉后可有多个区域尝试。短测复用最近的 `probe.toml`，启用延后调用效应、有限域、无 SMT，保持原 IR、前态、64 PMP 项，未固定 LOAD 指令位。保留逐路径上限 1,200 秒，外层先给 120／130 秒。首窗只有顶层 PTE PMP 检查完成，因此按简报继续到 300／310 秒，获得下层的计数后收尾。没有使用调度器或锁。 [构建日志](../../../../../.worktree/isla-translate-stats-20261119/artifacts/build.log) · [配置](../../../../../.worktree/isla-translate-stats-20261119/artifacts/probe.toml) · [运行脚本](../../../../../.worktree/isla-translate-stats-20261119/artifacts/run.sh) · [Z3 5.4 链接](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/linked.txt)

| 信号快照 | 墙钟 / 峰值 RSS / 退出 | 全部区域结束 / 在途 | `@13` 成功 / 操作数重试 / 在途 | `@102` 结束 / 在途 | PMP @76 结束成功 | 正常终态候选 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 120 s，快照 7 | 121.97 s / 2.47 GiB / 124 | 66,343 / 149 | 6 / 45 / 3 | 0 / 17 | 32 | 18 |
| 300 s，快照 18 | 302.17 s / 3.40 GiB / 124 | 95,198 / 171 | 12 / 46 / 0 | 0 / 16 | 50 | 18 |

表内均以末次信号快照为准。120 秒信号快照中的操作数重试数为 45。两轮真实 Z3 查询均为 0。两轮 124 为程序窗口到限，18 个终态候选均未经 SMT 认证。未生成完整 DAG。 [120 秒命令与测量](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-120/) · [300 秒命令与测量](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/)

### 实例分叉和前沿

| 300 秒窗口中的观察 | 步数与分支 | 前沿或交付 |
| --- | --- | --- |
| `@13` 12 次结束成功，12 个调用编号 | 每次 242 步、8 个双侧可继续的内层条件分支、8 个结束子区域。无 PTE PMP 调用归属到这批成功区域。 | 每次共 37 个到达片段进入 19 次局部汇合，局部共产出 19 帧，区域出口交付 1 帧。 |
| `@13` 46 次操作数重试，46 个调用编号 | 每次 185 步、7 个双侧可继续的内层条件分支、7 个结束子区域。 | 每次已有 24 个片段进入 12 次局部汇合，产生 12 帧。整次区域拒绝，退出没有交付帧。 |
| `@102` 16 次在途，7 个调用编号 | 每次 81,469–92,718 步、2,814–3,157 个双侧可继续的内层条件分支。每次按日志能串起 356–398 个已结束子尝试、1–2 次已成功的 PTE PMP 检查。 | 每次 4–11 个待继续或汇合前沿。13 个最后采样在汇合，2 个在指令执行，1 个在折叠出口。 |
| `@102` 尝试 3482，调用 1744 | 92,718 步，3,157 个内层分支，已串起 395 个成功子尝试。PMP 调用 3428、59943 已结束，分别属于 Sv57 第 4、3 层。 | 留 11 个前沿。Sv57 第 2 层的 PMP 调用 111732 仍在途，最后采样在 `pmpReadAddrReg@98`。 |

`@13` 和 `@102` 的结果描述 IR 区域。当前配置下部分调用在 `@13` 结束或重试后，沿同一调用衍生出 `@102` 工作。以调用 1744 为例，按结束的 2 次 PMP 检查和一个仍在途的检查直接核对重复执行。每个 `@102` 尝试的步数约为 **1.98–2.26 次**完整 PTE PMP 检查。也可把单次区域内部的二分决策记成 `1+B` 个分支扩张工作单位，此处约 **2,815–3,158**，其中 B 为执行器判断双侧可继续的内层条件跳转次数。这个计数不含尝试自身的入口分支和未走普通条件跳转的候选拆分。它会计入随后汇合或回滚的工作，不能作为可行路径或交付帧的总数。活动位置和步数为协作采样，当前档最大样本年龄 8.35 秒。 [逐实例计数](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json) · [提取口径](../../../../../.worktree/isla-translate-stats-20261119/artifacts/summarize.py)

120 秒末的 3 个在途 `@13` 各有 57–175 步、4–7 个内层分支、3–4 个前沿。17 个在途 `@102` 分属 5 个调用编号，各有 32,830–58,539 步、1,145–2,006 个内层分支、3–10 个前沿。到 300 秒末，16 个在途 `@102` 的当前位置分布为 `pmpReadAddrReg` 3、`pmpMatchAddr` 2、`pmpCheck` 2、`pmpRangeMatch` 2、PMP 模式映射 1、`pmaCheck` 2、`mem_read_priv_meta`／`pte_is_invalid`／`mmio_read`／`sail_ones` 各 1。 [120 秒快照](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-120/summary.json) · [300 秒快照](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json)

### 各层与实际汇合结果

表中 `成功 / 在途` 计 `pmpCheck@76` 的区域尝试。第 0 层为最深一级。两次短跑独立，数值不相加。PTE 模式和层号取最近的 `pt_walk` 现场，纯无 SMT 的候选也计入。具体 SXL=64 只允许 Sv39/48/57 分页，因此观测到的 Sv32 表示未经认证的执行片段，无法由此确认合法前态可达。

| 模式与层 | 120 s 成功 / 在途 | 300 s 成功 / 在途 | 300 s 已结束的包含线程墙钟合计 |
| --- | ---: | ---: | ---: |
| Sv32 第 1 层 | 2 / 2 | 3 / 0 | 138.04 s |
| Sv32 第 0 层 | 0 / 2 | 3 / 0 | 453.17 s |
| Sv39 第 2 层 | 2 / 2 | 3 / 0 | 121.79 s |
| Sv39 第 1 层 | 0 / 2 | 1 / 2 | 174.38 s |
| Sv39 第 0 层 | 0 / 0 | 0 / 1 | — |
| Sv48 第 3 层 | 2 / 2 | 3 / 0 | 133.58 s |
| Sv48 第 2 层 | 0 / 2 | 1 / 2 | 189.46 s |
| Sv48 第 1、0 层 | 0 / 0 | 0 / 0 | — |
| Sv57 第 4 层 | 2 / 3 | 7 / 0 | 319.27 s |
| Sv57 第 3 层 | 0 / 2 | 4 / 3 | 727.21 s |
| Sv57 第 2 层 | 0 / 0 | 0 / 2 | — |
| Sv57 第 1、0 层 | 0 / 0 | 0 / 0 | — |
| 有 PTE 祖先合计 | 8 / 17 | 25 / 10 | 2,256.93 s |
| 无 PTE 祖先 | 24 / 0 | 25 / 6 | 1,344.35 s |

300 秒档每次完成的 PTE PMP 用时 32.82–189.46 秒，每次 41,104 步、1,452 个双侧可继续内层分支。其余 25 次每次 42,705 步、1,517 个分支。50 次中间共观察到 150 个到达片段、100 帧局部汇合输出，最终是 50 次各交付 1 帧。这里的 150→100 涉及两次可观测的局部汇合，每个区域的最终交付单独计。局部汇合的输入和输出会被下一个汇合重复计入，循环前缀折叠另外由 `loop_iteration_fold` 记录。 [PMP 逐调用与逐层汇总](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json) · [原始日志](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/raw.log)

| 300 秒关键站点 | 已结束统计 | 交付或受阻 |
| --- | --- | --- |
| `satp_mode_width_forwards@1` | 整进程 65 次成功。58 次可直接挂到 `@13` | 58 次均 2→1。当前缺省具体值合并已能合并模式到位宽的 I64 映射。 |
| `get_satp@31` | `@13` 下 58 次 `incompatible_state` | 每次 2→2，返回位宽 BV32/BV64。遇必须具体化的消费处，`@13` 还会退出为 `retry_operand`。 |
| `pt_walk@157` | 1 次成功约 6.65 s，1 次 `union_payload` 约 204.03 s | Sv32 第 0 层 2→1，第 1 层 3→2。后者 `Ok.ppn` 形态无法完整汇合，两个组仍继续。其他模式在该站点当前只有在途。 |
| `pmpCheck@76` | 50 次成功，包含 3,601.28 s、独占 854.76 s | 每次交付 1 帧。后续需减少单次 64 轮内部工作以及上游重复进来的次数。 |
| `matching_pma_bits_range@22` | 444 次成功，包含 186.06 s、独占 23.15 s | PMA 向下逐段判定。站点计时覆盖整进程。 |
| `checked_mem_read@13` | 31 成功、6 `union_payload`、20 `retry_operand` | 20 次重试共包含 1,882.93 s，独占约 0.11 s。 |
| `clint_load@38` | 23 成功、6 `union_payload`、20 `retry_operand` | 20 次重试共独占 1,880.99 s。含设备偏移判定或操作数处理的区间在这里消耗大量时间。 |

区分 `retry_operand` 与 `union_payload` 两类证据。前者表示需要在消费处重试，后者来自汇合时的载荷形态冲突。末次快照记录 148 次 `width_mismatch`、116 次 `local_join_rejected`、16 次 `init_mismatch`。其中 58 次位宽不匹配是 `get_satp@31` 的 BV32/BV64。CLINT、MMIO 和 `checked_mem_read` 也有 `Ok` 内层载荷的位宽冲突。长跑对应全局为 2,733、1,854、446 次，另有 806 次 `concrete_required`。后两档的路径与时耗不能用来单独归因给其中一个提交。 [300 秒拒绝键和计时](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json) · [长跑拒绝键](../../../../../.worktree/isla-translate-stats-20261119/artifacts/long-load-summary.json) · [载荷形态追踪](merge-principle-audit.md#从汇总键追到槽和叶值)

### 区域深度

| 快照 | 深度 1 | 2–6 | 7–10 | 11–15 | 16–19 | 最大区域 / 调用 / 事务深度 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 旧长跑结束 | 5,178 | 438,073 | 48,817 | 9,020 | 42 | 19 / 26 / 36 |
| 当前 120 s | 394 | 52,329 | 12,919 | 850 | 0 | 15 / 23 / 29 |
| 当前 300 s | 461 | 60,676 | 33,138 | 1,094 | 0 | 15 / 24 / 29 |

深度表统计整进程开始过的区域尝试，包含在途与准入拒绝。300 秒档的 95,369 次尝试中，63.6% 在深度 2–6，34.7% 在 7–10。严格按 `@102` 祖先关系筛出的在途尝试可由逐实例快照查看。Sail 页表层号与执行器区域深度是两个量。 [长跑深度](../../../../../.worktree/isla-nosmt-long2-20261119/artifacts/load/raw.log#L102104) · [120 秒深度](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-120/summary.json) · [300 秒深度](../../../../../.worktree/isla-translate-stats-20261119/artifacts/load-300/summary.json)

## 4. 理想条数和修复顺序

| 汇合边界 | 理想保留数 | 依据 |
| --- | ---: | --- |
| 单次 PMP | 循环内 1 个继续帧加 1 个累计返回帧，函数出口 1 帧 | 第一个覆盖项决定返回，继续臂只包含前序均未命中。允许与拒绝可用同一个带标签的 option 表达。已有折叠证据为 2 个逻辑前沿，已完成 50 次全是 1 帧。 |
| 固定宽度的一层 PTE 读 | 1 个带守卫的 `Ok(pte)/Err(e)` | RAM、CLINT、HTIF 真正成功时返回同一请求宽度。读事件须保留各自地址、值、顺序和守卫。设备行为如果必须在外部执行，则保留其分流直到完成。 |
| 固定模式的 `pt_walk` | 每层最多 1 个向下继续帧和 1 个累计出口帧 | 只有合法非叶且 level>0 可以下探。不同输入产生的 PPN、全局位、错误标签及读取记录可随守卫选择。Sail 按 Sv39/48/57 共 12 个模式层节点；加上通用 Sv32 为 14 个。固定模式用 3、4 或 5 个层节点依次推进。 |
| 公共翻译出口 | 理想 1 帧，临时按模式与结果类别分开时上界 7 组 | Bare 直接 1 组，3 个合法分页模式各可分 `Ok`、带错误标签的 `Err` 两组。若也保留无 SMT 观测到的 Sv32 候选，则是 9 组。物理地址最终统一到架构宽度，返回标签和状态都可带守卫时可再汇成 1 帧。模型报错与未决前沿保留原类别与归属。 |

优先级按当前短测已观测的重复工作，而非旧配置的拒绝总数排序。 [合并原则审计](merge-principle-audit.md#6-优先修复的十项及验收例)

1. **第 1、2 项先做。** 在消费动态位宽的同一条指令内试完候选，合并带守卫的不同位宽值与 union 载荷。当前 `get_satp` 的 58 次 2→2 和 `@13` 的 46 次重试能复现，CLINT 重试的独占时间也值得核对。验收量看每个调用的 `@102` 尝试数、重复的各层 `pmpCheck@76` 次数，以及消费后的实际交付帧数。
2. **复核第 4 项后接第 6、9 项。** 用本轮实际的 3→2 检查主线缺省的局部 Poison 消除能否覆盖 `Ok.ppn`，其余活跃初始化状态仍要按输入保留。再让同一延续的片段汇合，并按 Sv57 第 4、3、2 层的实际调用分别检查退出和继续帧。
3. **第 7 项继续查实际效应位置和普通后继任务数。** 长跑 `@13` 的 217 次都在准入处结束，短测沿用已经开启的配置，相关快照中无 `state_effect`。延后普通调用摘要已在运行期间合入缺省。第 3、5 项也已有主线提交。第 8、10 项为真实设备效应、错误与未决前沿统一交付提供条件。

## 5. 验证与保留范围

发布模式构建使用 `cargo build --locked --release --bin isarch --features smt-thread-interrupt -j 6`，官方 `libz3.so.5.4`。`executor::stats::merge_timing::tests` 串行 2 项通过，涉及在途父子关系及片段到达和交付独立计数。格式检查与 `git diff --check` 通过。短测和构建均已退出。历史运行目录、配置和进程只读。诊断提交留在隔离分支，原始数据保存在隔离工作树，没有产品合并行为的改动或完整 DAG 的语义认证。 [定向测试](../../../../../.worktree/isla-translate-stats-20261119/artifacts/diagnostic-tests.log) · [诊断实现](../../../../../.worktree/isla-translate-stats-20261119/isla-lib/src/executor/stats/merge_timing.rs)

取证期间 `isarch` 继续前进至 `57557286`，其中 `48a4e12e` 合入恒值分支裁剪、延后调用效应、有限域和局部 Poison 消除的缺省变更。本轮冻结启动版本以保证 120 和 300 秒同口径。只读核对已合入候选 `17fb3953` 的另外一份五分钟日志，仍有 57 次 `get_satp@31` 异宽拒绝、39 次 `@13` 重试、9 次 `clint_load@38` 重试和 17 次 `@102` 在途。该日志没有 `pt_walk@157` 结束记录。上面的逐层及逐帧计数适用于冻结版本。 [缺省变更和配方](result.md#第二批路径合并缺省开启2026-11-19) · [候选快照提取](../../../../../.worktree/isla-translate-stats-20261119/artifacts/defaults-batch2-300-summary.json)
