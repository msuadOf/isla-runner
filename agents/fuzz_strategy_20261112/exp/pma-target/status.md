# PMA 与禁区状态

## 第1、2步当前状态（2026-11-15，已合入）

**PMA 第1、2步（2026-11-15，已合入）**：Isla `isarch@1205968e`，只保留 `[[pma_regions]]`，atomic／backing 为同表可选元数据；解析、编码和符号 size 初始化已归 RISC-V target。旧九段编码逐字段一致，44项定向、fmt、独立release及真实配置启动通过；审查修正通用枚举夹具的模型名残留及过时注释，无未关闭的合入阻塞。PMA 工作树已删除，其他工作树保留；第3–6步禁区与Sail模型缺口未实施，不push。[合入报告](impl-merge-1-result.md)。
