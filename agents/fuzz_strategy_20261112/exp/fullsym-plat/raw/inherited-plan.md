# 全符号平台开关实验计划

目标：在前态、指令字段均不加约束的条件下，分别观察非对齐、PMP、两者组合及 CLINT 地址对齐后的 LOAD/STORE 能否两小时完整结束。

范围：仅本目录配置、原始证据、报告和话题摘要；不改 Sail、IR、Isla 源码，不提交。使用 brief 指定的 2542b1f5 程序；当前源码 HEAD 后续变化不改变受测程序。

步骤：
1. 核对本地 MinimalConfig 构建、XiangShan 源码及 bundled NEMU 的可追溯配置。
2. V1 开非对齐；V2 PMP 名义64、可用32、G=10；V3 组合；V4 只把 Sail CLINT 基址/长度及对应符号内存区迁到香山 TIMER 的 0x38000000/0x10000。保持 clint_enabled=false，避免引入全零前态。
3. A/D 软件异常处理已与 false 一致，不加 dirty_update=true 变体。PMP usable_count 仅约束 CSR 写入，任意符号高位条目是否符合硬件只读零须明确列为限制，不钉值。
4. 每变体 LOAD、STORE 各一次，本机 T32/default/path merging/DAG-only/both/summary，程序120m、外限122m。每个命令独立受 systemd scope 的24GiB/无swap保护；不建立队列或后台脱离进程，回合内收齐退出。
5. 完整 DAG 各有界导出至少6份新代表，再用 --check-samples 完整 judge，逐字段核对结果；不把样本抽查当全域证明。

验证：读取 complete manifest、错误计数、末完整统计与计时组；保留精确命令、退出码、运行时长、采样RSS和scope事件。对照3d历史数据，不把异机/负载差异视为纯因果速度比。模型内部错误只计数。

未决：bundled NEMU 原构建配置是否可获得；平台参数本轮配置能否完全对齐；未完成项无完整 DAG，不进行其语义签收。
