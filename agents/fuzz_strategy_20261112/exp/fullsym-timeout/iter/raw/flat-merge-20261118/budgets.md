# 首档预算（提交前）

六项各 T32，4090 串行：LOAD/STORE × recursive/flat-unordered/flat-ordered；同二进制、同完整配置、同 IR，lazy/defer/witness 全开。程序逐路径预算30秒，包装墙钟30秒、TERM后至多5秒清理，scheduler外限60秒。取共同30秒测量窗；不使用先前不同节点/线程数结果算加速比。沿用现有32GiB scope保护，物理62.46GiB以内。提交到现有watch队列，保留其他项；两项continue选项均已启用。发生OOM即停止本轮后续任务，不自动升档。
