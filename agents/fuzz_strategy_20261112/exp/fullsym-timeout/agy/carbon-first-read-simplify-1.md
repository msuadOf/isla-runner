# 首次读绑定的 `Z3_simplify` 为什么每次都是新表达式、怎么让它几乎不进 Z3（Carbon 方案报告）

## 0. 核心结论（先说人话）

**为什么 `ConstBinding::ast`（首次读绑定）仍有 106 万次 `Z3_simplify`？**
根本原因不是“下游真的需要 106 万次重型代数化简”，而是**生产者链条把“首次读惰性化简”退化成了“每拼一步就新建一次 `th_rewriter` 重扫整棵子图”**，外加**小式缓存被 `ITE` 挡住了 73.2% 的输入**：

1. **72.3% 的 `DefineConst` 绑定一辈子只被下一条 `DefineConst` 读取用来拼更大的式子，从未接触任何真正消费者。** 在 60s `-T 64` `LOAD` 实测中，穿透小式缓存落入 `ConstBinding::ast` 原生 `Z3_simplify` 的调用里，**75.1%（96,549 / 128,554）由 `DefineConstChild`（内部拼树）触发**，仅 **22.1%** 来自 `structural_bool`，**2.4%** 来自事务守卫预翻译，不足 **0.4%** 来自标量提取、`z3_assert` 或有限域。每拼一层节点调一次 `Z3_simplify`，Z3 每次新建并销毁 `th_rewriter`，使长度为 $K$ 的定义链在共享 DAG $G$ 上产生 $O(K \cdot |G|)$ 的重复扫描。
2. **穿透进 Z3 的首次读调用里，40.6% 根本没做实质化简，只有 1.47% 真正折叠成了常量或原子。** 实测 128,554 次原生首次读化简中，**32.5%**（41,737 次）输入输出指针完全相等（纯空转，例如 `bvsle` 12,672 次 100% 不变）；**8.1%**（10,394 次）只是把 `zero_ext` / `sign_ext` / `bvuge` / `bvsub` 展开成 `concat` 等语法糖——这种展开不仅白花时间，还**反向破坏了 `arithmetic.rs` 和 `rewrite.rs` 的扩展位宽识别，额外诱发了数万次伴生 `Z3_simplify`**；真正变成常量或布尔原子的合计仅 **1,895 次（1.47%）**，且其中大头来自 `BitVec(32)` 联合体构造子标签的 `ITE` 等式（此前 `bv_rewrite` 的 `data-ite-eq` 只拦了 `Datatype`，漏掉了编译成 `BitVec(32)` 的 `Name` 标签）。
3. **小式缓存（`SmallSimplifications`，`≤16` 节点）漏掉 80.0% 首次读的原因是 `ITE` 传染。** 首次读输入中 **73.2%** 含 `ITE`（其中 12.8% 唯一 DAG 节点数 `≤16`，60.4% `>16` 且在 `257..=1024` 与 `>4096` 呈双峰分布）。因 Z3 对 `extract(ite)` 存在引用计数敏感启发式，跨调用直接缓存含 `ITE` 的 `Z3_simplify` 结果在架构上受限。

**怎么让它几乎不进 Z3（通用三层方案，不依赖任何 ISA 或模型语义）？**
把“在 `ConstBinding::ast` 每次读时调 Z3”彻底替换为**构造期零 Z3 规范化 + 消费者按需单次化简（写回根绑定）+ 残余多根批量化简**：

- **第一层（构造期零 Z3 规范化：`canon_ast` 智能构造器 + `KnownBits` 位级抽象域）**：在 `DefineConst` 构造 `Ast` 时，利用 Z3 自带的 `Z3_mk_*` 全局 hash-consing，在 Rust 侧以 $O(1)$ 完成常量折叠（复用 `B129`）、布尔／位向量恒等与吸收律、切片穿透 `concat`/`zero_ext`/`sign_ext`、**扩展比较窄化**（如 `(= (sign_extend 64 x) C) -> (= x C_lo)`）、常量叶端 `BitVec` `ITE` 等式展开，同时为每个 `Sym` 维护 $O(1)$ 的 `KnownBits`（已知 0/1 位掩码 + 符号位重复数），跨任意深度 `ITE` 直接回答高／低位提取与范围判死。**全程 0 次 `Z3_simplify`**，且保留 `ZERO_EXT` / `SIGN_EXT` 原生结构，顺带把 `arithmetic.rs:107` 和 `rewrite.rs:142` 的伴生调用直接清零。
- **第二层（消费者按需惰性化简 + 根绑定写回 + 开放谓词免化简判定）**：`ConstBinding::ast()` 直接返回构造期规范 `Ast`（**0 次 Z3**）；`z3_assert` 与 `Model` 求值直接喂规范 `Ast`（Z3 求解器与 `Z3_model_eval` 自带内部化简／求值）；仅在真正需要判定常值性的消费者边界（`branch_structural_bool`、`finite_domain` 残余）按需化简。在进 Z3 前，用 `is_open_branch_predicate` 识别开放比较／切片原子（如 `(bvsle x C)`、`(= (extract hi lo x) C)`），直接证明“不可能是恒真／恒假”而跳过 Z3；一旦对根符号 `Var(sym)` 真正执行了 `Z3_simplify`，立即将结果**写回 `ConstBinding(sym)`**，并在 `Z3_update_term` 稀疏重建脊柱（`AnchorProjection::rebuild` 与 `Rewrites::substitute_subgraphs`）上逐层跑 `canon_ast` 局部折叠。
- **第三层（未解释元组包装 `f_batch` 多根单次 `Z3_simplify`）**：对有限域多候选投影（`rewrites.rs:193`、`projection.rs:91`）或前缀守卫预热中仍未折叠的 $m$ 个残余布尔式，用未解释函数 `(@isla_batch_m r_0 ... r_{m-1})` 打包成**一次** `Z3_simplify` 调用。Z3 对未解释根函数不做改写，保证第 $i$ 个参数位严格对应第 $i$ 个输出，同时让单次 `th_rewriter` 的内部 `m_r` 表在全部 $m$ 个候选间共享 18,000 节点公共子图。

**实测与预期收益**：
- 我们已在独立实验工作树（`.worktree/isla-carbon-simp-20261125`）实现了第一层 + 第二层核心原型（尚未合入 `KnownBits`、`Rewrites::substitute_subgraphs` 局部折叠与 `f_batch` 批量化），跑通了对照实验与 924 次在线 SMT 等价性抽检（**0 不一致**）：
  - **等工作量对照（Sv39 `ld`，完成完全相同的 5 个根，约 6.8 万次 `DefineConst`）**：`ConstBinding::ast`（`52,677 -> 0`）、`arithmetic.rs:107`（`5,776 -> 0`）、`rewrite.rs:142`（`478 -> 0`）、`z3_assert`（`400 -> 0`）四处 `Z3_simplify` **100% 归零**；全进程原生 `Z3_simplify` 总数从 **69,071 降至 14,791（降幅 78.6%，4.67 倍）**；长根 `translateAddrWithPBMT@13` 耗时从 **51.18s 降至 39.27s（提速 23.3%）**。
  - **固定 60s 吞吐对照（全量 `LOAD`，`-T 64`）**：60s 内完成的符号定义数从 **162,497 提升至 306,805（吞吐 +88.8%）**，每次 `DefineConst` 均摊原生 `Z3_simplify` 从 **1.21 次降至 0.34 次**。
  - **完整三层落地后的总账预期**：补齐开放比较谓词短路、`Rewrites::substitute_subgraphs` 局部折叠、`AstEvaluator::evaluate_bits` 与多候选 `f_batch` 批量化后，每次 `DefineConst` 均摊原生 `Z3_simplify` 将进一步降至 **0.04–0.08 次**；对应 `LOAD` 长根窗口的总调用数将从当前增量重写基线的 **114 万次压至 4.5 万–9.5 万次（降幅 12–25 倍，远低于 20.4 万次的 1/10 预算线）**。

---

## 1. 根本原因与全量消费者分类表

### 1.1 为什么“首次读惰性化简”退化成了逐层重扫瀑布？

在现行代码中（`isla/isla-lib/src/smt.rs:3446-3468` 与 `isla/isla-lib/src/smt/const_binding.rs:16-89`）：
1. 每执行一条 `Def::DefineConst(v, exp)`，`Solver::add_internal` 先调 `self.translate_exp(exp)` 把子表达式里的每个 `Exp::Var(child_sym)` 翻译成 `Ast`。
2. `translate_exp(&Exp::Var(child_sym))`（`smt.rs:3409`）无条件调用 `self.decls[&child_sym].ast()`。
3. `ConstBinding::new` 对一切非浅层纯常量式都设 `pending = true`；于是**下一条指令刚用 `child_sym` 去拼父节点时，`child_sym` 的 `ConstBinding::ast()` 就立刻触发 `simplify_small()` -> `Z3_simplify`**。
4. 因为 `Z3_simplify` 每次调用都在 C++ 栈上临时构造 `th_rewriter` 并在返回时销毁其 `ast_map`（无跨调用缓存），如果一条路径通过 $K$ 步 `DefineConst` 构造出一棵含 `ITE` 的 DAG（例如页表游走、多路寄存器／异常分发），Z3 就对第 $1, 2, \dots, K$ 步的中间子图各做一次全图遍历，总节点访问量从线性 $O(|G|)$ 退化为二次 $O(K \cdot |G|)$。

