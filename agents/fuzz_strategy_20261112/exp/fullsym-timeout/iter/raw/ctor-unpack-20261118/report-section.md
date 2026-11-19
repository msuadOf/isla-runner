## 构造子解包回退

2026-11-18。**原假设在真实现场得到支持，但本候选不建议启用。** 缺失构造子载荷的失败来自不可行match臂被继续执行；普通SMT对同条件的80份完整现场全部得到UNSAT。默认关闭候选减少了这类区域失败，但5分钟对照没有通过整体性能门：LOAD 总终态/分钟变化-20.6%，正常终态数 978→594，RSS采样峰4.204→5.444GiB；STORE 总终态/分钟变化+10.6%，正常终态数 986→863，RSS采样峰4.147→4.377GiB。未合入、未提交、未push，未改主工作区源码、模型或基础配置。

### 根因与实证

首份LOAD值只有`E_Load_Addr_Align`、`E_Load_Access_Fault`载荷，实际标签表达式为`#x000008d0`（2256=`E_Load_Access_Fault`），却尝试取2250=`E_Extension`的载荷。在`exceptionType_to_str` pc13，IR的`is`检查含义是“不是此构造子”：跳到pc16的`tag != E_Load_Access_Fault`本已为假，普通执行应在pc14返回`load-access-fault`。无SMT/defer跳过分支可行性检查，继续经过这些不可能的match臂，到pc79解包不存在的Extension载荷，区域于是拒绝。

Extension末臂没有独立assert(tag=Extension)，而是靠前面的match排除隐含选中；这是原假设需要补准的细节。`exceptionType_bits_forwards`同为pc79，Sail位置`core/types.sail:265:14`；字符串函数对应299:16。另捕获261/262/295/296行的Breakpoint载荷解包，同属不可行臂，不是新增的模型类型错误。

所有回放保留原已发布前缀、缓冲断言及完整活动守卫，用普通SMT配置离线检查，没有在无SMT运行中插入check。80份结果分布为{'unsat': 80}；源码分布：261行/E_Breakpoint 1份、262行/E_Breakpoint 6份、265行/E_Extension 16份、295行/E_Breakpoint 9份、296行/E_Breakpoint 16份、299行/E_Extension 32份。采样每个源码位置最多4份、每进程最多16份，覆盖多个关闭侧运行，**不是随机抽样，也不是对全部失败逐条证明**。符号if产生A/B、C臂解包的最小测试复现原错误，普通分支查询UNSAT；区域差分测试验证完整覆盖与返回关系。

### 出现位置、类别与占比

| 运行 | 最深叶总数 | 执行臂构造子解包 | 当前表示/值合并限制 | 其它 |
| --- | ---: | ---: | ---: | ---: |
| LOAD off | 1504 | 1488（98.94%） | 16（1.06%） | 0 |
| LOAD on | 781 | 0（0.00%） | 781（100.00%） | 0 |
| STORE off | 1308 | 1308（100.00%） | 0（0.00%） | 0 |
| STORE on | 694 | 0（0.00%） | 692（99.71%） | 2 |

本表最深叶总数含`union_payload`，不是传播后的`incompatible_state`分母。这里“执行臂构造子解包”指pc79的最深错误分类，其中抽取的完整现场已证不可达；未逐条查询余下每个叶子。其余为当前表示不支持的具体字符串/I64或载荷位宽合并，未把它们的臂可行性另行认证，不宣称模型在语义上绝对无法合并。开启后的主要限制是`exceptionType_to_str` pc64的`String`/`String`、`concrete_required`；没有放宽这些检查。其它2次为`clint_dispatch` pc11的执行臂不支持值，未逐例定位，未计作构造子解包。完整分类及源码位置见[leaf-causes.json](leaf-causes.json)。

### 实施与证明边界

性能受测v1为原冻结`isarch-final`及`implementation.patch`。收尾新增符号重定义反例实证v1误把可行守卫判为假，已在最终v2用新鲜DefineConst冻结记录时的守卫；v2性能待复验，以下5分钟数据不转署v2。只改`.worktree/isla-ctor-unpack-20261118`，分支`perf/ctor-unpack-20261118`，基线`fc7cc763c4496bcf0b72bd25dd6f921cfff167b0`。新增`[execution_limits.path_merge] defer_ctor_unpacks=false`，只处理延迟区域中SymbolicCtor缺少目标载荷的情形，不伪造载荷、不改普通执行的Type错误，也没有模型名、函数名或位置特判。

