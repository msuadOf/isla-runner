# 内存属性（PMA）与"禁区"的配置：调查现状并给出把 RISC-V 专属逻辑抽到 riscv target 的设计（只出设计，不实现）

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`、`isla/AGENTS.md`、`agents/findings.md`（尤其"Isla 通用＝对 Sail 模型通用"：PTE/MMU/特权/CSR 合法值/模型函数名等限制做成配置，不硬编码进 Isla）、`agents/pathmerge_remote_20261110/xiangshan-platform-params.md`、`fullsym-base-config.md`、`agents/fuzz_strategy_20261112/exp/physmap/result.md`、`isla/configs/riscv64_xiangshan_fullsym.toml`。中文，先结论后细节，白话。

## 用户的要求（2026-11-15）
1. **内存属性要全面考虑**：读/写/执行（R/W/X）、可缓存与否（uncache）、原子支持、非对齐行为等，不只是 ram/mmio/hole 三类。
2. 这类配置是 **RISC-V 平台专属**，相关逻辑最好**抽到 riscv target 里实现**，让逻辑更清楚；通用 Isla 库（isla-lib）不应带 RISC-V 专属解释。
3. **CLINT 暂不考虑**：配置为"禁区"——不是空洞，也不是设备区域，就是这一块地址不纳入考虑（求解/corpus/变异都不落进去）。以后再做设备专项。

## 任务（调查 + 设计；不改生产代码，不提交；用独立只读调查，必要时写小原型放 scratch）
1. 调查现状，给出文件与行号：`PmaRegionConfig`、`get_pma_regions`、attr 别名（ram/mmio/hole）、`zpma_regions` 编码写入、`memory_builder.rs`、`target.rs` 等。逐处指出哪些是 RISC-V 专属（硬编码 zpma_regions 名、IR 里的函数/寄存器名等），哪些是通用。当前 Isla 里 riscv target 有没有现成的承载位置（`isla/src/isarch/target.rs` 及相关）；若没有，建议放在哪个模块、如何注册。
2. 核对 Sail 侧 PMA 能表达哪些属性（`sail-riscv/model/sys/pma.sail`、`mem.sail` 等：readable/writable/executable/cacheable/coherent/atomic 类型/misaligned 行为/reservability 等），哪些香山 PMA 属性当前 Sail **无法表达**（例如 atomic 的细分、uncache 对访存语义的影响），分别列出——无法表达的列为"模型侧建议"，不改模型标准行为。
3. 设计：
   a. 配置格式（TOML）怎样一次性描述香山九段 PMA（R/W/X、cacheable、atomic、misaligned、设备/空洞），向后兼容现有 `[[pma_regions]]`（attr=ram/mmio/hole 的写法如何映射到新属性集）。
   b. 解析与编码代码放在哪里、与通用库的边界（接口形状），迁移步骤与风险（哪些现有测试、配置、缓存格式会受影响；是否影响 path cache 的 schema 或来源身份）。
   c. **禁区**的表达与实现（用户给了一个参考做法，需评估可行性，用户自己也不确定）：配置里用 assert/约束把某段物理地址范围声明为禁区（针对被访问的物理地址，作用于符号内存/地址），同时把 `plat_clint_size` 设为 0 去掉 Sail 的 CLINT 分支；符号执行走到相关分支时，因地址范围约束使条件 unsat 而被剪枝，DAG 里就不会出现这些路径。请核对：Isla 现有的内存区域/约束机制能否在不改 PTE 语义的前提下表达"物理地址不落入 [base,base+size)"；这个约束是否也覆盖页表遍历取 PTE 的物理地址；对路径合并和 DAG 大小的影响；它与"前态保持全符号"的口径关系（它约束的是翻译后的物理地址而非前态寄存器本身，但等价于限制 PTE 里的 PPN，需明确指出）。
   其余候选：配置里怎么写；以及在哪一层生效——候选：(i) 求解阶段加物理地址不落入的路径条件；(ii) 缓存生成不变，在 corpus 导出与变异环节过滤/拒绝；(iii) 把 CLINT 的 `plat_clint_size` 设 0 去掉 Sail 的 CLINT 分支（缩小 DAG）再配合 (ii)。比较各自对 DAG 大小、正确性（不得用约束改变 PTE 内容语义）、与路径合并的相容性，给出推荐。注意：用户说禁区"不是空洞也不是什么区域"，所以不能把它写成 PMA 的 hole（那会产生 access fault 路径并被纳入测试）。
   d. 对 testcase 层的含义：求解出的物理地址落在哪些属性的区域要过滤/特殊处理（结合 physmap 结论：DRAM 范围 `[0x80000000,0x80000000000)` 正常；设备区/空洞 DUT 与 NEMU 行为不一致、difftest 跳过）。
4. 给出分步实施计划（每步可独立验证、涉及文件、测试方式，TDD），并标明哪些需要用户或 Claude 拍板（列选项与推荐）。

## 边界
不改 Sail、IR、isla 源码；不动 T1 目录与其他工作树；不提交；失败/未测如实标注；不过度钻牛角尖。

## 交付
`exp/pma-target/design.md`：顶部白话结论（现状哪里不干净、推荐的设计一句话、需要拍板的点），然后细节；并在 `agents/fuzz_strategy_20261112/status.md` 局部追加一段摘要。
