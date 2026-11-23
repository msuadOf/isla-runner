# 简报：RAM 读取前确定字节数的联合有限域推导（read_mem_byte_count → combined_values）
上一轮（result-within-clint.md，已合入 isarch）：LOAD 七个原始长根 732 秒内汇合；五个后继越过 CLINT 宽度检查后，1800 秒内最后 25 条栈全部在 `read_mem_byte_count → combined_values`（普通 RAM 读取前确定字节数）；未发布完整 LOAD DAG，峰值 RSS 11.95 GiB。STORE 基线四个长根 550 秒内全部汇合（未发布 STORE DAG；450–600 秒多在原生检查与错误叶回放）。
任务：同方法（先看为何慢：候选数、相关断言规模、是否对同一字节数重复推导，参考 fd-project/fd-project2 的做法：相关断言复用、重写缓存、结构性剪枝），红测试→修→新旧等价对照；然后 LOAD 1800 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB，外限只多收尾），带 gdb 采样；报告是否出现完整 LOAD DAG，否则给新阻塞位置与原因。若 LOAD DAG 出现，再对 STORE 同样跑 1800 秒。注：上轮报告提到“一项既有算术有限域测试修改前后均失败”，请查是哪项并说明是否已有问题（不顺手大改）。
分支 perf/read-mem-bytes-20261123，工作树 .worktree/isla-read-mem-bytes-20261123（基于 isarch 当前 HEAD）。
规矩：中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；回合内等 scheduler 结果；结果写 result-read-mem-bytes.md（先结论后例子）。
