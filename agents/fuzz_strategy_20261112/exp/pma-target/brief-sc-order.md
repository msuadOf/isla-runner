# 只读调查：SC 同时有"区域不允许"与"无 reservation"时，谁先报（香山 vs RISC-V 标准）

先读 `.claude/skills/use-codex/SKILL.md`、`semantics.md`（本目录，尤其 §3.2、§6）。中文，先结论后细节，白话，别堆术语。**只读：不改任何文件（除交付文件）、不跑 cargo/isarch、不留脱离进程。**

## 要回答的问题
一条 SC（`sc.w/sc.d`），同时满足：(A) 目标地址所在区域按 PMA 不允许原子访问（香山 `atomic=false`，或标准的 RsrvNone）；(B) 当前没有匹配的 reservation。此时：
1. **香山**：先查区域权限报 cause 7，还是先判 reservation 失败（x6=1、不报错）？查 `AtomicsUnit.scala`（状态机 s_pm、SC 无 reservation 的处理位置）、`MemBlock.scala`、`PMA.scala`；必要时 emu 跑一个最小探针（emu 与 NEMU 都看）。给出文件:行号和状态转移证据。
2. **RISC-V 标准手册**（已在 semantics.md 引用的 riscv-isa-manual 版本；unpriv 的 A/Zalrsc 章节与 priv 的 PMA 章节）：对 SC 失败与访问异常的先后，**标准是否规定了顺序？还是允许实现自选？** 逐字引用原文并给出处。尤其看：SC 失败时是否仍须做地址翻译和 PMA/PMP 检查、是否允许"SC 失败不报 access fault"。
3. **Sail 现状**（只读 `sail-riscv`）：SC 在 reservation 不匹配时，是否仍走权限检查（pmaCheck/PMP/翻译）？给 `文件:行号`。
4. 结论：三者是否一致？若标准允许两种顺序，写明我们的差分测试对"A+B 同时成立"的用例应如何处理（单列为实现自选差异 / 约束掉 / 以香山为准配置），并给推荐。

## 附带调查（同一份报告里）
5. Sail 里 reservation 现在怎么存、`match_reservation`/`cancel_reservation`/`load_reservation` 的调用点和参数（是否带地址、宽度）；Isla 里这些 const_primop 的接入位置。目标：给出把"reservation 有效位+地址"做成符号前态、并在 match 时与访问地址比较的最小改法清单（只列方案，不实施）。

## 交付
`sc-order-result.md`（本目录）：顶部白话结论（一段，含"标准是否规定顺序"的明确回答），然后证据。资源：单步 30 分钟无进展就停下并如实标注。
