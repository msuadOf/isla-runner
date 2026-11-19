# 只读调查：r5 的 B0 臂里 `missing_trap` 分歧到底是什么

先读 `.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（corpus 术语、"只在 Rust isarch 内"）、`result-b0-r5-observations.md`。中文，先结论后细节，白话，多举具体例子。**只读：不改任何文件（除本任务的报告与 raw/mut-explore/ 下的数据），不跑 cargo/isarch，不提交 scheduler 任务，不为核对算哈希。**

## 背景
r5 的 B0 臂数据在 `raw/v3-r5/x-{load,store}-{42,314159}/`（先解开：每个目录是 fetch 得到的 tar.gz 已解到 `x-*`；每个 run 目录是 `.../run/B0-seed-*/`，里面 `certified.jsonl` 每行一个 mutant，含 `record`（变异内容）、`sample`（模型样本：pre/post_registers、pre_memory、result）、`fixed`（硬件对比：bucket、isla_cause、xs_cause、nemu_cause、mismatch.group_key.ptes、prestate_context））。

观察：LOAD 82/832、STORE 157/836 个 mutant 是 `xs!=expected / missing_trap`。Sail/Isla 模型期望访存异常（LOAD cause 5＝load access fault，STORE cause 7），但 XiangShan 硬件 xs_cause=0（没陷入）；LOAD 里 NEMU 也没陷入（nemu_cause=0，`isla_consistent_side: neither`），STORE 里不少 NEMU 与 Sail 一致（nemu_cause=7）而 XS 没陷入。这些分歧按父 entry 聚集（LOAD 6 个父 entry 的 13 个 mutant 全分歧；STORE 12 个），同时还有 LOAD 100 个、STORE 38 个 isla_cause=5/7 的 mutant 硬件是一致的（agree）。

## 要回答的问题
1. 区分特征：在 isla_cause=5/7 的 mutant 里，哪些输入特征把"硬件也陷入（agree）"和"硬件不陷入（missing_trap）"分开？按以下逐项统计：翻译后的物理地址所在区域（对照 `isla/configs/riscv64_xiangshan_fullsym.toml` 的 PMA 九段与 PMP）、访问宽度与对齐、PTE 各位（含 PBMT/NAPOT 等）与页表层级、特权级与 mstatus 的 MPRV/SUM/MXL、PMP 配置。给出表格和具体 mutant 例子（带 case 编号）。物理地址要自己用样本里的页表（pre_memory、satp）和指令（imm、rs1 的值）一步步算出来，写出算法，并在 3 个例子上手工核对。
2. 原因：Sail 模型里是哪条规则产生了这个 access fault（读 `sail-riscv/` 相关 Sail 源码，写出文件:行号）？XiangShan／NEMU 为什么不陷入（读 `difftest-xiangshan/` 下 NEMU 或 XiangShan RTL 相关源码，写出依据；找不到就如实写找不到）？
3. 是否已知：查 `agents/findings.md`、`docs/RESULTS.md`、`agents/*/status.md`、已有的 mismatch 过滤规则（known_rule），看是否已有同类结论（如 R-XS-001 等），写出现行入口。
4. 归类：这是 (a) Sail 模型与硬件的建模差异（应过滤或对齐配置）、(b) 疑似硬件 bug（NEMU 与 Sail 一致、XS 不一致的 STORE 例子特别要看）、(c) 测试用例构造问题。每一类给出证据和占比。不改标准行为，只给建议：怎么过滤、是否只生成用例而不严格比较异常结果。

## 交付
`raw/mut-explore/mismatch-report.md`：顶部白话结论（分歧是什么、规律是什么、归哪一类、建议），然后表格与例子。不要写成晦涩术语堆。
