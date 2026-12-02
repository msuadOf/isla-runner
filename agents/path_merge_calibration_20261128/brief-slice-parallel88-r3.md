# 续跑 slice-parallel88（r3，迁移到 /data2 后，astra high，2026-12-03）

上一轮被机器重启打断。项目已从 `/data1/baiyifan/workplace/isla-runner` 迁到 `/data2/baiyifan/workplace/isla-runner`，这是一个新会话，请先读自己的报告再接着做。

## 先读

- 原简报：`agents/path_merge_calibration_20261128/brief-slice-parallel88.md`、`brief-slice-parallel88-r2.md`（仓库根 `/data2/baiyifan/workplace/isla-runner`）。
- 公共规则：`agents/path_merge_calibration_20261128/brief-common-20261202.md`（已更新共享 daemon home 和本机内存上限）。
- 你自己的报告：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-slice-parallel88-20261202/codex-out/result-slice-parallel88.md`（最后一节“R2 续跑”），证据在同目录 `slice88/`。

## 现状

- 工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-slice-parallel88-20261202`，分支 `perf/slice-parallel88-20261202`。B2/B1 四个里程碑已提交；R2 之后的提交：
  - `49c4930e` 跟进 isarch `dff5b8c7`；
  - `75645cef` 分片记录线程工作量与接收阶段耗时；
  - `f174bc9d` 直接投影远端错误叶（报告里已有同机对照：四片到齐 SD 416→365 秒，LOAD 480→407 秒；已过库单测与矩阵）；
  - `af951148` 重放片内定义时延后原生化简（SD 第 4 片主事件导入 24 秒→1.08 秒，**报告里还没写**，验收也没做完）；
  - `b6f95b18` **wip**：重启时还没提交的 6 个文件（`parallel_arms.rs`、`smt.rs`、`deferred_assertions.rs`、`logical_arm/transfer.rs`、`transaction.rs`、`transaction_tests.rs`），由 Claude 代为提交保存现场，没有验收。
- release 构建在 `/var/tmp/codex-scratch/isla-slice-parallel88-20261202/target/`（12-02 15:59），源码已变，需要时重新构建。

## 迁移带来的变化

1. 共享 daemon 换了 home：`scheduler/runtime/shared-20261203`（12-02 的队列随重启停止，在途作业没有结果）。提交和查询命令见公共规则。三台节点都是 32 GiB systemd scope 上限。
2. 冻结输入已取回：`/data2/baiyifan/workplace/isla-runner/output/frozen-v3-atomic-20261202/`。`codex-out/` 里旧的 `task.json`、`args.json` 等写的是 `/data1/...` 路径，新作业一律按 `/data2` 路径重新生成，条目 id 以 `slice88-` 开头并与旧 id 区分。
3. 基线二进制：上一轮用的 `dff5b8c7` 离线构建在 amo86 工作树的证据目录里引用过；需要时按 `/data2` 路径重新构建基线（`git archive dff5b8c7` 方式不变）。
4. 其他历史 `output/` 目录没有搬过来，需要时只读引用 `/data1/baiyifan/workplace/isla-runner/output/...`，不要复制到 /data2。

## 要做的

1. **收尾 wip `b6f95b18`**：读懂这 6 个文件的改动属于哪项优化，补红测和绿测，整理成正式提交；不值得保留就用新提交撤掉（不 rebase、不改写历史）。
2. **验收 `af951148` 和 wip 整理后的分支头**：定向测试（热站点、逆序收包、`ProgramStopped`/`Timeout` 注入、撤回已导入帧）、isla-lib 全库、isla 库单测、`make -C <工作树> test-path-merge` 全矩阵 0 FAIL。
3. **最终并行收益**：冻结 SD/LOAD 600 秒，同机同时对照 isarch，按“四片全部导入”同一工作量比较墙钟，同时报 CPU、峰值 RSS。上一版候选 RSS 约为基线 2.1 倍，这次要给出 RSS 的分账（worker 正文缓冲、原生上下文、接收时同时保留的投影），能降就降。
4. 如果四片到齐时间明显短于串行且 CPU、RSS 不失控，再提交 SD 7,200 秒完整运行，并用 `tools/dag-audit/audit.py equiv` 与串行基线的完整 DAG 做等价审计。

## 停止条件与报告

- 总时长上限 5 小时，到时没有结论就停，写报告。
- 单步 30 分钟没有进展就停下汇报；探针从 1–2 分钟起步。
- 结束前确认本任务的队列项全部终结，不留后台进程。
- 结果追加到 `codex-out/result-slice-parallel88.md`，新开一节“R3 续跑（2026-12-03）”，先补写 `af951148` 的结果，中文，先写结论。
