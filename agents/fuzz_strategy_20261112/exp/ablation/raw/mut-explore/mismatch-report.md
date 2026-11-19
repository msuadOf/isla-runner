# missing_trap 分歧调查（Codex 只读，正文取自其回复；原回复因只读权限未能落盘，由 Claude 保存）

已完成只读统计、地址重算和源码核查。**主要分歧来自旧模型的平台配置：硬件可访问的 DRAM 被旧 PMA 表判为越界；另一部分来自低地址设备区的行为差异。现有证据不能把后者直接认定为新硬件 bug。**

当前会话只有读取权限，无法创建要求的 `raw/mut-explore/mismatch-report.md`。以下为报告正文；未修改文件、运行 cargo/isarch、提交 scheduler 任务或重算哈希。

**统计口径与结果**

读取四份 B0 `certified.jsonl`，共 1920 个 mutant。下文三方 cause 顺序均为 **Isla／XS／NEMU**。

| 运行 | mutant 数 | missing_trap | 其中双方硬件都不陷入 | 其中 NEMU 与 Isla 一致 |
|---|---:|---:|---:|---:|
| LOAD／314159 | 832 | 82 | 79 | 3 |
| LOAD／42 | 128 | 12 | 12 | 0 |
| STORE／314159 | 836 | 157 | 40 | 117 |
| STORE／42 | 124 | 24 | 7 | 17 |
| 合计 | 1920 | **275** | **138** | **137** |

原观察需要修正两点：

- LOAD／314159 并非全部 NEMU cause=0，其中 **3 个是 `(5,0,5)`**。
- STORE 另有 **238 个 `bucket=agree`、实际 `agree=false`** 的条目，三方为 `(0,0,7)`。它们不属于此次 missing_trap，但不能计作三方一致。原因是观察器更新了 `agree`，没有同步修改原 bucket，见 [observe.rs:267](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-20261114/src/isarch/fuzz/ablation/observe.rs:267)。

**物理地址能把本批 access fault 的一致与分歧完全分开。**

对全部 **434 个 Isla cause=5/7** 的 mutant，从指令、寄存器、satp 和 pre_memory 重新遍历页表：

| 重算后的地址范围 | LOAD missing | LOAD 三方一致 | STORE missing | STORE 三方一致 |
|---|---:|---:|---:|---:|
| 九段地图第0段：`[0,0x10000000)` | 1 | 0 | 134 | 0 |
| 第1段：`[0x10000000,0x20000000)` | 0 | 0 | 0 | 0 |
| 第2段：`[0x20000000,0x38020000)` | 0 | 0 | 0 | 0 |
| 第3段：`[0x38020000,0x38021000)` | 0 | 0 | 0 | 0 |
| 第4段：`[0x38021000,0x39002000)` | 0 | 0 | 0 | 0 |
| 第5段：`[0x39002000,0x3a000000)` | 0 | 0 | 0 | 0 |
| 第6段：`[0x3a000000,0x80000000)` | 2 | 0 | 0 | 0 |
| 第7段 DRAM：`[0x80000000,0x80000000000)` | 91 | 0 | 47 | 0 |
| 第8段：`[0x80000000000,2^48)` | 0 | 0 | 0 | 0 |
| 页表拼出的地址 ≥ `2^48` | 0 | 116 | 0 | 43 |

最后一行是**页表拼出的候选地址**，硬件会拒绝，不能称为成功翻译后的可用物理地址。

更关键的是：**1920 个样本携带的 PMA 都是旧三段表，而非当前香山九段表：**

| 样本中的区域 | 范围 | 属性 |
|---|---|---|
| RAM | `[0x80000000,0x100000000)` | RWX |
| 旧设备区 | `[0x02000000,0x04000000)` | RW、不可缓存 |
| ROM | `[0x1000,0x2000)` | 只读 |

所以 `0x100000000` 恰好已经越过旧模型 RAM 上界，却仍在香山和 NEMU 的实际 DRAM 内。这解释了全部 **138 个 `(5/7,0,0)`**。

