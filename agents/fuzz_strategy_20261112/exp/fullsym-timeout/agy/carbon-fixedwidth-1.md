# 符号长度“输入输出定长、中间过程变长”的通用解法设计

## 总结论（先结论后细节）

用户的判断完全准确：`pt_walk` 超页对齐与页号拼接、`add_to_TLB` 构造 `levelMask`、`access_within` 区域掩码等热点，从块级输入输出看都是**定长位向量/布尔运算**，只是 Sail 用多态位向量 `bits('n)` 写出了变长中间量，迫使 Isla 在每个消费者原语处求有限域并逐个候选走分支。不改 Sail 模型、不枚举分支也有通用解法，按彻底程度与工程代价分为三条互补路线：

1. **路线 A（表示层代数化：`Val::SymBits { data, len, cap }`）可行且语义精确，但代码侵入面大且受 Z3 桶形移位器成本制约**：
   - 将变长位向量表示为“结构上界宽度 `cap` 的定长 SMT 位向量 `data` + 符号长度 `len`”，并维持**高位清零不变量**（下标 $\ge \text{len}$ 的位恒为 `0`）。
   - 在此不变量下，`zeros`、`ones`（含 Sail 编译出的 `not_vec(zeros(n))`）、`zero_extend`、`sign_extend`、`sail_truncate`、`sail_truncateLSB`、`subrange`/`slice`、`append`、各类移位、`eq_bits`、`length`、`unsigned`/`signed`、`clz`/`ctz` 全部都能在 SMT `QF_BV` 层用定长掩码、移位和 `ite` 精确表达，**无需枚举长度候选**；一旦遇到定长 `zero_extend(v, M)`、`truncate(v, M)` 或长度代数抵消（如 `pt_walk:157` 的 `(44 - low_bits) + low_bits == 44`），自动退化回普通定长 `Val::Symbolic`。
   - **真正的硬边界只有四处**：内存读写字节数 `read_mem`/`write_mem`（受访存事件原子粒度与 MMIO 回调签名约束）、非位向量的宿主 `Val::Vector` 分配、显式 `Monomorphize`、字符串格式化。Jib IR 的 `Instr::Init`/`Copy` 对局部槽不做运行时 `Ty::Bits(n)` 拦截，主要冲突点在 `primop_util::length_bits -> u32` 的 30 余处调用链，以及变长移位在 Z3 位爆破阶段引入 $O(W \log W)$ 桶形移位门电路（需配“单值急切收束”规避单值退化）。
2. **路线 B（不改 `Val` 表示：长度类符号统一具体化入口 + 随臂增量有限域）工程性价比最高，最适合第一时间止血**：
   - 把散落在各原语的候选提取、全栈活动守卫剪枝、子集上界继承收拢到唯一入口，并在事务保存点上增量维护选择锚点的存活掩码、过滤与锚点无关的 ~80% 前缀断言。改动仅限 4–6 个文件、零 Z3 位爆破退化，能立即消除 `read_mem_byte_count → combined_values` 百秒级停顿和未修原语的 `unknown_finite_domain`；但它不能消除多候选下的跨调用重复走臂，也无法处理无离散枚举源的自由符号长度。
3. **路线 C（区域级定长边界摘要：跨纯包装调用的“变长岛”闭合与 `ITE` 汇合）是介于 B 与 A 之间的最佳结构层桥梁**：
   - 现有 `consumer_continuation::try_join_after_last_use` 之所以没能兜住 `pt_walk` 和 `add_to_TLB`，根本原因是 Sail 的 `zeros`/`ones`/`zero_extend`/`trunc` 全是 `prelude.sail` 的包装函数（`Instr::Call`），而现有延续器遇到 `Call` 或 `RETURN` 就停。
   - 利用 Jib IR 静态类型（`Ty::AnyBits` vs 定长 `Ty::Bits(N)`/`Ty::Bool`/`Ty::Struct`）识别“变长岛”，允许子区域穿过纯包装调用直达所有活跃变量重归定长的汇合点，在那里每个存活长度只算一次原生 `Extract`/`Concat` 并用定长 `ITE` 汇合。既消除了后续执行的重复展开，又保持 Z3 公式为纯常量位段提取（零桶形移位开销）；在长度流入循环轮数、非纯内存访问或无有限域时则精确退回普通边界。
4. **推荐分阶段落地**：**阶段 1** 先上路线 B（统一入口 + 增量有限域与无关断言过滤），最快打通完整 LOAD/STORE DAG；**阶段 2** 扩展路线 C（跨纯包装调用的变长岛定长汇合），消除 `Val::Guarded` 跨调用重拆；**阶段 3** 按需在 RVV / 自由位宽场景引入路线 A（`Val::SymBits` + 单值急切收束）。

---

## 1. 路线 A：定长容量位向量 + 符号长度 + 算术掩码（表示层通用解法）

### 1.1 表示结构与核心不变量

在 `isla/isla-lib/src/ir.rs` 的 `Val<B>` 中引入代数变长位向量变体（仅在 TOML/CLI 开关启用且长度确实非单值时构造）：

```rust
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SymBits {
    /// 定长承载位向量，SMT sort 固定为 (_ BitVec cap)，cap >= 1。
    pub data: Sym,
    /// 真实动态位宽，SMT sort 为 (_ BitVec 128)（与 Sail int 编码一致）。
    pub len: Sym,
    /// 由表达式结构区间证明的具体容量上界，满足所有可达路径上 0 <=s len <=s cap。
    pub cap: u32,
}
```