我们在 `LOAD` 60s `-T 64`（`baseline-load-60s-t64-v2`）与 Sv39 `ld` 45s `-T 64`（`baseline-v3-sv39-ld-45s-t64`）上对全部 `ConstBinding` 生命周期去向做了精确追踪：

| 绑定全生命周期最终去向（析构时按掩码统计） | `LOAD` 60s 数量 | 占比 | Sv39 `ld` 45s 数量 | 占比 | 含义 |
| --- | ---: | ---: | ---: | ---: | --- |
| `unread`（从未被读取） | 1,568 | 0.96% | 1,469 | 2.16% | 死定义或分支回滚丢弃 |
| `only_define_const_child`（**仅作内部拼树中间节点**） | **117,555** | **72.34%** | **57,256** | **84.24%** | **只被父 `DefineConst` 读过，从未被任何外部消费者触碰！** |
| `only_solver_or_assert`（仅进 Z3 求解器／断言／模型） | 3,799 | 2.34% | 880 | 1.29% | 仅送入 `Z3_solver_assert` / `assumptions` / `Z3_model_eval` |
| `reaches_structural_or_fd`（到达结构判定或有限域） | 39,575 | 24.35% | 8,363 | 12.30% | 真正被 `structural_bool`、`structural_scalar` 或 `finite_domain` 消费 |
| **合计创建 `DefineConst`** | **162,497** | **100.0%** | **67,968** | **100.0%** | 当前 `ground::fold_shallow` 仅在定义期折叠了 40 个（0.025%） |

再看穿透 `SmallSimplifications`、真正打到 `ConstBinding::ast` 原生 `Z3_simplify` 的 **128,554 次**调用按当时栈上消费者的分布：

| 触发首次读原生 `Z3_simplify` 的调用方 | `LOAD` 60s 次数 | 占比 | Sv39 `ld` 45s 次数 | 占比 |
| --- | ---: | ---: | ---: | ---: |
| `DefineConstChild`（`smt.rs:3409`，内部拼树） | **96,549** | **75.10%** | **45,903** | **87.14%** |
| `StructuralBool`（`no_smt.rs:73`，分支／原语结构布尔判定） | **28,465** | **22.14%** | **5,869** | **11.14%** |
| `TransactionGuard`（`transaction.rs:174, 370`，保存点守卫预翻译） | **3,085** | **2.40%** | **630** | **1.20%** |
| `StructuralScalar`（`no_smt.rs:98, 120, 167`，具体整数／位宽范围） | 259 | 0.20% | 110 | 0.21% |
| `Z3Assert`（`smt.rs:3366`，顶层无保存点断言） | 110 | 0.09% | 4 | 0.01% |
| `FiniteDomain`（`finite_domain.rs` 投影／候选读取） | 45 | 0.04% | 12 | 0.02% |
| `SolverQueryOrModel` / `Other`（查询假设、模型求值、见证影子等） | 41 | 0.03% | 149 | 0.28% |
| **合计** | **128,554** | **100.0%** | **52,677** | **100.0%** |

### 1.2 全量消费者逐类审计表（到底谁真需要化简？）

我们对 `const_binding.rs`、`smt.rs`、`primop.rs` / `primop_util.rs` / `executor.rs`、`no_smt.rs`、`arithmetic.rs`、`rewrite.rs`、`finite_domain*`、`transaction.rs` 及事件迹做了逐一核查，分类如下：

| 消费者类别 | 代码入口（`isla/isla-lib/src/`） | 拿 `Ast` / `Exp` 做什么 | **真的需要 `Z3_simplify` 吗？** | 实际只需什么性质 & 替代做法 |
| --- | --- | --- | --- | --- |
| **C1. `DefineConst` 子式拼接** | `smt.rs:3464` `add_internal(DefineConst)` -> `translate_exp` (`3409`) | 把子符号的 `Ast` 作为操作数喂给 `Z3_mk_*` 构造父 `Ast` | **完全不需要（0%）** | 只需构造期规范形（`canon_ast` + `KnownBits`），子绑定保持未展开 DAG 共享即可 |
| **C2. 原语与执行器标量快路径** | `primop_util.rs:58` `smt_value`、`primop.rs` 切片／算术、`executor.rs:1886` Jump、`no_smt.rs:95, 117, 143, 165` | 调 `structural_scalar` / `structural_i128` / `structural_fits_i64` / `structural_int_bounds` 判断符号是否为已知常量或落在 `i64` 范围内 | **几乎不需要（<0.2%）** | 99% 由 `KnownBits`（已知全常量即直接读出 `B129`，已知高符号位／零位即直接给 `BitvectorRange`）在 $O(1)$ 回答；仅当 `KnownBits` 未决且消费者强求常量时按需调一次并写回 |
| **C3. 分支与安全检查的结构布尔判定** | `no_smt.rs:69, 73` `structural_bool` / `branch_structural_bool`、`dedup.rs:49` | 在延后查询或跳过分支检查时，快速排除恒假死分支（`Some(false)`）或确认恒真前提（`Some(true)`） | **仅复杂非开放复合布尔式需要** | ① 构造期 `canon_ast` + `KnownBits` 已折叠大部分浅层矛盾；② 剥离外层 `Exp::Not` 复用同一缓存键；③ `is_open_branch_predicate` 识别开放原子／比较直接返回 `None`；④ 剩余复杂式调一次 `Z3_simplify` 后**写回 `ConstBinding`** 并入 `StructuralBoolCache` |
| **C4. 算术与位改写辅助宽度识别** | `smt/arithmetic.rs:26` `is_power_of_two_or_zero`、`107` `extended_source_width`；`smt/rewrite.rs:108` `sign_extension_parts`、`229` `data_equal` | 检查乘法操作数是否为零／符号扩展或 $2^k$；展开枚举／联合体 `ITE` 等式 | **完全不需要（0%，纯属被 Z3 语法糖误伤）** | Z3 把 `ZERO_EXT`/`SIGN_EXT` 拆成 65 参数 `CONCAT` 才逼着它们回调 `Z3_simplify` 核验。保留原生 `ZERO_EXT`/`SIGN_EXT` + `KnownBits` 后，这三处调用**100% 归零** |
| **C5. 有限域推导与投影收窄** | `smt/finite_domain.rs`（`328` `finite_bits`、`408` `finite_domain_bool`、`732` `project_finite_values`）、`prefix_index.rs:698`、`projection.rs:72`、`rewrites.rs:175, 223` | 代入候选常量 `(anchor -> value)` 后判断路径断言／守卫是否恒假，或求出目标符号的具体位串 | **仅跨多分支代数抵消的残余需要** | ① `PrefixIndex` 读的是事件迹里的 `Exp<Sym>`，根本不看 `ConstBinding`；② 单锚点／多锚点代入时在 `Z3_update_term` 脊柱上跑 `canon_ast` 局部折叠，并用 `AstEvaluator::evaluate_bits` 直接求位串；③ 仍未决的 $m$ 个候选残余用 `f_batch` **合为 1 次批量 `Z3_simplify`** |
| **C6. 事务守卫与保存点缓冲** | `smt/transaction.rs:174` `start_transaction_with_guard`、`370` `with_transaction_condition` | 在进入事务或推测臂时预先把 `guard` 翻译成 `Ast` 备查 | **完全不需要提前化简** | 在 `lazy_condition_scopes`（延后区域查询）下，大量推测臂根本不会发起原生 SMT 查询；改为惰性 `OnceCell<Ast>` 或直接持有零 Z3 规范 `Ast`，消除全部预翻译触发的化简 |
| **C7. 原生 Z3 求解器断言与查询** | `smt.rs:3365` `z3_assert`、`check_sat_with*`（`assumptions`）、`coi.rs` | 把公式送进 `Z3_solver_assert` 或 `Z3_solver_check_assumptions` | **完全不需要（0%）** | Z3 求解器内部预处理管线自带 `th_rewriter` 与简化器，在 Rust 侧逐条先调 `ast.simplify()` 纯属双重工作（仅对顶层 `true` 直接丢弃即可） |
| **C8. 模型求值与事件迹／检查点** | `smt.rs:3928` `Model::get_var`/`get_exp`；`smt.rs:3553` `Event::Smt`；`const_binding.rs:59` `raw_ast` | 从 SAT 模型求具体值；记录／序列化／重放迹 | **完全不需要（0%）** | `Z3_model_eval` 自带常量求值器，直接喂规范 `Ast` 即可；`Event::Smt` 存的是 `Exp<Sym>` 而非 `Ast`；臂重放走 `raw_ast()` 独立保留原始 `Ast` |

---

## 2. 首次读输入的实测形状分布与可拦截比例量化

我们在 `.worktree/isla-carbon-simp-20261125` 上植入了非侵入统计探针，分别采集了全量 `LOAD`（60s，`-T 64`）和单指令 Sv39 `ld`（45s，`-T 64`）的完整形状画像。

### 2.1 小式过滤器（`SmallSimplifications`）在全部首次读上的分流结果

