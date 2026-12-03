# 简报：合入五项后的主线复测（sol high，2026-12-03）

isarch 刚合入五项（新主线 `d49710d6`，前主线 `dff5b8c7`）：
- R10 第三轮：分段增长，到 `af0e6cf9`；
- 剩余递归改工作栈：`c2a1032a`；
- 片间并行：`8f64ef54`；
- 向量写回：拣选 `10bbbb05`；
- AMO 前缀组反证：`75be0144`。

库测试 1,781 项和路径合并矩阵已过。本任务只做运行复测，不改代码。

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-merge-20261203`，分支 `merge/batch-20261203`，头即 `d49710d6`，`target/` 里已有 release 测试构建。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。
  - 构建产物、临时文件、日志放本工作树内（`CARGO_TARGET_DIR=<工作树>/target`，`TMPDIR=<工作树>/.tmp`）。
  - 作业交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `rc95-` 开头）；每作业 32 GiB。
  - 节点优先用 `public-4090server` 和本机，不用 preston。
- **冻结输入**：`/data2/baiyifan/workplace/isla-runner/output/frozen-v3-atomic-20261202/`（`rv64d.ir`、`sd.toml`、`load.toml`、`rmvvtype-fullsym.toml`）。

## 要做的

1. 在本工作树构建 release `isarch`。
2. **两小时正式运行**：完整 SD 和 LOAD，参数与上一次正式验收一致，包括 `--program-timeout 7200` 和 `-T 32`。
   - 上一次的作业定义和实际参数（只读）在 `/data1/baiyifan/workplace/isla-runner/output/sdload-2h81-20261202/`：
     - `formal-batch.json`；
     - `{sd,load}/task.json`；
     - `{sd,load}/evidence/run.json`（完整 argv）。
   - 运行脚本已不在原处。照 `run.json` 的 argv 重写一个最小的运行脚本放进本工作树 `codex-out/`，路径一律改成 /data2。
   - 基线（12-02，`7e47230e`）：SD 2,350 秒、LOAD 1,130 秒，峰值 RSS 10.8 GiB，0 错误、0 未完成。
3. **AMO 1,800 秒运行一次**：参数与 AMO R3 对照相同，见 `.worktree/isla-amo-queries86-20261202/codex-out/amo86/r3/amo-comparison.json` 及其引用的作业定义。重点看两件事：
   - 合入片间并行后，峰值 RSS 是否超过 32 GiB 被杀；
   - 正常终态数，对照 R3 候选的 51。
4. 三项可以同时提交，在回合内等结果。

## 验收与报告

- SD、LOAD 在 7,200 秒内完成；0 错误、0 panic、0 未完成。
- 报墙钟、CPU、峰值 RSS，并与基线对比。
- 计时误差约在 100% 量级，只有明显回退才算问题。
- 报告写到 `codex-out/result-recheck-merge95.md`，中文，先写结论。不提交 `codex-out/`，不改分支，不动 isarch。
- 总时长上限 3 小时；单步 30 分钟没进展就停下汇报；结束前确认队列项全部终结。
