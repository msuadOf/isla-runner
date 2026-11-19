# 回退源码定位（fe2c9e08）

## 嵌套与资源

region_merge::try_region 在已经有 frame.region_execution 时取原 depth+1，否则1；跨普通函数调用继承同一个 region_execution，调用本身不加depth，调用里的新区域尝试才加。LoopWork同调用层、同出口的循环分叉挂起到本层工作栈，不另加depth。frame.backtrace.len为独立的调用深度。

原MAX_REGION_MERGE_DEPTH=16不是Sail模型语义；每层推演有外层回滚事务和当前臂事务，注释明确为MAX_TRANSACTION_DEPTH=64留一倍余量。延迟Z3作用域只省原生push/pop，仍建立Rust保存点、克隆声明表等状态。v1–v3保留64层事务assert，真实短测最大事务深度10，没有触及；最终v4先以96层回归复现此assert，再移除硬编码阈值，使默认不限不会被另一个固定深度约束替代。LIFO、唯一事务句柄、条件/模型/事件恢复不变量均保留；96层提交／回滚和40层区域全输入差分通过。真实更深任务的栈／内存边界仍未测。

try_region内层任何拒绝一路传播到根，沿各层rollback_transaction撤销；最外层返回RegionResult::Rejected，再以普通分叉执行。旧区域所做前缀／两臂工作被重算。merge_timing的根失败wall_seconds给出已结束的推演线程秒，不含回退后普通分叉额外成本；不能将它当整个失败的端到端代价。

## incompatible_state 全部生成入口

- region_merge.rs:682：根统一错误映射，非SpeculativeReject/Smt/Timeout错误归入本类；unattributed_error补没有叶子记录的错误。
- :867：普通区域execute_arm的其它错误（Type、IncompatibleMerge、OutOfBounds等）统一映射；Z3Unknown单列solver_unknown。
- :1111闭包：merge_states里的局部／let槽缺失或未初始化未能配对（:1201附近）、局部值merge_val失败（:1240附近）、寄存器值merge_val失败（:1300附近）。IncompatibleUnionPayload单列union_payload；SMT/timeout原样。diagnose_slot及递归ValueTrace给出名字、字段路径、左右形态、位宽和sort。
- :2051：循环execute_arm的其它错误，与普通区域相同。

:1092是诊断reason字段而非新增ExecError生成点。内存、事件、读写顺序等有MemoryWrite、RegisterSequence、CalleeStateWrite、RegionEscaped等独立原因；不能将它们都归到incompatible_state。本文件没有独立的memory.merge调用；写内存的支持与拒绝由现有事务和静态副作用检查控制。

## defer即时答案规则

region_merge::feasible（原:137）在defer内直接保留两臂候选，不查SMT，不把候选登记为双SAT；note_jump_results也在defer内禁止登记双SAT。两处臂收尾在defer下候选继续，最外出口统一验证。普通分支可行性“必须当场真答案”的规则在这个版本已经不存在。

仍需答案的主要入口：check_sat_with_for_range（长度／索引／整数转换安全检查），以及普通check_sat_with（寄存器向量索引安全、符号构造子解包等），check_sat/模型取值。defer内它们返回Unknown，调用方经is_sat/is_unsat传播Z3Unknown，区域映射solver_unknown。

可放宽的仅是可表达为布尔安全条件的情形：当前范围候选冻结not(query)为现有deferred_assertions义务；构造子候选冻结tag=ctor为义务。保持完整到达守卫和当时前序断言，先证明反例为空再提交，失败仍回滚。不允许直接返回伪SAT、不允许假设完整模型值／动态长度、不允许给不存在的构造子载荷编造值。

## 历史主因与收益上界

历史nosmt原始拒绝：LOAD4528/4557、STORE4870/4878为execute_arm；其中主位置core/types.sail:265/299的构造子解包（见source-map.json）。这只是原始叶子统计，不能与根4543/4876逐项相加；传播复计另列。当前基线没有no_smt，短测先在更早的mandatory query回退，不能把历史主因当成本轮已复现。允许已有候选载荷的标签检查延后，最多减少此类可证明安全的解包，不可能消除真实标签不符、候选表根本没有载荷或形状不兼容。
