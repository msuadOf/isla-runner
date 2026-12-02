# 续跑 screen6-89（r3，迁移到 /data2 后，sol high，2026-12-03）

上一轮被机器重启打断。项目已从 `/data1/baiyifan/workplace/isla-runner` 迁到 `/data2/baiyifan/workplace/isla-runner`，这是一个新会话，请先读自己的报告再接着做。

## 先读

- 原简报：`agents/path_merge_calibration_20261128/brief-screen6-89.md`、`brief-screen6-89-r2.md`（仓库根 `/data2/baiyifan/workplace/isla-runner`）。
- 公共规则：`agents/path_merge_calibration_20261128/brief-common-20261202.md`（已更新共享 daemon home）。
- 你自己的报告和记录：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen6-20261202/codex-out/result-screen6-89.md`、`results-120.tsv`、`comparison.tsv`、`screen6/` 下的脚本与滚动记录。

## 现状

- 工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-screen6-20261202`，分支 `check/screen6-20261202`，`bfc19ed1`，干净。只读筛查，不改源码、不提交代码。
- 12-02 的 release 构建在 `/var/tmp/codex-scratch/`，按 12-03 新规矩不再使用：在工作树内重新构建（`CARGO_TARGET_DIR=<工作树>/target`），源码仍是 `bfc19ed1`，**不要换主线版本**，保证 345 项同一版本。
- 已分类 39/345：完成 6、到限 32、无编码 1、出错 0；ZICBOP 已在补 satp 约束后复跑为完成。这 39 项结果有效，不重跑。
- 重启时在途或排队的 screen6 条目（约 7 项）没有结果，视为未跑，和剩下的一起重排，总计约 306 项。

## 迁移带来的变化

1. **共享 daemon 换了 home**：`scheduler/runtime/shared-20261203`（12-03 新启动；12-02 的队列已随重启停止，不会再有结果）。提交用 `python3 scheduler/scripts/append_queue.py --home scheduler/runtime/shared-20261203 --session default --batch <json>`，查进度用 `sched_ctl.py status --home scheduler/runtime/shared-20261203 --session default --json`。本机节点内存上限已改回 systemd scope，三台都是 32 GiB。
2. **路径**：`codex-out/` 里已有的 `task.json`、`batch-*.json` 写的是 `/data1/...` 的绝对路径，不能直接重投。新条目一律按 `/data2` 路径重新生成（脚本里 `ROOT = TREE.parent.parent` 会自动指向 /data2）。条目 id 继续以 `screen6-` 开头，与旧 id 区分（例如加 `-r3`），保证队列唯一。
3. **输入**：新目录 `output/` 只取回了冻结输入 `output/frozen-v3-atomic-20261202/`（IR、`sd.toml`、`load.toml`、已补 satp 约束的 `rmvvtype-fullsym.toml`、`prepare-solve.py`）。
4. **历史对照数据没有搬过来**：`prepare.py`、`compare.py`、`site_evidence.py`、`report.py` 用到的 `output/screen5-76-20261202`、`output/clause-screen4-20261201`、`output/ir-regen27-20261130`、`output/retest42-20261201/AMO/runtime`、`output/worktree-archive-20261202/...` 仍在 `/data1/baiyifan/workplace/isla-runner/output/` 下。**只读引用 /data1 的这些目录，不要复制到 /data2**：在 `codex-out/screen6/scripts/` 里把这几处历史输入改用单独的常量指向 /data1，新输入和输出仍走 /data2。如果某个历史输入要随任务分发到节点（例如 `retest42` 的 runtime 文件），先确认 scheduler 能从 /data1 读到。

## 要做的

1. 按 r2 的滚动规则续筛剩下的约 306 项：**本任务同时排队（queued）的条目不超过 8 个**，跑完一批再补。参数不变：`-T 32 --tastic default --path-merging --path-cache-only`，程序限时 120 秒，调度外限 165 秒，单路径限时 7,200 秒；节点用 4090 和本机，不指定 preston。
2. 全部分类后，按原简报完成与 screen5 的逐项对照、首个差异站点、指定 clause 单列和超时分组，更新 `result-screen6-89.md`、`results-120.tsv`、`comparison.tsv`。报告里注明：中途迁移到 /data2、共享 daemon 换 home、哪些条目因重启重跑。
3. 超时分组（`timeouts-by-function.tsv`）要写清楚，排期 6 的超时攻坚会按它定方案。

## 停止条件

- 30 分钟没有派发：先用 `sched_ctl.py status` 查是哪一项堵住，写进报告，继续等；连续 2 小时没有进展再停。
- 结束前确认本任务的队列项全部终结。不留后台进程。
- 报告中文，先写结论。
