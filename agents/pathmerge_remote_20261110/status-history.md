

## 2026-11-11 第31轮运行时整理前的摘要快照

以下记录混合了第22–30轮各自版本的当时状态，现行入口以status.md为准。

# 当前状态（2026-11-11）

当前IR已确认 **215/347**，原历史121项全部复验完成。CPOP窄化性能问题已修复并通过真实验收；向量合并修复已通过完整测试及代表回归，第31轮三节点继续132项；MASKTYPEI整项尚未确认。旧会话01a1c544已由Claude停止，现为本会话独占队列。

- 现行入口isarch-current → isarch-live-vector；IR为pathmerge-ir-20261110-round2，均保留来源记录，无execution limit或workaround。主子模块未改，无Git写操作。
- FMAXM_S采用旧会话已完成的2/2成员检查证据导入；FMAXM_H／FMINM_H／FMINM_S自动检查旧2个行为后接受1条合并路径；F_BIN_F_TYPE_H/D及F_BIN_TYPE_F_S分别7个旧行为均由5条路径接纳且后态一致。
- LOAD旧54中8条宽度违反Sail有限类型，记录保留；其余46条在preston检查寄存器、内存逐字节和异常结果，全部接纳且后态一致。旧计数、转换与类型依据均记录，没有按哈希处理。
- 流程已固化：remote_driver／prepare_scalar_regression／semantic_probe_remote／convert_legacy／confirm_semantic。转换器不以模板填补缺失旧输入，未知输入留自由，后态唯一性由checker判断。10项转换／报告测试、4项驱动测试通过。
- scheduler取消收尾修复后98项通过：前置取消明确未执行，cases允许空，取消不算2h超时；全停保留首个原因。三节点按external_cores=8/2/12运行，可同时4+1+1个T32。

实时状态以实测目录progress.json／final-status.json为准；第25轮节点细节在remote-round25-remote-unconfirmed。每5分钟检查快照和资源，每5小时或重要进展同步本文与rounds。下一步：确认CPOP/CPOPW/LOAD_FP及标量，然后推进V；遇见合并或求解问题按TDD修复后再跑。

[方案](plan.md)；[工具惰性解析与改动文件](tool-paths.md)；[remote-run skill](../../.claude/skills/remote-run/SKILL.md)。

第22–25轮新增92项，包含LOAD_FP/23与MUL/4。MUL嵌套部分映射拒绝已按通用生成mapping结构识别，7项／29旧行为回归通过；库854项与文档测试通过，顶层234通过及原7项缺IR失败。当前CPOP证据为preston符号化栈：Z3 → check_integer_conversion → i128_to_i64；正在核对实际计数公式，无新IR变更。

CPOP候选：primop.rs按计数0..len的最小位宽精确累加，最后零扩展128，窄化溢出检查保留。加入枚举状态后原实现的窄化测试1秒返回Z3Unknown；修复后两定向测试0.05秒。库856单元／集成／3文档通过；顶层234通过及原缺IR7失败。新二进制isarch-count-bounds已生成，第26轮正在三节点做7项／29旧样本回归；正式入口仍为isarch-mapping，当前确认数213不变。

第26轮7/7代表回归、29旧行为全部接纳且后态一致。第27轮CPOP在preston 2.46秒、CPOPW在4090 7.54秒，均finished/1、退出0；计数修复实机通过。第28轮已启动，继续剩余132项，IR未变；现行进度目录remote-round28-remote-unconfirmed，STOP已按轮次保留。

第28轮全停原因：MASKTYPEI的incompatible_state=76/78；结果向量同长度不同内容被merge_val整体拒绝。无新IR变更，全部节点已取消、预约归零。候选在primop_util.rs复用build_ite_with逐元素严格合并；真实执行差分夹具red为2条路径，green为1条且语义等价，负例保留不同长度／位宽／具体整数拒绝。49项向量相关库测试通过，完整测试与release进行中；正式入口尚为isarch-count-bounds。驱动取消先到覆盖原因已补TDD修复，5项通过；原STOP及原problem证据保留。

向量候选完整库858单元／全部集成／3文档通过、7忽略，顶层234通过及原7缺IR失败，无新增失败；release保存为isarch-live-vector。第29轮7/7项状态／完整用例数一致，29旧行为全接纳且后态一致。第30轮在preston单独验收MASKTYPEI，现阶段215项不变；整条确认前正式入口仍为isarch-count-bounds。

第30轮MASKTYPEI定向诊断约7分钟，接近2000次合并成功、incompatible_state保持0，无错误，RSS约4.5GiB；整条未结束。为恢复三节点利用率主动结束单项，保存为中断而非超时／完成。第31轮已启动，入口isarch-live-vector、原IR／配置，queue-after-vector.json仅把MASKTYPEI前置，仍只派132未确认项；全部大产物留节点。当前确认215不变，整项仍以实际结果为准。


