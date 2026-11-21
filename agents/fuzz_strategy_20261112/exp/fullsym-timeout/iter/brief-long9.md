# long9：带 SMT 的 LOAD 重跑，放宽 RSS 上限以走完缓存发布

先读 `result.md` 的 long8 章节和其后的“订正”小节。long8（Isla `71626c6a`）在 30 分 21 秒结束路径探索，随后在缓存发布准备阶段 RSS 升到 98.04 GiB，触发 scheduler 的 96 GiB 单项上限被终止，缓存 JSON 写出量为 0。本机总内存 247 GiB，可用约 196 GiB。

本任务：重跑 A，唯一改动是把该队列项的单项 RSS 上限放宽到 190 GiB（只改这一项队列资源，不改 `scheduler/nodes.conf` 全局配置；主机可用内存门槛按 scheduler 现行规则，保证不会把本机其他任务挤到 OOM），其余（Isla 版本 `71626c6a` 构建、IR、scenario、实参、采样与诊断、T32、程序限时 7,200 秒、外限 7,320 秒）逐项沿用 long8，可直接复用 `.worktree/isla-long8-20261121` 的构建与 artifacts 模板，新工作树名 `.worktree/isla-long9-20261121`。固定在本机。通过 scheduler 提交，Codex 在本回合内轮询到结果再结束；不自写调度逻辑，不留脱离进程。

要记录：探索结束时刻；缓存发布各阶段（准备、序列化、写文件）起止时刻、RSS 曲线、各段文件大小；是否 panic；是否生成 manifest；若生成则做抽样 judge。若 190 GiB 仍超限，写明在哪个阶段、峰值多少，并立即停止，不要再提高上限。

汇报：`result.md` 追加“long9”章节，先结论后例子；中文；git 写操作由 Claude 做；单步 30 分钟无进展停下；不要删除 `.worktree/isla-long*-20261121` 证据目录。措辞中性，描述为“路径探索与缓存发布”。
