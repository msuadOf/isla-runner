# 状态

2026-11-14：**本机T32十项诊断已执行完并收尾，报告和归因已更新。** 按 [brief-local.md](brief-local.md) 一次性例外，每项T32、并发最多2项、外层360秒；10:28:58–10:44:36，入口退出0，十个payload均已不存在。没有脱离进程，没有动T1或做Git写操作。

- 完整6项：E-cfg LOAD／STORE、指令字段、satp、PMP、CLINT；schema3 complete，摘要错误／SMT超时／未完成／遗漏均0。
- 外限3项：combined5 LOAD、fullsym LOAD／STORE；终态日志分别为2318/153、2332/132、3736/173（正常/模型异常），仍是部分，未生成完整DAG。
- 启动失败1项：priv LOAD，固定ld译码get_xLPE遇到Hypervisor模型异常，退出1；不作为性能结果。
- (a)+(b)证据明确：全符号LOAD拒绝80.79%为状态不兼容，另有TLB索引重试不进入合并；24万次真实查询反复累积成本。(c)完整语义类数和因果可省路径比例仍未知。

交付见 [result.md](result.md)、[十项证据表](local-evidence.md)、[结构化数据](inputs/local-runtime-summary.json)、[执行结果](inputs/local-batch-results.json)、[一次集中核对](inputs/local-validation.json)。问题1–5、改进排序及局限均已写入报告；旧报告留在 [result-before-local.md](result-before-local.md)，T4中止轮不计结果。后续优化仅列建议，本批不实施或补跑。


## 2026-11-14 第 2b 块语义补验完成

按简报判据通过：旧582/582份 corpus entry 被新DAG接纳且后态一致，新71/71类代表自认证和第1块baseline反向认证通过。旧代表命中新78类，其中8类各接纳64个旧代表，且更新槽位0–63全部有见证；另70类各1份。新导出71类，余7类仍在DAG内并已认证。146条路径口径已追加作废订正，未证明全输入域／未跑改后全符号诊断。只读程序，无生产改动或Git操作；本机T32，成功步骤均≤180秒，两次主动取消分别181.959／792.511秒，全部退出。[完整报告](impl-2b-result.md)、[逐类解释](impl-2b-evidence/class-explanation.md)。

2026-11-14 第3b块：实现与定向测试完成，E-cfg改后超时且资源增长，未生成完整DAG；双向judge未验证，后续全符号LOAD／STORE按异常停止。待定位，不接纳候选、不提交／合并。[结果与证据](impl-3b-result.md)。


<!-- impl-4-current -->
**全符号第4块（实施中）**：以Isla `4c3557c4` 建立 `.worktree/isla-timing-20261114`，正在增加逐区域／真实SMT耗时诊断；先取得原fullsym LOAD／STORE数据再选通用优化。独立target、不提交，保留主线、3e程序与已有修改。[计划](impl-4-evidence/plan.md)。
