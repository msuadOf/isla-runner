# 通用符号条件延迟合并（实测进行中）

当前仅签收限定正确性，尚无五目标完成结论。已在独立R9 Isla副本实现默认关闭的 `lazy_region_conditions`：只对无环、安全效应区域延迟比较原语的恒定性证明、Jump入口两臂查询及臂收尾查询，直接按完整守卫执行并以ITE合并。模型和 `accrue_fflags` 没有修改，条件性的 `dirty_fd_context` 保留；不是无条件写dirty。五目标使用R9原IR、default/path-merging/T32、默认60秒SMT和7200秒外限，后台逐项运行。

候选为[isla-fflagscond-20261112](../../.worktree/isla-fflagscond-20261112/)，源码在其 `isla/`，二进制在其 `bin/isarch-fflagscond`。未改集成树、集成run、现有二进制、主队列STOP/progress/driver、模型或共享Z3；没有R8 General候选、fpexc新IR或execution limit。

## 原查询的调用顺序及用途

以下行号指R9集成基线源码（本轮只读），不是Sail模型中的标准行为调整。

1. `isla-lib/src/primop.rs:1019` 的 `eq_bits` 验证宽度并构造相等式，`1033` 的 `neq_bits` 取反。它调用 `primop.rs:136` 的 `try_concretize_bool_exp`：先查 `P && !C`，UNSAT则返回具体true；再查 `P && C`，UNSAT则返回false。否则定义符号布尔。这里是恒真/恒假具体化，并非执行if两臂；超时为真实错误，不会退成符号结果。`Unknown` 与超时错误有区分。
2. `isla-lib/src/executor.rs:2037` 的Jump先 `eval_exp`，因此条件原语可能在进入Jump之前就超时。`executor.rs:2133` 起对符号条件分别查可真、可假；普通执行用General查询，推演用 `region_merge::feasible`。结果决定剪除不可行臂、单臂继续或fork/尝试区域合并。旧代码只在两边都可行后才进入 `try_region`。
3. `isla-lib/src/executor/region_merge.rs:320` 的 `try_region` 做CFG/效应准入与完整事务；`execute_region:542` 分别带C、!C守卫运行真实执行器。`region_merge.rs:625` 在每臂到汇合点时再做SAT检查，UNSAT才删死臂，Unknown/错误拒绝本次推演。
4. `region_merge.rs:127` 的 `feasible` 是实际三值检查：Unknown拒绝，错误传播，不把它们当作UNSAT。`executor.rs:2390` 起另有悲观断言与失败断言处理，不能把“存在失败输入”当作整臂不可达。
5. R9的 `smt.rs:2953` 及 `smt/query.rs` 已会对部分复杂布尔/FP查询使用完整前提的普通快照检查。错误枚举名CheckSatAssuming不能单独证明实际底层API使用了非空assumptions。本轮优化的是是否需要该查询，不是再替换求解器策略或放大预算。

故只改Jump不能绕开第一层；只取消入口检查仍会在臂收尾重复求解同一巨大flags条件。

## 方案比较及正确性边界

| 变体 | 结论 |
| --- | --- |
| 仅延迟比较原语具体化 | 语义可保持，但Jump可行性和臂收尾仍会查询，不能覆盖共同热点；未采用为最终实验。 |
| Jump先合并，仍查每臂SAT | 可减少入口查询，昂贵查询仍会被移到臂收尾；未作为最终方案。 |
| 保守安全区域全部延迟，保留完整守卫和ITE | 本轮实现。成功区域无需为C恒定/两臂可行性求解；遇到安全门之外的情况整事务拒绝，恢复原流程。 |
| 任意分支/断言/副作用都无限延迟 | 不采用。部分函数可能panic，悲观断言有存在性语义，内存/I/O等效应不可用solver回滚；不能声称通用地多执行一臂总无害。 |

设进入区域的条件为P，分支条件C，两个状态变换T/F均能安全推演。每个输出寄存器/局部值合并成 `ite(C,T(v),F(v))`。`P && v'=ite(C,T(v),F(v))` 与 `(P&&C&&v'=T(v)) || (P&&!C&&v'=F(v))` 等价；P已蕴含C或!C时，另一臂的永假守卫不增加可达状态。P本身矛盾时，正常输出仍由生产collector的真实SAT检查过滤。所有实际约束、类型初始化和初值提升继续走既有带守卫事务，不删前提。

**不是仅凭Pure就提交**：独审发现不可行臂中的 `zeros(-1)` / 整数除零可以panic，已用red测试复现。本轮增加封闭的通用原语/操作数安全门：布尔、等宽BV、包装整数算术/比较，以及具体可表示的窄化、单宿主字内合法边界切片/更新。未知或部分操作在调用前拒绝；Exp::Op也走同一安全边界。不捕获或吞掉panic，不改原语的普通执行语义。

