# long7c：接手 long7 的收尾

long7 的 scheduler 队列项（带 SMT 的 LOAD，两小时）已在跑，不要再提交新队列项。读 `brief-long7.md`、`brief-long7b.md` 和日志 /home/baiyifan/.codex-supervisor/logs/long7b.log 末尾了解现状。你的工作：在本回合内轮询该队列项直到结束，之后按 brief-long7.md 收集结果（探索摘要、缓存发布耗时与内存、是否生成 manifest、有则做抽样 judge、是否出现位宽类退出），在 result.md 追加 long7 章节（先结论后例子，中文）。不要自己开新实验，不留脱离进程。
