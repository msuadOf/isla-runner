# 旧梯度任务已停止

**本会话执行的旧方案已作废，不再继续 STORE 或其余梯度。** 当前 [brief.md](brief.md) 明确取代 [brief-v1-superseded.md](brief-v1-superseded.md)，新版已有独立会话执行。发现变更时只停止了本会话的旧监督器和 LOAD 第 1 级，不触碰新版进程、工作树、脚本或报告。本文件不是新版任务的交付结果。

| 旧版测量 | 是否结束 | 进程耗时 | 完整结束枚举的路径／类／解 | 峰值 RSS |
| --- | --- | --- | --- | --- |
| LOAD 原上限参考，class_cap=1／path_cap=4 | 预算内结束，partial | 约 230 秒 | 154／590／590 | 1,563,876 KiB |
| LOAD 第 0 级，省略上限，默认 1024／65536 | 两小时外限，退出 124 | GNU time 2:00:00；监督记录含轮询为 7205.05 秒 | 24／268／205885，均为已收尾部分，不是整项总数 | 2,106,320 KiB |
| LOAD 第 1 级，指令字段符号化，恢复原上限 | 因 brief 作废主动停止 | GNU time 141.24 秒 | 55／170／170，仅已收尾部分，不能签收 | 1,233,976 KiB |
| 其余级别与 STORE | 未执行 | — | — | — |

原上限参考有 68 条 excluded-region 错误、143 条路径采样截断，不能标完整覆盖 PASS。第 0 级只完成 24 条路径的终态枚举就耗尽两小时，compact 样本约 11.7 GB，至少表明终态枚举成本很高；不能据此说纯符号执行也要两小时，更不能说全符号 DAG 已完成。第 0 级峰值 RSS 约 2.01 GiB，未由内存或磁盘保护停止。

## 证据与边界

- [LOAD 原上限 run.json](load/reference-small/run.json)、[第 0 级 run.json](load/level-0/run.json)、[第 0 级 time.txt](load/level-0/time.txt)、[第 1 级主动停止记录](load/level-1/manual-stop.json)。
- 每级目录保存实际 command.json、场景与枚举配置、stdout／stderr、resources.jsonl、time.txt 与导出。`runs.json` 只对应本会话旧梯度，`runs/` 下的新版成本实验由另一会话管理。
- 第 0 级配置确实为 `-T 4`、enumeration_threads=4；GNU time CPU 1471%，表明旧枚举器会在多个执行路径内各启枚举线程。这是现有程序的实际行为，不能把总 CPU 占用称为只有四线程。
- 同机负载与资源逐次记录；这不是严格隔离的性能基准。
- 历史类数／向量摘要为 `historical-*.json*`。早期 `partial-sampling-comparison.json` 只按原始记录编号比较，编号会随线程交错变化；该草稿不证明语义守卫集合差。完整结构对齐未做完，不引用其中候选独有／参考独有数字作为覆盖结论。
- 本会话没有修改 Rust、Sail、scheduler、emu，也没有进行 Git 写操作。共享 result.md、status.md、findings.md 与 summarize.py 后来由新版会话更新，保留其当前内容，不回写旧稿。

停止时间与 PID 核对见 [v1-manual-stop.json](v1-manual-stop.json)。本会话的进程已确认退出，新版任务继续由其原会话处理。
