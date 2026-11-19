# 共享合并历史语义签收计划

仅运行一次冻结 isarch-final：PMP=2、实际 r4 两输入、T32、逐路径30秒、包装900秒、scheduler外限1000秒。MemoryMax和RSS均190GiB，禁swap，不传MemoryOOMGroup。可用内存达标，daemon已退出，沿用scheduler前台单批次，开启continue-on-error/timeout，不重启daemon。

所有模型、配置、二进制及功能CLI沿用上次final-judge-15m；只新增本目录的任务包装、资源配置副本、观测数据和报告。没有源码/基础配置修改及Git写操作。

取得判定后逐字段比较关闭侧、历史模型与上次lazy签收；sample0未接纳，sample1接纳一次且guard/post唯一，前后寄存器/内存、terminal/result/ret_val完全一致才签有限PASS。探索不完整时明确范围。OOM、节点失联或单步30分钟无进展停止，不追加运行/内存。
