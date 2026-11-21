# long7：带 SMT 的 LOAD 两小时重跑（修复缓存发布 panic 后）

先读 `brief-long4.md` 和 result.md 里 long4 章节（含 A 的 51 分钟 panic）。上次 A（带 SMT LOAD）因缓存发布断言 panic，已在 isla 主线 isarch（父仓提交 5078e03c）修复。
本任务：只重跑 A（带 SMT、全符号 LOAD、2 小时程序限时、-T 32、官方 Z3 5.4），其余参数、IR、配置、采样/诊断沿用 long4 的 A。B（无 SMT）不重跑。在新独立工作树 `.worktree/isla-long7-20261121` 上从当前 isarch 构建；通过 scheduler 提交，Codex 在本回合内轮询到结果再结束。
特别记录：缓存发布阶段耗时与内存（上次 JSON 段 38 GB、发布约 28 分钟），是否仍然 panic，是否生成 manifest；若生成则做抽样 judge。
汇报：result.md 追加“long7”章节，先结论后例子；中文；git 写操作由 Claude 做；单步 30 分钟无进展停下。措辞中性，描述为“路径探索与缓存发布”。

补充：当前 isarch 为最新父仓 HEAD。位宽不一致的臂现在返回类型错误（不再 panic/Z3 错误退出）；若仍异常退出，记录站点并停止。其余按原定 2 小时，并记录缓存发布耗时、内存、manifest 与抽样 judge。
