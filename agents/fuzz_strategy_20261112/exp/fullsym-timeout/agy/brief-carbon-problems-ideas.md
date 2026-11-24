# 简报：现在还剩哪些问题、我的想法，请对照源码核实、必要时跑短实验，给出判断与方案

## 现状（2026-11-25）
- 已合入 isarch（`f0a1a6e8`）：增量重写（稀疏重建、子式缓存、精确布尔化简缓存、缓存与守卫解耦；LOAD 同窗 CPU −44%、原生 `Z3_substitute` −97%、`Z3_simplify` 仅 −32%）、SymBits 原生化、P-G（缺省关，入口已优化到 0.3 ms，但 LOAD 上无加速，B 认领仅约 100 次）、有限域直接求值等。
- 在做：增量重写的开关改原生并追查剩余 `Z3_simplify` 调用点（最多的是 `const_binding.rs:25` 首次取值化简）；V（读长符号标量域跨内层合并保留）。
- 放宽超时的 2 小时 LOAD（旧版本，不含增量重写）：五个 `vmem_read_addr@149` 长根 7200 秒仍在途，都在第二轮访存里推进（页表遍历 `pt_walk@43`、`add_to_TLB@7`、权限和 PMP），栈采样全是 libz3 化简／代入；见 `../iter/result-late-roots-diagnosis.md`、`../iter/result-load-2h-relaxed.md`。STORE 在改进后从未重跑 2 小时。

## 我想到的问题与想法（逐条判断：成立吗？代码里怎么体现？值不值得做？怎么做？）
1. **五个长根做的是重复的事。** 长根是 LH、LHU、LW、LWU、LD 五条指令各一个，每个都重新做同一套地址翻译（`translateDataAddr@6` → `pt_walk`、`add_to_TLB`）、PMP 检查、权限检查，输入（虚拟地址、访问类型、特权级、`satp` 等）相同，只是访问宽度不同。能否把“纯函数调用的合并结果”做成跨根共享的摘要（函数名加输入的结构等价键，结果是一个 DAG 或 `ite` 值），让后四个根直接复用？需要核对：这些函数是否确实纯（无写 TLB 之类副作用，或副作用可摘要）、各根进入时的状态是否同构、DAG 缓存的现有机制（`path_cache`、`dagcache`、`isarch` 的 sample／DAG 缓存）能否承载、Z3 AST 不能跨 Context 复用时怎么办（序列化为 Isla `Exp`／定义链再重建）。
2. **第二轮重复整段地址翻译。** `vmem_read_addr@149` 的外层回边后再调 `@137` 做地址翻译，进入时定义表达式已有 10.8–12.8 万节点。第二轮翻译的虚拟地址是 `vaddr + 已读字节数`，多数情况与第一轮同页。能否对“同页的下一段访问”复用第一轮的翻译结果（TLB 命中的符号等价），从而第二轮不再遍历页表？看 Sail 的 `vmem_utils.sail`／`vmem_tlb.sail`／`vmem.sail`，以及 Isla 对 TLB 的建模（符号 TLB 还是每次走页表）。
3. **定义链和 DAG 随推进膨胀。** 相邻两次调用的输入平均约 1.8 万节点，但新增只有 0.4–2.5%。增量重写按子图缓存只是第一步。更根本的做法是：只对与当前查询相关的锥（cone of influence）操作（阶段 3 的 `coi_query_slicing` 已有但缺省关，RSS +36%），或把定义做成共享的持久结构。请评估：在增量重写之后重新打开 `coi_query_slicing`／`incremental_choice_dag` 是否变得划算；定义表 `Rewrites`／`PrefixIndex` 里还有哪些全量扫描。
4. **后段只用了 5/48 个核，大量空闲。** 长根内部是串行推演，P-G 臂并行无收益。有没有别的并行粒度：同一根内部彼此独立的子问题（例如不同页表级别的分支合并、PMP 各条目检查、各候选长度的 `excludes_branch_candidate` 查询并行）？每个候选的查询之间是否独立、能否把 `combined_values` 的 100 组合分到多个线程（每线程私有 Z3 Context，入口代价现在 0.3 ms）？核对现有查询的线程安全前提。
5. **剩余 `Z3_simplify`。** 增量重写后 `Z3_simplify` 同窗仍有 146 万次，主要站点的剩余次数与可行的减少办法（W 任务在量化，你可以同时从源码角度判断 `const_binding.rs:25`、`finite_domain.rs:637` 的结果能否更早已知、避免调用）。
6. **其他你在读代码时发现的更大头的问题**，同样列出。

## 做法
- 只读源码为主；需要时可在新工作树 `.worktree/isla-carbon-problems-20261125`（`git -C isla worktree add ../.worktree/isla-carbon-problems-20261125 -b perf/carbon-problems-20261125 isarch`）里加临时计数／计时、用现成冻结 RV64D IR 与 `scenario-B-retry.toml`（命令见 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`）做短实验：先 30–120 秒，`-T 32`，外限比程序限时多 20 秒；本机有其他任务，别占满核。长根要 ≥400 秒才进入，若想看长根阶段可以用 `result-load-2h-relaxed.md` 附的 `raw.log`／`roots.jsonl`（`.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/`）离线分析，不必重跑。
- 不改产品源码做最终实现；不 git 提交；输出放 /data1。
- 结果写到 `carbon-problems-ideas-1.md`（中文，先结论后细节）：每条想法给出 判断（成立／不成立／部分成立）、依据（文件:行号或实验数据）、预期收益（量化估计及其来源）、风险与正确性不变量、实现范围、推荐顺序；最后给一份“按预期收益／代价排序的下一步清单”，标明哪些与在途任务重叠。
