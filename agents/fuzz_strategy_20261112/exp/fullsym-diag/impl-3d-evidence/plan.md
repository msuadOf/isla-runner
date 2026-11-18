# 第3d块执行记录

目标：第3a与第3c各执行一次全符号LOAD、STORE，回答2小时内能否完整写出DAG。

范围：只读冻结的既有release；沿用fullsym IR和场景，不增加前态或指令约束。T32，default，path merging，DAG-only，双格式缓存，summary；程序预算120m、scheduler外限122m及原有30s清理。

步骤：验证四项command_task声明；用append_queue.py一次追加；每5–10分钟读取daemon状态并保存快照，等待四项最终结果；检查manifest及完整日志；仅对complete项做一次小规模judge抽样；汇总拒绝、fork、终态、RSS和同周期对照，不实现优化。

未决：节点由daemon分配，跨节点不作耗时直接比较。简报称preston暂不可用，实际daemon显示online且有既有任务，本轮不改共享节点配置。若scheduler拒绝或3小时全部未启动则按简报停止并记录。
