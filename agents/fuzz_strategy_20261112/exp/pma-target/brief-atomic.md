# 原子相关特性实施（独立分支，不合主线）

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`、`GIT.md`、`specs/ir-workflow.md`、`isla/AGENTS.md`、本目录 `semantics.md`（§2.3、§3.2、§5.1 的方案条目、§6）、`sc-order-result.md`、`design.md`、`impl-merge-1-result.md`。中文，先结论后细节，白话。

## 硬性要求（用户 2026-11-15）
- **独立分支、独立工作树 `.worktree/atomic-20261115`，只提交到该分支，不得 merge 进主线，不与其他特性混。** 涉及 `sail-riscv`（子模块）和 `isla`（子模块）两处，各开同名分支 `feat/atomic-20261115`；父仓库也在同名分支上更新 gitlink 与文档。按 `GIT.md` 处理子模块边界。用户之后手工 review。**不 push。**
- 起点：父仓库 master、Isla 当前主线（含 PMA 迁入 riscv target 的 `1205968e`），sail-riscv 为父仓库固定的提交。
- 不动 T1 运行目录、其他工作树、scheduler 实现；不触发全符号 clause 重跑。构建用单独 `CARGO_TARGET_DIR`。
- Isla 通用代码不得出现 RISC-V 具体名字；RISC-V 相关编码和配置放 `isla/src/isarch/target/riscv/`。遵循 `isla/AGENTS.md`（中文注释、TDD、cargo fmt、防御式编程）。Sail 差异原则：不改已实现的标准行为，只补缺失的标准行为。

## 实施内容（A→B→C，每块完成后各提交一次便于 review）
**A. Sail 原子权限（标准缺口补全）**
1. `sys/pma.sail` 恢复 `atomic_support : AtomicSupport`（沿用 `AMONone/AMOSwap/AMOLogical/AMOArithmetic`，Zacas 的 CAS 按标准另加），同步所有 PMA 构造、文本输出。
2. `sys/mem.sail` 的 `pmaCheck` 的 `Atomic(op,…)` 分支：保留 R/W 检查，再按 `op`/宽度检查是否在区域支持级别内；不支持报 cause 7（`E_SAMO_Access_Fault`）；必须在读取/设备副作用之前拦下，AMOCAS 比较失败也不能绕过。**无需扩展 MemoryAccessType。**
3. 修 SC：`vmem_write_addr` 的 reservation 匹配后写回路径不得丢 `StoreConditional`（匹配成功和失败两路都要经过带 SC 类型的权限检查，`reservability` 生效）；SC 在拆分前先查原始宽度自然对齐，不对齐报 6。不要仅凭 `con=true` 判 SC。
4. 旧平台兼容：未配置新字段时默认“支持其已启用的 AMO”，不得默认 AMONone。
5. Isla 侧：`target/riscv/pma.rs` 的配置解析与 IR 值编码加入 atomic_support（`[[pma_regions]]` 的 `atomic` 元数据映射：atomic=false→AMONone+RsrvNone；DRAM→AMOArithmetic+可 reserve；CAS 宽度不从 atomic=true 推断）。更新 `riscv64_xiangshan_fullsym.toml` 对应字段。
6. 按 `specs/ir-workflow.md` 重新生成 IR（严格流程，不自创），说明 IR 输出位置与来源提交。

**B. reservation 符号化**（背景：`ir.rs:1377` 把 extern 替换成 PrimopReset 并丢弃参数，故必须改模型并生成新 IR）
1. 在 Isla 用的顺序模型里用普通 Sail 函数替代 `load_reservation/match_reservation/cancel_reservation/valid_reservation` 四个 extern，增加 `reservation_valid : bool`、`reservation_addr`（物理地址位宽）状态；load 记地址并置有效，match 比较有效位和（按集合掩码处理的）地址，cancel 清有效，valid 读状态。其他后端的外部状态契约保持不变，不改 `sys_reservation.sail` 的外部接口声明方式，通过独立入口/配置选择。
2. 比较粒度：香山按 cache block（`MainPipe.scala:697–700` 的 `get_block_addr`）；集合大小做成配置，默认保守精确地址，香山配置设为 block。
3. 在 RISC-V target 的 `reg_list` 加入这两个状态，复用 `setup_pre_state` 的符号化、前态记录、样本导出和 judge；`[symbolic_registers]` 路径不支持 bool，需沿 target 现有机制处理。删除 TOML 里对应 `match_reservation/load_reservation/cancel_reservation` 的 const_primop 替代。
4. 验证：对单条 `sc.d`/`lr.d`/`amoadd.d` 的小规模探索（可用 isarch 的现有入口），确认 SC 三类路径（有效且地址匹配、无效、有效但地址不同）都出现，judge 能重放；RsrvNone / AMONone 区域报 cause 7/5；普通 DRAM 行为不变（旧 corpus entry 用 `--check-samples` 抽查若干条，不整体算哈希）。

**C. testcase 前置 LR**（若超出本轮合理范围，只写清缺口和方案，不硬做）
在 Rust `isarch` 的 testcase 生成里，被测指令为 SC 且前态 `reservation_valid=1` 时，在被测指令前插入对 `reservation_addr` 的 `lr`（宽度与被测 SC 一致），保证前置 LR 自身不 fault、到被测 SC 之前不被 trap。不改 Python。若 testcase 生成还没有前置指令机制，写出最小改法清单。

## 验收与范围
- 测试：每块先写失败测试；只跑相关单测和 `cargo fmt`；验证用最小集：swap-only 的 RW 区、AMONone 的 RW 区、普通 DRAM；LR/SC 的 RsrvNone；SC 两条 reservation 路径；非对齐 SC 报 6；CAS 比较失败也拒绝不支持区域。**不要过度测试**，不重跑全符号 clause。
- 已知不处理（单列在报告里）：非对齐原子访问的先后差异（香山提前报 4/6）、普通访存非对齐拆分前检查、PBMT=NC/IO 按映射区分。
- 单步 30 分钟无进展就停下并如实标注；不留脱离进程（`nohup/setsid/&`、自写等待脚本）；长任务（如 IR 生成）按 `ir-workflow.md` 在会话内等结果。

## 交付
`exp/pma-target/impl-atomic-result.md`：顶部白话结论（三块各做到哪、分支名与提交哈希、验证了什么、没验证什么、已知差异），再写细节与 review 重点。**不要 merge，不要 push。**
