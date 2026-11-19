# 复用审计：平铺与递归尚未成为两个组织者

结论：当前不能靠机械搬函数得到“同一核心＋调用栈／队列”。共用的是执行循环、状态合并、根出口协议与查询后端；两套实现的臂事务、挂起、循环和访问顺序仍不同。按用户追加第5条，停在设计，不继续补 flat 死臂或运行重测。

受审版本：指定分支起点 `76235a36`，合入固定 `isarch@220d30c1` 后的冲突解决树；未包含其它四个并行分支。以下路径以 Isla 工作树为基准。行数含签名、空行和注释，功能行数为估计且可能重叠，不相加作为代码量；完整函数物理范围见 [source-sizes.json](source-sizes.json)。`region_merge.rs` 共2123行，`flat_region_merge.rs` 共426行。

## 逐项对照

| 核心块 | 递归现状与约计行数 | 平铺现状与约计行数 | 复用判定与缺口 |
| --- | --- | --- | --- |
| 区域准入与挂起 | `try_region` 342行；同出口循环才设置 pending_branch，其它内层分叉正常递归，执行准入、深度和规则检查 | `suspend` 21行；`try_region` 的 flat+嵌套分支在上述检查前返回 | 准入没有统一；统一所有分叉为片段需改内层调用和恢复协议，不能只搬函数 |
| 臂基态与共享预算 | `execute_region` 初始化约60行；设置 entry/write/depth/remaining/iteration_budget/origin，按只读循环与限制决定逐轮预算 | `execute_region` 初始化与入队约80行；depth固定1、iteration_budget=None，根只建一个预算计数器 | 重复且策略不同；-1均为None，不创建计数器；有限预算时平铺缺只读单轮续配 |
| 臂一次推进与关闭 | 普通臂约90行、循环臂关闭与错误约90行；run_loop＋有守卫保存点、check_sat_for_arm、提交或撤销 | 约45行；run_loop＋with_transaction_condition；同一根保存点，无每臂回滚层 | 都调用真实run_loop；结果分类重复，事务边界不同。新共享advance必须连同挂起／恢复边界一起设计 |
| 到达汇合点与值合并 | `finish_region` 128行、`merge_states` 360行；接纳两死／单活／双活臂；公共局部值、寄存器、内存和访问校验 | 调用同一个finish_region；调用前的对齐、活跃槽裁剪与排序约85行；只接纳双活，断言结果Merged | 值合并已复用；调用前后协议仍独立。不能为复用改掉recursive原来的裁剪条件 |
| 根出口、义务冻结／提交 | `try_region` 中约135行；with_deferred_region_queries→check_deferred_assertions→根check_sat→commit，失败回滚；义务实现保留在smt/deferred_assertions.rs | 根路径直接共用try_region及相同SMT接口；循环收尾另写约45行的完整退出守卫／单臂合并 | 并非缺根出口认证；问题是片段产生义务的前序约束和事务生命周期不同，不得再写flat版本 |
| 死臂与断言 | 普通臂约45行、循环约45行；Unsat或Run::Dead／已允许的AssertionFailure→commit_dead_transaction；不允许的断言转SymbolicAssertion；内层全死时撤去父臂后缀 | 约20行将Unsat／Dead／AssertionFailure统一拒绝为flat_dead_arm；无单死／双死汇合传播 | 缺失。commit_dead_transaction不只写非守卫：它回滚最内层保存点、状态表、cycles和义务，再加入死亡约束。不能对flat当前根直接调用 |
| 循环识别、退出折叠与续配 | `execute_loop_region` 425行；循环条件与限制、exit_spine、累计退出前沿、完整轮重新建工作项；fold_loop_exit 22行检验只读／End；step 54行含实际回边续配 | 循环识别与处理约60行＋fold_exits 24行；识别同PC等身份后按轮重入，prepare_states另裁剪；直接共用fold_exit_frontiers 61行 | 记录重编号／值折叠已共用；资格、轮次与退出协议未共用，递归只读限制和按轮续配没有自然继承 |
| 有限预算切段与继续任务 | 循环内约70行创建continuation／return_guard，根try_region约45行发布两普通前沿；can_segment／can_fold_iterations共17行 | 无continuation；统一返回RegionOutput::complete；有限共享预算耗尽整根拒绝 | 平铺缺预算切段；不是计数器类型修复能够补全 |
| 查询见证与前缀压缩 | `smt/dedup.rs::check_sat_for_arm`、`smt/witness_shadow.rs::witness_fast_sat`和事务见证处理均为公共后端；循环重置时调用compact_region_query_prefix | 同样调用check_sat_for_arm及同一solver；没有循环折叠后的compact_region_query_prefix | 不能写“flat完全没有见证快路”。公共查询算法已存在，调用时机、保存／恢复模型和前缀压缩不同；收益差异待同位置真实查询测量 |
| 合并记录／共享历史 | finish_region 128行、publish_committed_records 39行、fold_exit_frontiers 61行；三种臂存活分布与continuation均有记录 | 已共用上述记录函数；另生成Join／LoopPrefix记录编号约10行，单活／全死／切段没接入 | 共享容器已复用；逻辑记录的创建与父子连接没有覆盖全部组织状态 |
| 事件与初值提升 | AccessLog约55行、promote_initials 34行；每臂保存点；LoopWork.arm_start为连续后缀；事务discard约20行只删非SMT事件，rollback恢复cycles | 全局广播promote_initials约25行；共享根里用完整守卫执行，死臂跨片段撤销未实现；无独立cycles恢复 | 所有权／提交顺序是关键缺口。FIFO会把兄弟臂事件夹进后缀，旧discard接口不能直接套用 |
| 访问偏序／有序无序 | merge_states中约130行，校验共同读序与读写偏序拓扑；并不读取ordered_events字段 | prepare_states共40行，含约25行在ordered_events=false时排序读写足迹，之后再调用公共合并 | strategy目前还改变可合并支持域；两组织者在同一事件选项下必须先统一核心策略。将flat排序直接加到recursive会改变既有行为 |
| 错误→拒绝 | 普通与循环各约30行；相同AssertionFailure白名单、Z3Unknown、Smt／Timeout与其它错误分类 | 约20行；AssertionFailure变FlatDeadArm，其他错误多直接上抛 | 重复且不等价；可抽公共分类器，但单独抽出并不能解决事务／循环问题 |

