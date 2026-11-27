# 简报：STORE／LOAD 内存（RSS）持续上涨的来源分析（只读分析 + 短探针）

背景：LT2（[result-long-1125b.md](result-long-1125b.md)）里 STORE 峰值 RSS 24.8 GiB、LOAD 14.9 GiB，且随时间持续上涨；2 小时整场若不收敛会撞内存硬限。目前没人查它的来源。

目标：回答“RSS 涨在哪”，给出能降一个量级的候选，不实施。

1. 先用现成数据：`.worktree/isla-long-1125b-20261125/artifacts/` 里的 RSS 采样、日志、缓存文件大小，画出 RSS 随时间曲线与对应阶段（哪些根在跑、合并/汇合/认证阶段）；FD 报告里也有 RSS 采样（后段 +1.56 GiB，见 [result-finite-domain-calls.md](result-finite-domain-calls.md)）。
2. 再做一个短探针（本机 -T 64、600–900 秒、交 scheduler，STORE 用主线 `isarch`，二进制与配置沿用 LT2 artifacts 或 PM 对照里的产物，不重新编译除非找不到）：对运行中进程取 `/proc/<pid>/smaps_rollup`、堆分配统计（jemalloc/glibc malloc_stats 若可用，否则 heaptrack/`ltrace` 不可用就用 perf 或 gdb 周期取样）、Z3 内存（`Z3_get_statistics` 里的 memory 项，若程序已有诊断）。区分：Rust 堆（路径历史、写日志、缓存表、DAG 节点）、Z3 AST 内存、线程栈、mmap 文件。
3. 找出占比最大的 3 个来源，各给出：数量级、增长与什么成正比（路径数、事件数、符号数）、是否可通用地释放或共享（例如已汇合路径的历史是否真正释放、`Rc/Arc` 是否存在环或被全局表持有、Z3 上下文是否可定期 `Z3_reset_memory`、去重表是否无界）。
4. 不加探索数量上限；只提“能让内存降 5–10 倍”的通用改法，不提改模型或限制探索。

规则：中文；只读代码与数据；不改代码、不提交、不改 STATUS.md；输出放 /data1；长探针交 scheduler 并在本回合内等到结果；磁盘卡住的命令直接重试；报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-rss-growth.md`，先结论后例子。
