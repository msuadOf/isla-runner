# 简报：clause 短档筛查续跑剩余 305 项（sol high，只读运行，2026-11-29）

## 背景

[第一批筛查](result-clause-screen.md)只跑了 40／345 项，因 scheduler 没有余量（4090 被 `c-2h-now` 的 LOAD 长跑占用）在 30 分钟无新槽位后停止，剩余清单在 `/data1/baiyifan/tmp-codex/clause-screen-20261129/batch-remaining.json`。

第一批发现的两处配置缺口已由 Claude 修在 isarch `edc514af`（`isla/configs/riscv64_xiangshan_fullsym.toml`）：
- `[const_primops]` 加 `sys_enable_experimental_extensions = false`；
- `[constraints].initial` 加 `"= ((_ extract 0 0) PC) #b0"`。

Claude 已在本机用打了这两行的冻结场景复测：BTYPE、C_BEQZ 完整出 DAG（约 8 秒），BITYPE 归为 `no-encoding-in-current-config`。

## 做法

1. 沿用第一批的入口、冻结 IR、`isarch-d995a40c` 二进制（核对 SHA-256），**场景改用打了上述两行的冻结 `scenario.toml`**（在原冻结副本上加这两行，其余逐字节不变；另存一份新目录，不覆盖第一批的输入）。
2. 跑剩余 305 项，再补跑第一批里出错的 BTYPE、C_BNEZ（确认修复），其余第一批结果沿用。配置同第一批：`-T 32`、程序限时 120 秒、外限 150 秒、低优先级、单任务 RSS 上限 16 GiB，scheduler 自行分配本机／4090。
3. **等待规则**：`c-2h-now` 长跑在跑时 scheduler 没有槽位属于预期，不算"无进展"；只要队列在推进或长跑仍在跑，就继续等。总时长上限 4 小时，到时把剩余项写进报告后结束。
4. 分类同第一批：完成（耗时）、到限（最后在途 Sail 函数＋源码行）、error／panic／栈溢出／OOM／不支持（错误信息、首个出错位置、复现命令）、当前配置无编码。到限项按卡点函数聚类，标出 `vmem_read_addr`／`vmem_write_addr` 分段循环（主题 A）、`csr_name_map`／`hex_bits`（已派 `csr-callback6` 修）与其他。
5. 若到限项中有非上述两类的新卡点，每类挑 1–2 个代表放宽到 600 秒补测。

## 规则

- 只读运行：不改源码、配置、模型；不提交 git、不 push。
- 不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。删目录前确认 scheduler 队列未引用。不要挤占 `c-2h-now` 的内存。
- 若发现次数为不透明符号且无法证明有限的循环，记录并在报告首段标出。

## 汇报

`agents/path_merge_calibration_20261128/result-clause-screen2.md`，中文：先结论（345 项合计完成／到限／出错／无编码各多少；与主题 A 无关的问题按类列出，每类给代表 clause、位置和复现命令），再写配置、全表位置。