## 2026-11-11 第34轮启动前各阶段摘要

以下为各阶段当时状态，现行结论见status.md。

# 当前状态（2026-11-11，第32轮）

当前IR已确认 **215/347**，历史121项全部在当前IR复验完成。第32轮全停后，断言无用格式化清理已通过完整测试；第33轮三节点代表回归中，当前确认数不变。MASKTYPEI的主要合并拒绝已消失，但整条尚未完成，未计入确认数。

- 入口：实测目录的`remote_driver.py`调用scheduler通用入口；`isarch-current → isarch-live-vector`。IR仍为`pathmerge-ir-20261110-round2/rv64d.ir`，无execution limit或workaround。独立源码树保留全部未提交修改，主子模块未改，无Git写操作。
- 三节点：按external_cores=8/2/12静态扣除他人负载，同时4+1+1个T32，队列自动补位。只收退出、摘要、错误和最后统计快照，产物留节点。取消不算2h超时。
- 进度：实测目录`progress.json`／`final-status.json`；节点细节在`remote-round32-remote-unconfirmed`。`queue-after-vector.json`仅将MASKTYPEI前置，驱动跳过已确认项。`monitor_once.py`只读检查并追加趋势记录。旧会话已由Claude停止，队列由本会话独占。

## 本次修复与验证

- 工具路径惰性解析已完成；4090系统PATH无汇编器时，真实C_ADD正常。scheduler不缓存工具链，保留二进制、loader/Z3、IR、配置的增量同步。[文件与调用点](tool-paths.md)。
- MUL嵌套部分映射：`src/isarch/mod.rs`按生成mapping结构确认默认拒绝，`isla-lib/src/ir.rs`核对签名，`src/isarch/encoding.rs`补端到端测试；真实MUL finished/4，7项／29旧行为回归通过。
- CPOP/CPOPW：`isla-lib/src/primop.rs`按计数0..len的最小位宽精确累加，再零扩展128，原窄化检查保留。含枚举状态的测试原先1秒返回Z3Unknown，修后定向2项0.05秒。CPOP在preston 2.46秒、CPOPW在4090 7.54秒，均finished/1、退出0。
- 向量：`isla-lib/src/primop_util.rs`复用现有逐元素严格合并，长度／位宽／具体整数限制保留；`executor/tests/region_global_state_tests.rs`真实差分夹具red为2条路径，green为1条且语义等价。第30轮MASKTYPEI约7分钟接近2000次合并成功，原76/78的incompatible_state变为0；为恢复三节点利用率结束单项诊断，保存为中断，由第32轮继续整项验收。
- 最新验证：cargo fmt；isla-lib858单元通过、7忽略，全部集成与3文档通过；顶层234通过、仅原7项缺IR失败，无新增失败；release成功。第29轮7项状态／完整用例数与基线一致，29旧行为全部接纳、后态一致。源码快照与日志均在实测目录。scheduler101项、驱动5项、旧样本转换／报告10项通过。

第31轮因du扫描返回1全停，215项未变；项目atomic_json写入与du并发在两次扫描内复现临时文件消失。worker现只对明确ENOENT重扫整棵目录、最多3次，不采用失败的部分计数；权限／I/O等错误保留stderr并停止。新增3项red→green、全101项通过，三节点真实usage查询通过。第32轮二进制与IR均未变，继续132项。

## 语义计数与下一步

旧IR历史121与当前IR确认215分列，不按哈希判断样本有效性。minm/maxm旧2→新1、三个标量浮点族旧7→新5均由全部旧行为成员检查支持。LOAD旧54中8项违反模型有限类型，保留依据和排除记录；其余46项的旧寄存器、逐字节内存及异常结果全部检查通过。转换器不以模板补猜缺失输入。LOAD_FP已finished/23。

继续第32轮未确认项，重点监测浮点求解与RSS；MASKTYPEI须完整结束才计确认。每5分钟检查快照／资源，每5小时或重要进展同步摘要和逐轮记录。同一问题三次修复无效或两小时无进展时停下来交还判断。

[逐轮记录](../../.worktree/integration-run-20261110/rounds.md)；[整理前各阶段快照](status-history.md)；[方案](plan.md)；[remote-run skill](../../.claude/skills/remote-run/SKILL.md)。

当前候选：solve-state已有assertions_to_jumps不读取消息，随后只删除无消费者的全定义纯格式化。局部槽位必须在同基本块声明，地址逃逸、全局写入、跳转绕过声明、实际字符串消费者、抽象／模型函数均保留。2位输入端到端red为4路径，初版green为1且失败断言保留；完整验证尚未完成，不继承isarch-live-vector的PASS。相关源码：ir/dead_formatting.rs、ir.rs、executor.rs。

