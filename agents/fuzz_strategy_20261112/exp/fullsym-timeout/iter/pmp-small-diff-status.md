# 小规模符号 PMP 差分状态

**最新接续（2026-11-17）**：预算入口已实现并提交 `ae69da1c`；PMP=2 的 A 侧1／2／5分钟档均未完整结束，SB取得一份局部双向全字段一致见证；真实分段提交仍为0。17项已全收尾。见 [接续2状态](pmp-small-diff-2-status.md) 与 [报告新增小节](pmp-small-diff-result.md)。下文保留首轮PMP=4的历史结果及当时预算入口状态。

2026-11-17 收尾：PMP=4 的测试专用 includes 配置与六份候选前态已构造，其余配置逐字段一致，PMP 条目全部符号。A 普通分叉到 45 秒外限退出；B 四份 LB 加 NAPOT S STORE 共 5 份接纳且路径内守卫／后态唯一，但整体探索 partial。跨界 SD 首次缺 mip，显式新输入 mip=0 的同预算复验不再报字段缺失，仍未接纳。B→A 增量严格 J1 到外限退出、零导出，A→B 无产物可运行，双向差分未完成、不签 PASS。全部 6 项 T32、程序 30 秒／包装 45 秒／scheduler 1 分钟请求已确认退出，无遗留；未升级时长。

预算没有 CLI／TOML 入口，只能由内部 Rust API 设置；本轮未改 Rust，分段切点未覆盖。所有文档／脚本／配置均在 runner 主检出的 agents 中，Isla 工作树仍为 fef41037；不 push、不改产品配置／模型。

- [计划](pmp-small-diff-plan.md)
- [准备脚本](prepare-pmp-small-diff.py)
- [最终结果、样本和完整差分所需前提](pmp-small-diff-result.md)；不把有限路径接纳写成完整差分 PASS。
