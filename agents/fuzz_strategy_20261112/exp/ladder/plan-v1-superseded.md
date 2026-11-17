# LOAD / STORE 符号化梯度实施方案

本方案已作废：对应 [旧 brief](brief-v1-superseded.md)，已在发现新版替换后停止本会话进程。新版任务由另一会话执行，以 [当前 brief](brief.md)、[result.md](result.md) 为准。旧测量与停止证据见 [v1-stopped.md](v1-stopped.md)，不得恢复本方案。

以下保留旧实施方案：只写本目录。先做 LOAD 全梯度，再做 STORE；同一时间只运行一个本实验 isarch。程序、IR、基线配置只读，不改 Rust、scheduler、其他工作树或 Git。

## 范围与步骤

1. 核对 `output/pathid-free-x1/run.py`、`sv39.toml` 和现行 Rust 配置／执行入口。
2. 当前程序晚于旧导出，因此先各做一次原上限参考导出（class_cap=1、path_cap=4），保留旧 590／592 类作为历史比较。
3. 第 0 级省略 class_cap／path_cap，使用现有默认 1024／65536。输出采用现有 compact_jsonl，避免逐条重复完整寄存器结构。对比守卫向量集合；有限上限仍须报告截断，不能冒充全枚举。
4. 第 1 级删除固定指令 CLI，沿用 `symbolic_args_from_types` 的 LOAD／STORE 构造子和既有编码检查。opcode 由构造子确定，寄存器、立即数、宽度保持符号。
5. 第 2 级仅放开 mstatus 位 18（SUM）、19（MXR）及 Machine／Supervisor／User；第 3 级删除 satp 默认值，用 pin_mask 只固定 MODE=Sv39；第 4 级删除 PMP 两个族寄存器的具体默认值。
6. 第 0 级不在预算内完成时，后续使用原上限并明确覆盖局限。第 1—4 级失败／超时即停止该 clause 后续级别。

## 预算与证据

- 每次 `-T 4`、`enumeration_threads=4`；沿用 qfaufbv、SMT 5 秒和随机种子 42，不加执行／分叉上限。
- 外层 GNU timeout 7200 秒，内部 `--timeout 7200s`；`/usr/bin/time -v` 保存峰值 RSS。每 15 秒采集负载、可用内存、磁盘余量及日志／样本增长。
- 30 分钟没有有效输出增长则停止。忽略内容完全不变的周期统计快照，防止心跳掩盖卡死；统计发生变化属于进展。
- 磁盘不足 10 GiB 时停止本实验，记基础设施中断，不判语义不收敛。
- 保存每级配置、实际 argv／环境覆盖、stdout／stderr、time、资源采样、导出与摘要；中断保留部分产出。
- “预算内结束”与“完整正确”分开：E-cfg 历史已有 excluded-region 执行错误，不能把 partial 标 PASS，不能直接推荐为完整 DAG 缓存。

## 交付与未决问题

`result.md` 先列各级符号化程度、耗时、类数及停止原因，再给完整指标、采样集合差、方法和局限。推荐只限本次实际达到的符号化／采样范围。若守卫目录结构不同，不强行按类号或 JSON 键顺序比较；按路径签名与守卫记录的父链、位置和值生成可核查集合。
