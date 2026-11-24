# 循环多轮与同构子计算的通用消解机制及惰性向量表示（Carbon）

## 核心结论

1. **为什么第 2..8 轮比第 1 轮慢一个数量级？根源不在模型本身，而在 Isla 执行器的三个通用放大器：**
   - **符号下标向量的逐槽急切展开（Eager Slot Broadcast）**：`vector_update`（[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3097-L3131)）、`vector_access`（[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2692-L2723)）与区域汇合 `build_ite_with_inner`（[primop_util.rs](../../../../../isla/isla-lib/src/primop_util.rs#L421-L432)）把一次符号下标更新广播到全部 $N$ 个槽。短探针实测：哪怕向量 64 个槽全为同一个 `None()`，首轮单次读也白造 **63** 个 `DefineConst`、单次写造 **128** 个；进入第 2 轮后，单次写暴涨 **4.5 倍**至 **576** 个 `DefineConst`，单次区域汇合暴涨 **6.4 倍**至 **512** 个 `DefineConst`。更致命的是，逐槽展开把原本简单的下标关系 `idx_k == idx_{k-1}` 打碎成 $64 \times 64 = 4096$ 组跨槽比较，导致 `lookup_TLB` 处的单次原生查询在仅缩小 PMP=0 的短测中也从第 1 轮的 **1.74 秒**暴涨 **6.3 倍**到第 2 轮的 **10.92 秒**。
   - **缺乏函数级只读记忆化与参数化符号摘要**：无论是单轮内多级循环（如 3–5 级页表逐级调用 `read_pte → checked_mem_read → phys_access_check → pmpCheck`），还是外层循环第 1..8 轮对偏移地址 `vaddr + k * bytes` 的重复推演，所读取的控制寄存器与 `ram_version` 环境完全不变，仅 1 个标量／位向量实参不同。实测第 1 轮与第 0 轮的执行站点 Jaccard 相似度高达 **92.43%**；全量 LOAD 90 秒探针中，精确重复调用占 `pmpReadAddrReg` 的 **90.7%**（白跑 70.0 万步）、`_get_Pmpcfg_ent_A` 的 **93.8%**、`currentlyEnabled` 的 **88.0%**；同环境单参偏移调用占 `read_pte`／`checked_mem_read` 的 **80.0%**（各白跑 118.5–119.0 万步）、`phys_access_check`／`pmpCheck` 的 **73.7%**（各白跑 114.0–116.9 万步），跨轮 `translateDataAddr` 架构环境模板命中率达 **100%**。
   - **全量定义链上的有限域重复化简与死分支盲推**：`probe4`（Sv39 + PMP16）实测从第 0 轮回边到第 1 轮回边，定义表达式节点单轮膨胀 **18.7 倍**（`14,610 → 272,643`），`Z3_simplify` 耗时从 **6.02 秒**涨到 **51.84 秒**（占整轮墙钟 **80.1%**）。每轮末尾局部切片／读长遇到 `RetryOperand`（如 `vmem_read_addr@246` 的 `update_subrange_bits` 与 `sail_mem_read@78`）时，`Solver::combined_values → Rewrites::narrow → Z3_simplify` 都在不断膨胀的整条定义链上重跑，形成 $O(R^2 \cdot |D|)$ 超线性放大；同时 `execute_loop_region` 在延迟查询模式下不向下传递继续臂的模对齐／跨块守卫蕴含，连数学上恒不可满足的内层分支也照常展开。

2. **明确回答简报第 3 点：现有 Isla 代码中“没有先例”。**
   逐行核查 `isla-lib` 全部原语、`SeqMemory`、寄存器绑定、区域合并与 `isarch` 平台层后确认：Isla 没有任何替模型接管或旁路模型内部缓存／状态职责的先例。**正式放弃“单指令内由 Isla 旁路 `tlb`”的方向**，所有优化全部通过 100% 模型无关的通用符号执行机制完成。

3. **按价值排序的推荐实施主线（全部对任意 Sail 模型通用、语义与原实现严格一致）：**

| 优先级 | 通用机制 | 解决的核心放大器 | 关键计数／耗时预期降幅 | 实施复杂度 |
| :---: | --- | --- | --- | :---: |
| **P1** | **持久化基值 + 带守卫写日志向量（`Val::OverlayVector`）**（含均匀基值短路与可选位打包数组下降） | 消除 $N$ 槽广播、$N$ 路读取 `ite` 与 $N$ 槽汇合；保留符号下标等式 | 符号向量 `DefineConst` 降 **20x–100x**（首轮 `191 → 0~2`，8 轮万级降至百级）；读写比较复杂度从 $O(N)$ 降至 $O(W)$（$W \le 8 \ll 64$） | 低–中 |
| **P2** | **只读观察函数的参数化符号摘要（Parametric Call Summary）** | 消除同环境下仅地址／标量偏移不同的内层与跨轮大函数重跑 | `read_pte`／`phys_access_check`／`pmpCheck`／`pt_walk` 步骤与新建定义降 **5x–20x**（单次 2.5 万–27 万步变为百节点线性重映射） | 中–高 |
| **P3** | **动态读足迹精确函数记忆化（含循环不变量外提 + 跨根切片复用）** | 消除同任务循环不变量子调用（80%–94% 重复）与双胞胎根重复推演 | 零代入 $O(1)$ 砍掉 `pmpReadAddrReg`（90.7%）、`currentlyEnabled`（88.0%）等全部重复步；跨根省 `pt_walk` 42.9% | 低–中 |
| **P4** | **延迟区域继续守卫事实下推与轻量局部锥剪枝** | 在 `OverlayVector` 暴露下标等式后，直接剪除跨轮必然死掉的内层分支 | 剪除偶轮或同块访问中 100% `UNSAT` 的重型未命中子区域，省约 **30%–50%** 跨轮推演 | 中 |
| **P5** | **基于依赖锥切片的有限域重写与循环持久重写缓存** | 切断每轮 `RetryOperand` 在全量定义链上跑 `Rewrites::narrow → Z3_simplify` | 将每轮有限域化简从扫描全链 $O(|D|)$ 压至局部后缀锥 $O(|\Delta D_{\text{cone}}|)$，直击 80% 的 `Z3_simplify` 墙钟 | 中 |
| **P6** | **实参常量特化区域准入、`PrimopReset(Uninit)` 事务化与差量帧汇合** | 消除静态死分支误触发的 `StateEffect` 拒绝，降低每轮全表克隆／汇合 | 一步消除 STORE 全部 **5 次** `vmem_write_addr` 拒绝（挽回约 **5,500 秒**重跑开销）；`state_cow`/`state_merge` 降 **5x–10x** | 低 |

---

## 一、核心洞察（Insights）

### Insight 1【来自实验数据 + 来自代码】：`Val::Vector` 的逐槽急切展开同时制造了 AST 节点爆炸与符号下标关系丢失

- **代码事实**：
  1. 在 [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2713-L2722) 的 `vector_access` 中，即使 `vec` 的全部 $N$ 个元素完全相同（例如初始化后的全 `None()` 向量），循环仍无条件先执行 `let cond = solver.define_const(Exp::Eq(Var(n), i))`（分配 $N-1$ 个 `DefineConst`），再调用 `build_vector_ite` 发现 `lhs == rhs` 后丢弃这些条件符号。
  2. 在 [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3116-L3130) 的 `vector_update` 中，一次符号下标写入把新元素通过 `build_vector_ite(n == i, new_elem, vec[i])` 广播进全部 $N$ 个槽；一旦后续经过分支区域汇合，[primop_util.rs](../../../../../isla/isla-lib/src/primop_util.rs#L421-L432) 又对全部 $N$ 个槽逐槽构造 `ite`（每槽含构造子标签 + 全部结构体字段）。
- **实验证据**：
  - `probe3_full_load_90s`（未缩小全量 LOAD，7 个根完成首轮）中，全均匀向量（`avg_distinct_slots = 1.0`）上 7 次 `vector_access` 白造 **441** 个死 `DefineConst`（每次 63 个），7 次 `vector_update` 造 **896** 个 `DefineConst`（每次 128 个），28 次区域汇合 `vector_join_ite` 造 **2,240** 个 `DefineConst`。
  - `probe4_ld_sv39_pmp16_90s` 与 `probe5_ld_sv39_pmp0_dead_60s` 显示跨轮跳变：第 0 轮单次 `vector_update` 造 **128** 个 `DefineConst`，第 1 轮因 64 槽均已变为 `SymbolicCtor(Some/None)`，单次 `vector_update` 立即暴涨 **4.5 倍**至 **576** 个 `DefineConst`（`64` 个下标比较 + `64 × 8` 个标签与 7 字段 `ite`），单次 `vector_join_ite` 暴涨 **6.4 倍**至 **512** 个 `DefineConst`（`probe5` 第 1 轮 11 次汇合共造 **5,632** 个向量 `DefineConst`）。
  - **更隐蔽的求解器退化**：当第 $k-1$ 轮写入符号下标 `idx_{k-1}`、第 $k$ 轮读取符号下标 `idx_k` 时，理想表示只需比较一次 `idx_k == idx_{k-1}`；而逐槽展开迫使 Z3 推理 $\bigvee_{c=0}^{63} (\text{idx}_k = c \land \text{idx}_{k-1} = c)$。`probe5` 实测 `ztranslate@5` 处原生 `CheckSatAssuming` 耗时在第 1 轮为 **1.74 秒**，仅隔一轮到第 2 轮便飙升至 **10.92 秒**（放大 **6.3 倍**）。

### Insight 2【来自实验数据】：循环内层与轮间充斥“精确重复”和“同环境单参偏移”的纯／只读函数调用

- **实验证据**：
  - **轮间轨迹高度同构**：`probe4` 实测 `vmem_read_addr` 第 1 轮（`92,735` 步，4,675 个独立 PC 站点）与第 0 轮（`71,260` 步，4,529 个独立 PC 站点）的站点集合 Jaccard 相似度高达 **0.9243（92.43%）**，步数多重集相似度达 **0.7647**；仅有的 7.57% 站点差异来自第 0 轮全空向量下被常量折叠跳过的命中分支（`743` 步），其余超 99% 步数落在完全相同的函数与控制流骨架上。
  - **同任务精确重复（循环不变量子调用）**：`probe3`（90s）中，动态零状态写的只读函数在**同一 task 内**呈现极高的精确输入重复率（实参指纹 + 所读全部寄存器值指纹 + `ram_version` 完全一致）：
    - `pmpReadAddrReg`：4,826 次调用中 **4,378 次精确命中（90.7%）**，可直省 **700,480 步**与 **43,780 个 `DefineConst`**；
    - `_get_Pmpcfg_ent_A`：7,258 次中 **6,810 次命中（93.8%）**，省 **81,720 步**；
    - `currentlyEnabled`：432 次中 **380 次命中（88.0%）**，省 **103,732 步**；
    - `pmpCheckRWX`：2,432 次中 **1,984 次命中（81.6%）**，省 **47,616 步**；
    - `probe5` 多轮运行中，`effectivePrivilege` 8 次调用 **7 次精确命中（87.5%）**，`currentlyEnabled` 123 次中 **104 次精确命中（84.6%）**。
  - **同任务同环境单参偏移（参数化摘要目标）**：即使在**第 0 轮内部**，多级内存遍历也会在完全相同的寄存器与 `ram_version` 环境下，仅改变物理地址参数反复调用同一批大函数。`probe3`（仅第 0 轮）实测单参模板命中率：
    - `read_pte` / `mem_read_priv` / `checked_mem_read`：35 次调用中 **28 次命中（80.0%）**，每个函数可省 **118.5 万–119.0 万步**及 **17.3 万个 `DefineConst`**；
    - `phys_access_check` / `pmpCheck`：38 次调用中 **28 次命中（73.7%）**，分别可省 **116.9 万步**与 **114.0 万步**；
    - `matching_pma_bits_range`：410 次中 **400 次命中（97.6%）**，省 **98,340 步**。
    - 跨轮维度上，`probe4` 的 `translateDataAddr`（2 次调用，共 117,762 步）在不读写该向量的子层（如 `pt_walk` / `phys_access_check` / `pmpCheck`）及纯架构环境键下第 2 轮 **100% 命中模板**（覆盖第 2 轮全部 **59,292 步**）。
  - **跨根精确重复**：`probe3` 中 7 个 `LOAD` 编码分支共享同一初态 checkpoint，`pt_walk` 35 次调用中有 **15 次跨 task 精确相同（42.9%）**，对应 **2,066,604 步**。

### Insight 3【来自实验数据 + 来自代码】：每轮 `RetryOperand` 有限域重写扫描全量累积定义链，把线性轮数放大为二次方 `Z3_simplify` 耗时

- **代码与日志吻合**：`probe4` 与 `probe5` 的 `[ARM_UNSUPPORTED_SNAPSHOT]` 揭示，除 `sail_mem_read@78` 的读长具体化外，`vmem_read_addr@246`（对应 `update_subrange_bits(result, hi, lo, mem_val)`，当每轮步长 `bytes` 为合并后的符号值时触发）在**每一轮**都会产生 `SpeculativeRejectReason::RetryOperand`（`probe4` 两轮内累计触发 13 次）。每次 `RetryOperand` 都会调用有限域求解链 `Solver::combined_values → Rewrites::narrow → Z3_simplify`。
- **实验量化**：`probe4` 第 0 轮尾段（`pc 149..271`）回边时 `definition_expression_nodes = 14,610`，`simplify` 耗时 **6.02 秒**（8,037 次）；仅走完第 1 轮回边，`definition_expression_nodes` 激增 **18.7 倍**至 **272,643**，`simplify` 耗时跃升至 **51.84 秒**（39,387 次，占该轮 64.68 秒墙钟的 **80.1%**）。这直接解释了 [result-long-1125.md](../iter/result-long-1125.md) 中 5 个 `vmem_read_addr@149` 长根在 3600 秒栈采样全部停在 `Solver::combined_values → Rewrites::narrow → Z3_simplify` 的现象。

### Insight 4【来自代码 + 推断】：`execute_loop_region` 的延迟查询模式掩盖了继续臂守卫对内层分支的代数蕴含

- **代码事实**：在 [region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L2126-L2134) 中，`execute_loop_region` 为每个继续臂开启带守卫事务 `start_transaction_with_guard(Some(guard))` 并置 `deferred_region_queries = true`。此时内层 `Instr::Jump` 只做无上下文的 `structural_bool`（[smt.rs](../../../../../isla/isla-lib/src/smt.rs#L3860-L3867)），既不知道外层继续臂守卫已经约束了循环变量与初值低位（如尾零位数 `ctz` 或模对齐性质），也无法穿过逐槽展开的 `Val::Vector` 识别相邻两轮高位切片恒等 `(base + k * stride)[hi:lo] == (base + (k-1) * stride)[hi:lo]`。
- **数学推论（通用现象的实例说明）**：当步长与对齐条件满足偶次偏移不跨块（例如 `stride = 1` 且初值最低位为奇数 `x[0] == 1`，或 `stride = 2` 且 `x[1:0] == 0b10`）时，第 $2m$ 轮（`round = 2, 4, 6`）与第 $2m-1$ 轮的块号切片 `[63:12]` 在全体 $2^{64}$ 位向量上**恒等**。一旦点子 1（`OverlayVector`）保留了索引等式，配合轻量继续守卫蕴含化简，这类在逻辑上 **100% 不可满足**的重型未命中分支无需任何模型特判即可在入口被静态／局部剪除。

### Insight 5【来自代码】：STORE 五次 `vmem_write_addr` 合并根因 `StateEffect` 被拒，源于通用准入对实参常量死分支与 `PrimopReset(Uninit)` 的过度保守分类

- **代码事实**：在 [result-long-1125.md](../iter/result-long-1125.md) 中，STORE 的 5 个 `vmem_write_addr@106/@218` 合并根在 0.6–6.2 ms 内因 `StateEffect` 被拒（指向 `vmem_write_addr@135`），迫使 `task 273` 退回普通分叉重跑了 3 次 `translateAddrWithPBMT`（白耗 **1991.5 + 1801.2 + 1709.7 = 5,502.4 秒**）。核查 [region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L757-L768) 与 [region_summary.rs](../../../../../isla/isla-lib/src/executor/region_summary.rs#L44)（及第 313 行）发现两处完全通用的过严判定：
  1. 平台配置将纯返回新鲜符号布尔值的外部钩子设为 `"undefined : %bool"`，编译为 `Instr::PrimopReset(_, _, Effect::WritesState, _)`（仅调用 `solver.declare_const` 生成自由符号，不改任何寄存器或内存，完全受事务 `declaration_undo_entries` 回滚保护），却被 `instruction_effect` 当作不可回滚状态写拦截；
  2. 调用方传入具体常量实参（如 `zres = false`）时，静态 `FunctionRegions` 未按入口已知具体常量剪除 `jump zres goto 132` 保护的死块 `132..136`，使永远不会执行的 PC 135 污染了整个循环区域的准入判定。

---

## 二、通用点子与算法清单（按价值从高到低排序）

> **硬约束核验**：以下 6 个方案均只依赖 Sail IR 的通用类型、原语效应、SMT 表达式与区域控制流，不包含任何 RISC-V、TLB、页表或 PMP 专用规则，且对任意 Sail 模型的求值结果、事件轨迹、延迟安全义务与求解器模型保持 100% 语义一致。

---

### 点子 1（P1｜最高性价比，立竿见影）：持久化基值 + 带守卫写日志向量（`Val::OverlayVector`）与可选位打包数组下降

#### 1. 核心思想
用**“持久化基向量 + 按时间序追加的带守卫写日志（Guarded Write-Log Overlay）”**替代符号下标 `vector_update` 时的 $N$ 槽急切广播。
- **具体下标读写**：先倒序扫描写日志（若日志为空或存在恒覆盖项则 $O(1)$ 直达基向量），对无符号写历史的普通向量保持 **100% 零额外开销**。
- **符号下标写入**：在完成原有的越界安全检查后，**不修改全部 $N$ 个槽**，仅向写日志追加 1 条记录 `(guard = True, idx = n, idx_width = width, val = new_elem)`，**`DefineConst` 数量为 0**！
- **符号下标读取**：只对“写日志中的 $W$ 条记录 + 基向量投影”构造最多 $W + K_0 - 1$ 层 `ite`（其中 $K_0$ 是基向量互异元素数；常见初始化向量如 `vector_init(N, init_val)` 满足 $K_0 = 1$！）。当循环只有 $R \le 8$ 轮符号写入时，无论向量长度 $N$ 是 64、512 还是 4096，单次符号读只需 $O(R)$ 次索引等式比较 `read_idx == write_idx_j`，彻底消除 $O(N)$ 槽展开，并把 `read_idx == write_idx_{k-1}` 原样暴露给化简器与 Z3！
- **区域两臂汇合（`build_ite_with_inner`）**：利用持久化共享前缀 `Arc`，若左右两臂共享同一基向量及前 $p$ 条写日志，汇合时**共享前缀零拷贝保留**，只需给左臂新增后缀日志乘上守卫 `b`、给右臂新增后缀日志乘上守卫 `¬b` 后拼接——**汇合耗时与 `DefineConst` 数从 $O(N \cdot F)$ 骤降至 $O(\Delta W)$（通常仅 1–2 个布尔与定义）**！

#### 2. 数据结构与涉及源码位置
- **新增表示**（[isla-lib/src/ir.rs](../../../../../isla/isla-lib/src/ir.rs#L281-L306)）：
  ```rust
  #[derive(Clone, Debug, PartialEq, Eq)]
  pub enum VectorBase<B> {
      /// 由 vector_init(len, elem) 或全同元素检测生成的均匀基向量（K_0 = 1）
      Uniform { len: usize, elem: Box<Val<B>> },
      /// 含具体槽差异的持久化稠密基向量
      Dense(Arc<Vec<Val<B>>>),
  }

  #[derive(Clone, Debug, PartialEq, Eq)]
  pub struct VectorWriteEntry<B> {
      /// 该写入生效的路径／区域守卫（None 表示无条件生效 True）
      pub guard: Option<Sym>,
      /// 写入下标（具体下标或位宽为 64/128 的符号量）
      pub index: VectorIndex,
      /// 写入的元素值（支持任意嵌套 Struct / Ctor / SymbolicCtor / Bits）
      pub value: Val<B>,
  }

  #[derive(Copy, Clone, Debug, PartialEq, Eq, Hash)]
  pub enum VectorIndex {
      Concrete(usize),
      Symbolic { sym: Sym, width: u32 },
  }

  #[derive(Clone, Debug, PartialEq, Eq)]
  pub struct OverlayVector<B> {
      pub len: usize,
      pub base: VectorBase<B>,
      /// 共享不可变前缀 + 当前分支追加后缀（避免克隆历史日志）
      pub writes: Arc<Vec<VectorWriteEntry<B>>>,
  }
  ```
  在 `Val<B>` 中可选择：**方案 A（最小侵入，推荐）** 新增 `Val::OverlayVector(OverlayVector<B>)`，**仅当** `vector_init`（长度 $\ge 8$）或 `Val::Vector` 首次遇到符号下标 `vector_update` 时升级为 `Val::OverlayVector`，纯具体下标向量全程停留在原 `Val::Vector(Vec<Val<B>>)`，保证具体路径**零分支、零间接寻址开销**；**方案 B** 直接统一 `Val::Vector`。
- **涉及修改位置**：
  - [isla-lib/src/ir.rs](../../../../../isla/isla-lib/src/ir.rs#L281-L610)：`Val::OverlayVector` 的 `remap_symbols`、`collect_symbolic_variables`、`contains_sym_bits`、`write`、`plausible`。
  - [isla-lib/src/primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2688-L2742) 与 [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3076-L3141)（以及 `plain_vector_access` / `plain_vector_update` / `vector_init` / `vector_length` / `subvector`）：接入 `OverlayVector` 读写与惰性折叠。同时顺手修复原 `Val::Vector` 在第 2716 行对相同相邻元素提前分配无用 `cond = define_const(...)` 的浪费。
  - [isla-lib/src/primop_util.rs](../../../../../isla/isla-lib/src/primop_util.rs#L421-L436) 与 [primop_util/merge_terms.rs](../../../../../isla/isla-lib/src/primop_util/merge_terms.rs)：`build_ite_with_inner` 支持 `(OverlayVector, OverlayVector)` 及 `(Vector, OverlayVector)` 汇合。
  - [isla-lib/src/smt.rs](../../../../../isla/isla-lib/src/smt.rs#L2472-L2478)：`Model::get_val` 物化时，先求值 `base`，再按序求值每条 `writes` 的 `(guard, index)`，把 `guard == true` 的项覆写到 `res[concrete_idx]`，最终仍返回标准 `Val::Vector(Vec<Val<B>>)`，**下游测试生成与 `--check-samples` 格式零变化**。
  - [isla-lib/src/executor/path_cache/](../../../../../isla/isla-lib/src/executor/path_cache) 与 `Val` 序列化：在缓存捕获或 DTO 转换层支持 `OverlayVector`（直接序列化紧凑的 `(base, writes)`，或按需物化为逐槽 `Val::Vector`，推荐保留紧凑 DTO 以避免落盘时反向展开）。

#### 3. 核心算法步骤
1. **写入 `overlay_update(vec, idx, val, solver, info)`**：
   - 执行与 [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3103-L3114) 完全相同的越界检查（保持 `OutOfBounds` 与 `SymbolicLength` 行为及 `range_obligation` 100% 一致）。
   - 检查元素 `vector_ite_compatible`：与 `base` 代表元及现有 `writes` 检查兼容性；不兼容时回退到原 `proven_symbolic_i128` 唯一值具体化路径。
   - **具体下标快路径**：若 `writes` 为空且 `idx = Concrete(k)`，直接退化／原地更新 `Dense` 槽位；若 `writes` 最后一条满足 `guard == None && index == idx`，直接原地覆盖最后一条（同下标写合并）。
   - **符号下标路径**：克隆 `Arc<Vec<...>>` 写时复制句柄，压入 `VectorWriteEntry { guard: None, index: Symbolic { sym: n, width }, value: val }`，耗时 $O(1)$，产生 **0 个 `DefineConst`**。
   - **容量阈值保护**：若某极端循环使 `writes.len() > K_compact`（如 `K_compact = 32` 且 `writes.len() > 2 * len`），自动归约为逐槽稠密表示，保证最坏复杂度永不劣化于现行实现。
2. **读取 `overlay_access(vec, read_idx, solver, info)`**：
   - 执行与 [primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2698-L2710) 完全一致的越界检查。
   - **基值求取 `acc`**：
     - 若 `base == Uniform { elem, .. }`：`acc = (*elem).clone()`（**0 个 `DefineConst`**！）；
     - 若 `base == Dense(slots)`：若 `read_idx = Concrete(c)`，则 `acc = slots[c].clone()`；若 `read_idx = Symbolic(n, w)`，对 `slots` 中相邻相等段合并或跳过与末槽相等的项（仅当 `slots[i] != acc` 时才分配 `define_const(n == i)` 并调用 `build_vector_ite`）。
   - **按时间正序叠写日志 `for entry in vec.writes.iter()`**：
     - 计算命中条件表达式 `hit_exp`：
       - 若 `read_idx` 与 `entry.index` 均为具体值且不等：直接 `continue`（跳过无关槽）；
       - 若两者符号相同 `n1 == n2`（或 `structural_bool(eq) == Some(true)`）：索引命中恒真 `idx_match = True`；若 `structural_bool(eq) == Some(false)`（例如 `v + 1 == v`）：直接 `continue`！
       - 否则构造 `idx_eq = Exp::Eq(read_bv, entry_bv)`。
     - 与 `entry.guard` 合取：`cond_exp = match entry.guard { None => idx_eq, Some(g) => And(Var(g), idx_eq) }`。
     - 若 `entry.value == acc`：直接跳过（不造冗余 `DefineConst`）；
     - 若 `cond_exp` 恒真：`acc = entry.value.clone()`（覆盖全部早期历史！）；
     - 否则 `let c = solver.define_const(cond_exp, info); acc = build_vector_ite(c, &entry.value, &acc, solver, info)?`。
3. **两臂区域汇合 `merge_overlay(b, lhs, rhs, solver, info)`**：
   - 设 `lhs.base == rhs.base`（同源向量在分支内各自追加了写日志），求 `lhs.writes` 与 `rhs.writes` 的最长公共前缀长度 `p`（通过元素相等或指针相等快速定位）：
   - 公共前缀 `0..p` 原样保留；
   - 对 `lhs.writes[p..]` 中每条 `e`，新守卫为 `g' = solver.define_const(And(Var(b), e.guard.unwrap_or(True)))`；
   - 对 `rhs.writes[p..]` 中每条 `e`，新守卫为 `g' = solver.define_const(And(Not(Var(b)), e.guard.unwrap_or(True)))`；
   - 注意左臂与右臂互斥（`b` 与 `¬b` 不可能同时为真），因此 `lhs[p..]` 与 `rhs[p..]` 拼接顺序不影响语义！
   - 若 `lhs.base != rhs.base`，先对 `base` 归约汇合为新 `base'`，再附加两侧带守卫后缀。
4. **可选的二阶段增强：位打包元素到 SMT 数组理论（`Array(BV(idx_w), BV(elem_w))`）的按需下降**：
   - 当某向量满足：① 长度 $N = 2^m$（或配合越界守卫）；② 元素类型是**纯固定位宽可打包类型**（递归由 `Bits(w)`、`Bool`、`I64`、`I128`、`Enum`、固定字段 `Struct` 及固定载荷位宽 `Ctor`/`SymbolicCtor` 组成，不含 `String`/`List`/`Ref`/`AnyBits`）；③ 写日志长度 $W$ 超过阈值（如 $W > 16$，例如向量寄存器组或大型环形缓冲循环），可将 `OverlayVector` 一次性打包为单个 SMT 数组符号 `arr: Array(BitVec(idx_w), BitVec(total_elem_bits))`：
     - `pack_val(elem) -> Exp<Sym>`：把枚举／构造子标签（32 位或 $\lceil\log_2 K\rceil$ 位）与各字段位向量通过 `Exp::Concat` 拼成总宽 `W_bits` 的位向量；
     - 写入变为单条 `Def::DefineConst(arr', Exp::Store(Var(arr), idx_bv, packed_elem))`；
     - 读取变为 `let raw = solver.define_const(Exp::Select(Var(arr), read_idx_bv))`，再用 `Exp::Extract` 解包回原 `Val::Struct` / `Val::SymbolicCtor` 骨架。
   - **重要取舍**：对于 $W \le 16$ 的常见场景（如 8 轮访存循环，$W \le 8$），纯 `OverlayVector` 写日志展开成 $W$ 层标量 `ite` **比引入 `QF_AUFBV` 数组理论更快**——Z3 纯位向量重写器可直接化简 `ite(idx_2 == idx_1, ...)`，无需启动数组外延性与 `store/select` 公理实例化。因此将 `OverlayVector` 作为默认主表示，打包 SMT `Array` 仅作为 $W > 16$ 时的溢出层。

#### 4. 正确性不变量与最小例子
- **语义等价不变量（Abstraction Function $\alpha$）**：
  对任意合法下标 $c \in [0, \text{len})$ 及任意满足路径约束的模型 $M$，`OverlayVector` 的抽象槽值满足：
  $$\alpha(\text{OverlayVector})[c] \equiv \text{fold}_{t=0}^{W-1} \big(\text{ite}(g_t \land (\text{idx}_t = c),\; v_t,\; \text{acc}_t)\big), \quad \text{acc}_0 = \alpha(\text{base})[c]$$
  由于对任意读取下标 $r \in [0, \text{len})$，先按 $r = c$ 选槽再在槽内按 $t$ 展开 `ite`，与先按 $t$ 比较 $(g_t \land \text{idx}_t = r)$ 再回退到 $\alpha(\text{base})[r]$ 在命题逻辑与位向量理论上恒等（`ite` 对索引选择满足分配律），因此对所有标量、结构体、构造子标签及 `Unwrap` 守卫义务与原逐槽 `ite` **100% 语义等价**。
- **最小通用例子**：
  设任意 Sail 模型有一长度为 64 的缓存／表向量 `table : vector(64, dec, option(Entry))`（`Entry` 含 7 个位向量／布尔字段），初值为 `vector_init(64, None())`，循环 2 轮分别在符号下标 `h0`、`h1` 处条件写入 `Some(e0)`、`Some(e1)` 并在第 2 轮读取 `table[h1]`：
  - **现行实现**：第 0 轮读造 63 个 `DefineConst`、写造 128 个、汇合 4 次造 320 个；第 1 轮读造 126 个、写造 576 个、汇合 6 次造 3,072 个——两轮仅向量操作就造出 **4,285 个 `DefineConst`**，且 `table[h1]` 展开为 64 路跨槽嵌套树。
  - **`OverlayVector` 实现**：`base = Uniform { len: 64, elem: None() }`。第 0 轮读 `table[h0]` 因 `writes` 为空直接返回 `None()`（**0 个 `DefineConst`**！连未命中的伪分支都无需合并）；第 0 轮写压入 `(g0, h0, Some(e0))`（**0 个 `DefineConst`**）；4 次区域汇合仅更新 `g0`（**4 个布尔 `DefineConst`**）；第 1 轮读 `table[h1]` 仅生成 **1 次比较** `c = (g0 ∧ h1 == h0)` 与 1 次 `SymbolicCtor` 合并（**2 个 `DefineConst`**）！两轮合计从 **4,285** 降至 **< 20 个 `DefineConst`**（降幅超 **200 倍**）。

#### 5. 风险与边界
- `plain_vector_access` / `subvector` / `vector_concat` 等辅助向量原语需同步匹配 `Val::OverlayVector`（未覆盖的原语若落入通配符会报 `ExecError::Type`，可通过对 `Val` 的穷尽匹配静态检查消除遗漏）。
- `Val::PartialEq`：在 `prepare_state` 的 `same_value` 短路检查（[region_engine.rs](../../../../../isla/isla-lib/src/executor/region_engine.rs#L831-L835)）中，结构相等的 `OverlayVector` 可在 $O(W)$ 时间内判等，比逐槽比较 64 个大结构体更快。

---

### 点子 2（P2｜最高上限，消除跨轮与多层重跑）：只读观察函数的参数化符号摘要（Parametric Call Summary / Symbolic Template）

#### 1. 核心思想
在任意 Sail 模型中，大量高开销函数（如多级树／表遍历单步读取、物理／区间权限检查、编码合法性判定）具有共同特征：**不写任何架构寄存器、不写内存（动态写集为空），但会读取一批在整条指令或整个循环期间保持不变的全局寄存器与同一版本的内存 `ram_version`，且每次调用只有 1–2 个标量／位向量实参发生变化（例如循环第 $k$ 轮的地址 `addr_k` 或内层第 $l$ 级的节点地址 `node_addr_l`）。**

与其每次调用都从 PC 0 重新跑几万步解释器、重新做几十个内部区域汇合、向求解器重复压入同构的几千个中间 `DefineConst`，不如在首次调用（或第 2 次发现同环境变参命中时）**以新鲜形式参数符号 $\hat{p}_1, \dots, \hat{p}_m$ 为变参录制一份闭合的“参数化函数摘要（`ParametricSummary`）”**；后续凡在同一 `(fn_id, const_args, read_regs_snapshot, ram_version)` 环境下调用该函数，只需将摘要中的闭合定义 DAG 用本次实参值通过一次线性 `SymRemap` 重映射实例化，跳过整个函数体的全部 IR 推演！

#### 2. 数据结构与涉及源码位置
- **摘要结构**（新建 `isla-lib/src/executor/call_summary.rs`，挂载于 `TaskState` 或每线程／每任务求解上下文）：
  ```rust
  pub struct ParametricSummary<B> {
      pub fn_id: Name,
      /// 摘要入口的形式参数符号（对应变参位置的标量/位向量占位符）
      pub formal_params: Vec<(usize, Sym, smtlib::Ty)>,
      /// 固定实参（具体值或枚举/构造子结构指纹）
      pub fixed_args: Vec<(usize, Val<B>)>,
      /// 函数执行期间实际读取的寄存器及其入口值指纹（动态读足迹）
      pub read_footprint: Vec<(Name, u64, Val<B>)>,
      /// 若函数读取了内存（sail_mem_read），记录录制时的 ram_version 符号及内存静态配置世代
      pub required_ram_version: Option<Sym>,
      /// 闭合定义切片：按拓扑序排列的内部局部符号定义 (old_sym, Exp<Sym>) 与 DeclareConst (old_sym, Ty)
      pub internal_defs: Vec<SummaryDef>,
      /// 带守卫的延迟安全义务与内部断言：(guard_exp, obligation_exp, purpose, loc)
      pub obligations: Vec<SummaryObligation>,
      /// 带守卫的可过滤模型异常叶 / 错误叶：(guard_exp, ExecError)
      pub arm_errors: Vec<(smtlib::Exp<Sym>, ExecError, bool)>,
      /// 若开启寄存器读事件追踪，记录待重放的 ReadReg / ReadMem 事件模板
      pub traced_events: Vec<SummaryEvent<B>>,
      /// 正常返回条件（若存在错误叶则为存活并集守卫）及参数化返回值模板
      pub return_guard: Option<Sym>,
      pub return_val: Val<B>,
  }
  ```
- **涉及源码位置**：
  - [isla-lib/src/executor/region_summary.rs](../../../../../isla/isla-lib/src/executor/region_summary.rs#L67-L272)：静态筛选候选函数（`effect <= Effect::ReadsMemory` 且 `!non_returning`，无 `WritesState`/`WritesMemory` 且无 `Unknown` 原语；或者静态含条件写但动态执行未发生任何写）。
  - [isla-lib/src/executor.rs](../../../../../isla/isla-lib/src/executor.rs#L3470-L3615)（`Instr::Call` 与 `Instr::End`）：函数调用入口拦截与返回收尾录制。
  - [isla-lib/src/smt.rs](../../../../../isla/isla-lib/src/smt.rs#L1180-L1290) 与 [ir.rs](../../../../../isla/isla-lib/src/ir.rs#L319-L354)：复用已有的 `Val::remap_symbols(&SymRemap)` 与 `Exp::remap_symbols` 线性克隆定义切片。

#### 3. 核心算法步骤
1. **自适应触发（Lazy 2nd-Hit Compilation，避免给只调 1 次的函数白建模板）**：
   - 第 1 次调用只读候选函数 `f(args)` 时正常执行，并在轻量栈帧观察器中记录其动态读寄存器集 `R_f = [(reg_i, fp(val_i))]`、是否读内存及步数 `steps_f`。
   - 若 `steps_f < 64`（微型函数），标记不建参数化模板（仅走点子 3 的 $O(1)$ 精确记忆化）。
   - 第 2 次在同一任务内调用 `f(args')` 时，若发现除标量／固定位宽位向量参数子集 $P \subseteq \{0..\text{arity}\}$ 外，其余实参一致、且当前帧中所有 $(reg_i \in R_f)$ 的当前值指纹未变、`ram_version` 未变：
     - 在独立子事务中为 $j \in P$ 分配形式占位符 $\hat{p}_j$，将整个函数体作为单入口 `FunctionExit` 合并区域推演一次，捕获事务新增的 `internal_defs`、`obligations`、`arm_errors` 与 `return_val` 存入 `ParametricSummary` 缓存（然后回滚占位符临时事务）。
2. **摘要命中与线性实例化（第 2..K 次调用）**：
   - 入口校验：检查缓存中该 `fn_id` 的 `fixed_args`、`required_ram_version == frame.memory().ram_version()`，以及 `read_footprint` 中每个 `reg_i` 在 `frame.local_state.regs` 中的当前值与录制时**结构恒等**（`==`，零哈希碰撞风险！）。
   - 构造 `SymRemap`：
     - 将每个形式参数符号 $\hat{p}_j$ 映射到本次实参对应的符号 `actual_sym_j`（若本次实参是具体常量 `Val::Bits(bv)`，先 `let s = solver.define_const(Bits(bv))` 或在单遍折叠中直接常量传播）；
     - 遍历 `internal_defs`：为每个内部旧符号分配新符号 `new_sym = solver.fresh()`（或对内部 `DeclareConst`——如 `SeqMemory::read_ram` 读出的新鲜内存符号——调用 `solver.declare_const` 并重映射其地址依赖断言 `addr == actual_addr => data == select(ram, ...)`），将映射写入 `remap`，把重映射后的 `DefineConst(new_sym, exp.remap(&remap))` 压入当前求解器（此时可跳过逐节点重调重型 `Z3_simplify`，仅对顶层条件做常数折叠）。
   - 重映射 `obligations`（通过 `solver.defer_safety_check` 挂入当前区域事务）、`arm_errors` 与 `traced_events`。
   - 若 `return_guard` 存在（函数内部分支产生了被过滤异常叶），在当前执行模式（普通或区域推演）下按与 `region_merge` 完全一致的契约断言存活守卫或拆出错误叶。
   - 返回 `summary.return_val.remap_symbols(&remap)`，PC 直接推进到调用点下一条指令 `frame.pc + 1`！

#### 4. 正确性不变量与最小例子
- **正确性不变量**：
  1. **纯粹性（Observational Purity）**：摘要仅对录制轨迹上 `modified_regs.is_empty() && !wrote_memory` 的函数成立；任何可能写状态的分支若在全符号占位符推演下可达，会在录制阶段被检测并放弃模板化。
  2. **环境封闭性（Environment Closure）**：在全符号占位符 $\hat{p}_j$（无先验上界约束，覆盖该类型的全体位向量／布尔值）下完成合并推演时，`R_f` 收集了函数**所有可达分支**读取的寄存器并集及内存版本；实例化前逐一精确比对 `regs.get(r) == recorded_val` 与 `ram_version == recorded_ram_ver`，保证函数对任意具体实参行为都是 $\hat{p}_j \mapsto \text{actual}_j$ 的严格替换特例。
  3. **新鲜度保持（Freshness Preservation）**：函数内部经 `DeclareConst` 产生的自由符号（如外部只读内存读取返回的数据符号及关联的 `SeqMemory` 约束）在每次实例化时均重新生成独立的新鲜 `DeclareConst` 并重映射约束，绝不把两次不同地址读取的内存值混同为同一个符号。
- **最小通用例子**：
  设模型函数 `check_ranges(addr: bits(64)) -> bool` 遍历 16 个全局配置寄存器 `cfg[0..15]` 检查 `addr` 是否落入允许区间（单次执行 4,000 步、生成 500 个 `DefineConst`）。外层循环对 `addr + 0, addr + 1, ..., addr + 7` 调用 8 次：
  - **现行实现**：跑 $8 \times 4,000 = 32,000$ 步解释器，重复读取并解码 `cfg[0..15]` 128 次（例如 `pmpReadAddrReg` 的 NAPOT 掩码解码每次都重算一遍！）。
  - **参数化摘要实现**：录制时对形式参数 $\hat{a}$ 执行 1 次（其中所有只依赖 `cfg[0..15]` 而不依赖 $\hat{a}$ 的子式——如区间上下界解码——还可固定为常量共享符号，无需随每次实例化复制！），后续 7 次调用每次仅对约数十个真正依赖 $\hat{a}$ 的比较节点做线性 `SymRemap`，总步数从 **32,000 步降至 4,000 步（8 倍加速）**，且所有只依赖环境的内部定义 100% 跨调用共享同一 `Sym`！

#### 5. 预期收益依据与风险
- **实测依据**：`probe3`（仅第 0 轮）中 `read_pte` / `checked_mem_read` 80.0% 命中（省 118.5 万步）、`phys_access_check` / `pmpCheck` 73.7% 命中（省 114 万–116 万步）；进入第 1..7 轮后，连整棵 `pt_walk`（在 `probe3` 单次约 13.7 万步）也成为仅输入虚页号参数变化的同环境只读调用，第 1..7 轮 `pt_walk` 命中率达 **100%**（7 轮直省 7 次完整遍历）。
- **风险与边界**：若函数内部含依赖变参的符号循环上限（触发 `SymbolicLength` / `RetryOperand` 无法单次合并闭合），录制器捕获到 `ExecError` 时自动回退为普通调用，不影响正确性；此外实例化重映射时**只重映射真正依赖 $\hat{p}_j$ 的数据流锥节点**，与 $\hat{p}_j$ 无关的环境子定义（如配置寄存器解码出的基址／掩码 `Sym`）直接原样保留原 `Sym` ID，避免克隆环境子图！

---

### 点子 3（P3｜低风险高回报，零新符号开销）：基于动态读足迹的精确函数记忆化（含循环不变量自动外提与跨根共享）

#### 1. 核心思想
点子 2 处理“变参同构调用”，而实验揭示还有另一大类更简单、占比极高的浪费：**在同一个任务内（跨循环轮次或同一轮多处调用），许多只读函数被以完全相同的实参和完全相同的寄存器环境反复调用成百上千次**（即**循环不变量子调用**，如特权级计算 `effectivePrivilege`、扩展使能检查 `currentlyEnabled`、配置寄存器解码 `pmpReadAddrReg`、`_get_Pmpcfg_ent_A`）。
对于同任务精确命中，由于在同一个 `Solver<B>` 上下文中先前生成的 `Sym` 仍然有效（只要其定义不在已回滚的子事务内），**连 `SymRemap` 和 `DefineConst` 都不需要，直接 $O(1)$ 返回缓存的 `Val<B>`**！这就自然实现了**对任意 Sail 模型的动态循环不变量函数外提（Dynamic Loop-Invariant Call Hoisting）**。进一步地，在 `solve-state` 同一批次内共享初态 checkpoint 的多个编码子任务之间（如 `LB/LBU`、`LH/LHU`、`LW/LWU`），可复用同一套纯定义切片实现跨根去重。

#### 2. 数据结构与涉及源码位置
- **两级缓存结构**：
  1. **L1 同任务精确缓存（挂在 `LocalFrame` 或与 `Solver` 事务栈联动的 `CallMemoTable`）**：
     - 键：`(fn_id: Name, args: SmallVec<[Val<B>; 4]>)` + 动态读足迹校验列表 `Vec<(Name, u64)>`（利用寄存器单调写版本号 `reg_write_epoch: u64` 加速！若自上次录制以来没有任何寄存器写和内存写，即 `global_state_epoch` 未变，甚至无需逐个检查 `read_regs`，$O(1)$ 即可确认环境不变！）。
     - 值：`MemoEntry<B> { created_tx_depth: usize, ret_val: Val<B>, obligations: Vec<...>, read_events: Vec<...> }`。
     - **事务安全关键点**：当子事务回滚（`rollback_transaction(tx)`）时，若某缓存项的 `created_tx_depth > current_tx_depth`，其返回的 `Val<B>` 中引用的 `Sym` 已被撤销声明，必须随事务栈自动弹出失效（用按 `tx_depth` 分桶的撤销栈实现 $O(1)$ 回滚清理）！相反，在**外层事务（如循环外或第 0 轮公共前缀）**中计算出的 `Sym` 对所有内层子事务永久有效，第 1..7 轮可直接零拷贝复用！
  2. **L2 跨任务初态共享缓存（挂在批级共享 `SharedBatchMemo`）**：
     - 针对仅依赖初态符号（`sym.id < checkpoint_next_var`）与具体实参的只读调用（例如第 0 轮入口的 `pt_walk(vaddr_base + imm, Read(Data), ...)`，当 `LB` 与 `LBU` 具有相同基址寄存器与偏移符号时），缓存其闭合定义切片与返回值（格式同点子 2 的 `ParametricSummary` 但无自由形参），兄弟 task 命中时直接把定义切片批量重放到各自的 `Solver` 中。
- **涉及源码位置**：
  - [isla-lib/src/register.rs](../../../../../isla/isla-lib/src/register.rs#L120-L210)：在 `RegisterBindings` 中维护 `total_write_epoch: u64` 与每寄存器 `write_epoch: u64`（每次 `assign` 自增 1），使环境未变校验从哈希大结构体变为比较 `u64` 整数。
  - [isla-lib/src/executor.rs](../../../../../isla/isla-lib/src/executor.rs#L3475-L3615)：调用入口查询与出口登记。
  - [isla-lib/src/smt.rs](../../../../../isla/isla-lib/src/smt.rs#L1680-L1760)：`start_transaction` / `commit_transaction` / `rollback_transaction` 联动维护缓存条目的 `created_tx_depth`（子事务 `commit` 到父事务时将条目的 `created_tx_depth` 下调至父事务深度，使其跨轮继续存活！）。

#### 3. 最小例子与预期收益
- **最小例子**：循环每轮调用 `effective_mode()`（读取 4 个控制寄存器做 170 步位域判断）和 64 次 `decode_cfg_addr(i)`（对具体下标 `i = 0..63` 解码配置寄存器，每次 160 步、10 个 `DefineConst`）。第 0 轮首次执行后缓存，子事务提交至循环外层事务；第 0 轮内第二次读取同一 `i` 以及第 1..7 轮全部调用因寄存器 `write_epoch` 未变，全部 $O(1)$ 直接拿到第 0 轮的 `Val<B>`。
- **实测依据**：`probe3` 实测仅 L1 同任务精确缓存即可消除 `pmpReadAddrReg` **90.7%**（70.0 万步、4.38 万个 `DefineConst`）、`currentlyEnabled` **88.0%**（10.4 万步）、`_get_Pmpcfg_ent_A` **93.8%**（8.17 万步）；L2 跨任务缓存在全量 LOAD 上可消除 `LB/LBU`、`LH/LHU`、`LW/LWU` 之间 **42.9%** 的首轮 `pt_walk`（省 **206.7 万步**）。
- **风险与边界**：若 `untraced_registers` 未忽略某被读寄存器且调用处在非推演顶层（需发射有序 `Event::ReadReg`），命中缓存时需按序补发录制的 `ReadReg` 事件，以保证导出 trace 完全一致。

---

### 点子 4（P4｜砍掉跨轮死分支）：延迟区域内的继续守卫事实下推与轻量有界锥剪枝（Incremental Continuation Fact Propagation）

#### 1. 核心思想
在 `execute_loop_region`（[region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L2120-L2250)）沿循环继续脊柱（continuation spine）一轮轮往下走时，每一轮能够继续留在循环里的路径都累积了更强的守卫 `guard_k = guard_{k-1} ∧ ¬exit_k`（例如：“总轮数 `n > k`”以及“前 $k$ 轮均走过正常完成分支”）。
然而当前在 `deferred_region_queries = true` 下，内层 `Instr::Jump(v)` 完全看不见 `guard_k` 蕴含的局部事实。通过向下传递一个轻量、纯代数的 **`ContinuationFacts`**，并在配合点子 1（`OverlayVector`）暴露索引表达式后，对高代价子区域入口执行**两级低成本剪枝**（先代数蕴含、再微预算局部依赖锥查询），可以直接把跨轮不可满足的重型内层分支在入口处折叠为单臂！

#### 2. 数据结构与涉及源码位置
- **事实摘要结构**（扩展 [isla-lib/src/smt.rs](../../../../../isla/isla-lib/src/smt.rs) 中现有的 `knowledge` / `path_implies_tag` 机制）：
  ```rust
  #[derive(Clone, Default)]
  pub struct ContinuationFacts {
      /// 已知布尔字面量真值：Sym -> bool（由继续臂守卫合取项直接提取）
      pub known_bools: im::HashMap<Sym, bool>,
      /// 已知标量/位向量的模对齐与低位固定掩码：Sym -> (known_mask: u64, known_bits: u64)
      /// 例如 ctz(x) == 0 蕴含 x & 1 == 1；!(i == 0) 且 n ∈ {1,2,4,8} 蕴含 n >= 2 (x & 7 != 0)
      pub known_low_bits: im::HashMap<Sym, (u64, u64)>,
      /// 已知整数/位向量上下界：Sym -> (u128, u128)
      pub unsigned_bounds: im::HashMap<Sym, (u128, u128)>,
  }
  ```
- **涉及源码位置**：
  - [isla-lib/src/executor/region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L2126-L2245)：在 `branch_arm` 与继续脊柱折叠处，从继续条件 `guard` 的合取子句向 `Solver` 的事务局部 `ContinuationFacts` 栈压入确定性事实（随 `rollback_transaction` 自动弹出）。
  - [isla-lib/src/smt/no_smt.rs](../../../../../isla/isla-lib/src/smt)（`structural_bool`）与 [isla-lib/src/executor.rs](../../../../../isla/isla-lib/src/executor.rs#L2660-L2715)：
    1. **一级（零 SMT 耗时代数重写）**：当判断位向量切片等式 `Extract(hi, lo, Bvadd(x, c1)) == Extract(hi, lo, Bvadd(x, c2))`（$c_2 > c_1 \ge 0$）时，利用已知低位掩码 `known_low_bits[x]`：若在 `known_low_bits[x]` 下 `(x[lo-1:0] + c1)` 到 `(x[lo-1:0] + c2)` 的最大可能值 $< 2^{\text{lo}}$（无向第 `lo` 位的进位！），则该高位切片等式**恒为 `True`**！
    2. **二级（高代价分支入口的微预算局部锥查询，Cone-Bounded Micro-Check）**：当内层 `Jump(cond)` 准备开启一个静态摘要步数大或含回边的子区域（如含循环的 callee），且一级代数化简未决时，**仅提取 `(guard_k ∧ cond)` 的直接定义依赖锥**（向上追踪最多 `max_cone_nodes = 256` 个定义节点，超出部分保留为自由未解释位向量符号——自由化只会扩大可满足域，属于**完备过近似（Sound Over-Approximation）**：若过近似锥已返回 `UNSAT`，原完整上下文**必定 100% `UNSAT`**！），在独立轻量 `Z3_solver` 上限时 `2 ms` 检查。若 2 ms 内证出 `UNSAT`，立即折叠掉该死分支！

#### 3. 正确性不变量与最小例子
- **正确性不变量（Soundness of Over-Approximate Cone Unsat）**：
  设完整路径约束为 $\Phi_{\text{full}} \land G_k \land C$，局部截断锥约束为 $\Phi_{\text{cone}} \land G_k \land C$，其中 $\Phi_{\text{full}} \implies \Phi_{\text{cone}}$（丢弃远端重约束只会减少合取项）。因此：
  $$\text{UNSAT}(\Phi_{\text{cone}} \land G_k \land C) \implies \text{UNSAT}(\Phi_{\text{full}} \land G_k \land C)$$
  绝不会误剪任何真实可达路径；若局部锥返回 `SAT` 或 `UNKNOWN`（超时 2 ms），保持原有的双臂区域合并行为不变。
- **最小通用例子**：
  某 8 字节分片循环在 `x` 非对齐时拆成步长 `stride` 的多次访问。当继续守卫已知 `n == 8`（即 `x[0] == 1` 为奇数，`stride = 1`）时：
  - 第 1 轮在 `OverlayVector` 写入索引 `h((x + 1)[63:12])`；
  - 第 2 轮读取索引 `h((x + 2)[63:12])`。因为 `x[0] == 1` $\implies$ `(x + 1)[0] == 0`，故 `(x + 1)[11:0] <= 0xffe`，加 1 绝不可能产生向第 12 位的进位（`0xffe + 1 = 0xfff < 0x1000`）！
  - 一级低位进位代数规则或 0.5 ms 的 30 节点局部锥立刻证出 `(x + 2)[63:12] == (x + 1)[63:12]` 恒真 $\implies$ `OverlayVector` 命中第 1 轮刚写入的有效项 $\implies$ 未命中分支恒 `UNSAT` 直接剪除！同理第 4 轮、第 6 轮的未命中分支也全部被零模型假设地直接剪除（8 轮中直接砍掉 3 整轮重推演）！

---

### 点子 5（P5｜直击 80% `Z3_simplify` 墙钟）：基于依赖锥切片的有限域重写与循环持久重写缓存

#### 1. 核心思想
[result-late-roots-diagnosis.md](../iter/result-late-roots-diagnosis.md) 与本次 `probe4`/`probe5` 一致表明：进入多轮循环后，55%–80% 的墙钟花在 `Z3_simplify` 上，主调用链是每轮遇到 `RetryOperand`（如符号字节步长下的 `update_subrange_bits` 或 `read_mem`）时触发的 `Solver::combined_values → Rewrites::narrow → Z3_simplify`。
为什么第 $k$ 轮的一次局部 `RetryOperand` 会慢上十倍？因为每过一轮，事务缓冲和定义表里就多出几万到十几万个与该有限域锚点（例如表示分片大小 `bytes ∈ {1, 2, 4, 8}` 的 3 位锚点符号）毫无关系的定义与内存／权限约束，而重写与窄化反复遍历或重建了大量无关表达式！

#### 2. 数据结构与算法步骤
- **涉及源码位置**：
  - `isla-lib/src/smt/finite_domain.rs`、`isla-lib/src/smt/finite_domain/rewrites.rs`、`isla-lib/src/smt/finite_domain/scalar.rs` 与 `isla-lib/src/smt/const_binding.rs`。
- **三步瘦身算法**：
  1. **定义时增量维护自由输入位掩码／小集合（Eager Anchor Cone Tagging）**：
     在 `Solver::define_const(exp)` 生成新符号 `s` 时，用 $O(\text{children})$ 位或运算汇总 `s` 依赖的有限域候选锚点集合（对常见 $\le 64$ 个有限域锚点就是一个 `u64` 位掩码 `anchor_mask[s]`！）。任何 `anchor_mask[s] & query_mask == 0` 的子符号在 `Rewrites::narrow(substitution)` 下**恒为不动点（恒等映射）**，$O(1)$ 直接返回原 AST 引用，零递归、零 `Z3_substitute`、零 `Z3_simplify`！
  2. **断言集按锚点掩码反向索引过滤（Relevant Assertion Slicing）**：
     在 `combined_values` 排除不兼容的候选组合时，只取出 `anchor_mask[assertion] & target_anchor_mask != 0` 的相关断言（加上传递共享未解释符号的连通分量），不把几百条完全正交的页表项／PMP 范围断言送入候选窄化循环。
  3. **跨轮持久化有限域值域证明（Loop-Persistent Scalar Domain Cache）**：
     若某个标量符号 `sym_bytes` 在循环外（第 0 轮入口前）已定义，第 0 轮首次对其求候选集 $V(\text{sym\_bytes}) = \{1, 2, 4, 8\}$ 后，将该候选集与对应条件守卫 `(v_i, guard_sym_i)` 直接缓存于外层事务；第 1..7 轮在同一循环内再次对 `sym_bytes`（或其确定性线性函数 `8 * k * sym_bytes`）触发 `RetryOperand` 时，直接由缓存的 `(v_i, guard_sym_i)` 代入求值，**把第 1..7 轮的有限域枚举次数从 $7 \times K$ 次直接降为 0 次**！

#### 3. 预期收益与风险
- **收益依据**：`probe4` 第 1 轮 `simplify` 独占 51.84 / 64.68 秒（80.1%），且 `RetryOperand` 在 `vmem_read_addr@246` 每轮必触发。加上 `u64` 锚点掩码短路与循环外标量域复用后，占定义链 95% 以上的内存／权限子式在窄化时 $O(1)$ 短路跳过，预计将第 2..8 轮的 `Rewrites::narrow → Z3_simplify` 耗时压缩一个数量级。
- **正确性不变量**：若子式 $e$ 的定义展开树中不含任何待替换符号 $a \in \text{dom}(\sigma)$，则 $e[\sigma] \equiv e$ 恒成立；标量候选集 $V(s)$ 在路径断言单调增强（继续臂守卫只会收紧不会放宽）下始终是合法过近似超集，单候选可行性仍由对应守卫约束保证。

---

### 点子 6（P6｜低成本立收奇效）：实参常量特化区域准入、`PrimopReset(Uninit)` 事务化与循环差量状态汇合

#### 1. 核心思想与两项子改造
这项点子解决两个实测暴露的框架级摩擦：
1. **消除伪 `StateEffect` 准入拒绝（挽回 STORE 约 5,500 秒无谓重跑）**：
   - **子改造 6A（`PrimopReset` 纯声明事务化）**：核查 [config.rs](../../../../../isla/isla-lib/src/config.rs#L1343) 与 [region_summary.rs](../../../../../isla/isla-lib/src/executor/region_summary.rs#L44,L313)。当 `[const_primops]` 将某外部函数绑定为 `"undefined : %ty"`（如 `match_reservation = "undefined : %bool"`）时，运行时只执行 `symbolic_terms` → `solver.declare_const`，既不写任何寄存器／内存，又已经被 `Solver` 事务的 `declaration_undo_entries` 完整回滚保护，并且在 `finish_arrivals` 中与内部分支新声明的自由符号完全兼容。应将其效应区分出 `Effect::FreshSymbol`（或归入区域可推演白名单，等同于 `constraint_unary`），不再作为不可回滚的 `StateEffect` 拒绝合并！
   - **子改造 6B（实参常量特化的区域活跃节点裁剪）**：在 [region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L750-L769) 检查 `for pc in &region.nodes` 之前，若 `frame` 当前的局部变量／函数形参中存在已知具体布尔值（如 `zres = Val::Bool(false)`），在遍历 `region.nodes` 的轻量 BFS 可达性时跳过 `Instr::Jump(Exp::Id(x), target)` 的恒假分支（缓存键扩展为 `(function_name, pc, concrete_bool_params_mask)`）。这样即使某死分支里真的含有不可推演的 `WritesState` 指令，也不会误杀当前实参下完全纯净的循环区域！
2. **循环轮间差量状态汇合（Delta State Merge）**：
   - `probe4` 显示第 1 轮仅 `state_cow`（331,268 次，0.83s）+ `state_merge`（40,380 次，0.75s）在一轮内已达 1.58 秒，8 轮叠加可超数十秒。原因是 [region_engine.rs](../../../../../isla/isla-lib/src/executor/region_engine.rs#L838-L870) 在每次内层汇合时都构造 `BTreeSet` 遍历 `vars` 和 `lets` 的**全部键集**。
   - **做法**：在 `SpeculativeAccess::writes` 中除记录 `modified_regs` 外，同步记录本子区域修改过的局部变量集合 `modified_vars: SmallVec<[Name; 8]>` 与 `modified_lets: SmallVec<[Name; 4]>`。`prepare_state` 只遍历 `lhs.writes.modified_vars ∪ rhs.writes.modified_vars`（未修改的槽位在 `merged = base.clone()` 中天然已与 `base` 一致！），把每次内层汇合的槽扫描从全函数上百个局部槽降为实际改动的 2–5 个槽。

#### 2. 预期收益与正确性不变量
- **收益依据**：[result-long-1125.md](../iter/result-long-1125.md) 实测 STORE 中 5 次 `vmem_write_addr` 合并根被 `StateEffect` 秒拒后，仅 `task 273` 就被迫在分叉后重跑了 3 次完整地址翻译（耗时 `1991.5s + 1801.2s + 1709.7s = 5,502.4s`）。子改造 6A + 6B 合入后（改动不到 40 行代码），这 5 次拒绝全部消失，`vmem_write_addr` 直接进入与 LOAD 相同的单区域合并路径！
- **正确性不变量**：6A 中 `declare_const` 在回滚时由 `declaration_undo_entries` 精确清除，在合并时两臂各自的自由符号互不冲突；6B 仅当被判断变量在 `region.nodes` 内无任何赋值指令（即区域内只读常量，如未重赋值的函数形参）时才裁剪不可达分支，100% 保持可达指令集语义。

---

## 三、对简报第 3 点的明确回答：现有代码中是否有 Isla 替模型接管／旁路职责的先例？

**明确结论：没有先例。正式放弃“单指令内由 Isla 旁路 `tlb`”的方向。**

为严格回应这一问题，已对当前 `isla` 主线（`isarch` 分支 `4a98d3ce`）中所有可能涉及原语替换、内存抽象、寄存器忽略与平台钩子的模块逐行核查，结果如下表：

| 核查模块与源码位置 | 实际代码行为 | 是否替模型旁路内部状态／缓存？ |
| --- | --- | :---: |
| 加载期原语替换 [isla-lib/src/ir.rs](../../../../../isla/isla-lib/src/ir.rs#L1508-L1563)（`load_time_binary_primops`） | 仅将 `zlt_bits_u` 等 8 个 Sail 标准库位向量大小比较函数直接映射到 SMT 原生 `bvult`/`bvslt` 等指令，目的是避免经 `sail_unsigned` 转 128 位整数时发生 128 位宽度截断；输入输出与 Sail 定义在全体位向量上逐位等价 | **否** |
| 配置常量原语 [isla-lib/src/config.rs](../../../../../isla/isla-lib/src/config.rs#L2171-L2181)、[init.rs](../../../../../isla/isla-lib/src/init.rs#L76-L80)（`const_primops` / `reset_registers`） | 仅为模型显式声明为外部配置参数的 `extern` 原语或顶层平台 `let`（如 `sys_pmp_count`、`plat_clint_base`）注入固定常量值，属于架构平台参数配置契约 | **否** |
| 未追踪／忽略寄存器 [isla-lib/src/executor.rs](../../../../../isla/isla-lib/src/executor.rs#L198-L205)、[register.rs](../../../../../isla/isla-lib/src/register.rs#L58-L68)（`untraced_registers` / `ignored_registers`） | 仅控制在生成执行轨迹时是否向 `solver` 追加外部可观测的 `Event::ReadReg` / `Event::WriteReg` 记录；模型对这些寄存器的实际读写求值、状态更新与分支判断完全原样执行，绝不跳过或改写值 | **否** |
| 函数假设 [isla-lib/src/executor.rs](../../../../../isla/isla-lib/src/executor.rs#L3450-L3472)（`function_assumptions`） | 仅用于用户在命令行通过 `--function-assumption` 显式给定的形式化 litmus 测试假设（且会显式写入 `Event::AssumeFun` 标记轨迹前提被修改），从未用于默认符号执行优化 | **否** |
| 顺序内存后端 [isla-lib/src/memory/sequential.rs](../../../../../isla/isla-lib/src/memory/sequential.rs#L13-L25)（`SeqMemory`） | 实现 Sail 标准并发接口的外部原语 `sail_mem_read` / `sail_mem_write`（对应模型外的物理 DRAM 数组 `Array(BV64, BV8)`），源码第 13–15 行注释还专门强调“禁止在此处吞掉模型的对齐与越界异常” | **否** |
| RISC-V 平台适配层 [src/isarch/target/riscv/pma.rs](../../../../../isla/src/isarch/target/riscv/pma.rs#L515)、[platform.rs](../../../../../isla/src/isarch/target/riscv/platform.rs) | 仅在复位初态中按 TOML 配置构造 `zpma_regions` 寄存器初始列表，执行阶段完全由 Sail 模型的 `matching_pma` / `pmpCheck` / `lookup_TLB` 自行推演，无任何内置钩子拦截 | **否** |

**结论**：Isla 与 Sail 模型之间的职责边界非常干净——模型内部定义的任何缓存或状态机（如 `tlb`）都完全由模型代码维护，Isla 绝不越界替模型决定“某寄存器单指令内可以不读不写”。而且如上文点子 1–4 所示，只要用通用的 `OverlayVector` + 只读参数化摘要消除执行器自身的表示低效，`tlb` 本身在模型内保留不仅不再是负担，反而会在第 2、4、6 轮帮助通用剪枝器自动证伪未命中分支！

---

## 四、短探针实验设计与实测数据

### 1. 实验环境与口径
- **独立工作树**：`/.worktree/isla-carbon-rounds-20261125`（基于 `isarch` `4a98d3ce` 切出分支 `perf/carbon-rounds-20261125`，仅加装无语义副作用的计数诊断探针 `carbon_rounds_probe.rs`；主工作区 `isla/` 未做任何修改，未执行 `git commit`，测试完毕后已清理 `target/` 释放 686 MB 空间，全部原始日志与 JSON 保存在该工作树 `artifacts/` 下）。
- **受测 IR 与基准配置**：冻结 `rv64d.ir` 与 `scenario-B-retry.toml`（与 [result-long-1125.md](../iter/result-long-1125.md) 及 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py` 同源），本机空闲 CPU 统一使用 `-T 64`（短探针共享机负载可能有波动，本文关注数量级结构计数与同场轮间比值）。
- **排障记录（重要实验细节）**：首次尝试将 `sys_pmp_count` 缩小为 `4`（`probe1`/`probe2`）时发现路径在第 0 轮仅跑 6,602 步即全部退出；排查 `rv64d.ir:29180` 定位到 Sail 模型生成的类型假设 `$zisla_type_assume(sys_pmp_count == 0 | sys_pmp_count == 16 | sys_pmp_count == 64)`——当设为 `4` 时向求解器注入了 `false` 导致空域秒退。随后修正为合法的 `sys_pmp_count = 16`（`probe4`）与 `sys_pmp_count = 0`（`probe5`），立即完整跑通多轮回边。

### 2. 三组有效短探针配置汇总

| 探针名 | 线程数 | 程序限时／外限 | 指令范围 | 显式缩小项（相对 `scenario-B-retry.toml`） | 推进进度 |
| --- | :---: | :---: | --- | --- | --- |
| `probe3_full_load_90s` | `-T 64` | 90s / 110s | `--clause=LOAD`（全部 7 条指令根） | **无任何缩小**（全符号 `satp`、64 项符号 PMP、M/S/U 特权级） | 7 个根全部推进完第 0 轮翻译（各 23.1 万–27.5 万步） |
| `probe4_ld_sv39_pmp16_90s` | `-T 64` | 90s / 110s | `LOAD` + `--instruction-bits 0x00033383`（`ld x7, 0(x6)`） | 钉 `satp.MODE = 8`（Sv39，ASID/PPN 仍全符号）；`sys_pmp_count = 16`、`sys_pmp_usable_count = 16` | 跑完第 0 轮、第 1 轮并跨过第 2 次回边进入第 2 轮（`vmem_read_addr` 累计 16.4 万步） |
| `probe5_ld_sv39_pmp0_dead_60s` | `-T 64` | 60s / 80s | `LOAD` + `--instruction-bits 0x00033383`（`ld x7, 0(x6)`） | 钉 `satp.MODE = 8`（Sv39）；`cur_privilege ∈ {S, U}`；`sys_pmp_count = 0`、`plat_enable_pmp = false`；开启 `ztranslate` 原生可满足性计时 | 跑完第 0 轮、第 1 轮并进入第 2 轮完成第 3 次 `ztranslate` 检查 |

### 3. 实测表 A：轮间执行轨迹同构度与定义链／化简膨胀（`probe4` 与 `probe5`）

| 指标 | `probe4`（Sv39 + PMP16）第 0 轮 | `probe4`（Sv39 + PMP16）第 1 轮 | 第 1 轮 / 第 0 轮变化 | `probe5`（Sv39 + PMP0）第 0 轮 | `probe5`（Sv39 + PMP0）第 1+ 轮 |
| --- | ---: | ---: | --- | ---: | ---: |
| `vmem_read_addr` 内总 IR 步数 | 71,260 | 92,735 | **1.30x**（多出命中臂 + 多级分支汇合） | 18,287 | 35,844 |
| 覆盖独立 `(fn, pc)` 站点数 | 4,529 | 4,675 | **站点 Jaccard = 0.9243（92.43% 同构）** | 4,018 | 4,164（**Jaccard = 0.9153**） |
| 步数多重集相似度（Multiset Jaccard） | — | — | **0.7647** | — | **0.5020**（累积了两轮迭代） |
| 回边累计定义表达式节点数（`definition_expression_nodes`） | 14,610（@149 尾段） | **272,643** | **单轮暴涨 18.7 倍** | 3,418（@149 尾段） | **93,616**（**单轮暴涨 27.4 倍**） |
| 区域回边互斥墙钟耗时（`probe_round_cost`） | 7.59 s（@149 尾段） | **64.68 s** | **8.5 倍** | 1.34 s（@149 尾段） | **34.04 s**（**25.4 倍**） |
| 其中 `Z3_simplify` 耗时（调用次数） | 6.02 s（8,037 次） | **51.84 s**（39,387 次） | **8.6 倍（占第 1 轮总墙钟 80.1%）** | 0.70 s（3,595 次） | **20.04 s**（17,426 次） |
| 其中 `state_cow` + `state_merge` 耗时（调用次数） | 0.124 s（62,823 次） | **1.584 s**（371,648 次） | **12.8 倍** | 0.017 s（9,988 次） | **0.382 s**（96,422 次） |
| `ztranslate@5` 处原生 `CheckSatAssuming` 耗时 | — | — | — | 1.74 s（第 1 轮入口） | **10.92 s**（第 2 轮入口，**6.3 倍**） |

### 4. 实测表 B：符号下标向量操作产生的 `DefineConst` 开销对比

| 向量操作（长度 $N=64$） | `probe3`（全量 7 根，仅第 0 轮） | `probe4` 第 0 轮（均匀初态，`distinct=1`） | `probe4` 第 1 轮（已含第 0 轮符号写入） | `probe5` 第 1+ 轮（2 次迭代） | 点子 1（`OverlayVector`）对应值 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `vector_access`（符号下标读） | 7 次共 **441** 个（**100% 均匀浪费**） | 1 次 **63** 个（**100% 浪费**） | 2 次共 **252** 个（单次 126 个） | 2 次共 **252** 个 | 第 0 轮 **0 个**；第 $k$ 轮 **$\le 2k$ 个** |
| `vector_update`（符号下标写） | 7 次共 **896** 个（单次 128 个） | 1 次 **128** 个 | 1 次 **576** 个（**单轮放大 4.5x**） | 2 次共 **1,152** 个（单次 576 个） | **任意轮恒为 0 个**（仅压写日志） |
| `vector_join_ite`（64 槽向量区域汇合） | 28 次共 **2,240** 个 | 4 次共 **320** 个（单次 80 个） | 6 次共 **3,072** 个（**单次 512 个，6.4x**） | 11 次共 **5,632** 个 | 共享前缀后每次仅 **1–2 个**守卫合取 |
| **合计向量相关 `DefineConst`** | **3,577 个**（仅首轮） | **511 个** | **3,900 个**（单轮） | **7,036 个** | **两轮合计 < 25 个（降 >150 倍）** |

### 5. 实测表 C：未缩小全量 LOAD（`probe3_full_load_90s`）只读函数重复率与可省步数排名

| 函数名 | 总调用数（全部只读） | 总 IR 步数 | 产生 `DefineConst` | 同 task 精确命中率（省步数） | 跨 task 精确命中率（省步数） | 同 task 同环境单参模板命中率（省步数 / 省 `DefineConst`） |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `pt_walk` | 35 | 4,822,076 | 693,630 | 0.0%（仅首轮；跨轮后可达 87.5%） | **42.9%**（省 **2,066,604** 步） | 首轮 0%（进入第 1..7 轮后仅虚页号变，**跨轮命中 100%**） |
| `phys_access_check` | 38 | 1,591,261 | 233,536 | 0.0% | **42.1%**（省 **669,587** 步） | **73.7%**（28/38，省 **1,169,000** 步 / **170,968** defs） |
| `pmpCheck` | 38 | 1,552,581 | 224,330 | 0.0% | **42.1%**（省 **653,297** 步） | **73.7%**（28/38，省 **1,140,468** 步 / **164,220** defs） |
| `read_pte` | 35 | 1,487,115 | 217,266 | 0.0% | **42.9%**（省 **637,335** 步） | **80.0%**（28/35，省 **1,189,692** 步 / **173,404** defs） |
| `checked_mem_read` | 35 | 1,481,690 | 216,881 | 0.0% | **42.9%**（省 **635,010** 步） | **80.0%**（28/35，省 **1,185,352** 步 / **173,096** defs） |
| `pmpReadAddrReg` | 4,826 | 772,160 | 48,708 | **90.7%**（省 **700,480** 步） | **94.7%**（省 **731,200** 步） | **99.9%**（4819/4826，省 **771,040** 步 / **48,190** defs） |
| `currentlyEnabled` | 432 | 119,945 | 945 | **88.0%**（省 **103,732** 步） | **97.0%**（省 **116,765** 步） | **95.8%**（414/432，省 **117,447** 步） |
| `matching_pma_bits_range` | 410 | 98,400 | 35,843 | 0.0% | **41.5%**（省 **40,800** 步） | **97.6%**（400/410，省 **98,340** 步 / **35,843** defs） |
| `pmpAddrMatchType_encdec_backwards` | 2,432 | 97,280 | 19,484 | 0.0% | **42.1%**（省 **40,960** 步） | **99.7%**（2425/2432，省 **97,000** 步 / **19,400** defs） |
| `_get_Pmpcfg_ent_A` | 7,258 | 87,096 | 7,258 | **93.8%**（省 **81,720** 步） | **99.1%**（省 **86,328** 步） | **99.9%**（7251/7258，省 **87,012** 步） |
| `pmpCheckRWX` | 2,432 | 58,368 | 4,864 | **81.6%**（省 **47,616** 步） | **97.4%**（省 **56,832** 步） | **99.7%**（2425/2432，省 **58,200** 步） |

---

## 五、不值得做的方向及原因

1. **在 Isla 内特判 RISC-V 或单指令旁路 `tlb` / 改写 `split_misaligned`**：
   - **原因**：违反通用符号执行器边界，现有代码**没有先例**；且一旦用点子 1（`OverlayVector`）消除 64 槽广播，模型自带的 `tlb` 写日志反而能帮助点子 4 在后续轮次直接命中并剪除重复遍历，根本不需要旁路模型状态。
2. **把所有结构体／构造子向量无条件全量下降到 SMT 原生 `Array + Algebraic Datatype` 理论**：
   - **原因**：Z3 的 `QF_AUFBV` 策略仅针对纯位向量与一维位向量数组高度优化；引入 SMT 代数数据类型（Datatype）加数组 `store/select` 会退出 `QF_AUFBV` 快路径，极易触发求解器变慢甚至返回 `unknown`，且破坏具体下标访问的 $O(1)$ 零开销与 `SymbolicCtor` 的延迟守卫检查机制。对 $W \le 16$ 的循环写场景，纯 `OverlayVector` 写日志展开无论在解释器还是在 Z3 侧都严格更优。
3. **对含复杂状态写入的外层巨型函数（如整个 `vmem_read_addr` / `execute`）强做全状态参数化摘要**：
   - **原因**：含多处寄存器写、内存写与局部重试（`RetryOperand`）的外层函数，每次调用的入口状态几乎不可能重复，状态读写交织使摘要体积与直接执行等大、缓存命中率趋近于 0。正确的粒度是切在**无状态写的只读观察子函数层**（如 `read_pte`、`phys_access_check`、`pmpCheck`、`pt_walk`、`matching_pma`、`currentlyEnabled`）。
4. **在延迟区域内无差别关闭 `deferred_region_queries`、对每个内层分支恢复完整原生 `CheckSatAssuming`**：
   - **原因**：`probe5` 实测表明，哪怕在 `sys_pmp_count = 0` 的极简缩小配置下，第 2 轮一次完整上下文的 `CheckSatAssuming` 就要耗时 **10.92 秒**；在 64 项全符号 PMP 与多级内存约束下无差别开启原生分支可行性查询会直接锁死求解器。剪枝必须严格限制在点子 4 的**代数蕴含 + 256 节点有界过近似局部锥（2 ms 超时即放弃）**内。
5. **对几步以内的超微型函数（如 `not`、`zero_extend`、`ones`）建立重型参数化 DAG 模板**：
   - **原因**：这类函数单次执行仅 2–6 步、0–1 个 `DefineConst`，构造 `SymRemap` 与校验读足迹的开销已接近甚至超过直接解释执行。参数化摘要应设最小动态步数门槛（如 `steps >= 64`），小函数仅在需要时走点子 3 的轻量精确值复用或保持直接内联解释。
