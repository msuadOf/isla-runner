# Isla 路径合并两项瓶颈的可落地算法设计计划

## 目标与执行边界

本计划针对 [brief-carbon-algo.md](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-carbon-algo.md) 提出的两项 Isla 路径合并算法任务完成完整方案设计，并在计划获批后写入**唯一允许创建/修改的工作区文件**：

- **目标输出文件**：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1.md`（文档内部一律使用相对仓库根目录的路径与链接，不写入本机绝对路径；术语严格遵循 [TRANSLATOR.md](file:///data1/baiyifan/workplace/isla-runner/TRANSLATOR.md) 与 [AGENTS.md](file:///data1/baiyifan/workplace/isla-runner/AGENTS.md)；行文遵循 [GPT_SAY.md](file:///data1/baiyifan/workplace/isla-runner/GPT_SAY.md) 先结论后细节）。
- **只读红线**：不修改任何 Rust / Sail / 配置源码，不运行 `cargo`。

> [!IMPORTANT]
> **核心发现汇总（先结论后细节）**
> 1. **问题 1（错误叶回放占提交期 95% 栈）**：提交 `51c8aff0` 已在内存层用 `error_snapshot::Segment` 共享了 64 事件块，[ArmErrorQueries](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/query.rs#L82-L162) 也按批复用了底层 `Z3_solver`；但 [check_arm_error](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/deferred_assertions.rs#L260-L276) 仍对每个候选错误叶调用 `Solver::from_checkpoint` 新建临时 `Solver`。[stack-660s.txt](file:///data1/baiyifan/workplace/isla-runner/.worktree/isla-load-1800-20261123/artifacts/load/stack-660s.txt#L17-L187) 证实 7 个活跃工作线程 100% 卡在 `replay → translate_exp → ConstBinding::ast → Z3_simplify`：同一前缀的每个 `DefineConst` 和 `Assert` 被重复翻译、重复调用 `Z3_simplify` 达 $N$ 次，且临时 `verifier` 还白白构建了从不使用的 `finite_prefix`。利用 `Ast<'ctx>` 隶属于 `Context` 而非 `Z3_solver` 的性质，设计**前缀字典树增量翻译器（`ErrorLeafPrefixTrie`）+ 批次链式激活字面量（Chained Activation Literals）**，可将共享前缀的 AST 翻译与 `Z3_simplify` 压缩至**整根恰好 1 次**（$\Theta(|P_0| + E_{\text{distinct}})$），批次 Z3 装入降至每批 1 次。
> 2. **问题 2（循环逐轮合并受限与历史 $\Theta(N^2)$ 累积）**：
>    - **(a) 形状限制根因**：[try_region](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs#L594-L611) 把循环体内通向回边的任意内部分支也挂起为 `pending_branch`（`pc != root_branch`），而 [execute_loop_region](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs#L1964-L2035) 硬编码要求 `completed == 1`、`arms[0]` 先退出且 `join` 为 `End`、全根事务无内存写。将单轮循环体建模为**在回边入口 `root_branch` 切开的双汇点无环图（$\text{Sink}_{\text{exit}} = \text{join}$, $\text{Sink}_{\text{cont}} = \text{Revisit}(\text{root\_branch})$）**，在轮末统一做有序首个匹配折叠，并补齐寄存器惰性初值跨轮同步与循环作用域内版本化 RAM 写合并，即可通吃退出极性反转、轮内嵌套分叉/多出口、任意指令 `join`、寄存器写与版本化 RAM 写。
>    - **(b) 历史 $\Theta(N^2)$ 根因**：除未压缩模式的重编号外，即便开启 `prefix_compact`，[compact_completed_loop_history](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs#L1705-L1738) 每轮把累计退出与继续前沿的载荷双向克隆拼接且不去重（第 $N$ 轮膨胀出 $\Theta(N^2)$ 重复项、总拷贝 $\Theta(N^3)$），同时 `LogicalArms` 链长与未回收事件持续增长。以**“活前沿仍引用什么”**为唯一判据，拆分为**每轮 $O(\Delta_r)=O(1)$ 的增量边界折叠**（轮入口剥离旧记录、增量累加器、3 槽位规范逻辑臂重连）与**几何水位线触发的标记清扫 GC**（清理不可达非 SMT 事件、合并重复 `ReadReg`、回收无活引用循环局部符号），保证总开销严格 $\Theta(N)$、无引用历史有界释放。

---

## 待审设计要点（User Review Required）

> [!NOTE]
> 以下开关命名与分层均遵循“走 TOML/CLI、不用环境变量、默认关闭先行”约束。若对配置项命名或文档详略结构有偏好，请直接指出；确认无误后我将直接生成 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1.md`。

1. **TOML / CLI 开关拆分**：
   - 问题 1：`execution_limits.path_merge.solver.incremental_error_replay = false`（CLI：`--path-merge-incremental-error-replay`）。
   - 问题 2a：`execution_limits.path_merge.general_loop_fold = false`（CLI：`--path-merge-general-loop-fold`）。
   - 问题 2b：`execution_limits.path_merge.loop_history_gc = false`（CLI：`--path-merge-loop-history-gc`，开启时在通用循环折叠上替代旧 `prefix_compact` 的只读循环压缩路径，同时消除“开压缩反而阻断写寄存器循环折叠”的耦合）。

---

## 详细算法设计大纲（将完整写入 `carbon-algo-1.md`）

### 问题 1：错误叶认证的检查点增量前缀回放与链式激活认证

#### 1.1 架构与数据流对比

```mermaid
flowchart TD
    subgraph Old["现状：每叶独立回放 Θ(N · L)"]
        E0["候选错误叶 k (1..N)"] --> FC["Solver::from_checkpoint"]
        FC --> RP["全量遍历 tail + head_prefix + projected + head"]
        RP --> TR["重复 translate_exp + 新建 ConstBinding(pending=true)"]
        TR --> ZS["每次首次读符号触发 Z3_simplify (占栈 95%)"]
        ZS --> ZA["断言装入一次性 verifier.z3_solver 后读出丢弃"]
        ZA --> QB["batch.z3_solver 断言 flag_k => And(全量前缀断言, goal_k)"]
    end
    subgraph New["新设计：前缀字典树翻译 + 批次链式激活 Θ(|P_0| + E_distinct)"]
        N0["候选错误叶 k (保持原始 0..N 顺序)"] --> UK["提取不可变单元键链 UnitKey[] + 私有 LeafHead"]
        UK --> LCP["在 ErrorLeafPrefixTrie 上做栈式 LCP 回退/推进"]
        LCP --> HIT{"TrieNode 已翻译?"}
        HIT -- "是" --> BIND["O(块内定义数) 恢复已化简 ConstBinding 引用"]
        HIT -- "否 (整根仅首次)" --> ONCE["翻译块内 SMT 事件一次，ConstBinding 与 Assert 化简结果永久驻留 TrieNode"]
        BIND --> ACT["批次内按 TrieNode 惰性注入一次 act_u => act_p(u) ∧ C_u"]
        ONCE --> ACT
        ACT --> CHK["断言 flag_k => act_u_k ∧ H_k ∧ goal_k，check_assumptions([flag_k])"]
    end
```

#### 1.2 核心数据结构（位于 `isla/isla-lib/src/smt/error_certifier.rs` [NEW]，由 `deferred_assertions.rs` 与 `query.rs` 调用）

- **不可变前缀单元键 `UnitKey` 与保活句柄 `UnitKeepAlive<B>`**：
  - `TraceSegment(usize)`：对应 `point.trace` 链中 `tail` 各段的 `Arc::as_ptr(arc) as usize`。
  - `RootHeadPrefix(usize)`：对应 `Trace.head_prefix` 的 `Arc::as_ptr(prefix) as usize`（同一根的所有错误叶 100% 共享 `tail` + `RootHeadPrefix`）。
  - `ProjectedBlock { events_ptr: usize, smt_mask: u64 }`：对应 `error_snapshot::Segment<B>` 链中每块 `Arc::as_ptr(&seg.events) as usize` 与**仅保留 `Event::Smt` 位的选择掩码** `seg.selected & block_smt_mask(&seg.events)`。
    - *关键优化*：即使两条兄弟臂因不同的 `ReadReg`/`Cycle` 产生了不同 `selected` 掩码的不同 `Segment` 节点，只要它们看到的 SMT 事件相同，`ProjectedBlock` 键完全一致、100% 命中同一 `TrieNode`；而一旦中间发生 `guard_transaction_events` 包装、`mark_bitvector` 属性改写或 `rollback_transaction` 截断，`SnapshotBlocks::truncate` 已保证 `events_ptr` 或 `smt_mask` 必然不同，绝不混用。
  - `UnitKeepAlive<B>` 在认证器存活期内强引用对应 `Arc`，从根源上杜绝 `Arc` 释放导致的地址复用（ABA 风险）。
- **前缀字典树节点 `TrieNode<'ctx, B>`**：
  - `parent: Option<NodeId>`、`children: HashMap<UnitKey, NodeId>`、`_keep_alive: UnitKeepAlive<B>`。
  - `const_defs: Vec<(Sym, ConstBinding<'ctx>, bool /* sail_bv */)>`（内部 `ConstBinding::value` 在首次 `ast()` 时完成 `Z3_simplify` 并原位写回 `Cell<Z3_ast>`，跨叶跨批永久复用！）。
  - `func_defs: Vec<(Sym, FuncDecl<'ctx>)>`、`assertions: Vec<Ast<'ctx>>`（块内 `Def::Assert` 经 `translate_exp` + `ast.simplify()` 后的已化简布尔 AST）、`conjunction: OnceCell<Ast<'ctx>>`、`fp_seen: bool`。
- **增量符号环境栈 `ErrorLeafCertifier<'ctx, B>`**：
  - 持有与 `Solver` 同构但**关闭 `finite_prefix`** 的轻量符号翻译表：`decls: HashMap<Sym, ConstBinding<'ctx>>`、`sail_bitvectors: HashSet<Sym>`、`func_decls: HashMap<Sym, FuncDecl<'ctx>>`、`enums: Enums<'ctx>`、`floating_point_seen: Cell<bool>`。
  - 栈帧 `active_stack: Vec<ActiveFrame>` 记录当前驻留在符号表中的 `NodeId` 链及每帧在 `declaration_undo: Vec<DeclarationUndo<'ctx>>` 中的起始偏移；切叶时只回退到与上一叶的 `LCP` 深度，再沿目标 `NodeId` 链前推。
- **批次链式激活器 `ArmErrorBatch<'ctx>`（升级 `ArmErrorQueries`）**：
  - 每个批次（容量 `arm_error_batch_size`，默认 64）持有 `QuerySolver<'ctx>`、`pinned_base: Option<NodeId>`（根入口公共前缀，直接以顶层断言装入批次求解器一次，省去隐含门控）以及 `node_lit: HashMap<NodeId, Z3_ast>`（每个有断言的 `TrieNode` $u$ 在本批首次访问时创建新鲜布尔常量 $\text{act}_u$，断言一次 $\text{act}_u \implies \text{act}_{p(u)} \land C_u$；无断言节点直接透传父字面量 $\text{act}_{p(u)}$）。

#### 1.3 核心步骤、不变量、复杂度、边界与反例防御
- **保持原始叶顺序 `0..N`**：无需打乱 `errors` 顺序——DFS 执行期自然局部性使相邻叶几乎共享全部已提交块，而即使在 `MergeStrategy::Flat`（BFS）下切回早期分支，`TrieNode` 已缓存化简后的 `ConstBinding` 与 `assertions`，栈切换仅做 `O(块数 × 64)` 的 `HashMap` 指针恢复，零 `translate_exp`、零 `Z3_simplify`。同时 `fork_id`、`path_signature`、`fraction.halve()`、批次切分以及单测 `test_queries` 注入队列消费顺序与旧实现 100% 一致。
- **等价性与 Unknown/超时铁律**：
  - 严格双射等价：对任一叶 $k$，自由布尔文字 $\{\text{act}_u, \text{flag}_j\}$ 仅在蕴含式左部正出现；当假设 `flag_k = true` 时，令祖先链文字为真、其余文字全为假，与原 `from_checkpoint` 全量公式在所有程序符号上的模型集合完全一致。
  - **恒假快路与恒真上下文保留**：私有 `LeafHead` + `goal` 若存在任一经 `simplify()` 化简为 `false`，直接判 `Unsat`；若 `goal` 化简为 `true`，**仍须**检查前缀（`act_{u_k} ∧ H_k`）的可满足性，绝不把不可达前缀上的恒真守卫误判为 `Sat`。
  - **Unknown / 超时隔离与不丢叶**：若 Z3 返回 `Z3_L_UNDEF` 或触发 `Interrupted` 超时，**立即清空当前批次 `self.active = None`**（防止被中断的 Z3 内部状态污染同批后续叶），直接用原 `point_k.clone()` 构造诊断快照 `timeout_dump_from_checkpoint`，并将 `SmtResult::Error(Unknown | Timeout)` 原样交给 `publish_arm_errors`：探索默认 `Panic` 立即触发 `[PATH_LIMIT_PANIC]`，验证模式或裸 `Unknown` 置 `arm_error.1 = false` 并保留提交该错误叶，绝不当作 `Unsat` 丢弃。
  - 非 `Tactic::Default`（如 `Qfaufbv`/`Qffp`）回退：仍完整复用 `ErrorLeafCertifier` 的增量前缀 AST 翻译与 `Z3_simplify` 缓存，仅为单叶新建无增量污染的 `new_z3_solver` 直接装入 `anc(u_k)` 的已化简 `Ast` 执行单次检查。

---

### 问题 2：通用有序首个匹配循环折叠与基于活前沿引用的有界历史释放（P-F）

#### 2.1 问题 2(a)：通用有序首个匹配循环折叠（覆盖极性反转、嵌套分叉、寄存器写、版本化 RAM 写）

```mermaid
flowchart LR
    Entry["第 r 轮入口 round_base<br/>pc = root_branch<br/>继续守卫 A_r = Var(cont_r)<br/>空循环内记录前缀"] --> CutDAG["单轮切边 DAG 推演<br/>(内部分支 pc ≠ root_branch 不挂起回边)"]
    CutDAG --> Exits["本轮到达 R.join 集合<br/>round_exits (0..k_e)"]
    CutDAG --> Conts["本轮重访 root_branch 集合<br/>round_continues (0..k_c)"]
    CutDAG --> Errs["本轮错误叶<br/>在精确原守卫快照并排除"]
    Exits --> JP_E["JoinPlan 合并本轮退出 E_r<br/>定义本轮命中守卫 H_r"]
    JP_E --> Acc["有序首个匹配折叠进累计出口 X_r<br/>done_r = D_{r-1} ∨ H_r<br/>状态/寄存器/RAM 版本: Ite(D_{r-1}, X_{r-1}, E_r)"]
    Conts --> JP_C{"round_continues 非空?"}
    JP_C -- "是 (合并为 C_r)" --> Next["定义下一轮守卫 cont_{r+1} = define_const(g_{C,r})<br/>同步惰性初值至 original_base & C_r<br/>进入第 r+1 轮"]
    JP_C -- "否 (循环终止)" --> Fin["以累计出口并集 assert_region_exit<br/>在 R.join 交付最终合并帧/分组"]
```

- **核心突破 1：单轮切边双汇点模型（消除退出极性依赖、内部分叉挂起与 `End` 限制）**
  - **静态准入扩展（`ir/regions.rs`）**：对含回边区域 $R = (\text{branch\_pc}, \text{join}, \text{nodes})$，新增轻量判定 `is_header_dominated_loop`：在 $R.\text{nodes} \cup \{\text{branch\_pc}\}$ 子图中删去所有指向 `branch_pc` 的入边后若无环（即所有回边都回到循环头 `branch_pc`；若函数内存在不经 `branch_pc` 的内层子循环，内层子循环在自身头部独立递归折叠），且 `R.join` 允许为**任意 `RegionPoint::FunctionExit` 或 `RegionPoint::Instruction(join_pc)`**（不再要求 `instrs[join_pc]` 是 `Instr::End`！）。
  - **动态单轮边界（`region_merge.rs`）**：在 `RegionExecution` 增加 `active_loop_header: Option<(usize /* entry_depth */, usize /* branch_pc */, bool /* stepped */)>`。
    1. 轮起点从 `pc = root_branch` 出发，首步越过入口 `Jump` 后置 `stepped = true`。
    2. 循环体内的内部分支 `pc_inner != root_branch` **不再**触发 `try_region` 的 `pending_branch` 早退挂起：若其局部后支配点在切边图内（轮内菱形，如 `pmpMatchAddr` 内部分支），直接原位合并；若一侧直达 `R.join`、另一侧走向回边（轮内提前 `return`/`break`/`continue`），在单轮工作队列 `round_ready: ReadyFragments` 中分片推进。
    3. 每个片段在 `entry_depth` 处遇到 `R.join` 归入 `round_exits`；在 `stepped == true` 后重访 `pc == root_branch` 立即挂起归入 `round_continues`。因此**无论 `Jump` 真分支退出还是假分支退出（极性反转）、无论单轮有 0 个还是多个退出/继续分支（嵌套分叉）**，一轮结束时都精确收敛为 `(round_exits, round_continues)` 两个有限集合！
- **核心突破 2：有序首个匹配递推公式（每轮 $O(1)$ 共享定义）**
  - 本轮退出合并：`round_exits` 经 `JoinPlan::prepare` 合并为 $E_r$（若产生多兼容组则按组折入 `cumulative_exits: Vec<ExitSlot>`），命名本轮退出守卫 $H_r = \text{define\_const}(g_{E,r})$。
  - 累计退出折叠：由于每轮都在前序未退出域 $A_r$ 下执行，恒有 $D_{r-1} \land H_r \equiv \bot$。以 `done_{r-1}` 为选择条件执行 `prepare_state(done_{r-1}, &original_base, &X_{r-1}, &E_r)`，命名 $D_r = \text{define\_const}(\text{Var}(\text{done}_{r-1}) \lor \text{Var}(H_r))$。早匹配轮次因 $D_{r-1}=\top$ 严格优先保留其返回值、寄存器与内存后态；晚匹配轮次在 $D_{r-1}=\bot \land H_r=\top$ 取 $E_r$。每个被修改槽位每轮仅生成 1 个 `DefineConst(Ite(...))`，总定义规模严格 $O(N)$。
  - 下一轮继续守卫：`round_continues` 经 `JoinPlan::prepare` 合并为 $C_r$，直接命名 $A_{r+1} = \text{define\_const}(g_{C,r})$（而非简单的 $A_r \land \neg H_r$，从而精确扣除本轮死臂或错误叶域 $F_r$！），置 `C_r.guard = Some(Var(A_{r+1}))`。
- **核心突破 3：寄存器写与版本化 RAM 写的完整支持**
  - **解耦判定**：彻底拆开 `can_fold_round` 与 `can_compact_records`，开启历史压缩绝不再把写寄存器循环踢出折叠快路。
  - **惰性寄存器初值三方同步不变量**：当第 $r$ 轮在 `prepare_state` 中首次为未初始化寄存器 `reg` 调用 `merge_initial` 生成前态符号 $V_{\text{init}}(\text{reg})$ 时，立即同步写入 `original_base` 与 `C_r`（若 `C_r` 尚未初始化 `reg`），严防后续轮次为同一寄存器创建第二个自由前态符号！
  - **作用域化与版本化 RAM 写**：
    1. 将粗糙的全事务扫描 `solver.transaction_has_memory_writes()` 替换为作用域检查：父事务在进入循环前的 RAM 写与本循环无关，直接放行。
    2. 循环体内发生 `Event::WriteMem` 时，只要内存后端满足版本契约（`memory.ram_version().is_some()`，且 `speculative_ram_write` 已排除 `Custom`/`Constrained` 设备区重叠），允许逐轮折叠：继续帧携带最新数组版本 $M^{\text{cont}}_r$ 供下一轮读写，累计出口通过 `prepare_state` 生成版本选择定义 $M^{\text{acc}}_r = \text{define\_const}(\text{Ite}(\text{Var}(\text{done}_{r-1}), \text{Var}(M^{\text{acc}}_{r-1}), \text{Var}(M^{\text{exit}}_r)))$，并将 `ram_version` 纳入记录的 `value_symbols`；`transaction_events` 中的 `WriteMem`/`ReadMem` 保留各自轮次与分支守卫 $A_r \land g_{\text{local}}$，保证按任意具体求解模型投影时的读写字节值与事件序列与关闭合并完全一致。

#### 2.2 问题 2(b)：基于“活前沿仍引用什么”的已淘汰轮次历史有界释放

#### 活引用根集精确定义（在轮间边界 `solver.transaction_depth() == loop_savepoint_depth`）
进入循环前记录四个水位线：`(loop_record_start, loop_arm_start, loop_event_start, loop_sym_start)`。由于祖先保存点均早于循环入口、在途错误叶已在失败点冻结独立 `Arc<error_snapshot::Segment>` 快照、延后安全义务已将前序断言冻结进 `DefineConst(prefix)`，循环内部增量区间中唯一存活的引用根集严格为：
1. **活执行前沿 $\mathcal{F}_{\text{live}}$**：`cumulative_exits` $\cup$ `active_continuations`（标准情形仅 `[X_r, C_r]` 两个帧）所持有的 `vars/lets/regs/ram_version/guard/read_guards/region_arm` 及增量累加器。
2. **活延后安全义务 $\mathcal{O}_{\text{live}}$**：`deferred_assertions` 在本循环内登记的 `(prefix, bad)`、`exit_constraints` 与 `input_facts`。
3. **活可观察迹事件 $\mathcal{E}_{\text{live}}$**：`transaction_events[loop_event_start..]` 中至少对 $\mathcal{F}_{\text{live}}$ 中一个 `region_arm` 可见的非丢弃架构事件及其保护条件，以及仍生效的 `Def::Assert`。

#### 两层有界回收机制（彻底消除全部 $\Theta(N^2)$ 项）
1. **第一层：每轮必做的 $O(\Delta_r) = O(1)$ 边界剥离与重连**
   - **轮入口历史剥离 + `LoopRecordAccumulator`**：每轮 `round_base.region_merge_records` 直接克隆 `original_base.region_merge_records`（不用 `Range(0, start)` 切片，绝不保活旧段），使单轮执行只产生本轮新增的 $O(1)$ 条记录；`LoopRecordAccumulator` 仅吸收**本轮增量** `E_r.suffix(start)` 与 `C_r.suffix(start)`（修复旧 `compact_completed_loop_history` 每轮把退出与继续两侧累计载荷重复拼接导致 $\Theta(N^2)$ 重复项与 $\Theta(N^3)$ 拷贝的缺陷），循环收尾时一次性组装汇总根记录，循环期间 `exit_ids` 恒为空或单元素。
   - **本轮死事件即时截断 + 规范逻辑臂 $O(1)$ 归并**：对本轮区间 `round_event_start..` 中对所有 $\mathcal{F}_{\text{live}}$ 均不可见的非 SMT 事件立即物理移除；将历史逻辑臂归并为由可见性位掩码 $\sigma \subseteq \{0..\!K\!-\!1\}$ 索引的规范载体臂（标准双前沿 $K=2$ 最多 3 个载体臂：`ExitOnly`、`ContOnly`、`SharedBoth`），每轮仅重连载体映射，淘汰轮内的临时 `Arm` 节点。
2. **第二层：几何水位线触发的循环区间标记清扫 GC（均摊 $O(1)$/轮，总计 $O(N)$）**
   - **触发条件**：为防止“每轮重扫 $\Theta(r)$ 条真实活事件”反过来退化为 $\Theta(N^2)$，仅当本循环自上次清扫以来的新增事件数 `uncompacted_events >= max(256, live_loop_events_after_last_gc)`（以及循环退出时）触发一次循环区间标记清扫：
     1. 先调用 `invalidate_error_snapshot(loop_event_start)` 截断快照块弱缓存（已生成错误叶持有强 `Arc` 不受影响）。
     2. 计算 `loop_event_start..` 每个事件的活前沿可见性掩码 $\sigma(j)$：物理删除 $\sigma(j) = \emptyset$ 的所有非 SMT 事件及残留 `discarded` 的孤立 `ReadReg`；对同一 `(reg, accessor, occurrence, value, \sigma)` 的重复 `ReadReg` 归并到最早合法位置并共享其析取守卫定义。
     3. 从 $(\mathcal{F}_{\text{live}} \cup \mathcal{O}_{\text{live}} \cup \mathcal{E}_{\text{live}})$ 出发反向标记 `sym >= loop_sym_start` 的可达符号闭包：物理删除 `loop_event_start..` 中所有未被任何活根传递引用的死局部 `DefineConst` / `DeclareConst` / `DeclareFun`（例如已完成轮次中未进入返回值或断言的临时算术符号），同步释放 `solver.decls` 中对应的 `ConstBinding`（归还 Z3 AST 引用计数）、清理 `declaration_undo[loop_undo_start..]` 中对应的纯新增条目，并同步刷新 `finite_prefix`。
     4. 将 `logical_arms.arms` 截断回 `loop_arm_start` 并重建 $\le \min(2^K-1, |\mathcal{E}_{\text{live}}|)$ 个规范逻辑臂。

---

## 与现有代码接口清单（将在文档中逐项给出精确签名与行号对接）

| 模块/文件 | 涉及问题 | 对接点与接口职责 |
| --- | --- | --- |
| [path_merge.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config/path_merge.rs) / [region_options.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config/region_options.rs) / CLI | 1 & 2 | 新增默认 `false` 的三个 TOML 字段与对应 CLI 标志，冻结进 `RegionOptions` |
| `isla/isla-lib/src/smt/error_certifier.rs`（新模块设计） | 问题 1 | `ErrorLeafCertifier<'ctx, B>`、`ErrorLeafPrefixTrie`、`ArmErrorBatch<'ctx>` |
| [deferred_assertions.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/deferred_assertions.rs#L260-L276) / [query.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/query.rs#L82-L162) | 问题 1 | 开关开启时由 `publish_arm_errors` 走增量认证入口；保留原 `check_arm_error` 作对照与回退 |
| [regions.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/ir/regions.rs#L700-L774) | 问题 2a | 循环头支配回边识别 `is_header_dominated_loop`，放开任意指令 `join` 的逐轮折叠准入 |
| [region_merge.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs#L594-L611) & [#L1740-L2225](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs#L1740-L2225) | 问题 2a/2b | 单轮切边双汇点调度、通用有序首个匹配折叠、`LoopRecordAccumulator`、惰性初值跨轮同步 |
| [region_engine.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs#L240-L280) & [#L532-L569](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_engine.rs#L532-L569) | 问题 2a | 多退出组按序兼容匹配折入、`ram_version` 纳入记录 `value_symbols` |
| [logical_arm.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/logical_arm.rs) / [transaction.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/smt/transaction.rs) | 问题 2a/2b | 作用域化 `transaction_has_memory_writes_since(start)`、循环区间活根标记清扫与规范逻辑臂压缩 |

---

## 验证与交付计划（Verification Plan）

1. **只读合规与静态核查（执行写出后）**：
   - 核对 `git status` 仅新增 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-algo-1.md` 一个文件，`isla/`、`sail-riscv/` 及其他文件零改动，全程不执行 `cargo`。
   - 核对 `carbon-algo-1.md` 覆盖简报要求的全部七要素（数据结构、核心步骤、不变量、复杂度、边界、反例风险、与现有代码的接口）、全部硬性约束、仓库相对路径规范与 `TRANSLATOR.md` 术语。
2. **供后续实施阶段（Codex）直接执行的验证矩阵设计（写入 `carbon-algo-1.md`）**：
   - **问题 1 等价与性能检验**：同输入逐叶对比旧 `check_arm_error` 与新增量认证器在 `Sat`/`Unsat`/`Unknown`/`Timeout`/`no_smt`/`Flat`/`Recursive`/回滚槽位复用/`guard_transaction_events` 改写/`mark_bitvector`/跨批边界下的一致性；全符号 LOAD T32 短探针测量回放栈占比与每叶均摊 `Z3_simplify` 次数。
   - **问题 2 等价与有界性检验**：针对退出极性反转、单轮多出口/内嵌菱形、写寄存器（含惰性初值单侧写）、版本化 RAM 写（跨轮写后读与提前退出隔离）构造 N=0/1/2/4/16/64 夹具，用 `equivalent_paths` 与关闭合并对照正常/错误可达域、返回值、寄存器后态、RAM 字节与带守卫访存迹；验证 `MergeHistory`、`exit_ids`、`LogicalArms`、死局部符号及单轮折叠耗时均不出现二次增长，最后用 PMP=2 / LOAD `--check-samples` 语义签收。
