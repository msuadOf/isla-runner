# 简报：STORE 写根卡在哪（只读调查，不跑新实验，不改代码）

## 背景

主线 `isarch@e80727c4` 跑 2 小时 STORE：141 个成功根、23 条已认证正常终态，还有 6 条 `ProgramStop` 路径（task 273×3、274×2、275×1）没走完。13 个写根在 `vmem_write_addr@135` 以 `StateEffect` 被拒（入口 @106 ×10、@218 ×3），被拒后退回逐路径推演。PM 分支（`1ffb6e09`）把 `StateEffect` 拒绝打到 0，但 4 个 `vmem_write_addr@106` 写根里有 3 个在 `clint_store` 里耗到约 6800–7000 秒仍在途，已完成的那个用了 22.19 秒、1 叶。

这一轮只用**已有**日志和快照回答：这 6 条路径、PM 那 3 个写根，最后停在哪、时间花在哪；准入以后慢的是哪一段。

## 数据位置（先读报告，再读原始数据）

- 报告：[result-merge2h-store-1127.md](result-merge2h-store-1127.md)、[result-long-2h-mainline-1126.md](result-long-2h-mainline-1126.md)、[result-pm-2h-1126.md](result-pm-2h-1126.md)、[result-merge-complete.md](result-merge-complete.md)（PM 两轮，写根部分）、[result-query-243.md](result-query-243.md)、[result-unwrap-reuse.md](result-unwrap-reuse.md)。
- 主线 `f0d13cf2`：`.worktree/isla-long2h-20261126/artifacts/store-path7200/`（`raw.log`、`monitor.jsonl`、`publication.json`、`cache`、`finish.log`）。
- 合入后 `e80727c4`：`.worktree/isla-load-long-20261126/artifacts/merge2h-store/`（同上）。
- PM `1ffb6e09`：`.worktree/isla-pm2h-20261126/artifacts/`（报告里的链接指明具体文件）。

## 要回答

1. 6 条 `ProgramStop` 路径：各属哪个根、从哪个入口退回逐路径推演、最后登记的 Sail 位置与调用栈、最后一次进度登记到到限隔了多久、步数增长曲线（卡死还是在慢慢推进）。
2. 这 6 条路径的时间分布：花在原生 Z3 check、`Z3_simplify`／`Z3_substitute`、有限域、错误叶认证、普通推演里各多少（用已有的诊断计数、内存快照、栈采样；没有就写“没有数据”，并写出下一步需要采什么）。
3. PM 的 3 个写根：在 `clint_store` 内部停在哪一行、哪类操作在耗时；与完成的那个写根（22.19 秒）比，差在哪个分叉或哪类状态。
4. `StateEffect` 在 @135 被拒的具体状态效果是什么（哪个寄存器或内存写使得汇合不兼容），与 Carbon CR 报告 P6（`agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-repeat-rounds-1.md`，实参常量特化区域准入）的判断是否吻合。
5. 结论：STORE 要在 2 小时内走完，最该先打哪一处；给出依据数字。如果现有数据不够，写清下一步要做的最小实验（固定哪个根、采什么、多长时间，按 1–2 分钟起步）。

## 规则

中文；只读：不改代码、不提交、不改 STATUS.md、不跑 cargo、不跑 isarch、不提交 scheduler 任务；可以用 Python 脚本分析日志，脚本和中间产物放 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-load-long-20261126/artifacts/store-write-root-locate/`；不要留脱离会话的进程；单步 30 分钟无进展就停下写进报告；总时长上限 2 小时。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-write-root-locate.md`，先结论后例子，链接写相对路径。
