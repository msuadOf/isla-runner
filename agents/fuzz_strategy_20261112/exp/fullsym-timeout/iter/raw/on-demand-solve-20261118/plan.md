# 按需求解：实施前设计（2026-11-18）

目标是在 fe2c9e08 指定独立树实现可切换原型；默认 incremental 的控制流和认证规则保留。源码只写指定树；按简报明确授权，报告写本 raw 目录并最终局部追加 iter/result.md。无 Git 写操作、不合并。

## 生命周期与即时查询

Solver::new 当前立即创建 native solver；Declare/Define 建 Context AST；Assert 在事务外直接加入 solver，在事务内缓冲。start_transaction 保存符号表、见证、统计和事件偏移；带 guard 时原生 push/assert，lazy_z3_scope 仅在 defer 内把 guard 改为 AST。commit 包装 guard→断言，最外层发布；rollback 恢复符号表并截断事件。next_var 不回退，全局枚举定义不撤销。

LocalFrame 不携带 native solver。冻结帧／分叉任务携带 Checkpoint，内有 Arc 执行记录前缀；恢复时重放生成新 Solver。resident 当前已分批恢复，每批默认 T；保存路径本身仍只有 Checkpoint。因此旧“保存路径各持一个冻结 solver”的表述只适用于旧 resident 恢复后，不适用于所有冻结帧。

分支可行性、臂及区域出口检查、范围／模型必需查询、断言义务都复用原查询调用点；defer 原有 Unknown 与出口认证保持。按需模式改变后端存在时间，不扩大 defer／no_smt 范围，不伪造 Sat。

## 原型契约

- `[execution_limits] solver_mode="incremental"|"on_demand"`，CLI `--solver-mode` 覆盖。进程初始化前冻结，默认 incremental；不用环境变量选模式。
- 复用 Trace／Checkpoint 的 Arc 持久定义与约束记录。活动 Solver 继续建立定义 AST，以满足 length/is_bool 等无需 check 的现有接口；并非 AST 也延迟。已发布断言用共享不可变 AST 链，事务内仍用既有缓冲，guard 只保存 AST。活动路径不持 native solver。
- 只有真实 check 才创建临时 solver，装入全部已发布断言＋全部缓冲断言＋当前 guard＋查询目标。不做切片，不跨状态 push/pop，不复用 native 前缀；Sat 模型独立增引用，查询结束立即释放 solver。
- 缓存规范化键为同 Context 中全部约束 AST 的排序、去重集合；保有 AST 引用防止 ID 重用。每 Solver 有界缓存最多 16 项，保存 Sat+模型或 Unsat，Unknown／超时不缓存。不同 Context 不共享，不宣称跨语义等价规范化。回滚后重新计算完整键，不依赖会回退的事务版本编号。
- 新模式强制所有 guard 使用延迟 AST；不改 lazy_z3_scope 默认语义。提交仍把 guard→断言发布，回滚不发布。区域合并／义务认证规则保持。已有显式增量枚举作用域和主solver文本转储若未接入则明确 panic，不做 fallback；正常 samples 模式优先验证。
- resident 复用原恢复入口：定义 AST 重放但无 native solver。bind/judge 真查询才创建临时 solver；批次销毁策略不变。

## 步骤与验收

先红测：分支两极、嵌套回滚、完整键缓存命中及改绑失效、checkpoint恢复和模型读取；再新模块、配置与 CLI 接线。运行区域120/5忽略、去重义务18、共享历史4项及必要配置回归，差异如实记录，不重复做全仓测试。fmt、release后走 scheduler 同输入／同节点／T32 配对，首档程序墙钟30s、外限45s；数据不足再到120s／135s。保留逐路径30s限时。量化真实查询、临时构建／check时间、缓存命中、push和scope时间、RSS曲线、保留路径、PMP64提交和终态率；RSS/路径只能称进程口径代理。

不改模型／基础配置／其它工作树。单步30分钟无进展、要求改默认语义、RSS撑爆时停止并报告。风险是每次装入重新内部化可能超过省下的push；AST／符号表仍驻留，不能声称内存恒定或无Z3内存。完整DAG、全域等价和大规模judge须独立签收。

## 调度选择更新

4090被常驻controller持锁；追加其队列后仍未派发，取消本路4个等待条目（无实际执行），不改他路。现本机上一批已退出，保守转本机成对比较，T32、32GiB、程序30s／外限45s不变。此前独立controller的4个预检请求也已取消并退出。

本机首次4项返回127：原生command_task本机不按inputs自动建立链接，launch.sh不存在，未启动Isla。现显式建立声明输入的符号链接，换新ID重试；程序30s／外限45s、T32、32GiB保持。该准备错误与候选性能分开。

30s四项有实际查询但不足PMP64提交；下一档程序120s／外限135s，逐路径30s、T32、本机32GiB。两侧已开启lazy/defer故push=0；不把本轮称为重现旧65%push。

为直接量化push，补充最小LOAD配对：仅CLI设lazy_z3_scope=false（双方相同），其余输入／defer／T32／32GiB不变，程序30s／外限45s。当前主对照lazy开启push为0，不能回答旧内部化问题；该小探针仅隔离guard作用域，不改基础配置。
