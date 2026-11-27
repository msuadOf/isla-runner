# 简报：当前主线 isarch 整体 2 小时 LOAD 与 STORE 长跑（只跑实验，不改代码）

背景：FR、OV、FD、UW、SS、OV2（含后续 `f0d13cf2`）已合入 `isarch`，尚无整体 2 小时数据。PM 还在修，不在本轮范围，本轮是“无 PM 的主线”基线。上一轮 2 小时 LOAD 见 [result-load-2h-bincode.md](result-load-2h-bincode.md)，STORE 见 [result-within-clint.md](result-within-clint.md)；冻结 IR 与配置沿用 `.worktree/isla-merge-complete-20261125/artifacts/` 里 1800 秒对照用的那一套（读其 command.json 取参数）。

做法：
1. 工作树 `.worktree/isla-long2h-20261126`（`isarch@f0d13cf2` 的分离头）`cargo build --release`。
2. 经 scheduler 各跑一场 LOAD、一场 STORE：`-T 64`，`--program-timeout 7200`（外限 7500 秒）。节点优先 4090（用 `nodes:["public-4090server"]`），另一场放本机；不指定 preston；两场放同一节点会互相抢核，所以分开放。远端用自带 glibc 的 emu 包与 scheduler 约定。
3. 过程中每 30 分钟只记一次：成功根数、已认证终态数、RSS；不要为计时独占节点。磁盘卡住导致中断就重跑一次。
4. 结果：是否生成完整 DAG；未完成时列出仍在途的根（函数＋位置）、拒绝原因分布、是否有 panic/栈溢出、partial 缓存是否在到限后 60 秒内发布并可读回；LOAD 的 `vmem_read_addr@149` 五个长根现状；STORE 的 RSS 曲线（UW 是否消除增长）；与上一轮 2 小时数字并列。

规则：中文；只读，不改代码、不提交、不改 STATUS.md；输出放 /data1；不要留脱离会话的进程，长任务交 scheduler 并在本回合内等到结果（最长 2 小时多，期间用 scheduler 状态轮询，不要提前结束回合）；报告写 `result-long-2h-mainline-1126.md`，先结论后例子。
