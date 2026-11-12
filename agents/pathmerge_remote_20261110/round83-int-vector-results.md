# 第83轮整数向量结果

本轮因4090可用内存降至 **19.922230GiB**（低于20GiB）全停，16项未跑齐。VVCMPTYPE完成204条，累计确认 **285→286/347**。逐项为：1完成、4项RSS资源终止、1项节点资源终止、1项随全停取消、2项适配器提前终止、7项未派发。0项7200秒外限超时，0项求解错误。

四次单项RSS触线均只结束本项并接续，未触发整批取消。最终全停是保留的节点内存规则：2026-11-12 18:04:19，VVMSTYPE所在4090的MemAvailable=21,391,331,328字节；该项RSS为27.723240GiB，OOM计数0。18:04:38驱动收尾退出。停止后内存恢复不改变触发证据。

VVTYPE、VVMTYPE初次运行因本机适配器遗漏原生ISLA_STATS=1，未产生统计心跳，触发1800秒停写保护。适配器已恢复与run_remote相同的环境，新任务真实环境和统计日志已核对；两项补跑虽已获授权，但被新节点资源全停阻止，**本轮尚未补跑**。新STOP完整保留。

| clause | 最终状态 | 节点 | 实际秒 | 采样峰值RSS GiB | RSS上限GiB | 慢SMT证据 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| VVTYPE | 适配器提前终止；待补跑 | 本机 | 1812.213 | 13.920372 | 32 | 完整日志无已记录超时 |
| VVMTYPE | 适配器提前终止；待补跑 | 本机 | 1813.512 | 13.747627 | 96 | 完整日志无已记录超时 |
| VXMTYPE | 资源终止（RSS） | 本机 | 6718.045 | 32.113022 | 32 | 完整日志无已记录超时 |
| VIMTYPE | 资源终止（RSS） | preston | 3462.135 | 32.036156 | 32 | 完整日志无已记录超时 |
| VIMSTYPE | 资源终止（RSS） | preston | 1239.846 | 32.095337 | 32 | 完整日志无已记录超时 |
| VVMSTYPE | 节点资源终止（全停源） | 4090 | 3568.397 | 27.723240 | 32 | 完整日志无已记录超时 |
| VXMSTYPE | 资源终止（RSS） | preston | 1325.811 | 32.044403 | 32 | 完整日志无已记录超时 |
| VVCMPTYPE | 完成 | 本机 | 1505.564 | 13.108509 | 32 | 完整日志无已记录超时 |
| VXCMPTYPE | 随全停取消 | 本机 | 50.482 | 4.854473 | 32 | 完整日志无已记录超时 |
| VICMPTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| WVVTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| WVXTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| WMVXTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| MVVTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| RIVVTYPE | 未派发 | — | — | — | 32 | 无执行记录 |
| RMVVTYPE | 未派发 | — | — | — | 32 | 无执行记录 |

用时来自实际监督器记录，不含排队、预检和传输；含必要退出清理。RSS为每5秒采样的任务及后代合计峰值，不是内核最大值，并与触发problem／resource-termination证据取最大值。退出后的progress可能只剩残余进程RSS，不能用其替代触发峰值。所有9项实际运行均execution_confirmed=true，VVCMPTYPE退出0，其余退出143；取消、资源终止、未派发和适配器停写均不算7200秒超时。

## 慢SMT与最后进展

已只读扫描9项完整stdout日志（本机console及远端原始stdout.log），未复制大产物：SMT timeout／operation wall／panic／Poison／unknown_extern命中0，已记录SMT超时位置0。未观察到vext_arith_insts.sail:1912或该位置之外的新超时位置，也没有多个不同clause共用新内部错误位置的证据。成功SMT没有逐次计时，不能报告最长成功query或把合并拒绝热点当最慢SMT。

- VVTYPE：未留下统计快照，不能编造合并或fork进展；详见适配器停写证据。

- VVMTYPE：未留下统计快照，不能编造合并或fork进展；详见适配器停写证据。

- VXMTYPE：最后合并尝试／成功／拒绝=232520／61711／170800；拒绝原因{"state_effect": 4, "incompatible_state": 170796}；fork=142109；合并拒绝热点extensions/V/vext_vm_insts.sail 320:68 - 320:101。

- VIMTYPE：最后合并尝试／成功／拒绝=210513／69786／140720；拒绝原因{"state_effect": 2, "incompatible_state": 140718}；fork=230863；合并拒绝热点extensions/V/vext_vm_insts.sail 583:68 - 583:101。

- VIMSTYPE：最后合并尝试／成功／拒绝=156735／51／156682；拒绝原因{"state_effect": 2, "incompatible_state": 156680}；fork=135737；合并拒绝热点extensions/V/vext_vm_insts.sail 707:89 - 707:122。

- VVMSTYPE：最后合并尝试／成功／拒绝=119693／175／119513；拒绝原因{"state_effect": 4, "incompatible_state": 119509}；fork=96116；合并拒绝热点extensions/V/vext_vm_insts.sail 186:92 - 186:125。

- VXMSTYPE：最后合并尝试／成功／拒绝=150733／160／150572；拒绝原因{"state_effect": 4, "incompatible_state": 150568}；fork=113342；合并拒绝热点extensions/V/vext_vm_insts.sail 445:89 - 445:122。

- VXCMPTYPE：最后合并尝试／成功／拒绝=1927／1869／32；拒绝原因{"state_effect": 16, "retry_operand": 16}；fork=402；合并拒绝热点extensions/V/vext_utils_insts.sail 528:24 - 528:33。

合并拒绝按观察写入known-slow.json，不因拒绝全停，不把资源终止伪装成纯墙钟超时。

## 基础设施、运行工具与求解分开计数

