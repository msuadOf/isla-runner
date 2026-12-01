# 简报：最新主线全量 clause 重筛（sol high，只读运行，2026-12-01）

## 背景

[clause-screen3](result-clause-screen3.md) 在 isarch `9a5aebd3` 上跑过一轮（345 项，217 完成）。之后主线陆续合入了：

- 错误臂局部反证；
- 浮点向量的上界记忆；
- 向量密码第一轮修复；
- 循环入口有限域；
- path merge 全部能合并第一批（汇合点后移、作用域、按值局部拆分、符号字符串、断言默认分流）；
- 内层汇合提前；
- 两个 SMT 开关的删除。

## 做法

1. **构建**：用 git worktree 检出 isarch 最新头（`e91f33ee` 或之后），在工作树内做 release 构建 `isarch`。
2. **输入**：IR 用 `output/ir-regen27-20261130/`，配全符号 TOML；clause 清单沿用 screen3 的 345 项；复现脚本照 screen3。
3. **短档**：程序限时 120 秒、外限 165 秒，`-T 32`，单任务 RSS 上限 16 GiB，由 scheduler 分配到 4090 或本机，不指定 preston。
4. **新口径分类**：
   - **完成**：DAG 为 `complete`，未完成路径为 0。正常终态和错误叶都算合法终态，Sail 断言失败属于错误叶，不算出错。
   - **到限**：写出最后在途的 Sail 函数和行号，以及未完成路径数。
   - **出错**：只有执行错误、panic、栈溢出、OOM、RSS 保护终止、"不支持"这几类，写出错误信息、首个出错位置、复现命令。
   - **无编码**：当前配置下没有编码。
5. **对比**：与 screen3 逐项对比，单列以下几类：
   - 由到限转为完成；
   - 由完成转为到限或出错（回退），附复现命令和首个差异站点；
   - 口径变化导致的重新归类，例如原来 7 项 Sail 断言的情况。
6. **重点复测**：以下各项在 600 秒档复测，与 screen3 对比：
   - STORECON、VLXSEGTYPE、VSXSEGTYPE、VLRETYPE：峰值 RSS、任务数、排队数。上一轮这几项超过 16 GiB，判断根子在分叉没合并。
   - AMO：未完成路径数、两处热点（`checked_mem_read@13`、`translateAddr`）的原生查询次数与耗时。
   - FVFMATYPE、FVFMTYPE 等仍到限的浮点向量 clause。
7. **到限聚类**：按卡点函数聚类，每类挑 1–2 个代表跑 600 秒补测；汇总 `[SPECULATION_REJECT_STATS]` 的拒绝原因，与 screen3 对比。

## 规则

- 只读运行：不改源码、配置、模型，不提交 git，不 push。
- 不改主工作区的 STATUS.md、agents/findings.md、docs/RESULTS.md、specs/TODOs.md。
- 终态数、根数、叶数不作好坏判据。
- 长任务交给 scheduler，不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。总时长上限 5 小时，到时把剩余项写进报告后结束。`/data1` I/O 忙时，运行产物可以放内存盘，用完即清。
- 并行任务 crypto-regress50 第三轮在用 4090 和本机，注意资源。
- 报告：写到 `agents/path_merge_calibration_20261128/result-clause-screen4.md`，中文，专业词汇保留英文。先写结论：完成、到限、出错、无编码各多少，与 screen3 的变化，回退清单；再写重点复测和拒绝原因统计。
