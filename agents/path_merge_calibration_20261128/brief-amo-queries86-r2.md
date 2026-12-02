# 续跑 amo-queries86（r2，迁移到 /data2 后，astra high，2026-12-03）

上一轮被机器重启打断。项目已从 `/data1/baiyifan/workplace/isla-runner` 迁到 `/data2/baiyifan/workplace/isla-runner`，这是一个新会话，请先读自己的报告再接着做。

## 先读

- 原简报：`agents/path_merge_calibration_20261128/brief-amo-queries86.md`（仓库根 `/data2/baiyifan/workplace/isla-runner`）。
- 公共规则：`agents/path_merge_calibration_20261128/brief-common-20261202.md`（已更新共享 daemon home 和本机内存上限）。
- 你自己的报告：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-amo-queries86-20261202/codex-out/result-amo-queries86.md`，证据在同目录 `amo86/`。

## 现状

- 工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-amo-queries86-20261202`，分支 `perf/amo-queries86-20261202`。提交依次是：
  - `f058683f` 重复字段约束构造见证（已完成第一轮验收，见报告“见证实现及第一轮验收”）；
  - `2d940e7c` 跟进 isarch `dff5b8c7` 的合并；
  - `dbdcde1b` 大型前缀组分批原生搜索；
  - `d87a0279` **wip**：重启时还没提交的 4 个文件（`smt.rs`、`smt/query.rs`、`smt/query_tests.rs`、`smt/witness.rs`），由 Claude 代为提交保存现场，没有验收。按报告，这是“试探未命中后另建独立求解器”的试验，因主线已对大型前缀组使用可释放的独立求解器而停止。
- release 构建仍在 `/var/tmp/codex-scratch/isla-amo-queries86-20261202/target/`（12-02 13:44），源码已变，需要时重新构建。

## 迁移带来的变化

1. 共享 daemon 换了 home：`scheduler/runtime/shared-20261203`（12-02 的队列随重启停止，在途作业没有结果）。提交和查询命令见公共规则。三台节点都是 32 GiB systemd scope 上限。
2. 冻结输入已取回：`/data2/baiyifan/workplace/isla-runner/output/frozen-v3-atomic-20261202/`。`codex-out/` 里旧的 `task.json`、批次 JSON 写的是 `/data1/...` 路径，新作业一律按 `/data2` 路径重新生成，条目 id 以 `amo86-` 开头并与旧 id 区分。
3. 其他历史 `output/` 目录没有搬过来，需要时只读引用 `/data1/baiyifan/workplace/isla-runner/output/...`，不要复制到 /data2。

## 要做的

1. **处理 wip `d87a0279`**：先判断这份试验还有没有价值。没有价值就用一个新提交把它撤掉（不 rebase、不改写历史）；有价值就补红测、绿测，整理成正式提交。结论写进报告。
2. **完成当前分支的验收**（基于已合入 `dff5b8c7` 的分支头）：isla-lib 全库单测、`make -C <工作树> test-path-merge` 全矩阵 0 FAIL；冻结 SD/LOAD 用 frozen-v3 跑 600 秒，与 isarch 同机同时对照，不得变慢；AMO 两版对照看完成性、墙钟、CPU、RSS 和原生查询耗时。
3. **继续攻剩下的热点**，优先找能降一个数量级的办法：
   - MMIO/RAM 前缀组认证（`sys/mem.sail:224`、`:222`）仍是主热点：候选累计约 2,205 秒，基线约 9,083 秒；
   - `zaamo_insts.sail:85` 的前缀义务：4 次累计 1,144 秒、最长 457 秒；
   - **长跑撞 32 GiB 上限**，AMO 的 Z3 原生内存也归本任务：先定位内存涨在哪（原生上下文、保留的求解器、事件缓冲等），再做流式或分批释放。被上限杀掉说明做法本身内存需求过大，不要放宽上限。
4. 方案要通用：不硬编码 Sail 位置或模型函数名，不加开关、不加环境变量。先红后绿，一个功能一个提交。

## 停止条件与报告

- 总时长上限 5 小时，到时没有结论就停，写报告。
- 单步 30 分钟没有进展就停下汇报；探针从 120 秒起步，需要再放宽到 600、1,800 秒。
- 结束前确认本任务的队列项全部终结，不留后台进程。
- 结果追加到 `codex-out/result-amo-queries86.md`，新开一节“R2 续跑（2026-12-03）”，中文，先写结论。
