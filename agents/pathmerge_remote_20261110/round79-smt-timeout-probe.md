# 第79轮：单次SMT放宽到10分钟的探针结果

**两项都没有正常结束。** 冻结round9＋atomic、default／T32、同IR与配置，单次SMT上限600秒、整clause外限7200秒：RFWVVTYPE在本机跑到2h外限（监督总耗时7216.554秒）仍未完成，采样峰值RSS107.07GiB，未记录600秒operation超时；VFUNARY1在4090运行1909.141秒后仍因600秒内部SMT超时失败，采样峰值15.52GiB。VFUNARY1记录6条打满600秒的operation，最长601.806589秒，全部仍在fdext_regs.sail行523，未观察到其他超时行。成功调用没有逐次计时，不能给出它们的最大耗时。此探针未使两类clause在2h内跑完，不自动推广参数或导入主队列。

## 两项结果

| clause | 指定节点 | 结果／退出码 | 记录用时 | 完成用例数 | 采样峰值RSS | 最低可用内存 |
| --- | --- | --- | ---: | --- | ---: | ---: |
| RFWVVTYPE | 本机public-Super-Server | 纯外限timeout／124 | 7216.554s | 未报告 | 107.07GiB | 108.73GiB |
| VFUNARY1 | public-4090server | SMT执行错误／143 | 1909.141s | 未报告 | 15.52GiB | 32.75GiB |

RFWVVTYPE的外限配置始终7200秒，总记录7216.554秒包含监督收尾；execution_confirmed=true、timed_out=true、cancelled=false、error_count=0、problem=null。调度入口因--continue-on-timeout退出0只表示调度闭环结束，不表示clause成功。VFUNARY1的143来自执行错误后本子运行的监督取消，不是2h外限或OOM；该项错误未取消另一探针，两项均已结束。没有完成用例数输出，不将未知记成0条或PASS。

## SMT慢调用位置与次数

VFUNARY1去重后的6条operation上限记录均为600秒，其他上限记录0：4次CheckSatAssuming、2次CheckSat。

| 实际SourceLoc | 记录数 | operation类型 | 最长operation wall |
| --- | ---: | --- | ---: |
| extensions/FD/fdext_regs.sail 523:2–527:3 | 3 | CheckSatAssuming 1、CheckSat 2 | 601.199352s |
| extensions/FD/fdext_regs.sail 523:6–523:23 | 3 | CheckSatAssuming 3 | 601.806589s |

导致执行退出的错误为`SMT timeout during CheckSatAssuming ... after 600s (operation wall 601.047343582s)`，在523:6–523:23。其余为合并尝试拒绝后继续执行的记录。统计按REGION_SMT_REJECT／SYM_EXEC中operation、位置、上限、wall属性去掉同一错误重复打印，不把超时SMT2文件头重复计数，也不把一次外层拒绝传播的次数当作独立operation数。最终MERGE的smt_error=7与6条operation记录统计口径不同。

所有已记录超时都在同一Sail行附近；未记录其他文件／行位置超时。这只覆盖超时记录，不能排除其他位置存在慢但成功的调用。启用--timeout-smt-output file、--timeout-smt-dir output/timeout-smt，SMT2与大产物留原节点，未取回。R9现成输出未给成功SMT调用逐次耗时，所以最长成功调用及完整延迟分布未知，没有以单个冷普通check的25.78秒替代实际执行耗时。

RFWVVTYPE没有记录打满600秒的operation，但持续计算到外限。21轮采样中可计算的CPU增量约19.8–27.7核，日志持续更新；不是凭无新结果判断卡死。合并尝试从运行406秒时2957次，增加至7200秒时4724次；末段约354秒新增28次，吞吐明显变慢。完整趋势在探针rfwvv-progress-trend.json。现有数据说明执行持续推进且总耗时／内存很大，不能仅凭这些计数确定究竟哪条成功query最慢，或将全部CPU归因SMT。

## 最后统计快照

| clause | MERGE尝试 | 成功 | 拒绝 | 拒绝原因 |
| --- | ---: | ---: | ---: | --- |
| RFWVVTYPE | 4724 | 4686 | 12 | state_effect8、retry_operand4 |
| VFUNARY1 | 25830 | 25736 | 31 | smt_error7、state_effect12、retry_operand12 |

最后FORK总数分别143、487；MERGE／FORK／ARM_UNSUPPORTED完整快照保存在独立results和探针final-summary.json。尝试、成功、拒绝包含不同阶段和缓存统计，差值不等于未完成路径数量。

## 资源与普通默认值

本探针按用户授权取消32GiB RSS限制，以两台使用节点的MemAvailable20GiB底线、Linux OOM计数增加全停保护；普通调度默认仍为32GiB，主nodes.conf未改。两项最低可用内存分别108.73／32.75GiB，未触底线，已记录OOM计数均0，协调器stop_reason=null；没有因RSS超过32GiB提前终止。RFWVVTYPE的107.07GiB实际内存开销是本次实验必须保留的资源结果。

为表达该单轮例外，仅在scheduler/native/common.py增加配置验证、controller.py传递resource_limits、worker.py和local.py执行独立资源检查，新增test_resource_policy.py；普通任务未设置例外时保留原行为。TDD真实1失败／4错误后green，完整scheduler123项通过（76.833秒）。没有修改Isla、Z3、模型、IR或默认求解参数。

## 隔离、监控与结束时间线

两项各用现有run_remote入口、各自固定--node、独立运行与日志目录，未启动主队列driver。coordinator PID/SID2279988、PPID1，两个入口2279989／2279990各独立SID；实际argv、资源配置及atomic maps见探针launch-verification.json。冻结输入为integration-bin-loopregion-20261111/isarch-integration-round9、实测z3-atomic-20261111/lib、pathmerge-ir-20261110-round2/rv64d.ir及原逐clause配置。

主会话常驻完成21轮只读terra复核，周期间shell sleep300，一行摘要追加monitor-20261112.log，快照／报告在探针monitor/。最终一次采样跨过外限退出交接：采样先读到RUNNING、随后isarch已退出，terra曾判需交接；最终原生结果证据已确认纯外限124，不是失联、卡死或OOM。RFWVVTYPE入口10:11:53已结束、coordinator10:11:54已结束；监控追加stop-probe标记在10:12:22，晚于两个入口结束，未提前截断任务。

协调器在探针结束时确认主STOP／progress／启动记录内容全程保持基线。之后另一会话等保护退出，于10:11:57启动round80并更新这些文件；本次收尾读到该新状态，没有回滚、覆盖或干预。主确认仍284/347，本探针不写主results／final-status／known-slow，不自行把10m加入主队列。

完整处理数据：`.worktree/integration-run-20261110/round79-smt-timeout-probe/final-summary.json`；原始退出和统计在其两个remote-*/results.jsonl；大产物与SMT2留节点。是否继续优化查询调用／上下文、是否调整主队列单次上限及内存策略，由Claude与用户决定。
