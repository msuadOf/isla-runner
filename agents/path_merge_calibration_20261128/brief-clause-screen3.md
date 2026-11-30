# 简报：在最新主线上重新筛查全部 clause（sol high，只读运行，2026-12-01）

## 背景

[上一轮筛查](result-clause-screen2.md)跑在 `isarch-d995a40c` 和旧 IR 上。此后主线已合入的相关修复：

- 路径合并完备化第二批全部 11 项，及其变慢修复；
- 循环控制量按值拆片，按具体轮数分组；
- 范围反例复用（向量 `masked_add` 等）；
- PMP 窄字段构图；
- 零字节读写；
- CSR 名称映射回调等。

IR 也已重新生成：`output/ir-regen27-20261130/`，生成记录见 [result-ir-regen27.md](result-ir-regen27.md)。这一轮要知道在最新主线和新 IR 上，345 个 clause 的整体状况。

## 做法

1. **构建**：用 git worktree 建 `.worktree/isla-clause-screen3-20261201`，检出 isarch `9a5aebd3` 或之后的头，做 release 构建 `isarch`，cargo target 放在 worktree 内。不复制源码。
2. **输入**：新 IR `output/ir-regen27-20261130/` 及其全符号 TOML；复现方式照 [retest42](result-retest42.md)。clause 清单沿用上一轮的 345 项。
3. **档位**：短档程序限时 120 秒，外限 150 秒，`-T 32 --path-merging --path-cache-only`。
   - 低优先级，单任务 RSS 上限 16 GiB；
   - 由 scheduler 分配本机或 4090，不指定 preston；
   - `arm-error-fix48` 的 SD／LOAD 两小时运行优先，不要挤占它的槽位与内存。
4. **分类**：
   - 完成（耗时）；
   - 到限（最后在途 Sail 函数和源码行）；
   - error／panic／栈溢出／OOM／不支持（错误信息、首个出错位置、复现命令）；
   - 当前配置无编码。
5. **对比**：逐项与上一轮比较，列出由到限转完成、由完成转到限或出错（回退）、新出现的错误。回退项必须单独列出，附复现命令。
6. **到限项**：按卡点函数聚类，每类挑 1–2 个代表放宽到 600 秒补测。
   - 已知在处理中的不重复补测：VAESDM、AMO、FVFMATYPE／FVFMTYPE。
   - `[SPECULATION_REJECT_STATS]` 也按拒绝原因、站点汇总，和上一轮对比。

## 规则

- **只读运行**：不改源码、配置、模型；不提交 git、不 push。
- **不改的文件**：不动主工作区的 `STATUS.md`、`agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`。
- **判据**：不看根、路径、终态、叶子的数量本身。
- **长任务**：
  - 交给 scheduler，不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果；
  - 删目录前确认 scheduler 队列未引用；
  - 总时长上限 5 小时，到时把剩余项写进报告后结束；
  - 队列在推进，或 fix48 长跑占着槽位，都不算"无进展"。
- **无界循环**：若发现次数为不透明符号、无法证明有限的循环，记录下来，并在报告首段标出。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-clause-screen3.md`，中文：

- 先写结论：345 项完成、到限、出错、无编码各多少，与上一轮的变化，回退清单；
- 再写各类代表的位置和复现命令，以及拒绝原因统计；
- 最后写配置和全表位置。