缺失载荷发送专用内部控制信号；臂结束时用完整到达守卫和前序前提冻结“此臂不可行”义务，再加入正常结果的false条件，撤去非SMT事件足迹，恢复周期计数和定义属性。SMT定义、类型事实和义务保留到根出口。普通SMT沿用原反例查询，只有UNSAT可提交；自身成功条件和正常出口域不能证明自身。无SMT则额外要求完整守卫自身经既有`structural_bool`化简为假，不借用未认证的安全假设；化简不成恒假即Unknown、拒绝整个区域。

5分钟真实运行中新增根出口死臂证明日志共0次；因此本轮未获得真实根出口签收样本，不能把单元测试签收转述成整条LOAD/STORE的语义签收。候选输出仍标记uncertified，PMP judge、完整DAG、全域等价及更长时间RSS均未验证。

### 5分钟同程序对照

| 指令 | 开关 | incompatible_state | 区域成功率 | 总终态/分钟 | 正常终态/分钟 | 总/正常终态 | RSS采样峰 GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LOAD | off | 12652 | 58.11% | 340.95 | 194.77 | 1712/978 | 4.204 |
| LOAD | on | 5423 | 71.55% | 270.70 | 118.06 | 1362/594 | 5.444 |
| STORE | off | 10200 | 62.57% | 337.03 | 196.28 | 1693/986 | 4.147 |
| STORE | on | 4835 | 70.97% | 372.78 | 171.85 | 1872/863 | 4.377 |

全部T32、本机`public-Super-Server`、同一冻结isarch-final、同一IR与完整PMP=64配置，只有新开关不同；沿用无SMT、defer/lazy/witness，诊断两侧均开启。同一主控串行调度，未改其它任务的线程数。程序墙钟300秒（保留逐路径`--timeout 300s`），包装收尾最多5秒、scheduler外限315秒；RSS达到24GiB即停止。实际都按预算结束，panic 0、未触RSS门槛。

`incompatible_state`和成功率取最后一个完整15秒周期快照（各285, 285, 285, 285秒），成功率=successes/(successes+failures)；最深原因取结束信号快照，父传播另列，二者不能混成一个分母。终态取全部PATH_CACHE_TERMINAL日志，按实际墙钟算每分钟；“正常”只表示正常返回的未认证候选，不表示judge接纳。RSS为每秒采样峰。单次配对、诊断开启的结果不证明稳定加速或全域退化；本次未达到推广条件。

### 验证、保留数据与收尾

先30秒复现、再2分钟定位和4项开关短档，最后4项5分钟。短档LOAD总终态428→524、正常192→152；STORE总620→709、正常176→153；与5分钟形状不同，不以短档总终态增加签收收益。早期原样输出错误被scheduler按单项错误提前取消，后续包装保留raw.log并仅向scheduler输出结束摘要；各次失败和退出码均保留，不冒充跑满或PASS。

性能受测v1的17项定向通过；最终v2的18项构造子定向测试、release构建、fmt和diff检查通过；覆盖符号重定义反例、配置默认关闭/错误位置、最小复现、区域覆盖和返回差分、自证反例SAT、Unknown拒绝、零check、事件与周期撤销、诊断完整守卫。一次未加--lib的命令被继承的path_cache_golden夹具Arc字段编译错误阻塞，未修历史夹具、未记为通过。未做完整make solve或真实judge。

本任务15个已执行scheduler请求均已确认退出，无本任务在途或待清理后代；包装0只表示完成预算收尾，子程序-15不是完整探索成功。共享主控继续服务其它会话，未停止其它任务。代码、冻结程序、原始日志、配置、命令清单及补丁保留在指定工作树`output/ctor-unpack-20261118/`；根raw只留Markdown与处理数据。不开启默认、不合并，保留候选供后续决定。

[源代码与轨迹核对](source-audit.md) · [方案](design.md) · [有限验证](verification.md) · [局部审查](review.md) · [原始指标](comparison.json) · [普通SMT回放](replay-results.json) · [退出审计](exit-audit.json)。
