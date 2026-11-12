# 第81轮整数向量结果

**17项未跑齐：preston启动预检超时，按保留的基础设施故障规则全停。** 1项完成、1项运行后取消、1项启动预检失败、14项未派发；0项7200秒外限超时。新增确认VXTYPE，主确认从284增至285/347。

VXTYPE在preston完整完成680条，用时1495.547秒，采样峰值RSS13.857GiB。VVMTYPE随后等待该节点owner报告20秒超时，controller退出125，尚未派发isarch；VVTYPE随整批基础设施停止而取消，用时1526.021秒，采样峰值11.802GiB。两项实际求解均未记录单次SMT超时，资源门槛未触发。

| clause | 本轮结果 | 节点 | 实际求解秒 | 采样峰值RSS GiB | 慢SMT位置 |
| --- | --- | --- | ---: | ---: | --- |
| VVTYPE | 运行后取消（基础设施全停） | public-4090server | 1526.021 | 11.802 | 未记录单次超时；成功调用无逐次计时 |
| VXTYPE | 完成，680条 | preston | 1495.547 | 13.857 | 未记录单次超时；成功调用无逐次计时 |
| VVMTYPE | 启动预检失败，未执行 | preston | — | — | 未执行 |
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

RSS为每5秒采样的本任务及后代合计峰值，不是内核最大值。未执行项不填0秒或0RSS。VVMTYPE的20秒是启动预检等待，不是求解时间或2h外限。

## 完成与最后进展

VXTYPE监督退出0，完整summary为finished，errors、unfinished-paths、execution-timeouts、smt-timeouts、omitted-cases、model-query-timeouts、pending-batches均0，用例数680。最终合并尝试33240、成功33160、拒绝80（state_effect40、retry_operand40），fork2721。生成数据与路径缓存留在preston。

VVTYPE监督退出143，cancelled=true，error_count0，无完整summary或最终用例数；取消不是2h超时。最后采样运行1523.889秒，合并尝试19501、成功19360、拒绝84（state_effect42、retry_operand42），fork2236。普通合并拒绝没有触发本轮停止。

两个实际求解项没有已记录的单次SMT超时位置；冻结二进制没有成功调用逐次耗时，不能据此说明所有成功SMT都快。尚无vext_arith_insts.sail:1912以外的新内部SMT错误位置，也没有多个不同clause同一新错误位置的证据；另外15项没有实际求解，不能外推它们。WMVVTYPE本轮未跑，第80轮1912行错误证据原样保留。

## 停止原因与VVMTYPE是否启动

VVMTYPE的preflight.json明确为preston“节点预检超时”；ready.json为“所有节点预检失败”，controller_return_code125。该run的requests和jobs均为空。run_remote在ready报错后尚未进入派发循环，所以本项没有启动isarch，不能记成SMT错误、外限超时或仍有未知存活执行。

专用驱动因没有clause结果而保守记为原始unknown，并触发整批停止。原始results与final-status保留，另以round81-preflight-failure-audit.json补充“预检失败且未执行”的证据。ended.json的return_code0来自既有入口异常退出时finally仍写初始code，不能盖过controller125、ready错误和入口失败日志。入口日志明确报告失败；不将其记为调度成功。

停止后仅核对owner握手，preston在0.249秒内成功回复；三节点本轮isarch均0，两节点预约均0。没有证据回溯当时卡在SSH、Python启动还是其他步骤。按用户保留的基础设施全停要求保留新STOP，没有自动归档它或重跑。

## 单项错误隔离与验证

现有run_remote没有continue-on-error。本批新增round81_driver.py，将每个clause交给现有单元素--batch和--node，在独立run执行；每节点一项，确认上一项退出及预约归零后才派下一项。单项执行problem只留本项run，外层记录后接续；资源、OOM、未知执行身份、异常controller退出或驱动故障仍全停。没有修改scheduler、旧remote_driver.py、Isla、Z3或冻结输入。

6项专用测试通过：快速退出夹具2.902秒；加强为打印错误后继续存活30秒，由原生监控发现problem停止该独立run，再接续下一项成功，6项36.360秒通过。另验证资源优先、OOM、基础设施错误和预约未释放仍停止；默认stops_batch对真实错误仍返回停止。小夹具验证不作为正式clause性能结论。

冻结输入仍为`.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`、`.worktree/integration-run-20261110/z3-atomic-20261111/lib`、`.worktree/pathmerge-ir-20261110-round2/rv64d.ir`及原configs/riscv64_difftest.toml；原生default／path-merging／T32，每项外限7200秒，不乘系数，无新增单次SMT设置。两个实际运行节点maps均核对到本次atomic缓存Z3，大小44272056字节。

第79轮探针已结束，本机内存充足，但独立原语验收当时占用本机owner，本轮仅4090与preston，不争用本机。旧第80轮STOP按授权归档为STOP-before-round81-20261112-105908。

## 常驻监控与证据

10:59:08启动，11:24:45写入最终外层progress（收取3/17，包含VVMTYPE无执行结果的故障项，不等于3项完成）；11:26:18最终terra和守护收尾。每5秒采样、按5分钟周期调用gpt-6.1-terra只读复核，含最终复核共7次，追加monitor-20261112b.log。主driver、逐项调度器和守护均已退出，新STOP保留。采样任务RSS最高13.857GiB、本机最小可用内存约160GiB、最低节点可用磁盘约171GiB、缓存合计约39.3GiB；本机OOM计数0，未触发资源保护。

证据均在实测目录`.worktree/integration-run-20261110/`：

- round81-preflight.json、queue-round81-int-vector.json：17项白名单与初始未确认状态，WMVVTYPE排除。
- round81-launch.json、round81-launch-verification.json、round81-z3-maps.json、round81-runtime-manifests.json：启动、参数、独立调度及运行时映射。
- round81-int-vector-20261112-105908/：逐项run、batch、results、progress、storage、problem和ended。
- round81-preflight-failure-audit.json、round81-shutdown-verification.json：预检失败、未启动、退出与停止后owner握手核对。
- monitor-round81-20261112/、monitor-20261112b.log：采样峰值、7次terra和逐周期数据。
- round81-driver-tests.log、round81-driver-streaming-tests.log：两种调度夹具验证。

下一步先处理节点启动预检故障，再由Claude安排剩余16项；VXTYPE已确认无需重复。17项全部完成／外限／单项错误的目标本轮未达到。
