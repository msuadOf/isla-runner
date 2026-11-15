# PMA 与禁区状态

## 第1、2步当前状态（2026-11-15，已合入）

**PMA 第1、2步（2026-11-15，已合入）**：Isla `isarch@1205968e`，只保留 `[[pma_regions]]`，atomic／backing 为同表可选元数据；解析、编码和符号 size 初始化已归 RISC-V target。旧九段编码逐字段一致，44项定向、fmt、独立release及真实配置启动通过；审查修正通用枚举夹具的模型名残留及过时注释，无未关闭的合入阻塞。PMA 工作树已删除，其他工作树保留；第3–6步禁区与Sail模型缺口未实施，不push。[合入报告](impl-merge-1-result.md)。

## 原子独立分支（2026-11-15，A／B 限定完成）

feat/atomic-20261115，模型f84f95a6、Islad0ff6033；PMA 原子等级、SC类型／对齐和reservation符号状态已实现，严格IR及10份新样本judge通过。旧分页corpus首条90秒未完成，不宣称旧corpus回归通过；未合主线、不push。C前置LR见后续缺口记录。[证据](atomic-b-evidence.md)。

原子 C 本轮按 brief 的可选边界交付缺口方案，未改生成器；三仓同名分支均保留，未合主线。完整 [交付](impl-atomic-result.md)。