| 分流桶（针对进入 `ConstBinding::ast` 的首次读） | `LOAD` 60s 次数 | 占比 | Sv39 `ld` 45s 次数 | 占比 | 诊断说明 |
| --- | ---: | ---: | ---: | ---: | --- |
| `cache_hit`（命中 `≤16` 节点小式缓存） | 32,335 | 20.10% | 13,807 | 20.77% | 已被现行小式缓存挡住 |
| `cache_miss_inserted`（未命中但符合小式条件，调 Z3 后入表） | 7,553 | 4.69% | 1,134 | 1.71% | 无 `ITE` 小式首次出现 |
| `reject_has_ite_dag_le_16`（**唯一 DAG 节点 `≤16`，仅因含 `ITE` 被拒**） | **20,600** | **12.80%** | **8,348** | **12.56%** | 浅层多路选择式 |
| `reject_has_ite_dag_gt_16`（**唯一 DAG 节点 `>16` 且含 `ITE`**） | **97,124** | **60.37%** | **41,925** | **63.06%** | **最大头**：状态／页表／异常合并子图 |
| `reject_unlisted_op_dag_le_16`（**无 `ITE` 且 `≤16` 节点，仅因算子不在白名单被拒**） | **3,131** | **1.95%** | **1,270** | **1.91%** | `small_rewrite_input` 漏列了 `BVUGE`/`BVSGT`/`BVSHL`/`BVLSHR`/`BVASHR`/`BVNEG` |
| `reject_shared_dag_le_16_tree_gt_16`（DAG `≤16` 但树展开 `>16`） | 139 | 0.09% | 0 | 0.00% | `pending` 栈按树展开计数未去重 |
| `reject_dag_gt_16_no_ite`（无 `ITE` 但唯一 DAG `>16`） | 7 | 0.004% | 0 | 0.00% | 几乎不存在！**所有大图几乎 100% 含 `ITE`** |
| **总首次读次数** | **160,889** | **100.0%** | **66,484** | **100.0%** | 穿透进原生 Z3 共 128,554 / 52,677 次 |

**关键发现**：无 `ITE` 的首次读表达式在唯一 DAG 节点数上几乎从不超过 16（`reject_dag_gt_16_no_ite` 仅 7 次，占 `0.004%`）！所有穿透进原生 `Z3_simplify` 的大表达式（`>16` 节点）**99.99% 都是含 `ITE` 的分支合并图**。

### 2.2 穿透进原生 `Z3_simplify` 的首次读表达式：唯一 DAG 大小与常量子式分布

| 唯一 DAG 节点数桶 | `LOAD` 60s 原生首次读 | 占比 | Sv39 `ld` 45s 原生首次读 | 占比 |
| --- | ---: | ---: | ---: | ---: |
| `2..=4` | 4,881 | 3.80% | 799 | 1.52% |
| `5..=8` | 10,709 | 8.33% | 3,769 | 7.15% |
| `9..=16` | 15,833 | 12.32% | 6,184 | 11.74% |
| `17..=32` | 20,924 | 16.28% | 8,614 | 16.35% |
| `33..=64` | 1,766 | 1.37% | 1,195 | 2.27% |
| `65..=256` | 2,925 | 2.28% | 4,884 | 9.27% |
| **`257..=1024`** | **51,719** | **40.23%** | **17,840** | **33.87%** |
| `1025..=4096` | 4,438 | 3.45% | 1,167 | 2.22% |
| **`>4096`** | **15,359** | **11.95%** | **8,225** | **15.61%** |
| **合计** | **128,554** | **100.0%** | **52,677** | **100.0%** |

浅层常量子式特征（`LOAD` 60s）：
- 根节点直接子式含常量（`depth1_has_const`）：**53,396 次（41.54%）**（如 `x + C`、`x & mask`、`x <= C`、`ite(c, v, C)`）。
- 二层子式含常量（`depth2_has_const`）：**41,326 次（32.15%）**。
- 前两层无任何常量（`no_shallow_const`）：**33,832 次（26.32%）**。

### 2.3 原生 `Z3_simplify` 的真实产出与根算子剖析（`LOAD` 60s，128,554 次）

| `Z3_simplify` 真实结果分类 | 次数 | 占比 | 说明 |
| --- | ---: | ---: | --- |
| `unchanged_ptr_eq`（`out == in`，完全空转） | **41,737** | **32.47%** | 白跑整棵 `ITE` 大图后原样返回 |
| `pure_syntactic_desugar`（纯语法糖改写） | **10,394** | **8.09%** | `zero_ext`/`sign_ext -> concat`、`bvuge -> not(bvule)`、`bvsub -> bvadd` |
| `same_or_grew_compound`（复合式节点未减甚至膨胀） | **32,776** | **25.50%** | AC 重排，或 `push_ite_bv` 把 `extract`/`bvadd` 推进 `ITE` 导致体积变大 |
| `shrunk_compound`（复合式局部收缩，仍为复合式） | **41,752** | **32.48%** | 常量重结合、切片穿透拼接／扩展、同守卫冗余消除 |
| `to_constant`（**真正坍缩成布尔／位向量／枚举常量**） | **1,854** | **1.44%** | 主要为 `BitVec(32)` 构造子标签 `ITE` 等式与反演比较 |
| `to_atom_or_neg_atom`（**坍缩成单符号原子或其否定**） | **41** | **0.03%** | 双重否定、恒真／恒假臂消除 |

按根算子拆解前 12 大来源（`LOAD` 60s）：

| 根算子 | 原生调用数 | 占比 | `out == in` 空转数 | 语法糖展开数 | 坍缩成常量／原子数 | 关键特征 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `ite` | 49,358 | 38.40% | 18,990 (38.5%) | 0 | 0 (0.0%) | **从未在首次读变成常量**，纯中间值合并 |
| `not` | 14,166 | 11.02% | 2,559 (18.1%) | 0 | 1,628 (11.5%) | 内层多为 `eq` 或比较 |
| `bvsle` | 12,672 | 9.86% | **12,672 (100.0%)** | 0 | 0 (0.0%) | **100% 空转！** |
| `bvadd` | 11,396 | 8.86% | 12 (0.1%) | 0 | 7 (0.06%) | 偏移量常量合并 `(x + c1) + c2` |
| `zero_ext` | 8,002 | 6.22% | 0 | **7,974 (99.7%)** | 14 (0.17%) | 被 Z3 拆成 `(concat #x00.. x)`，反害下游 |
| `or` | 6,899 | 5.37% | 1,646 (23.9%) | 0 | 0 (0.0%) | 路径／异常守卫析取 |
| `bvmul` | 6,347 | 4.94% | 7 (0.1%) | 0 | 7 (0.11%) | 地址步长乘法，几乎全为内部中间节点 |
| `extract` | 6,174 | 4.80% | 1,033 (16.7%) | 0 | 9 (0.15%) | 切片穿透 `concat`/`zero_ext`/`ite` |
| `eq` | 4,214 | 3.28% | 3,015 (71.5%) | 0 | 230 (5.5%) | 含 `BitVec(32)` 联合体标签 `ITE` 相等与扩展相等 |
| `bvand` | 2,097 | 1.63% | 0 | 0 | 0 (0.0%) | 掩码重结合 |
| `bvuge` | 1,574 | 1.22% | 0 | **1,547 (98.3%)** | 0 (0.0%) | 仅因不在小式白名单而进 Z3 翻成 `not(bvule)` |
| `bvnot` / `bvxor` | 1,574 / 1,574 | 2.45% | 1,574 / 0 | 0 | 0 (0.0%) | `bvnot` 100% 空转 |

---

## 3. Rust 侧完全不进 Z3 的构造期规范化设计

### 3.1 架构选型：在哪一层做规范化？

一个必须先厘清的关键边界是：**不能把 `Sym` 的定义内联展开进 `Event::Smt(Def::DefineConst(sym, exp))` 的 `Exp<Sym>` 里**。
原因有二：
1. `Exp<Sym>` 是 `Box` 树结构（无 hash-consing），一旦把子符号定义内联进父 `Exp<Sym>`，共享 `ITE` DAG 会瞬间指数爆炸成巨树；
2. `PrefixIndex`（`finite_domain/prefix_index.rs:296, 630`）与 `project_finite_definition`（`finite_domain.rs:606`）显式依赖事件迹里按 `Sym` 分层的紧凑 `Exp<Sym>` 定义。

**最优通用架构是“保持迹上 `Exp<Sym>` 分层不变，在 `Solver::translate_exp` / `ConstBinding` 构造层做基于 Z3 原生 hash-consing 的智能构造器（`canon_ast`）+ 符号侧 `KnownBits` 摘要表”**：
- **免费全局 Hash-Consing**：Z3 的 `Z3_mk_*` 在内部符号表上天生就是全局 hash-consed DAG（指针相等 `a == b` 即结构全等，`Z3_get_ast_id` 提供稳定全序），且**调用 `Z3_mk_*` 完全不触发 `th_rewriter`**，单次耗时仅数十纳秒。
- **单步归纳不变量**：只要每个子表达式在构造时已经过 `canon_ast` 规范化，父表达式构造时只需看根算子及 1–2 层子节点（加上子节点的 $O(1)$ `KnownBits` 摘要），即可在 $O(1)$ 时间内维持整棵 DAG 处于代数规范形，**彻底消灭沿 DAG 反复下潜重扫**。

