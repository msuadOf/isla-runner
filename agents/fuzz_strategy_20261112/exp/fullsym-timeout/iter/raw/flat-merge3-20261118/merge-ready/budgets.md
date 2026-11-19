候选 0bc1af75、ITYPE 参照 ddddefc8。全部 4090、T32、32 GiB scope。ITYPE 逐路径 30 秒、包装 40 秒、外限 60 秒。LOAD/STORE 逐路径和程序各 120 秒、包装 130 秒、外限 150 秒。PMP=2 逐路径 30 秒、程序 1800 秒、外限 1900 秒。

诊断补测沿用逐路径／程序／包装／外限 120／120／130／150 秒、4090/T32。两个 ddddefc8 同候选默认加 defer＋lazy 的设置。两个 0bc1af75 用历史冻结配方，额外为 step_budget=8192 和 witness_eval=true，合并策略仍缺省。
