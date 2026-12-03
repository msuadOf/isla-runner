# 简报：新主线重跑 screen6 的 102 项到限（sol high，2026-12-03）

你上一轮做完了 screen6：345 项中完成 220、到限 102、无编码 23、出错 0，报告在 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen6-20261202/codex-out/result-screen6-89.md`，脚本和全表在同目录 `screen6/`。之后 isarch 合入了五项优化，新头为 `76efeff7`：
- 后续分段共享；
- 表达式遍历改工作栈；
- 循环分片并行；
- AMO 前缀组反证；
- 向量写回两轮（120 秒档 14 项向量完整跑完 1→8 项）。

本轮只重跑那 102 项到限。

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen7-20261203`，分支 `check/screen7-20261203`，头即 isarch `76efeff7`。
  - 构建产物、临时文件、日志放本工作树内（`CARGO_TARGET_DIR=<工作树>/target`，`TMPDIR=<工作树>/.tmp`）。
  - Claude 正在这里跑一次 `make test-path-merge`（debug 构建）。你构建 release `isarch` 时与它共用 target 目录，等 cargo 锁即可，不要中断它。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。共享 daemon home 为 `scheduler/runtime/shared-20261203`，条目 id 以 `screen7-` 开头；每作业 32 GiB；节点优先 4090 和本机，不用 preston。
- **输入**：与 screen6 相同的冻结 IR、全符号模板和 120 秒档（`output/frozen-v3-atomic-20261202/`），复用 screen6 的脚本，路径改到本工作树。

## 要做的

1. 重跑 102 项到限，滚动提交，同时排队不超过 8 项，在回合内等结果。
2. 对照 screen6，逐项报完成性、墙钟、CPU、峰值 RSS 的变化：哪些转为完成，哪些仍到限，有没有出错或新增 panic。
3. 仍到限的项按最后卡住的函数／位置分组，沿用 screen6 `timeouts-by-function.tsv` 的口径。分组时把下面几类单独标出来：
   - **向量写回**：`write_single_element`、`write_velem_quad`、`write_vreg_extra`。
   - **访存地址翻译和 PMP**：`pt_walk`、`pmp*`、`phys_access_check`、`translateDataAddr` 等。另给一个判断：完整 LOAD 本身约 1,100 秒，这组在 120 秒档到限是否只是时限不够。
   - **一般执行**：`execute`、`csr_name_map_backwards`。查清卡在 `csr_name_map_backwards` 的 10 项为什么停在这个函数：是真在执行它，还是采样口径造成的假象。
   - **screen6 新增的 6 项完成→到限回退**：NVSTYPE、VFIRST_M、WMVVTYPE、WVTYPE、WVVTYPE、WXTYPE。说明在新主线上是否仍然回退。
4. 不改代码，只做筛查和分组。

## 报告

写到 `codex-out/result-screen7-97.md`，中文，先写结论（转为完成几项、剩余几组），再给逐项表和分组表。总时长上限 3 小时；单步 30 分钟没进展就停下汇报；结束前确认本任务的队列项全部终结。不要把 `codex-out/` 提交进分支。
