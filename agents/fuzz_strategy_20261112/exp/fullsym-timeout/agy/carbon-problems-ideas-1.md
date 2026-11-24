# LOAD／STORE 全符号 DAG 剩余问题核实与破局方案

## 总结论

**单靠已合入的增量重写（W，CPU −44%）与读长标量域保留（V），前态全符号的 LOAD 与 STORE 仍极难在 2 小时内跑出完整 DAG；真正卡住全局的不是单点慢查询，而是“多字节非对齐循环（最多 8 轮）× 每轮全套页表遍历与 64 槽符号 TLB 展开 × 每轮 7 次 64 条目 PMP 合并”的三重乘积，外加剩余 141 万次 `Z3_simplify` 里三处尚未堵住的源码级漏口。**

最新实测（V 工作树基于 `isarch@32028a56` 的真实 LOAD 运行记录）已经验证了这一点：合入增量重写后，五个多字节长根在 `vmem_read_addr@149` 的**第 1 轮耗时已从 762–796 秒降到 182–193 秒（提速约 4.2 倍）**，但进入**第 2 轮仅地址翻译阶段（`pt_walk`、`pmpRangeMatch`、`add_to_TLB@7`）就已经跑了 500–558 秒仍未走完**，还没进入第 2 轮 `mem_read`；而代码核实表明 `LW／LWU` 实际要跑 **4 轮**，`LD`（以及 STORE 中的 `SD`）要跑 **8 轮**。

下表先给出简报全部 6 项问题的核实结论总览，随后逐条按“判断 → 源码与数据依据 → 例子与影响 → 预期收益 → 风险与不变量 → 实现范围与顺序”展开，最后给出排重后的下一步行动清单。

| 编号 | 问题与想法 | 判断 | 核心结论（一句话） | 推荐优先级 |
| --- | --- | --- | --- | --- |
| 想法 1 | 五个长根跨根共享纯函数摘要 | **部分成立** | `translateAddrWithPBMT` 写 `ztlb` 且读内存非纯，`translateDataAddr` 依赖访问宽度 `width`；跨根只省并行核时（5→3 核）、**不缩短单根 `LD` 墙钟**，但改成**同根＋跨根共用的 `pmpCheck` 纯函数摘要**收益极大。 | **P1**（针对 `pmpCheck`）<br>**P3**（跨根翻译） |
| 想法 2 | 第 2 轮同页访问复用第 1 轮翻译／TLB | **部分成立**（揭出核心反优化） | 跨页非对齐真可满足，第 2 轮不能省掉跨页 `pt_walk`；但当前 64 槽符号 `ztlb` 不仅没省掉 `pt_walk`，反而让每轮**白跑一遍 64 层 `ITE` 的 `TLB_hit` 加 64 槽 `add_to_TLB`**，且 `vmem_tlb.sail:144` 有巨页哈希清零 bug，第 3..8 轮更在最多只跨 **2 页**的前提下重走 **8 次页表**。 | **P0**（稀疏符号向量＋两页翻译闭合） |
| 想法 3 | 重开阶段 3 切片／选择图；排查全量扫描 | **部分成立** | `coi_query_slicing` 在长根内 0 触发、根外每次新建 Solver 反慢 2.6 倍（**不重开**）；`incremental_choice_dag` 因每次 `Assert` 整表清空 `ChoiceGraph` 需先解耦；源码中另抓出 **4 处 $O(\lvert\text{Prefix}\rvert)$ 全量扫描与断崖清表**。 | **P1**（修 4 处全量扫描与双代淘汰） |
| 想法 4 | 后段 5/48 核空闲，做根内子问题或 `combined_values` 并行 | **部分成立** | `Z3_context` 严格单线程；`excludes_branch_candidate` 单次 `<5 ms` 跨 Context 搬运不划算，PTW 各级串行依赖；但**第 1 轮 `sail_mem_read@78` 单次 `combined_values` 仍耗 74–82 秒**，按搜索树顶层分支拆给空闲 `ArmReplay` 线程可行（入口 ~50 ms），但排在算法消解之后。 | **P2**（算法优化后仍 >15 秒再上） |
| 想法 5 | 剩余 141 万次 `Z3_simplify` 消解（`const_binding.rs:39`、`finite_domain.rs:647` 等） | **完全成立** | 抓出三处确定性源码漏口：① `finite_domain.rs:644` 调用 `.boolean()` **把所有位向量常量求值结果丢弃**（致 9.8 万次根内调用、90.4% 重复）；② `StructuralBoolCache` **未登记输出 AST 幂等映射**（致 `Rewrites::simplified` 84.2% 重化简前一步输出）；③ `DefineConst` 对别名／常量字面量无条件置 `pending = true`。 | **P0**（改动小、立竿见影，与 W 互补） |
| 想法 6 | 读代码发现的更大头问题 | **完全成立**（5 项关键发现） | ① **`LD／SD` 8 轮循环墙**（`LW／LWU` 4 轮）；② **`pmpCheck` 每轮最多调 7 次×64 条目**（`LD` 达 3,584 次迭代）；③ **64 槽符号向量 `Val::Vector` 二次方膨胀**；④ **第 1 轮读长 75 秒枚举**；⑤ **`LB／LBU` 在 `set_X@31` 因 `ZeroExtend(bv5) < 32` 未直判产生 4 次 `UnknownDeferredMode` 分裂终态**。 | **P0–P1** |

---

## 逐条核实与方案

### 想法 1：五个长根做的是重复的事 → 跨根共享纯函数调用摘要

- **判断**：**部分成立**。对 `pmpCheck` 这类真纯函数（且在单根内部重复调用数十次）**完全成立且高收益**；对 `vmem_read_addr@149` 整体及 `translateDataAddr` **不直接成立**，且单纯“跨根复用”在 48 核机器上**不能缩短最慢单根 `LD` 的墙钟时间**。

