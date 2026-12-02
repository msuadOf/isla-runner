# 简报：原子合入后新主线的 SD／LOAD 两小时正式验收（sol high，只读运行，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-sdload-2h-20261202`，分支 `check/sdload-2h-20261202`，检出 isarch `9749c271`，由 Claude 建好。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。其中包括：
  - 构建目录 `/var/tmp/codex-scratch/isla-sdload-2h-20261202/target`；
  - 32 GiB 内存上限；
  - 不改源码，不提交。

## 背景

12-02 主线合入了：

- 原子功能：PMA 改为 11 字段，LR/SC reservation 成为符号前态；
- 寄存器组下标拆片；
- 分段增长第二轮；
- screen4 修复；
- DAG 快速导出；
- 深层表达式迭代化。

因为 IR 格式变了，旧冻结输入不能再用。新冻结输入在 `output/frozen-v3-atomic-20261202/`：

- `rv64d.ir`：带 reservation 的新 IR；
- `sd.toml`、`load.toml`：去掉了外部 reservation 替代，新增 64 字节粒度、PMA 原子字段，`satp.MODE` 只允许 0/8/9。

本任务在新主线上用新输入跑一次两小时正式验收，结果作为新的基线。上一次基线是 `e91f33ee` 用旧输入跑的：SD 2,625.87 秒，LOAD 1,776.47 秒。

## 做法

沿用上次验收的做法，完整说明见 `agents/path_merge_calibration_20261128/brief-sdload-2h65.md`：

- 运行与证据提取脚本用 `output/formal-2h35-20261201/run-formal.py`、`extract-evidence.py`；
- 批次写法参照该目录的 `formal-batch.json`；
- 只把 IR、TOML 换成 `frozen-v3`，isarch 换成本工作树的 release 构建。

具体步骤：

1. **构建**：`cargo build --release --locked --offline --config profile.release.debug=false --bin isarch`。
2. **参数**：`-T 32 --path-merging --path-cache-only`；程序限时 7,200 秒，调度外限 7,260 秒。SD 优先派到 4090，LOAD 派到本机，两项同时运行。4090 被其他 controller 占用超过 20 分钟时，两项都改在本机跑。
3. **进度判定**：连续 1,800 秒无进展才停。
4. **记录**：
   - 各阶段时刻；
   - `completeness`；
   - 错误、panic、未完成路径数；
   - 峰值 RSS；
   - 与 `e91f33ee` 那次放在一起对照，并注明两次输入不同：新输入多了 reservation 前态和 satp 约束。
5. **DAG 抽查**：结束后用 `isarch export-dag`（本工作树已包含）和根仓库 `tools/dag-audit/audit.py shape` 导出并汇总形状，确认仍是三段结构。不做完整审计。
6. **报告**：写到 `codex-out/result-sdload-2h81.md`，中文，先写结论。
