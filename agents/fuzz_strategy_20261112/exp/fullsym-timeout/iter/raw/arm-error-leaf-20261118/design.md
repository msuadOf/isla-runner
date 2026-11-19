# 臂内执行错误叶子：实施前设计

基线 fc7cc763，指定 perf/arm-error-leaf-20261118；不提交、不合入。源码和实验只写此树；按简报交付根 iter 报告与处理后数据。保留原工作区改动。

当前 execute_region 和 execute_loop_region 将 run_loop 的多数错误映射 incompatible_state，根事务回滚，再普通分叉。AssertionFailure/Run::Dead 已有独立死臂语义，SpeculativeReject 是推演控制而非模型错误；Timeout、SMT/Unknown、RetryCondition、IntegerConversion 和限额控制不得变成叶子。

白名单仅 Type、MatchFailure、Overflow、SymbolicLength、NoSymbolicType、Unmapped、BadRead、BadWrite、OutOfBounds、Unimplemented：它们表示当前臂无法继续的执行错误。Unreachable、缺变量/函数、无模型、Z3Error、状态不一致均不得掩盖；现有 panic 保留。类型错误在动态构造子/值操作中包含缺载荷错误，本方案不判断错误文本或模型位置。

开关默认关闭。普通 SMT 非 defer 不改变行为。defer+SMT 将 false 断言义务先冻结（完整活动守卫及前序事实），再排除正常继续域；撤销非SMT足迹并恢复cycles/attrs，根出口独立证明义务，UNSAT才提交，SAT/Unknown回滚整个候选，普通执行保留原错误。

no_smt 在错误点保存独立checkpoint快照（已有快照含全部活动到达守卫），冻结失败帧并以ExecutionError终态保存。失败快照不引用后续排除该臂的断言，正常继续域则排除该臂。各层try_region临时缓冲任务，只有本层提交才转交父sink，因此任意祖先拒绝不会发布叶子。其余臂复用既有finish_region/循环合并，不构造伪造返回值。失败任务只在普通边界交给collector，始终uncertified；专门缓存终态不计正常或Sail异常，不导出正常Sample。judge绑定前态后UNSAT忽略，SAT报告真实错误，Unknown仍失败。

TDD覆盖不可行/可行错误、开关关、非defer、嵌套回滚及错误白名单。使用独立target，官方Z3，适量区域/义务/历史/配置回归；实验scheduler T32，本机no_smt按30/120/300秒升级，defer+lazy 4090为120秒。每次先登记程序/包装/scheduler外限。OOM或30分钟无进展则停止并记录未验项。

## 追加原则与审查修复

按用户追加原则，两模式共用 retain_arm_error：先对完整活动守卫做 structural_bool，确定false直接commit_dead_transaction，不留叶子或义务；具体失败断言/Run::Dead沿用既有确定删臂并单列来源。其余保存失败快照、冻结false义务、撤事件并恢复周期，再合并存活臂，只有出口判定与最终认证标记不同。SMT的根出口聚合检查证明所有新增义务UNSAT后，缓冲叶子全部丢弃；SAT/Unknown拒绝并取消全部缓冲发布。no_smt在原有求解判定层关闭出口check，认证接口保持未认证，发布叶子。没有另写一套无SMT事件或合并算法。

审查发现并修复：失败前沿与继续前沿必须分配不同路径签名；失败快照中的并集内存事件保留守卫和重新编号；结构上与当前完整守卫互斥的兄弟非SMT事件移除，避免兄弟WriteReg掩盖失败臂首次ReadReg。SMT关系不删，结构未确定的事件不随意丢弃。缓存只读+resident原有配置冲突已修复；失败叶子不能静默跳过checker，checker重放用正常SMTContext。真正判定失败叶子只按前态与到达条件，不使用失败后的后态或返回值。

新增测试实际红阶段：缺Terminal::ExecutionError及LocalFrame.arm_error编译失败；中间合成原语未登记触发不变量panic，改用已登记not_bool在非法值上返回Type的真实原语。最终增量以输出implementation.patch和冻结isarch-final为准。所有实验使用同一程序，仅切arm_error_leaf。
