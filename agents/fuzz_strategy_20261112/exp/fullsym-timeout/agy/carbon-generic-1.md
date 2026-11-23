# 从“逐点修复”转向通用机制：有限域体系重构与 Path Merge 能力优先级评估

## 总体结论（先结论后细节）

**用户的担忧成立：过去两天围绕位宽、切片与长度的 8 处热点修复中，只有底层 AST 投影/改写缓存属于通用基础设施，其余 5 处本质上都是针对特定原语或特定表达式形状的“救火补丁”。** 之所以修完一处立刻在下游冒出下一处（`pt_walk` 有符号比较 → 单锚点投影 → 超级页切片 → `zeros@0` → `sail_ones@1` → `zero_extend@0` → `within_clint@17` → `read_mem_byte_count`），根本原因在于当前 Isla 把本应**随推演臂单调携带的域与区间事实**做成了**每次遇到原语才从扁平全量断言重推的事后查询**，而且切换分支守卫时整表清空缓存、各原语各自硬编码一套残缺的范围收紧规则。

1. **有限域侧应收口为三项通用机制，停止按原语打补丁**：
   - **随臂携带的单调事实库（`ArmFactStore`）**：在定义、分支守卫推入、断言与区域汇合处增量维护每个符号的位向量区间、布尔真值与带选择原子的有限值集，采用与 `SolverSavepoint` 对齐的双轨撤销栈，切换子臂不再清空前缀断言缓存。
   - **具体化与范围证明的统一入口（`SymbolicScalarResolver`）**：统一接管所有自然数长度、位宽扩展、切片端点、窄化转换与数组/向量索引原语，固定执行“$O(1)$ 区间判界 → 当前臂守卫收紧后的有限域 → 延后区域互补拆分或安全义务 → 即时模式模型查询”四级流水线，彻底消除每个原语各写一套准入逻辑的分裂状态。
   - **作用域感知的增量选择图与分层改写缓存（`IncrementalChoiceDag` + `ScopedRewriteCache`）**：在联合推导前先用当前臂已知布尔事实剪除死分支（避免把已定守卫当自由输入展开出上百组伪组合），并复用已翻译的前缀断言 AST 与按依赖掩码索引的跨臂改写表。
2. **比继续追逐单个有限域慢点更紧迫的 Path Merge 引擎缺口有三项**：
   - 实测显示：合入错误叶增量回放（`442f9dce`）与 CLINT 修复（`28682378`）后，STORE 四个原始长根已在 550 秒内全部汇合、末窗 **81.0%** 活跃栈转为原生 Z3 可满足性检查；LOAD 七个原始长根已在 732 秒内全部汇合、750 秒后 **62.1%** 活跃栈转为原生 Z3 检查（单次分支查询最慢 398.9 秒），另有 2 个后继根在 `set_X@31` 因 `unknown_deferred_mode` 整根回滚、区域内存在 126 次 `union_payload`（`Poison` 对符号值）局部拆片，且 T64 后段约 **90% 核心空转**。
   - 因此，**局部化拒绝止损 + 构造子内嵌 `Poison` 合并修复**（切断“一处未支持原语炸毁几百秒已算前缀”与无谓拆片）、**根出口无关约束锥切片与跨子访问合并**（压制根汇合后的原生 Z3 查询风暴）、以及**允许携带断言的大粒度嵌套臂跨线程交付 + 提交期并行认证**（激活闲置核心），在推进完整 DAG 2 小时达标上的杠杆率高于继续修零星有限域个案。
3. **分四阶段默认关闭落地**：先用**阶段 1（局部止损 + `Poison` 合并 + 原语快慢序修正）**和**阶段 2（`ArmFactStore` + `SymbolicScalarResolver` 统一管线，下线 6 处旧特判）**清零 `unknown_finite_domain` 与整根误回滚，再用**阶段 3（`IncrementalChoiceDag` + 根出口约束锥投影）**和**阶段 4（大粒度带断言嵌套并行 + 并行认证）**攻克后段原生 Z3 风暴与多核饥饿。

---

## 1. 近期修复逐项盘点：通用机制 vs 个案补丁

下表按时间与调用链顺序盘点近期全部热点修复（代码位置相对仓库根目录，源码基线核对至 `isla` `28682378` 及在途工作树）：

