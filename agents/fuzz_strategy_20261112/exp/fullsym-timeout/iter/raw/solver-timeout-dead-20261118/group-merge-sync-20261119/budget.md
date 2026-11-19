采用已签收的两套配置。分组合并 LOAD、STORE 原样复跑，逐路径 30 秒，程序 1800 秒，scheduler 外限 1900 秒。上一轮求解器策略的 live LOAD 原样复跑，逐路径 30 秒，程序 900 秒，scheduler 外限 1000 秒。三项均为 PMP=2、冻结 IR、4090、T32、32 GiB scope 和缺省 SMT 单次时限。各任务依次运行。