其中 135 个访问恰好位于 `0x100000000`；另外三个分别位于 `0x3bc4745b8be`、`0x88000005a2`、`0x1f8800000b8`，同样在硬件 DRAM 内、旧模型 RAM 外。

**其他输入特征**

以下以简报主数据 314159 为口径；数组计数顺序写在字段名中。

| 特征 | LOAD missing，82 | LOAD agree，100 | STORE missing，157 | STORE agree，38 |
|---|---|---|---|---|
| 宽度 `[1,2,4,8]` 字节 | `[13,27,28,14]` | `[0,25,37,38]` | `[40,39,78,0]` | `[38,0,0,0]` |
| 地址对齐 | 全部对齐 | 全部对齐 | 全部对齐 | 全部对齐 |
| Sv39／Sv48 | 55／27 | 36／64 | 78／79 | 0／38 |
| 叶层级 `[0,1,2,3]` | `[28,13,41,0]` | `[24,13,24,39]` | `[39,39,53,26]` | `[13,0,12,13]` |
| User／Supervisor | 16／66 | 75／25 | 105／52 | 25／13 |
| SUM=1 | 74 | 62 | 107 | 23 |
| MXR=1 | 38 | 47 | 80 | 17 |
| 原输入 MPRV=1 | 0 | 0 | 0 | 0 |
| misa.MXL `[0,1,2,3]` | `[31,13,19,19]` | `[23,21,26,30]` | `[45,30,32,50]` | `[14,6,8,10]` |

MXL 位于 **misa**，不在 mstatus。这里统计的是模型样本里的值；testcase 没有原样恢复 misa，不能把它当作硬件实际 MXL。全部目标样本的 mstatus.SXL=2。

叶 PTE 各位中，以下为置1数量：

| 位 | LOAD missing | LOAD agree | STORE missing | STORE agree |
|---|---:|---:|---:|---:|
| V／R／X／A，各自 | 82 | 100 | 157 | 38 |
| W | 0 | 0 | 157 | 38 |
| U | 82 | 100 | 157 | 25 |
| G | 53 | 63 | 78 | 23 |
| D | 82 | 74 | 157 | 38 |
| RSW[0] | 43 | 50 | 83 | 26 |
| RSW[1] | 33 | 40 | 86 | 24 |

全部四份数据的 434 个目标样本均满足：

- PBMT=0、NAPOT=0，PTE[63:54] 全零。
- 非叶保留位、超级页 PPN 对齐、访问权限和所需 A/D 位没有发现违规。
- 页表读取地址完整存在于 pre_memory；没有靠补零恢复缺失 PTE。
- 275 个分歧的重算页表链与 `group_key.ptes` **逐项一致**。
- 已有汇编中的指令编码和页表初始化与样本一致，434 个均未发现不一致。

PMP 方面，任务指定的旧 [scenario.toml:75](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3d-evidence/inputs/scenario.toml:75) 配置 `sys_pmp_count=0`；候选支持用配置覆盖顶层 let，见 [init.rs:100](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-20261114/isla-lib/src/init.rs:100)。样本没有 PMP 数组字段。硬件骨架设置 `pmpaddr0=-1、pmpcfg0=0x1f`，提供全范围 RWX。**这批数据没有探索当前基础配置中符号化的 PMP64 输入域。**

**地址重算算法与三个手工核对**

每条指令先解码 imm、rs1 和宽度。`x0` 必须取架构值0，不能使用样本里名为 x0 的任意存储值。

```text
VA = (X[rs1] + sign_extend(imm12)) mod 2^64
root = satp.PPN << 12
Sv39 从 level=2 开始，Sv48 从 level=3 开始

PTE地址 = table + VPN[level] × 8
PTE = 按小端拼接 pre_memory 中连续8字节

非叶：table = PTE.PPN << 12，继续下一层
叶：
  先检查权限、保留位和超级页对齐
  PA = (PPN >> (9×level)) << (12+9×level)
       | VA的低(12+9×level)位
```

