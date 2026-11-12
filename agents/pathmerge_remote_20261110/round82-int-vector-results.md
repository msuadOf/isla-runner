# 第82轮整数向量结果

**16项未跑齐：VVMTYPE任务RSS超过32GiB，按保留的资源保护规则全停。** 0完成、0两小时外限超时；VVMTYPE资源终止、VVTYPE连带取消，另外14项未派发。累计确认仍为285/347，VXTYPE和WMVVTYPE本轮均未跑。

VVMTYPE在preston运行3470.241秒，采样峰值RSS32.023502GiB，触发32GiB保护；当时节点可用内存约21.27GiB、OOM计数0，未触发20GiB底线或OOM。VVTYPE在4090运行3472.923秒后取消，采样峰值13.499413GiB。两项原生执行error_count均0，监督退出均143、execution_confirmed=true，没有完整summary或最终用例数。不能把这些取消记成2h超时或完成。

| clause | 本轮结果 | 节点 | 实际运行秒 | 采样峰值RSS GiB | 慢SMT位置 |
| --- | --- | --- | ---: | ---: | --- |
| VVTYPE | 整批资源全停后取消 | public-4090server | 3472.923 | 13.499413 | vext_utils_insts.sail:636；合并拒绝60.087945秒 |
| VVMTYPE | 资源保护终止 | preston | 3470.241 | 32.023502 | 未记录单次超时；成功调用无逐次计时 |
| VXMTYPE | 未派发 | — | — | — | 未执行 |
| VIMTYPE | 未派发 | — | — | — | 未执行 |
| VIMSTYPE | 未派发 | — | — | — | 未执行 |
| VVMSTYPE | 未派发 | — | — | — | 未执行 |
| VXMSTYPE | 未派发 | — | — | — | 未执行 |
| VVCMPTYPE | 未派发 | — | — | — | 未执行 |
| VXCMPTYPE | 未派发 | — | — | — | 未执行 |
| VICMPTYPE | 未派发 | — | — | — | 未执行 |
| WVVTYPE | 未派发 | — | — | — | 未执行 |
| WVXTYPE | 未派发 | — | — | — | 未执行 |
| WMVXTYPE | 未派发 | — | — | — | 未执行 |
| MVVTYPE | 未派发 | — | — | — | 未执行 |
| RIVVTYPE | 未派发 | — | — | — | 未执行 |
| RMVVTYPE | 未派发 | — | — | — | 未执行 |

RSS每5秒采样，为本任务及后代合计采样峰值，不是内核最大值；未执行项不填0秒或0RSS。原始两项outcome均为interrupted，表中按资源触线方和连带取消方说明停止原因。

## 慢SMT与最后进展

VVTYPE在模型内`extensions/V/vext_utils_insts.sail:636:26–636:45`记录到`CheckSatAssuming`的60秒超时，实际operation为60.087944758秒，属于1912行之外的新慢位置。日志类型为REGION_SMT_REJECT：嵌套get_fixed_rounding_incr两处及外层execute携带相同错误信息，共3条日志，不能据此当成3次独立查询。原生日志的执行error_count0、errors空、problem为空，任务继续；它是合并拒绝，未触发本轮全停。

该日志只有JSON source_loc（file88），不含格式化Sail路径；用同轮快照确认file88对应vext_utils_insts.sail后补全位置。去重依据及原始记录见round82-smt-summary.json和round82-smt-observations.json。没有多个不同clause同一新内部错误位置的证据；另外14项未运行，不能外推。成功SMT调用没有逐次计时，不能给出全部查询的最慢位置。

- VVTYPE最后合并尝试34970、成功34848、拒绝87（smt_error3、state_effect42、retry_operand42），fork2822。最后采样运行3471.291秒、日志停写10.070秒。拒绝记录和计数不等同整项执行错误。
- VVMTYPE最后合并尝试216532、成功60871、拒绝155650（incompatible_state155646、state_effect4），fork156914。最后采样运行3469.184秒、日志停写10.044秒。没有单次SMT超时记录；高合并拒绝本身没有触发停止，实际原因是任务RSS越过32GiB。

## 预检重试与默认行为

当前run_remote／controller没有预检重试选项。本轮在实测专用驱动round81_driver.py加可选--preflight-retries，默认0；round82_driver.py限定本轮16项，启动时显式传2。没有改scheduler、旧remote_driver.py、Isla、Z3、IR或模型配置。

只重试有完整证据的单节点owner预检超时：ready报所有节点预检失败，preflight唯一节点报节点预检超时，controller退出125，且requests/jobs均存在且为空。每次新run、cwd和日志，最多追加两次；已派发、执行身份未知、owner冲突、架构不匹配、节点失联、资源保护或其他基础设施故障不借此重跑。仍失败则按原规则全停，单项执行错误隔离规则保持。

10项专用测试22.906秒通过，覆盖默认关闭、两次上限、已派发不重试、非超时不重试，以及模拟预检超时后新run实际完成并接续下一项；旧单项错误后继续和资源规则测试也通过。慢SMT汇总另有2项测试，覆盖JSON位置映射、嵌套拒绝去重和跨clause同位置分组。本轮实际预检失败0、重试0；测试验证不冒称生产故障恢复实测。

## 配置、监控与退出

冻结`.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`＋`.worktree/integration-run-20261110/z3-atomic-20261111/lib`，IR为`.worktree/pathmerge-ir-20261110-round2/rv64d.ir`，配置为实测目录configs/riscv64_difftest.toml；原生default／path-merging／T32／外限7200，不乘系数，无新增单次SMT设置。两远端实际maps均确认本次atomic缓存Z3，大小44272056字节。

启动前已核对三节点握手、磁盘、内存和我方isarch进程；两远端正常，本机独立验收持有owner且有3项独立isarch，本轮只用4090与preston，不争用本机。旧STOP按授权归档为STOP-before-round82-20261112-120213。

12:02:13启动，13:00:08记录资源全停，13:00:42写入最终progress（收取2/16，均非完成），13:01:29守护完成最终terra并退出。每5秒采样、按5分钟周期terra只读复核，含收尾共13次，追加monitor-20261112b.log。driver、逐项调度器和守护均退出，本轮三节点isarch0、两节点预约0，新STOP保留。磁盘与总缓存门槛未触发，本机OOM基线及当前均0；没有取消其他专题进程、删除证据或取回大产物。

本轮没有纯7200秒外限超时，因此未向known-slow新增这类结果；既有deferred与历史结果保留。16项完整重跑目标尚未达到，不能据此评价这些clause能否在2h内完成；后续资源预算和接续由Claude／用户决定。

## 证据入口

以下均在实测目录`.worktree/integration-run-20261110/`：

- round82-preflight.json、queue-round82-int-vector.json：16项初态及排除集合。
- round82-node-health.json、round82-prelaunch-handshake.json：三节点健康及启动前远端握手。
- round82-launch.json、round82-launch-verification.json、round82-z3-maps.json、round82-runtime-manifests.json：参数、身份与实际映射。
- round82-int-vector-20261112-120213/：逐项run、batch、results、progress、storage、problem和ended；VVMTYPE的progress保存32GiB触线证据。
- monitor-round82-20261112/、monitor-20261112b.log：采样、13次terra及最后统计。
- round82-smt-summary.json、round82-smt-observations.json：新慢位置与重复拒绝记录的分类。
- round82-shutdown-verification.json：实际退出和预约归零。
- round82-driver-tests.log、round82-smt-report-tests.log：10项驱动与2项汇总测试。
