# 首次启动失败及共享调度影响

本轮首项dedup-20261116-1940-diag-store在本机启动退出127，没有启动isarch：command_task在本机直接执行已有cwd，inputs声明不会自动把输入铺入本机cwd；遗漏launch.sh等输入链接。远端会stage输入，因此之前只参照远端任务模板不足以覆盖本机入口。

该失败遇到当时daemon缺少continue-on-error，触发全局停止。事故快照保存于scheduler-incident-queue-status.json／results.jsonl／status.json／progress.json，旧run由sched_ctl正常归档到scheduler/runtime/daemon/history。受影响条目：

- ablation-v3-formal-load-42-20261116-052959：4090在途任务被取消，退出143，已运行14546.881秒。
- ablation-v3-formal-load-314159-20261116-052959：preston在途任务被取消，退出143，已运行11862.728秒。
- ablation-v3-formal-store-42-20261116-052959与ablation-v3-formal-store-314159-20261116-052959：排队条目随全局停止取消（130，未分配节点）。

本轮没有删除或覆盖这些任务的输入、输出和历史日志，没有擅自重投这些长跑。已补齐本轮全部本机输入链接；在用户通知维护之前，曾执行一次sched_ctl start恢复服务，正常保留旧run与已有结果，仅重投本轮诊断r1。此后用户明确接管daemon维护并修continue-on-error，本轮不再重启或stop，只等待维护结束。

后续每份任务在提交前校验声明输入存在，cwd内链接可读；最多同时两个探针。此事故与SMT去重正确性、性能结果分开记录，不能因后续探针成功而隐去对其他任务的影响。

后续只读状态已观察到用户维护后的队列重新出现上述ablation任务的-r2条目；本任务没有对这些重投作完成或进度恢复承诺。新daemon的continue-on-error已在候选提交前确认生效。
