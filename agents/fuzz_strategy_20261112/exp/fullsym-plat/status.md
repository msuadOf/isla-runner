# 全符号平台实验状态

2026-11-15 已按新版 [brief.md](brief.md) 完整执行并收尾：12项探索、2项有界导出、2项完整judge全部退出，本轮scope为空；不改源码、未作Git写操作。

- 基础配置LOAD／STORE：7323.804／7325.243秒，均外限124、无manifest；RSS采样峰值7.808／9.121GiB，OOM0。
- 旧fullsym LOAD／STORE：complete，6018.568／3271.145秒，区域计数与3d一致，各六份新正常终态代表完整judge通过（1009.589／631.414秒）。
- 仅开非对齐LOAD／STORE：5133.626／2503.394秒，终态查询单次60s超时导致冻结exec.rs:2010直接panic，均134、无manifest。
- PMP、九段PMA、CLINT各两项均外限124／无manifest，OOM0。PMP阶梯pmpCheck占LOAD／STORE已统计根成本76.31%／59.49%，是最大已定位新增求解热点；各步完整总耗时增量受超时／panic截断，未量出。

本批固定78a2f132及原低端PMA=hole；运行期间T1改为MMIO，不转署新配置。接手的四变体／2542计划与本轮新版brief不同，原稿保留于raw/inherited-plan.md；同目录V*是另一路记录，均保留，不混入本轮。终态查询panic处理、PMP优化及新版配置验证均不在本轮实施范围。

最终数据表、计时分布、根因top、墙钟、局限和T1摘要见 [result.md](result.md)；完整退出证明见 [final-check.json](raw/final-check.json)。
