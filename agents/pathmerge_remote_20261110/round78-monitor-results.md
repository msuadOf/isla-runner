# 第78轮2h重跑与常驻监控收尾（2026-11-12）

第78轮已因VFUNARY1内部SMT查询超时全停，未新增确认，仍284/347。授权范围62项（47历史超时＋15第77轮取消，排除RFWVVTYPE），最终只收取16项：1真错误、15取消，46未派发。没有任务跑到7200秒，不能把本轮称为“2h后仍超时”，也不能据此判断2h预算是否够用。当前STOP／problem保留，修复和接续交Claude决定；没有自动修复、换二进制或重跑。

## 唯一新真错误

- clause：VFUNARY1；节点public-Super-Server；实际运行288.064577秒，返回143、error_count=1。
- 错误核心原文：`SMT timeout during CheckSatAssuming ... after 60s (operation wall 60.80917421s)`。
- 来源：`extensions/FD/fdext_regs.sail 523:6–523:23`（SourceLoc file49）。与第77轮RFWVVTYPE错误在同文件、同一Sail行，具体子表达式范围不同；尚未分析公式或证明两者根因相同。
- 返回143来自错误后的监督取消，不是7200秒纯外限。problem的materialized=true，完整错误、统计与来源已留在当前run/problem.json。
- 最终MERGE快照：attempts12167、successes12089、failures32、candidate_attempts12155、negative_cache_hits11；拒绝原因为smt_error8、state_effect12、retry_operand12。这些是本错误项的统计，不是2h超时项的原因分布。
- 首周期曾只看到2次合并smt_error、任务error_count仍0，terra仅作警示并继续；实际执行错误出现后由原调度器全停，符合“合并拒绝只记录、真错误全停”。未发现其他独立panic、Poison、unknown_extern或未完成路径错误。

15项取消中12未启动，3已启动但无独立错误：VAESDM／本机286.511秒，VXTYPE／preston286.224秒，VVCMPTYPE／4090为286.347秒。另46项尚未派发。当前所有63项未确认的最新状态为36历史timeout、25interrupted、2error（原RFWVVTYPE及本次VFUNARY1）；这些历史timeout尚未取得本轮2h重跑结果。

## 2h超时与CPU证据

本轮纯7200秒超时数为0，因此没有该类clause的末条统计、拒绝分布或“2h内SMT持续占满CPU”的实测结论。已确认的直接证据是VFUNARY1的单次CheckSatAssuming内部60秒限时、实际操作wall60.809秒。不能仅由高CPU把全部运行时间归因SMT，也不把尚未跑满2h的取消项标成2h超时。原始统计及完整名单见[处理后汇总](../../.worktree/integration-run-20261110/round78-monitor-summary.json)。

## 冻结输入与授权

始终使用isarch-integration-round9＋冻结atomic库、原round2 IR及vstart配置、default／T32；没有采用第十一轮产物。本轮开跑前7项用例数／状态与第77轮一致，53旧行为全部接纳且后态一致。每clause外部墙钟7200秒来自用户2026-11-12明确授权，现行wall-timeout.json保留该来源；旧1699秒依据在wall-timeout-before-round78.json，不乘系数。

62项清单及顺序见round78-unconfirmed-status.json／round78-queue-order.json，最重14项浮点／MVVCOMPRESS后置，MVVCOMPRESS末尾。本轮已确认284项不重跑，RFWVVTYPE按用户指示排除，旧STOP的授权归档证据在round78-stop-authorization.json；其原错误从未宣称已修。新VFUNARY1的STOP仍生效。

## 监控及资源

主会话已按要求常驻；两周期通过`codex exec -s read-only -m gpt-6.1-terra`检查，周期间外部`sleep 300`。采样证据在monitor-round78-20261112/，一行摘要追加到[同一监控日志](../../.worktree/integration-run-20261110/monitor-20261112.log)。06:26:37周期看到本轮已于06:23:13停止、driver退出、三节点本轮isarch均0，按退出条件交接。未干预驱动或他人专题进程。

两次采样的任务RSS最高约11.46GiB（非全程精确峰值），可用磁盘最低约196.5GiB，三节点缓存合计约35.7GiB，未观察到32GiB RSS／磁盘／缓存触线或OOM证据。本机首周期1分钟load约104.9/128、可用内存约207.8GiB；本机预约64及external56保持，另两节点预约32／32，未改变QoS或缩减其他任务预留。other_isarch采样未见独立isarch，不据此调整预留或断言另一专题未活动。

known-slow中63条deferred与63未确认集合一致；没有本轮2h超时需补写。原驱动仍按既有政策保存已发生结果，监控没有修改known-slow、模型、IR、配置、二进制或Z3安装。监控30分钟真实进度门槛及CPU差分五项测试真实red后全部green，未把无新结果当作卡死；本次退出原因是明确执行错误和已停止状态。

下一步建议Claude先将VFUNARY1这份同文件行523的内部查询超时证据交循环专题核对，决定修复与接续方案，再继续尚未完成的2h重跑。284项确认保留，新二进制不由本会话自动部署。
