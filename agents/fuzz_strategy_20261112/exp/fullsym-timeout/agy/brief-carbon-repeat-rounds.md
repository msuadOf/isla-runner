# 简报：相似重复工作（循环多轮、同构子计算）怎么消解——点子与算法（Carbon，创意性）

你的角色是**出点子、给算法**，可以颠覆我们的做法。注意一条硬约束：**Isla 是通用的符号执行器**，不能把 RISC-V、TLB、页表、PMP 之类的具体模型职责揽到 Isla 里（TLB 是 Sail 模型的职责，Isla 不该替模型决定“单指令内旁路 tlb”；也不改 Sail-RISC-V 模型语义；也不做“非对齐至多双页”这类模型层改写）。所有方案必须是**对任意 Sail 模型都成立的通用机制**，并且语义与原来一致。

## 问题
LOAD/STORE 全符号 DAG 里，`vmem_read_addr` 的循环（`split_misaligned` 切成 n 次访问，LD/SD 最多 8 轮）每一轮都把整套地址翻译（`translateDataAddr` → `lookup_TLB`、`pt_walk`、`add_to_TLB`、PMP 检查、`mem_read`）重新推演一遍，第 2..8 轮每轮比第 1 轮更重，定义链随轮次膨胀（第二轮开始时已有 10.8–12.8 万节点）。很多轮之间的工作是**相似甚至同构**的（同一页内的下一段访问，只有地址偏移不同）。LH/LHU、LW/LWU 也是重复算同一个读（这个由另一个任务处理）。证据：`../iter/result-late-roots-diagnosis.md`、`../iter/result-long-1125.md`（五个 `vmem_read_addr@149` 长根 7200 秒仍在途，栈上是 `Solver::combined_values → Rewrites::narrow → Z3_simplify`）、`carbon-ideas-2.md`（你上一份分析，其中 Insight 1、2、6 与点子 2/3/7/12）。

## 要你想的
1. **通用的“循环轮间相似工作”消解机制**：例如循环不变量外提（对符号执行：把与循环轮次无关的子计算只做一次）、函数摘要／记忆化（相同输入的纯函数调用，摘要只算一次、结果按结构等价键复用；跨轮、跨根）、循环展开的增量化（第 k 轮只在第 k−1 轮的基础上做差量）、轮间“同构检测”（两轮的执行轨迹只差常量偏移时，用参数化的一份模板实例化）、把轮间状态做成共享结构……请给出具体算法，说明在 Isla 的执行器里怎么表示（涉及的数据结构、源码位置：`isla-lib/src/executor/`、`smt/`、`primop*`、`region_*`），正确性不变量，最小例子，预期收益。
2. **符号下标向量更新的通用表示**：现在 `vector_update` 遇到符号下标时（`isla-lib/src/primop.rs` 约 3106–3121 行）一次造出 N 个 `DefineConst` 比较条件，再用 `build_vector_ite` 把值广播进全部 N 个槽；后续符号下标 `vector_access`（约 2703–2714 行）又叠一层 N 路嵌套 `ite`（上一份分析里看到 `tlb[64]` 就是这样被放大的）。请给一个**对任意向量、任意模型通用**的更好表示：例如写日志（write log）式的惰性向量（读时才展开、按需只展开相关项）、或把符号下标向量映射到 SMT 数组理论（`Array(BV(index), elem)`，SeqMemory 里已有 `Array(BV64, BV8)` 的先例，注意元素是结构体时的表示）、或带版本的持久化结构。注意事项：语义必须与逐槽 ite 完全一致；对具体下标要零开销；对 Z3 求解器友好。**不要**提 TLB 专用的旁路。
3. **回应一个质疑：** 用户认为“单指令内旁路 tlb 由 Isla 揽走模型职责不合适”。如果你仍觉得有价值，必须**在现有代码里找到先例**（例如某个 primop、`SeqMemory`、`Region` 里已经由 Isla 替模型做类似决定的实现）并给出文件:行号；找不到就明确写“没有先例”，并放弃这个方向。
4. 你可以读代码并跑短实验（30–120 秒，`-T 64`，本机很空；新工作树 `.worktree/isla-carbon-rounds-20261125`：`git -C isla worktree add ../.worktree/isla-carbon-rounds-20261125 -b perf/carbon-rounds-20261125 isarch`；命令参考 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`，冻结 RV64D IR 与 `scenario-B-retry.toml`；为短，可钉 Sv39、缩小 PMP，缩小项写明）。例如：量化第 k 轮与第 1 轮的执行轨迹有多少是同构的、符号下标 `vector_update` 产生了多少 `DefineConst`、轮间有多少子计算输入相同。不改产品源码做最终实现；不 git 提交；输出放 /data1。

## 交付：`carbon-repeat-rounds-1.md`（中文，先结论后细节）
insight、点子清单（每条：算法、数据结构、源码位置、最小例子、预期收益依据、风险与不变量；按价值排序）、实验数据、对第 3 点的明确回答、不值得做的方向。