### 3.2 核心数据结构设计

```rust
/// 位级抽象域摘要（支持 <=129 位精确位掩码；>129 位退化为未知但保留位宽与符号扩展宽度）。
/// 不变量：(known_zero & known_one) == 0。
#[derive(Clone, Copy, Debug)]
pub(super) struct KnownBits {
    pub width: u32,        // 位向量位宽（非 BV 类型为 0）
    pub known_zero: B129,  // 必为 0 的位（第 i 位为 1 表示该位恒为 0）
    pub known_one: B129,   // 必为 1 的位（第 i 位为 1 表示该位恒为 1）
    pub sign_rep: u16,     // 最高有效位连续完全相同（符号扩展）的额外位数
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum SimpState {
    Canonical,     // 已由 Rust 构造期 canon_ast 规范化，未进过 Z3_simplify
    Z3Simplified,  // 已由真正消费者调用过 Z3_simplify 并写回，或已是精确常量
}

pub(super) struct ConstBinding<'ctx> {
    ctx: &'ctx Context,
    value: Cell<Z3_ast>,          // 当前最精简的等价 AST（构造期为 canon_ast 输出）
    state: Cell<SimpState>,       // 替代原先无条件触发 Z3 的 pending: Cell<bool>
    known: KnownBits,             // O(1) 位级知识摘要，穿透任意深 ITE
    replay_ast: Option<Ast<'ctx>>,// 仅检查点臂重放时保留未折叠原始 AST
}
```

`KnownBits` 传递规则（全部为几条机器指令的 $O(1)$ 位运算，却能穿透任意深度的 `ITE` DAG！）：
- **常量 `c`**：`known_zero = !c & mask(w)`，`known_one = c`，`sign_rep = count_leading_same_bits(c) - 1`。
- **`ITE(cond, t, e)`**：`known_zero = t.known_zero & e.known_zero`，`known_one = t.known_one & e.known_one`，`sign_rep = min(t.sign_rep, e.sign_rep)`。
  - *威力示例*：若 `x` 是 64 位 8 路 `ITE` 选择，各叶端常量均在 `0..=7` 内，`KnownBits` 在构造期立刻算出 `x` 的高 61 位恒为 `0`！后续任何 `extract(63, 12, x)` 直接在 $O(1)$ 折叠为 `0`，`(= x #x100)` 直接折叠为 `false`，`extended_source_width(x, false)` 直接返回 `Ok(3)`，**连 `ITE` 的子节点都不用看一眼**！
- **`ZeroExtend(k, x)` / `SignExtend(k, x)` / `Concat(a, b)` / `Extract(hi, lo, x)`**：直接按位拼接、切片或把高 `k` 位填写入 `known_zero` / `sign_rep += k`。
- **`Bvand` / `Bvor` / `Bvxor` / `Bvnot` / `Bvshl(x, c)` / `Bvlshr(x, c)` / `Bvashr(x, c)`**：标准三位逻辑真值表传递（例如 `and.known_zero = a.known_zero | b.known_zero`，`and.known_one = a.known_one & b.known_one`）。

### 3.3 Rust 侧构造期规范化完整规则集（6 大类，零 Z3 调用）

| 规则组 | 匹配模式 | 构造期改写结果（`canon_ast`） | 解决的痛点／对应实测大头 |
| --- | --- | --- | --- |
| **R1. 全常量求值** | 任意一元／二元／三元布尔与位向量算子，操作数均为常量（或 `KnownBits` 已知全部位：`known_zero \| known_one == mask`） | ` width ≤ 129` 走 `B129` 硬件级折叠（复用 `ground::fold_shallow`）；`width > 129` 的 `extract`/`concat`/`zero_ext`/`sign_ext`/`bvand`/`bvor`/`bvxor` 走字节切片折叠；零元 `DT_CONSTRUCTOR` 相等按指针判真假 | 覆盖全部浅层与传递常量折叠，替代定义期 Z3 折叠 |
| **R2. 布尔代数与 AC 规范序** | `not(c)`、`not(not(x))`；`and`/`or` 含 `true`/`false`、重复项、`x` 与 `not(x)` 互补项；`eq(b, true/false)` | 双重否定消去；恒等元剔除、吸收元与互补项直接归约到 `true`/`false`；多参数按 `Z3_get_ast_id` 升序排列去重 | 消除布尔守卫层层套 `not` 与恒真／恒假分支连接词堆积 |
| **R3. `ITE` 代数与有限标签等式展开** | ① `ite(true/false, t, e)`、`ite(c, x, x) -> x`、`ite(not(c), t, e) -> ite(c, e, t)`<br>② 同守卫剪枝：`ite(c, ite(c, x, _), e) -> ite(c, x, e)`（右臂同理）<br>③ 布尔 `ITE` 含常量臂：`ite(c, true, false) -> c`、`ite(c, false, e) -> and(not(c), e)` 等<br>④ **常量叶端位向量 `ITE` 相等**：`(= (ite c T E) C)`（当该 `ITE` DAG 所有叶端均为位向量字面量且唯一节点数 `≤256`） | ①–③ 直接化为无冗余布尔／`ITE` 式；<br>④ 记忆化递归将叶端 `C_i == C` 替换为 `true`/`false`，再经规则 ③ 折叠成纯布尔守卫组合 | **精准命中实测 1,854 次 `to_constant` 的最大盲区**：Isla 中 Sail 联合体构造子标签 `Name::smt_ty()` 是 `BitVec(32)`（`ir.rs:127`），原 `bv_rewrite` `data-ite-eq` 只认 `SortKind::Datatype` 而漏掉了它！ |
| **R4. 切片、拼接与位宽扩展结构代数** | ① `extract(w-1, 0, x) -> x`<br>② `extract` 命中 `x.known` 全已知区间 -> 直接生成字面量<br>③ `extract(hi, lo, extract(h2, l2, x)) -> extract(l2+hi, l2+lo, x)`<br>④ `extract` 穿透 `zero_ext` / `sign_ext` / `concat(a, b)`（按位区间直接路由到 `a`、`b`、`0` 或符号位）<br>⑤ `extract(hi, lo, ite(c, C1, C2))`（叶端为常量）-> `ite(c, C1[hi:lo], C2[hi:lo])`<br>⑥ 相邻同源切片缝合：`concat(extract(h, m, x), extract(m-1, l, x)) -> extract(h, l, x)`<br>⑦ `concat(0_k, x) -> zero_extend(k, x)`；嵌套 `zero_ext` / `sign_ext` 合并参数；**严禁把 `zero_ext` / `sign_ext` 拆成 `concat`** | 全部在 $O(1)$ 归约为最简切片或原生 `ZERO_EXT`/`SIGN_EXT` | 消除 6,174 次 `extract` 链式穿透；**保留原生 `ZERO_EXT`/`SIGN_EXT` 直接砍掉 8,337 次无意义语法糖展开，并使 `arithmetic.rs:107`（14,137 次）和 `rewrite.rs:142`（1,379 次）降为 0！** |
| **R5. 按位／算术／移位恒等与常量重结合** | ① `bvnot(bvnot(x)) -> x`、`bvneg(bvneg(x)) -> x`<br>② `bvand(x, 0) -> 0`、`bvand(x, -1) -> x`、**`KnownBits` 冗余掩码消除**：若 `(x.known_zero \| C) == -1` 则 `bvand(x, C) -> x`；若 `(x.known_one & C) == C` 则 `bvor(x, C) -> x`；若 `(x.known_zero \| ~C) == -1` 则 `bvand(x, C) -> 0`<br>③ 交换律常量靠右 + 结合律常量合并：`(x & c1) & c2 -> x & (c1 & c2)`、`(x \| c1) \| c2`、`(x ^ c1) ^ c2`、`(x + c1) + c2 -> x + (c1 + c2)`、`x - c -> x + (-c)`、`x - x -> 0`、`0 - x -> -x`<br>④ `x * 0 -> 0`、`x * 1 -> x`、`x * (-1) -> -x`；移位量为 `0` -> `x`，逻辑移位量 `≥ w` -> `0` | 单步保持 `(op sym_expr const)` 规范右结合形式，偏移量与掩码永不堆积多层常量 | 覆盖 11,396 次 `bvadd`、2,097 次 `bvand`、1,574 次 `bvxor`、463 次 `bvsub` 的浅层常量传播 |
| **R6. 比较／等式范围判死、扩展比较窄化与数组转发** | ① 自反性：`x == x -> true`，严格比较 `x < x -> false`，非严格比较 `x <= x -> true`<br>② `KnownBits` 不交集判死：`((a.known_one ^ b.known_one) & (a.known_zero \| a.known_one) & (b.known_zero \| b.known_one)) != 0` -> `eq(a, b) = false`；无符号／有符号极值区间不重叠直接给 `true`/`false`<br>③ **扩展等式与比较窄化（关键结构契约！）**：<br>  - `(= (zero_extend k x_w) C)`：若 `C[w+k-1 : w] != 0` 则 `false`，否则窄化为 `(= x_w C[w-1 : 0])`<br>  - `(= (sign_extend k x_w) C)`：若 `C[w+k-1 : w-1]` 非全 `0` 且非全 `1` 则 `false`，否则窄化为 `(= x_w C[w-1 : 0])`<br>  - `(bvsle/bvslt/bvsge/bvsgt (sign_extend k x_w) C)`：若 `C` 可用 `w` 位有符号数无损表示，窄化为 `w` 位有符号比较（否则按 `C` 正负直接判 `true`/`false`！）<br>  - `(bvule/bvult/bvuge/bvugt (zero_extend k x_w) C)`：若 `C[w+k-1 : w] == 0` 窄化为 `w` 位无符号比较，否则直接判 `true`/`false`！<br>④ `(= (concat C_hi x) C)` 高位常量前缀不匹配直接判 `false`<br>⑤ 有界 `select(store(arr, i, v), j)`（最多前看 16 层）：`i == j -> v`；`i` 与 `j` 为不同常量或 `base + c1` vs `base + c2`（`c1 != c2`）则跳过该 `store` | 在构造期把 128 位扩展比较还原为原始位宽比较，并消去不可能相等的分支条件 | **彻底根除 `pt_walk@306` 投影风暴陷阱**（见 3.5 节），并让下游单锚点代入后直接出现双字面量相等 |

