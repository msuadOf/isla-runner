# 第80轮整数向量结果

本批因 **WMVVTYPE 的内部 SMT 查询超时而全停**，新增确认0，仍为284/347。18项中：1项错误、1项运行后取消、14项等待时取消、2项未派发；0项完成、0项7200秒外限超时。不能据此判断这18项是否能在2小时内完成。

WMVVTYPE在4090运行76.165秒后结束；`extensions/V/vext_arith_insts.sail:1912:51–1912:90`的`CheckSatAssuming`触发6条60秒单次超时，最长实际operation为61.154873491秒。这是本批新出现的执行错误，按授权全停，没有放宽单次超时、修复或继续重跑。

| clause | 本轮结果 | 节点 | 实际运行秒 | 采样峰值RSS GiB | 慢SMT |
| --- | --- | --- | ---: | ---: | --- |
| VVTYPE | 等待时取消 | — | — | — | 未执行 |
| VXTYPE | 等待时取消 | — | — | — | 未执行 |
| VVMTYPE | 等待时取消 | — | — | — | 未执行 |
| VXMTYPE | 运行后取消 | preston | 79.473 | 5.141 | 没有单次超时记录；成功调用无逐次计时 |
| VIMTYPE | 等待时取消 | — | — | — | 未执行 |
| VIMSTYPE | 等待时取消 | — | — | — | 未执行 |
| VVMSTYPE | 等待时取消 | — | — | — | 未执行 |
| VXMSTYPE | 等待时取消 | — | — | — | 未执行 |
| VVCMPTYPE | 等待时取消 | — | — | — | 未执行 |
| VXCMPTYPE | 等待时取消 | — | — | — | 未执行 |
| VICMPTYPE | 等待时取消 | — | — | — | 未执行 |
| WVVTYPE | 等待时取消 | — | — | — | 未执行 |
| WVXTYPE | 等待时取消 | — | — | — | 未执行 |
| WMVVTYPE | 错误 | public-4090server | 76.165 | 4.367 | 6条60秒超时；最长61.155秒 |
| WMVXTYPE | 等待时取消 | — | — | — | 未执行 |
| MVVTYPE | 等待时取消 | — | — | — | 未执行 |
| RIVVTYPE | 未派发 | — | — | — | 未执行 |
| RMVVTYPE | 未派发 | — | — | — | 未执行 |

两项已运行任务均没有完整summary或最终用例数，不能记finished。RSS为每5秒采样的进程及后代合计峰值，不是内核记录的最大值。其余16项没有本轮执行时间或RSS，不填0。RIVVTYPE和RMVVTYPE未派发；它们在final-status中的历史interrupted保持原样。

## 最后进展与慢位置

- WMVVTYPE：合并尝试429、成功417、拒绝12（state_effect6、retry_operand6）；fork137。6条慢SMT均在上述1912行，已记录operation分别为60.204024、60.089152、60.070175、60.099549、61.050768、61.154873秒。监督退出143是发现错误后的取消，不是外部墙钟超时。
- VXMTYPE：运行79.473秒后随全局错误取消；最后采样运行75.300秒、日志停写10.037秒。合并尝试6839、成功1924、拒绝4909（state_effect4、incompatible_state4905）；fork4668。没有自身执行错误。高合并拒绝不是本轮全停原因；没有逐次成功SMT耗时，不能将某个拒绝位置称为最慢SMT位置。

本轮没有纯7200秒墙钟超时，因此没有新增此类known-slow记录。既有known-slow及所有旧错误证据保留；内部SMT超时单列为真实错误。全局63项未确认按最新记录为29历史timeout、31interrupted、3error，其中旧timeout被本轮取消覆盖后的历史证据仍在results.jsonl，不删除。

## 冻结输入、启动及收尾

沿用已回归的`.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`和`.worktree/integration-run-20261110/z3-atomic-20261111/lib`，IR为`.worktree/pathmerge-ir-20261110-round2/rv64d.ir`，18项均用原`configs/riscv64_difftest.toml`。全部batch argv已核对原生default、path-merging、T32、无新增单次SMT设置；外限7200秒只交给调度器，不乘系数。未改Isla、Z3、IR、配置或scheduler源码。

remote_driver已有重复`--node`参数，本轮直接限定4090与preston；两节点各运行一个T32，本机不派发，无需改nodes.conf或扣核。第79轮coordinator每2秒保护主STOP、progress和启动记录，故先等待其正常结束，未改其目录或监控。10:11:57将旧浮点STOP归档为`STOP-before-round80-20261112-101157`，并备份旧progress、启动记录和墙钟策略。

主driver于10:11:58开始，10:13:34写入最终progress：收取16/18、return_code130。WMVVTYPE及VXMTYPE实际监督退出均143，来自内部错误后的全局取消；controller最终退出0，两节点预约均归零，本轮三节点isarch均0。新STOP保留。后台守护每5秒采样、按5分钟周期安排terra；本轮不到2分钟即全停，实际完成启动和收尾两次terra只读复核，10:14:24守护自行退出。

未观察到资源触线：任务采样峰值最高5.141GiB，本机最低MemAvailable219.487GiB，远端磁盘均高于80GiB、缓存合计约17.7GiB。退出后loader确认两节点均解析到本次缓存Z3，大小44272056字节；活动进程在maps采样前已结束，没有取得运行时maps证据，不把空maps当成缺库或声称运行时映射已验收。没有取回大产物、删除节点证据或清理他人任务。

## 证据入口

路径以下均相对实测目录`.worktree/integration-run-20261110/`：

- `round80-preflight.json`、`queue-round80-int-vector.json`：18项初始状态与精确名单，均不在284项确认集合中。
- `round80-launch.json`、`round80-launch-verification.json`、`round80-int-vector-20261112-101157-batch.json`：冻结输入、命令、节点与参数核对。
- `remote-round80-int-vector-20261112-101157/`：invocation、逐项results、problem、progress、status和ended。
- `monitor-round80-20261112/metrics.json`、逐周期snapshot／terra及`monitor-20261112b.log`：采样峰值、SMT日志和两次只读复核。
- `round80-shutdown-verification.json`、`round80-dependency-audit.json`：实际退出、预约归零、节点进程和退出后loader依赖核对。

下一步由Claude／用户决定WMVVTYPE内部查询错误的处理；未获采用新方案前保留STOP，不自动重启。