**不变量 1（高位清零规范形，High-Zero Canonical Invariant）**
对任意合法 `SymBits { data, len, cap }`，记 $\ell$ 为 `len` 的无符号值（已证 $0 \le \ell \le \text{cap}$），`data` 的低 $\ell$ 位（位下标 $0 \dots \ell-1$）等于 Sail `bits('len)` 的真实位内容，**所有高位下标 $\ell \le i < \text{cap}$ 恒等于 `0`**：
$$\text{data} \ \& \ \neg \text{low\_mask}(\text{cap}, \ell) = 0_{\text{cap}}$$
其中定长容量 $W = \text{cap}$ 上的低 $\ell$ 位全 `1` 掩码定义为纯 `QF_BV` 算术式（不分支、不查求解器）：
$$\text{low\_mask}(W, \ell) \triangleq \text{ite}\Big(\ell \ge_u W,\ \text{ones}(W),\ \text{bvsub}\big(\text{bvshl}(1_W,\ \ell|_{W}),\ 1_W\big)\Big)$$
这里 $\ell|_W$ 表示将 128 位 `len` 调整为 $W$ 位（$W < 128$ 时取 `Extract(W-1, 0, len)`，外层 $\ell \ge_u W$ 已拦截高位截断；$W > 128$ 时 `ZeroExtend(W-128, len)`）。当 $\ell = 0$ 时，$(1_W \ll 0) - 1_W = 0_W$，`data = 0_W`，自然表达 Sail 允许而 SMT-LIB 禁止的零长位向量 `bits(0)`。

**不变量 2（结构容量无硬编码上限）**
`cap` **不设任何人为魔数上限**，完全由两类精确结构来源推导（复用并扩展 `isla/isla-lib/src/smt/no_smt.rs:210` 的 `bitvector_range`）：
1. **缩减/切片类原语**（`subrange`、`slice`、`sail_truncate`、`sail_truncateLSB`）：源位向量已有容量 $W_{\text{src}}$，新容量直接取 $\min(W_{\text{src}}, \text{structural\_max}(\text{width})) \le W_{\text{src}}$，恒有界；
2. **生成/扩展类原语**（`zeros(n)`、`ones(n)`、`zero_extend(v, m)`、`sign_extend(v, m)`、`append`）：对长度表达式 DAG 递推无符号上界（在现有 `ITE`/`BADD`/`BSUB`/`BAND`/`ZERO_EXT`/`SIGN_EXT`/`EXTRACT` 基础上补齐常量乘 `BMUL` 与小移位 `BSHL` 的精确区间）。例如 `add_to_TLB`（`sail-riscv/model/sys/vmem_tlb.sail:141`）中 `level ∈ [-3..4]`、`step ∈ {9, 10}`，O(DAG) 直接算出精确上界 `cap = 40`，`sv_width - 12` 算出 `cap = 45`，耗时不足 1 微秒且零 SMT 查询。仅当长度来自完全无上界的自由输入（上界超出 `u32::MAX`）时，因 `QF_BV` sort 本身要求有限位宽，自然回落到具体化路径。

**不变量 3（单值急切收束，Eager Constant Collapse）**
每次构造或变换得到 `(data, len, cap)` 时，先调用零查询常量识别（`Z3_is_numeral_ast` / `structural_i128` 或已缓存的单值域）：一旦确认 `len == c`（具体常数 $c \le \text{cap}$），**立即执行 `Extract(c-1, 0, data)`（$c=0$ 则返回 `Val::Bits(B::zeros(0))`）退化为普通定长 `Val::Symbolic` / `Val::Bits`**，绝不让单值路径背负后续的桶形移位器。

---

### 1.2 全部相关原语的定长算术语义与位宽正确性验证

下表给出各原语在 `SymBits` 上的精确公式，重点核验**高位清零、符号扩展、加减进借位截断、高低位拼接及与 Sail `prelude` 组合**的语义等价性（其中定长位向量 `Bits(k)` / `Symbolic(BV(k))` 统一视作 `len = k, cap = k` 的特例；安全前提在延后区域统一走已有的 `solver.defer_safety_check` 登记出口义务，在普通模式走范围证明）：

