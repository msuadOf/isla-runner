# 基线回归核对

目标：区分PMP64提交统计差异、实验配置差异与新主线真实退化。只读源码与旧证据，执行新旧LOAD各一次。

A为fe2c9e08冻结构建；B为fc7cc763初始冻结构建，不启用构造子候选。原IR、平台表及符号域逐项一致；两侧显式预算8192、defer/lazy/witness和三项诊断开启。T32，4090单节点既有controller顺序执行；程序120秒、包装130秒、scheduler150秒，32GiB scope。保留原有环境设置。

统一用pmpCheck@76成功region_progress、region_commit和同attempt最大轮号交叉核对；同时检查region_iteration、fold与loop_call_return，并记录探针截断。比较range_subset返回查询、终态/分钟与RSS。明显退化才做30–60秒提交二分；单步30分钟无进展或RSS触线停止。

不修改源码/基础配置/模型，不做Git写操作；配置副本、任务、日志和分析仅写本目录。最终报告追加iter/result.md并同步摘要。
