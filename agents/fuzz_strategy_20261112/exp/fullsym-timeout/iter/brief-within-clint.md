# 简报：LOAD 七根汇合后的下一阻塞（within_clint@17 联合有限域）与 STORE 复测
上一轮（result-errleaf-replay.md，已合入 isarch）：七个 LOAD 长根全部汇合，每根认证 427 叶，提交 95–133 秒，最后一根 738 秒结束；全程保留 11 条已认证终态，未发布完整 LOAD DAG；七根结束后最后五个后继任务停在 within_clint@17，1650–1770 秒 25 条栈全部在联合有限域推导。
任务（两件，顺序做）：
1. 先用 isarch 当前 HEAD 跑 STORE 600 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB；程序限时 600，外限只多收尾），带 gdb 栈采样，看四个 STORE 长根是否同样汇合、热点在哪。
2. 针对 LOAD 的 within_clint@17：同方法（红测试→修→新旧等价对照）定位联合有限域推导在这一处为什么慢（候选数、相关断言规模、是否重复推导），修复；然后 LOAD 1800 秒 `-T 64` 探针看是否出现完整 LOAD DAG；若仍有新阻塞，报告位置与原因。
分支 perf/within-clint-20261123，工作树 .worktree/isla-within-clint-20261123（基于 isarch 当前 HEAD）。
规矩：中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果；结果写 result-within-clint.md（先结论后例子）。外限不给 2 小时。