| 原语类别 | Sail / Isla 原语 | 安全义务 | 结果 `(data', len', cap')`（设已零扩展对齐至 $W'$） | 位宽边界与正确性要点 |
| --- | --- | --- | --- | --- |
| 全零构造 | `zeros(n)` | $0 \le_s n$ | `(0_W, n, W)`，$W = \max(1, \text{ub}(n))$ | $\ell=0$ 时仍为 `0_W`，满足高位清零 |
| 全一构造 | `ones(n)` 及 `sail_ones(n) = not_vec(zeros(n))` | $0 \le_s n$ | `ones`: `(low_mask(W, n), n, W)`；`not_bits(x)`: `((~x.data) & low_mask(W, x.len), x.len, W)` | **关键点**：`sail-riscv` 把 `ones(shift)` 编译为 `not_bits(zeros(shift))`（见 `result-fd-project2.md`）。`not_bits` 带 `low_mask` 后，`~0_W & low_mask(W, n) == low_mask(W, n)`，无需特判函数名即天然等价 |
| 按位与/或/异或 | `and_bits` / `or_bits` / `xor_bits` | $\ell_a = \ell_b$ | `(a.data op b.data, a.len, max(W_a, W_b))` | 两侧高位 $\ge \ell$ 均为 `0`，$0 \ \&/\mid/\oplus \ 0 = 0$，**无需额外掩码** |
| 模加/模减 | `add_bits` / `sub_bits` / `add_bits_int` / `sub_bits_int` | $\ell_a = \ell_b$（整数加减无此项） | `((a.data ± b.data) & low_mask(W, a.len), a.len, W)` | 加法向第 $\ell$ 位进位、减法向第 $\ell \dots W-1$ 位借位为 `1`，**必须 `& low_mask` 截断回 $\bmod 2^\ell$** |
| 位相等比较 | `eq_bits(a, b)` / `neq_bits` | $\ell_a = \ell_b$ | 返回定长布尔：`zext_W(a.data) == zext_W(b.data)` | 因两侧 $\ge \ell$ 位均已清零，低 $\ell$ 位相等当且仅当整字相等（含 $\ell=0$ 时 `0 == 0` 为真） |
| 零扩展 | `zero_extend(v, m)` / `Op::ZeroExtend(m)` | $m \ge_s \ell_v$ | $m$ 具体：直接提取/零扩到 $m$ 位，**返回定长 `Val::Symbolic(BV(m))`**；$m$ 符号：`(zext_{W'}(v.data), m, W')` | 因 `v.data` 在 $[\ell_v .. W_v-1]$ 已全为 `0`，而 $m \ge \ell_v$，故 $[m .. W'-1]$ 自动全为 `0`（即便保守 $W_v > m$，第 $m .. W_v-1$ 位也必为 `0`，直接 `Extract(m-1,0)` 不丢位） |
| 符号扩展 | `sign_extend(v, m)` | $m \ge_s \ell_v \ge_s 1$ | 符号位 $s = \text{Extract}(0,0, \text{bvlshr}(v.\text{data}, (\ell_v - 1)|_{W_v}))$；扩展掩码 $M_{\text{ext}} = \text{low\_mask}(W', m) \ \& \ \neg\text{low\_mask}(W', \ell_v)$；`data' = zext_{W'}(v.data) \| ite(s == 1, M_ext, 0)` | 精确把 $[\ell_v .. m-1]$ 置为符号位 $s$，同时保持 $[m .. W'-1]$ 全为 `0`；若 $m$ 具体（如 `entry.vpn = sign_extend(vpn, 45)`），立即收束为定长 `BV(45)` |
| 低位截断 | `sail_truncate(v, m)` | $0 \le_s m \le_s \ell_v$ | `data' = Extract_{W'-1..0}(v.data) & low_mask(W', m)`，$W' = \min(W_v, \text{ub}(m))$ | $m$ 具体时直接等价于 `Extract(m-1, 0, v.data)`，收束为定长 `BV(m)` |
| 高位截断 | `sail_truncateLSB(v, m)` | $0 \le_s m \le_s \ell_v$ | `data' = Extract_{W'-1..0}(bvlshr(v.data, (\ell_v - m)|_{W_v}))` | 因 `v.data` 在 $\ge \ell_v$ 处全为 `0`，逻辑右移 $\ell_v - m$ 位后，$\ge m$ 处天然为 `0` |
| 动态位段提取 | `subrange_internal(v, hi, lo)` / `slice_internal(v, lo, w)` | `subrange`: $0 \le_s \text{lo} \le_s \text{hi} <_s \ell_v$, $w = \text{hi}-\text{lo}+1$ | `data' = Extract_{W'-1..0}(bvlshr(v.data, lo|_{W_v})) & low_mask(W', w)` | 若 $w$ 可化简为常数（如 `vpn[(level+1)*9-1 .. level*9]` 的 $w \equiv 9$），不变量 3 立即收束为定长 `BV(9)` |
| 位拼接 | `append(lhs, rhs)` (`@`) | 无 | $\ell' = \ell_l + \ell_r$，$W' = \min(W_l + W_r, \text{ub}(\ell'))$；`data' = bvshl(zext_{W'}(lhs.data), \ell_r|_{W'}) \| zext_{W'}(rhs.data)` | 因 `rhs.data` 高于 $\ell_r$ 的位全为 `0`，按位或不会污染 `lhs` 左移后的低位；**代数抵消亮点**：在 `pt_walk:157` 中 $\ell_l = 44 - k, \ell_r = k$，Z3 `simplify` 将 $\ell'$ 化为常数 `44`，当场收束回定长 `BV(44)`！ |
| 逻辑/算术移位 | `shiftl` / `shiftr` / `arith_shiftr` / `shift_bits_*` | 无（Sail 整数移位允许负量反转方向） | 左移：`bvshl(data, s) & low_mask(W, \ell)`（越界 $\ge \ell$ 取 `0`）；逻辑右移：`bvlshr(data, s)`（高位本就是 `0`，免掩码）；算术右移：逻辑右移后对 $[\max(0, \ell - s) .. \ell - 1]$ 按符号位或上掩码 | 左移必须用 `low_mask` 清掉移出 $\ell$ 边界的位；算术右移必须从动态最高位 $\ell - 1$ 取符号位，不能误用定长容器最高位 $W - 1$ |
| 长度与整数转换 | `length(v)` / `sail_unsigned` / `sail_signed` / `clz` / `ctz` | 转换受 128 位表示检查 | `length`: 直接返回 `Val::Symbolic(v.len)`；`unsigned`: `zext_128(v.data)`；`signed`: 同 `sign_extend(v, 128)`；`clz`: `clz_cap(v.data, W) - (W - v.len)`；`ctz`: `ctz_cap(v.data \| (1 << v.len), W+1)` | `clz` 与 `ctz` 均有无分支恒等式（含全零与 $\ell=0$ 边界），直接返回符号整数 |

**具体算例核验（`add_to_TLB`，`sail-riscv/model/sys/vmem_tlb.sail:141-153`）**：
1. `shift = level * 9`（RV64 分页合并路径上 `shift` 为符号值，结构上界 $W = 36$）；
2. `levelMask = ones(shift)` $\rightarrow$ `SymBits { data: low_mask(36, shift), len: shift, cap: 36 }`（0 次分支，0 次有限域枚举）；
3. `vpn = vpn & ~(zero_extend(levelMask, sv_width - 12))`：合并后的 `vpn` 为 `SymBits { cap: 45, len: sv_width - 12 }`，`zero_extend` 产出 `SymBits { data: zext_45(levelMask.data), len: sv_width - 12, cap: 45 }`，取反掩码并按位与，全程在 45 位定长字上完成；
4. `entry.levelMask = zero_extend(levelMask, 45)`、`entry.vpn = sign_extend(vpn, 45)`、`entry.ppn = zero_extend(ppn, 44)`：目标宽度 `45`、`44` 均为具体常数，不变量 3 将三个字段**全部收束回普通定长 `Val::Symbolic`**，整个 `add_to_TLB` 从头到尾只有 1 条执行流。

---

### 1.3 与 Isla 现有 Jib IR 类型及运行时的冲突点与无侵入接入方式

核查 `isla/isla-lib/src/ir.rs`、`executor.rs`、`primop_util.rs`、`memory.rs` 与 `executor/samples.rs` 后，真实冲突点与接入方式如下：

1. **Jib IR 的 `Instr::Decl` / `Init` / `Copy` 并不拦截变长局部值（好消息）**：
   - Sail 编译器对多态位向量 `bits('n)` 生成的 Jib 类型本就是 `Ty::AnyBits`（`%bv`），仅对静态已知宽度生成 `Ty::Bits(n)`（`%bv44` 等）。
   - 更关键的是，在 `isla/isla-lib/src/executor.rs:2371-2385` 和 `937-947` 中，`Instr::Init` 与局部 `Instr::Copy` 直接存入 `UVal::Init(Val<B>)`，**不做运行时 `Ty::Bits(n)` 宽度断言**（这也是现有 `Val::Guarded` 位宽树能驻留局部变量的根基）。无需改动 Sail 编译器或 Jib IR 解析器。
2. **代码层最大冲突点：`primop_util::length_bits(&Val<B>) -> Result<u32, ExecError>`（`primop_util.rs:100`）**：
   - 全库有 30 余处原语和工具函数（`MixedBits` 分段定位 `mixed_bits_slice`、`merge_bit_width`、`vector_ite_compatible`、`memory::data_bytes`）假设任意位向量 `Val` 都能同步返回唯一 `u32` 长度。
   - **接入规则**：
     - **禁止将 `SymBits` 混入 `Val::MixedBits`**：`append` 一旦任一侧是 `SymBits`，统一将另一侧（含 `MixedBits`）转为 SMT 位向量，走 `SymBits` 算术移位拼接；
     - **区域值合并升级（`primop_util.rs:971` `merge_val_inner_mode`）**：当两臂位向量宽度不同或任一侧为 `SymBits` 时，不再退化构造多层 `Val::Guarded` 树，而是统一零扩展至 `cap = max(cap_a, cap_b)`，合成单个 `SymBits { data: ite(c, zext(a), zext(b)), len: ite(c, len_a, len_b), cap }`。
3. **必须在边界具体化的四类硬消费者（无法或不应保持符号长度）**：
   - **内存读写字节数（`read_mem*` 的 `bytes`、无定长数据的 `write_mem*`）**：虽然 `SeqMemory` 底层是字节数组 `Array(BV(64), BV(8))`，理论上可读 $B_{\max}$ 字节再掩码，但：(i) `Event::ReadMem { bytes: u32, .. }`（`smt.rs:556`、`path_cache/event.rs:24`、`executor/samples.rs:280`、`executor/merge_glue.rs:212`）依赖具体 `bytes` 表达单拷贝原子访存事件与字节重叠分析；(ii) `Region::Custom`（MMIO 设备回调签名硬编码 `bytes: u32`）和 `Region::Constrained` 无法接受符号字节数。因此**访存字节数属于真正的物理边界，在此处用路线 B 的守卫剪枝具体化为 `{1, 2, 4, 8}` 是最干净的设计**（在单指令 `concrete_consumer` 内各发一条带 `memory_guard` 的 `ReadMem`，出口若合入 `SymBits` 即可继续定长前行！）。
   - **架构寄存器写入与顶层返回（`executor.rs:948`、`ir.rs:551`、`samples.rs:335`）**：架构寄存器声明为具体 `Ty::Bits(N)`。写入寄存器或顶层函数返回时，若 `SymBits.len` 经化简等于 `N`，直接收束为 `Val::Symbolic(BV(N))`；若仍为多值符号长度，则调用统一具体化入口拆分。
   - **非位向量的宿主 `Val::Vector` 初始化（`vector_init`、`internal_vector_init`）、RVV 寄存器组拆包（`isla_read_vreg`/`isla_pack_vreg`）、字符串转换（`dec_str`/`hex_str`）及 `Instr::Monomorphize`**：元素个数决定宿主 `Vec<Val>` 长度或字符串字面量，保留在具体化入口处理。
4. **性能副作用评估（Z3 内部化与位爆破）**：
   - 常量切片 `Extract(hi, lo, x)` 在 Z3 中只做位线重绑（0 个布尔门），而符号移位 `bvlshr(x, lo)` 与 `1 << len` 在位爆破时生成 $O(W \log W)$ 个 MUX 门。若盲目全局替换，单值路径也会变慢；因此**不变量 3（单值急切收束）+ 仅在多候选合并区域开启**是路线 A 成立的必要前提。

---

## 2. 路线 B（退一步方案）：长度类符号统一入口 + 随臂增量有限域

### 2.1 核心机制设计（不改 `Val<B>` 表示）

针对当前“修完 `zeros@0` 冒出 `ones(shift)`、修完 `ones` 冒出 `zero_extend@0`、修完 `within_clint` 冒出 `read_mem_byte_count`”的现象，根因不在具体原语，而在现有有限域与枚举入口有三处结构性缺口：
1. **缓存脆弱**：`isla/isla-lib/src/smt/finite_domain/prefix_index.rs:146-148, 180-185` 在每次追加 `Assert` 或切换事务守卫时清空整张 `domains` 表（如 `result-within-clint.md:50` 中同一宽度符号 `v661` 因活动守卫从 3 个增至 4 个即缓存失效，重跑 100 组输入 × 945 条断言）；
2. **联合推导未按锚点过滤无关断言**：`finite_domain/arithmetic.rs:323, 363` 的 `combined_values` 对每组输入遍历全部 `prefix.assertions()`，而 `result-within-clint.md:48` 实测 943 条普通断言中仅 179 条含输入锚点（81% 完全无关）；
3. **守卫剪枝触发过窄**：`symbolic_length.rs:672` 与 `arithmetic.rs:275` 的 `refine_guarded_values` 仅当 `Bounded` 含越过 `RequireWithin` 的越界值时才触发，且只看 `transaction_conditions.last()`；不仅漏掉更早压栈的活动守卫，也让所有候选均合法但部分已被当前臂守卫排除的原语（如 `read_mem_byte_count`）白跑全量 `combined_values` 或拆出死臂。

**路线 B 由三个通用组件构成**：

1. **长度/计数/索引原语的唯一具体化入口 `resolve_concrete_int_param`（位于 `executor/symbolic_length.rs`）**：
   - 所有需要具体整数参数的原语（`zeros`、`ones`、`zero_extend`、`sign_extend`、`sail_truncate`、`sail_truncateLSB`、`replicate_bits`、`slice_internal`、`subrange_internal`、`get_slice_int`、`isla_mask_from_low_bits`、`read_mem_byte_count`、`vector_init`、`vector_access`/`update`、`isla_read_vreg`/`pack_vreg` 等）声明各自的 `ConsumerBounds { range: RangeInclusive<i128>, established: bool }`，统一走同一流水线：
     $$\text{继承同源上界} \longrightarrow \text{增量锚点域求值} \longrightarrow \text{全栈活动守卫剪枝} \longrightarrow \begin{cases} \text{空集} \implies \text{Dead} \\ \text{单值 } v \implies \text{断言 } s=v \text{（若经收紧）并直接返回 } v \\ \text{多值 } V \implies \text{拆分 } s=v_0 \text{ 与 } s \neq v_0\text{，向两臂下传 } \{v_0\} \text{ 与 } V \setminus \{v_0\} \end{cases}$$
2. **随事务保存点携带的增量锚点存活集 `ArmAnchorDomains`（位于 `smt/finite_domain/`）**：
   - 长度表达式底层的有限域来源几乎总是少量离散选择锚点（枚举比较、布尔分支、`ITE` 叶常量、掩码位段）。在 `PrefixIndex` 中缓存**仅依赖已发布普通断言**的锚点基底域（不受 `transaction_conditions` 守卫切换影响，守卫变化绝不清空普通断言基底！）；
   - 在 `Savepoint` 栈上维护当前逻辑臂的增量收紧表 `HashMap<Sym, SmallBitSet>`：每次 `start_transaction_with_guard(g)` 压入守卫 `g` 时，仅用 `g` 增量过滤受影响锚点的存活位图；`rollback_transaction` 自动随保存点弹出恢复，并行臂导出（`SymRemap`）时按符号映射同步存活集或惰性重建。
3. **联合推导的相关断言预筛与同源上界复用**：
   - 在 `combined_values` 入口先对 `graph.inputs` 的锚点集合跑一次 DAG 依赖标记（复用 `projection.rs:20` `AnchorProjection::contains_anchor` 的非递归遍历），只保留含至少一个输入锚点的断言进入组合循环，直接砍掉 ~80% 无关断言扫描；
   - 将 `Savepoint::operand_bound` 从绑定单一 `(sym, SourceLoc)` 升级为按 `sym`（及定义等价源符号）在当前延迟臂内跨指令共享：上游 `within_clint` 或第一次窄化收紧出的宽度集合，下游 `read_mem_byte_count` O(1) 直接命中复用。

### 2.2 路线 A 与路线 B 的全面对比

| 维度 | 路线 A（定长容量位向量 `SymBits` + 算术掩码） | 路线 B（统一具体化入口 + 随臂增量有限域） |
| --- | --- | --- |
| **执行路径与原语调用次数** | 串联 $M$ 个变长原语、$K$ 个候选长度只需 **$O(M)$ 次调用、1 条执行流**，不构造 `Val::Guarded` 位宽树 | 每个跨调用边界仍走 $O(K_{\text{live}})$ 个存活候选臂，串联 $M$ 个包装调用为 $O(M \cdot K_{\text{live}})$ |
| **自由符号长度（无有限域 `Unknown`）** | **原生支持**（只要有结构上界如 `0..=64`，无需离散候选即可一条公式算穿） | **不支持**（`PathConditions::bounds` 为 `None` 时在延后区域仍需拒绝或回退模型枚举） |
| **Z3 求解负担** | 消除了候选推导开销，但在公式中引入桶形移位器 `bvlshr`/`bvshl`（需靠单值急切收束控制位爆破规模） | 生成给 Z3 的全是具体位宽的 `Extract`/`Concat`/`ZeroExtend`（0 桶形移位门），求解器友好度最高 |
| **代码改动面与风险** | 高：触及 `Val<B>`、`merge_val`、`length_bits` 及 ~25 个位向量原语，需逐原语做位级 SMT 等价证明 | 低：不改 `Val<B>` 与 Jib 执行语义，仅改 `finite_domain` 与 `symbolic_length`/`primop` 参数入口（4–6 个文件） |
| **对 `read_mem` 字节数热点的效果** | 仍需在 `read_mem` 硬边界回落到路线 B 做字节数具体化 | **直接命中并消除** `read_mem_byte_count → combined_values` 热点 |

---

## 3. 路线 C：从“输入输出定长”出发的区域级摘要（变长岛定长汇合）

### 3.1 为什么现有延续器没拦住，以及如何做通用区域级摘要

可以做区域级摘要，而且 Isla 其实已经在 `isla/isla-lib/src/executor/region_merge/consumer_continuation.rs:6`（`try_join_after_last_use`）里写出了这个思路的雏形——“保留各臂真实具体位宽继续往前跑，等变长临时槽死掉后再重新汇合”。**它之所以在 `pt_walk` 和 `add_to_TLB` 上完全没生效，是因为两个实现局限制约了它**：
1. **被 `prelude.sail` 包装函数截断**：Sail 标准库把 `zeros`、`ones`、`zero_extend`、`sign_extend`、`trunc` 全部编译成独立的包装函数调用（`Instr::Call`），见 `sail-riscv/model/prelude/prelude.sail:89-102`。而在 `consumer_continuation.rs:31, 60` 中，延续器既排除了 `*dest == RETURN`，又在遇到任何 `Instr::Call` 时立即 `break`，导致每次刚算出变长位向量准备返回调用者，就退化成 `Val::Guarded` 树；
2. **只盯单个槽位死点，未追踪多步变长传递闭包**：在 `add_to_TLB` 中，变长值从 `ones(shift)` 传给 `zero_extend(levelMask, sv_width - 12)` 再传给 `not_vec`，经过 3–4 个局部 `%bv` 槽才最终写入全定长字段的 `TLB_Entry`（45/45/44/64/64 位）。

**通用区域级摘要方案（跨纯调用的“变长岛”闭合汇合，Width-Closed Subregion Summary）**：

1. **静态/动态识别定长闭合边界（对任意 Sail 模型通用，零函数名硬编码）**：
   - 利用 Jib IR 自带的类型信息与 `executor/region_summary.rs:67` 已有的纯函数摘要 `function_effect_summaries`：凡类型为 `Ty::Bits(N)`、`Ty::Bool`、`Ty::I64`、`Ty::I128`、`Ty::Enum` 或字段递归满足上述条件的 `Ty::Struct` 均为**定长类型**；仅 `Ty::AnyBits`（`%bv`）或含 `AnyBits` 的复合类型为**变长载体**。
   - 当某原语因符号长度产生多宽度候选分支时，记当前帧及调用栈上持有变长值（`Ty::AnyBits` 或不同位宽 `Val::Guarded`）的活跃局部槽集合为**变长污点集 $V_{\text{var}}$**。
   - 允许延续子区域穿过任何无回边且效应满足推演准入（`Effect::Pure` / `ReadsState` / 可延后义务）的 `Instr::Call` 与 `Instr::End` 返回边界，一路推进各候选臂，**直到到达第一个使活跃变长污点集清零（$V_{\text{var}} = \emptyset$）的后支配点 `pc_join`**！
2. **按有效控制参数去重求值并用 `ITE` 汇合（每个长度只算一次）**：
   - 在变长岛入口提取驱动该岛变长原语的符号长度参数 $\ell$（例如 `add_to_TLB` 中构造 `entry.levelMask` 的 `shift`，或 `pt_walk:157` 中的 `low_bits`），由路线 B 求得精确存活候选集 $D = \{v_1, \dots, v_K\}$。
   - **按长度值分桶而非按路径历史分桶**：例如合并路径涵盖 Sv39/Sv48/Sv57，三种模式在 `level = 1` 时都给出同一个 `shift = 9`。进入变长岛时以守卫 `shift == v_i`（$v_i \in \{0, 9, 18, 27, 36\}$）建立 $K=5$ 个具体宽度子臂，**每个长度 $v_i$ 只执行 1 次岛内指令**（在岛内所有位宽均为具体常数，生成纯正的零成本 Z3 `Extract`、`Concat`、`ZeroExtend`！）。
   - 在 `pc_join` 处，由于 $V_{\text{var}} = \emptyset$，所有 5 个子臂产出的活跃变量（如 `pt_walk:140` 的 `Bool`、`pt_walk:157` 的 `bits(44)`、`add_to_TLB:153` 的 `TLB_Entry` 结构体）在 SMT 层**100% 具有相同的定长 sort**，直接调用现有 `finish_arrivals` 一次性折叠成单个定长 `ITE` 表达式！后续的 `tlb_hash`、64 项 TLB 向量写入、权限检查和外层访存全部只执行 1 次。

### 3.2 何时可行、何时不行（精确边界判据）

| 场景类别 | 是否可行 | 原因与具体例子 | 越界时的规范处置 |
| --- | --- | --- | --- |
| **纯位段构造、对齐检查、掩码与定长结构体组装** | **完全可行** | 如 `pt_walk:140`（输出 `Bool`）、`pt_walk:157`（输出 `bits(44)`）、`add_to_TLB:141-153`（输出全定长字段 `TLB_Entry`）、`access_within:49`（输出 `Bool`）：中间含 `%bv`，出口全部收束为定长类型且无外部副作用 | 直接在首个 $V_{\text{var}} = \emptyset$ 后支配点完成定长 `ITE` 汇合 |
| **长度流入普通 RAM 读取字节数，随后扩回定长寄存器值** | **分两段可行** | 如 `execute_LOAD → vmem_read_addr → read_mem(addr, bytes)`：`read_mem` 本身需按 `bytes ∈ {1,2,4,8}` 在单指令 `concrete_consumer` 内各发一条带 `memory_guard` 的原子 `Event::ReadMem`（若命中 MMIO `CustomRegion` 则需具体分派）；但读出的 `8*bytes` 位数据填入定长缓冲区并经 `extend_value` 扩为定长 `bits(64)` 后，$V_{\text{var}}$ 再次归零 | 访存指令处保留带守卫的各宽度 `ReadMem` 事件，在 `extend_value` 定长出口处立即 `ITE` 汇合，不让 4 种宽度各自重复跑后续 `set_X` 与指令收尾 |
| **长度流入循环次数，且循环体含重度状态/访存效应** | **不能消掉循环轮次，仅能在循环出口汇合定长返回值** | 如 `vmem_read_addr`（`vmem_utils.sail:170-204`）非对齐拆分的 `n = width / bytes_per_access` 控制 `repeat` 循环跑 1/2/4/8 轮，每轮触发完整 `translateDataAddr`（含 PTW + PMP）与 `mem_read`。循环次数改变的是访存事件序列长度与地址翻译次数，不是纯位宽算术 | 各候选跑完对应轮数（或以 `i < n` 守卫条件化展开至 $\max(n)$ 轮）后，在函数返回定长 `Ok(data : bits(8*width))` 处汇合 |
| **长度无离散有限域（`FiniteDomain::Unknown`）或基数极大** | **路线 C 不可行（需转路线 A）** | 若长度来自未受枚举约束的自由寄存器位段（如 0..64 任意整数），不存在小候选集 $D$ 可供逐值展开 `ITE` | 路线 C 不启动；若启用路线 A（`Val::SymBits`），则无需枚举直接算术表达，否则按原语义报 `unknown_finite_domain` / 普通分叉 |
| **变长位向量长期逃逸至全局容器或函数顶层 `AnyBits` 返回** | **局部不可行** | 若某模型把 `Ty::AnyBits` 直接存入全局列表或直至指令结束仍未转为定长类型，则不存在 $V_{\text{var}} = \emptyset$ 的汇合点 | 保持现有 `Separate` 片段或交由路线 A `SymBits` 承载 |

---

## 4. 分阶段落地路径与可验证指标

所有阶段严格遵守：**不加任何步数/嵌套/片段/域大小上限；`Unknown` 与超时默认 `panic`/拒绝；不改 Sail 模型；不硬编码任何模型函数名或寄存器名；新增行为走 `[execution_limits.path_merge]` TOML 与对应 CLI 开关，默认关闭先行。**

### 阶段 1（最快止血）：长度原语统一具体化入口 + 随臂增量有限域与无关断言过滤（路线 B）

- **目标**：一次性消除 LOAD/STORE 长根及后继任务中的 `read_mem_byte_count → combined_values` 联合有限域瓶颈，并批量封死所有同类长度/位宽/字节数原语的 `unknown_finite_domain`。
- **实施要点**：
  1. 在 `isla/isla-lib/src/smt/finite_domain/` 中：(a) 为 `combined_values` 增加输入锚点 DAG 相关性预筛（跳过不含任何输入锚点的普通断言，实测可过滤 ~81% 断言）；(b) 将普通断言的锚点上界与投影结果同活动事务守卫解耦，切换/追加事务守卫不再清空普通断言基底缓存；(c) 守卫剪枝遍历完整 `transaction_conditions` 栈（替代仅看 `last_guard`）。
  2. 在 `isla/isla-lib/src/executor/symbolic_length.rs` 与 `primop.rs` 建立统一入口 `resolve_concrete_int_param`，一次性接入 `zeros`、`ones`、`zero_extend`、`sign_extend`、`sail_truncate`、`sail_truncateLSB`、`replicate_bits`、`slice_internal`、`subrange_internal`、`get_slice_int`、`isla_mask_from_low_bits`、`read_mem_byte_count` 等全部同类消费者，并支持同源符号跨指令继承收紧后的 `OperandBound`。
  3. 配置开关：`execution_limits.path_merge.incremental_finite_domain = false`（CLI：`--incremental-finite-domain`）。
- **可验证指标**：
  - **正确性与覆盖**：参数化夹具覆盖全部接入原语（含正负候选、多层守卫、枚举比较派生条件、回滚恢复），新旧可达路径与返回值逐项等价；延后区域内强制 SMT 查询数 = `0`，`unknown_finite_domain` = `0`。
  - **性能指标（`public-Super-Server`，冻结 RV64 IR，B-retry，`-T 64`，RSS 64 GiB）**：
    - LOAD 1800s 探针：`unknown_finite_domain` 拒绝保持 `0`；末窗活跃栈中 `read_mem_byte_count → combined_values` 占比从基线的 **100%（25/25）降至 `< 5%`**，单次 `read_mem_byte_count` 耗时从百秒级降至 **`< 10 ms`**；5 个后继任务全部越过普通 RAM 读取字节数判定。
    - STORE 600s 探针：4 个原始长根汇合墙钟不退化（$\le 550\text{s}$），全场联合有限域采样栈占比从 **19.5%（15/77）降至 `< 3%`**。

### 阶段 2（结构消重）：跨纯包装调用的“变长岛”定长汇合（路线 C）

- **目标**：让含变长中间量的子计算（如 `pt_walk` 超页检查/页号拼接、`add_to_TLB` 掩码构造与 `TLB_Entry` 组装）跨过 `prelude` 纯包装函数直达定长出口一次性 `ITE` 汇合，消除多层 `Val::Guarded` 跨调用反复拆合。
- **实施要点**：
  1. 扩展 `isla/isla-lib/src/executor/region_merge/consumer_continuation.rs`：结合 `region_summary` 纯函数摘要，允许延续区域进出无回边纯函数调用（含 `RETURN` 传递），追踪活跃局部槽的变长污点集 $V_{\text{var}}$，在首个 $V_{\text{var}} = \emptyset$ 后支配点调用 `finish_arrivals` 合并为原生定长 `ITE`。
  2. 对同一控制长度符号 $\ell$ 按取值去重执行子臂（相同长度值只算一次）。
  3. 配置开关：`execution_limits.path_merge.width_closed_continuation = false`（CLI：`--width-closed-continuation`）。
- **可验证指标**：
  - **结构指标**：`pt_walk` + `add_to_TLB` 定向夹具与 LOAD 600s 探针中，`concrete_values` 统计的 `Val::Guarded` 创建数（`created`）与消费者子区域重启数（`consumer_regions`）**下降 $\ge 70\%$**；`add_to_TLB` 内 64 项 TLB 向量的写入每根只执行 **1 次**。
  - **性能与等价性**：LOAD 原始七根从第五次 PMP 首折叠到根出口验证完成的耗时（当前约 330–350s）**缩短 $\ge 30\%$**，峰值 RSS 不高于阶段 1，PMP=2 双输入 `judge` 前后态与基线逐字段一致。

### 阶段 3（代数完备化，按需推进）：`Val::SymBits` 定长容量算术表示 + 单值急切收束（路线 A）

- **目标**：面向自由区间符号长度（无枚举锚点，阶段 1/2 报 `unknown_finite_domain`）及大基数变长场景（如 RVV 向量掩码与变长寄存器切片），在表示层彻底消除按长度分叉。
- **实施要点**：
  1. 在 `ir.rs` / `primop_util.rs` / `primop.rs` 引入 `Val::SymBits { data, len, cap }`、无上限结构区间上界求值器与**不变量 3（单值急切收束）**；按 1.2 节公式实现全部位向量原语与区域合并提升，仅在 1.3 节四类硬边界回落到阶段 1 的 `resolve_concrete_int_param`。
  2. 配置开关：`execution_limits.path_merge.symbolic_width_bits = false`（CLI：`--symbolic-width-bits`）。
- **可验证指标**：
  - **位级形式化等价**：全部 ~20 个位向量原语在 `0`、`1`、`cap-1`、`cap`、负数最高位、加减进借位、`append` 长度抵消、`clz`/`ctz` 全零等边界上，用独立 Z3 验证 `SymBits` 输出与逐长度具体枚举 `ITE` 的不等式为 **UNSAT**。
  - **能力突破指标**：自由有界长度夹具（仅给 `0 <= len <= 32` 区间约束、无离散枚举源）在延后区域内实现 **0 分叉、0 SMT 查询、0 `unknown_finite_domain`**；全符号 LOAD/STORE 出口验证与终态求解总耗时相比阶段 2 无位爆破退化，样本 `judge` 100% 一致。
