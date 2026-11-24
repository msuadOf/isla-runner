# Path Merge 设计的创意性审视：内层／外层判定与出口汇合组合（carbon-pathmerge-design-1）

## 核心结论（先说人话）

当前 `isarch` 的路径合并之所以同时面临**“内层失败还会牵连外层”“去掉预算怕指数爆炸”“局部精确分组仍保不住整条指令最小叶数”**三大痛点，根源在于现有设计把三个本来非常干净的代数／图结构当成了孤立的启发式过程来打补丁：

1. **汇合分组被当成了“依赖顺序的 $O(n!)$ 有序左折叠搜索”，其实它本质上是“兼容性商集（Twin Quotient）上的偏序半格并 + 冲突图着色”**：现有 `JoinPlan` 因严格整数与符号位向量的非结合二元合并规则，被迫枚举全部有序前缀（`feasible_blocks`）。本轮实测仅 **$n = 10$ 个常见到达项**（`8` 个正常 `Ok(bv)` + `2` 个不同 `Err` 字符串），现有规划器就触发 **3,616,835 次 `prepare_state`、单次汇合耗时 `6.26 秒`**（$n=13$ 直接卡死）；而先做 $O(n)$ **孪生商核收缩**再规划，$n=10$ 仅需 **19 次调用、`1.38 ms`（快 4,552 倍）**，$n=64$ 也只需 **73 次调用、`9.58 ms`**，且组数 100% 严格最少。
2. **去掉所有预算限制之所以会炸，不是因为“不该去预算”，而是因为区域内工作栈缺少“按拓扑序（RPO）波前同步”，且静态后支配点被“提前返回边”拖到了函数末尾**：
   - 在外层同一臂内，一旦出现 $k$ 个顺序局部拆片，哪怕冲突变量在下一条指令就被覆盖变死、最终叶数是 `1`，现有 `recursive`／`flat` 队列也会把后续代码翻倍跑成 **$2^k$ 个片段**（实测 $k=6$ 时外层出口涌入 `65` 个片段，步数膨胀 `53 倍`）。改成 **RPO 波前优先队列 + 同 PC 即时商合并**后，$O(2^k)$ 当场坍缩回 $O(k)$，无需任何 `max_fragments`／`step_budget`／`max_merge_depth` 也不会炸。
   - 对真实 `rv64d.ir` 全量 25,517 个 `Jump` 的静态普查发现：**9,799 个以函数末尾为汇合点的区域中，有 4,140 个（占 42.2%！）两臂早已在函数内部汇合**，仅仅因为某条子分支提前 `return Err(...)` 就把后支配点拖到函数末尾——例如热路径 **`pt_walk@269` 把 153 条页表权限检查与 PPN 拼接指令在两臂里完整重跑了两遍**，`read_ram`／`write_ram` 把底层访存尾块按 `match` 分支数重复执行。
3. **内外层隔离不需要 10 个 `partial_commit_*` 开关和逐指令克隆帧，只需把现有的 `ArmErrorLeaf` 推广成统一的“侧出口弹射（`SideExitSink`）”**：现有 `VerifiedPrefix` 遇到内层 `Exit`、外部效应等 `Ordinary` 拒绝时设 `cut = true`，实测会**直接腰斩外层汇合与兄弟臂合并**（夹具 `I9` 本该合为 `1` 条正常叶，现行切点留下 `2` 条）；而根层 `DeferredAssertions` 把所有子层义务绑成一个析取式，一处内层 `SymbolicAssertion`／`Unproven` 就回滚整棵根合并树。只要把无法留在合并域的子分支按 `(快照, 完整守卫 G_sub)` 弹射进 `SideExitSink`，主求解器断言 `¬G_sub`，其余所有内层／外层分支就能 **100% 不受干扰地继续合并**。
4. **整条指令的“最小叶数”在现有架构下有两道天花板，都可以用干净的机制打破**：① 顶层顺序区域每到后支配点就通过 `publish_join_groups` 把多组固化成独立 `Task`，彼此永不再见（Sail 实测 `I7` 留下 `2` 叶而非 `1` 叶，`I8` 留下 `4` 叶而非 `2` 叶）；② 汇合点遇到暂不兼容的值过早拆帧，无法“预知”该值稍后变死。通过 **“全指令虚拟根区域 + 复用 `SymRemap` 的跨 `Task` 终态商合并”** 加上 **“先合并后拆分的惰性超位置值 `Val::Superposed`”**，可以在**语法／表示层可判定范围内严格证明达到全局最小叶数下界 $\chi$**，并在运行时直接给出 `下界 == 实际叶数` 的最优性证书。

---

## 1. 核心 Insight：合并的本质与被忽略的结构

> 每条均标明来源：**【来自代码】**、**【来自实验数据】**、**【推断】**。

### Insight 1：出口汇合不是“有序左折叠搜索（$O(n!)$）”，而是“表示半格上的集合并 + 2-Helly 冲突图着色”

