## 平铺队列合并（Angr 式）

**2026-11-18：原型、两种事件模式及六项短对照完成；不建议合并，未做 PMP=2 judge。** flat 在30秒内更早产出正常终态，但它主动拒绝有环区域，转由普通分叉继续执行；这不能单独归因于平铺队列，也不能证明覆盖更完整或整条 clause 更快。查询成本增加，六项均未生成完整 DAG。

源码仅在 `.worktree/isla-flat-merge-20261118`、`exp/flat-merge-20261118@fe2c9e08` 上修改，未提交／合并／push；未改 Sail、基础配置或其他工作树。默认 recursive 仍进入原函数，原事务实现未改。新文件 `flat_region_merge.rs` 承载队列逻辑，旧 `region_merge.rs` 仅增加策略分派和共享帮助函数可见性。完整来源见[最终补丁](raw/flat-merge-20261118/final.patch)和[版本／调度参数](raw/flat-merge-20261118/provenance.json)。

### 设计与支持边界

[实施前一页设计及追加要求修订](raw/flat-merge-20261118/plan.md)。一个根保存点、一条 FIFO 就绪队列、按分叉调用实例编号索引的等待表；片段携带 LocalFrame 和完整守卫，SMT 定义／带守卫的事件／义务在同一根 solver 中共享。内部 if 只交回队列，不递归调用区域执行器，不新增保存点；24层嵌套测试全部记录 depth=1。

同函数、同实际 PC、同调用深度／调用实例的两臂才汇合，复用最近后支配点和现有状态合并。虚拟出口对应不同 End PC 时明确 region_escaped 拒绝。任一拒绝回滚整个根尝试，普通分叉继续；符号断言拒绝沿用 replay，Unknown 始终拒绝。defer 仍先冻结错误义务再假设成功，根义务 UNSAT、出口 SAT 后才发布。**内部汇合尚不能独立脱离根回滚**；本原型没有改变默认递归事务契约，也不是跨 worker 的全局状态合并器。

| 状态 | 处理与理由 |
| --- | --- |
| 寄存器、内存、完整守卫、SMT依赖、读足迹、合并记录、断言义务 | 必须保留；决定后续执行、输入域及导出语义。定义先于使用、断言先后不能因无序模式丢弃。 |
| 继续执行会读的 vars、未来赋值仍需的槽位、地址逃逸槽位、RETURN | 保留；复用活跃性分析。未来赋值槽位若被删除，执行器会把它误当寄存器，红测已复现并修正。 |
| join后已死的普通 vars | 汇合前从两臂、基态和恢复帧删除；进入区域前已存在的死局部值也不做 ITE。 |
| caller 局部值、stack_vars、stack_call、MergeHistory | 两臂内容相同则共享原帧的 Arc／共享历史，不做 ITE；返回后的 caller 局部值仍可继续使用。临时调用 push/pop 的容器地址可不同，按内容核对。 |
| backtrace | 当前必须共享保留：候选 `isla-lib/src/executor.rs:2859` 的返回闭包从 backtrace.pop 恢复 function_name；并非纯调试数据。不按回溯内容做 ITE，只检查调用深度和 continuation 身份。 |
| lets | 属于跨调用可访问的语义绑定，本轮保守保留／共享；单函数 vars 活跃性不足以证明它们已死。 |

支持无环结构化 if、嵌套汇合、臂内调用及调用内 if、已有可推演全局状态。明确拒绝回边、已返回 Dead／具体失败臂、不同返回PC、不可兼容状态、内存写及设备副作用；其中新标签 flat_dead_arm 专门记录死臂不支持。defer 中仅加入约束的 assume(false) 不等于即时返回 Dead，仍作为候选受根条件认证，不能据此宣称实现了任意死臂的足迹清理。

### 全局配置和事件语义

按用户追加要求，新增字段只放 `[execution_limits]` 顶层：