无用格式化最新完整验证：库861单元通过／7忽略，全部集成／3文档通过，顶层234通过及原7缺IR失败，release成功。候选isarch-dead-formatting及包含新模块的来源patch已保存；第33轮7项／29旧行为回归已完成6项，CSRReg仍在正常推进。此前“完整验证待完成”仅指候选初版阶段，现以此条与rounds为准。


## 2026-11-11 原生默认与初值修复阶段摘要快照（第42轮前）

# 当前状态（2026-11-11，默认策略有效，合并预算修复中）

当前IR已确认 **215/347**，旧IR历史121项已全部在当前IR复验。第34轮停止后按用户顺序先试原生default。官方Z3不变，内核争用已明显下降；三节点FWVVTYPE对照约31分钟后因同一mask分支反复耗尽合并推演预算而全停，尚不确认该项。atomic候选因此不采用。MASKTYPEI/V的结果向量主要拒绝已消失；整条尚未完成，未计入确认。

- 入口：实测目录`remote_driver.py`调用scheduler通用入口；`isarch-current → isarch-dead-formatting`。模型／IR文件仍为`pathmerge-ir-20261110-round2/rv64d.ir`，无execution limit或workaround。独立集成树保留全部修改，主子模块未改，无Git写操作。
- 节点：external_cores=8/2/12，已重新观察他人负载；同时4+1+1个T32并自动补位。只回传结果、错误及最后快照，产物留节点；取消不算2h超时。
- 实时入口：实测`progress.json`／`final-status.json`，节点细节由`default-fwvvtype-nodes.json`列出三份`remote-default-fwvvtype-*-r2`；`monitor_once.py`只读汇总并保存趋势。`queue-after-vector.json`仅将MASKTYPEI前置，已确认项自动跳过。旧会话已停止，由本会话独占队列。

## 已实施的修复

- 工具路径惰性解析：4090系统PATH无汇编器时C_ADD正常；scheduler只同步二进制、loader/Z3、IR、配置，不缓存工具链。[调用点与文件](tool-paths.md)。
- MUL嵌套部分映射：按生成mapping结构识别默认拒绝，普通错误继续传播；真实finished/4，四种编码齐全。
- CPOP/CPOPW：`primop.rs`用可表示0..len的最小位宽精确累加，再扩展128，保留原窄化检查。含枚举状态的red为1秒Z3Unknown；修后2个定向测试0.05秒。实机preston 2.46秒、4090 7.54秒，均finished/1、退出0。
- 向量：`primop_util.rs`复用现有逐元素严格合并；不同长度／位宽／具体整数仍拒绝。差分red为2路径，green为1且语义等价；MASKTYPEI约7分钟近2000次成功、原incompatible_state保持0，整条待确认。
- 无用格式化：既有assertions_to_jumps已不读取消息，新增`ir/dead_formatting.rs`只删除结果无消费者的全定义纯格式化，并在`ir.rs`接入；`executor.rs`补端到端测试。局部声明、引用／全局写／跳转入口、实际字符串消费者、未知／抽象／模型函数均受保护；断言成功与失败均保留。2位输入原4路径，修后无消费者1路径，有消费者仍4路径及真假结果。Sail与IR文件未改。
- 资源扫描：atomic_json与du并发两次扫描即复现临时文件消失。worker只对明确ENOENT最多完整重扫3次，不采用部分计数；权限／I/O等仍停止并保留stderr。驱动优先保留调度器原因，取消先返回不会覆盖原因。

## 最新验证与剩余工作

isarch-dead-formatting：cargo fmt通过；isla-lib861单元通过、7忽略，全部集成与3文档通过；顶层234通过、仅原7项缺IR失败，无新增失败；release成功，来源patch已包含新模块。第33轮三节点7/7代表项状态／完整用例数一致（CSRReg859），29旧行为全接纳、后态一致。scheduler101项、驱动5项、旧样本转换／报告10项通过；三节点资源查询通过。

旧IR历史计数与当前确认分列，不按哈希判定语义。minm/maxm旧2→新1、三个标量浮点族旧7→新5均由全部旧行为成员检查支持。LOAD旧54中8项违反模型有限类型，保留依据；其余46项寄存器／逐字节内存／异常结果全检查通过。转换器不猜补缺失输入。LOAD_FP已finished/23。

当前先完成三节点FWVVTYPE默认策略、实际库映射与耗时对照，再用生产版default做7项29旧行为回归，并按同机T32最长完成耗时×1.5（上限2h）确定外部墙钟；以上完成才恢复批量。每5分钟检查，每5小时或重要进展同步。单项2h上限，磁盘80GiB／累计缓存150GiB保护均保留。相同问题三次修复无效或两小时无进展时停下来交还判断。