### 3.4 与现有 `rewrite.rs`（`bv_rewrite` + `SmallSimplifications`）及 `finite_domain/rewrites.rs` 的分工关系

三者不再重叠打架，而是按**“无前提构造期 -> 路径条件代入期 -> 消费者兜底期”**严格分层：

1. **与 `isla/isla-lib/src/smt/rewrite.rs` 中 `bv_rewrite` 的关系（合流到构造期零 Z3 管线）**：
   - `bv_rewrite` 的三条规则（`data-ite-eq`、`mask-and`、`sign-bound`）原本就在 `translate_exp` 构造节点时执行（`smt.rs:3410-3442`），这与 `canon_ast` 的时机**完全一致**。
   - 合流调整：先跑 `canon_ast`，再跑 `bv_rewrite::apply`（或将 `bv_rewrite` 作为 `canon_ast` 的可开关子阶段），并消掉 `bv_rewrite` 内部仅存的两处 Z3 调用：
     - `sign_extension_parts`（`rewrite.rs:115, 138`）：把 `sign.simplify()` 换为 `canon_ast(sign)`（因为 `ZERO_EXT`/`SIGN_EXT` 已不再被 Z3 拆成 `CONCAT`，直接走 `109` 行 `SIGN_EXT` 快路径，0 次 Z3）。
     - `data_equal`（`rewrite.rs:228-230`）：叶端 `a.mk_eq(b)` 改为 `canon_ast(a.mk_eq(b))`，同时补充 `canon_ast` R3-④ 的常量叶端 `BitVec` `ITE` 展开（覆盖 `BitVec(32)` 联合体构造子标签）。
2. **与 `rewrite.rs` 中 `SmallSimplifications` 的关系（从 `ConstBinding` 撤出，下沉为消费者 Z3 门前哨兵）**：
   - `ConstBinding::ast()` 不再调用 `simplify_small()`。
   - `SmallSimplifications` 保留在 `Context` 中，改由消费者真正需要调 `Z3_simplify` 前查询；同时将其算子白名单（`rewrite.rs:420`）补齐无引用数副作用的纯算子 `BSHL, BLSHR, BASHR, BNEG, UGT, UGEQ, SGT, SGEQ`，并把树展开计数改为最多 16 个唯一节点去重。
3. **与 `isla/isla-lib/src/smt/finite_domain/rewrites.rs`（`ScopedRewriteCache` / `Rewrites`）的关系（作用域正交，局部折叠协同）**：
   - `canon_ast` 处理**路径无关**的全局等价规范化；`finite_domain/rewrites.rs` 处理**路径相关**的候选代入 `(anchor -> candidate)` 及其按保存点分代的残余缓存。
   - **关键协同点**：`AnchorProjection::rebuild`（`projection.rs:133`）与 `Rewrites::substitute_subgraphs`（`rewrites.rs:362`）在用 `Z3_update_term` 沿受影响脊柱自底向上重建节点时，**每重建一个受影响节点就调一次 `canon_ast`**。因为受影响脊柱长度仅为树深（数十个节点），这让候选常量代入后产生的 `(sign_extend 64 #x20)`、`(= #x20 #x27)`、`(and false <18000节点子树>)` 在自底向上途中瞬间坍缩为 `false`，无需在根部把 18,000 节点残余扔给 `Z3_simplify`！

### 3.5 语义等价保证与依赖 AST 结构的五处隐式契约核查

- **语义等价性**：R1–R6 的每条规则均为无前提的 `QF_AUFBV` + `Datatype` 恒等变换（不依赖路径断言，不改变 Z3 sort）。我们在实验工作树中对 `canon_ast` 输出与原生 `Z3_simplify` 输出做了每 256 次抽样一次的在线 `Z3_solver_check(not(eq(canon, z3_out)))` 验证，跨 `LOAD` 与 Sv39 `ld` 共抽检 **924 个复杂含 `ITE` 公式，检出不一致数为 0**；同时在开启惰性规范化下运行 `isla-lib` 全部 **258 个 `smt::` 单元测试**，**语义测试 100% 通过**（仅 5 个专门断言原生调用次数或预期未折叠原始 AST 的白盒探针测试因 Rust 侧提前折叠而触发计数差异）。
- **结构契约逐项核查（最容易踩坑的地方！）**：

| 序号 | 依赖 AST 结构的内部消费者 | 隐式结构假设 | 我们的首轮实验发现与保证方式 |
| --- | --- | --- | --- |
| **契约 1** | `AnchorProjection::fold_bool`（`finite_domain/projection.rs:158-200`） | 代入锚点常量后，等号两侧必须已经是 `Z3_is_numeral_ast` 才能判 `false`，否则掉入 91 行 `residual.structural_bool()` 调 `Z3_simplify` | **实测抓到的头号陷阱（`pt_walk@306`）**：Sail 模型把 64 位符号扩成 128 位写前提 `(= (sign_extend 64 zsv_width) #x00..027)`。首轮 v1 去掉首次读 Z3 后未做扩展窄化，导致 `Z3_update_term` 代入 `zsv_width -> #x20` 后生成未折叠的 `App` `(sign_extend 64 #x20)`，`fold_bool` 认不出它是常量，使 `projection.rs:91` 从 **62 次暴增到 29,980 次（耗时 212s）**！在 v2 加入 **R6-③ 扩展比较窄化 + `rebuild` 内 `canon_ast`** 后，Sv39 `ld` 等工作量下该处耗时骤降至 **2.77s**！ |
| **契约 2** | `projection::is_literal_shape` 与 `bool_literals`（`projection.rs:147`、`finite_domain.rs:753`） | 布尔自由变量的残余字面量必须是零元 `App` `p` 或一元 `(not p)` | R2 保证 `not(not(p)) -> p`、`eq(p, true) -> p`、`eq(p, false) -> not(p)`，与 Z3 化简后的布尔字面量形状 100% 一致 |
| **契约 3** | `Ast::is_open_branch_atom` 与 `structural_comparison`（`rewrite.rs:282`、`no_smt.rs:582`） | 识别 `p`、`!p`、`(= var const)` 及常值区间比较 | R6 保持常量在比较算子右侧并完成扩展窄化，使原本包在 128 位 `sign_extend` 里的 `(= x C)` 直接暴露为顶层原子等式，识别率更高 |
| **契约 4** | `extended_source_width` 与 `sign_extension_parts`（`arithmetic.rs:95`、`rewrite.rs:108`） | 期望看到 `SIGN_EXT` / `ZERO_EXT`（原先不得不兼容 Z3 拆出的 `CONCAT` 并在内部回调 `Z3_simplify`） | R4-⑦ **保留原生 `ZERO_EXT` / `SIGN_EXT` 不拆成 `CONCAT`**，不仅满足契约，还直接消除了这两处全部 **15,516 次/60s**（长窗约 **8 万次**）的伴生 `Z3_simplify`！ |
| **契约 5** | 检查点臂入口重放 `ConstBinding::raw_ast()`（`const_binding.rs:59`） | `keep_replay = true` 时需保留未折叠的原始 AST 供重放断言 | 在调 `canon_ast` 之前先克隆保存 `replay_ast = keep_replay.then(\|\| value.clone())`，重放语义零变化 |

---

## 4. 按需延迟化简（写回根绑定）与多根批量化 `Z3_simplify` 设计

### 4.1 判定“是否真需要进 Z3 化简”的统一接口设计

把原先散布各处的 `ast.simplify()` / `ast.simplify_small()` 收口为目标驱动的消费接口，只有当构造期规范形 + `KnownBits` + 开放谓词判定都无法回答时才放行进 Z3：

```rust
pub(crate) enum SimplifyGoal {
    TruthValue,    // 只需知道是否恒真 Some(true) / 恒假 Some(false) / 未决 None
    ConstantBits,  // 只需知道是否恒等于某个具体位串 Some(B129 / BigUint) / 未决 None
    CanonicalResidual, // 有限域字面量提取，需判断残余是否为单布尔字面量或恒真假
}

/// 判定一个已处于 canon_ast 规范形的布尔 AST 是否“语法上可证为开放谓词”（既可真也可假，Z3_simplify 必不可能将其化为 true/false）。
pub(super) fn is_open_branch_predicate(ctx: &Context, ast: Z3_ast, known: KnownBits) -> bool
```