实际执行段的原生审计共65条：{"preflight_retry": 11, "node_recovered": 13, "node_unavailable": 9, "attempt_disconnected": 1, "attempt_reconnected": 8, "attempt_retry": 11, "resource_retry": 6, "resource_recovered": 1, "attempt_recovered": 1, "resource_stop": 4}。包括正常预检、断连后重试、恢复和资源停止事件，不能当成同等数量的任务失败。原生最终基础设施失败项0；求解错误项0；另有适配器缺统计环境导致的2次提前终止，已单独记录并保留原始结果。VIMTYPE在同一attempt中恢复，所有最终summary的unresolved_attempts=[]。

| 准备段 | 请求结果记录 | 实际模型执行 | 原生基础设施事件 |
| --- | ---: | ---: | --- |
| round83-int-vector-20261112-135542 | 6 | 0 | 187：{"preflight_retry": 183, "all_nodes_unavailable": 4} |
| round83-int-vector-20261112-141654 | 0 | 0 | 0：{} |

两个准备段均证明未启动isarch，不并入9个实际运行项或求解错误数。原始段、审计、三份STOP-before-round83-*归档及旧监控均保留。旧driver曾把两项停写误记为solver_error_observed=true；原生summary均solver_errors=0／resource_problems=1。本次仅显式修正final-status及progress分类并保存差异，原始results.jsonl不改，见round83-classification-corrections.json。

## 配置、实现与验证

冻结round9＋atomic Z3／原round2 IR／原riscv64_difftest配置，原生default、path-merging、T32、每项外部7200秒，无新增单次SMT参数、无倍率、无execution limit或workaround。队列精确16项，VXTYPE已确认、WMVVTYPE旧SMT错误均排除；未派发浮点、密码／位运算、访存或MVVCOMPRESS。

| 冻结输入 | 仓库根目录相对路径 |
| --- | --- |
| isarch | `.worktree/integration-bin-loopregion-20261111/isarch-integration-round9` |
| Z3 | `.worktree/integration-run-20261110/z3-atomic-20261111/lib` |
| IR | `.worktree/pathmerge-ir-20261110-round2/rv64d.ir` |
| ISA配置 | `.worktree/integration-run-20261110/configs/riscv64_difftest.toml` |

逐项完整argv保存在实际段的`*-batch.json`及各run的`invocation.json`。isarch参数含`--verbose -D s -T 32 --path-merging --timeout 120m --tastic default`，监督器外层`timeout --signal=TERM --kill-after=30s 7200s`。

本批用独立单项run与专用外层策略处理RSS，不修改scheduler默认遇真实错误全停的行为。本机复用native.local.run和原监督器，不创建第二controller；本批本机一次一个T32，VVMTYPE仅本机96GiB，其他32GiB，本机60GiB余量保护。远端等待owner自然释放，不删除锁或干预其他会话。三节点内存／OOM独立守护覆盖等待阶段，真实基础设施失败仍全停。

根scheduler抗波动补丁由Claude先前应用（用户报告148项通过，本会话未宣称重跑148项）。本轮使用其默认3次预检、20秒起始等待、2秒退避、10秒探针、180秒宽限、15秒RPC，不叠加第82轮外层重试。17项本轮专用测试最终全部通过，4.116秒，含真实子进程原生统计环境、持锁时RSS终止后下一项完成、96GiB例外、60／20GiB／OOM／磁盘和基础设施分类；测试使用隔离夹具，不是正式clause执行。

Claude重启后核对原driver 3244561仍存活，未重复启动driver、未重启已跑任务。后续三份配置仅同步priority：4090=100、本机=50、preston=10，原配置备份保留、其余字段比较不变。驻留外层在启动时缓存旧排序，无法热更新且按指示未重启；补跑本应采用新顺序，但本轮未进入补跑。

实际maps已抽查确认VVMTYPE、VXMTYPE、VIMTYPE加载指定atomic库；其余同一显式输入／运行库来源有invocation和manifest，不声称退出前逐项maps均已取到。

## 收尾与证据

50次gpt-6.1-terra只读复核完成：准备段3＋6次，实际段41次；追加monitor-20261112b.log，无monitor-error。最终复核18:05:35完成后监控自行退出。driver、监控、资源守护及9个单项入口均已退出；三节点本批isarch=0，远端native预约与本机逻辑slot均0，未确认旧attempt=0。没有停止其他会话，没有删除证据或取回模型大产物。

证据根目录为`.worktree/integration-run-20261110/`：

- `round83-int-vector-20261112-144556/`：逐项batch、run、原始results、触发problem、退出证据及保留的全局STOP原因。
- `round83-full-log-evidence.json`、`round83-smt-summary.json`：完整日志扫描范围、字节／行数、SMT位置汇总。
- `round83-final-cleanup-audit.json`、`round83-final-tests-17-20261112.log`：进程、预约、未确认attempt、准备段统计及17项测试。
- `round83-statistics-environment-audit.json`、`round83-statistics-environment-fixed-audit.json`、`round83-classification-corrections.json`：适配器问题、修复及分类修正。
- `round83-launch.json`、`round83-launch-verification.json`、`round83-z3-maps.json`、`round83-active-library-audit-20261112-160424.json`：启动参数和实际库映射抽查。
- `round83-priority-update.json`、`round83-attempts.json`、`round83-pending-compensation.json`：优先级、分段来源及尚未执行的两项补跑。
- `monitor-round83-direct-20261112/`及两个准备监控目录：采样、terra输入输出；`monitor-20261112b.log`为追加记录。

剩余7项未派发，VXCMPTYPE被全停中断，VVTYPE／VVMTYPE两项补跑未执行；这些都没有获得正常完成确认。本轮按新资源全停收尾，STOP保留，后续续跑仍需处理节点余量安排。