以下 case 是 JSONL 内的 `case`；括号内为磁盘目录编号。

1. **LOAD／314159，case 24（case-006206）：旧 RAM 上界造成分歧。**

   指令 `lh x31,0(x0)`，VA=0；satp=`0x8c27e000000bc223`，根表=`0xbc223000`。

   VPN[2]=0，因此读取 `0xbc223000`。八字节为：

   ```text
   fb 03 00 40 00 00 00 00 → PTE=0x400003fb
   ```

   它是 level2 叶，PPN=`0x100000`，超级页低位满足对齐，得到 **PA=`0x100000000`**。旧 PMA 无匹配，Isla 报5；硬件 DRAM 包含此地址，两边正常，三方为 **`(5,0,0)`**。

2. **STORE／314159，case 17（case-003489）：旧 CLINT 未实现偏移。**

   指令 `sw x0,2044(x0)`，VA=`0x7fc`；satp=`0x9fbca0000008f244`，Sv48 根表=`0x8f244000`。所有被使用的 VPN 均为0：

   ```text
   level3: [0x8f244000] = 0x2a0b6001 → 下一表 0xa82d8000
   level2: [0xa82d8000] = 0x27e2f201 → 下一表 0x9f8bc000
   level1: [0x9f8bc000] = 0x008000df → 叶 PPN=0x2000
   ```

   PA=`0x02000000 | 0x7fc`=`0x020007fc`，4字节对齐。

   它落入旧 Sail CLINT，偏移 `0x7fc` 没有实现，因此 Sail 报7。NEMU 在该地址也没有真实设备，报7；XS 正常退休。三方为 **`(7,0,7)`**。

   全部 **134 个同类 STORE** 都在旧 CLINT 范围内，且均为未实现偏移或不支持的访问宽度。

3. **LOAD／314159，case 7（case-006189）：三方一致的高 PPN 对照。**

   指令 `ld x31,-1392(x0)`，VA=`0xfffffffffffffa90`；根表=`0xb9eef000`，各层 VPN=511：

   ```text
   level2: [0xb9eefff8] = 0x22014e01 → 下一表 0x88053000
   level1: [0x88053ff8] = 0x2a822301 → 下一表 0xaa088000
   level0: [0xaa088ff8] = 0x360b26002838fb
   ```

   拼出的候选地址为 **`0xd82c9800a0ea90`**，超过48位物理地址范围；旧 PMA也无匹配。三方均报5，为 **`(5,5,5)`**。

另外三个 LOAD 设备区分歧是 case **135／504／615**，PA 分别为 `0x3f8`、`0x7ffff994`、`0x4000004c`，三方均为 `(5,0,5)`。

**Sail、NEMU 与 XS 的源码依据**

Sail 的异常来源有两条，不能全部归到 PTE 或 PMP：

- **旧 PMA 无匹配：** [mem.sail:82](/data1/baiyifan/workplace/isla-runner/sail-riscv/model/sys/mem.sail:82) 返回 access fault；区域匹配要求整个访问范围落在同一区间，见 [pma.sail:108](/data1/baiyifan/workplace/isla-runner/sail-riscv/model/sys/pma.sail:108)。
- **旧 CLINT 分发后拒绝偏移／宽度：** [mem.sail:286](/data1/baiyifan/workplace/isla-runner/sail-riscv/model/sys/mem.sail:286) 通过权限检查后进入 MMIO；[platform.sail:142](/data1/baiyifan/workplace/isla-runner/sail-riscv/model/sys/platform.sail:142) 只接纳列出的寄存器和宽度，其余在189行返回 `E_SAMO_Access_Fault`。冻结旧 IR 中保留了相应调用和源码位置。

XS 的当前源码：

- [SoC.scala:57](/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala:57) 定义48位物理地址和实际 DRAM 范围。
- 72行对应的 TOR 配置允许低地址区 RW。因此不能把低地址访问都解释为 PMP/PMA 拒绝。
- [SimMMIO.scala:72](/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/test/scala/top/SimMMIO.scala:72) 将无设备空洞接到 AXI4Error；后者返回零和 DECERR。
- 核内存在错误转异常逻辑，例如 [NewStoreQueue.scala:1113](/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/lsqueue/NewStoreQueue.scala:1113) 将 denied 转为 store access fault。