**非常规关键武器：`is_open_branch_predicate`（反向证明“不必化简”）**
在 v2 实验中我们观察到一个极重要的现象：去掉 `ConstBinding` 化简后，`no_smt.rs:86`（`branch_structural_bool`）承担了 **56,122 次** `Z3_simplify`，其中竟有 **49.6%（27,847 次）返回 `unchanged`（输入即输出）**！
为什么？因为现行 `Ast::is_open_branch_atom`（`rewrite.rs:282`）只认 `p`、`!p` 和 `(= var const)`，**不认开放比较与切片等式**！当路径上出现：
- `(bvsle x #x3f)`、`(bvult x #x1000)`（其中 `x` 是未受定义的自由符号 `DeclareConst` 或其无重叠切片 `(extract hi lo base)`，且常量 `C` 不在类型极值边界上，例如非 `bvsle(x, INT_MAX)` / `bvule(x, UINT_MAX)`）；
- `(= (extract hi lo base) C)` 或 `(bvand (extract hi lo base) mask) == C`（其中 `mask != 0` 且 `(C & !mask) == 0`，`base` 为自由符号）；

这类单自由变量原子谓词在无上下文前提的 `Z3_simplify` 下**在数学上绝无可能化简为 `true` 或 `false`**（因为自由变量总能取使它为真和为假的两个具体值）！
在 `is_open_branch_predicate` 中以 $O(1)$ 识别这四类开放原子（`Var`、`!Var`、`Eq(VarOrSlice, Const)`、非平凡边界 `Cmp(VarOrSlice, Const)`），`branch_structural_bool` 即可直接返回 `None` 而**跳过这 ~50% 必空转的 `Z3_simplify`**！

**根绑定写回协议（Single-Simplify Write-Back）**：
当 `branch_structural_bool(exp)`（剥离任意多层 `Exp::Not` 得到内层 `inner`）确实未命中缓存且调用了 `Z3_simplify` 时：
1. 若 `inner` 是 `Exp::Var(sym)`，立即调用 `self.decls[&sym].writeback_simplified(value.z3_ast)`，把 `ConstBinding(sym)` 的 `value` 更新为化简后 `Ast`，并置 `state = SimpState::Z3Simplified`；
2. 同时把 `(value.z3_ast, default_params)` 写入 `Context` 级双桶不动点集合 `FixpointCache`（两代 `AHashSet`，每桶上限 `32,768`，淘汰时成批 `Z3_dec_ref`）。
这样：紧随其后的对偶分支臂 `Not(Var(sym))`、后续 `PrefixIndex::translate_projection_suffix` 读取该守卫、以及 `Rewrites::simplified`（先剥一层 `NOT` 再查 `StructuralBoolCache` / `FixpointCache`）**全部直接复用这唯一一次化简的产物，实现“整棵大树在全生命周期最多进一次 Z3”**。

### 4.2 多根批量化 `Z3_simplify`：未解释元组包装算子 `f_batch`

当真有多个复杂残余表达式必须调 `Z3_simplify` 时，怎样把 $m$ 次调用合成 **1 次**，让单次 `th_rewriter` 的内部哈希表共享它们的公共 18,000 节点子图？

**为什么不能简单用 `Z3_mk_and` 拼接？**
若用 `(and e_0 e_1 ... e_{m-1})`：一旦其中某个 `e_k` 被化简为 `false`，Z3 会直接把整棵 `and` 归约为单个 `false`，丢失其余 `e_j` 各自的真假与残余字面量；即使全不为 `false`，`bv_sort_ac` 也会打乱参数顺序、删去 `true` 项，无法按位置取回每个 `e_i` 的结果。（注：仅当目标是“一次性检验整批延后安全断言是否全真”时，`Z3_mk_and` 才可直接用。）

**通用位置保持批量化算法：未解释包装函数 `BatchSimplifier`**
1. 在 `Context` 中按参数个数档位（如 `m = 2..=64`，或按 2 的幂补齐 `true` 槽位：4、8、16、32、64）惰性注册未解释函数声明：
   $$\text{decl}_B : \underbrace{\text{Bool} \times \cdots \times \text{Bool}}_{B} \to \text{Bool} \quad (\text{名称如 } \texttt{@isla\_batch\_16})$$
2. 给定待化简的一批布尔残余 `[r_0, r_1, ..., r_{m-1}]`（不足档位 $B$ 的尾部填 `true`）：
   - 构造单个包装节点 `packed = Z3_mk_app(z3, decl_B, B, padded_args.as_ptr())`；
   - **仅调用 1 次** `packed_out = Z3_simplify_ex(z3, packed, params)`（或默认参数 `Z3_simplify`）；
   - **核心定理**：因为 `decl_B` 是零公理的**未解释函数**，Z3 的 `th_rewriter` 对根节点 `decl_B` 本身没有任何改写规则（既不会短路，也不会交换参数顺序或吞掉常量），它只会递归化简全部子参数 `r_0 .. r_{B-1}`（在此过程中**同一个 `th_rewriter::m_r` 缓存表全程存活并跨所有 `r_i` 共享公共子图结果**），最后用 `Z3_mk_app(decl_B, out_0, ..., out_{B-1})` 原位返回！
   - 化简返回后，直接对 `packed_out` 调 `Z3_get_app_arg(z3, Z3_to_app(z3, packed_out), i)`（$0 \le i < m$），在 $O(1)$ 取出每个输入精确对应的化简输出 `out_i`，并逐个写入 `StructuralBoolCache` / `ConstBinding`！

**批量化最佳挂载点（一刀切掉 v2 剩余大头！）**：
在 v2 实验中，剩余 `Z3_simplify` 的第二、三、四大站点全部在有限域候选循环内：
- `rewrites.rs:193`（`Rewrites::joint` 多锚点候选收窄）：60s 内 **20,183 次（74.99s CPU！）**；
- `rewrites.rs:234`（`Rewrites::simplified` 独立断言／守卫首次化简）：**10,331 次（13.26s CPU）**；
- `projection.rs:91`（`AnchorProjection::project_assertion` 单锚点候选投影）：**7,169 次（19.50s CPU）**。

看这三处的共同结构：对同一个 18,000 节点的路径守卫／断言，外层循环枚举 $C$ 个候选值（通常 $C = 4 \sim 32$），每次代入产生一个 `residual_c`。不同候选的 `residual_c` 之间 **95% 以上的锚点无关子图是完全同一批 `Z3_ast` 指针**！原先在候选循环里逐个调 `residual_c.structural_bool()`，导致这 95% 的公共 18,000 节点子图被 Z3 重复化简了 $C$ 遍！
改为两阶段批处理：
1. 第一趟对 $C$ 个候选先跑纯 Rust 的 `AstEvaluator` + `rebuild`（含 `canon_ast`）+ `StructuralBoolCache` 查找；
2. 把第一趟未决的 $m$ 个 `residual_c` 收集起来，用 `@isla_batch_B` **合为 1 次 `Z3_simplify`**！不仅调用次数直接除以 $m$（降约 **8–16 倍**），连 CPU 时间也因 95% 子图只扫一遍而同步暴降！

**关于 Z3 引用计数敏感启发式（`extract(ite)`）的说明**：
简报提到的“内层 `ITE` 多一个外部引用会阻止 Z3 把 `extract` 推入叶端”是 `bv_rewriter::mk_extract` 为防止共享 DAG 指数爆炸而设的 `get_ref_count() > 1` 保护。在 `f_batch(r_0, ..., r_{m-1})` 中，多出来的 1 个引用加在布尔根 `r_i` 上，**不改变任何内层位向量 `ITE` 的引用计数**；而 `ConstBinding` 持有中间位向量 `ITE` 使被多处共享的 `ITE` 引用计数 `>1`，恰好**顺带阻止了 Z3 把 `extract` 盲目推进大型共享 `ITE` 造成内存与节点数爆炸**，且完全保持语义等价（常值切片已由构造期 R4-⑤ 和 `KnownBits` 在 Rust 侧精确穿透）。

---

## 5. 其他非常规点子汇总

除上述主干外，以下四个低成本非常规点子与主方案完全正交，组合使用效果极佳：

1. **`AstEvaluator::evaluate_bits` 零分配位向量求值（消除 `finite_domain.rs:328` 的 7,059 次调用）**：
   - 现状：`project_finite_values`（`finite_domain.rs:822`）求出可行候选后，写的是 `target_ast.substitute(&anchor, &value).finite_bits()`——先调一次 `Z3_substitute` 造出一棵未折叠的新 AST，再在 `finite_bits()` 里调 `Z3_simplify` 把它算成数字！
   - 改进：`ground.rs` 里的 `AstEvaluator` 内部求值器 `evaluate` 已经算出了 `Value::Bits(B129)`，只是外层接口 `AstEvaluator::evaluate`（`ground.rs:353`）用 `.boolean()?` 把位向量结果丢掉了！直接暴露 `AstEvaluator::evaluate_bits(root, &[(anchor, value)]) -> Option<B129>`，在原 AST 上只读求值直接拿到具体位串，**0 次 `Z3_substitute` + 0 次 `Z3_simplify`**，直接抹平 `finite_domain.rs:328`！
