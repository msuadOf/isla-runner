## 平铺合并第二轮

**结论：配置合并和预算内循环支持已提交，限定回归通过；真实PMP循环仍被死臂拒绝，性能证据不支持合入，两种事件模式的PMP2 judge均未完成。** 指定工作树已提交 `76235a36`，合入固定 `isarch@fc7cc763`，没有合入 isarch、没有 push。循环支持与配置迁移已完成限定回归；PMP64 30秒和2分钟的12项对照均无64轮成功提交，正常终态增长混有普通分叉恢复路径，查询成本明显增加，不建议据此合并。

### 实施、设计和支持边界

[实施前设计](raw/flat-merge2-20261118/plan.md)、[来源及测试版本](raw/flat-merge2-20261118/provenance.json)、[相对固定isarch增量](raw/flat-merge2-20261118/flat2-final.patch)、[有限审查](raw/flat-merge2-20261118/review.md)。工作树 `.worktree/isla-flat-merge-20261118`，分支 `exp/flat-merge-20261118`；合并父提交为原flat `4ef44861` 与固定 `fc7cc763`。原有未跟踪 artifacts 保留；树外源码、模型、IR及其它分支未改。

- `merge_strategy` / `ordered_events` 从旧顶层迁到 `[execution_limits.path_merge] strategy/ordered_events`；旧位置与错误类型报错，无兼容别名。CLI 名称保持 `--merge-strategy` / `--ordered-events`，只覆盖显式值，默认 recursive / false。README、CLI文档、配置与CLI测试同步。
- 原平铺队列的两个“遇回边即拒绝”删除。循环继续状态按调用作用域、函数、调用深度、PC、出口和轮次匹配；本轮其它臂到达后，退出状态并入累计前沿，继续状态进入下一轮，所有片段仍只共享1个根保存点；本轮平铺沿用整个区域共享步数预算，尚未复制递归的只读单轮续配和预算切段优化。嵌套循环完成后恢复外层等待项，没有调用递归执行器代跑。
- 退出前沿共享原递归的记录重编号和状态合并核心，递归调用方的原限制和算法保留。平铺汇合前清理死局部值，保留后续赋值槽位；累计前沿参与初值提升。内层循环的出口约束受原父臂保护，最终仍经根义务与出口认证才发布。
- 支持定长循环、符号条件提前退出、循环体内if、嵌套循环、每轮独立符号判断。每个轮次只有一个可继续前沿的形状可按轮折叠；两臂同时继续、不同实际出口等不能收敛形状明确拒绝 `flat_loop_shape` / `region_escaped`。未知迭代数且无法收敛的循环受区域预算拒绝并计数，不猜测其终止，也不静默截掉补集。无限预算下的任意无界循环没有终止保证，未签收。
- 有序模式保留访问偏序校验；无序模式只规范访问足迹，SMT定义依赖、断言和真实访存事件仍有顺序与守卫。死臂仍沿原flat显式拒绝 `flat_dead_arm`，根回滚后依原adaptive契约继续普通执行；本轮没有实现任意死臂的跨片段足迹清理。

### 限定验证

最终区域 **137通过、5忽略**；配置55、运行时选项1、去重义务18、共享历史5、执行限制31、isla库CLI1通过。fmt、diff检查与release构建通过。[最终区域](raw/flat-merge2-20261118/flat2-regions-signoff.log)、[构建](raw/flat-merge2-20261118/flat2-release.log)。区域忽略项需要外部IR，未追加整套make solve；没有过度扩大测试。循环支持限于区域预算内可完成的形状，未声称长循环均能收敛。

新增循环用例在 eager/defer-lazy × 两事件模式中实际执行；四独立判断的普通5条路径合并为1条，覆盖域与128位返回关系经SMT检查相同；另检查父if分支域保留、无界形状拒绝和根回滚、无回边拒绝计数。递归原区域／循环回归通过。TDD初版独立循环实际为4条而非1条，暴露退出前沿死局部值问题；修复后通过。最初提前返回夹具漏设RETURN是夹具错误，不作为功能红测。初次遗漏`--lib`编译到继承的path_cache_golden，10个Arc接口错误，后改为限定库测试，不把该失败写成全仓构建通过。

### 同输入、同T32、同二进制对照

复用原完整PMP64配置与rv64d.ir，仅追加新版诊断表；平台、前态、PMA配置逐字段相同。官方Z3 d6c9b4fbb / 5.4.0，默认tactic，defer/lazy/witness开启。全部通过现有scheduler、固定4090、32GiB scope（低于62.46GiB），不改其它任务或线程数；未设置任务环境变量。使用包装器`ulimit -s 65536`保留栈余量。[提交前预算](raw/flat-merge2-20261118/budgets.md)、[30秒任务](raw/flat-merge2-20261118/batch-30s.json)、[120秒任务](raw/flat-merge2-20261118/batch-120s.json)。