| 序号 | 热点与提交 / 分支 | 改动位置 | 分类判定 | 为什么通用 / 为什么是个案（问题 → 代码事实 → 后果） |
| --- | --- | --- | --- | --- |
| 1 | `pt_walk` / `pmp` 有符号比较上界<br/>`ebd92a44` | [no_smt.rs](../../../../../isla/isla-lib/src/smt/no_smt.rs#L173-L402) | **半通用**<br/>（算子通用，数据源孤立） | **通用面**：对任意 Sail 模型的 `ULT/ULEQ/SLT/SLEQ/SGT/SGEQ` 做位向量区间抽象，无模型特化。<br/>**局限**：① `structural_comparison` 第 384 行要求比较至少一侧是字面常量，两符号比较（如 `low > high`）直接放弃；② `bitvector_range` 遇到符号变量只给全范围 `full`，**完全读不到当前臂已知的有限域或守卫收窄结果**，也不支持一般常量乘法（如 `level * 9`）。 |
| 2 | 单锚点投影三轮优化与分支候选索引<br/>`4880c857` / `9d19f35c` / `8f8a4371` | [finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L353-L400)、[prefix_index.rs](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L23-L186)、[projection.rs](../../../../../isla/isla-lib/src/smt/finite_domain/projection.rs#L19-L195) | **通用基础设施**<br/>（但缓存失效过粗） | **通用面**：无关断言一次化简、Z3 AST 依赖子式稀疏重建（`Z3_update_term`）与轻量布尔折叠适用于任意模型。<br/>**结构缺陷**：`PrefixIndex::guards_changed`（`prefix_index.rs:180-186`）在**每次进出带守卫保存点时将整个 `ProjectionCache`、`ProjectionAsts` 和 `domains` 全部清空**，树状区域每切换一次子臂就要重翻译数百条前缀断言。 |
| 3a | 超级页切片：上界水位、短路、去重与两代改写表<br/>`456d6dcd` | [prefix_index.rs](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L298-L321)、[rewrites.rs](../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L33-L157) | **通用基础设施** | 普通断言 `bounds` 按水位线增量求交、布尔树短路、`comparison_subjects` 共享子式去重与 `Rewrites` 两代纯 AST 改写缓存均与具体原语无关。但两代缓存跨过两层子臂即被冲刷。 |
| 3b | 超级页切片：关联 `Bounded` 端点保留特判 | [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L1801-L1858)、[symbolic_length.rs](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L201-L238) | **个案补丁**<br/>（仅限 `subrange_internal`） | 为防止高低端点各自单独调用 `concretize_proven_i128` 在延后区域触发强制查询，专门在 `subrange_internal` 写了 `preserve_correlated_bounded_endpoints` 和 `correlated_bounds_proven`。其他多参数原语（如 `slice_internal`）无此保护。 |
| 4 | `zeros@0`：活动大小比较守卫收紧 + `zeros/ones` 延后拆分<br/>`01849c22` | [finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L560-L603)、[symbolic_length.rs](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L542-L554) | **个案补丁**<br/>（绑定特定表达式形状与原语名） | ① `project_order_guard` 只认顶层（或 `Not`）的 8 种大小比较，且回溯操作数只穿透 `SignExtend/ZeroExtend/Extract/Var`（第 587 行）；守卫只要是合取式、构造子等式（如 `tag != Err`）或隔一层加减法即刻失效，直接导致紧随其后的 `sail_ones` 再次卡死。<br/>② `symbolic_length.rs:541-579` 只给 `"zeros" \| "ones"` 等 6 类名字配了 `OperandBounds`，其余 20 余个长度/索引原语拿到 `Bounded` 仍直接拒绝。 |
| 5 | `zeros(shift)@sail_ones`：返回标签守卫剔除负值 + `OperandBound` 传递<br/>`89cc7ce8` | [arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L147-L206)、[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L22-L26)、[symbolic_length.rs](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L656-L683) | **个案补丁**<br/>（按越界触发 + 单步传纸条） | ① `fork_symbolic_value` 第 672 行**仅当 `Bounded` 存在越界值时**才调 `refine_guarded_values`；若所有候选都在 `0..=u32::MAX` 内（如 `{9, 18, 27}`）但守卫其实已排除了 `9, 18`，既不在 `proven_symbolic_i128` 收紧唯一值，也不在分叉前剔除死候选，白跑不可达分支。<br/>② `OperandBound` 只挂在 `savepoints.last()` 且限定同一 `(sym, SourceLoc)`，跨一层调用或换一条指令立即失效。 |
| 6 | `zero_extend@0`：取最后一个活动守卫的比较变量联合求值<br/>`8893fa65` | [arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L275-L308) | **典型个案补丁**<br/>（强依赖守卫栈顶位置与裸 `Var`） | 第 275 行**只看 `transaction_conditions.last()`**，且第 299 行只认裸 `Exp::Var(sym)`、每次只配对单个符号。只要在掩码拆分臂和 `zero_extend` 之间多进一层无关 `if (flag)` 分支改变栈顶守卫，或者比较对象是 `Extract`，该补丁立即失明。 |
| 7 | `within_clint@17`：`i64 -> i128 -> i64` 往返窄化跳过<br/>`28682378` | [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L434-L453)、[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L440-L443) | **个案补丁**<br/>（掩盖了快慢检查倒置，未解下游需求） | 真正原因是 `integer_conversion_in_range` 第 438 行**把昂贵的全迹 `finite_domain(sym)` 排在了第 451 行 $O(1)$ 的 `structural_fits_i64(sym)` 之前**！`is_widened_i64` 只在顶层匹配裸 `SignExtend(64, _)`（隔一层 `Ite` 就失效），且没有把宽度值域传递给紧接着的 `read_mem_byte_count`，导致后继立刻在下一站停住。 |
| 8 | `read_mem_byte_count`：联合有限域断言输入掩码与自由绑定预筛<br/>`perf/read-mem-bytes-20261123` | `arithmetic.rs`（工作树候选） | **局部通用优化**<br/>（未治本） | 对 `combined_values` 内部减少无关替换键对任意模型有效；但仍未解决“把 96 个在当前臂已有定值的历史合并守卫当成自由输入重新建图”和“每次调用重翻译 940+ 条前缀断言”的根因。 |
| 9 | 对照项：错误叶共享段 `51c8aff0`、可撤销后缀增量回放 `442f9dce`、未判定分类 `ffd616bc`、循环形状扩展 `fbd2185a`、嵌套并行 `5dfc6f17` | `error_snapshot.rs`、`arm_error_replay.rs`、`error.rs`、`region_merge.rs`、`parallel_arms.rs` | **通用引擎机制** | 完全基于 IR 控制流、SMT 事件迹结构与错误语义，无模型或原语特化；其中 `442f9dce` 直接使 7 个 LOAD 长根首次在 738 秒内全部完成提交汇合。 |

---

## 2. 共同缺失机制的统一抽象与架构设计

上述第 1–8 项反复暴露的是同一个结构性缺口：**执行器在推演路径时丢弃了定义与守卫天然蕴含的局部值域/区间关系，等到原语需要具体值时，才倒着从全量历史事件重推，并用散落在各原语里的特判去弥补局部上下文的缺失。**

下面将其收口为三层正交、对任意 Sail 模型通用的机制（**M1 单调事实库 + M2 标量/长度统一解析器 + M3 增量选择图与分层缓存**）。

```mermaid
flowchart TD
    subgraph Exec["执行器与区域推演（region_merge / executor / primop）"]
        Def["DefineConst / DeclareConst"]
        Guard["区域入口 / 分支臂守卫 g / Assert / 死臂 ¬g"]
        Prim["任意需要范围证明或具体值的原语<br/>(zeros/ones/extend/slice/subrange/narrow/mem_bytes/index)"]
        Join["区域出口合并 JoinPlan (Ite) / 并行臂导入 RemoteArrival"]
    end

    subgraph M1["M1: 随臂携带的单调事实库 ArmFactStore（smt/fact_store.rs）"]
        DT["定义层轨迹 def_trail<br/>(无条件区间 + 有限关系表 GuardedFiniteSet)"]
        NT["作用域收窄轨迹 narrow_trail<br/>(活动守卫栈激活的布尔赋值 + 收窄区间/值集)"]
        AI["增量断言/守卫 AST 索引<br/>(进出子臂只 push/pop 守卫栈，不清空前缀缓存)"]
    end

    subgraph M2["M2: 统一标量与长度解析器 SymbolicScalarResolver（executor/scalar_resolver.rs）"]
        S1["第 1 级：O(1) 区间快速判界（覆盖转换/上下界）"]
        S2["第 2 级：读取 M1 当前臂已收窄有限域"]
        S3["第 3 级：按需触发 M3 增量联合选择图收紧"]
        S4["第 4 级：唯一值直接具体化 / 多值走 consumer 互补拆分（自动回写 ¬eq 收窄兄弟臂）"]
    end

    subgraph M3["M3: 增量选择图与分层改写缓存（smt/finite_domain/）"]
        DAG["IncrementalChoiceDag<br/>(先代入 M1 已知布尔值剪除死分支)"]
        SRC["ScopedRewriteCache<br/>(按依赖位掩码索引，跨子臂保留普通断言改写)"]
    end

    Def --> DT
    Guard --> NT
    Guard --> AI
    Join --> DT
    Prim --> S1 --> S2 --> S3 --> S4
    S2 <--> NT
    S3 --> DAG --> SRC
    S4 -- "拆分守卫 sym==v / sym!=v" --> Guard
```

### 2.1 数据结构设计

新增与改造模块均放在 `isla/isla-lib/src/smt/` 与 `isla/isla-lib/src/executor/` 下，不向 `LocalFrame` 塞入重型哈希表（避免每次分叉克隆帧时复制），而是与 `Solver` 现有的 `declaration_undo` 同构，挂载在 `Solver<'ctx, B>` 上通过双轨撤销日志实现 $O(1)$ 保存点进出：

```rust
// 位于 isla/isla-lib/src/smt/fact_store.rs [新增模块]

/// 精确模运算下的位向量双视角区间（同时维护有符号与无符号边界，width <= 128）。
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct BvInterval {
    pub width: u32,
    pub smin: i128,
    pub smax: i128,
    pub umin: u128,
    pub umax: u128,
}

/// 选择原子：标识一个二元分支条件或枚举标签判别式（纯 Rust 符号，不持 Z3_ast）。
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct ChoiceLiteral {
    pub sym: Sym,
    pub polarity: bool,
}

/// 带轻量选择溯源的有限候选条目：记录该位向量常量可由哪些小合取子句产生。
/// clauses 为 None 表示无法用浅层原子精确刻画（退化为纯保守上界成员）。
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GuardedValue {
    pub bits: Exp<Sym>, // 规范化 Bits64 / Bits 常量
    pub clauses: Option<SmallVec<[SmallVec<[ChoiceLiteral; 4]>; 2]>>,
}

/// 有限域精度等级：严格区分“已认证精确域”与“保守上界”。
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Precision {
    Exact, // 对应原 FiniteDomain::Known
    Upper, // 对应原 FiniteDomain::Bounded
}

/// 单个位向量符号在定义层的无条件基线事实。
#[derive(Clone, Debug)]
pub struct DefBvFact {
    pub interval: BvInterval,
    pub domain: Option<(Precision, Arc<[GuardedValue]>)>,
    /// 若定义为简单比较（如 s33648 := Bvsgt(SignExtend(level), 0)），记录比较结构供反向收窄。
    pub relational_def: Option<RelationalAtom>,
}

#[derive(Clone, Debug)]
pub enum RelationalAtom {
    BvCmp { op: BvCmpOp, lhs: Sym, rhs: SymOrConst },
    EqSym { lhs: Sym, rhs: SymOrConst },
    Alias { base: Sym, transform: UnaryBvTransform }, // SignExtend / ZeroExtend / Extract / AddConst / MulConst
    Not(Sym),
    And(Sym, Sym),
    Or(Sym, Sym),
}

/// 作用域收窄增量记录（随保存点或活动条件退出精确回滚）。
pub enum NarrowUndo {
    BoolVal { sym: Sym, previous: Option<bool> },
    BvInterval { sym: Sym, previous: Option<BvInterval> },
    BvActiveMask { sym: Sym, previous: Option<(Precision, BitSet)> }, // BitSet 标记 DefBvFact.domain 中仍存活的下标
}

pub struct ScopeWatermark {
    pub def_trail_len: usize,
    pub narrow_trail_len: usize,
    pub guard_ast_len: usize,
    pub cond_implications_len: usize,
}

pub struct ArmFactStore<'ctx> {
    /// 定义层无条件事实：内层保存点 commit 时保留，rollback 时按 def_trail 回退。
    def_facts: ahash::AHashMap<Sym, DefBvFact>,
    def_trail: Vec<(Sym, Option<DefBvFact>)>,

    /// 当前活动臂下的单调收窄覆盖层：保存点退出时按 narrow_trail O(Δ) 恢复。
    active_bools: ahash::AHashMap<Sym, bool>,
    active_intervals: ahash::AHashMap<Sym, BvInterval>,
    active_masks: ahash::AHashMap<Sym, (Precision, BitSet)>,
    narrow_trail: Vec<NarrowUndo>,

    /// 反向依赖邻接表：当 sym 的布尔值或区间收窄时，O(度数) 定位受影响的比较/派生符号。
    users: ahash::AHashMap<Sym, SmallVec<[Sym; 4]>>,
    users_trail: Vec<(Sym, usize)>,

    /// 分离存储普通断言 AST 与活动守卫栈 AST，彻底废除 guards_changed() 全表清空！
    assertion_asts: Vec<Z3_ast>,
    guard_asts: Vec<Z3_ast>,
    asts: ProjectionAsts<'ctx>,
}
```

同时：
- **区域到达帧轻量事实摘要 `ArrivalFactSummary`**（挂在 `LocalFrame` 的 `Option<Arc<ArrivalFactSummary>>`，默认 `None`，仅在关闭存活臂 `close_arm` 时为本区域实际写入的局部变量/寄存器生成）：
  `pub struct ArrivalFactSummary { pub slots: Vec<(Sym, BvInterval, Option<Vec<GuardedValue>>)> }`，纯 Rust 数据，支持 `SymRemap` 重命名。
- **统一原语解析请求（位于 `isla/isla-lib/src/executor/scalar_resolver.rs`）**：

```rust
pub struct ScalarRequest<'a> {
    pub operation: &'static str,
    pub sym: Sym,
    /// 原语自身的合法语义范围（如 zeros 为 0..=max，read_mem_byte_count 为 1..=u32::MAX/8，extension 为 src_len..=u32::MAX）。
    pub valid_range: Option<std::ops::RangeInclusive<i128>>,
    /// 原语是否已在当前路径完成越界保护（对应原 Established vs RequireWithin）。
    pub range_established: bool,
    pub location: SourceLoc,
    pub operands: &'a [Val<B>],
}
```

### 2.2 核心步骤

1. **定义合成（`add_event_internal` 遇到 `DeclareConst` / `DefineConst` 时正向增量计算）**：
   - 自由位向量 `DeclareConst(s, BitVec(w))`：登记全范围 `BvInterval::full(w)`，`domain = None`。
   - 常量、`SignExtend`、`ZeroExtend`、`Extract`、`Concat`、`Bvand`、`Bvor`、`Bvadd`、`Bvsub`、`Bvmul`、`Bvshl`、`Bvneg`：
     - **区间层**：直接由操作数 `current_interval` 经带溢出检查的模运算合成 `BvInterval`（一旦跨有符号/无符号回绕边界则置该视角为全范围）。例如 `SignExtend(64, x64)` 在定义瞬间就得到 `smin >= i64::MIN && smax <= i64::MAX`。
     - **有限关系层**：若操作数均具有有限 `domain`（且已知布尔条件已在 `active_bools` 中折叠），直接在位向量常量上求值并合并相同结果常量的 `clauses`（析取化简）；若组合规模超过即时展开阈值（注意：**不是丢弃或报错限制**，而是转为惰性引用！），保留 `domain = None` 并在 M3 的 `IncrementalChoiceDag` 中按需惰性遍历。
   - `Ite(cond, yes, no)`：
     - 若 `cond` 在 `active_bools` 已知为常量 `b`，直接继承对应分支的当前收窄事实；
     - 否则区间取 `hull(interval(yes), interval(no))`；若两侧均有有限集，则给 `yes` 的候选附上 `ChoiceLiteral(cond, true)`、给 `no` 的候选附上 `ChoiceLiteral(cond, false)` 后按常量值去重合并（因此即使经过 64 轮 `Ite` 合并字节宽度 `{1, 2, 4, 8}`，去重后的值集长度恒 $\le 4$，绝不发生 $2^{64}$ 爆炸！）。

2. **区域入口、分支守卫推入与断言收窄（`propagate_constraint` 工作表传播）**：
   - 当调用 `start_transaction_with_guard(Some(g))`、`with_transaction_condition(g)` 或在当前臂直接执行 `solver.assert(p)` 时，将 `(p, true)` 放入小型 FIFO 传播队列（队列只沿已有定义树有限步传播，DAG 无环，必终止）：
     - **`Not(a) = val`** $\implies$ 入队 `(a, !val)`；**`And(a, b) = true`** $\implies$ 入队 `(a, true), (b, true)`；**`Or(a, b) = false`** $\implies$ 入队 `(a, false), (b, false)`。
     - **布尔符号赋值 `Var(b) = val`**：写入 `active_bools[b] = val`（压入 `narrow_trail`），扫描 `users[b]`：任何 `GuardedValue` 若其所有产生子句都含有被置反的 `ChoiceLiteral(b, !val)`，立即清除该候选在 `active_masks` 中的存活位！
     - **等式与不等式**：
       - `Var(s) == Const(c)` 为真 $\implies$ 将 `active_intervals[s]` 与 `[c, c]` 求交；若 `s` 有有限集且不含 `c` 则标为空域（死臂），否则掩码只留 `c`，并把产生 `c` 的唯一必需子句反向入队（**自动反向约束上游模式选择符号！** 例如 `shift == 36` 唯一子句含 `sv57 = true`，立即推导出 `sv57 = true`，下游 `sv_width - 12` 直接缩为单值 `45`！）。
       - `Var(s) != Const(c)` 为真 $\implies$ 从 `s` 的 `active_masks` 中清除常量 `c`（消费者拆分 `remainder` 臂天然生效，彻底取代 `OperandBound`）；若剩余单值 `c'`，继续触发单值反向子句传播！
       - 大小比较（如 `Bvsgt(SignExtend(level), 0) = true`）$\implies$ 沿 `Alias` 逆映射收缩 `level` 的 `active_intervals` 至 `[1, smax]`，同步剔除 `active_masks[level]` 中 $\le 0$ 的候选，并触发 `users[level]` 中派生符号（如 `low_bits = ppn_size_bits * level`）的重掩码收紧！

3. **具体化与范围检查原语的统一四级求值（`SymbolicScalarResolver`）**：
   - **所有**整数窄化/转换原语（`i128_to_i64`、`sail_signed`、`sail_unsigned`、`op_signed`、`op_unsigned`）和**所有**具体长度/自然数/索引原语（`zeros`、`ones`、`extension`、`slice_internal`、`subrange_internal`、`replicate_bits`、`sail_truncate`、`sail_truncateLSB`、`read_mem_byte_count`、`vector_access` 等）统一接入 `SymbolicScalarResolver`：
     - **第 1 级（纳秒级 $O(1)$ 区间快路）**：对于只需证明“落在区间 $[L, U]$ 内”的检查（如 `i128_to_i64`、切片不越界、向量索引不越界），先查 `fact_store.current_interval(sym)`（兜底 `bitvector_range`）；若整个区间 $\subseteq [L, U]$，**立即证明通过（0 次有限域枚举、0 次 Z3 调用）**；若整个区间与 $[L, U]$ 无交集，立即判越界。
     - **第 2 级（微秒级 `ArmFactStore` 活动有限域读取）**：读取 `fact_store.current_domain(sym)`（已自动吸收全部祖先守卫、死臂排除与跨符号子句联动）。
     - **第 3 级（毫秒级增量投影 / 增量选择图回退）**：仅当 `sym` 的定义含 `ArmFactStore` 未即时展开的大规模算术图或前缀普通断言对候选有额外收窄时，调用 M3 的增量单锚点投影或 `IncrementalChoiceDag`；求得的结果回写缓存至当前作用域。
     - **第 4 级（统一决策与拆分）**：
       - 若候选集为空 $\implies$ 当前臂结构不可满足，返回 `Dead`。
       - 若候选集经 `valid_range` 检查全部合法：
         - 单值 `[v]`：若 `Precision::Exact` 或未发生守卫收窄（`!restricted`），直接返回具体值 `v`（非延后模式下 `Upper` 保留原有 `check_candidate_sat` 核验）；若在延后区域内发生过守卫收窄（`restricted`），向当前臂追加 `Assert(sym == v)` 后返回具体值 `v`（把可达性义务留给根出口统一认证）。
         - 多值 `[v_0, v_1, ...]`：在区域消费者内走 `retry_partition(sym == v_0, sym != v_0)`——左臂推入 `sym == v_0` 立即在 `ArmFactStore` 缩为单值 `v_0`；右臂推入 `sym != v_0` 自动在 `ArmFactStore` 划掉 `v_0` 留下 `[v_1, ...]`！
       - 若候选集为 `Upper` 且仍含越界值 `v_bad`（如某条真实错误分支上确实会给 `zeros` 传入负数，或前缀某条复杂非字面量断言尚未参与剪枝）：先对越界值单独做一次带前缀断言的增量残余核查；若全被前缀断言排除则继续上述合法分支；若仍可能越界，在允许 `arm_error_leaf` 或范围义务处拆出越界错误谓词 `in_range` vs `!in_range`，其余情况交回即时模式模型枚举或报告 `unknown_finite_domain`。

4. **联合推导的增量缓存与失效规则（M3：`IncrementalChoiceDag` + `ScopedRewriteCache`）**：
   - **建图前剪枝**：`IncrementalChoiceDag::build` 在遍历 `Ite(guard, yes, no)` 时，先查 `fact_store.eval_bool(guard)`（含 `active_bools` 与区间比较判真假）：已定为 `true`/`false` 的守卫**直接坍缩为对应单臂，绝不注册为 `Input`**！对自由输入符号 `sym`，直接读取 `fact_store.current_domain(sym)`（已剔除死候选）而非全迹重跑 `bounds()`。
   - **前缀断言 AST 复用**：不再执行 `prefix.assertions().map(|exp| self.translate_exp(exp))` 全量重翻译，直接借用 `ArmFactStore` 中持久维护的 `assertion_asts`（普通断言）+ `guard_asts`（活动守卫栈）。
   - **分层改写缓存与失效规则**：
     - 将 `ScopedRewriteCache` 拆为两层：**普通断言层 `base_rewrites`** 与 **活动守卫层 `guard_rewrites`**。
     - `base_rewrites` 的键为 `(assertion_ast: Z3_ast, masked_replacements: SmallVec<[(Z3_ast, Z3_ast); 4]>)`（其中 `masked_replacements` 只保留该断言经依赖位掩码实际包含的输入对）。**失效规则**：推入/弹出活动守卫（`start_transaction_with_guard` / `commit_transaction` 的守卫弹出）时，**`base_rewrites` 完全不失效**！只有发生 `rollback_transaction` 截断已缓冲普通断言、或 `rebindings > 0` 时，才清理受影响条目（或用固定内存水位 LRU 淘汰最老页，防止 Z3 AST 引用无限增长）。
     - `guard_rewrites` 仅缓存 `guard_asts` 上的改写，随守卫栈弹出轻量清理。

### 2.3 关键不变量

1. **保守超集不变量（Soundness of Upper Bounds）**：对任意存活模型 $M \models \Phi_{\text{prefix}} \land \bigwedge_{g \in \text{guards}} g$，对任意位向量符号 $s$，必有 $M(s) \in \text{current\_interval}(s)$ 且（若 `current_domain(s) = Some((_, vals))`）$M(s) \in \text{vals}$。任何单向蕴含收窄只删减必假候选，绝不漏掉真解。
2. **精确域单向升级不变量（No False Exactness）**：`Precision::Upper` 绝不因守卫剔除或区间交集而自动标为 `Precision::Exact`；只有当路径全部残余约束均为无冲突自由布尔字面量、或每个幸存候选均拥有已核验结构见证时才可标为 `Exact`。延后区域中因收窄而落为单值的 `Upper([v])` 必须伴随路径约束记录，交由最外层根出口 `check_deferred_assertions` 与 `check_candidate_sat` 最终认证。
3. **位向量模运算严格一致不变量（Bitvector Wrapping Fidelity）**：所有区间传递函数严格遵循固定位宽 $w$ 的二进制补码/无符号模 $2^w$ 语义；任何可能发生有符号溢出或无符号进位回绕的多值区间立即退回对应视角的全域 `Top`，禁止用数学整数 $\mathbb{Z}$ 不等式代替位向量不等式。
4. **作用域隔离与撤销精确性不变量（Scope Isolation & Exact Undo）**：子臂 $g$ 内基于假定 $g = \top$ 产生的 `narrow_trail` 收窄在子臂 `commit_transaction`（包装为 $\neg g \lor c$）或 `rollback_transaction` 退出时必须 100% 回退，不得污染兄弟臂 $\neg g$；唯有 `commit_dead_transaction`（已证 $g$ 不可达）向父作用域注入 $\neg g = \top$ 的单调收窄。
5. **Z3 Context 所有权隔离不变量（Context Ownership）**：`ArmFactStore` 与 `ScopedRewriteCache` 中持有的任何 `Z3_ast` 均通过本 `Solver` 所属 `Context` 的 `ProjectionAsts` 统一引用计数管理，`Drop` 时归零；跨线程传输的数据结构（`ArrivalFactSummary`、`RemoteArrival`）**零 `Z3_ast` 裸指针**。

### 2.4 与 Region 合并、回滚及并行臂（`SymRemap` / `RemoteArrival`）的交互

| 交互边界 | 具体处理协议 | 解决的关键问题 |
| --- | --- | --- |
| **内层保存点回滚**<br/>`rollback_transaction(tx)` | 按 `ScopeWatermark` 回卷 `def_trail`、`narrow_trail`、`users_trail`；`assertion_asts` 截断回 `tx` 前长度，`guard_asts` 弹出本层守卫；`base_rewrites` 保留 `tx` 之前的已发布断言条目。 | $O(\Delta)$ 恢复，无需重扫前缀，也不误删外层缓存。 |
| **内层带守卫保存点提交**<br/>`commit_transaction()` | **保留 `def_trail`**（SSA 定义全局有效）；**回卷本层 `narrow_trail`**（撤销仅在 $g$ 下成立的假定）；弹出 `guard_asts` 栈顶；将该臂新增断言在 `assertion_asts` 中更新为 `¬g ∨ c` 对应的翻译后 AST。 | 防止左臂 $g$ 的局部收窄污染右臂 $\neg g$，同时保留左臂内创建的符号定义事实。 |
| **死臂关闭提交**<br/>`commit_dead_transaction()` | 先回滚本臂临时保存点 `tx`，随后向父层断言 `¬g` 并立即调用 `fact_store.propagate_constraint(&¬g, true)`。 | 当消费者左臂 `len == 0` 跑完或某分支判死后，父层及后续兄弟臂自动划掉该值，无需 `OperandBound` 特判。 |
| **区域状态合并**<br/>`finish_prepared_region` / `fold_loop_exit` | 各存活臂在 `close_arm` 关闭保存点**之前**，提取本臂修改槽位的收窄后事实存入 `ArrivalFactSummary`。`join_terms::emit` 构造 `s_out = Ite(sel, v_L, v_R)` 时，用左臂的**臂内收窄域**（挂 `ChoiceLiteral(sel, true)`）与右臂的**臂内收窄域**（挂 `ChoiceLiteral(sel, false)`）合成 `def_facts[s_out]`。 | **根治“合并后脏值回流”**：例如右臂在 `level > 0` 下才返回正常值，合并后的 `s_out` 只携带正值与对应选择器，绝不再把死分支上的 `-9` 混回上界！ |
| **多汇合组拆分发布**<br/>`publish_join_groups` | 根出口拆成多组 $G_0 \dots G_{m-1}$ 时，每组断言其 `Var(selector_i)`，触发 `propagate_constraint` 自动激活本组对应的候选子集并屏蔽其余组。 | 分组继续向根外执行时（如 `within_clint` / `read_mem`），每组直接继承组内精确收窄后的宽度与地址区间。 |
| **并行臂导出与导入**<br/>`parallel_arms` + `SymRemap` + `RemoteArrival` | 1. **A → B（入口）**：B 在新线程 `Solver::from_checkpoint` 重放前缀时，`ArmFactStore` 随事件流确定性重建（或由 `ArmJob` 附带纯 Rust 快照免重算装载）。<br/>2. **B → A（汇合导入）**：`RemoteArrival` 新增纯 Rust 字段 `arrival_facts: ArrivalFactSummary`。在 `RemoteArrival::remap_symbols(&remap, ...)`（[region_arm.rs:289](../../../../../isla/isla-lib/src/executor/region_arm.rs#L289)）中，将 `arrival_facts` 内所有键 `Sym` 与 `ChoiceLiteral.sym` 经 `remap.get(sym)` 重命名。<br/>3. A 在 `import_arm_suffix` / `replay_events` 导入 B 事件流时，`DefineConst` 正常写入 `def_facts`，已加守卫的 `Assert` 不触发外层无条件收窄；B 的 `frame` 携带重命名后的 `arrival_facts` 进入 `finish_arrivals`，与 A 臂对称合并。 | 严守跨 `Context` 零 `Z3_ast` 传输红线；修正 `import_arm_suffix` 事后覆写 `transaction_event_guards` 的时序差；保证 T1/T2/T4 下符号编号、候选顺序与合并结果 100% 确定性一致。 |

### 2.5 复杂度对比

设前缀普通断言数为 $A$（LOAD 后段约 $600 \sim 950$），活动守卫深度为 $G$（约 $5 \sim 25$），目标有限候选数为 $C$（通常 $2 \sim 8$），底层合并选择开关数为 $M$（如 `within_clint` 实测 $M = 97$）：

| 操作场景 | 现状复杂度 | 新机制（M1 + M2 + M3）复杂度 |
| --- | --- | --- |
| 整数转换 / 范围边界检查（如 `i128_to_i64`） | 先跑全量 `finite_domain(sym)`：最坏 $O(2^{M_{\text{active}}} \cdot (A + G))$ | 第 1 级查 `BvInterval`：**$O(1)$** |
| 分支守卫推入 / 切换兄弟臂（`start_transaction_with_guard`） | 清空整张 `ProjectionCache` 与 `domains`，下次查询重翻译全部 $A$ 条断言：$O(A \cdot |E|)$ | 压入/弹出 `guard_asts` 栈顶 + 局部传播锥：**$O(|\text{cone}(g)|)$**（通常 $< 10$ 个符号），$A$ 条普通断言零重翻 |
| 由上游分支决定的长度/位宽具体化（`zeros` / `ones` / `zero_extend` / `read_mem_byte_count`） | 单锚点投影 $O(C \cdot A_{\text{rel}})$ + 失败后建图遍历 `refine_guarded_values` | 直接读 `ArmFactStore` 当前掩码：**$O(|D(s)|)$**（常数级，$4 \sim 8$ 个元素） |
| 确需跨断言联合推导（冷路径 M3） | 展开所有未化简 `Ite` 输入组合 $K_{\text{raw}}$（含已定守卫），重翻 $A$ 条断言：$O(K_{\text{raw}} \cdot A \cdot |E|)$ | 剪除已定布尔原子后仅剩 $K_{\text{live}} \ll K_{\text{raw}}$ 组，复用 `assertion_asts` 与掩码缓存：首查 $O(K_{\text{live}} \cdot A_{\text{dep}})$，跨子臂复查近似 **$O(K_{\text{live}} \cdot G)$** |
| 空间开销 | 每 Context 持有一份 `PrefixIndex` + 两代 `Rewrites` | 每存活 `Sym` 增加约 $48 \sim 80$ 字节纯数据事实（$5 \times 10^4$ 个符号仅约 $3 \sim 4\text{ MiB}$/线程），`ScopedRewriteCache` 设软容量页回收，内存严格有界 |

### 2.6 边界情况与反例风险防御

1. **反例风险 1：有符号减法或左移回绕导致假证明**
   - *场景*：64 位符号 `x ∈ [i64::MIN, 0]`，`x - 1` 回绕为正数 `i64::MAX`，若误判 `x - 1 <s 0` 会剪掉可达路径。
   - *防线*：`BvInterval` 的 `sub/add/mul/shl` 统一使用 `i128`/`u128` 精确检测是否越过 $[-2^{w-1}, 2^{w-1}-1]$ 或 $[0, 2^w-1]$；一旦越界且非单点常量，立即回退为 `BvInterval::full(w)`。对 128 位运算使用 `checked_add/sub/mul` 检测溢出。
2. **反例风险 2：把保守单值 `Upper([v])` 当成无条件恒真，漏掉死路径或错误域**
   - *场景*：路径前缀含非线性位运算约束 `popcount(x) == 3`，当前臂守卫将 `len` 收窄为 `Upper([9])`，但前缀与 `len == 9` 合取其实不可满足。
   - *防线*：严守不变量 2——延后模式下因收窄落为单值时必须向当前臂写入 `Assert(sym == 9)`，最终由根出口 `check_deferred_assertions` 和 `check_candidate_sat` 用完整原生 Z3 认证整条路径；若不可满足，根出口判 `ExitUnsat` 或剔除该组，绝不产出非法样本。
3. **反例风险 3：真实可达的越界长度被静默过滤而非报错**
   - *场景*：某指令在特定非法输入下确实会执行 `zeros(-1)` 或越界 `vector_access`，模型期望产生执行错误或断言失败，不能在有限域层直接 `retain(>= 0)` 把 `-1` 静默吞掉！
   - *防线*：`SymbolicScalarResolver` **绝不用 `valid_range` 盲目过滤 `Upper` 候选**（仅 `range_established == true`，即原语自身已在路径上断言或登记了边界义务时，才可交集裁剪）。对 `range_established == false` 且经守卫传播后仍存活的越界候选，必须走 `in_range` / `!in_range` 显式二元拆分，让越界侧进入原语真实触发错误叶或溢出分支。
4. **反例风险 4：同一 `Sym` 二次重绑定（`rebindings > 0`）**
   - *防线*：沿用 `PrefixIndex` 现有规则，检测到同一 `Sym` 重复声明/定义时递增 `rebindings`；`rebindings > 0` 期间 `ArmFactStore` 的跨事件查询一律返回 `None`/`Unknown`，回滚消除重绑定后恢复。
5. **反例风险 5：超过 128 位的宽位向量（如向量寄存器 256/512 位）或浮点/枚举类型**
   - *防线*：`BvInterval` 仅对 `width <= 128` 启用（长度、索引、地址与整数转换在 Sail IR 中均为 64 或 128 位）；`width > 128` 仍可携带 `GuardedValue`（基于 `Exp::Bits`），区间查询安全返回 `None`。枚举比较（如 `mode == Sv48`）在 `DefineConst(b, Eq(Var(m), Enum(e)))` 处登记为布尔选择原子，天然融入 `ChoiceLiteral` 传播，避免此前 `ones-shift` 遇到的枚举 sort 丢失问题。
6. **反例风险 6：Unknown 与超时处置红线**
   - *防线*：M1–M3 纯做确定性代数与结构推理；当结构信息不足需转交求解器而遇到延后阻挡、Z3 `UNDEF` 或超时时，原样产生类型化的 `unknown_finite_domain` / `unknown_deferred_mode` / `unknown_solver` / `path_timeout`，默认策略保持 panic / 区域拒绝，绝不吞错。

### 2.7 迁移路径：可被新机制替代并下线的旧个案清单

新机制通过 `[execution_limits.path_merge]` 下的默认关闭开关 `monotonic_fact_store = false` 与 `unified_scalar_resolver = false`（CLI：`--region-monotonic-fact-store`、`--region-unified-scalar-resolver`）先行接入。在配对夹具与 LOAD/STORE 探针验证等价且达标后，按下列清单清理旧个案代码：

| 旧个案代码位置 | 原用途 | 替代它的通用组件 | 安全下线条件 |
| --- | --- | --- | --- |
| `Solver::is_widened_i64`（[finite_domain.rs:440-443](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L440-L443)）及 [primop.rs:434-436](../../../../../isla/isla-lib/src/primop.rs#L434-L436) 调用 | `within_clint@17` 裸 `SignExtend(64, _)` 跳过 `i128_to_i64` 范围检查 | **M1 `BvInterval` + M2 第 1 级区间快路**（覆盖任意经 `Ite`/加减/扩展后仍落在 `i64` 内的表达式） | 22 项往返转换对照测试 + LOAD `within_clint@17` 零查询通过 |
| `Solver::project_order_guard`（[finite_domain.rs:560-603](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L560-L603), [705-714](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L705-L714)） | `zeros@0` 在派生锚点投影后扫描活动大小比较守卫 | **M1 `propagate_constraint`**（支持任意布尔组合、等式/不等式、大小比较与算术链正向/反向收窄） | `ptwalk_zeros_deferred_widths` 及正负臂夹具零强制查询通过 |
| `OperandBound` 及 `set_operand_bound` / `operand_bound`（[finite_domain.rs:22-26, 425-437](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L425-L437)、[transaction.rs:54](../../../../../isla/isla-lib/src/smt/transaction.rs#L54)、[concrete_values.rs:87](../../../../../isla/isla-lib/src/executor/concrete_values.rs#L87)） | `sail_ones` 拆分后给直接子保存点传一次剩余候选 | **M1 作用域收窄与死臂 `¬g` 自动传播**（`sym == v` 与 `sym != v` 推入时自动持久收窄该臂及所有子调用） | `SPLIT_RECOMPUTATIONS == 0` 计数夹具在跨函数调用下同样通过 |
| `Solver::refine_guarded_values` 中基于 `transaction_conditions.last()` 的单变量补算（[arithmetic.rs:269-309](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L269-L309)） | `sail_ones` 与 `zero_extend@0` 越界时临时建图重算守卫 | **M1 `ChoiceLiteral` 跨符号反向子句传播 + M3 `IncrementalChoiceDag`** | `ptwalk_bound_tests` 中 `ones(shift)` 与 `zero_extend`（含中间插入无关分支守卫的增强夹具）全绿 |
| `subrange_internal` 中的 `preserve_correlated_bounded_endpoints` 与 `correlated_bounds_proven`（[primop.rs:1801-1858](../../../../../isla/isla-lib/src/primop.rs#L1801-L1858)） | 防止切片高低端点各自进 `concretize_proven_i128` 丢失相关性 | **M2 统一规则**：多参数切片直接对 `width = high - low + 1` 与边界谓词走 `SymbolicScalarResolver`，不再对单侧端点盲调模型具体化 | 超级页切片 `@502`/`@516` 夹具及 LOAD 探针耗时不退化 |
| `symbolic_length.rs:539-581` 按原语名硬编码的局部 `bounds` 表 | 仅给 6 个原语名开放有限域范围拆分 | **M2 `ScalarRequest` 原语元数据表**（覆盖全部 20+ 个长度、转换与索引原语） | 全量 `symbolic_length` 与 `symbolic_finite_domain_tests` 通过 |
| `PrefixIndex::guards_changed` 中的全量清空（[prefix_index.rs:180-186](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L180-L186)） | 每次守卫变化推倒重建 `ProjectionCache` / `asts` / `domains` | **M1 分离式 `assertion_asts` + `guard_asts` 与 M3 `ScopedRewriteCache`** | 回滚、改绑、跨 Context 检查点重放单测与 Z3 引用零泄漏检查通过 |

**明确保留并复用的既有通用资产**：`no_smt.rs` 的位向量区间传递核心逻辑、`projection.rs` 的 `AnchorProjection::rebuild` 稀疏子树更新、`ProjectionAsts` 的 Context 引用保活封装。

---

## 3. Path Merge 自身能力缺口评估：哪些比继续修有限域热点更值得先做？

结合最新两场基线/候选实测（[result-within-clint.md](../iter/result-within-clint.md)、[result-errleaf-replay.md](../iter/result-errleaf-replay.md)、[result-load-1800.md](../iter/result-load-1800.md) 以及工作树报告 `result-loop-shapes.md`、`result-nested-parallel.md`），当前全符号 LOAD/STORE 的真实瓶颈画像已经发生质变：
- **STORE（T64, 600s）**：四个原始 `translateAddrWithPBMT@13` 根全部在 453–550s 成功汇合，峰值 RSS 仅 5.66 GiB；450–570s 末窗的 21 条活跃栈中 **17 条（81.0%）在原生 Z3 可满足性检查**，仍未跑完完整 DAG。
- **LOAD（T64, 1800s）**：七个原始 `translateAddrWithPBMT@13` 根全部在 611–732s 成功汇合，峰值 RSS 11.95 GiB；750s 之后全窗 **62.1% 活跃栈落在原生 Z3 可满足性检查**（仅 `vmem_utils.sail:183` 错误分支检查就累计耗去 2,458.57 线程秒，单次最慢 **398.90 秒**），2 个后继根在 `set_X@31` 因 `unknown_deferred_mode` **整根回滚**，区域内部记录到 **126 次 `union_payload` 局部汇合拒绝**，且 64 核机器后段仅有 **5–7 个活跃线程**。

据此对 Path Merge 自身五大能力缺口按**对“2 小时完整 DAG”目标的真实收益杠杆**排序评估如下：

### 优先级 P1（比继续修有限域个案更值得立即做）：运行中拒绝的局部化止损 + 构造子内嵌 `Poison` 合并修复

1. **运行中拒绝局部化（审查缺口 1 / P-E）**
   - **现状问题**：当前 `partial_commit_{finite_domain,solver,deferred_mode}` 仅处理三类原因在嵌套层的回退（且默认全关），而 `retry_operand`（原语操作数需分叉）、`symbolic_value_enumeration`、动态才暴露的 `state_effect` 以及最外层根深处的 `unknown_deferred_mode`（如 LOAD 后继 task 276/279 在 `set_X@31` 的拒绝）一旦触发，仍执行 `solver.rollback_transaction(tx)` **把整根已算完的数百秒工作全部清零重跑**（[result-partial-commit.md](../iter/result-partial-commit.md#L38-L54)）。
   - **为什么必须先做**：这是**爆炸半径隔离墙**。不补这堵墙，后续 347 个 clause 里任何一个冷门原语（如 CSR 读写、向量掩码、异常委托）遇到一次未覆盖的具体化或模式限制，代价都是整根归零。
   - **通用最小设计**：
     - **嵌套层**：将嵌套区域在**尚未产生不可回滚外部效应**前的 `retry_operand`、`unknown_deferred_mode`、`unknown_finite_domain` 及入口结构拒绝统一纳入局部退化（回滚该子层保存点，在父臂 `ReadyFragments` 中拆为互补双片段并在局部完成具体化分叉，不炸毁祖先事务）。
     - **最外层根**：当根区域内部已完成若干子合并（如已完成地址翻译子调用），在后续指令遇到不可推演屏障（如 `unknown_deferred_mode` 或非纯效应）且当前无未决延后安全义务（或先在切点执行一次 `check_deferred_assertions` 通过）时，提供 `commit_verified_prefix` 将切点前已合并帧与事件固化为普通检查点，从失败 PC 处按普通分叉继续，绝不退回根入口重算翻译（注：逐路径 `path_timeout` 严禁走此切点重置预算）。
2. **构造子内嵌 `Poison` 槽位合并修复**
   - **现状问题**：[result-load-1800.md](../iter/result-load-1800.md#L29) 证实，即使 `merge_poison_slots = true` 默认开启，LOAD 每个长根仍在 `pt_walk@167/@220/@236/@363/@269` 发生 **126 次 `union_payload` 局部拒绝**——原因是成功构造子的某个嵌套结构体字段（如 `ppn`）在一臂为未初始化 `Poison`、另一臂为 44 位符号值时，嵌套载荷合并未按“仅单侧有效初始化则取已初始化侧（受对应构造子活跃域约束）”递归消解。
   - **为什么值得立即做**：每次局部拒绝产生 `Separate` 多片段，都会让后续页表层、TLB 填充和出口检查的工作量直接乘以片段数！修好这一处纯状态合并规则，能同时减少下游有限域调用次数与 Z3 公式体积，改动小、收益确定。

### 优先级 P2（与统一有限域 M1–M3 并列核心）：根出口无关约束锥切片（COI Slicing）与跨子访问区域合并

- **现状问题**：`translateAddrWithPBMT` 作为合并根提交时，将 320 轮 PMP + 5 层 PTE 产生的数千条 `¬g ∨ c` 缓冲断言全量 `z3_assert` 进主 `z3_solver`（[transaction.rs:505-516](../../../../../isla/isla-lib/src/smt/transaction.rs#L505-L516)）。随后回到根外的 `vmem_read_addr` / `vmem_write_addr`（非对齐 `repeat` 循环），每一次普通分支查询（如 `vmem_utils.sail:183` 检查上次翻译是否出错）都在背负整座历史 PMP/PTE 公式山做增量位爆破，导致 STORE 末窗 81%、LOAD 后段 62% 时间全耗在原生 Z3 查询上，单次查询高达 398.9 秒！
- **为什么比继续抠有限域微秒级耗时更关键**：有限域优化只能加速**根内**推演；一旦出根进入原生 Z3 风暴，有限域优化对此 62%–81% 的耗时毫无作用。
- **通用设计方向**：
  1. **查询级无关约束锥切片（Cone-of-Influence Assumption Slicing）**：对根外分支可行性查询 `check_sat_with_for_branch(cond)` 与终态认证，不直接在累积了全部历史死分支残余的单一增量 `z3_solver` 上硬跑，而是从查询目标 `cond` 的符号集合出发，沿 `Solver` 的符号/断言依赖图提取可达约束锥 $\text{COI}(\text{cond})$（自动剥离与当前布尔结果无关的内部未引用分支残余和无关寄存器/内存历史），在干净的切片求解器上查询。
  2. **放宽含版本化 RAM 读写的顺序循环区域边界**：结合已具备的版本化 RAM 与条件读投影，让 `vmem_read_addr` / `vmem_write_addr` 这类“有限次重复调用翻译 + RAM 读写”的外层区域也能进入延后检查合并，避免每做一次子访问就出根做一次全量 Z3 认证。

### 优先级 P3（中后段吞吐倍增器）：带粒度门槛与断言传递的嵌套并行 + 提交期并行认证（审查缺口 3 / P-G）

- **现状问题**：`5dfc6f17` 虽已支持递归 help-first，但实测小夹具慢了 26%–27%（`result-nested-parallel.md`），且在真实长根上有两个致命卡点：① `transferable_nested_suffix`（[parallel_arms.rs:249-260](../../../../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L249-L260)）**一刀切拒绝任何含 `Def::Assert` 的嵌套存活臂**，导致含范围/标签断言的真实页表子臂跑完后返回 `None`、由 A 串行重跑；② 没有任务粒度门槛，几十条指令的微型菱形也新建 `Context` 全量重放前缀，重放开销远超并行收益。与此同时，T64 后段有 55+ 个核心闲置。
- **通用改进方向**：
  1. **解除嵌套 `Def::Assert` 禁令**：嵌套 B 臂产生的 `Def::Assert` 与 `DeferredArmAssertions` 带上 B 的相对守卫栈导出，经 `SymRemap` 重命名后在 A 的当前逻辑臂作用域内调用 `defer_assertion` / `guard_transaction_events` 重挂祖先前缀，消除 `serial_retry`。
  2. **静态/动态粒度准入**：仅对包含函数调用、深层子区域或预计指令规模超过阈值的大臂（如 Bare vs PTW、各层叶 PTE vs 递归 PTE）派发跨 Context 任务，小菱形一律留本线程执行。
  3. **提交期数据并行**：当全局有空闲线程槽时，将根提交期的 `publish_arm_errors`（如单根 427 个错误叶按批次切分）和根后独立分组的可满足性认证分发给空闲 worker 并行求解。

### 优先级 P4（当前已基本够用，暂缓深挖）：循环逐轮合并形状扩展（审查缺口 2 / P-F）

- **评估结论**：`fbd2185a`（`loop_fold_shapes` + 修复后的 `prefix_compact`）已在小夹具验证反向退出、嵌套分叉、寄存器写与版本化 RAM 写折叠及 `MergeHistory`/`LogicalArms` 回收；而在当前 LOAD/STORE 上，前五次 64 轮 `pmpCheck` 扫描的首折叠墙钟已压至 **39–76 秒**，不再是阻碍 2 小时达标的首要矛盾。只需在阶段 3 联调时复测开启 `loop_fold_shapes + prefix_compact` 对非对齐外层 `repeat` 循环的辅助效果，无需在当前阶段继续单独投入重构。

---

## 4. 分阶段落地顺序与可验证指标

所有阶段均遵循项目铁律：**不设步数/嵌套/片段/域大小上限；Unknown 与超时默认 panic/拒绝；不改 Sail 模型；Isla 保持模型无关；所有新能力走 `[execution_limits.path_merge]` TOML 与 CLI 标志且默认关闭先行；实验在 4090 / 指定节点按 `-T 32` 30s→120s 短探针起步，确认热点转移后再升 `-T 64` 600s/1800s/7200s，最后以 `--check-samples` / judge 签收语义一致性。**

活跃线程栈采样统一归并为**四大互斥热点家族**进行量化对比：
1. **`FD_Family`（有限域全族）**：`finite_domain`、`project_finite_values`、`bound`、`combined_values`、`finite_domain_bool`、`ArmFactStore` / `SymbolicScalarResolver`。
2. **`Native_Z3_Check`（原生求解族）**：`Z3_solver_check`、`Z3_solver_check_assumptions` 及其内部化/位爆破。
3. **`Replay_Translate`（回放与翻译族）**：`Solver::from_checkpoint`、`arm_error_replay`、`translate_exp`、非有限域 `Ast::simplify`。
4. **`Merge_Engine`（合并与执行引擎族）**：`prepare_state`、`fold_exit_frontiers`、解释器步进与事务管理。

### 分阶段路线图与量化验收表

| 阶段 | 落地内容与新增开关（默认 `false`） | 解决的目标问题 | 可验证指标（LOAD / STORE 长根墙钟、计数器与四大热点家族占比） |
| --- | --- | --- | --- |
| **阶段 1**<br/>止损隔离、构造子 `Poison` 修复与转换快路正序 | 1. 修正 `integer_conversion_in_range` 顺序：先跑 $O(1)$ `structural_fits_i64` 再跑有限域，扩展 `bitvector_range` 覆盖常量乘法与双符号差。<br/>2. 修复构造子嵌套结构体内的单侧 `Poison` 载荷合并（消除 `pt_walk` 内部无谓 `union_payload` 拆片）。<br/>3. 扩展嵌套局部降级覆盖无外部效应的 `retry_operand` / `unknown_deferred_mode` / `unknown_finite_domain`（开关：`partial_commit_non_effectful`）。 | 切断 `set_X@31` 等单点未支持导致的几百秒整根回滚；消除 `pt_walk` 126 次局部拆片乘法放大。 | - **计数器门禁**：LOAD 1800s 内 `pt_walk` 的 `union_payload` 局部拒绝从 **126 次降至 0 次**；后继根因 `unknown_deferred_mode` / `retry_operand` 导致的整根回滚从 **2 次降至 0 次**。<br/>- **墙钟指标**：T64 LOAD 原始 7 根全部提交汇合墙钟由 **732s 降至 $\le$ 550s**；STORE 原始 4 根汇合墙钟保持 **$\le$ 500s**；峰值 RSS $\le$ 12 GiB。<br/>- **语义门禁**：新老夹具 `equivalent_paths` 全绿，Unknown 默认 panic 测试全绿。 |
| **阶段 2**<br/>`ArmFactStore`（M1）+ `SymbolicScalarResolver`（M2）统一管线并退役 6 处个案 | 1. 实现双轨撤销的 `ArmFactStore`（区间 + `GuardedValue` + 选择原子正反向传播 + `ArrivalFactSummary` 跨合并与跨 `RemoteArrival` 传递，废除 `guards_changed` 全表清空）。<br/>2. 实现 `SymbolicScalarResolver` 统一接管全部 20+ 个具体长度/位宽/转换/索引原语。<br/>3. 验证等价后按 2.7 节清单**删除 6 处旧个案特判**（开关：`monotonic_fact_store`、`unified_scalar_resolver`）。 | 一次性根治 `read_mem_byte_count` 及后续所有长度/位宽原语的候选过宽与重复重推，终结“打地鼠”。 | - **计数器门禁**：全场 `unknown_finite_domain` 拒绝 **= 0**；`SPLIT_RECOMPUTATIONS` **= 0**。<br/>- **热点家族占比**：LOAD 末窗（1500–1800s）`FD_Family` 栈占比从 **100%（25/25，卡死在 `read_mem_byte_count`）降至 $<$ 10%**；全场 `FD_Family` 栈占比从 **47.0%（181/385）降至 $<$ 15%**。<br/>- **墙钟指标**：LOAD 五个后继任务全部越过 `read_mem_byte_count` 产出新认证终态（1800s 已认证正常终态由 **11 条显著增长**）；原始 7 根第五次 PMP 首折叠墙钟 $\le$ **50s**。 |
| **阶段 3**<br/>增量选择图缓存（M3）+ 根出口约束锥切片（COI Slicing） | 1. 实现 `IncrementalChoiceDag`（建图前按 M1 布尔真值剪枝）与 `ScopedRewriteCache`（跨子臂保留普通断言改写）。<br/>2. 为根外分支查询与终态认证增加符号依赖约束锥切片（开关：`solver.coi_query_slicing`），剥离已提交合并根内部的无关历史分支断言；联调开启 `loop_fold_shapes + prefix_compact`。 | 攻克原始根汇合后占比 62%–81% 的原生 Z3 查询风暴（如单次 398.9s 的 `vmem_utils.sail:183`）。 | - **热点家族占比**：STORE 后段与 LOAD 750s 后窗口中，`Native_Z3_Check` 单次查询 P99 耗时从 **398.9s 降至 $<$ 10s**，`Replay_Translate` 栈占比 **$<$ 10%**。<br/>- **墙钟里程碑**：**STORE 在 T64、$\le$ 1800s 内首次无错误、无未完成路径发布完整 DAG**；LOAD 在 1800s 内在途区域持续收敛、无超 300s 单次卡死查询。 |
| **阶段 4**<br/>粗粒度带断言嵌套并行 + 提交期并行认证与 2 小时全量签收 | 1. 允许嵌套 B 臂携带相对守卫下的 `Def::Assert` 经 `SymRemap` 导入 A，消除嵌套页表臂 `serial_retry`。<br/>2. 增加区域臂跨线程派发的粒度门槛，并支持利用空闲线程槽并行执行提交期错误叶批次认证与独立分组查询（开关：`coarse_parallel_arms`、`parallel_root_certify`）。 | 激活 T64 后段闲置的 ~55 个核心，消除长尾串行瓶颈，冲刺 LOAD/STORE 完整 DAG 验收。 | - **并行与热点指标**：T64 长根与后段窗口平均活跃工作线程数从 **5–7 提升至 $\ge$ 24**，`serial_retry` 比例 **$<$ 5%**。<br/>- **最终墙钟与质量签收**：全符号 **LOAD、STORE 均在 $\le$ 7200s（目标 $\le$ 3600s）内 0 panic、0 error、0 未完成路径生成完整 DAG**，峰值 RSS $<$ 32 GiB；导出初始 corpus 代表经 `--check-samples` / judge 双向核对前后态与期望结果 100% 通过。 |