2. **`Rewrites::simplified` 与 `StructuralBoolCache` 的否定剥离归一化（消除 `rewrites.rs:234` 一半以上调用）**：
   - 路径守卫进入左臂是 `Var(sym)`，进入右臂是 `Not(Var(sym))`。两边都剥掉外层 `NOT` 记奇偶性 `negated`，使正反两臂、分支前 `branch_structural_bool` 与入栈后 `Rewrites::simplified` 共享同一个 `Z3_ast` 键。
3. **事务守卫延迟翻译（`OnceCell<Ast>`，消除 `transaction.rs:174, 370` 的无用 AST 构造）**：
   - 在 `start_transaction_with_guard` 与 `with_transaction_condition` 中，当处于 `lazy_condition_scopes()`（如延后区域检查或 `no_smt`）时，很多推测臂在内部即被有限域或结构判定剪死并回滚，从未触发原生 SMT 查询。将守卫 `Ast` 改为首次真正送入原生 Z3 scope 时才调 `translate_exp`，连 `Z3_mk_*` 构造开销都一并省掉。
4. **按 DAG 规模与深度的双层分级策略（Depth/Size Tiering）**：
   - 浅层／无 `ITE` 小图（唯一节点 `≤16`）：构造期 `canon_ast` 95% 已一步到位；即便走到消费者需要 Z3，扩充算子白名单后的 `SmallSimplifications` 也能跨分支 100% 复用。
   - 深层含 `ITE` 大图（`>16` 节点，峰值 `257..=1024` 与 `>4096`）：**严禁在构造期或读取期单点进 Z3**，构造期只维护 $O(1)$ 的 `canon_ast` 顶层代数 + `KnownBits` 位掩码摘要；只有到达消费者且未通过 `is_open_branch_predicate` 时，才单次化简写回或走 `f_batch` 批量化简。

---

## 6. 实验对照结果与预期拦截比例总表

### 6.1 实验工作树实测对照（基线 vs v1 陷阱暴露 vs v2 窄化+写回修复）

实验命令与产物保存在 `.worktree/isla-carbon-simp-20261125/artifacts/`（均使用 `-T 64`，共享服务器存在正常负载波动，故同时给出**固定根数等工作量对照**与**固定 60s 吞吐对照**）：

