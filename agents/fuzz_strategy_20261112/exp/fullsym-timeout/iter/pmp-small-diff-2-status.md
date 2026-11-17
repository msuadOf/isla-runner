# PMP 小规模差分接续 2 状态

2026-11-17 收尾：通用 `[execution_limits] region_step_budget` 已提交 Isla 独立分支 `ae69da1c`，默认8192不变。配置红测先失败，实施后2项定向、10项已有分段相关回归、fmt／局部审查及release构建通过。仅4个Rust文件进入Isla提交，工作树干净，不push、不合并、不动产品配置或模型。

PMP=2、其余全符号的A侧LB／SB均已按T32、程序1→2→5分钟实际执行，仍无完整manifest或最终检查报告。SB最后一档取得1份真实A样本；B→A与A→B的这一份具体NAPOT S STORE见证，前后寄存器、前后内存、result等字段原样全等。A所在任务仍被外限截断，反向B的report也是completed=false，故只支持局部见证，不签完整双向认证或全局唯一。

PMP=4的新预算1300／600均做了30秒T32探针，实际分段提交均0；1300组接纳四份LB，600组仅增加预算拒绝并到外限退出。滚动前沿在每轮回边续配预算，不能把2×约650步当成两轮后必切的累计上限。没有真实分段样本可互验，未改算法来凑计数。

17个本轮队列项全部退出／取消并有确认，无遗留进程，不再升级预算。下一方案需解决普通分叉完整探索，或另定真实IR函数级差分／可独立选择分段的验证入口；本轮如实保留阻塞。

- [接续计划](pmp-small-diff-2-plan.md)
- [主报告追加小节](pmp-small-diff-result.md)
- [运行与处理后数据](raw/pmp-small-diff-2-20261117/summary.json)
- [单样本双向字段比较](raw/pmp-small-diff-2-20261117/sb-bidirectional-field-comparison.json)
- [退出审计](raw/pmp-small-diff-2-20261117/final-exit-audit.json)
