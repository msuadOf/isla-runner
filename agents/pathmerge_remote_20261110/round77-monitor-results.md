# 第77轮常驻监控收尾（2026-11-12）

第77轮因RFWVVTYPE内部SMT查询超时全停，已确认284/347，比启动前新增3项。progress最终为“已停止”，本轮21/66已收取：3 finished、2纯外限超时、1真错误、15取消，另45项尚未派发。driver已退出，三节点本轮isarch均0。没有修复或自动重跑，保留当前STOP和problem，交Claude决定下一步。

## 新增确认

| clause | 用例数 | 节点 | 完整秒数 |
| --- | ---: | --- | ---: |
| VCPOP_V | 34 | preston | 520.583 |
| NVTYPE | 40 | preston | 647.610 |
| MVXTYPE | 476 | public-Super-Server | 1477.794 |

三项错误、SMT超时、未完成路径、遗漏及pending-batches统计均0。MVXTYPE本轮1477.794秒比专题单跑1132.582秒更慢，但在1699秒外限内正常完成476条，正式主队列现已确认，后续不再重跑，除非有影响其行为的改动。

## 唯一真错误

- clause：RFWVVTYPE；节点public-Super-Server；实际运行91.519840秒。
- 错误原文核心：`SMT timeout during CheckSatAssuming ... after 60s (operation wall 62.667161651s)`。
- 位置：`extensions/FD/fdext_regs.sail 523:2–527:3`（SourceLoc file49）。合并尝试的调用位置另为`extensions/V/vext_fp_red_insts.sail 139:4–142:5`，不能与实际SMT超时来源混淆。
- error_count=1；143来自错误触发的监督取消，不是放行的纯墙钟超时。最终MERGE快照1902尝试／1850成功／13拒绝，原因smt_error1、state_effect8、retry_operand4；其余是缓存命中或尝试中统计，不能用13直接推出1902−1850。
- 最终problem.json已记录错误、来源和统计，materialized=true。现有证据能确认内部查询超时，尚未分析公式、修复方法或更换入口；没有把它归因为Z3错误或模型语义错误。

15项取消中12尚未启动，3已启动为VBREV_V（本机312.785秒）、VAESEF（preston622.495秒）、VAESDM（4090为88.530秒）；均无独立错误。未发现独立panic或未完成路径错误；取消和未派发项仍未验收。

## 本轮纯外限超时

VAESDF本机1699.927秒、MVVTYPE在4090为1700.056秒，均return124、无错误，符合既有纯外限超时继续政策。最长1700.055773秒（含监督收尾开销）。两项最后MERGE快照的拒绝次数与含该原因的clause数如下；拒绝本身不等于已证明超时根因。

| 原因 | 拒绝次数合计 | clause数 |
| --- | ---: | ---: |
| has_back_edge | 0 | 0 |
| retry_operand | 27 | 2 |
| incompatible_state | 0 | 0 |
| state_effect | 24 | 1 |
| step_budget | 18 | 1 |

VAESDF：step_budget18、retry_operand3；MVVTYPE：state_effect24、retry_operand24。仅这两项在本轮完整跑到外限，不能把其has_back_edge=0推广到剩余全部clause。

## 当前63项未确认

按主结果最新状态互斥分为47 timeout、15 interrupted、1 error。47项中45项仍是旧冻结isarch-vstart-domain的超时记录，只有VAESDF／MVVTYPE两项是round9本轮超时。下表为这47项各自最近一次纯超时的历史拒绝统计，版本混合，仅作分组索引，不是round9整体复验结论。

| 原因 | 拒绝次数合计 | clause数 |
| --- | ---: | ---: |
| has_back_edge | 7445 | 44 |
| retry_operand | 492 | 33 |
| incompatible_state | 151869 | 17 |
| state_effect | 23541 | 10 |
| step_budget | 72 | 4 |

完整分类名单与逐项数据见[处理后汇总](../../.worktree/integration-run-20261110/round77-monitor-summary.json)。known-slow现有63条deferred与未确认集合完全一致，新增确认均已解除deferred；驱动已按既有政策更新，监控无需补写known-slow。

## 常驻监控与资源

主Codex按照新指令常驻，4个周期各运行一次`codex exec -s read-only -m gpt-6.1-terra`，周期间由外部`sleep 300`等待。主会话先按nodes.conf采集三节点负载、isarch进程、内存、RSS和磁盘，terra只读给出结论；每周期一行[监控日志](../../.worktree/integration-run-20261110/monitor-20261112.log)，原始快照和只读报告在monitor-20261112/。03:58:40周期观察到progress已于03:53:54停止，满足退出条件；监控进程正常收尾。

四次采样任务RSS最高约10.15GiB（采样值，不是全程精确峰值），没有观察到32GiB RSS或磁盘／缓存触线。末次三节点可用空间最低约196.7GiB、缓存合计约35.4GiB，isarch均0；4090 swap几乎用满但可用内存约48GiB，不能据此判定本轮OOM。第八轮General候选仍不采用，round9及atomic冻结输入保持原状。主会话未向驱动发信号、未重启、未改Isla/Z3/配置/二进制。

下一步建议由Claude先决定RFWVVTYPE内部查询超时的取证与修复路线；处理好后再安排剩余63项，保留三个新增确认。当前STOP仍有效，不能直接重启绕过错误。
