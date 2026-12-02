# 简报：循环拆片的片间并行（astra high，2026-12-02）

- **工作树**：自己在 isla 仓库新建：`git worktree add -b perf/slice-parallel88-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-slice-parallel88-20261202 isarch`（isarch 当前为 `7e47230e`）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md` 必须遵守，尤其是：
  - 共享 scheduler daemon；
  - 32 GiB 内存上限；
  - 构建目录放 `/var/tmp/codex-scratch/<工作树名>`；
  - 不加开关；
  - 严格事件顺序已移除。
- **总时长上限**：10 小时。按里程碑提交，到时停下写报告。

## 目标

用户要求现在就做片间并行。SD/LOAD 的循环入口按值拆成 `I64(1)/(2)/(4)/(8)` 四片，现在串行执行；目标是让多个 worker 并行执行这四片，结果与串行完全等价。

上一轮（11-29）已做了阻塞分析和完整方案，本轮照方案实施：

- 方案：`agents/path_merge_calibration_20261128/result-slice-parallel.md`；
- 原实施方案：`plan-loop-split-parallel-astra.md`；
- 三个红测探针：`slice-parallel-transaction-probes.md`。

## 与上一轮相比已变化的前提

开工前先核对：

1. **保存点回滚**：逻辑臂 `sources`、远端出口标记和阻塞记录不随回滚恢复的问题，已由 isarch `715c8496` 修复并合入。先用三个探针在新主线上复测，确认还剩哪些红。
2. **严格事件顺序已删除**（`7e47230e`）：方案中涉及有序读取标记、读写交错、有序前缀的部分不用再做，按无序语义处理。
3. **内存优化已合入**（`e6ccc523`）：根事务交付改为把事件搬入主迹，出口义务分批认证，事件流导出与导入要基于新的交付方式。
4. **原子合入后输入已更换**：冻结 SD/LOAD 用 `output/frozen-v3-atomic-20261202/` 的 `rv64d.ir`、`sd.toml`、`load.toml`。

## 实施顺序（每步一个提交，先红后绿）

1. **B2-1 保存点完整性补漏**：只补新主线上仍红的部分。
2. **B2-2 有归属的多前沿事件流**：一次交付导出一份带逻辑臂归属的事件后缀，导入时映射到组织者的逻辑臂，复用 `group_events` 和读取投影。
3. **B2-3 失败前缀冻结**：写后失败的错误前沿要保留已发生的写。
4. **B2-4 按片隔离导入**：每片有自己的符号范围，汇合沿用串行的 `finish_arrivals`/`JoinPlan`。
5. **B1 调度接入**：`ConsumerRetry::LoopControl` 的各单值片交给 worker，每片一个 `JoinCell`，按逻辑顺序收取，名额不够时走串行。

**取消与停止**：程序限时、取消、切点都要正确撤回。

## 调度与开关

- 不新增配置项。片间并行由现有线程数（`-T`）决定，`-T 1` 时自然串行。
- 现有 `arms_as_tasks` 若是阻碍它生效的旧开关，按“内部优化不加开关”的原则处理：
  - 能证明语义等价且多指标不变差的，直接默认生效；
  - 在报告中写明 `arms_as_tasks` 的去留建议；
  - 不在本任务里单方面删除它的其他用途。

## 验收

1. **小 IR 语义等价**：
   - 小 IR 穷举输入，比较 T1/T2/T4 下的返回、异常、寄存器、RAM、事件，必须逐项一致；
   - 用确定性 hook 覆盖：逆序完成、名额耗尽、取消、程序停止、写后错误。
2. **回归测试**：全矩阵 0 FAIL，isla-lib 单测通过。
3. **冻结 SD/LOAD 600 秒**：
   - 与 isarch 同机同时对照，`-T 32`；
   - 报告四片的实际并行情况（每片的领取与导入时刻），以及墙钟、CPU、RSS 和原生查询。
4. **完整运行**：如果 600 秒对照显示有收益，再交 scheduler 跑一次 SD 完整运行（程序限时 7,200 秒），与新基线 2,350 秒对照，并确认 DAG 为 complete。
5. **DAG 等价**：用根仓库 `tools/dag-audit/audit.py equiv` 比较并行版与串行版的 DAG。

## 报告

写到 `codex-out/result-slice-parallel88.md`，中文，先写结论。每个里程碑写清楚状态；未完成的写清卡在哪里。