逐路径30秒；程序30/120秒，TERM后5秒收尾，scheduler外限50/140秒。12项均按窗口退出124，后者包含逐路径Timeout，不能说clause完整通过。数据足以判断当前收益不足，停止在2分钟，不升级5分钟。

| 秒／输入／策略 | 正常／总终态 | 正常／总终态每分钟 | check数／线程秒 | scope峰GiB | RSS弦斜率GiB/min | 最远区域轮号／PMP64提交 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 30／LOAD／递归 | 1／8 | 2.0／16.0 | 1019／41.989 | 2.433 | 2.347 | 41／0 |
| 30／LOAD／平铺无序 | 209／217 | 418.0／434.0 | 4522／616.469 | 1.892 | 0.675 | 13／0 |
| 30／LOAD／平铺有序 | 211／218 | 422.0／436.0 | 4740／601.976 | 1.938 | 0.832 | 14／0 |
| 30／STORE／递归 | 0／9 | 0.0／18.0 | 977／32.302 | 2.321 | 2.710 | 45／0 |
| 30／STORE／平铺无序 | 195／203 | 390.0／406.0 | 4527／608.816 | 2.308 | 1.967 | 10／0 |
| 30／STORE／平铺有序 | 210／217 | 420.0／434.0 | 4517／629.228 | 2.160 | 1.433 | 14／0 |
| 120／LOAD／递归 | 85／122 | 42.5／61.0 | 4239／154.006 | 3.033 | 0.584 | 47／0 |
| 120／LOAD／平铺无序 | 350／356 | 175.0／178.0 | 12377／3341.858 | 2.240 | 0.284 | 20／0 |
| 120／LOAD／平铺有序 | 375／381 | 187.5／190.5 | 11093／3275.953 | 2.253 | 0.277 | 16／0 |
| 120／STORE／递归 | 39／74 | 19.5／37.0 | 3849／84.420 | 2.840 | 0.596 | 46／0 |
| 120／STORE／平铺无序 | 355／365 | 177.5／182.5 | 17338／3344.302 | 6.242 | 1.430 | 21／0 |
| 120／STORE／平铺有序 | 322／327 | 161.0／163.5 | 11811／3306.164 | 2.560 | 0.300 | 17／0 |

[完整统计及终态来源](raw/flat-merge2-20261118/tables.json)、[分析入口](raw/flat-merge2-20261118/analyse.py)；逐项内存CSV与状态JSON见同目录。

真实check数和线程秒仅统计已返回查询，在途尾段不计；线程秒可超过程序墙钟。STORE两个120秒flat日志各有1行JSON在TERM边界截断，已保留malformed计数，不补造该尾段事件。RSS斜率按MEMORY_STATS时间戳的首尾弦计算，另留末30秒斜率和CSV，短窗不能外推长期内存。scope峰是整任务内核口径。根结果来自完整attempt_end事件，周期merge_timing快照作为交叉记录；flat内部等待项不作为递归子尝试登记，不能用inclusive次数比算法收益。

所有真实窗口的`has_back_edge`拒绝均0，但未观测到`flat_loop_iteration_fold`真实按轮成功；实际PMP64成功提交均0。轮号只是区域推演观测，普通执行的轮号未完整采集，不能用最远区域轮号宣布全部路径停在那里。新增终态诊断显示每条终态都带合并记录且继承过根拒绝；因此属于“合并成功＋普通恢复执行混合”来源，没有纯合并成功或纯普通路径终态可用于归因。`fork_count`还包含递归切段的继续任务，不能直接当拒绝次数；`region_fallbacks`才标记路径继承的根拒绝。

| 秒／输入／策略 | 已结束根区域结果分布 |
| --- | --- |
| 30／LOAD／递归 | exit=2；region_escaped=78；solver_unknown=23；state_effect=4；success=114 |
| 30／LOAD／平铺无序 | exit=2；flat_dead_arm=271；region_escaped=68；solver_unknown=317；state_effect=6；success=703 |
| 30／LOAD／平铺有序 | flat_dead_arm=288；region_escaped=67；solver_unknown=327；state_effect=1；success=744 |
| 30／STORE／递归 | region_escaped=71；solver_unknown=24；state_effect=8；success=117 |
| 30／STORE／平铺无序 | flat_dead_arm=273；region_escaped=65；solver_unknown=287；state_effect=21；success=747 |
| 30／STORE／平铺有序 | flat_dead_arm=271；region_escaped=62；solver_unknown=293；state_effect=23；success=806 |
| 120／LOAD／递归 | exit=58；region_escaped=108；solver_unknown=23；state_effect=93；success=495；timeout=119 |
| 120／LOAD／平铺无序 | flat_dead_arm=1069；region_escaped=65；solver_unknown=542；state_effect=2；success=1984；timeout=232 |
| 120／LOAD／平铺有序 | exit=2；flat_dead_arm=894；region_escaped=67；solver_unknown=525；state_effect=4；success=1743；timeout=192 |
| 120／STORE／递归 | exit=52；region_escaped=95；solver_unknown=24；state_effect=53；success=482；timeout=115 |
| 120／STORE／平铺无序 | flat_dead_arm=1639；region_escaped=75；solver_unknown=527；state_effect=11；success=2779；timeout=207 |
| 120／STORE／平铺有序 | flat_dead_arm=973；region_escaped=69；solver_unknown=508；state_effect=23；success=1943；timeout=185 |

