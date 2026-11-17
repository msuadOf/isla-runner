# 全符号 LOAD / STORE 诊断计划

2026-11-14。执行范围以 [brief.md](brief.md) 为准，写入仅限本目录、新复制的 `.worktree/isla-fullsym-diag-20261114` 及全仓 findings 的追加事实。既有 dirty 内容保留，不做 Git 写操作。

目标是分别量化未能合并的分叉、合并内 SMT 成本、真实终态差异。沿用原 IR、default、T4、DAG-only，不加执行器内部限制，不做优化。

1. 读历史证据和当前源码，区分 v7/v11/v13；复制 fullsym13 为诊断树，排除 target。
2. 在诊断树加可选只读计数，记录普通 fork、区域合并结果、真实 SMT 查询及位置/规模/耗时；嵌套成本区分 inclusive 与 exclusive。
3. 从 E-cfg 各自单独放开指令、特权级+mstatus、satp ASID/根 PPN、PMP、CLINT。补充五维组合与全符号对照，明确其余配置差异。LOAD 主矩阵，STORE 做 E-cfg/全符号对照。
4. 每项外层预算 300 秒（≤20分钟），通过原 scheduler 提交并持续观察至全部结束；节点选择、等待和保护交给 scheduler。
5. 汇总热点、拒绝、耗时和可证明的终态界，写 result.md；实际未测/超时/阻塞如实标注。不用停止时路径数冒充全量。

协作边界：instrument 只写新树和 inputs/instrument-*、bin；source_diagnosis 只写 source-analysis.md 和 inputs/source-*；主 agent 写配置、调度声明、数据汇总与最终文档，检查写入冲突。单步30分钟无进展则停止该步并记录。

验证仅针对诊断增量的计数、格式与构建；不跑全库测试，不生成新 IR、不改模型语义。

## 本机T32接续（2026-11-14）

按 [brief-local.md](brief-local.md) 的用户一次性例外，本批改为本机前台、每项T32、同时最多2项、外层360秒。原300秒／T4／scheduler步骤仅描述上一轮，已被本批授权覆盖。复用只读诊断二进制与原配置、IR，不改语义，不重新构建；本地bench独立复制并替换线程数。执行前后记录uptime，全部进程本回合内等待退出，T4中止数据不纳入。

本批收尾：十项全部执行，6 complete／3外限124／1启动失败；问题1–5、(a)/(b)/(c)归因和排序已写入result.md。只做一次本批集中数据核对，未补跑性能实验；进程已全部结束。可复用事实追加至全仓findings，旧报告和T4中止结果保留适用版本。
