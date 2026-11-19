# 调查：RISC-V 标准与香山对"原子（AMO/LR/SC）访问不支持原子的内存区域"和"非对齐访问落在设备/非缓存区域"的真实行为，并给出 Sail 侧该怎么补

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`、`agents/findings.md`（Sail 差异处理原则：不改已实现的标准行为；Sail 缺失的标准行为按标准补上；能配置就对齐 XiangShan；其余差异不屏蔽，靠 mismatch 过滤）、`exp/pma-target/design.md` 第 3、4 节、`agents/pathmerge_remote_20261110/xiangshan-platform-params.md`、`exp/physmap/result.md`。中文，先结论后细节，白话，别用晦涩词；用户不熟悉这些背景，要把"标准怎么说、香山怎么做、Sail 现在怎么做、差在哪"讲清楚。

## 背景
用户要根据 **RISC-V 标准文档**和**香山实际行为**来判断两件事，而不是凭配置假设：
1. **原子（atomic）**：香山 PMA 里每段有 atomic 属性（低端设备区 atomic=false，DRAM atomic=true）。对不支持原子的区域做 AMO/LR/SC 会怎样？Sail 的 PMA record 里 `atomic_support` 字段被注释掉，AMO 只检查 R&W，默认所有 AMO 都支持。该不该在 Sail 里补？怎么补？
2. **非对齐**：当前基础配置里多个设备区写成 `misaligned="no_fault"`，这是不是对的？标准与香山对"非对齐访问落在设备/不可缓存/MMIO 区域"到底怎么处理（产生 address-misaligned、access fault、还是硬件拆分成功）？要不要换成 `alignment_fault` 或别的？

## 任务（只做调查，不改任何生产代码/配置；不提交）
A. **标准**：依据 RISC-V 特权架构与非特权架构规范（可联网查官方 riscv-isa-manual 的 Physical Memory Attributes、Misaligned Atomicity Granule PMA、AMO/LR/SC 在不支持原子的 PMA 区域的异常规则、"misaligned loads/stores 在 I/O 区域"的说明、`Zama16b` 等相关扩展；Sail-RISC-V 源码注释里引用的章节也可作线索）。给出标准原文要点与出处（章节/版本），区分"规定必须"与"实现自行选择"。
B. **香山**：读当前源码（`difftest-xiangshan/xiangshan/src/main/scala/xiangshan/...`，LSU、`MisalignBuffer`、`PMA.scala`、`AtomicsUnit`、MMIO/uncache 路径、`LoadMisalignBuffer`/`StoreMisalignBuffer`、`Parameters.scala:197` 一带的非对齐开关），回答：(1) AMO/LR/SC 访问 atomic=false 区域，报什么异常（cause）、在哪一级检查、tval 是什么；(2) 非对齐 load/store 落在 MMIO/不可缓存/atomic 不支持区域：硬件拆分？报 cause 4/6（address misaligned）？报 access fault？跨页、跨 PMA 边界时呢；(3) DRAM（可缓存）区域非对齐的行为。每条给文件与行号。能用已有 emu 做最小实测时再补（本机、M 态 Bare、一次一个，不走 scheduler；结果写入证据），但**以读代码为主**，实测只作印证。
C. **Sail 现状**：读 `sail-riscv/model` 的 AMO/LR/SC、`check_misaligned`、`pmaCheck`、`pma.sail`，说明现在对上述场景的行为；对照标准与香山，列出差异表。
D. **建议**：(1) 原子：Sail 缺失的是标准行为吗？是的话给出最小补丁方案（`atomic_support` 字段与 AMO/LR/SC 检查位置、异常类别），说明对现有行为的影响，遵循"Sail 缺失的标准行为按标准补上"；方案只写不实施。(2) 非对齐：给出每类区域（DRAM、设备、不可缓存、空洞）应当配置的 `misaligned` 值及依据（标准／香山），哪些香山行为与标准留给实现选择、Sail 能否对齐；无法对齐的列为 mismatch 过滤规则。(3) 对 testcase 生成的含义（哪些输入需过滤或单独分类）。

## 边界
不改 Sail、IR、isla、配置、香山源码；不动 T1 目录与其他工作树；不提交；失败/未测如实标注；不过度钻牛角尖。

## 交付
`exp/pma-target/semantics.md`：顶部白话结论（原子：标准/香山/Sail 各是什么、该不该补；非对齐：各区域应配什么值、依据），然后差异表、证据与行号；在 `agents/fuzz_strategy_20261112/status.md` 局部追加一句摘要。