```toml
[execution_limits]
path_merging = true
merge_strategy = "flat"  # 默认 recursive
ordered_events = false  # 默认 false；本原型仅 flat 消费
```

对应 `--merge-strategy=recursive|flat`、`--ordered-events=true|false`，无运行时环境变量开关。既有 `region_options` 字段原样保留，新增字段放旧嵌套位置会报错。没有新增深度／solver／化简开关。

关闭顺序时，将 AccessLog 的读足迹和最终寄存器写出按寄存器／字段规范排序，视为带完整臂守卫的集合，不要求互斥臂有共同访问偏序。实际事件仍以现有 `(guard, Event)` 缓冲、按片段追加，缓存格式未增加集合类型；SMT定义顺序、臂内执行和断言顺序保持。开启时沿用原访问偏序检查，反向写序形成环则 register_sequence 拒绝，保留普通路径。这保留的是兼容的**访问足迹偏序**，不能把两种模式说成精确并发事件回放。

候选树内的具体消费者与约束（[带行号源码证据](raw/flat-merge-20261118/source-audit.json)）：

| 消费者（Isla内路径） | 依赖及本轮影响 |
| --- | --- |
| `src/isarch/samples.rs:282` | 按读／写顺序补前态，写后读不能倒灌成输入。根提交仍先发布初态读取、再发布合并后的最终写出；不能任意洗牌这些事件。 |
| `isla-lib/src/executor/samples.rs:327`、`:365` | 按访存事件遍历，pre首次插入、post后写覆盖；改变同一路径内存写后读顺序会改变语义。本原型两种模式都拒绝推演内存写，读事件保留臂守卫。 |
| `isla-lib/src/executor/path_cache/trace.rs:14`、`:60`、`:88` | 缓存保存／恢复有序 Vec<Event>；无序是上层足迹语义，不改变SMT重放的定义依赖顺序。未签真实候选缓存恢复等价。 |
| `isla-lib/src/executor/sample_dag.rs:46`、`:58`、`:153` | 按trace顺序导出SMT定义及sequence，并序列化访存；不能把无序理解为删除定义依赖或任意交换访存。源码路径已核对，本轮无完整DAG产物。 |
| `src/isarch/resident.rs:102`；`isla-lib/src/executor/samples.rs:392`、`:528`、`:804` | judge／--check-samples 继续经原SamplePath绑定和内存物化；读取的守卫来自合并记录。两输入真实签收本轮未执行，不继承fe2c9e08基线PASS。 |
| `src/isarch/exec.rs:391` | 普通输出显式恢复真实访存时间顺序；精确事件使用者不能把互斥臂足迹并集直接当成一次执行。 |

### 验证

TDD留有配置未实现、死局部值、未来赋值槽位、反向事件序、不同End PC的红测。最终区域套件 **127通过／5忽略**，其中新增flat **9项×即时／defer-lazy×有序／无序四种组合**；去重／义务14、共享历史4、顶层配置1、CLI1通过，fmt／diff检查与最终release通过。[验证日志](raw/flat-merge-20261118/flat-merge-regions-final.log)、[本次审查及修正](raw/flat-merge-20261118/review.md)。

简报的120/5与18不是该指定基线实际测试数量：fe2c9e08原区域为118通过用例＋5忽略，去重／义务模块为14；本轮没有删改原测试。首次并行区域套件有全局计数诊断失败（34/28），原证据保留；串行整组通过后，最终修正再次串行复验通过，不签并行测试模式PASS。默认recursive的原行为回归通过，但没有证明所有模型输出逐字节一致。

### 同二进制、同输入的30秒对照

六项均在4090依次由共享scheduler调度，T32、官方Z3 5.4.0、同完整current.toml／IR，lazy/defer/witness开启。逐路径30秒、程序墙钟30秒、TERM清理最多5秒、scheduler外限60秒；scope限制32GiB。两项continue选项已启用，没有改他路队列项或线程数。[提交前预算](raw/flat-merge-20261118/budgets.md)、[六项参数](raw/flat-merge-20261118/batch-30s-r2.json)。

