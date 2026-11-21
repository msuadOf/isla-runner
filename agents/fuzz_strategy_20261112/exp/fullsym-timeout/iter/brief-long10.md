# long10：带 SMT 的 LOAD 重跑，验证流式缓存发布

先读 `result.md` 的 long8、long9、“缓存发布内存归因”、“缓存发布流式化”各节。long9（Isla `71626c6a`）探索 31 分 32 秒结束，缓存发布准备阶段 RSS 升到 180.21 GiB，被主机可用内存保护线终止。现在 `isarch` 已合入 `5a008335`（缓存发布逐段、逐路径转换校验写出，schema 7，错误叶共享前缀只写一次）。

本任务：重跑 A，用 `5a008335` 构建，其余（IR、scenario、实参、采样与诊断、T32、程序限时 7,200 秒、外限 7,320 秒）逐项沿用 long9，可复用 `.worktree/isla-long9-20261121` 的 artifacts 模板，新工作树 `.worktree/isla-long10-20261121`。固定本机。RSS 单项上限设 190 GiB（只改该队列项，不改 `scheduler/nodes.conf`）；若峰值接近主机可用内存保护线，立即写明阶段与数值后停止，不要再放宽。通过 scheduler 提交，在本回合内轮询到结果再结束；不自写调度逻辑，不留脱离进程。

要记录：探索结束时刻；缓存发布转换、校验、写出三段各自的起止、耗时、RSS 曲线；段文件大小（JSON／bincode）；是否 panic；是否生成 manifest；若生成则做抽样 judge（`--check-samples`/judge 语义确认，不比哈希），并读回缓存确认路径数、错误叶数与探索一致。与 long8／long9 同时刻对照 RSS。

汇报：`result.md` 追加“long10”章节，先结论后例子；中文；git 写操作由 Claude 做；单步 30 分钟无进展停下；不要删除 `.worktree/isla-long*-20261121` 证据目录。措辞中性，描述为“路径探索与缓存发布”。
