# 无 SMT 内存归因计划

只读核对冻结 bf1ef7a2 分支及上轮 isarch-final，沿用原 IR、完整配置、T32 与原实验开关。不修改 Isla 语义，不做 Git 写操作。

首档：public-Super-Server 单项，程序墙钟及逐路径 60 秒，包装 70 秒，scheduler 120 秒，64 GiB scope，swap=0。使用已安装 tcmalloc；外部诊断共享库每约 10 秒取堆快照、分配器统计、RSS/smaps。仅设置外部工具环境变量，继承冻结分支必需的旧实验变量，不新增 Isla 开关。

先核对历史 queue/active/retained 和逻辑分账，再按分配栈分 Rust/Z3，使用 allocator totals 对账；数据够则停止，不够依简报升至 100 秒。报告区分存活分配、保留空闲、剖析器自身与其它驻留页，避免把累计分配或虚拟地址空间误作 RSS。终态、队列和区域进度多时间点拟合只作相关性；最小通用修正仅描述。

本机内存足够，另一 controller 仅占 4090；独立本机 scheduler 配置从既有已验证本机配置复制，只作用本任务。若出现节点 owner 冲突，复用活动队列，绝不移除锁。

60 秒精确 profiler 仅约 0.5 GiB、无热点轮次，开销过大；按简报升到 100 秒，改为分配器内建 512 KiB 存活对象采样。程序 100 秒／包装 110 秒／scheduler 130 秒，同本机、T32、64 GiB、原冻结输入。第一次缺输入链接未执行，第二次 observer 读取不支持的 metadata 属性启动即 abort；都不是模型错误，保留结果。metadata 改读 GetStats，非静默回退。

## 收尾

已完成历史census、60s精确堆剖析、100s低开销采样、栈归类／对账／多时间点拟合和通用修正方向。主因是Rust合并历史深复制，数据足够不再升档。4请求全部退出；无生产代码或Git写操作。详见本目录status.md及iter/result.md「无SMT内存归因」。
