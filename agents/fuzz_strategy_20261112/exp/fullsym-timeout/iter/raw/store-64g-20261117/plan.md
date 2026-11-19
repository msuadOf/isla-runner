# STORE 64GiB 整条运行：计划与准入结果

依据 [brief](../../brief-store-64g.md)，仅重复上一轮冻结 STORE，一次、T32、4090、程序 7200 秒、包装 7200 秒（TERM 后 5 秒 KILL）、scheduler 外限 7500 秒。只将本任务内存上限改为 64 GiB，不改共享默认、源码、模型或配置。

提交前核对物理内存、共享 daemon 的接续选项与冻结任务。节点失联、物理内存不足或单步 30 分钟无进展即停止；数据足够判断时提前结束。

## 准入结论

物理内存不足，停止在提交前；本轮没有创建可执行任务、没有追加共享队列、没有运行 isarch。数值与采集时刻见 [preflight-decision.json](preflight-decision.json)，原始节点输出见 [node-preflight.txt](node-preflight.txt)，scheduler 状态见 [scheduler-preflight.txt](scheduler-preflight.txt)。共享 daemon 的两项 continue 选项均已只读核对，不干预其他任务。

最保守选择是保留 64 GiB 实验定义并报告阻塞。没有改用本机、preston，没有缩小上限，也没有依赖交换空间让 64 GiB 任务进入物理内存不足的节点。

后续可选：准备物理内存显著大于 64 GiB 且有共享负载余量的 4090 节点后，仍按原定义只跑一次；或修订简报，明确更小上限或其他节点。当前不自动采用这些变更。