**断言与重试**：assume和乐观/悲观assert仅具体true可在该模式中继续；符号/false参数在求解或添约束前拒绝。失败/Dead不能未经证明当作整臂死亡，须完整回滚后执行旧可行性/断言流程。三类长度/整数转换/条件重试在统一分发入口先拒绝，不进入模型枚举后再勉强继续。Force、回放、采样状态、回边、内存/不透明效应和递归调用不启用本优化；预算不足只拒绝合并，普通执行不截断。

**Poison与judge/导出**：生产collector可能在最终SAT前报告Poison，不能单靠“最后再查SAT”保护。已复现假前缀/双Poison反例，修复为Init/assign以及臂提交前递归排除局部/let/RETURN/寄存器中的Poison，遇到则回滚恢复旧流程。寄存器单臂读取、初值和读写事件继续使用R9的守卫记录；不把未激活臂的读写伪造成实际架构行为。最终judge/check-samples依旧用完整前提与同一最终模型检查真实输入和后态，超时仍报错。

后续真需分叉、断言、索引/类型证明时保留原查询；未承诺任意区域全程零SMT。路径分组、fork数、不可行迹和用例数量可能变化，不能把数量相同当作语义证明；本轮另做真实旧样本接纳/后态检查。

## 实施与验证

- 新开关 `[execution_limits] lazy_region_conditions=true`，默认false；不自动启用path-merging。实验配置从R9只读复制，除该布尔项外不变。
- 初始TDD证明旧行为仍发查询；修复后10项通过，含恒定/符号条件、嵌套dirty、调用、失败/悲观断言、Poison、无环门和最终UNSAT过滤。查询计数使用test-only原生check计数，独立于会被事务恢复的路径计时统计。
- `cargo fmt`通过；生产相同 `smt-thread-interrupt` 特性的库916通过、0失败、7忽略。最终顶层复验234通过，仅原缺IR七项失败，证据为候选 `logs/top-lib-resumed.log`；被会话重启中断的旧日志不作为最终结论。
- [独审及限定复核](../../.worktree/isla-fflagscond-20261112/review.md)：两P1和一P2均在本轮修复，未关闭正确性阻断为0；评审者未跑clause，不签性能PASS。

## 整项数据（待收齐）

五目标：VFUNARY1、RFWVVTYPE、FVVTYPE、FWVVTYPE、VFUNARY0。逐项 `runs/<clause>/command.json`、`result.json`、完整log/dump及GNU time RSS均在候选目录；单并发T32，原生default，SMT默认60秒，外限7200秒。R9历史对照和最终表将在结果收齐后补入，不以中间merge成功数当完成。

旧回归计划：三项旧浮点（含原32份旧样本）；R9二进制完整重跑VMTYPE/VCPOP_V并导出旧语义样本，再在新模式重新check-samples；另验VSETVLI旧样本。基线未完整完成时不冒用部分导出作完整旧样本集合。

第83轮仍运行；没有申请/抢占其owner或写其任何队列文件。候选40GiB准入、20GiB停止线，仅管理自己的进程树，每5分钟terra只读复核追加候选monitor.log。结果未收齐，目前不建议并入。

启动诊断记录：v1首条VF在统计长时间不变后约940秒人为中止，原log/RSS保留runs-v1，不作SMT错误或7200秒结果。perf_event_paranoid/ptrace权限不允许采样，未拿到用户栈，故未宣称实测精确定位。源码发现新增的无环CFG/活跃性分析副本，v2改为复用R9已有区域分析并直接拒绝has_back_edge；资格缓存命中不再复制完整帧及历史合并记录。v2从头测量。

## 静态覆盖障碍（续接时核实，非新增性能版本）

R9原IR的 `accrue_fflags` 真臂调用 `dirty_fd_context_if_present`；后者调用 `hartSupports(Ext_F/Ext_Zfinx)`，其完整函数体含多处自调用。候选 `region_merge.rs:408` 起的callee检查会扫描整个函数体，并在active集合检测到递归时返回false，不依据本次具体实参只扫描可达分支。因此，即使本次Ext_F实际可直接返回true，这种静态门仍可能阻止在523处启用延迟查询；不能把“开启配置但仍523超时”解释成成功ITE合并也无效。静态链条与IR行号保存在候选 `evidence/fflags-static-call-chain.json`。本次没有增加逐入口资格缓存追踪，不能用此静态链条断言每次动态超时的唯一拒绝原因。

后续可研究按具体参数选择可达指令、保留运行时总函数安全检查与共享预算的准入，减少对未执行递归分支的过度拒绝。不能直接删除递归/部分原语/Poison门，也不能将Pure当总函数；这需要独立TDD和新冻结版本。本次按续接要求只收当前v2，不再改源码重开性能版本。