真实PMP循环的已结束根尝试进一步定位为：`pmpCheck@76` 在四个flat 120秒窗口的死臂拒绝分别252/219（LOAD无序/有序）、374/254（STORE无序/有序），另有17/16/28/15次timeout；循环入口success均0。其后91/105位置的局部合并成功不能算循环提交。[按位置结果](raw/flat-merge2-20261118/root-outcome-sites.json)。这解释了为何移除无条件拒绝回边后，真实PMP循环仍未成功。下一步优先处理通用死臂及其足迹清理，保留安全义务和根回滚边界，再评估长循环预算续配；本轮不擅自扩展。

### PMP2两输入语义签收

沿用 `owed-verify-20261118/local-task.json` 的原LOAD、PMP2配置、两份完整r4输入和默认32路径一批resident恢复，改用同一候选二进制并分别启用两种事件模式。输入文件结构逐字段相同，不以文件/二进制哈希作语义门。预定语义比较要求两输入接纳、完整Sample的前后寄存器/内存、terminal/result/ret_val/isa_state与唯一后态一致；路径签名、全局记录编号与守卫向量只作来源，不要求两种算法产生相同合并结构。[两任务参数](raw/flat-merge2-20261118/judge-batch.json)、[判定脚本](raw/flat-merge2-20261118/analyse-judge.py)。

| PMP2 / LOAD | 无序flat | 有序flat |
| --- | ---: | ---: |
| 程序限时 / scheduler外限 | 900 / 920秒 | 900 / 920秒 |
| 末探索快照保留路径 | 7167 | 6867 |
| 末次进度秒数 | 898.915 | 898.832 |
| scope峰GiB / 上限 | 6.322 / 32 | 6.321 / 32 |
| OOM / panic | 0 / 0 | 0 / 0 |
| 已完成恢复批次 / 接纳输出 | 未进入 / 0 | 未进入 / 0 |
| 程序返回码 | 124 | 124 |

两项均耗尽900秒仍在探索；没有`JUDGE_RESIDENT_SAVED/REPORT/MEASUREMENTS`，没有完成任何bind或逐字段对照，不能签有限语义PASS。末次快照路径数仅为当时保留候选，不是完整DAG或已判定样本数。**未签收不表示发现前后态不一致；目前没有接纳结果可比较。** 不继承原recursive版本的旧PASS，不把空输出当成两输入均未接纳。[无序结果](raw/flat-merge2-20261118/flatmerge2_20261118_judge_flat-signoff.json)、[有序结果](raw/flat-merge2-20261118/flatmerge2_20261118_judge_flat_ordered-signoff.json)。未追加更长窗口或换用缩小输入域的验证。


### 风险、推荐与收尾

建议保留默认关闭的实验候选，**不合入isarch**。本轮消除了原型无条件拒绝循环的缺口，并通过合成语义回归；真实模型的死臂拒绝／solver_unknown仍阻止平铺循环发挥作用，窗口内更多终态不能替代完整DAG、PMP64提交或同域加速证据。完整LOAD/STORE收敛、真实循环64轮成功提交、任意规模内存保证、任意无界循环、真实缓存往返和全域等价均未验证。

14项请求全部在本回合轮询到真实结果，均`execution_confirmed=true`、包装返回124；OOM=0，全部监督器/timeout PID与进程组已退出，14个scope均inactive、ControlGroup为空。[退出审计](raw/flat-merge2-20261118/exit-audit.json)。共享controller仍服务他路，未停止或接管；本任务无在途。未使用nohup/setsid/后台shell或自写排队器，准备与监控脚本分别只生成任务/读取证据。源码工作树已跟踪文件干净，仅保留原artifacts；父gitlink及isarch分支未动、不push。

下一步如继续，应先实现通用死臂处理并保留安全义务和完整足迹清理，再评估平铺循环的预算续配/切段，随后重做真实PMP2签收。单纯增加运行时间不能替代这些缺口，本轮不作主线合入建议。