**本次没有定位 DECERR 为什么在这些实际运行中没有形成架构异常。** 因此不能宣称“XS 没实现错误处理”，也不能认定某个具体 RTL 模块有 bug。已有日志显示实际运行构建为 `3f20ac89e9`；没有采用 platform.json 中较旧的构建字段代替实际日志。

`difftest-xiangshan/` 下没有完整 NEMU 源码 checkout；采用已有 [NEMU 源码快照说明](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/physmap/raw/nemu-source/README.md)，对应 `513786c4`。其中：

- `include/memory/paddr.h:52` 按真实 RAM 范围判断地址。
- `src/memory/paddr.c:385` 对 RAM 正常读取；403–405行对没有真实设备的 MMIO 报读异常。
- 同文件597–599行对没有真实设备的 MMIO 报写异常。

这解释了 DRAM 上双方都成功、设备空洞上独立 NEMU 报5／7。源码快照不是对实际 so 全部源码的逐字认证。

**已有结论与过滤规则**

这是已有平台调查覆盖过的现象：

- [findings.md:2637](/data1/baiyifan/workplace/isla-runner/agents/findings.md:2637)：实际 DRAM 上界、低端 PMA 修订，以及“DUT 空洞正常退休、独立 NEMU 报5／7”。
- [物理地址调查报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/physmap/result.md)：具体地址、设备行为和源码依据。
- [RESULTS.md:1059](/data1/baiyifan/workplace/isla-runner/docs/RESULTS.md:1059)：该调查的版本与验证范围。

**275 个 missing_trap 均未命中 known_rule。** R-XS-001 要求 Isla／NEMU 期望 page fault、XS 报 access fault；本批却是 Isla 期望 access fault、XS cause=0，方向不同，不能复用该规则。现行判定入口为 [observe.rs:35](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-20261114/src/isarch/fuzz/ablation/observe.rs:35)。

原观察中“分歧完全由父 entry 决定”也需收窄。LOAD／314159 的 case **135、504、615、655**，STORE／314159 的 case **549**，都在原本其他 mutant 三方一致的父 entry 下改变了地址区域并出现分歧。**变异能改变分歧，但这些例子仍可由平台差异解释，不等于发现新 bug。**

**归类与建议**

以全部275个 missing_trap 为分母：

| 归类 | 数量／占比 | 结论 |
|---|---:|---|
| (a) 已确认的平台配置差异 | **138／50.18%** | 旧 RAM 范围过小 |
| 设备区差异，暂按(a)管理，保留(b)调查 | **137／49.82%** | 符合已有 XS／NEMU 空洞行为；RTL响应链未定位 |
| (b) 已确认的硬件 bug | **0** | 不能把上一行算成已确认 bug |
| (c) 已确认的用例构造错误 | **0** | 已有434份汇编的指令与页表核对未发现问题；不等于证明全部恢复逻辑无缺陷 |

建议保持标准异常行为，分开处理：

- **DRAM 138例：** 标记为平台配置不一致，退出严格三方正确性统计；后续对齐 PMA 后，用 judge 重新确认样本语义。不要直接修改旧样本的期望异常。
- **设备区137例：** 可保留生成和执行，单列为设备行为观察；在设备模型与响应规则对齐前，不严格比较三方异常结果。保留原始输入和三方结果，避免丢掉后续定位硬件问题的证据。
- **不要全局过滤 missing_trap，或只凭“NEMU与Sail一致”判硬件 bug。** 过滤应同时依据地址区域、旧 PMA／CLINT 配置和访问宽度。
- 后续统计以 `agree` 和三方结果为准，单独处理那238个 `bucket=agree、agree=false` 的 STORE。

交付文件的保存仍受当前只读权限阻塞；调查内容已在本回复完整给出。