| clause／策略 | 正常终态 | 正常／总终态每分钟 | 已返回 check 数／线程秒 | scope 峰 GiB | RSS 短窗斜率 GiB/min |
| --- | ---: | ---: | ---: | ---: | ---: |
| LOAD／recursive | 0 | 0／12 | 951／79.672 | 2.804 | 3.149 |
| LOAD／flat 无序 | 222 | 444／456 | 4780／597.666 | 3.428 | 6.277 |
| LOAD／flat 有序 | 233 | 466／478 | 4639／631.341 | 2.214 | 1.227 |
| STORE／recursive | 1 | 2／18 | 965／22.913 | 2.166 | 2.474 |
| STORE／flat 无序 | 156 | 312／328 | 4281／623.249 | 3.591 | 6.211 |
| STORE／flat 有序 | 226 | 452／468 | 5181／651.849 | 3.344 | 5.432 |

终态/min按共同30秒窗口折算；总终态含Sail异常。check列仅包含已返回的真实查询，耗时为线程秒，不含仍在执行并被TERM结束的查询；没有查询导出截断或JSON损坏。RSS每项只有约17秒和30秒两个采样点，斜率是这两点的弦，不能外推长期内存增长；scope峰值是完整任务scope口径。

| clause／策略 | 已结束根尝试结果（次数） |
| --- | --- |
| LOAD／recursive | region_escaped=73；solver_unknown=23；state_effect=3；success=107 |
| LOAD／flat 无序 | exit=2；flat_dead_arm=204；has_back_edge=83；region_escaped=71；solver_unknown=318；state_effect=3；success=735 |
| LOAD／flat 有序 | flat_dead_arm=200；has_back_edge=77；region_escaped=63；solver_unknown=337；state_effect=3；success=725 |
| STORE／recursive | exit=2；region_escaped=70；solver_unknown=24；state_effect=8；success=116 |
| STORE／flat 无序 | flat_dead_arm=215；has_back_edge=82；region_escaped=66；solver_unknown=263；state_effect=15；success=776 |
| STORE／flat 有序 | flat_dead_arm=243；has_back_edge=95；region_escaped=69；solver_unknown=327；state_effect=8；success=819 |

结果分布取最后周期快照的**已结束根尝试**，不包括在途尾段；flat内部等待项不登记递归子尝试，不能把它与recursive的inclusive成功数直接相除。完整inclusive／root及查询分账在[处理数据](raw/flat-merge-20261118/tables.json)，只读入口为[analyse.py](raw/flat-merge-20261118/analyse.py)。

六项PMP64区域提交均未观测到。recursive的区域轮号最远LOAD45／STORE44；flat拒绝该有环区域，普通分叉没有采集相同轮号，故最远轮号为**未测，而非0**。flat正常终态说明部分路径已抵达clause出口，不能据此补签PMP64区域提交。六项均无manifest／完整DAG，不能计算整条clause完成加速比；单次有序／无序结果也不足以排性能名次。

### 收尾与建议

六项全部按测量窗口退出124，execution_confirmed=true、OOM=0；远端六scope均inactive且ControlGroup为空。[退出审计](raw/flat-merge-20261118/exit-audit.json)。首版六项因审查修正而在启动前取消，未执行；最终实际模型运行仅上述六次。共享controller仍为其他会话服务，未停止或接管它。源码及冻结程序留在指定树，根仓只更新本议题文档／证据。

**建议保留为默认关闭的实验候选，不合并。** 下一步先补普通分叉的轮号观测，并在相同合并支持域下做1–2分钟对照，或先实现平铺循环前沿；这样才能区分“平铺队列收益”与“提前放弃长区域”的收益。死臂的跨片段足迹清理、内部成果独立发布、精确事件消费者、完整LOAD／STORE、真实cache恢复、PMP=2两输入judge／--check-samples及全域等价都未验证；本轮不自动长跑、不借用旧语义签收。