## 无法机械抽取的三个具体交界

1. **悬挂调用栈与FIFO不能共用现有LIFO保存点。** `smt/transaction.rs::rollback_transaction`要求token等于最内层；`with_transaction_condition`退出要求保存点层数回到进入值。递归非循环分叉在run_loop内同步进入try_region；FIFO要在未完成子分支时归还控制权，再推进兄弟片段，必须显式保存继续状态与事务所属关系。把递归函数换成队列回调会改变这些边界。
2. **死臂不能靠一个起始下标清理。** 例如根臂A写事件a，队列切到B写b，再回到A的后继发现死亡。对A起点调用discard_transaction_effects_since会连b一起删掉；保留全部则泄漏a。现有接口只表达连续后缀，且cycles、义务与符号表也由保存点恢复。需要逻辑臂的所有权或隔离载荷协议，约束与定义能否保留也必须分别说明；仅按guard删一条SMT断言不够。
3. **循环“本轮完成”的定义绑定DFS工作栈。** `single_work`、`exit_spine`、`arm_start`、`exit_prefix`、`return_guard`、`largest_round`共同决定何时折叠、续配、压缩查询前缀和发布continuation。FIFO没有pending.last()代表唯一活动脊柱的保证，必须变为显式汇合依赖和完成状态，涉及425行循环控制主体，超出机械抽取。

另有行为冲突：将flat独有的活跃槽裁剪与无序排序推广给recursive，会改变默认支持域。提取时必须先以递归的原规则作为共同语义，并把事件选项的产品含义单独说清。该问题不能由“测试没有失败”代替设计决定。

## 对历史性能说法的限定

用户提到3342对154线程秒，约21.70倍，只说明旧窗口观测差距；旧实验还混入死臂拒绝后普通执行、逐路径30秒截断、循环支持与前缀不同。当前源码足以证明能力和事务协议不一致，不能据此证明21.70倍全部来自某一个原因，也不能证明“单个共享solver积累”已成立。本轮未启动新在线查询，不用历史数据填写本版本性能表。
