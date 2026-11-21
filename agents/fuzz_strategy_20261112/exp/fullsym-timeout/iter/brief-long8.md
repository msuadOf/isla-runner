# long8：带 SMT 的 LOAD 两小时重跑（长尾首项优化后）

先读 `brief-long7.md`、`brief-long4.md`，以及 `result.md` 的 long7 章节和“首项优化”章节。long7（Isla `isarch@bc325753`）跑满 2 小时无位宽 panic，但没有完整 DAG。其后合入了 `71626c6a`（复用当前路径已选定的构造子标签守卫，父仓 `e3bd99d3`）。

本任务：只重跑 A（带 SMT、全符号 LOAD、2 小时程序限时、-T 32、官方 Z3 5.4），除 Isla 版本外，IR（冻结还原版 IR）、scenario、实参、采样与诊断逐项沿用 long7，外限比程序限时多一点收尾时间。B（无 SMT）不重跑。在新独立工作树 `.worktree/isla-long8-20261121` 用 `git archive` 导出当前 `isarch` 构建（release，`--features smt-thread-interrupt`，`ldd` 核对 `libz3.so.5.4`）；通过 scheduler 提交，节点优先 4090，需要大内存（缓存发布曾达 60 GiB）则按 scheduler 的内存限制选节点，Codex 在本回合内轮询到结果再结束。不要自写调度逻辑，不留脱离进程。

特别记录：与 long7 同时刻（15、30、60、120 分钟）对照已检查正常终态、错误叶、最终到限数、NA4 与 `checked_mem_read`、`pt_walk` 的 check 数和秒数、RSS；探索是否结束、是否进入缓存发布（耗时、JSON 体积、峰值 RSS）、是否仍 panic、是否生成 manifest，若生成则做抽样 judge。

汇报：`result.md` 追加“long8”章节，先结论后例子；中文；git 写操作由 Claude 做；单步 30 分钟无进展停下；不要删除 `.worktree/isla-long*-20261121` 证据目录。措辞中性，描述为“路径探索与缓存发布”。