- **【来自代码】** 阅读 [`join_groups.rs`](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L233-L387) 与 [`primop_util.rs`](../../../../../isla/isla-lib/src/primop_util.rs#L929-L1064)：当前规划器认为“同一个集合的不同折叠顺序会导致后续可合并性不同”（如严格模式下结构体字段依次为 `I64(3)`、`I64(7)`、`Symbolic(x)` 时，`(3, 7)` 失败而 `((x, 3), 7)` 成功），因此 `feasible_blocks` 被迫对所有未用成员做**全排列回溯搜索**（最坏 $O(n!)$ 次 `prepare_state`），再用 `minimum_cover` 做精确集合覆盖（$O(3^n)$），且 `blocks` 只存集合不剪枝重复排列扩展。
- **【推断】** 从代数结构看，“顺序敏感”完全是二元函数 `merge_val_mode` 的人为缺陷，而非语义本质。Isla 的值表示构成一个清晰的**偏序并半格（Join-Semilattice）**：
  $$\bot \prec \text{ConcreteLiteral} \prec \text{SmtTerm}(\text{BV}/\text{Bool}/\text{Enum}) \prec \text{GuardedTree} \prec \top_{\text{incompatible}}$$
  在 `3, 7, x` 中，`Symbolic(BV64)` 充当了把 `I64` 提升到 `BV64` 的“表示催化剂”。只要对候选子集 $B$ 先按槽位路径求**集合级最小上界表示类型** $\tau_p(B) = \bigsqcup_{i \in B} \text{rep}(v_{i,p})$，再统一提升并按固定规范序生成 `ite`，**子集 $B$ 能否合并就 100% 只取决于集合 $B$ 本身，与排列顺序彻底无关**——仅此一步就把 $O(n!)$ 降到了子集级 $O(2^n)$。
- **【来自代码 + 推断】** 再看“兼容性不传递”（如 [`region_join_plan_tests.rs`](../../../../../isla/isla-lib/src/executor/tests/region_join_plan_tests.rs#L345-L360) 的四元反例 `0-2, 2-3, 3-1` 冲突）：它的唯一来源是 `SymbolicCtor(tag, possibilities)` 的**偏函数映射并集**（不含某构造子 `P` 的到达项等价于 `P -> ⊥` 通配符，可与 `P("p")` 合，也可与 `P("q")` 合，但 `P("p")` 与 `P("q")` 冲突）以及未初始化槽 `Uninit`。偏函数映射的相容性满足 **2-Helly 性质**（只要不含严格 `I64` 催化剂，子集 $B$ 可合并 $\iff B$ 中任意两项两两兼容），因此最小分组等价于**冲突图 $\overline{G}$ 的最小着色数 $\chi(\overline{G})$**，其天然紧下界是最大冲突团 $\omega(\overline{G})$。
- **【来自实验数据】** 更致命且此前未被基准测试覆盖的盲区是**大量兼容“孪生项（Twins）”共存时的阶乘爆炸**（之前 `region_join_plan_partition_timings` 在 $i \ge 4$ 时填充的是互不兼容的 `I64(i)`，第 2 层就剪枝退出，掩盖了最常见的“多路正常 `Ok(bv)` + 两路冲突 `Err`”场景）。本轮 **实验 1** 在 $(n-2)$ 个 `Ok(bv_i)` + `Err("err_a")` + `Err("err_b")` 上实测现有 `JoinPlan::prepare` 与**孪生商核收缩原型（Twin-Quotient）**：
  - 现有 `JoinPlan::prepare`：$n=6$ 调 `1,107` 次（`6.67 ms`）$\to$ $n=8$ 调 `48,927` 次（`149.7 ms`）$\to$ $n=9$ 调 `397,302` 次（`872.3 ms`）$\to$ **$n=10$ 高达 `3,616,835` 次 `prepare_state`、单次出口规划耗时 `6.26 秒`**！
  - 孪生商核收缩原型（先按值骨架签名做 $O(n)$ 哈希分桶折叠同构兼容项，再在商核 $k=3$ 上跑精确规划）：**$n=10$ 仅 `19` 次折叠、`1.38 ms`（提速 4,552 倍，调用数降为 1/190,360）；$n=64$ 仅 `73` 次折叠、`9.58 ms`**，全部得到严格最小组数 `2`。

---

### Insight 2：`AccessLog` 把“事件偏序（Poset）”过早压扁成“任意线性序列（`Vec`）”，制造了伪冲突并破坏了顺序无关性

- **【来自代码】** 阅读 [`region_engine.rs`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L1101-L1120) 与 [`region_engine.rs`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L1158-L1186)：当 `ordered_events = true` 时，合并两臂寄存器写序或前态读序会建有向图跑 `petgraph::algo::toposort`，然后**把拓扑排序得到的某一个任意全序 `Vec` 写回 `access.writes.register_write_order` 和 `access.reads`**。下一次与第三臂汇合时，代码用 `order.windows(2)` 把这个 `Vec` 里的相邻元素全部当成**真实硬先后边**加进图里！
- **【来自实验数据】** **实验 3** 在真实 `isla-lib` 执行器上构造完全对称的两组程序实测证实：
  - 内层 `if z`：真分支读 `R1`，假分支读 `R2`（两臂各自只读一个寄存器，真实偏序约束边集为 $\emptyset$！），内层合并后 `toposort` 任选了一个全序 `[R2, R1]` 存进 `access.reads`。
  - 当外层 `else` 分支按 `R2 -> R1` 读取时，合并后叶数为 **`1`**；而当外层 `else` 分支按完全对称的 `R1 -> R2` 读取时，外层汇合因伪环 `R2 -> R1 -> R2` 报 **`RegisterSequence` 拒绝，留下 `2` 条叶（比真实最小叶数 `1` 多出 100%）**！
  - 3 臂寄存器写偏序同样复现（`Arm 0: W1->W3`，`Arm 1: W2`，第 3 臂写 `W3->W2` 得 **`1` 叶**，写对称的 `W2->W1` 却伪拒绝得 **`2` 叶**，尽管 `[W2, W1, W3]` 同时满足三臂偏序）。
- **【推断】** 偏序集（DAG）并集的判环（$\text{acyclic}(E_1 \cup E_2 \cup \dots \cup E_m)$）本来满足交换律和结合律；正是“每折一步就线性化成全序”注入了虚假边，既丢掉了可合并路径，又使多元分组退化成超图问题。

---

### Insight 3：整条指令“最小叶数”的真正下界是终态可表示超图的色数 $\chi(\mathcal{L}, \mathcal{F}_{\text{end}})$——单区域精确划分逃不出“时间近视”与“根边界近视”

- **【推断】** 设指令在普通不合并执行下的可达初等路径集为 $\mathcal{L} = \{\ell_1, \dots, \ell_M\}$（守卫 $g_i$ 两两互斥）。子集 $B \subseteq \mathcal{L}$ 能表示为单条合并叶（`ResidentPath` / Test），当且仅当：
  1. 终态种类一致（同为正常返回、同一模型异常或同一位置的执行错误叶）；
  2. 终态活跃输出（`RETURN`、架构寄存器后态、最终 RAM 数组版本）在当前配置的值域中存在合法合并表示；
  3. 可观察访存与寄存器事件迹可通过带守卫投影表示为单条无环迹。
  满足上述条件的子集族记为 $\mathcal{F}_{\text{end}}$，则**整条指令的理论最小叶数下界是最小划分块数 $\chi(\mathcal{L}, \mathcal{F}_{\text{end}})$**（在默认 `ordered_events = false`、`merge_concrete_values = true` 下，$\mathcal{F}_{\text{end}}$ 在正常终态上退化为纯等价关系，理论最小正常叶数经常就是 **`1`**！）。
- **【来自代码 + 来自实验数据】** 为什么即便每个局部 `JoinPlan` 都做到了局部精确最小，整条指令的叶数依然不是 $\chi(\mathcal{L}, \mathcal{F}_{\text{end}})$？代码与 **实验 3／实验 4（Sail `I7`、`I8`）** 揭示了两道结构性鸿沟：
  1. **时间近视（死冲突过早拆帧）**：在中间汇合点 $J_1$ 处局部变量 `label` 分别为严格字符串 `"p"` 和 `"q"`，但下一行就被 `label = "done"` 覆盖（Sail `I7`）。在 `J_1` 处看它们不兼容，走到出口看它们 100% 等价。
  2. **根边界近视（已发布 `Task` 永不重聚）**：顶层区域的 `delivery::publish_join_groups`（[`delivery.rs`](../../../../../isla/isla-lib/src/executor/region_merge/delivery.rs#L74-L126)）一旦看到多组，立刻把它们拆成独立 `Task` 投进全局调度器。在 Sail `I7` 中，这导致 `label = "done"` 之后两条 `Task` 再也无法合回 `1` 条（实测 `off=2, recursive=2, flat=2`）；在 Sail `I8` 中，两个顺序顶层 `if` 各自产生 `{"p", "q"}` 且旧变量死掉，最终只剩 2 类状态却留下 **`4` 条路径**（**实验 4A** 证明：同一段 IR 只要套进一个“整函数虚拟根区域”，路径数当场从 **`4` 降到理论下界 `2`**）。
- **【推断】** 简报问到的**“预知未来分支（先合并后拆分？）”**，其最优解恰恰**不是去写一个向前偷看 CFG 的复杂预言机**，而是对偶过来的**惰性 $\phi$ 表示（Lazy Superposition）**：在任何控制流汇合点都**先无条件合成为 1 个帧**（对原生 SMT 不能直接 `ite` 的不同具体字符串／机器整数／异构构造子，统一挂入内部惰性超位置表 `Val::Superposed`）；如果未来没人读它（被覆盖或出作用域），它自动零成本消失（天然等价于拥有完美未来死活预言机！）；如果未来某条原语必须消费具体值，只在**那一条指令**按 `concrete_consumer` 拆开执行并在 `pc + 1` 立即重汇合！

---

### Insight 4：取消所有预算限制而不爆炸的充要条件——用“拓扑序（RPO）波前同步”消灭区域内的 $2^k$ 顺序级联

- **【来自代码】** 阅读 [`region_merge.rs`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1266-L1342) 的 `advance_region_arm`：当外层某臂内部发生一次局部拆片（返回 2 个 `region_arrivals` 片段）后，`pending`（无论 `Stack` 还是 `Queue`）都是弹出一个 `fragment` 就调 `advance_arm` **一路跑到外层区域出口 `outer.join`**！两个片段在外层出口之前的任何中间公共 PC 上**完全不碰面、不重合并**。
- **【来自实验数据】** **实验 2** 构造了外层左臂含 $k = 1..6$ 个顺序内层 `if`（每次 `"p"/"q"` 冲突紧接着下一行就被覆盖为 `"done"`，后面跟 10 条普通指令），虽然外层最终叶数恒为 **`1`**，但现行引擎（`recursive` 与 `flat` 完全相同）在外层出口的到达项数与执行步数呈严格 **$2^k$ 指数爆炸**：
  - $k=1$: 外层到达 `3` 项，执行 `37` 步；
  - $k=3$: 外层到达 `9` 项，执行 `223` 步；
  - $k=5$: 外层到达 `33` 项，执行 `967` 步；
  - $k=6$: 外层到达 **`65` 项（$2^6 + 1$）**，执行 **`1,959` 步**！
- **【推断】** 过去之所以不敢彻底删掉 `max_fragments`、`step_budget`、`max_merge_depth`，正是因为缺少中间汇合时，$k = 15$ 次局部拆片就会在同一臂内克隆出 $32,768$ 个 `LocalFrame` 并把 $n = 32,768$ 喂给 `JoinPlan`！只要把 `ReadyFragments` 换成按**调用栈深度逆序 + 函数内逆后序（RPO）编号**排列的小根堆（波前队列），每当堆顶有 $\ge 2$ 个片段停在同一个 `(backtrace, pc)` 时立刻做一次轻量孪生商合并，上述 $k=6$（乃至 $k=100$）在每个 `s = "done"` 后的下一条指令就会 `2 -> 1` 收敛，全程活跃片段数 $\le 2$、复杂度从 $O(2^k)$ 降为严格线性 $O(k)$，**预算限制可以彻底清零而绝不爆炸**。

---

### Insight 5：内外层彻底不传播的统一模型——用“侧出口弹射（`SideExitSink`）”取代三套割裂补丁与根层绑死认证

- **【来自代码】** 现行代码用三套互不统属的机制做局部化：① 建子事务前的 `separate_nested_branch`（受 `unrestricted_adaptive` 限制：只要开了任何探索采样限额就整体失效）；② 子事务回滚后的 5 类查询重跑（重做整个失败子区域）；③ 逐指令克隆帧与开事务的 `prefix_commit::Instruction`（[`prefix_commit.rs`](../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L56-L155)）。更关键的是仍存在**两条严重的跨层污染通道**：
  1. **`VerifiedPrefix` 的 `cut = true` 向上传染**：当内层子分支在完成一次子合并后遇到 `Exit`、`Arbitrary`、`StateEffect`、`ImpureMemoryRead`、`NoJoin` 等 `PrefixRecovery::Ordinary` 原因时，[`prefix_commit.rs:139-146`](../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs#L139-L146) 把拒绝写进父区域的 `verified_prefix.rejection`，[`region_merge.rs:1260, 1470, 1533`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1470-L1535) 随即停止推进兄弟片段、跳过外层另一臂内部的合并，并直接放弃外层汇合！
  2. **根层 `DeferredAssertions` 大锅饭回滚**：[`region_merge.rs:816, 877-892`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L877-L892) 只在最外层（`depth == 1`）批量检查 `bad_1 ∨ ... ∨ bad_m`；只要深层某一个小分支的断言反例可达（`SymbolicAssertion`）或单条义务 `Unproven`，第 969 行就把**整棵最外层事务连同里面已完成的成百上千次子合并一锅端回滚**！
- **【来自实验数据】** **Sail 场景 `I9` 与 实验 4B**（10 个 `partial_commit_*` 开关全开！）实测验证：外层 `if a` 左臂先合并 `b`、再在 `c=0` 调 `exit()`，右臂合并 `d`；不合并时为 `4` 条正常叶 + `2` 条退出叶，现行 `VerifiedPrefix` 留下了 **`2` 条正常叶**（左臂正常分支 `(a=0,c=1)` 与右臂 `(a=1)` 未能在外层出口汇合！），而理想局部化只需 **`1` 条正常叶 + `1` 条退出叶**。
- **【来自代码 + 推断】** 其实仓库里已经有现成的完美范式——[`region_engine.rs:78-106`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L78-L106) 的 **`ArmErrorLeaf`**：当子分支 $G_{\text{sub}}$ 触发原语错误时，用 `arm_error_snapshot` 冻结独立快照投进缓冲池，然后调 `solver.commit_dead_transaction()` 向正常域写入 `¬G_sub`，该臂对父层视同 `Dead`，其余所有正常分支照常执行并合并！**把这个机制直接推广为通用 `SideExitSink`（侧出口弹射）**，就能用**同一套 30 行逻辑**把 `Exit`、越界提前返回（`StackEscaped`）、不可推演外部效应（`StateEffect`／`ImpureMemoryRead`）、内层 `SymbolicAssertion` 反例分支、乃至单分支 `Z3Timeout` 全部关在 $G_{\text{sub}}$ 自己的一亩三分地里，永远不回滚外层一分一毫！

---

### Insight 6：静态 CFG 后支配点（IPDOM）在“带提前返回分支”面前系统性失灵——`rv64d.ir` 中 42.2% 的函数出口区域被迫重复执行共享尾块

- **【来自代码 + 来自实验数据】** [`ir/regions.rs:709`](../../../../../isla/isla-lib/src/ir/regions.rs#L709) 直接用包含正常返回与错误提前返回的完整函数出口节点求 `immediate_postdominator`。本轮 **实验 5** 对真实 `rv64d.ir`（2,048 个函数、25,517 条 `Jump`）做全量静态分析发现：
  - 9,799 个 `join == FunctionExit` 的非循环区域中，竟有 **4,140 个（42.2%）两臂早已在函数内部非平凡公共指令处汇合（共享 $\ge 5$ 条非终结指令）**，只因某一侧内部有 `return Err(...)` 或异常跳转直达函数末尾，才把 `ipdom` 硬生生拖到了 `FunctionExit`！
  - 直接抓到两个重量级真实热点（核对 `rv64d.ir` 原文确认）：
    1. **`pt_walk@269`**（`rv64d.ir:56878`，超级页对齐检查 `if level > 0`）：`level == 0` 臂与 `level > 0` 对齐通过臂都在 **`pc = 380`** 汇合，但因 `level > 0` 对齐失败子分支执行 `return = Err(PTW_Misaligned); goto 577`（`rv64d.ir:56987`），导致 `269` 的汇合点被推迟到 `577`，**迫使两臂各自独立把 `pc 380..533` 共 `153` 条指令（`check_PTE_permission`、Svnapot 与超级页 PPN 位拼接、`PTW_Output` 构造）完完整整算了两遍**！
    2. **`read_ram@10, 13, 16, 24` 与 `write_ram@5, 8, 16`**（`rv64d.ir:324941`）：`match rk` 的 6 个正常分支全部 `goto 39` 执行核心访存，仅因其中两个 acquire 分支含异常检查 `goto 54`，所有前序 `Jump` 的后支配点全部下沉到 `54`，使 `pc 39..54` 的底层内存读写逻辑在每个分支臂里被重复推演！

---

### Insight 7：51 种 `SpeculativeRejectReason` 在“原因标签”上过细、在“恢复语义”上过粗；真实 `LOAD`／`STORE` 的路径膨胀来自顶层拆分而非多路汇合失败

- **【来自代码 + 推断】** [`speculation.rs`](../../../../../isla/isla-lib/src/executor/speculation.rs#L53-L227) 定义了 51 个拒绝变体、6 个统计大类和 10 个恢复开关，但按“失败发生的原因”分类掩盖了真正决定执行器行为的**只有 4 种正交代数动作**：
  1. **惰性值并（Lazy Phi）**：汇合处不同具体值／载荷／位宽不拒绝，直接构造带守卫表示；
  2. **单指令局部展开（1-Step Split & Rejoin）**：操作数需具体化或分支查询未判定时，在父波前原地拆成互补守卫推进，随后按波前重汇合；
  3. **侧出口弹射（Side-Exit Ejection）**：当前子分支离开当前区域控制流或必须退回普通模式执行（`Exit`、`StackEscaped`、`StateEffect`、断言反例叶、单臂超时），弹射该子分支并对主域加 `¬G_sub`；
  4. **波前／出口商集划分（Quotient & Coloring）**：存在真正不可合并的历史（如 `ordered_events` 真有向环）时，按最小色数保留多组。
  把 51 种原因映射到这 4 个无开关原生动作后，所有 10 个 `partial_commit_*` 开关均可退役。
- **【来自实验数据】** 本轮 45 秒 `-T 64` 真实 `LOAD` 与 `STORE` 动态遥测（[`probe-load-45s/summary.json`](../../../../../.worktree/isla-carbon-pm-20261125/artifacts/probe-load-45s/summary.json)、[`probe-store-45s/summary.json`](../../../../../.worktree/isla-carbon-pm-20261125/artifacts/probe-store-45s/summary.json)）显示：
  - `LOAD` 共执行 `35,115` 次 `finish_arrivals`（其中 1 到达项 `1,523` 次、2 到达项 `33,592` 次，$\ge 3$ 到达项 **`0` 次**，`groups_kept = 0`）；`STORE` 共执行 `22,316` 次 `finish_arrivals`（1 到达项 `967` 次、2 到达项 `21,349` 次，$\ge 3$ 到达项 **`0` 次**，`groups_kept = 0`）。
  - 与此同时，`LOAD` 由入口 `encoding_paths` 预拆成 `7` 个根任务，且在顶层又发生了 **`7` 次 `normal_jump_forks`**（`STORE` 为 `4` 个入口根 + **`3` 次 `normal_jump_forks`**）。这用实测数据证明：对真实 RISC-V 访存指令，**跨顶层任务合并、消除顶层普通分叉与提前返回尾块重复，对减叶和提速的实际贡献远大于多路出口搜索本身；而修复 $O(n!)$ 规划与 $2^k$ 波前级联，则是安全取消一切预算限制的底线保障**。

---

## 2. 点子清单（按综合价值从高到低排序，共 10 条）

---

### 点子 1：【汇合规划层】孪生商核收缩 + 集合级半格并 + 冲突图精确着色（将 `JoinPlan` 从 $O(n!)$ 降为近线性，兼顾无预算安全与严格最小组数）

- **想法**：重构 `join_groups.rs` 的 `Planner::partition` 为三阶段精确算法，彻底砍掉 `feasible_blocks` 的全排列回溯：
  1. **阶段 A（$O(n)$ 孪生商核预收缩 Twin-Quotient Contraction）**：为每个到达项计算轻量“兼容性骨架签名 $\Sigma(a)$”（将纯位向量／布尔／枚举符号统一抽象为其 SMT 类型与位宽，仅保留严格字符串字面量、严格 `I64` 值、构造子标签集、未初始化掩码及事件偏序签名）。签名完全相同的到达项直接在线性扫描中用规范左折叠合并为一个**商代表元（Super-Arrival）**。
  2. **阶段 B（集合级表示提升，消除排列依赖）**：若严格模式下商核中同时存在 `Val::I64(c)` 与同路径 `Val::Symbolic(BV64)`，递归检查复合值内任意深度的 `Symbolic(BV64)`（修复当前 `join_groups.rs:338` 只扫顶层槽、漏看构造子／向量内符号整数的缺陷），或直接在 $N$ 元合并接口按集合最小上界把 `I64` 提升为 `BV64`——使块可行性 100% 与成员顺序无关，任何子集至多只需按规范坐标折一次。
  3. **阶段 C（连通分量分解 + 最大团下界证书 + 冲突图 DSATUR 精确着色）**：在商核（规模 $k \ll n$，通常 $k \le 6$）上构建两两冲突图 $\overline{G}$。若贪心组数已等于 $\overline{G}$ 中找出的团大小（如 2 个不同严格字符串给出下界 2），**立即证明最优并零搜索返回**；否则对 $\overline{G}$ 的非平凡连通分量跑精确图着色／子集 DP（仅 $O(2^k)$–$O(3^k)$，绝无 $k!$）。
- **为什么更好**：直接拆除取消 `max_fragments` 后的头号定时炸弹——当循环展开或多路 `match` 产生数十个到达项时，不会因其中夹杂 2 个不兼容项而陷入 $O(n!)$ 死循环，同时 100% 保持可证明的最小组数。
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/region_engine/join_groups.rs`](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L118-L388)（替换 `feasible_blocks`、`strict_lower_bound` 与 `better_partition`）
  - [`isla/isla-lib/src/primop_util.rs`](../../../../../isla/isla-lib/src/primop_util.rs#L1067-L1150)（复用／扩展 `merge_val_nary` 做集合级类型提升）
- **最小例子**：
  ```text
  到达出口的 10 个片段：8 个为 Ok(bv_0)..Ok(bv_7)，第 9 个为 Err("a")，第 10 个为 Err("b")（严格模式）。
  现状：strict_lower_bound 因外层是 Ctor 而非裸 String 返回 1 < 2，触发 feasible_blocks 穷举排列，
        狂调 3,616,835 次 prepare_state，耗时 6.26 秒！
  改后：阶段 A 按骨架把 8 个 Ok(bv_i) O(n) 缩成 1 个代表元，商核仅剩 3 项 {Ok*, Err("a"), Err("b")}；
        阶段 C 发现 Err("a") 与 Err("b") 冲突给出团下界 2 == 贪心上界 2，共 19 次折叠、1.38 ms 完成！
  ```
- **预计效果**：
  - **叶数**：与穷举划分 100% 相等（达到单出口理论最小组数）。
  - **耗时**：实测 $n=10$ 提速 **4,552 倍**（`6,263 ms -> 1.38 ms`），$n=64$ 从不可计算降为 **`9.58 ms`**。
  - **可合并范围**：支持任意大到达项集合无上限精确分组。
- **风险与正确性不变量**：
  - **不变量**：两个到达项 $a, b$ 只有在 $\Sigma(a) = \Sigma(b)$ **且** `prepare_state(a, b)` 实际成功且合并结果的骨架仍等于 $\Sigma(a)$ 时才做商核预合并；这在数学上保证预合并是冲突超图的**同构孪生顶点收缩（Twin Contraction）**，严格保持最小划分数 $\chi$ 不变，且守卫析取与左守卫 `ite` 与逐项折叠完全等价。

---

### 点子 2：【区域调度层】逆后序（RPO）波前优先队列 + 同 PC 即时汇合（消除顺序拆片的 $2^k$ 指数级联，无预算限制也不爆炸）

- **想法**：改写 `advance_region_arm`（[`region_merge.rs:1266-1342`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1266-L1342)）与 `ReadyFragments`（[`organizer.rs`](../../../../../isla/isla-lib/src/executor/region_engine/organizer.rs#L7-L43)）：
  1. 当同一父臂内存在 $\ge 2$ 个活动片段时，不再用 LIFO/FIFO 把单个片段一路推到 `outer.join`，而是以 **`(call_depth_desc, rpo_order[pc], logical_branch_coord)`** 为键维护小根堆（优先推进调用栈更深、CFG 拓扑序更靠前的落后片段，使同层片段自然在最近公共后继对齐）。
  2. 当堆顶出现 $\ge 2$ 个停在相同 `(backtrace, function_name, pc)` 的片段时（例如内层拆片刚走过 `if` 汇合点或刚执行完覆盖冲突槽的指令），**当场调用点子 1 的商集 `JoinPlan` 把兼容片段提前合回 1 个**，再继续往下推进！
- **为什么更好**：把同一区域内 $k$ 个顺序局部拆片的复杂度从 **$O(2^k)$ 指数级联彻底压成 $O(k)$ 线性推进**，从根源上消除“删掉 `max_fragments` 和 `step_budget` 后片段呈指数爆炸”的风险，而且还能让后续区域少算 $2^k - 1$ 遍重复代码！
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/region_engine/organizer.rs`](../../../../../isla/isla-lib/src/executor/region_engine/organizer.rs#L7-L43)
  - [`isla/isla-lib/src/executor/region_merge.rs`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1265-L1342)
  - [`isla/isla-lib/src/ir/regions.rs`](../../../../../isla/isla-lib/src/ir/regions.rs#L483-L488)（在 `FunctionAnalysis` 缓存每个 `pc` 的 RPO 序号）
- **最小例子**：
  ```text
  外层区域左臂依次有 6 个小分支：每个分支写 s = "p" | "q"（严格模式局部拆成 2 片），下一行 s = "done" 覆盖，后跟 10 条计算。
  现状（实验 2 实测）：65 个片段涌到外层出口，区域步数 1,959 步（k=15 时将达 32,769 片）。
  改后：每次执行完 `s = "done"` 到达下一条 PC 时，波前堆顶 2 个片段同 PC 即时合回 1 片；
        全程最多 2 个片段，外层出口仅 2 个到达项，步数从 O(2^k) 降为线性 ~160 步！
  ```
- **预计效果**：
  - **叶数**：单区域内与外层出口一致或更少（提前消除跨子区域的死状态组合）。
  - **耗时与内存**：在存在局部拆片／操作数重试的函数上将重演开销从 **$2^k$ 降为 $O(k)$**，使取消 `max_fragments`、`step_budget`、`max_merge_depth` 完全安全。
- **风险与正确性不变量**：
  - **不变量**：只在多个片段处于同一动态调用帧（`Arc::ptr_eq` 调用栈相同）且同一 `pc` 时做中途合并；合并时的 `Region::local_variables` 使用 `slot_unused_at(pc, name)` 精确活跃性判据，绝不误删后续仍会读取的槽位；合并前按 `logical_branch_coord` 排序，确保无论调度策略如何，生成的 `ite` 树确定唯一。

---

### 点子 3：【内外层隔离层】通用侧出口弹射器 `SideExitSink`（淘汰 `VerifiedPrefix` 逐指令克隆与 `cut = true` 向上传染，实现全类别拒绝 100% 零外传）

- **想法**：把现有的错误叶缓冲器 `ArmErrorSink`（[`region_merge.rs:25`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L25)、[`region_engine.rs:78-106`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L78-L106)）升级为**通用侧出口弹射器 `SideExitSink`**，统一处理内层一切“不能继续留在当前区域汇合域”的情况：
  1. 当任意深度的子分支（完整守卫为 $G_{\text{sub}}$，逻辑臂为 `owner`）在指令 `pc` 遇到：
     - **显式／隐式退出**：`Instr::Exit`、未捕获 `Instr::Arbitrary`、动态越过父边界的提前返回 `StackEscaped`／`RegionEscaped`；
     - **必须在普通模式下执行的效应指令**：`StateEffect`（如自定义设备回调）、`ImpureMemoryRead`、`UnknownExtern`、`Interrupt`、`ZeroInstruction`、`AnnouncePc`；
     - **结构不可合并且无法在父区重汇合的分叉**：无出口环或动态 `SymbolicJump`；
     - **单分支求解限额／未判定**：该子分支触发 `Z3Timeout`、`Z3ResourceExhausted` 或 `PathTimeout`（需要退回普通单路径处置时）。
  2. **统一动作（三步曲，零回滚兄弟与祖先）**：
     - **撤销当前单条未完成副作用**（`preflight` 本来就在副作用发生前拦截，无需每条普通指令预先 `LocalFrame::clone()`！）；
     - **冻结侧出口快照**：复用 `arm_error_snapshot(owner)` 同款的 `visit_logical_arm` 迹投影，为该子分支生成带 `Assert(G_sub)` 和已发布寄存器写的独立 `SideExitTask`（区分 `TerminalExit` 与 `ResumeOrdinaryAtPc` 两类），压入当前区域事务的 `SideExitSink`；
     - **从正常合并域精准切除 $G_{\text{sub}}$**：调用 `solver.commit_dead_transaction()`（向当前事务断言 `¬G_sub`），向上返回 `Ok(Some(false))`（本子分支已由侧出口接管，不再参加本层及外层的正常 `finish_arrivals`）。
  3. **提交期汇总与同目标侧出口再合并**：外层正常分支丝毫不受影响地完成所有内层和外层合并！当根事务提交时，若 `SideExitSink` 中有多个弹射任务停在相同的 `(backtrace, function, pc)`（例如多个内层分支都提前 `return Err(...)` 回到同一个调用点），先对它们做一次 `JoinPlan` 分组，再验证可达性并一次性提交给全局调度器！
- **为什么更好**：
  - **真正做到“内层任何问题（含 `Limit`、`SemanticPolicy`、`StateEffect`、`Unsupported`）0% 影响外层合并”**；
  - 彻底省掉 `prefix_commit::Instruction::save` 在 `saw_live_merge` 后逐指令克隆 `LocalFrame` 和开关保存点的运行期开销与栈帧复杂度；
  - 一次性替代 10 个 `partial_commit_*` 开关，无需维护 51 种原因 × 普通／嵌套恢复矩阵。
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/region_engine.rs`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L71-L133)（扩展 `advance_arm` 的快照冻结分支）
  - [`isla/isla-lib/src/executor/region_merge.rs`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L25-L56)（`ArmErrorSink` 扩展为 `SideExitSink`，并在 `publish_arm_errors` 旁发布 `ResumeOrdinaryAtPc` 任务）
  - [`isla/isla-lib/src/executor/region_merge/prefix_commit.rs`](../../../../../isla/isla-lib/src/executor/region_merge/prefix_commit.rs)（可整体简化退役）
- **最小例子**：
  ```text
  场景 I9：if a==0 { b 合并; if c==0 then exit() else r=b } else { d 合并为 r=d }; out = r
  现状（实验 4B & Sail I9 实测）：c==0 的 exit() 触发 cut=true，外层 a 被迫放弃汇合，留下 2 条正常叶 + 1 条退出叶。
  改后：(a==0 ∧ c==0) 弹射进 SideExitSink，主域加入 ¬(a==0 ∧ c==0)；
        (a==0 ∧ c==1) 与右臂合并完 d 后的 (a==1) 在外层出口正常汇合，最终仅 1 条正常叶 + 1 条退出叶！
  ```
- **预计效果**：
  - **叶数**：在含提前退出／异常／局部设备访问的混合控制流上，正常路径叶数直接降到与纯代码相同的最小叶数（如 `I9` 正常叶 `2 -> 1`）。
  - **可合并范围**：全部 6 大类 `ReasonCategory` 实现 100% 局部隔离，子合并永不因兄弟分支问题而随根事务回滚。
- **风险与正确性不变量**：
  - **不变量 1（完备互斥划分）**：正常汇合域携带 $\Phi_0 \wedge \bigwedge_j \neg G_{\text{eject}, j}$，弹射任务各自携带 $\Phi_0 \wedge G_{\text{eject}, j}$，并集恒等于入口域 $\Phi_0$ 且两两互斥，不漏解、不重解。
  - **不变量 2（严格事件顺序）**：若 `ordered_events = true` 且弹射点前已有缓冲寄存器写，`SideExitTask` 在快照内按 `publish_register_writes` 先补发此前的写事件，再从 `pc` 普通执行后续效应指令，读写先后次序与不合并执行逐事件一致。

---

### 点子 4：【静态 CFG／区域层】多出口区域与“正常延续后支配点”（修复 `rv64d.ir` 中 4,140 处因提前返回导致的后支配点下沉）

- **想法**：改进 `FunctionRegions::compute_region`（[`ir/regions.rs:700-774`](../../../../../isla/isla-lib/src/ir/regions.rs#L700-L774)）的区域边界定义：
  1. 在静态 CFG 中识别**直通返回尾块（Direct-Return Tail）**：即不再汇入任何非返回块、只给 `RETURN`（或异常槽）赋值便跳向 `End`／`Arbitrary` 的边（类似现有 `assertion_tails`，但适用于合法正常返回 `return Err(...)`）。
  2. 对 `branch_pc`，在剔除内层子分支的直通返回边后的**主干延续子图 $G_{\text{cont}}$** 上计算 `immediate_postdominator`。若主干上存在更早的公共汇合点 $p_{\text{norm}} < \text{End}$（如 `pt_walk@269` 的 `pc = 380`、`read_ram@10` 的 `pc = 39`），将区域定义为**双出口区域 `join = Instruction(p_norm)` + `early_returns: BTreeSet<usize>`**！
  3. 执行该区域时：到达 `End` 的提前返回子分支直接存入类似循环 `exit_prefix` 的函数级返回缓冲（或通过点子 3 的 `SideExitSink` 挂到 `End`），而到达 `p_norm` 的左右正常臂**在 `p_norm` 处立即合并成 1 条**，只执行 **1 遍** `[p_norm .. End)`，最后在 `End` 处与提前返回缓冲汇合！
- **为什么更好**：不改一行 Sail 模型源码，纯靠通用静态图分析就能消灭 RISC-V 规范里无处不在的“Guard Clause / `match` 提前返回”造成的整段函数尾块重复推演！
- **涉及源码位置**：
  - [`isla/isla-lib/src/ir/regions.rs`](../../../../../isla/isla-lib/src/ir/regions.rs#L54-L74)（`Region` 支持 `early_exit_tails` 或通过点子 3 配合提前汇合点）
  - [`isla/isla-lib/src/ir/regions.rs`](../../../../../isla/isla-lib/src/ir/regions.rs#L700-L774)
  - [`isla/isla-lib/src/executor/region_merge.rs`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L378-L398)（`step` 识别提前到达 `End` 的侧出口片段并挂入函数出口汇合池）
- **最小例子**：
  ```text
  真实 rv64d.ir 的 pt_walk@269（超级页对齐检查）：
    level == 0            ------------------------> goto 380
    level > 0 && aligned  --> 对齐计算 ------------> goto 380
    level > 0 && misalign --> return Err(Misalign); goto 577 (End)
    380..533: check_PTE_permission + Svnapot/超级页 PPN 拼接 + PTW_Output (共 153 条指令)
  现状：ipdom(269) == 577，level==0 和 level>0(aligned) 把 380..533 完完整整跑了两遍！
  改后：正常延续汇合点定在 pc=380，两正常臂在 380 立即合二为一，380..533 只跑 1 遍，最后在 577 与 Misalign 汇合！
  ```
- **预计效果**：
  - **覆盖面**：静态普查命中 `rv64d.ir` 中 **4,140 个 `Jump` 站点**（含 `pt_walk@269` 的 153 条指令、`read_ram` 4 处、`write_ram` 3 处、`legalize_mstatus` 79 条指令、`legalize_satp` 3 处、`execute` 10+ 处）。
  - **耗时与 AST 规模**：直接砍掉这些站点汇合点下沉导致的 **2x～6x 尾块重复符号推演与重复 `DefineConst`**，且在 `End` 再次与提前返回缓冲汇合后**最终叶数仍保持 1**。
- **风险与正确性不变量**：
  - **不变量**：`Region::local_variables` 死槽淘汰必须同时检查 `p_norm` **以及**所有提前返回分支的活跃变量并集（现行 `ir/regions.rs:740-753` 的 `boundary` 循环已经支持扫描额外出口，可直接复用）。

---

### 点子 5：【跨任务／全局最小层】全指令虚拟根区域 + 基于 `SymRemap` 的跨已发布 `Task` 终态商合并（打通整条指令最小叶数的最后闭环）

- **想法**：分两层彻底解决“不跨已发布任务重新分组”导致的叶数膨胀：
  1. **第一层（主动防拆：Whole-Instruction Virtual Root）**：在 `solve-state`／`isla-property` 进入被测顶层函数（如 `zexecute` 或 `prop`）时，直接在入口套一层 `join = FunctionExit` 的**单臂虚拟根区域组织者**（配合点子 2 的 RPO 波前与点子 3 的 `SideExitSink`）。这样函数体内顺序出现的多个顶层 `if`／`match` 全部自然处于 `nested = true` 状态，前一个 `if` 留下的多组片段不会提前固化发布成独立 `Task`，而是在后续公共 PC 或函数出口自动跨区域重新分组！
  2. **第二层（兜底重聚：Cross-Task Terminal Quotient Pass）**：对于在进入 `zexecute` 之前就已经分叉的任务（如 `exec.rs:1913` `encoding_paths` 拆开的 `LH`/`LHU`、`LW`/`LWU`、`ExecuteAs` 续跑任务，或点子 3 弹射出去跑完普通效应后抵达终态的任务），在 `collector` 收齐全部完成路径（准备写入 `ResidentPath`／DAG 缓存前）增加一道**终态商集重合并 Pass**：
     - 按终态兼容性签名 $\Sigma_{\text{end}}$ 对已完成 `ResidentPath` 分桶；
     - 同一桶内若有两条路径 $P_1, P_2$，直接复用仓库现成的 **`SymRemap` + `import_arm_suffix` 机制**（[`transaction.rs:588`](../../../../../isla/isla-lib/src/smt/transaction.rs#L588) 已为 P-G 远端臂实现好！）对 $P_2$ 的局部符号做 $\alpha$-重命名，令 $g_1 = \bigwedge \text{Asserts}(P_1)$、$g_2 = \bigwedge \text{Asserts}(P_2)$，将两者的路径断言包装为 $(g_1 \vee g_2) \wedge (g_1 \to A_1) \wedge (g_2 \to A_2)$，并用 `prepare_state` 合并后态寄存器与带守卫访存迹！
- **为什么更好**：
  - 第一层在**执行途中**就避免把顺序 `if` 拆成多个并发重算的任务（既减叶又省算力）；
  - 第二层在**终态出口**把任何因编码预分叉、异常重入或外部效应分叉而分开跑完、但终态兼容的独立 `Task` 彻底捏合到理论下界 $\chi(\mathcal{L}, \mathcal{F}_{\text{end}})$！
- **涉及源码位置**：
  - [`isla/src/isarch/exec.rs`](../../../../../isla/src/isarch/exec.rs#L1913-L2055)（入口包裹与 `collector` 终态商合并）
  - [`isla/isla-lib/src/executor/region_merge/delivery.rs`](../../../../../isla/isla-lib/src/executor/region_merge/delivery.rs#L53-L128)
  - [`isla/isla-lib/src/smt/transaction.rs`](../../../../../isla/isla-lib/src/smt/transaction.rs#L588-L636)（复用 `SymRemap` 与带守卫迹合并）
- **最小例子**：
  ```text
  1) Sail I7：`if a then label="p" else label="q"; label="done"; ...`
     现状：2 条叶 -> 全指令虚拟根包裹后：在 `label="done"` 后波前合并为 1 条叶！
  2) Sail I8：两个顺序顶层 if 产生 s1∈{p,q} 再映射为 s2∈{p,q}，s1 死
     现状：4 条叶 -> 全指令虚拟根包裹后（实验 4A 已实测）：降为理论最小 2 条叶！
  3) RISC-V LOAD：7 个编码根（LB, LBU, LH, LHU, LW, LWU, LD）各自因对齐/异常最终产生正常退休叶 ->
     终态商合并可将可兼容的正常退休终态跨编码根合并，使缓存驻留 Solver 数降到最低！
  ```
- **预计效果**：
  - **叶数**：消除顺序顶层区域乘积膨胀（`I7` `2->1`，`I8` `4->2`），并在终态保证跨任务达到表示层最小叶数（resident judge 常驻求解器数量同步等比下降！）。
- **风险与正确性不变量**：
  - **不变量**：跨 `Task` 合并时，共享的前态符号（如 `symbolic_regs`、初始内存数组、`instruction` 编码位）保持同一 `Sym` ID 不重命名，仅对两任务分叉后各自 `DeclareConst`/`DefineConst` 分配的局部符号做不相交 `SymRemap`；因为 $g_1$ 与 $g_2$ 来自互斥分叉条件（$g_1 \wedge g_2 \equiv \bot$），合并迹在每个具体输入模型下唯一激活原路径约束与原事件。

---

### 点子 6：【值表示层】“先合并后拆分”——全类型惰性超位置值 `Val::Superposed`（零预言机开销实现“预知未来死活与消费方式”）

- **想法**：把现有的二元 `Val::Guarded(Sym, Box<(Val, Val)>)` 升级为规范扁平的**互斥守卫多路超位置值 `Val::Superposed(Arc<[(Exp<Sym>, Val<B>)]>)`**，并用于内部帧槽位的**无条件汇合**：
  1. **汇合点永不因局部值冲突拆帧**：无论槽位里是不同字符串、不同具体 `I64`、负载结构不同的同标签 `Union`、还是不同长度的 `List`，在控制流汇合点（非函数最终对外导出点）一律在 $O(1)$ 时间内合并为 `Val::Superposed`（相同值自动合并守卫析取），**不在汇合点拆出多个片段**！
  2. **纯传递操作穿透**：赋值拷贝、放入／取出 `Struct`／`Ctor`／`Vector`、相等比较（如 `eq_string` 直接生成符号布尔析取 $\bigvee_{v_i = s} g_i$）全部直接在 `Val::Superposed` 上完成，0 次分叉！
  3. **死值自动湮灭**：若该变量后续被覆盖或离开作用域，`Val::Superposed` 直接随槽位丢弃——**不花一分钱就实现了“精准预知该冲突值未来不会被读取”**！
  4. **不可约消费点按需单步拆分**：只有当某条原语真正要求单一具体表示（且无法直接生成符号表达式），或者在指令最终出口配置了 `merge_concrete_values = false` 要求不同严格值分叶时，才在该消费指令处按 `Superposed` 的互斥分支做单指令展开并在 `pc + 1` 立即重汇合（在最终出口则直接按 `Superposed` 笛卡尔积或活跃分量投影出最少终态叶）！
- **为什么更好**：把“在每个中间汇合点做 NP 搜索猜怎么分组”变成了“中间全程保持 1 个合并帧，只在真正需要区分的地方按需投影”，同时消灭了中间路径重复推演和冗余叶数。
- **涉及源码位置**：
  - [`isla/isla-lib/src/ir.rs`](../../../../../isla/isla-lib/src/ir.rs)（`Val` 泛化扁平互斥表表示，或扩展现有 `Val::Guarded`）
  - [`isla/isla-lib/src/primop_util.rs`](../../../../../isla/isla-lib/src/primop_util.rs#L929-L1064)
  - [`isla/isla-lib/src/executor/concrete_values.rs`](../../../../../isla/isla-lib/src/executor/concrete_values.rs)
- **最小例子**：
  ```text
  内层产生 union 冲突 `P("a")` 与 `P("b")`（外层还要跑 500 步纯位运算，最后只判断 `res is P` 而不读字符串载荷）：
  现状：内层汇合报 UnionPayload 拆成 2 个片段，把 500 步纯位运算跑两遍才在外层合并。
  改后：内层汇合为 P(Superposed[(g1, "a"), (g2, "b")])，500 步位运算只跑 1 遍，`res is P` 直接得 true，全程 1 条路径！
  ```
- **预计效果**：
  - **叶数与耗时**：彻底消除 `UnionPayload` 及局部未消费具体值引起的中途拆片；中间区域到达项数恒为 `1`，避免多路乘积展开。
- **风险与正确性不变量**：
  - **不变量**：`Val::Superposed` 内各分支守卫满足互斥性与对当前臂守卫的完备覆盖；若外部契约（如 `merge_concrete_values = false` 场景测试 `I1–I4`）要求终态 `RETURN`／观测寄存器不含 `Guarded` 字符串，只需在根出口发布前对仍残留在活跃输出中的 `Superposed` 做一次商集投影展开，既 100% 兼容 `I1–I4` 的严格路径数期望（`2, 2, 2, 3`），又把中间过程的重算降为 1 次！

---

### 点子 7：【义务认证层】按逻辑臂归属的细粒度延迟义务认证 + 反例驱动局部修复（终结单条义务失败回滚整棵外层合并树）

- **想法**：改造 `DeferredObligation`（[`deferred_assertions.rs:41-44`](../../../../../isla/isla-lib/src/smt/deferred_assertions.rs#L41-L44)）与根出口义务检查（[`region_merge.rs:873-892`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L873-L892)）：
  1. 每条 `DeferredObligation` 额外记录其所属的 `owner: LogicalArm`、义务来源种类（`SailAssertion(msg, loc)` vs `SpeculativeDomainBound(sym, assumed_domain, pc)`）及子区域记录号。
  2. **快速通道保持不变**：出口先做一次批量查询 `check_sat_with(bad_1 ∨ ... ∨ bad_m)`；若返回 `Unsat`（99% 常见情况），1 次查询全部通过！
  3. **慢速精准外科手术（当批量查询返回 `Sat` 或 `Unproven` 时，绝不整根回滚！）**：
     - 若返回 `Sat`：直接从当前 Z3 `Model` 中读取使 `bad_i == true` 的具体义务编号 $i$！
       - 若 $i$ 是 **`SailAssertion`**：在悲观断言语义下只重放／弹射包含 `owner_i` 的那个子分支；在错误叶观测语义下直接由模型指导将该断言拆为 `ArmErrorLeaf` + 正常域约束 $G_{\text{arm}} \to C_i$，**其余兄弟臂与外层合并 100% 保留**！
       - 若 $i$ 是 **`SpeculativeDomainBound`（如 `symbolic_scalar_resolver` 猜测读长属于 `{1,2,4,8}` 但模型给出反例 `16`）**：直接从 `Model` 取出新候选值 `16`，只补跑 `len == 16` 那一个分支臂并并入汇合结果（Witness-Guided CEGAR），不用推倒重来！
     - 若返回 `Unproven`（`UnknownZ3`／`Z3Timeout`）：用二分分组定位出未判定的具体 `owner_i`，仅将所属汇合组降级／弹射为普通路径验证，已通过认证的其余汇合组照常提交！
- **为什么更好**：把 `DeferredAssertions` 从“一损俱损的全有或全无原子锁”变成“平时 O(1) 批查、异常时精准定位到单个逻辑臂的外科手术刀”。
- **涉及源码位置**：
  - [`isla/isla-lib/src/smt/deferred_assertions.rs`](../../../../../isla/isla-lib/src/smt/deferred_assertions.rs#L39-L45) 及 `#L324-L433`
  - [`isla/isla-lib/src/executor/region_merge.rs`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L873-L935)
- **最小例子**：
  ```text
  外层合并了 4 个大分支，其中第 4 分支深处有一条范围义务因 Z3 rlimit 返回 Unknown（前 3 个分支完全干净）：
  现状：check_deferred_assertions 整体报错 -> rollback_transaction(tx) 撤销全部 4 个大分支，退回顶层普通分叉重算！
  改后：二分定位到第 4 分支的 LogicalArm，前 3 个已合并分支直接提交保留，仅第 4 分支弹射回普通执行！
  ```
- **预计效果**：
  - **可合并范围与稳定性**：消除“根出口最后一步因单条义务未过而白费数千秒推演工作”的悬崖效应。
- **风险与正确性不变量**：
  - **不变量**：每个保留提交的汇合组 $G_{\text{group}}$ 必须满足“所有归属在 $G_{\text{group}}$ 所含逻辑臂上的 `bad_i` 在 $G_{\text{group}}$ 下均为 `Unsat`”；不满足的逻辑臂通过 `¬G_arm` 从已提交组中严格剔除，保证已提交合并路径 100% 经过形式化认证。

---

### 点子 8：【事件顺序层】`AccessLog` 维护真实偏序 DAG（Poset），仅在最终发布时做一次拓扑排序（修复 `ordered_events = true` 伪拒绝）

- **想法**：在 `WriteSet` 与 `AccessLog`（[`task.rs:47-54`](../../../../../isla/isla-lib/src/executor/task.rs#L47-L54)、[`region_merge.rs:115-130`](../../../../../isla/isla-lib/src/executor/region_merge.rs#L115-L130)）中，将 `register_write_order: Vec<Name>` 和有序模式下的读取先后关系改为显式存储**真实偏序边集 `write_edges: BTreeSet<(Name, Name)>` 与 `read_edges: BTreeSet<(ReadKey, ReadKey)>`**：
  1. 单一执行臂内顺序发生 `A` 后再发生 `B` 时，记录真实因果边 `(A, B)`；
  2. 两臂汇合（`prepare_state`）时，新偏序边集就是两臂边集的**集合并 $E = E_{\text{lhs}} \cup E_{\text{rhs}}$**（绝不添加两臂各自独立寄存器之间的伪边！），用 `petgraph::algo::is_cyclic_directed` 检查 $E$ 无环即可通过；
  3. 仅在离开最外层区域真正调用 `publish_register_writes`／发布读取迹时，对最终 DAG $E$ 执行**唯一一次**确定性字典序拓扑排序（Kahn 算法按 `Name` 最小优先出队）。
- **为什么更好**：彻底修复 **实验 3** 抓到的“换个分支顺序就多出 1 条路径”的伪 `RegisterSequence` 拒绝，让 `ordered_events = true` 下的合并恢复严格的交换律与结合律。
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/task.rs`](../../../../../isla/isla-lib/src/executor/task.rs#L47-L54)
  - [`isla/isla-lib/src/executor/region_engine.rs`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L1100-L1200)
- **最小例子**：
  ```text
  ordered_events = true：内层 if z { 读 R1 } else { 读 R2 }，外层 else { 读 R1; 读 R2 }。
  现状（实验 3 实测）：内层任意线性化为 [R2, R1]，与外层 [R1, R2] 撞出伪环，拒绝对合并，留下 2 条叶！
  改后：内层偏序边集为 ∅，与外层 {(R1, R2)} 求并得 {(R1, R2)} 无环，外层成功合为 1 条叶！
  ```
- **预计效果**：
  - **叶数**：消除所有无真实因果环的 `RegisterSequence` 多余拆片（实验 3 读写两例均 `2 -> 1`）。
- **风险与正确性不变量**：
  - **不变量**：存在真实因果环（如一臂严格先写 `A` 后写 `B`，另一臂严格先写 `B` 后写 `A`，即 `C11`/`C14` 反向对照）时，$E_{\text{lhs}} \cup E_{\text{rhs}} = \{(A,B),(B,A)\}$ 必有环，依然 100% 准确拒绝并分留两组；Kahn 最小字典序拓扑排序保证输出事件顺序与到达顺序无关。

---

### 点子 9：【内存／状态层】基于 `im::OrdMap`（或版本化差异覆盖层）的写时共享 `LocalFrame` + 循环退出商核增量折叠

- **想法**：当去掉所有步数与片段上限后，针对深层嵌套与多轮有界循环（如 64 轮 `pmpCheck`、8 轮访存循环）：
  1. **帧绑定结构共享**：当前 `LocalFrame` 每次 `branch_arm`、`prepare_region_base` 和 `JoinPlan` 试探都会克隆 `vars`／`lets` 的 `HashMap`（`pt_walk` 单个函数就有上百个 `zz4*` 临时槽！）。改为“只读基帧 `Arc<Bindings>` + 本区域小规模修改覆盖表 `Overlay: BTreeMap<Name, UVal>`”（大多数臂只改 3～10 个槽），使 `branch_arm` 克隆从 $O(|\text{vars}|)$ 降为 $O(1)$，`prepare_state` 也只需遍历两臂 `Overlay` 的并集键（无需扫几百个未修改槽位）！
  2. **循环退出增量商槽（Incremental Quotient Buckets for `append_loop_exit`）**：[`region_engine.rs:280-320`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L280-L320) 的 `append_loop_exit` 目前只 `exits.pop()` 试合**栈顶最后一个**退出前沿——如果第 1 轮退出状态是 `"p"`、第 2 轮是 `"q"`、第 3 轮又是 `"p"`，栈顶是 `"q"` 试合失败就会留下 `["p", "q", "p"]` 三个前沿直到循环末尾再全量重分！改为按点子 1 的骨架签名 `HashMap<Skeleton, LocalFrame>` 增量归并，第 3 轮的 `"p"` 当场就折进第 1 轮的 `"p"` 槽位，循环期间驻留前沿数永远不超过真实等价类数！
- **为什么更好**：同时砍掉 `prepare_state` 遍历未修改局部槽的常数开销，以及长循环交替产生多类退出前沿时的内存累积。
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/frame.rs`](../../../../../isla/isla-lib/src/executor/frame.rs)
  - [`isla/isla-lib/src/executor/region_engine.rs`](../../../../../isla/isla-lib/src/executor/region_engine.rs#L280-L320) 与 `#L840-L867`
- **最小例子**：
  ```text
  64 轮循环交替从两个分支提前退出（偶数轮带标签 "p"，奇数轮带标签 "q"）：
  现状：append_loop_exit 只跟栈顶比，每次 "p" 撞 "q" 失败，攒下 64 个退出 LocalFrame 副本到循环结束才分组！
  改后：按商签名分桶增量折叠，全程内存中永远只驻留 2 个 LocalFrame（"p" 桶与 "q" 桶）！
  ```
- **预计效果**：
  - **内存与耗时**：长循环退出前沿驻留数从 $O(\text{轮数})$ 降到 $O(\text{真实类数})$；大函数 `prepare_state` 槽扫描量减少 **70%～90%**。
- **风险与正确性不变量**：
  - **不变量**：循环退出分桶仅在 `ordered_events = false` 或各轮退出无跨轮事件序冲突时按签名直接入桶，最终仍保留完整的 `loop_exit_guard` 并集与合并记录重编号。

---

### 点子 10：【理论与验收层】“最小叶数”的可证明性边界定理 + 运行时自动最优性间隙证书（Optimality Certificate）

- **想法**：针对用户关心的“做到能证明最小为止；若理论上无法保证，写明确切不可能性理由并给出能做到的最强保证”，建立严格的两级理论边界并在代码中落地**自证明断言／诊断证书**：
  1. **确切的不可能性边界（Rice / SMT 归约定理）**：
     - **语义绝对最小叶数 $\chi_{\text{sem}}$ 在一般情形下等价于 SMT 有效性判定（NP-hard / 含未判定理论时不可判定）**：例如路径 1 置严格字符串 `s = if φ(x) then "p" else "q"`（或死分支未覆盖 `s = "p"` 但后文只在 `ψ(x)` 为真时读 `s`，而 `φ(x) ∧ ψ(x)` 恰为 `UNSAT`），判断 `s` 的差异是否“语义可观察”精确归约为判定 $\Phi \wedge \psi(x) \models \bot$。当 Z3 对该查询返回 `Unknown`（如复杂非线性位向量超限）时，任何保持 **Soundness（绝不合并出错误语义或不可达输入）** 的算法都**不可能**合入该对，否则一旦实际 `Sat` 就会算错结果。
  2. **我们能 100% 证明达到的最强保证（相对完备最小性定理 Relative-Completeness & Syntactic-Exactness Theorem）**：
     - 固定静态／动态死槽消除规则与当前配置的表示规则（即商关系 $\mathcal{F}_{\text{rep}}$），在**结合点子 1（精确冲突图着色）+ 点子 2（RPO 波前同步）+ 点子 5（全指令虚拟根 + 跨任务终态商合并）+ 点子 6（惰性超位置值）+ 点子 8（真实偏序集）**后，最终产出的正常叶集合 $\{B_1, \dots, B_k\}$ 满足：
       1. **可行性**：每个 $B_j \in \mathcal{F}_{\text{rep}}$ 且 $\text{Sat}(G(B_j))$；
       2. **可证明最小性**：在终态冲突图 $\overline{G}_{\text{end}}$ 上构造出一个大小为 $m$ 的显式两两不兼容见证团（Witness Clique，例如 $m$ 个活跃输出槽取不同严格具体值、或 $m$ 条存在真实因果环的事件迹），当 $k == m$ 时，由弱对偶定理 $\omega(\overline{G}_{\text{end}}) \le \chi(\overline{G}_{\text{end}}) \le k$ **在数学上 100% 证明当前指令已达全局绝对最小叶数**！即使遇到高阶超边（$m < k$），精确着色器也保证 $k = \chi(\mathcal{H}_{\text{end}})$ 在当前表示域内严格最小。
  3. **落地方式**：在 `solve-state`／`isla-property` 收尾摘要中直接输出 `leaf_optimality_certificate: { actual_normal_leaves: k, proven_lower_bound: m, exact_representation_minimum: true, witness_conflict_reason: ... }`，测试套件可直接 `assert_eq!(actual_normal_leaves, proven_lower_bound)`！
- **为什么更好**：不仅给出纸面证明，而且让**每一次实际运行都能自证“为什么不能再少哪怕 1 条路径”**（例如明确指出“因为后态中严格字符串残留 `{"p", "q", "s"}` 三值团，下界为 3，实得 3，间隙为 0”）。
- **涉及源码位置**：
  - [`isla/isla-lib/src/executor/region_engine/join_groups.rs`](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs)（输出最大冲突团见证）
  - [`isla/src/isarch/exec.rs`](../../../../../isla/src/isarch/exec.rs)（收尾 manifest／summary 写入最优性证书）

---

## 3. 实验命令与实测数据

本轮所有探针代码、补丁、夹具与原始输出均归档于 [`.worktree/isla-carbon-pm-20261125/artifacts/`](../../../../../.worktree/isla-carbon-pm-20261125/artifacts/)，工作树已恢复干净状态（未修改主仓或遗留构建目录）。

### 3.1 复现命令

```bash
# 1. 建立独立工作树并应用遥测补丁与微基准探针
git -C isla worktree add ../.worktree/isla-carbon-pm-20261125 -b perf/carbon-pm-20261125 isarch
cd .worktree/isla-carbon-pm-20261125
git apply artifacts/telemetry_probe.patch
cp artifacts/carbon_pm_probes.rs isla-lib/src/executor/tests/carbon_pm_probes.rs

export Z3_DIR="$HOME/.local/opt/z3-official-d6c9b4fbb"
export LIBRARY_PATH="$Z3_DIR/lib" LD_LIBRARY_PATH="$Z3_DIR/lib" PATH="$Z3_DIR/bin:$PATH"
export CARGO_PROFILE_RELEASE_DEBUG=false

# 2. 运行五组 Rust 定量探针与 rv64d.ir 全量静态普查（输出 artifacts/rust_probes.json）
cargo test --locked -j 32 --release --features smt-thread-interrupt \
  -p isla-lib --lib carbon_pm_all_probes -- --nocapture --test-threads=1

# 3. 构建 release 工具并运行 Sail 场景夹具 I7–I9（输出 artifacts/sail-scenarios.md）
cargo build --locked -j 32 --release --features smt-thread-interrupt --bin isarch --bin isla-property
python3 test/path-merge/run_scenarios.py --scenarios-dir artifacts/sail-scenarios --bitvector 64 \
  --plugin ../../isla/isla-sail/plugin.cmxs \
  --property-bin-dir target/release --output-dir artifacts/sail-runs --markdown artifacts/sail-scenarios.md

# 4. 本机 -T 64 运行 LOAD / STORE 各 45 秒（外限 60 秒）动态遥测采样
python3 artifacts/run_probes.py LOAD 45
python3 artifacts/run_probes.py STORE 45
```

### 3.2 实验 1：`JoinPlan::prepare` 在多路兼容项 + 两路冲突项下的 $O(n!)$ 爆炸 vs 孪生商核收缩

测试输入：$(n-2)$ 个兼容正常分支 `Ok(bv_i)` + `Err("err_a")` + `Err("err_b")`（`merge_concrete_values = false`，真实最优组数恒为 `2`）。数据取自 `artifacts/rust_probes.json`：

| 到达项数 $n$ | 最少组数 | 现行 `JoinPlan` 折叠尝试数 | 现行耗时 | 孪生商核原型折叠数 | 商核原型耗时 | 调用数缩减倍数 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 2 | 12 | 0.55 ms | 12 | 0.11 ms | 1.0× |
| 4 | 2 | 47 | 0.27 ms | 13 | 0.88 ms | 3.6× |
| 6 | 2 | 1,107 | 6.67 ms | 15 | 0.97 ms | 73.8× |
| 8 | 2 | 48,927 | 149.65 ms | 17 | 1.36 ms | 2,878× |
| 9 | 2 | 397,302 | 872.31 ms | 18 | 2.66 ms | 22,072× |
| **10** | **2** | **3,616,835** | **6,263.14 ms** | **19** | **1.38 ms** | **190,360×（快 4,552 倍）** |
| 16 | 2 | $\sim 10^{13}$（超时不可跑） | — | **25** | **1.35 ms** | $> 10^{11}\times$ |
| 32 | 2 | $\sim 10^{35}$（不可计算） | — | **41** | **3.37 ms** | — |
| **64** | **2** | $\sim 10^{87}$（不可计算） | — | **73** | **9.58 ms** | — |

### 3.3 实验 2：外层臂内 $k$ 个顺序局部拆片（冲突下一条指令即被覆盖变死）的 $2^k$ 级联膨胀

外层最终叶数在所有 $k$ 下均为 **`1`**，且 `recursive` 与 `flat` 两种策略数值完全一致（取自 `artifacts/rust_probes.json`）：

| 顺序内层拆片数 $k$ | 最终叶数 | 外层汇合收到的到达项数（$2^k + 1$） | 区域内实际执行步数 | 外层折叠次数 | RPO 波前即时汇合的到达项数 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 3 | 37 | 2 | 2 |
| 2 | 1 | 5 | 99 | 4 | 2 |
| 3 | 1 | 9 | 223 | 8 | 2 |
| 4 | 1 | 17 | 471 | 16 | 2 |
| 5 | 1 | 33 | 967 | 32 | 2 |
| **6** | **1** | **65** | **1,959** | **64** | **2（线性 ~160 步）** |

### 3.4 实验 3 & 4：偏序伪拒绝、顶层跨任务断联与 `VerifiedPrefix` 切点传染

| 实验用例 | 关闭合并叶数 | 现行合并叶数 | 理想可证最小叶数 | 实测结论 |
| --- | ---: | ---: | ---: | --- |
| `ordered_events=true` 读偏序（外层 `R2->R1` vs 对称 `R1->R2`） | 3 | `1` vs **`2`** | **1** | `toposort` 过早线性化注入伪边，换个读写名字顺序就多出 1 条伪拒绝叶 |
| `ordered_events=true` 写偏序（第 3 臂 `W3->W2` vs 对称 `W2->W1`） | 3 | `1` vs **`2`** | **1** | 同上，`[W2, W1, W3]` 本可无环覆盖全部 3 臂 |
| Sail `I7`：顶层 `if` 产生 `"p"/"q"` 后下一行立即 `label="done"` | 2 | **2** | **1** | 顶层汇合失败立即发布 2 个 `Task`，死变量覆盖后无法再合回 1 条 |
| Sail `I8` / 探针 4A：两个顺序顶层 `if` 产生 `{p,q}->{p,q}`（`s1` 已死） | 4 | **4**（虚拟根包裹后实测为 **2**） | **2** | 套一层全函数虚拟根区域即可从 4 叶降为理论下界 2 叶 |
| Sail `I9` / 探针 4B：内层合并 `b` 后一子臂 `exit()`（10 个部分提交开关全开） | 4 正常 + 2 退出 | **2 正常** + 1 退出 | **1 正常** + 1 退出 | `VerifiedPrefix` 设 `cut=true` 腰斩外层 `a` 的汇合，`SideExitSink` 可保住 1 条正常叶 |

### 3.5 实验 5：`rv64d.ir` 全量静态普查与 45 秒 `-T 64` `LOAD`／`STORE` 动态遥测

- **`rv64d.ir` 全量静态普查**（2,048 个函数，25,517 条 `Jump`）：
  - 函数内重汇合（`Reconvergent`）：`14,648`（57.4%）；有界循环（`bounded_loops`）：`1,070`（4.2%）；函数末尾出口（`FunctionExit`）：`9,799`（38.4%）。
  - **因提前返回导致后支配点下沉至 `FunctionExit`（但两正常臂共享 $\ge 5$ 条中间延续指令）**：**`4,140` 个站点（占 `FunctionExit` 区域的 42.2%）**！代表热点：`pt_walk@269`（重复共享尾块 **153 条指令**）、`legalize_mstatus@120`（重复 **79 条**）、`legalize_mseccfg@13`（重复 **53 条**）、`pmpWriteCfg@39`（重复 **38 条**）、`legalize_satp@25`（重复 **36 条**）、`write_ram@5,8,16`（各重复 **18 条**）、`read_ram@10,13,16,24`（各重复 **13 条**）。
- **45 秒 `-T 64` 动态遥测**（本机负载空闲，程序限时 45s、外限 60s，10 个部分提交开关全开）：
  - **`LOAD`**（完成 31 个根，292.3 CPU 秒，峰值 RSS 2.56 GiB）：`finish_arrivals` 共 `35,115` 次（1 到达项 `1,523` 次、2 到达项 `33,592` 次、$\ge 3$ 项 `0` 次，`groups_kept = 0`），顶层 `normal_jump_forks = 7`（连同 7 个入口编码根拆成双倍在途分支），区域外原生求解 `outside_smt = 57.98s / 95.74s`（占总 SMT 墙钟 **60.6%**）。
  - **`STORE`**（完成 22 个根，166.5 CPU 秒，峰值 RSS 1.35 GiB）：`finish_arrivals` 共 `22,316` 次（1 到达项 `967` 次、2 到达项 `21,349` 次、$\ge 3$ 项 `0` 次，`groups_kept = 0`），顶层 `normal_jump_forks = 3`，`outside_smt = 25.80s / 44.07s`（占总 SMT 墙钟 **58.5%**）。

---

## 4. 觉得不值得做的方向

1. **不要做“静态／符号向前预演预言机（Lookahead Branch Predictor）”去猜测未来哪个分支会怎么走**：
   为了在当前汇合点决定“要不要合并”而向前预跑或做复杂静态路径敏感数据流分析，既昂贵又在遇到间接访存／函数调用时失准。**点子 6（惰性超位置值 `Val::Superposed`）+ 点子 2（RPO 波前同 PC 汇合）** 从代数上直接绕开了“预测未来”：汇合点永远先 $O(1)$ 合在一起，未来真死掉就自然白赚，未来真冲突才在消费点单步拆开——效果严格优于任何预言机且零额外分析成本。
2. **不要在 `JoinPlan` 的两两状态比较里调原生 Z3 去判“语义等价”（如查询 `Z3 check(val_a != val_b)`）**：
   一旦到达项 $n = 20..50$，两两发原生 SMT 查询会产生 $O(n^2)$ 次位爆破调用，比省下来的几条路径慢成百上千倍。汇合点分组应坚持**纯语法／轻量归一化 + 骨架哈希商收缩**（纳秒至微秒级），把真正的 SMT 查询严格限制在根出口的批量义务检查与终态可达性检查上。
3. **不要继续沿着“新增 `partial_commit_*` 布尔开关 + 在更多指令前克隆 `LocalFrame` 建保存点”的路子堆补丁**：
   逐指令克隆帧在深递归和大栈帧下既吃内存又容易埋栈溢出隐患，而且如 `I9` 所示，`cut = true` 向上冒泡本身就会破坏外层正常合并。用**点子 3 的 `SideExitSink`（事前 `preflight` 拦截 + 局部快照弹射 + `¬G_sub` 死事务切除）**可以一次性无开关收口全部原因。
4. **不要为了强行合并“真正含因果环的 `ordered_events`”或“带内部可变状态的外部硬件回调（`ImpureMemoryRead`）”去发明复杂的事件自动机编码**：
   这两类在真实 RISC-V `LOAD`／`STORE` 默认配置（`ordered_events = false`、纯顺序 RAM 模型）下发生次数为 `0`；强行编码有向环事件序会破坏路径缓存 schema 7 与 `judge` 的简洁线性事件验证契约。保留多组或走 `SideExitSink` 弹射已经给出了无损的精确最小叶数。