#### 1. 源码与数据依据（基于 `isarch@f0a1a6e8` 与冻结 `rv64d.ir`）
1. **7 个根的真实切分方式**：`encoding_paths`（[exec.rs](../../../../../isla/src/isarch/exec.rs#L1911-L1913)）在公共前态检查点 `cp` 之后，按 `LOAD(imm, rs1, rd, is_unsigned, width)`（[base_insts.sail](../../../../../sail-riscv/model/extensions/I/base_insts.sail#L281-L283)）的 `(is_unsigned, width)` 枚举组合切出 **7 个独立 task**（`LB, LBU, LH, LHU, LW, LWU, LD`，2 小时日志中对应 `task 274..280`），每个 task 拥有各自独立的线程、`Context` 与 `Solver`。
2. **被调函数是否真的“纯”**：
   - `translateAddrWithPBMT`（[vmem.sail](../../../../../sail-riscv/model/sys/vmem.sail#L377-L384)）**不是纯函数**：它在页表遍历中发出符号内存读事件 `read_pte`（写入 `solver.trace` 的 `Event::ReadMem` 与 `RegionMergeRecord.memory_reads`），并通过 `add_to_TLB -> write_TLB`（[vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L86-L88)、[vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L160)）**改写 64 槽全局寄存器 `ztlb`**（仅因 `scenario-B-retry.toml` 中 `plat_enable_dirty_update = false`，脏位回写 `write_pte` 才未触发）。
   - `translateDataAddr(vaddr, access, misaligned)`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L120-L133)）的第 3 个参数 `misaligned = not(is_aligned_vaddr(vaddr, width))`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L165)）**直接依赖访问宽度 `width`**！因此只有 `(LH, LHU)` 之间（`width=2`）与 `(LW, LWU)` 之间（`width=4`）输入同构，`LD`（`width=8`）与前四者**不同构**。
   - 进入 `vmem_read_addr@149` 后，首轮先执行 `split_misaligned(zvaddr, width)`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L79-L95)），生成的 `(n, bytes)` 及第 2 轮虚拟地址 `vaddr + bytes` 均依赖 `width`。五个多字节长根实际分成 **3 个等价类**：`{LH, LHU}`、`{LW, LWU}`、`{LD}`。
   - **真正 100% 纯且高频重复的热点函数是 `pmpCheck`**（[pmp_control.sail](../../../../../sail-riscv/model/pmp/pmp_control.sail#L99-L131)）：只读寄存器 `{pmpcfg_n, pmpaddr_n, cur_privilege}` 与平台常量，不写任何寄存器、不发内存事件。此前 `ir/pure.rs` 静态分析已确认 `pmpCheck` 满足纯读取性质（见 [历史纯摘要原型记录](../iter/result.md#L8371)）。
3. **前态同构性与现有缓存／跨 Context 机制**：
   - `isla-lib/src/cache.rs` 是未接入主路径的旧接口；`path_cache`（[src/isarch/path_cache.rs](../../../../../isla/src/isarch/path_cache.rs#L1-L120)、[executor/path_cache/mod.rs](../../../../../isla/isla-lib/src/executor/path_cache/mod.rs#L1-L90)）和 `sample_dag.rs` 只存**整条指令终态路径**，不能存中途函数返回摘要；`region_summary.rs`（[region_summary.rs](../../../../../isla/isla-lib/src/executor/region_summary.rs#L53-L95)）目前只算静态 `FunctionEffect`（纯度分类），不缓存符号返回值。
   - **但跨 Z3 Context 搬运已有成熟生产原语**：`Solver::export_arm_suffix`／`import_arm_suffix` 与 `SymRemap`（[transaction.rs](../../../../../isla/isla-lib/src/smt/transaction.rs#L588-L636)、[delivery.rs](../../../../../isla/isla-lib/src/executor/region_merge/delivery.rs)）已经在 P-G 中把一个线程归约出的纯 Rust `Exp<Sym>` 定义链与 `Val<B>` 安全重映射到另一个线程的 `Solver` 与 `Context`，完全不碰跨线程裸 `Z3_ast`。

#### 2. 具体例子与影响
```text
场景：48 核机器并行跑 LOAD 的 7 个 task
- LH 与 LHU（同为 width=2）各跑 1 个核；LW 与 LWU（同为 width=4）各跑 1 个核；LD（width=8）独占 1 个核。
- 若只做“跨根共享”：LHU 复用 LH，LWU 复用 LW，活跃长根从 5 个降到 3 个（省 2 个核的 CPU 秒）。
- 影响：因为本来就有 43 个核空闲，LD（width=8，且唯一要走 8 轮的最慢根）仍独自在 1 个核上串行跑完全程，整场 LOAD 的墙钟完成时间缩短 0 秒！
- 反过来，若对 `pmpCheck(paddr, width, access, priv)` 做“参数化纯函数摘要（根内＋跨根共享）”：
  LD 单根内部每轮调 7 次 `pmpCheck`（5 级 PTW + misaligned 检查 + mem_read），8 轮共调 56 次；
  摘要只需针对固定寄存器前态构造 1–3 次（如 PTW 固定 width=8, access=Load, priv=S），其余 50+ 次直接把形参 `paddr_param` 绑定到实参 `pte_addr` 即可跳过 64 条目循环合并！
```

#### 3. 预期收益、风险与实现范围
- **预期收益**：
  - 单纯跨根复用 `{LH↔LHU, LW↔LWU}`：总 CPU 秒约 **−25%~−35%**，**单场墙钟收益 ≈ 0%**（受限于最慢单根 `LD`）。
  - **根内＋跨根共享 `pmpCheck` 参数化纯摘要**：`LD` 单根消掉约 50 次 64 条目循环合并，预计单根每轮节省 **15%–25% 推演步数与化简量**（在 V 最新运行快照中，5 个长根有 1 个在 1267 秒正停在 `pmpRangeMatch@11`，W 候选快照中 5 个根有 4 个采样命中 `pmp*`）。
- **风险与正确性不变量**：
  1. 摘要适用条件必须是 `FunctionEffect` 无寄存器写、无内存读写、无 ` Sail` 异常逃逸（或显式包含返回枚举与内部新增 `DefineConst` 链及安全义务 `deferred_safety_checks`）。
  2. 每次实例化必须为内部局部 `DefineConst` 分配新 `Sym`（通过 `SymRemap`），防止两次调用间符号冲突；且摘要所读取的全局寄存器（如 `pmpcfg_n`、`pmpaddr_n`、`mstatus`）在两次调用间的当前帧 `LocalFrame` 值必须结构等价（同 `Sym` 或同常量）。
- **实现范围与推荐顺序**：集中在 `isla/isla-lib/src/executor/region_summary.rs`、`region_merge.rs` 与 `smt/transaction.rs`（纯 Isla 模型无关层，靠 `FunctionEffect` 自动识别纯函数，不硬编码 `pmpCheck` 名字）。推荐排在 **P1**（紧随 P0 的 `Z3_simplify` 漏口与 TLB／多轮问题之后）。

---

### 想法 2：第二轮重复整段地址翻译 → 同页访问复用首轮结果与 TLB 建模核查

- **判断**：**部分成立，且顺着源码查出了当前第 2..8 轮耗时爆炸的头号“负优化”根源**——Isla 确实建模了符号 TLB，但在全符号路径合并下，这个 64 槽符号 `ztlb` **不仅没能帮第 2 轮省掉页表遍历，反而让第 2..8 轮每轮既要跑完整的 `pt_walk`，又要额外白跑一遍 64 层 `ITE` 的 `translate_TLB_hit` 和 64 槽 `SymbolicCtor` 展开的 `add_to_TLB`**！此外还发现上游 `sail-riscv` 一处巨页 TLB 哈希清零 bug，以及“非对齐最多跨 **2 页**却重走 **8 次页表**”的架构级冗余。

#### 1. 源码与数据依据
1. **Isla 如何建模 `ztlb`**：
   - `tlb` 在 Sail 中定义为 `register tlb : vector(64, option(TLB_Entry))`（[vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L71-L73)，对应 `rv64d.ir` 的 `%fvec(64, %option(%struct zTLB_Entry))`）。
   - 在 `RV64::reg_list`（[target/riscv/mod.rs](../../../../../isla/src/isarch/target/riscv/mod.rs#L309-L322)）中，**`tlb` 不在导出寄存器列表内**——即每条指令前态从全空 `vector_init(64, None())` 出发，指令结束后的后态也**从不读取或输出 `tlb`**！
2. **为什么第 1 轮快、第 2 轮起灾难性膨胀**：
   - **第 1 轮**：进入 `lookup_TLB` 时 64 个槽位全是具体值 `None()`，因此 `lookup_TLB` 瞬间返回具体 `None()`，`translate_TLB_hit` 分支不可达；但在第 1 轮 `translate_TLB_miss` 末尾，`add_to_TLB`（[vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L160)）以符号下标 `index_0 = vpn_0[5:0]` 调用 `vector_update`（[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3106-L3121)），循环 `i = 0..63` 把**全部 64 个槽位**都包成 `SymbolicCtor(ite(index_0 == i, Some, None), {Some: entry_0, None: ()})`！
   - **第 2 轮（`vaddr_1 = vaddr_0 + bytes`）为什么省不掉 `pt_walk`**：因为前态 `vaddr_0` 是无约束 64 位符号值，页内偏移满足 `vaddr_0[11:0] + bytes >= 4096`（跨 4KB 页边界，`vpn_1 = vpn_0 + 1 != vpn_0`）**在语义上真可满足**！于是在 `translate`（[vmem.sail](../../../../../sail-riscv/model/sys/vmem.sail#L355-L360)）匹配 `lookup_TLB(vaddr_1)` 时，`Some(...)`（同页命中）与 `None()`（跨页未命中）**两条分支全都可行**。路径合并必须在第 2 轮**同时跑完并合并两条重分支**：
     - `Some` 臂：先由 `vector_access`（[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2703-L2713)）把 64 个槽位折叠成 **64 层线性嵌套 `ITE`**（每个节点含 7 个字段的 `TLB_Entry`），再跑 `translate_TLB_hit`（2 小时日志耗时约 **296 秒／根**）；
     - `None` 臂：再跑整套 3–5 级 `pt_walk@43`（约 **1,498 秒／根**）＋**第二次** 64 槽符号 `add_to_TLB@7`（在已有 64 槽 `SymbolicCtor` 上再叠一层 64 槽 `ITE`，单这一步在 2 小时日志耗时约 **550 秒／根**；V 最新运行在 1267 秒时也有 2 个根正卡在 `add_to_TLB@7`）！
3. **源码新发现 A：`vmem_tlb.sail:144` 的巨页哈希错位 bug**：
   - 看 [vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L144-L160)：
     ```sail
     let vpn = vpn & ~(zero_extend(levelMask)); // 第 144 行：先把低位清零对齐到巨页基址！
     ...
     // 第 155-158 行注释写着：“Use the VPN before masking with levelMask so hashed index matches lookup”
     let index = tlb_hash('v, vpn);             // 第 159 行：实际用的却是第 144 行已被掩掉低位的 vpn！
     ```
   - `tlb_hash` 取 `vpn[5:0]`（[vmem_tlb.sail](../../../../../sail-riscv/model/sys/vmem_tlb.sail#L65-L68)）。只要是 2MB／1GB／512GB 巨页（`level >= 1`，`levelMask` 至少 9 位全 1），第 144 行就把 `vpn[5:0]` 清成了 `0`，写入 `tlb[0]`；而第 2 轮 `lookup_TLB` 用未掩码的 `vpn_1[5:0]` 去查 `tlb[index_1]`！结果：**所有 `vpn[5:0] != 0` 的巨页访问，即使第 2 轮 100% 同页，在 Sail 模型里也会 TLB 未命中并重走一遍页表！**（虽然不影响架构正确性，但彻底破坏了巨页上的符号“同页必命中”重言式。）
4. **源码新发现 B：第 3..8 轮本应 100% 命中前两页，现在却白走第 3..8 次 `pt_walk`**：
   - 对于宽度 `width <= 8` 的单条访存，区间 `[vaddr, vaddr + width - 1]` 长度至多 8 字节，而最小页为 4096 字节，因此**整条指令 1..8 轮最多只会触及两个相邻虚拟页：`vpn_0 = vpn(vaddr)` 与 `vpn_1 = vpn(vaddr + width - 1) ∈ {vpn_0, vpn_0 + 1}`**！
   - 也就是说：**第 3..8 轮（`LW／LWU` 的第 3、4 轮，`LD／SD` 的第 3..8 轮）绝不可能出现第 3 个新虚拟页**！但在当前实现里，因为 64 槽符号 `ztlb` 叠加上面的巨页哈希 bug，有限域与结构化简无法证明第 3..8 轮 `lookup_TLB == None` 不可满足，导致第 3..8 轮每一轮都要再跑一遍完整 5 级 `pt_walk` + 64 槽 `add_to_TLB`！

#### 2. 预期收益、风险与分层实施方案
- **预期收益**：
  1. **消除 64 槽符号 `ztlb` 读写膨胀（Isla 层稀疏符号向量）**：把每轮 `add_to_TLB` 从 64 槽展开压成追加 1 条写记录，每轮 `lookup_TLB` 从 64 槽线性折叠压成至多 $r$ 条（第 2 轮 $r=1$）比较。直接削掉第 2 轮约 **25%–30% 的翻译阶段耗时**（旧版约 850 秒／根，新版预计每轮省 **150–250 秒**），并阻止状态随轮数按 $64 \times r$ 膨胀。
  2. **闭合第 3..8 轮页表遍历（两页不变量／精确 TLB 命中证明）**：对 `LW／LWU`（省掉第 3、4 轮 `pt_walk`）与 `LD／SD`（省掉第 3..8 轮共 **6 轮 `pt_walk`**），单根总计算量可下降 **60%–75%**——这是让 `LD` 与 `SD` 进 2 小时的**决定性前提**。
- **实现范围（严格区分模型无关层与 Sail 层）**：
  - **路线 2A（100% Isla 模型无关层，首选必做）**：
    1. 在 `Val`（[ir.rs](../../../../../isla/isla-lib/src/ir.rs)／[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L2703-L3122)）中为符号下标更新的定长向量引入**稀疏写链表示**（或 `base: Arc<Vec<Val<B>>> + writes: Vec<(Sym, Val<B>)>`，当 `writes.len() <= 8` 时 `vector_access(vec, idx)` 只对 `writes` 中可能相等的槽位与 `base` 默认值建 $O(k)$ 层 `ITE`，仅在导出或全槽遍历时按需展开为 64 槽）。该优化对所有模型寄存器数组 100% 语义等价，无需知道 `tlb` 名字！
    2. 更进一步：在单指令 `solve-state` 中，不在 `Arch::reg_list` 后态观察集、且指令末尾无外部可见性的私有寄存器写（或通过稀疏写链惰性求值），天然不会在出口具体化时展开未读槽位。
  - **路线 2B（涉及 `sail-riscv` 子模块边界，需用户／Claude 拍板是否允许修模型或提上游补丁）**：
    - 若允许修 `vmem_tlb.sail:144`（把 `let index = tlb_hash('v, vpn)` 移到第 144 行掩码之前，与它自己的注释一致），配合路线 2A 的稀疏写链（第 1 轮写 1 项、第 2 轮跨页写第 2 项，且 `(vpn_0)[5:0] != (vpn_0 + 1)[5:0]` 恒不冲突！），再让布尔／SMT 守卫检查在第 3..8 轮证明 `vpn_k ∈ {vpn_0, vpn_1}` 时 `lookup_TLB == None` 为 `Unsat`，即可**在不改 `vmem_read_addr` 循环语义的前提下，让第 3..8 轮自动 100% 走 `TLB_hit`（2 项 `ITE`）、0 次 `pt_walk`**！
    - 若严格不碰 `sail-riscv` 子模块（遵循 `AGENTS.md` 子模块边界），则第 3..8 轮由于巨页哈希 bug 存在真未命中路径，需靠 **想法 1 的函数级摘要复用**（识别同根内相同全局状态下的 `translateAddrWithPBMT(vaddr_k, Load(Data))`）来跳过重复 `pt_walk`。
- **推荐顺序**：**P0**（路线 2A 稀疏符号向量立即可在 Isla 内独立实施；路线 2B 巨页哈希一行修复建议向用户确认是否允许在模型侧同步修或走纯摘要绕过）。

---

### 想法 3：定义链和 DAG 随推进膨胀 → 重评阶段 3 开关与排查全量扫描

- **判断**：
  1. **重开 `coi_query_slicing`：不成立**（长根内 0 收益，根外反慢且涨内存）。
  2. **重开 `incremental_choice_dag`：当前直接打开不划算，修一处“普通断言触发整图清空”后部分成立**。
  3. **`Rewrites`／`PrefixIndex` 剩余全量扫描排查：完全成立**，在 `isarch@f0a1a6e8` 中定位到 **4 处 $O(\lvert\text{Prefix}\rvert)$ 全量扫描与断崖式整表清空**。

#### 1. 为什么增量重写后仍不应打开 `coi_query_slicing`
- **源码依据**：`Solver::coi_slice`（[coi.rs](../../../../../isla/isla-lib/src/smt/coi.rs#L99-L108)）第 106 行写明 `if self.deferred_region_queries { return None; }`。在 `vmem_read_addr@149` 整个区域合并期间，`deferred_region_queries == true`，原生 Z3 可满足性查询为 **0 次**，所以 `coi_query_slicing` **对 5 个长根耗时减少严格为 0**，反而全程为每条断言维护 `HashSet<Z3_func_decl>` 导致 RSS 上涨（实测 STORE +36%）。
- **根外反慢原因**：在根外触发时，`coi_check`（[coi.rs](../../../../../isla/isla-lib/src/smt/coi.rs#L183-L188)）调用 `self.query_from_assertions(assertions)` **每次从零新建一个临时 `Z3_solver` 并把切片内的全部断言重新内部化与位爆破**（若独立分量尚无见证，第 156 行还会再建第二个临时 `Z3_solver`！），彻底丢弃主求解器增量 CDCL 学到的子句。这就是阶段 3 实测 LOAD 原生分支检查从 52 次降到 41 次、总耗时却从 `2.62s` 恶化到 `6.84s` 的直接原因。

#### 2. 为什么 `incremental_choice_dag` 目前收益小，以及怎么修才有用
- **源码依据**：W 合入后，普通断言前缀缓存（`retain_ordinary_prefix_cache`）已经成为默认主线能力，吃掉了阶段 3 原本的一半收益。`incremental_choice_dag` 独有的能力只剩 `ChoiceGraph` 跨查询复用（[arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L135-L150)）与 `FixedSelect` 自由布尔守卫预剪枝（[arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L220-L227)）。
- **关键缺陷**：在 `PrefixIndex::record_event`（[prefix_index.rs](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L196-L199)）中，每新增 **1 条** `Def::Assert` 就会令 `choice_assertions += 1`；而 `IncrementalChoiceDag::scope_mut`（[arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L145-L148)）一旦发现 `revision != (assertions, choice_binding_revision)`，就执行 `*graph = ChoiceGraph::default()`——**把与断言无关的纯定义图 `graph.symbols`（`DefineConst` 展开树）连同 `bounds`、`outputs` 一起整表清空**！只要把 `symbols`（仅跟 `choice_binding_revision` 失效）与依赖路径断言的 `outputs` 分离，才能真正避免重复展开定义 DAG。

#### 3. 源码中抓出的 4 处剩余全量扫描与断崖清表（`isarch@f0a1a6e8`）
1. **`Solver::project_finite_values` 每次全量倒扫全部断言与布尔符号**（[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L732-L738)、[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L751-L767)）：
   - `excludes_branch_candidate` 已用 `AnchorFacts.related` 水位做增量，但 `project_finite_values` 每次调用仍从头遍历前缀中**所有** `assertions` 与 `guards`（重跑 `contains_anchor` 并重建 `common: ProjectionLiterals`），且第 732–738 行每次遍历全部 `bool_symbols()` 调 `Ast::mk_not`。
2. **`project_finite_values` 候选回退分支对每个候选全量克隆并遍历原始 `Exp<Sym>` 断言**（[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L819-L835)）：
   - 当非常量目标求值回退且 `!free` 时，对每个存活候选值执行 `for assertion in prefix.assertions()`，在 1,000+ 条原始 `Exp<Sym>` 上逐条 `clone` 并跑 `map_var`。
3. **`Solver::combined_values` 每次全量扫描所有 1.8 万节点断言重建依赖掩码 `InputDependencies`**（[arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L668-L715)）：
   - 每次联合求值先收集全部 `prefix.assertions()`，新建空白 `InputDependencies`，对每条断言的 1.8 万节点 Z3 AST 从底向上全图跑一遍 `dependencies.mask(...)` 加原始 `Exp` 的 `source_uses_input(...)`，再遍历全部 `bool_symbols` 建字面量。这是第 1 轮 `sail_mem_read@78` 单次 `combined_values` 在合入 W 后仍耗 **74–82 秒**的重要推手。
4. **部分回退与容量上限的“断崖式整表清空”**（[prefix_index.rs](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L338-L350)、[prefix_index.rs](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L388-L390)、[no_smt.rs](../../../../../isla/isla-lib/src/smt/no_smt.rs#L196-L198)、[rewrites.rs](../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L408-L412)）：
   - 在 `clear_candidate_caches(preserve)` 中，只要 `preserve < cache.assertions.len()`（哪怕只回退末尾 1 条缓冲断言！），第 340 与 349–350 行就会把**所有普通锚点**的 `facts.indexed = 0; facts.related.clear(); facts.projection = AnchorProjection::default();` 清零，迫使下次查询从第 0 条断言重新扫全表！按 `preserve` 水位截断 `related`（`retain(|&(idx, _)| idx < preserve)` 并令 `indexed = indexed.min(preserve)`）即可避免重扫。
   - 同时，`ordinary_asts`（32,768）、`StructuralBoolCache`（16,384）、`Rewrites::subgraphs`（65,536）满额时均采用 `clear()` 一次性全清，在长根 1.8 万节点规模下每几个查询就触发一次缓存雪崩；改为双代（`current`／`previous`）轮换即可平滑过渡且不增常驻内存上限。

- **预期收益与推荐顺序**：修齐上述 4 处增量水位与双代轮换，预计可再降长根有限域与重写开销 **15%–25%**（尤其消除回退后的重扫尖峰和 `combined_values` 预处理开销），纯内部数据结构改动、零外部契约变化，排 **P1**。

---

### 想法 4：后段只用了 5/48 个核 → 根内更细粒度并行与 `combined_values` 跨线程拆分

- **判断**：**部分成立**。`excludes_branch_candidate` 逐候选并行与 PTW／PMP 细粒度并行**不划算或有串行依赖**；但对**单次耗时数十秒的重型 `combined_values`（如第 1 轮 `sail_mem_read@78` 的 74–82 秒）按搜索树顶层分支拆到空闲线程私有 `Context`** 在工程与线程安全上**可行**；而更治本的核利用方式是消除长根多轮冗余或做受控顶层分片后再汇合。

#### 1. 源码核对：为什么 P-G 没吃满核，以及 Z3 线程安全硬约束
1. **为什么 P-G（`arms_as_tasks`）在后段完全旁观**：
   - `try_spawn_b`（[parallel_arms.rs](../../../../../isla/isla-lib/src/executor/region_merge/parallel_arms.rs#L67)）显式写明 `if ... || region.has_back_edge || ... { return None; }`——所有带回边的循环区域（`vmem_read_addr@149`、`pmpCheck@80`）自身直接禁止派发。
   - 循环体内部的无回边子区域虽然允许进 `try_spawn_b`，但有两个拦路虎：① `scenario-B-retry.toml` 开了 `partial_commit_prefix = true`，而 [region_merge.rs](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1413) 在远端 B 臂完成时会清空 `verified_prefix`；② **0.32 ms 入口只对“共享同一已冻结 `Trace` 前缀且新增事件 `<100`”的热恢复成立**（[arm_replay.rs](../../../../../isla/isla-lib/src/smt/arm_replay.rs#L116-L125)）！在 `vmem_read_addr@149` 内层（`savepoint_depth >= 1`），数千条新定义与断言全积压在未冻结的 `transaction_events` 中，调用 `checkpoint(solver)` 会生成 `>1,000` 事件的大后缀（冷／大入口隔离中位数 `14.3 ms`，现场高负载中位数 `428 ms`），超过内层小 B 臂正文（中位 ~10 ms），因而被 `arm_cost_ratio_percent = 200` 门控全部拦下（600 秒仅认领 98 次）。
2. **现有查询的线程安全前提**：
   - `Context`（[smt.rs](../../../../../isla/isla-lib/src/smt.rs#L1025-L1035)）内部含 `RefCell` 缓存且底层 `Z3_context` 的 `ast_manager` 引用计数、哈希表与小对象分配器**严格非线程安全（`!Sync`）**。绝不能让多个线程并发读同一个 `Context` 或共享裸 `Z3_ast`。
   - 任何跨线程并行查询，工作线程**必须持有各自的私有 `Context`（可复用现有 `ArmReplay` 线程池）**，并把当前 `Solver` 的检查点＋活动事务事件重放进私有 `Context`（搬运约 1,000 条断言／1.8 万节点，实测耗时约 **15–80 ms**）。

#### 2. 四种候选并行粒度的逐项账本
| 候选粒度 | 独立性与开销账本 | 结论 |
| --- | --- | --- |
| 页表各级（Sv39/48/57 的 level 4→0） | 下一级 `pte_addr` 依赖上一级读出的 `pte` PPN 且需 `pte_is_non_leaf(pte)` 为真（[vmem.sail](../../../../../sail-riscv/model/sys/vmem.sail#L170-L245)），**严格数据串行**。（注：Sv39／Sv48／Sv57 三种模式本身互斥，但模型在入口已把 `initial_level` 合成为 `{2,3,4}` 符号整数共用同一 `pt_walk`。） | **不成立** |
| PMP 64 条目检查 | 各条目匹配谓词彼此独立，但合并为顺序优先级链，且单次调用在延后模式下无 SMT 求解，跨线程重放 50 ms 远大于做一次纯函数摘要实例化（<1 ms）。 | **不如做纯摘要（想法 1）** |
| `excludes_branch_candidate` 逐候选并行 | 各候选逻辑独立，但合入 W 后靠普通断言水位＋稀疏重建，单候选平均仅毫秒级；跨 Context 重放一次前缀就要 15–80 ms，得不偿失。 | **不划算** |
| **`combined_values` 100+ 组合跨线程分片** | 在 V 最新实测中，V 已把第 2 轮读长 `combined_values` 降为 **0 次**，但**第 1 轮 `sail_mem_read@78` 的 1 次 `combined_values` 每根仍实测耗时 `74.3–81.6 秒`**！`Graph::visit`（[arithmetic.rs](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L390-L465)）对顶层选择锚点的不同取值分支彼此完全只读独立（各自维护局部 `assignments` 与 `narrow` 缓存）。用 8 个空闲线程各做 1 次 `ArmReplay` 恢复（开销 ~50 ms，仅占 75 秒的 **0.07%**），按顶层 4–8 个分支切分搜索树，汇总返回的 `B129` 集合即可。 | **成立（可把第 1 轮 75 秒压到 ~12–15 秒）** |

- **风险与正确性不变量**：`combined_values` 并行分片时，若任意分片返回 `Unknown`（超出预算或含未决自由变量），归并结果必须退回 `FiniteDomain::Unknown`（保持完备性上界，绝不漏候选）；结果集合按固定顺序排序去重以保证确定性。
- **推荐顺序**：**P2**——先用纯单线程算法修复（想法 3 的 `InputDependencies` 缓存 ＋ 想法 6.4 的读长算术域早剪枝）把第 1 轮 75 秒压下来；若仍 >15 秒，再接入 8 线程 `ArmReplay` 分片。

---

### 想法 5：剩余 `Z3_simplify` 调用点量化与源码级提前消解

- **判断**：**完全成立**。结合 W 任务刚刚采集的原生化后逐站点计数（`sites-native`，窗口 `[420s, 1420s]` 共 **1,409,190 次** `Z3_simplify`，其中 `vmem_read_addr@149` 根内 **612,640 次**）与 `isarch@f0a1a6e8` 源码逐行对照，定位出 **3 个可以直接省掉绝大多数重复化简的源码级缺陷**（其中前两个在 W 当前的 `SmallSimplifications` 补丁中**尚未覆盖**！）。

#### 1. 增量重写合入后的最新剩余站点实测分布（来自 W `sites-native`）
*(注：简报中的旧行号 `const_binding.rs:25`、`finite_domain.rs:637` 在 `isarch@f0a1a6e8` 中分别对应 **`const_binding.rs:39`** 与 **`finite_domain.rs:647`**。)*

| 排名 | 调用点（`isarch@f0a1a6e8` 行号） | 全窗调用数（占比） | 长根内调用数（占比） | 同点重复数 | 输入曾是前序化简输出 | 化简后 `out == in`（无变化白跑） |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `smt/const_binding.rs:39`（`ConstBinding::ast` 首次读绑定） | **828,023**（58.8%） | **199,838**（32.6%） | 203,175（24.5%） | 85,656（10.3%） | **329,497（39.8%）** |
| 2 | `smt/rewrite.rs:218`（`data_equal` 叶子等号） | **146,610**（10.4%） | 37,095（6.1%） | **135,788（92.6%）** | 1,637 | 1,836 |
| 3 | `smt/finite_domain/rewrites.rs:208`（`Rewrites::narrow`） | **103,302**（7.3%） | **103,302**（16.9%） | 0 | 0 | 0 |
| 4 | **`smt/finite_domain.rs:647`**（`project_finite_definition`） | **97,829**（6.9%） | **97,829**（16.0%） | **88,462（90.4%）** | 3,363 | 4,015 |
| 5 | **`smt/finite_domain/rewrites.rs:252`**（`Rewrites::simplified`） | **70,551**（5.0%） | **70,551**（11.5%） | 0 | **59,431（84.2%）** | **59,971（85.0%）** |
| 6 | `smt/arithmetic.rs:99`（`extended_source_width`） | 45,484（3.2%） | ~0 | 14,636（32.2%） | 0 | 0 |
| 7 | `smt/finite_domain/projection.rs:91`（`project_assertion`） | 32,064（2.3%） | 28,232（4.6%） | 0 | 0 | 21 |
| 8 | **`smt/no_smt.rs:70`**（`Solver::structural_bool`） | 26,497（1.9%） | 22,923（3.7%） | 0 | **24,517（92.5%）** | **24,472（92.4%）** |
| 9 | **`smt/dedup.rs:49`**（`check_sat_with_for_branch`） | ~25,000 | 21,274（3.5%） | 0 | 20 | **15,133（71.1%）** |

*(尤为关键的权重事实：第 5 项 `Rewrites::simplified` 虽然只有 7.05 万次，但每次输入平均高达 **15,153–17,701 个 AST 节点**，合计遍历超 **11 亿个节点**，其 CPU 耗时远超几十万次 2–3 节点的小式子！)*

#### 2. 三处源码级根因与精准消除办法

1. **漏口 A（`finite_domain.rs:640-651`）：`eval_assertion` 调 `.boolean()` 把所有位向量直接求值结果全丢了！（W 未覆盖）**
   - **问题源码**（[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L640-L651) 与 [ground.rs](../../../../../isla/isla-lib/src/smt/finite_domain/ground.rs#L276-L284)）：
     ```rust
     // finite_domain.rs:640-651
     let direct = self.ctx.solver_options.finite_domain_ground_eval
         .then(|| ground::eval_assertion(definition, |sym| projected[&sym].as_ref(), |_| None))
         .flatten();
     direct.map(Exp::Bool).or_else(|| {
         let mut ast = self.translate_exp(&expression);
         ast.finite_bits().or_else(|| ast.structural_bool().map(Exp::Bool))
     })
     ```
   - **三重连环缺陷**：
     ① `ground::evaluate`（[ground.rs](../../../../../isla/isla-lib/src/smt/finite_domain/ground.rs#L140-L214)）明明已经在纯 Rust 里算出了位向量常量 `Some(Value::Bits(B129))`，但 `eval_assertion` 末尾调 `.boolean()` **把所有位向量结果一律转成 `None` 扔掉**，逼着 100% 的位向量定义走第 647 行翻译成 Z3 AST 再调 `ast.finite_bits()` → `Z3_simplify`！
     ② 当某条前置 `DefineConst(s, Bits64(8))` 不含变量输入时，第 628 行 `map_var` 的 `changed` 为 `false`，第 651 行往 `projected` 塞入 **`None`**；而第 644 行把第三个闭包 `definition` 硬编码传成 **`|_| None`**，导致下游任何引用常量符号 `s` 的定义在 Rust 直接求值时立刻失败回退 Z3！
     ③ `Ast::finite_bits`（[finite_domain.rs](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L323-L345)）在检查 `Z3_is_numeral_ast` **之前**先无条件调 `self.simplify()`，且对 `>64` 位位向量按 64 位分块循环调 `part.simplify()`，未复用 `no_smt.rs:217` 现成的零化简 `numeral()` 读取器！
   - **最小修改方向**：在 `ground.rs` 暴露 `eval_exp -> Option<Exp<Sym>>`（`Value::Bool(b) => Exp::Bool(b)`，`Value::Bits(b) => bits_exp(b)`），第 644 行第三个闭包传入 `|sym| definitions.get(&sym).copied()`；同时在 `Ast::finite_bits` 开头加 `if let Some(b) = unsafe { numeral(...) }` 快路径。**仅约 35 行代码，即可消掉根内 97,829 次调用中的 85%–95%**！

2. **漏口 B（`no_smt.rs:172` 与 `rewrites.rs:228-239`）：`StructuralBoolCache` 只记输入不记输出，且 `after_narrow` 对未知残余立刻二次化简！（W 未覆盖）**
   - **为什么 `Rewrites::simplified`（70,551 次，每次 1.7 万节点）有 84.2% 的输入是前序化简输出、85.0% `out == in`？**
     看调用链：`Rewrites::narrow` 第 208 行刚对 1.8 万节点的 `residual`（设原输入为 `A0`）调完 `residual.structural_bool()`，内部跑了一次 `Z3_simplify(A0) -> A1`，并把 `residual.z3_ast` 原地改成了 `A1`。但 `StructuralBoolCache`（[no_smt.rs](../../../../../isla/isla-lib/src/smt/no_smt.rs#L172-L199)）**只插入了键 `A0 -> (truth, A1)`，没有记录 `A1` 已是化简输出**！紧接着当 `truth == None` 且 `A1` 不是简单字面量时，`after_narrow`（[rewrites.rs](../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L228-L239)）立即调用 `self.simplified(A1)` → `A1.structural_bool()`，在 `StructuralBoolCache` 中查 `A1` **100% 未命中**，于是对着同一个 1.8 万节点的 `A1` **背靠背再跑第二遍 `Z3_simplify(A1)`**！同理，`no_smt.rs:70`（92.5% 是前序输出）和 `dedup.rs:49`（71.1% 无变化）也是因为拿到 `ConstBinding::ast()` 已经化简过的 `A1` 后，`StructuralBoolCache` 不认得 `A1`！
   - **最小修改方向（兼顾非幂等边界）**：W 曾测到极少数等式如 `(= #xff (bvshl #xfe k!3))` 二次化简会翻转等号左右两侧（但真值仍为 `None`，不影响常量布尔判定！）。因此：
     ① 对只关心 `Option<bool>` 常量真值、不依赖二次改写残余形状的入口（`no_smt.rs:70`、`dedup.rs:49`、以及 `StructuralBoolCache` 自身当 `truth.is_some()` 时），在 `Context` 维护有界 `canonical_outputs: AHashMap<(Z3_ast, bool), Option<bool>>`，凡 `Z3_simplify` 产出的 `output` 直接登记，再次查询 `structural_bool` 若命中且无需二次翻转残余即可 $O(1)$ 返回（仅此一项即可砍掉 `no_smt.rs:70` 的 ~2.4 万次与 `Rewrites::simplified`／`dedup.rs` 的大头）；
     ② 在 `after_narrow` 中核实：W 保留二次 `self.simplified(residual)` 仅因担心一次 `Z3_simplify` 未达不动点，但实测 70,551 次里 **59,971 次（85%）完全不变**，且其余 15% 绝大多数只是等号交换参数而非化出新 `true/false`（可统计二次化简真正把 `truth` 从 `None` 变成 `Some(bool)` 的次数——在 `sites.tsv` 中 `Rewrites::simplified` 产生新布尔常量的比例极低；若确为 0 或只发生在特定顶层算子，可直接省去二次 1.8 万节点遍历！）。

3. **漏口 C（`smt.rs:3415` 与 `const_binding.rs:39`）：`DefineConst` 对别名、字面量与平凡 `ITE` 无条件标 `pending = true`**
   - **源码依据**：[smt.rs](../../../../../isla/isla-lib/src/smt.rs#L3414-L3415) 对所有 `Def::DefineConst(v, exp)` 一律执行 `ConstBinding::new(ast, true)`：
     - 当 `exp` 是 `Exp::Var(u)`（变量别名，如 `join_groups.rs:41`、`SymBits` 宽度包装）、`Exp::Bits64`／`Bits`／`Bool`／`Enum`（已是常量节点，无需化简）、或 `Ast` 已在 `Context` 的已化简输出集合中时，`pending` 本就应为 **`false`**！
     - 当 `exp` 是路径汇合产生的 `Exp::Ite(cond, lhs, rhs)` 且 `lhs`、`rhs` 来自已化简的 `ConstBinding`（各自已有上万节点）时，若 `lhs.z3_ast == rhs.z3_ast` 或 `cond` 为布尔常量，可在 `translate_exp` 直接短路，无需调 `Z3_simplify` 重扫两棵上万节点的已规范化子树。
   - **与 W 在途补丁的关系**：W 正在测 `SmallSimplifications`（缓存 `<=16` 节点且不含 `ITE` 的重复小式子）与 `data_equal` 枚举常量直判（可消掉排名第 2 的 `rewrite.rs:218` 约 13.6 万次及 `const_binding.rs:39` 的约 20 万次小重复），但 **未处理 `pending = false` 源头短路、>16 节点前序输出幂等跳过、以及漏口 A 和漏口 B**。两者完全互补。

- **预期收益与推荐顺序**：三处漏口合起来预计可再砍掉剩余 61.3 万次根内 `Z3_simplify` 的 **65%–75%**（尤其是最昂贵的 7 万次 1.7 万节点 `Rewrites::simplified` 与 9.8 万次 `finite_domain.rs:647`），预计长根整体 CPU 再降 **25%–35%**。改动极小、全部为内部等价快路径，排 **P0**。

---

### 想法 6：读代码发现的其他更大头问题（决定能否进 2 小时的关键项）

按对“LOAD 与 STORE 双双在 2 小时内生成完整 DAG”的影响从大到小列出 5 项发现：

#### 6.1 【头号架构拦路虎】`LW／LWU` 要走 4 轮、`LD`（及 STORE 中 `SD`）要走 **8 轮**，而之前 2 小时连第 2 轮都没走完
- **源码依据**：`split_misaligned`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L79-L95)）在 `plat_enable_misaligned_access = true`（`scenario-B-retry.toml:55`）且最低位 `vaddr[0] == 1`（奇数地址，`ctz(vaddr) == 0`）时，计算出 `bytes_per_access = 1`、`n = width / 1 = width`；随后 `vmem_read_addr`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L178-L203)）与 STORE 的 `vmem_write_addr`（[vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L283-L309)）进入 `repeat` 循环直到 `i == n`：
  - `LB／LBU`（`width = 1`）：**1 轮**（已完成，新版约 86 秒）。
  - `LH／LHU`（`width = 2`）：**2 轮**。
  - `LW／LWU`（`width = 4`）：**4 轮**。
  - **`LD` 与 STORE 的 `SD`（`width = 8`）：足足 8 轮！**（注：`vmem_write_addr` 还分两阶段循环，或者是单循环每次写 `bytes` 字节，同样最多 **8 轮**！）
- **影响量化**：由于每轮结束后存活路径（奇数地址分支 `bytes = 1`）继续沿回边推进，且每轮都在累积新的 `ztlb` 符号层、内存读事件、拼接结果 `acc` 和守卫析取断言，单轮耗时随轮次超线性增长（V 最新运行中第 1 轮 186 秒，第 2 轮仅翻译已超 558 秒）。如果不切断第 3..8 轮的重复 `pt_walk`、64 槽 `ztlb` 更新和 7×64 条目 `pmpCheck`，就算单轮压到 600 秒，8 轮叠加也会超过 7200 秒预算！
- **破局方向**：必须结合 **想法 2（稀疏符号向量 ＋ 两页地址不变量闭合第 3..8 轮 `pt_walk`）** 与 **想法 6.2（`pmpCheck` 纯摘要复用）**，把第 3..8 轮变成“轻量级两项 TLB 命中查表 ＋ 1 次 `pmpCheck` 摘要实例化 ＋ RAM 1 字节读取”，单轮耗时才能从近千秒跌到 **20–40 秒量级**，从而让 8 轮总耗时稳稳落进 **15–25 分钟**。

#### 6.2 `pmpCheck`（64 条目循环）在单根内被重复调用高达 **56 次**（共 3,584 次条目迭代）
- **源码依据**：`scenario-B-retry.toml:51` 配置 `sys_pmp_count = 64`。每次物理访存都经 `phys_access_check`（[mem.sail](../../../../../sail-riscv/model/sys/mem.sail#L92-L100)）调用 `pmpCheck`（[pmp_control.sail](../../../../../sail-riscv/model/pmp/pmp_control.sail#L99-L131)）遍历 0..63 共 64 个 PMP 槽位（含 `TOR` 前一地址读取与 `NAPOT` 掩码计算）：
  - 单轮内部：Sv57 五级 `pt_walk` 读 PTE 调 **5 次** ＋ `translateDataAddr` 非对齐检查调 **1 次** ＋ `mem_read` 调 **1 次** ＝ **每轮 7 次（448 次 PMP 条目合并）**；
  - `LD` 8 轮累计高达 **56 次调用（3,584 次 PMP 条目迭代）**！且其中 40 次（全部 PTW 级别）的 `(width=8, access=Load(Data), priv=Supervisor)` 三个参数**完全恒定**，仅物理地址 `pte_addr` 不同！
- **最小修改方向**：见想法 1，基于 `FunctionEffect` 对无副作用只读函数缓存参数化符号摘要（`(fn_id, concrete_or_same_sym_args, state_fingerprint) -> ParametricSummary`），调用时用 `DefineConst(param_sym, actual_paddr)` 重映射输出 `Val` 与内部定义链。**预计削减每轮 20%+ 的指令步数与 `ITE` 节点生成**。

#### 6.3 第 1 轮 `sail_mem_read@78` 读长求域在合入 W 与 V 后仍耗时 **74.3–81.6 秒／根**
- **数据依据**：V 工作树最新运行摘要（`load-32028a56-candidate/summary.json`）实测，5 个多字节根在第 1 轮共 182–193 秒中，仅第 1 次解 `sail_mem_read` 长度符号（`Sym(661)`／`Sym(669)`／`Sym(672)`）就各自花了 **81.60s、75.38s、75.38s、74.33s、75.36s**（占整轮时间的 **41%**）！
- **源码根因**：`smt_ctz` 生成的 `2^ctz(vaddr)` 语法上有 65 个候选值（`{2^0 .. 2^64}`），依赖 `vaddr` 的 64 个位比较布尔节点；而前序 `split_misaligned` 断言使用的是整数余数 `zrem_positive_round_zzero` 与乘积等式 `n * bytes == width`（其中 `n >= 1`、`width ∈ {2, 4, 8}`），`ChoiceGraph` 未能从 `n * bytes == width` 直接剪掉 `bytes > 8` 的 61 个语法分支，只能在 1.8 万节点前缀上跑满约 100 组联合代入！
- **最小修改方向（Isla 模型无关）**：在 `PathConditions`／`ArmFacts`（[scalar.rs](../../../../../isla/isla-lib/src/smt/finite_domain/scalar.rs)）识别正整数乘积等式约束 `a * b == c`（当 `a >= 1` 且 `c <= K` 时立即给出 `b <= K` 的 `ranges` 上界！），`resolve_scalar` 第 575 行 `values.retain(|v| range.contains(&v))` 便可在调 `combined_values` 之前或单锚点筛选时直接把 `[16..2^64]` 的 60 个候选秒杀，配合想法 3 的 `InputDependencies` 增量缓存，**每根立省 ~70 秒**。

#### 6.4 `STORE` 的特殊风险点：`vmem_write_addr` 写数据拆分与外层错误叶原生 Z3 认证
- **源码与报告依据**：看 [vmem_utils.sail](../../../../../sail-riscv/model/sys/vmem_utils.sail#L252-L312) 与 `result-store-600-retest.md`：
  1. `STORE` 不仅和 `LOAD` 一样对 `SH, SW, SD` 有 **2、4、8 轮**地址翻译＋TLB＋PMP 循环，还会发出符号长度与符号地址的 `Event::WriteMem`，在区域汇合时走写内存合并与 `ImpureMemoryRead` 检查；
  2. 600 秒复测显示 `STORE` 末窗热点包含**错误叶认证里的原生 Z3 检查**（而 `LOAD` 长根内错误叶为 0）。正在运行的 `brief-long-1125` 2 小时 `STORE` 基线将在几十分钟后给出精确栈分布，想法 2（稀疏 `ztlb`＋两页闭合）、想法 5（`Z3_simplify` 三漏口）与想法 6.2（`pmpCheck` 纯摘要）对 `STORE` 的翻译与写循环**100% 同样生效**。

#### 6.5 `LB／LBU` 在 `set_X@31` 的 4 次 `UnknownDeferredMode` 拒绝导致终态路径分裂（6 条而非最少路径）
- **源码与数据依据**：2 小时 LOAD 日志记录了 4 次 `UnknownDeferredMode` 合并拒绝（`roots.jsonl` 中对应 `LB`、`LBU` 完成访存后执行 `execute@807 -> set_X@31` 写回通用寄存器 `X(rd)`），靠 `partial_commit_deferred_mode` 切前缀回退才保留下来，导致终态分裂成 6 条路径（背离 `STATUS.md`“外层汇合须得到最少路径数”的要求）。
- **根因**：`rd` 是 5 位寄存器索引零扩展成的 64 位符号位向量（`ZeroExtend(59, bv5)`），无符号值恒在 `[0, 31]`。但 `vector_update`（[primop.rs](../../../../../isla/isla-lib/src/primop.rs#L3094-L3099)）构造 `Bvult(Var(n), 32)` 检查越界时，`range_check_handled` 未利用 `ScalarLayout`（[scalar.rs](../../../../../isla/isla-lib/src/smt/finite_domain/scalar.rs#L610-L616)：`ZeroExtend` 已算出 `signed_bits = 6`，即无符号上界 `< 2^5 = 32`！）直接判真，因而落入 `check_sat_with_for_range`，在 `deferred_region_queries` 下直接返回 `UnknownDeferredMode`！
- **最小修改方向**：在 `Solver::range_check_handled` 或 `translate_exp`／`structural_bool` 中对 `Bvult(Var(n), Bits(limit))` 检查 `ScalarLayout`：若 `n` 为 `ZeroExtend(k, src)` 且 `2^(width - k) <= limit`，直接判恒真（`true`）。**约 15 行代码即可清零这 4 次合并拒绝**。

---

## 按“预期收益／工程代价”排序的下一步行动清单

以下清单已核对所有当前在途任务（**W**：`.worktree/isla-incr-rewrite-20261124` 开关原生化＋`SmallSimplifications`；**V**：`.worktree/isla-scalar-persist-20261124` 读长标量域跨内层合并保留；**L**：`.worktree/isla-long-1125-20261125` 当前 `isarch` 2 小时 LOAD／STORE 摸底；以及阶段 2／3／P-G 开关评估），避免撞车：

| 顺序 | 任务项 | 针对问题 | 预期收益（量化估计） | 工程代价与涉及文件 | 与在途任务重叠说明 |
| ---: | --- | --- | --- | --- | --- |
| **1** | **堵住剩余 `Z3_simplify` 三个源码漏口**：<br>① `finite_domain.rs:644` 接入位向量 `ground::eval_exp`＋修常量 `None` 断链＋`finite_bits` 先查 `numeral`；<br>② `Context` 登记化简输出幂等真值表＋消解 `after_narrow` 无效二次 1.8 万节点化简；<br>③ `DefineConst` 对 `Var`／常量字面量／等臂 `Ite` 设 `pending = false`。 | 想法 5 | 消掉根内 61 万次 `Z3_simplify` 的 **65%–75%**（含 85% 的 1.7 万节点二次化简与 ~90% 的 9.8 万次定义投影化简），长根单轮 CPU **−25%~−35%** | **小**（约 120 行）：`smt/finite_domain.rs`、`smt/finite_domain/ground.rs`、`smt/no_smt.rs`、`smt/finite_domain/rewrites.rs`、`smt.rs` | **与 W 部分同文件但逻辑互补**：W 当前 `site-opt-first.patch` 只做了 `<=16` 节点无 `ITE` 的 `SmallSimplifications` 与枚举等号，**未做这三项**。建议等 W 原生化合入后立即基于新 `isarch` 实施。 |
| **2** | **`Val::Vector` 符号下标稀疏写链（消除 64 槽 `ztlb` 二次方膨胀）＋ `ZeroExtend` 越界直判** | 想法 2、<br>想法 6.3、<br>想法 6.5 | 把每轮 `add_to_TLB` 与 `lookup_TLB` 从 $64 \times r$ 槽嵌套 `ITE` 压为 $O(r)$（第 1..2 轮 $r=1..2$），单轮翻译阶段省 **150–250 秒**并消除跨轮状态膨胀；同时**清零 LOAD 的 4 次 `UnknownDeferredMode` 拒绝** | **中**（约 200–250 行）：`ir.rs`、`primop.rs`（`vector_access`／`vector_update`）、`smt/finite_domain/scalar.rs` | **零重叠**（不碰 W／V 的 `smt/finite_domain/prefix_index.rs`）。100% Isla 模型无关。 |
| **3** | **参数化纯函数摘要（根内＋跨根共享，自动命中 `pmpCheck` 等只读函数）** | 想法 1、<br>想法 6.2 | 把 `LD` 单根最多 **56 次**（每轮 7 次）64 条目 `pmpCheck` 压成 1–3 次构造＋毫秒级 `SymRemap` 实例化，每轮再省 **20%–25%** 步数与化简 | **中**（约 250–300 行）：`executor/region_summary.rs`、`executor/region_merge.rs`、`smt/transaction.rs` | **零重叠**。复用已有 `FunctionEffect` 与 `export_arm_suffix`／`SymRemap` 原语，100% 模型无关。 |
| **4** | **闭合第 3..8 轮重复页表遍历（两页不变量／巨页哈希 bug 决策）** | 想法 2、<br>想法 6.1 | 省掉 `LW／LWU` 第 3..4 轮与 `LD／SD` 第 3..8 轮共 **2–6 整轮 5 级 `pt_walk`**，对 8 轮 `LD／SD` 总工作量削减 **60%+**（决定 `LD／SD` 能否稳进 2 小时） | **小–中**：若允许修 `sail-riscv` `vmem_tlb.sail:144` 一行哈希顺序并配合第 2 步稀疏 `ztlb` 证 `vpn_k ∈ {vpn_0, vpn_1}` 命中，仅需 ~80 行；若不改 Sail 子模块，则扩展第 3 步摘要以覆盖只读内存＋确定性 `ztlb` 写的翻译子图 | **需用户／Claude 拍板边界**：是否允许修正 `sail-riscv/model/sys/vmem_tlb.sail:144` 与其自身注释不符的巨页哈希清零 bug（重编 IR），还是严格只在 `isla/` 内用函数摘要消化。 |
| **5** | **修复 `PrefixIndex`／`FiniteDomain` 4 处全量扫描、断崖清表与正整数乘积上界** | 想法 3、<br>想法 6.4 | 第 1 轮 `sail_mem_read@78` 从 **75 秒／根降到 <5 秒／根**；消除部分回退触发的全锚点重扫与 16k／32k／64k 满表雪崩 | **中**（约 180 行）：`smt/finite_domain.rs`、`prefix_index.rs`、`arithmetic.rs`、`scalar.rs` | **与 W、V 同文件（`prefix_index.rs`、`scalar.rs`、`arithmetic.rs`）**：务必等 W 和 V 均合入 `isarch` 后再派单，避免合并冲突。 |
| **6** | **收尾开关决策与按需并行兜底**：<br>• `coi_query_slicing` 保持关（或删除）；<br>• `incremental_choice_dag` 先修断言清图缺陷再测；<br>• 若第 5 步后仍有 >15 秒的 `combined_values`，接入 8 线程 `ArmReplay` 顶层分支并行。 | 想法 3、<br>想法 4 | 避免阶段 3 负优化拖累主线（省 36% RSS）；必要时利用空闲 43 核给重型枚举再提速 **5–6 倍** | **小–中**（约 150 行）：`arithmetic.rs`、`arm_replay.rs` | 与待办第 3 项（开关缺省开评估）直接对应，可直接作为该待办的关闭／改造依据。 |

---

## 本次核实所依据的代码与实测产物索引

- **生产源码基线**：`isla` 分支 `isarch@f0a1a6e8`，未修改主仓或子模块任何受控源码。
- **离线与在途实测证据**（因主机当前同时运行 2 小时 `long-1125` 与 V 的 2400 秒对照，一分钟负载 115、数据盘余量 39 GiB，直接复用同版本新鲜探针产物完成定量核对，零额外磁盘／CPU 争抢）：
  - 2 小时放宽超时基线与末段诊断：[result-load-2h-relaxed.md](../iter/result-load-2h-relaxed.md)、[result-late-roots-diagnosis.md](../iter/result-late-roots-diagnosis.md)
  - 增量重写前／后 `Z3_simplify` 逐站点计数：[result-simplify-incremental.md](../iter/result-simplify-incremental.md)、[result-incremental-rewrite.md](../iter/result-incremental-rewrite.md)、[sites-native.summary.log](../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-native.summary.log)、[simplify_sites.rs](../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/simplify_sites.rs)
  - 合入增量重写＋标量域保留后的第 1、2 轮逐根计时：[result-scalar-domain-persist.md](../iter/result-scalar-domain-persist.md)、[load-32028a56-candidate/summary.json](../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-32028a56-candidate/summary.json)
  - 阶段 3 与 P-G 实测对照：[result-stage3-choicedag-coi.md](../iter/result-stage3-choicedag-coi.md)、[result-pg-entry-1ms.md](../iter/result-pg-entry-1ms.md)