[逐轮证据](../../.worktree/integration-run-20261110/rounds.md)；[历史阶段快照](status-history.md)；[方案](plan.md)；[remote-run skill](../../.claude/skills/remote-run/SKILL.md)。

第34轮历史诊断（后续选择已更新）：真实perf中71.5%周期在内核自旋，调用链为futex wait/wake→Z3 memory::get_allocation_size。官方源码getter无条件全局加锁，goal2sat每步调用。全节点已退出；现用Z3安装未改。实测目录有隔离原子计数候选patch／构建，分配锁与内存检查保留；C API red为T1 0.9ms、T32 118ms（每线程10万次、值一致）。候选未完成验证，也尚未纳入原允许源码范围；后续采用需明确Z3范围。

原生默认生产版已完成TDD、fmt、库862单元及全部集成／文档；顶层234通过、原7缺IR失败；release为isarch-native-default-production，尚待代表回归后切换。三节点依赖核查通过，均使用官方d6c9b4fbb、IR／配置齐全；最新内核态比例0.644%／0.0675%／0.0156%，远端未落回系统Z3。临时诊断版、生产版和旧current分别保留。驱动已补--tastic与--wall-timeout-seconds，default不设置单次SMT参数；8项驱动／审计测试通过，尚未设定新外限。

原生default后续瓶颈：step_budget占本机126/138次拒绝，全部来自FWVVTYPE mask[i]（execute pc26100）；preston130/142、4090为81/93。按规则三节点全停、预约归零，未记超时，仍215。TDD复现4200步有限调用旧预算4096导致两路径；候选仅将一次合并尝试预算增至8192，修后1路径且状态语义等价，9000步负例仍完整分叉。普通执行不受该预算截断；没有execution limit、模型或IR改动。完整测试／release进行中；下一步三节点短项与7项29旧行为回归，按同机T32数据算外限，然后才恢复未确认项。

第35轮候选回归：6项状态／用例数一致，CSRReg859→847，8旧样本全部通过，但数量变化须查全部859旧行为；已按规则全停。第36轮只在preston做全旧成员检查（samples-round4现成typed，38.4MB输入）；旧859结果保留不推翻，候选最新暂记214，未确认批次仍不启动。

第36／37轮：859旧样本全接纳、11项后态检查失败；旧二进制及仅default版本对同11项也失败，证明不是本轮新增。10项缺失保留初值输入，另422为模型合法随机输出。已TDD修复通用合并／导出元数据：AssumeReg记录未写臂保留初值，样本pre读取写前完整AssumeReg，不新增架构读取，不放宽唯一性检查；完整验证／严格语义复验中。普通队列保持停止，候选214、旧215证据保留。


## 第71轮启动时状态（第73轮更新前保留）

# 当前状态（2026-11-11，第71轮恢复96项，启动时228/347）

第71轮已恢复96普通项，启动时228/347；官方Z3／default／T32／冻结isarch-single-query-fp，外限910秒。第70轮VAESKF2_VI日志保护为误报：排队前创建的0字节日志被按mtime误计1837秒，实际运行仅0.486秒。新保护仅Popen后曾有实际输出才按单调时钟计停写，空日志仍受外限／RSS／磁盘保护。

- 恢复前未确认119项：8超时待修＋15原已知慢／待修＋5曾启动取消待续＋91当前IR无真实启动记录，互斥不重计；后两类96项本轮恢复。完整名单见实测round71-unconfirmed-status.json，历史旧IR不混算。
- 取证：VAESKF2_VI 12:23:28 WAITING，12:53:36.850 RESERVED，首个progress即误报，随后0.486秒取消；SQLite与退出／日志证据round70-log-stall-timeline.json。未计完成或外限超时。
- 验证：TDD red2失败／3错误，真实direct及停写定向18项通过；全scheduler118项（45.108秒）与驱动20项通过，diff --check通过。无Isla／IR／Z3改动。monitor_once的elapsed／log_age采用运行期指标，submitted_age另列。
- 已启用新顺序：本机priority100→4090为50→preston为10，preston仅补位。13:04本机外部任务与独立循环实测合计约52核，external_cores56／12／2；通常本机2＋4090为1＋preston1。外限910秒来自本机MVVMATYPE完整606.290730秒×1.5向上取整。
- 驱动PID/SID2499227、PPID1，stdin=/dev/null、文件日志，独立会话已核对；三节点派发证据另记round71-launch-verification.json。
- 仓库根重启：`/home/baiyifan/miniconda3/bin/python3 .worktree/integration-run-20261110/restart_official_bulk.py`。活动驱动／STOP保护保留，新轮次跳过确认和known-slow中deferred项；只有实际problem才全停修复，普通资源查询异常按节点暂停退避。

