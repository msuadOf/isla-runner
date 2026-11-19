# 状态

2026-11-18：离线完成，无本任务遗留。五份真实导出／官方Z3 d6c9b4fbb／5.4.0，通用数据ITE相等判断展开＋位掩码恒等式经证明后check2.261–3.340秒，双代表同期6.768→2.063／4.587→2.259秒，模型核对原式通过。43次有效局部差异证明UNSAT；首次整组Unknown和其它失败保留。

五份目标相同，前缀不同；同一真实前缀的互斥模拟目标复用第二项0.115／4.536秒，反向收益较小，五份跨前缀复用无稳定收益。没有在线实现、isarch／scheduler运行、源码／模型／基础配置修改或Git写操作，未签线上T32、完整DAG或judge。

数据够判断后停止。预算、临时Python依赖、早期索引／参数修正及短暂总进程超限见 [执行记录](execution-notes.md)。

- [完整报告](../../result.md#pma-查询搜索成本拆解)
- [计划](plan.md)、[汇总](summary.json)、[主表](tables.md)、[退出审计](exit-audit.json)
- 先运行 `bash setup-bindings.sh`，然后 `bash run.sh baseline --query load-001 --limit 30`、`bash run.sh script rewrite.py combined load-001` 或 `bash run.sh script disjoint.py reuse 0`。
- `paired-*.log` 为交错主对照，`combined-*.log` 为五份组合，`confirm-*.log` 为同期确认；JSONL保留所有已保存检查，包括Unknown。
