# T2 fuzzing 策略：状态摘要

**2026-11-16 scheduler 指定节点已合入**：父仓库 `a14ed548`，队列项可写 `nodes:["preston"]`，无可用白名单节点则等待。13项新增及相关回归共74项通过；临时工作树／分支已删，未push。共享daemon未重启，下次重启生效。[交付记录](exp/sched-nodepin/result.md)。

**2026-11-14当前状态：通用合并已合入本地主线 `isarch@4c3557c4`，父gitlink同步；111项定向测试、fmt和release通过。** 第3d冻结候选LOAD45.98分钟／STORE17.15分钟均complete、各3/3 judge通过；3a LOAD触发32GiB RSS保护。跨节点不算纯加速比，基线STORE交叉judge未完成；3e继续使用原二进制，指定worktree保留，未push。此前各块“未提交”及短预算未完成是历史状态，当前以[合并报告](exp/fullsym-diag/impl-merge-3-result.md)为准。


2026-11-12：文献调研、多 agent 点子发散和 4 个小实验完成；方案为草案，待用户确认；没有改任何实现、没有提交 Git。

## 已完成

- 读论文：Drive 概览（81 篇）与 69 篇 PDF 副本（`papers/`，不入 Git）；两篇 SoK、Encarsia、CPCRFuzz、FCovFuzz、DRVFuzz 等做了关键章节核对。
- 评审与点子（`review/`、`ideas/`）：agy carbon（带 argon 子 agent）与 codex gpt-6-astra（带 gpt-6.1-sol 子 agent）各给出 11 和 10 个点子；另有两轮评审意见。
- 小实验（`exp/`，每个实验的 `result.md` 为准）：X4 离线审计完成；X1 批跑完成；X3 DUT 信号探针部分完成；X2 动态部分三轮因 Codex 连接中断未完成。

## 实验要点（限所测样本与版本）

- STORE 数据严重偏零，Sv48 LOAD corpus 取值集中；形态 A 很少改数据（X4）。
- 批跑约 3×（k=16），每槽边际约 0.86 s，不支持 ≥15×（X1）。
- HPM 可读且可复现，但类内无区分（样本每类最多 3 个）（X3）。
- 刀锋对 20/20 可解、几十毫秒，未验证价值（X4）。
- 分页回放已检 cause/tval/内存，通用 fault 入口只验 mepc（X2 静态）。

## 文件导航

- 方案草案：[plan.md](plan.md)
- 论文索引：[papers/README.md](papers/README.md)
- 评审：`review/out-astra.md`、`review/out-sol-verify.md`、`review/out-carbon.md`、`review/out-argon-table.md`
- 点子：`ideas/out-carbon-ideas.md`、`ideas/out-astra-ideas.md`
- 实验：`exp/common.md`（规则）、`exp/x1`–`exp/x4/result.md`

## 待用户决定

1. 第一阶段做什么：A 取值质量与刀锋对（便宜）、B 输入域与序列、还是并行。
2. X2 动态部分是否值得重跑（连接问题未解决）。
3. 是否把 Codex 允许开子 agent 这一做法写进 `AGENTS.md`（本次任务的临时放开，未改规则文件）。

**2026-11-15 PMA 第1、2步已合入**：`isarch@1205968e`，单一 `[[pma_regions]]` 与同表可选atomic／backing，PMA解析／编码归RISC-V target；旧九段逐字段一致，44项、fmt、release和真实启动通过。审查清理通用枚举夹具的模型名与过时注释；PMA工作树已删除，后续禁区和Sail缺口未实施，不push。此前候选待review说明仅指合入前，见[本轮报告](exp/pma-target/impl-merge-1-result.md)。

## 普通非对齐候选（2026-11-15，限定验收完成）

Sail `1c44b505`／Isla `83b66fd8`；严格 IR、30/30样本 judge 及区域策略单测通过。仅交付任务分支，不合并、不push。全符号长探索、跨页、PMP复合错误与硬件差分未测，既有全符号启动错误未修。见[交付](exp/pma-target/impl-misalign-result.md)。


**普通非对齐（2026-11-15，已合入）**：Sail bddb0d29／Isla 8799be8e，逆序提前翻译已修，32/32 judge；原子分支独立，旧冻结实验不改。[合入与IR影响](exp/pma-target/impl-misalign-merge-result.md)。
