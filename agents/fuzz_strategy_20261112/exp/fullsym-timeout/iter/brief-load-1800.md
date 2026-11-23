# 简报：LOAD 1800 秒探针（续 zero-extend，已合入 isarch）
现状：七个 LOAD 长根都通过 zero_extend@0，600 秒时 276、279 已过 163 项出口义务验证，耗时在错误叶认证（publish_arm_errors→check_arm_error→from_checkpoint→replay）。成功汇合 0。
任务：在 isarch 当前 HEAD 上跑 LOAD 1800 秒探针（`-T 64`，scheduler，public-Super-Server，RSS 64 GiB，外限只比程序限时多收尾时间），带 gdb 栈采样（每 30–60 秒）。报告：每根何时结束/汇合、是否出现完整 LOAD DAG、第六次扫描时间、最大热点家族及调用者。若出现新的 solver_unknown/拒绝，给原因与位置（不改代码，除非是一眼可修且有红测试）。若 600 秒后数据已足以判断就提前取消。
规矩：中文；不留脱离进程；不自己 commit；结果写 result-load-1800.md（先结论后例子）；回合内等 scheduler 结果。
