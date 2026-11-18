# PMP judge 当前状态

**2026-11-17 归档说明**：以下是上一轮的结果。用户已撤销误入 Isla 分支的文档提交 c2c9e691，将分支恢复到 fef41037，并把文档／工具迁回 runner 主检出。本轮只在 runner 的 agents 下写文档和脚本；接续状态见 [小规模符号 PMP 差分](pmp-small-diff-status.md)。

2026-11-17：四份 TOR／NAPOT／跨界／锁定位具体前态已构造，覆盖 U/S/M。现有 fef41037 二进制的四项 T32、30 秒短测已全部收尾；每项探索 partial、接纳 0，不具备语义 PASS。judge 本身仅 12–21 毫秒，阻塞在探索未提供匹配完成路径；跨界 STORE 还存在拆分后不能命中 PartialMatch 的限制。不升级长跑、不遗留任务。

- [计划](pmp-judge-plan.md)
- [结果、命令、证据与继续验证所需前提](pmp-judge-result.md)
- [离线输入构造工具](prepare-pmp-inputs.py)

仅在独立分支交付；runner 共享状态由后续整合时摘录，避免修改简报禁止的工作树外文件。
