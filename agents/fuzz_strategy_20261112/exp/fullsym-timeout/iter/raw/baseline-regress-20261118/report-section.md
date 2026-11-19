## 基线回归核对

**本次LOAD对照未复现PMP64提交从32降到0的基线回归：`fe2c9e08`与当前isarch主线`fc7cc763`同限时均32次成功提交、最远轮号64。** 旧表的32次是完整循环成功；平铺第二轮递归表的0在其原实验设置下也成立。主要已确认的比较差异是逐路径预算：旧采样为120秒，平铺第二轮虽有120秒包装窗口，传给isarch的`--timeout`始终是30秒；后者还使用含flat改动的候选构建，不是原版fc7cc763。现有数据不支持以该跨实验差异判定配置迁移或无SMT合入使主线退化。

### 口径与差异来源

旧`ast-simplify/analyse.py`数`region_progress(function=pmpCheck,outcome=success)`，原筛选没有显式限定轮号；本轮复核LOAD/STORE全部32条均为`pmpCheck@76`，回边`$17`到64，同日志各有32条对应`region_commit`和32条`loop_call_return`。新表按`region_commit`关联同attempt的`round`，以最大`$17>=64`计数。统一重算仍是旧LOAD/STORE各32、新递归各0，**不是单纯统计名称不同**。

新递归LOAD/STORE分别有153/144条目标`region_progress(timeout)`、无目标success，`range_subset:22`返回次数均0；原日志bucket2在96.972/100.284秒触250000条上限。因此47/46仅代表已记录区域轮号，不能当作完整探索最大值，单凭截断后的提交事件缺失也不能证明全程无提交。

`raw/flat-merge2-20261118/prepare.py`对所有窗口固定`argv[argv.index('--timeout')+1]='30s'`；其`budgets.md`原本也注明逐路径30秒。旧采样32个提交在LOAD55.809–67.714秒、STORE55.853–65.719秒才出现，与30秒路径预算下反复超时的现象相符。这里是跨实验限时口径不同，未改写原任务或历史表。

此外，平铺递归对照实际运行`76235a36`候选（recursive策略），旧采样还开有界慢查询导出及统计环境。本轮A/B统一环境和诊断、两侧都不导出慢查询，仅比较fe2c9e08与fc7cc763。完整核对见[口径与输入审计](raw/baseline-regress-20261118/source-audit.md)。未补跑同一B二进制30/120秒的单变量对照，因此不宣称全部历史差异只由限时一项造成。

### 同输入T32实测

复用A的ast-simplify冻结构建及B的构造子任务初始冻结`isarch-baseline`（fc7cc763，不使用ctor候选构建）；当前构造子工作树已是a201c1c7，未拿其当前编译结果冒充基线。相同原IR、完整平台/PMP64/32/10和符号前态、官方Z3 5.4.0、default tactic、defer/lazy/witness、三项诊断、环境、加载器和32GiB scope。配置副本去除`execution_limits`后逐表相同；A用旧表、B用`execution_limits.path_merge`，两侧显式step_budget=8192，源码默认也均8192，无SMT等开关均默认关闭。

提交前预算为逐路径120秒、整进程包装130秒、scheduler外限150秒，T32/4090顺序运行。`--timeout`是路径活动时间预算，不是整clause墙钟；下表终态速率按共同130秒包装窗口归一。所有计算沿用既有scheduler及continue-on-timeout/error；不调整线程、不碰他路任务。

| LOAD | A：fe2c9e08 | B：fc7cc763 |
| --- | ---: | ---: |
| PMP64成功进度／提交事件／关联64轮 | 32／32／32 | 32／32／32 |
| 最远已记录轮号／调用返回 | 64／32 | 64／32 |
| 首／末次目标提交（秒） | 49.268／66.233 | 54.863／62.483 |
| range_subset已返回数量 | 19 | 22 |
| range_subset累计／中位／最大（线程秒） | 789.448／40.942／60.810 | 1015.438／42.524／70.236 |
| 全部已返回check数／累计线程秒 | 1057／889.964 | 1097／1046.202 |
| 正常／模型异常终态 | 0／5 | 0／7 |
| 正常／全部终态每分钟 | 0.000／2.308 | 0.000／3.231 |
| RSS采样峰／scope峰（GiB） | 8.126／8.151 | 8.035／8.059 |
| scheduler耗时／退出码 | 130.952秒／124 | 130.880秒／124 |
| 探针截断／scope OOM | 无／0 | 无／0 |

B仍有32次完整目标提交，末次提交时间与RSS未明显变差；range_subset中位40.942→42.524秒，B返回22次而A19次，累计线程秒还受返回数量与限时未返回查询影响。单次各一条短窗不足以给稳定加速比或精确性能回归比例，不能把累计线程秒增长直接当单查询慢28.6%。按brief的条件未触发提交二分，不额外跑ae8db4b3/6ff879d5探针，避免无依据扩测。

### 退出、交付与未验证项

两项均由130秒包装限时退出124，scheduler标FAILED/timeout；这是观测窗结束，**没有完整clause或完整DAG PASS**。原始业务日志仍有逐路径Timeout（A 1次、B 4次），说明120秒路径预算也在部分路径上耗尽；scheduler将其归超时，error_count=0不表示没有路径超时。逐项execution_confirmed=true，scope OOM及max事件均0，监督器确认无剩余进程组清理。另行只读查验两个scope均inactive/dead，监督器PID和进程组均不存在；本任务无在途，保留共享controller服务其他会话。

初次排队因cwd未创建而被driver拒绝，没有worker执行；创建目录后仅将本任务priority 0→1触发队列重新校验，最终每项一个实际attempt。无源代码/生产配置/模型修改，无Git写操作、提交、合并或push。

未验证：当前版STORE动态对照、同一二进制只改30/120秒路径预算的因果拆分、flat候选对递归的独立影响、长时稳定性能、完整DAG及全域语义等价。它们不影响本次“同条件LOAD未复现主线PMP64计数归零”的有限结论。

证据：[计划](raw/baseline-regress-20261118/plan.md)、[版本与参数](raw/baseline-regress-20261118/provenance.json)、[A/B任务](raw/baseline-regress-20261118/batch.json)、[统一重算脚本](raw/baseline-regress-20261118/analyse.py)、[完整数据](raw/baseline-regress-20261118/comparison.json)、[退出证据](raw/baseline-regress-20261118/exit-audit.json)、[远端收尾核对](raw/baseline-regress-20261118/remote-exit-check.json)。复核命令：仓库根目录执行`python3 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/baseline-regress-20261118/analyse.py`；本轮提交使用既有`append_queue.py --queue-file .../ast-simplify-20261118/scheduler/queue.json --batch .../baseline-regress-20261118/batch.json`，原始task含完整argv、配置和构建来源，不重复提交同id。
