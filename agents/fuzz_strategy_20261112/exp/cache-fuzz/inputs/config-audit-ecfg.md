# E-cfg缓存实验配置边界

2026-11-13用户指定，配置逐字复制自 `.worktree/isla-randfill-20261112/output/pathid-free-x1/sv39.toml`，本轮快照为[sv39-ecfg.toml](sv39-ecfg.toml)。IR及export命令来源见[来源记录](ecfg-source.json)和[run.py副本](pathid-free-x1-run-reference.py)。本轮不改IR，不合入randfill或testcase L2/L3。

- satp固定为0x8000000000080200：MODE=8、ASID=0、根PPN=0x80200；不再开放satp根PPN。
- 全部GPR由target符号化；未传CLI具体前态。LOAD编码0x0000b103、STORE编码0x0020b023固定为用户批准的指令形态，指令字段不再全符号。现场LOAD的582份代表中x1有67个不同取值，数值多样性不等于覆盖证明。
- 当前特权级固定Supervisor，mstatus按原配置全位pin为0x0000000a00040000；PMP cfg64项均0x1f、addr64项均全1。PMP配置变化／拒绝及其他特权／mstatus取值不在本轮覆盖范围。
- clint_enabled=false；内容区和PMA按XS DRAM设置，RAM为[0x80000000,0x80000000000)，harness在内容层排除，页表区[0x80200000,0x80203000)保留符号内容。低端设备内容区按原文件排除；不接emu，不新增硬件覆盖结论。
- 其他CSR默认值、扩展开关、原始内存区均保留原文件。本配置是限定场景，不能称整台机器或Sv39全符号。
- T4／枚举4线程、qfaufbv、SMT5秒、class_cap=1／path_cap=4／stride1按来源export设置；冻结缓存程序没有randfill的samples-random-seed选项，因此省略该选项，fuzz loop仍用fuzz-seed42。探索内部120m、外层7200秒，未传任何PPN偏好。

来源export和本轮R9缓存程序均记录68条排除内容区错误，manifest为partial；本轮LOAD/STORE各148条完成路径、582/584类，不能继承来源树154路径、590/592类的计数。本轮验收以同次现场目录与缓存恢复目录对照为准，且仅覆盖path_cap=4实际导出的类集合。缓存与完整探索结果必须分开签收。
