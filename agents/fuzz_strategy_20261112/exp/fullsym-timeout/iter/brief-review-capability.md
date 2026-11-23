# 简报：审查符号执行部分的 path merge 通用能力（只读审查，写报告）

## 你的角色与范围
审查 `isla/` 主工作树（分支 `isarch`，当前已含 `prefix_compact`、`root_cert_split`、`arms_as_tasks`、`partial_commit_solver_unknown` 等缺省关开关）里**符号执行与 path merge 部分**的代码，判断它是否具备一个"通用、强"的 path merge 应有的能力，并给出逐项清单。不改源码、不跑 cargo/isarch/scheduler；只新建报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-review-capability.md`（若沙箱拒绝建文件，把完整报告放在最终消息里）。热点文件：`isla-lib/src/executor/region_merge.rs`、`region_engine.rs`、`merge_history.rs`、`merge_record.rs`、`frame.rs`、`loop*.rs`、`isla-lib/src/smt.rs`、`smt/deferred_assertions.rs`、`smt/transaction.rs`、`smt/query.rs`、`executor/symbolic_length.rs`、`executor/stats/merge_diagnostics.rs`、`config/path_merge.rs`。先读 `agents/findings.md`、`specs/GOAL.md` 相关段落与 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-roots.md`、`result-pmp-loop.md`、`result-partial-commit.md`（拒绝原因表）、`result-arms-as-tasks.md` 取背景；结论必须对照当前源码核实，不要只信历史报告。

## 项目目标背景
对 Sail-RISC-V 模型（IR）做全符号前态的符号执行，每个 clause（如 LOAD、STORE，共 347 个）要在 2 小时内产出**完整 DAG**（所有路径汇总成一个带守卫的状态图），不得有 error/panic/未完成路径。关键手段是 path merge（区域合并）：把分叉后又汇合的多条路径在汇合点合成一条带 ITE 的状态，避免路径爆炸。团队原则：**不用限制（步数/嵌套/片段/域大小）来压制探索，要靠提升 path merge 能力解决**；Isla 要对任意 Sail 模型通用，不能把 RISC-V 特定函数名硬编码进合并逻辑（模型特定行为只能配置化）。

## 一个强通用 path merge 应具备的能力（请逐项检查并给"满足/部分/缺失"）
A. **汇合识别**：能从 IR 控制流自动找出区域入口与汇合点（含多出口、提前返回、break/continue、异常/错误出口、函数调用跨越区域边界），不依赖人工标注。
B. **嵌套**：区域内含区域、区域内调用含区域的任意深度组合；内层的失败/拒绝不应使外层失败（外层仍可合并，内层可退化为普通分叉并在外层出口汇合）。检查失败是否会"向上冒泡"、冒泡是否必要。
C. **循环**：有界/符号有界循环（foreach、while 带符号退出条件）能被"迭代收敛"处理，每轮合并而非展开成路径乘积；循环体内含嵌套区域、含读写、含 early exit 时仍成立；已完成迭代的历史（记录、事务层、前沿）应有界释放。
D. **状态合并的完备性**：寄存器（含向量/结构体）、内存读写与读事件顺序、局部变量、栈帧、尚未求值的延迟值、已分配符号、断言/义务、错误叶（已发现的 fail/abort 路径）都能被合并或有明确的保守回退；合并前后语义等价（返回关系与不合并一致），ITE 构造稳定、无二义。
E. **求解器依赖的分层**：无 Z3 也能合并（纯结构化：常量折叠、有限域推导、守卫互斥/覆盖判定）；有 Z3 时只作为增强而非前提；强制查询（需要立刻出答案）与可延后查询（出口义务）区分清楚；延后义务在最外层出口统一认证，Unknown 时应能分治/局部化，不应整根作废。检查 Unknown/超时的处理是否 panic 缺省、是否会被"静默吞掉"。
F. **失败局部化与回滚粒度**：合并尝试失败时回滚的最小单位是什么（整个根事务、内层区域、单个臂）？是否因内层失败而重做大量已完成工作（重复回滚、重试）？有无"部分提交"能力（已成功合并的组保留，其余 Separate）。
G. **可扩展性与资源**：每个在途区域的内存开销（Solver/Z3 context、事务层、记录、事件缓冲）；是否存在随深度/轮数无界增长的结构；并行利用（多线程时区域臂能否并行、有无空闲线程）；逐路径超时与取消在区域内是否生效。
H. **通用性**：合并逻辑是否对任意 Sail 模型成立；有无硬编码的模型/架构特定假设（寄存器名、函数名、位宽、PMP/MMU 特例）；配置项是否在正确层级。
I. **诊断与可验证性**：能否解释"为什么这个区域没合并/被拒"（原因分类、首个未判定查询位置、根墙钟）；合并语义是否有等价性测试（返回关系对照、T1/T2/T4 确定性）。

## 交付格式
1. 开头先给总评（3–5 句）：当前能力相对上面清单达到什么程度，最大的 3 个缺口。
2. 逐项清单表：A–I 每项下列出子项，列「状态（满足/部分/缺失）｜依据（文件:行号）｜影响（对 pmpCheck、pt_walk、translateAddrWithPBMT 等长根的影响）｜建议改法（最小可行，指到函数）｜工作量与风险」。
3. 一份「设计层面的结构性问题」清单（区别于局部 bug）：哪些是当前架构决定的天花板，哪些是实现细节可修。
4. 你不确定、需要实验验证的点单列（写出最小实验）。
规则：中文；先结论后例子；每条结论带文件:行号；不算哈希；不产生二级子代理；30 分钟无进展停下写明卡点。
