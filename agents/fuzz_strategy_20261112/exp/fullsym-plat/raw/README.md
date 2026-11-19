# 原始证据导航

- `provenance.json`、`build.log`：主线源码状态、独立构建、实际动态库、工具与环境来源；当前Sail检出版本不替代沿用IR的生成版本。
- `inputs/`：完整基础配置的只读快照、旧fullsym及逐项累计配置、相邻配置差异；主运行实际直接读基础配置，没有使用这些阶梯覆盖。
- 各运行目录的 `command.json`、`raw.log`、`rss.jsonl`、`running.json`：精确命令、原生日志、约5秒的scope进程RSS／HWM和cgroup内存采样、最新采样。
- 各运行目录的 `execution.json`、`time.txt`：最终退出码、独立任务运行秒数、manifest摘要、scope收尾、GNU time资源统计；未退出时不应有execution.json。
- `parsed.json`：最后完整诊断组、原生统计、直接槽根因、根区域与区域外求解计时。没有manifest时，只报告已收集终态，不声称完整。
- `observations.jsonl`、`resource-observations.jsonl`：附着运行期间的观察及共享机负载。
- `run-scoped.py`：单项附着式采样，不创建队列或调度后续任务；导出和judge仍调用既有Rust入口。`parse-run.py`、`select-samples.py`、`check-semantics.py`只处理本实验数据，不实现fuzz流程。

RSS采样之和包括scope内少量time／timeout进程，是采样峰值下界。HWM与cgroup memory.peak另列；cgroup内存含页缓存，不能当作RSS。计时是累计线程墙钟，不是进程墙钟；inclusive包含嵌套，不能相加。模型异常终态只统计数量。

最终汇总：metrics.csv／metrics.json、rejections.csv、direct-top10.csv、timing-outcomes.csv、timing-root-sites.csv；collect-results.py只读取既有结果并核对计数不变量，render-report.py只生成Markdown，不调度计算。final-check.json记录12项探索及16个scope最终退出。早期过程记录保留在progress-notes.md；最终报告取统一数据表。
