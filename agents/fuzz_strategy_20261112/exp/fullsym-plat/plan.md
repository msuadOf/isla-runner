# 全符号平台开关实验计划

目标：在前态、指令字段均不加约束的条件下，分别观察非对齐、PMP、两者组合及 CLINT 地址对齐后的 LOAD/STORE 能否两小时完整结束。

范围：仅本目录配置、原始证据、报告和话题摘要；不改 Sail、IR、Isla 源码，不提交。使用 brief 指定的 2542b1f5 程序；当前源码 HEAD 后续变化不改变受测程序。

步骤：
1. 核对本地 MinimalConfig 构建、XiangShan 源码及 bundled NEMU 的可追溯配置。
2. V1 开非对齐；V2 PMP 名义64、可用32、G=10；V3 组合；V4 把 Sail CLINT 基址/长度、对应符号内存区及必要的 MMIO PMA 窗口迁到香山 TIMER 的 0x38000000/0x10000。保持 clint_enabled=false，避免引入全零前态。
3. A/D 软件异常处理已与 false 一致，不加 dirty_update=true 变体。PMP usable_count 仅约束 CSR 写入，任意符号高位条目是否符合硬件只读零须明确列为限制，不钉值。
4. 每变体 LOAD、STORE 各一次，本机 T32/default/path merging/DAG-only/both/summary，程序120m、外限122m。每个命令独立受 systemd scope 的24GiB/无swap保护；不建立队列或后台脱离进程，回合内收齐退出。
5. 完整 DAG 各有界导出至少6份新代表，再用 --check-samples 完整 judge，逐字段核对结果；不把样本抽查当全域证明。

验证：读取 complete manifest、错误计数、末完整统计与计时组；保留精确命令、退出码、运行时长、采样RSS和scope事件。对照3d历史数据，不把异机/负载差异视为纯因果速度比。模型内部错误只计数。

未决：bundled NEMU 原构建配置是否可获得；平台参数本轮配置能否完全对齐；未完成项无完整 DAG，不进行其语义签收。

## 2026-11-15 新版 brief 执行修订

上文是接手时已有的四变体计划，尚无其运行证据；现以 [brief.md](brief.md) 为准。

1. 用干净的主线 `78a2f132` 构建 release isarch，目标目录 `.tmp/fullsym-plat/target`，不改源码或 Git。
2. LOAD／STORE 先直接使用基础配置全部取值；保留九段 PMA、PMP 64/32/10、CLINT、非对齐及既有合法域，不添加 override 或前态约束。指令字段全符号。
3. 本机 T32/default/path merging/DAG-only/both/summary，120m 内限、122m 外限；每项独立24GiB scope、禁 swap，最多四项并行。实际触发内存保护时再按 brief 调至34GiB并保留原证据。
4. 若主运行未完整，从旧 fullsym 逐项累计加入非对齐、PMP、九段PMA、CLINT；每步 LOAD／STORE 各一次。若主运行完整，仅补非对齐／PMP对照。对照配置变化逐项记录，避免把其他前态差异归为某个平台项。
5. 每项保留命令、退出／manifest、RSS采样、终态、区域拒绝、直接槽和计时。完整项由Rust有界导出至少六份新代表，再用同一新DAG做完整judge；范围只限抽查输入。
6. 输出 result.md、raw/，局部同步话题与全仓摘要。全部运行在本回合内收尾；不改模型、IR、Isla源码、T1目录或他人工作树，不提交。

执行调整：主LOAD已记录真实SMT超时，按 `path_cache.rs` 的完整性条件，errors>0即不能产出complete；因此不改变主运行预算，同时用剩余两个名额启动旧fullsym对照。并发上限仍为四项。该调整仅重叠独立运行，未提前取消主运行或按进度预测失败。

并行收尾调整：旧LOAD的有限judge与后续非对齐LOAD／PMP STORE独立，可同时运行；主两项在122分钟外限退出并确认scope为空后启动这两项。保持总并发<=4、每项原预算和全部配置值，不等待无依赖的语义抽查才开始下一项探索。
