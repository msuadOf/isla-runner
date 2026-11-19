# 构造子解包回退实施计划

基线 fc7cc763，指定 perf/ctor-unpack-20261118 工作树，开始时干净。保留根仓所有既有修改；仅指定树改源码，按简报将报告和证据写入指定 iter 目录，不提交、不合并。

先用冻结基线 LOAD、T32、程序30秒／包装35秒／scheduler60秒复现，再增加默认关闭的通用诊断记录缺失载荷的标签与完整到达条件，离线普通SMT重放同一保存点。根据真实反例决定是否实施。若成立，TDD覆盖不可行臂、可行错误臂和独立义务证明，新增默认关闭开关；无SMT LOAD/STORE先短档再5分钟同T32对照。每次定位不超过30分钟无进展，OOM即止。

热点：executor.rs 的 Unwrap、executor/region_merge.rs 死臂、smt 义务、config/path_merge.rs、既有区域测试。证据、占比、风险与未验证项分别记录。实验复用运行中scheduler，队列项钉本机，使用既有continue-on-timeout与continue-on-error，不更改其它任务或线程数。