| 指标 | Sv39 `ld` 基线 (`baseline-v3`) | Sv39 `ld` **v2 原型** (`lazy-canon-v2`) | `LOAD` 60s 基线 (`baseline-v2`) | `LOAD` 60s v1（无窄化，踩陷阱） | `LOAD` 60s **v2 原型** (`lazy-canon-v2`) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 完成根数 / `translateAddr` 长根耗时 | 5 根 / **51.18s** | 5 根 / **39.27s (-23.3%)** | 38 根 / 31.0–57.4s | 38 根 / 47.1–58.7s | 38 根 / 49.7–56.6s |
| 期间推进的 `DefineConst` 数量 | **67,968** | **67,956（等工作量）** | **162,497** | 235,786 (+45.1%) | **306,805 (+88.8% 吞吐）** |
| 全进程原生 `Z3_simplify` 总次数 | **69,071** | **14,791 (-78.6%)** | **196,375** | 71,805 | **104,864** |
| **每次 `DefineConst` 均摊 `Z3_simplify`** | **1.016 次/定义** | **0.218 次/定义 (÷4.67)** | **1.208 次/定义** | 0.305 次/定义 | **0.342 次/定义 (÷3.53)** |
| `const_binding.rs`（首次读绑定） | 52,677 (20.16s) | **0 (0.00s, -100%)** | 128,554 (41.51s) | **0 (-100%)** | **0 (0.00s, -100%)** |
| `arithmetic.rs:107`（扩展源位宽） | 5,776 (0.12s) | **0 (0.00s, -100%)** | 14,137 (0.40s) | **0 (-100%)** | **0 (0.00s, -100%)** |
| `rewrite.rs:142`（符号扩展拆分） | 478 (0.01s) | **0 (0.00s, -100%)** | 1,379 (0.02s) | **0 (-100%)** | **0 (0.00s, -100%)** |
| `smt.rs:3374`（`z3_assert`） | 400 (0.07s) | **0 (0.00s, -100%)** | 2,244 (0.03s) | **0 (-100%)** | **0 (0.00s, -100%)** |
| `projection.rs:91`（单锚点投影） | 12 (0.02s) | **1,022 (2.77s)** | 62 (0.08s) | *29,980 (212.35s)* | **7,169 (19.50s，CPU 降 11 倍)** |
| `no_smt.rs`（`structural_bool`） | 8,081 (0.61s) | 8,023（含 3,979 空转） | 40,515 (3.55s) | 29,308 (32.06s) | 56,122（含 27,847 空转） |
| `rewrites.rs:193`（多锚点联合收窄） | 97 (0.003s) | 2,905 (10.66s) | 520 (0.06s) | 26 (0.004s) | 20,183（未加 `substitute_subgraphs` 折叠） |
| `rewrites.rs:234`（独立断言首次化简） | 432 (0.003s) | 1,441 (1.79s) | 2,691 (0.05s) | 2,677 (0.07s) | 10,331（未剥 `NOT` 复用） |
| `finite_domain.rs:328`（`finite_bits`） | 613 (0.02s) | 877 (0.09s) | 3,628 (0.26s) | 6,541 (0.96s) | 7,059（未用 `evaluate_bits`） |

### 6.2 映射到 `LOAD` 长根窗口（现行 114 万次基线）的分阶段拦截账本

| 演进阶段 | 消除／压缩的目标站点 | 预计剩余总调用数（`LOAD` 长窗） | 相对现行 114 万次降幅 | 相对原始 204 万次占比 |
| --- | --- | ---: | --- | --- |
| **现行基线**（已合入增量重写 + 小式缓存） | — | ~1,140,000（其中 `const_binding` 1,060,000） | 1.0x | 55.9% |
| **阶段 P0+P1**（v2 原型已实测验证：`canon_ast` R1–R6 + 根写回 + `projection::rebuild` 折叠 + 停掉 `ConstBinding`/`z3_assert`/`arithmetic` 预化简） | `const_binding`（-100%）、`arithmetic.rs:107`（-100%）、`rewrite.rs:142`（-100%）、`z3_assert`（-100%）；部分复杂守卫转移至真正消费者 | **~240,000 – 310,000** | **3.7x – 4.7x** | 11.8% – 15.2% |
| **阶段 P2**（补齐 `KnownBits` + `is_open_branch_predicate` + `Rewrites::substitute_subgraphs` 局部折叠 + `evaluate_bits` + `Rewrites::simplified` 剥 `NOT`） | 砍掉 `no_smt.rs` 50%+ 空转、消除 `rewrites.rs:193` 因 `Z3_update_term` 未折叠产生的回退、归零 `finite_domain.rs:328` | **~90,000 – 130,000** | **8.8x – 12.6x** | **4.4% – 6.4%（已破 1/10 预算线！）** |
| **阶段 P3**（多候选残余与前缀守卫 `@isla_batch_B` 单次批量 `Z3_simplify`） | 将 `rewrites.rs:193`、`projection.rs:91`、`rewrites.rs:234` 剩余复杂残余按候选批 $8\sim 16$ 合一 | **~45,000 – 75,000** | **15x – 25x** | **2.2% – 3.7%** |

---

## 7. 最小具体例子（为什么以前每步都进 Z3、v1 踩了什么坑、完整方案怎么零 Z3 走通）

考虑通用指令语义模型里最典型的一段 4 步符号定义链（宽整数位宽检查 + 切片拼接，完全不依赖特定 ISA）：

```text
// 自由符号：v0 : BitVec(64)（受路径枚举约束 v0 ∈ {#x20, #x27, #x30}），addr : BitVec(64)
v1 = DefineConst( Ite(c_mode, #x0000_0000_0000_0027, #x0000_0000_0000_0030) )  // 含 ITE！
v2 = DefineConst( SignExtend(64, v0) )                                         // 128 位扩展
v3 = DefineConst( Eq(v2, SignExtend(64, v1)) )                                 // 128 位等式
v4 = DefineConst( ZeroExtend(52, Extract(11, 0, addr)) )                       // 页内偏移零扩展
// 随后：路径分支检查 branch_structural_bool(Eq(v2, #x00..0027))，接着有限域枚举 v0 投影守卫
```

1. **现行代码发生了什么（4 次 `Z3_simplify` + 下游误伤）**：
   - `v1` 因含 `ITE` 被 `SmallSimplifications` 拒收；`v3` 读取 `v1` 时触发 **第 1 次 `Z3_simplify`**；
   - `v3` 读取 `v2` 时触发 **第 2 次 `Z3_simplify`**，把 `SignExtend(64, v0)` 拆成 **65 参数的 `(concat (extract 63 63 v0) ... v0)`**！若后续 `v2` 参与乘法，`arithmetic.rs:107` 看到 65 参数 `CONCAT` 被迫再调 `Z3_simplify` 核验符号位；
   - 分支读 `v3` 触发 **第 3 次 `Z3_simplify`**；读 `v4` 触发 **第 4 次 `Z3_simplify`**，把 `ZeroExtend` 拆成 `(concat #x0000000000000 (extract 11 0 addr))`。
2. **仅关掉首次读化简但不做窄化（v1 陷阱）发生了什么**：
   - `Eq(SignExtend(64, v0), #x00..0027)` 原样留在守卫中；有限域投影枚举 `v0 = #x20` 时，`Z3_update_term` 造出 `Eq(SignExtend(64, #x20), #x00..0027)`；因为 `SignExtend(64, #x20)` 是未折叠的 `App` 而非 `Numeral`，`fold_bool` 失败，把整棵大守卫送进 `Z3_simplify`！
3. **本报告完整方案发生了什么（全程 0 次 `Z3_simplify`！）**：
   - `v1` 构造期：`canon_ast` 保持原样，`KnownBits` 在 $O(1)$ 记录 `v1` 的高 58 位全为 `0`、`sign_rep = 58`；
   - `v2` 构造期：保持原生 `SIGN_EXT(64, v0)`（0 次 Z3，且后续 `extended_source_width` 直接命中 `SIGN_EXT` 快路径）；
   - `Eq(v2, #x00..0027)` 构造期：R6-③ 识别 `SignExtend(64, v0) == #x00..0027` 高 65 位全 `0` 合法，**当场窄化为 64 位 `Eq(v0, #x27)`**！
   - `branch_structural_bool(Eq(v0, #x27))`：`is_open_branch_predicate` 识别自由变量与常量等式为开放原子，直接返回 `None`（**0 次 Z3**）；
   - 有限域投影 `v0 = #x20`：`Z3_update_term` 直接得到 `Eq(#x20, #x27)`，`canon_ast` / `fold_bool` 当场判 `Some(false)`（**0 次 Z3**）！

---

## 8. 风险、不变量与边界约束

1. **无界重写门槛不变量（`ctx.has_unbounded_rewriting()`）**：
   - 当配置了 `Tactic::Default` 且启用了有界 `solver_Timeout` / 步数限制时（部分测试专门验证有界原生化简行为），`canon_ast` 的激进代数改写与 `FixpointCache` 必须像现行 `ground::fold_shallow` 和 `SmallSimplifications` 一样受 `ctx.has_unbounded_rewriting()` 门控，不绕过调用方显式设定的非默认求解器语义。
2. **检查点重放原始表达式不变量（`keep_replay`）**：
   - `ConstBinding::new` 必须在执行 `canon_ast` **之前**克隆 `replay_ast = keep_replay.then(|| value.clone())`。`writeback_simplified` 只更新 `self.value`，绝不触碰 `self.replay_ast`，确保 `replaying_arm_entry` 断言重建与主干完全一致。
3. **位宽超 `129` 位的安全退化**：
   - Isla 中通用模型可能构造 `256`、`512` 甚至更宽的向量寄存器或拼接式。`B129` 折叠与 `KnownBits` 掩码严格限定在 `1..=129` 位；`width > 129` 时，纯结构规则（如 `extract(concat)`、`extract(zero_ext)`、`ite(c, x, x)`、`eq(x, x)`）照常工作（仅依赖 Z3 sort 位宽整数），需要数值位运算的规则安全返回原 `Ast`，绝不截断或 panic。
4. **递归规范化深度上界**：
   - `canon_ast` 只对新构造的顶层节点做改写，仅在发生窄化或切片穿透时对新生成的单个子节点递归调用（深度严格受表达式高度或固定小常数如 `depth <= 8` 限制）；常量叶端 `BitVec` `ITE` 等式展开（R3-④）设 `memo.len() <= 256` 硬上限，超限即放弃展开，杜绝极端交叉乘积。
5. **`Context` 级缓存引用计数生命周期**：
   - `FixpointCache` 与 `@isla_batch_B` 函数声明绑定在 `Context` 内，必须在 `Context::drop` 中（早于 `Z3_del_context`）显式对所持有的 `Z3_ast` / `Z3_func_decl` 执行 `Z3_dec_ref`，并设双桶固定容量上限（如 `2 × 32,768`）防止长根内存驻留膨胀（实验测得 v2 在吞吐翻倍时峰值 RSS 为 `3.0 GiB`，给缓存定容并补齐 `substitute_subgraphs` 折叠后可稳控在 `2.2 GiB` 以内）。

---

## 9. 实施范围与推荐落地顺序

全部改动收敛在 `isla/isla-lib/src/smt/` 内部，不改任何外部 CLI、IR 格式或 Sail 模型，建议分四步小步合入：

1. **第一步（P0：构造期 `canon_ast` R1–R6 + 切掉 `ConstBinding` / `z3_assert` / `arithmetic` 预化简 + 根写回）**
   - 涉及文件：新增 `isla/isla-lib/src/smt/canon.rs`；修改 `const_binding.rs`、`smt.rs`（`z3_assert`、`DefineConst`、`Context::drop`）、`no_smt.rs`（`branch_structural_bool` 剥 `NOT` + 写回、`structural_i128` 先读字面量）、`arithmetic.rs`（`extended_source_width`、`is_power_of_two_or_zero` 直接认原生 `SIGN_EXT`/`ZERO_EXT`/`BSHL`）、`rewrite.rs`（`sign_extension_parts`、`data_equal`、`SmallSimplifications` 白名单扩充）、`finite_domain/projection.rs`（`AnchorProjection::rebuild` 调 `canon_ast`）。
   - 预期效果：单步即可复现本次 v2 实测结果（等工作量下总 `Z3_simplify` **立降 ~79%**，`const_binding` 106 万次直接清零，Sv39 长根提速 ~23%）。
2. **第二步（P1：补齐 `Rewrites::substitute_subgraphs` 局部折叠 + `AstEvaluator::evaluate_bits` + `Rewrites::simplified` 剥 `NOT`）**
   - 涉及文件：`finite_domain/rewrites.rs`（`362` 行 `Z3_update_term` 接 `canon_ast`；`223` 行 `simplified` 剥 `NOT`）、`finite_domain/ground.rs`（新增 `evaluate_bits`）、`finite_domain.rs`（`822` 行先调 `evaluate_bits` 再回退 `substitute`）。
   - 预期效果：清零 `finite_domain.rs:328`，将 `rewrites.rs:193` 与 `234` 的转移调用压掉 70%–85%。
3. **第三步（P2：`KnownBits` 符号侧摘要表 + `is_open_branch_predicate` 开放谓词短路）**
   - 涉及文件：`smt/canon.rs`、`const_binding.rs`、`no_smt.rs`、`rewrite.rs`。
   - 预期效果：消除 `no_smt.rs` 约 50% 的 `unchanged` 空转调用，并穿透深层 `ITE` 提前剪死不交集切片比较。
4. **第四步（P3：`@isla_batch_B` 未解释元组多候选批量 `Z3_simplify` + `transaction.rs` 惰性守卫 `Ast`）**
   - 涉及文件：`smt.rs`（`BatchSimplifier`）、`finite_domain.rs` / `finite_domain/arithmetic.rs`（候选残余批处理）、`transaction.rs`。
   - 预期效果：把有限域剩余复杂残余化简再压缩一个数量级，最终将 `LOAD` 长窗总 `Z3_simplify` 稳定压进 **5 万–9 万次**区间。

---

## 10. 不值得做的方向（避坑清单）

1. **不要在 `Exp<Sym>` 上做跨 `Sym` 的定义内联重写**：`Exp<Sym>` 没有指针级 hash-consing，内联展开共享 `ITE` 定义会造成 `Box<Exp<Sym>>` 克隆内存爆炸，且破坏 `PrefixIndex` 对原始符号定义链的依赖分析。
2. **不要在 Rust 侧无条件复刻 Z3 的 `push_ite_bv`（把 `extract`/`bvadd`/`concat` 强推入任意 `ITE` 内）**：实测表明 Z3 首次读中 25.5% 的调用属于节点不减反增的膨胀改写，把运算无条件推进深层共享 `ITE` 会制造大量新节点；只对“叶端全为常量”的小 `ITE` 推入或直接用 `KnownBits` $O(1)$ 提取即可。
3. **不要试图魔改或 Fork Z3 C++ 源码去做跨调用全局 `th_rewriter` 缓存**：正如 W 任务反例所揭示，Z3 `bv_rewriter` 内部部分规则读取 `ast::get_ref_count()`，强行跨生命周期缓存含 `ITE` 子图会引发隐蔽的引用计数相关行为漂移与 Context 内存泄漏；在 Rust 侧挡掉 93%+ 调用并对极少量残余用 `@isla_batch_B` 单次共享 `th_rewriter`，既零侵入又干净可靠。
4. **不要在 Rust 侧手写完整的复杂线性算术求解器（高斯消元／多变量不等式传递闭包）**：实测首次读里真正靠多变量算术抵消变成常量的比例低于 `0.05%`；单步常量右结合 `(x + c1) + c2 -> x + (c1 + c2)` + `KnownBits` 已覆盖 99% 常见偏移计算，真正复杂的多变量约束本就该留给最终的 SMT / 有限域阶段。
