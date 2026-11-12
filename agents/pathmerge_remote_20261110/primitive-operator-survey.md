应当把纯计算接成模型声明的通用 extern；SYMBOLIC 版本不再保留逐位循环备用实现。
clmul／clmulr／popcount 已有这条接线；新增工作的重点是 GHASH、向量计数／反转，以及查表和前缀计算。
这些候选直接涉及当前未确认的 12 个 clause；这表示调用关系，不表示已经证明能解除 12 项超时。
单线程实验确认 clmul 循环的分支组合随位宽指数增长，原语表达式只需线性数量的位向量项；大位宽等价证明宜分步完成。
RFWVVTYPE 的浮点 flags 查询超时另行处理；本次仅调研并写本报告，没有修改实现或启动批量运行。

# 1. 调研基线与判断口径

调研日期：2026-11-12。根仓 HEAD 为 `b2ffd540d41d904c82e5debd21424cfd8b1affdd`；根目录模型为 `cbb4766f95370c405bf9070e459045ce5aaa281e`，Isla 为 `a38c5e0232d721da46bc80b230e9eeff274c57ee`，均与当前父仓 gitlink 一致，两个子仓 `git status --short` 为空。根仓已有未提交内容，全部保留。

**必须分清两个版本**：下文源码行号指根目录 checkout；第77轮实际二进制是 `isarch-integration-round9`，IR 是原 round2 IR，运行配置含 vstart 域修正。根目录 Isla 不是这个集成二进制的完整源码版本。例如，根目录 `isla_count_ones` 仍按128位累加，而运行版本已有计数降宽修复。不能把根目录发现的旧实现当作第77轮仍有的缺陷。

运行证据只读采自：

- [第77轮汇总](../../.worktree/integration-run-20261110/round77-monitor-summary.json)：284/347 已确认，剩余47 timeout＋15 interrupted＋1 error。
- [累计逐项结果](../../.worktree/integration-run-20261110/results.jsonl)：读取时797条记录，按 clause 取最后一条。
- [第77轮收尾](round77-monitor-results.md)、[部署记录](round77-deployment.md)、[历史摘要](status-history.md)。

47条 timeout 中45条仍是 `isarch-vstart-domain` 的旧记录，只有 VAESDF、MVVTYPE 是 round9 本轮超时。取消不能记成算法超时；合并拒绝次数也不能独立证明超时根因。下文“相关 clause”依据当前模型调用关系；“瓶颈已证实”只用于有实际定位证据的情况。

本次遵从用户限定：只新增本报告，不同步修改 findings、STATUS 或 TODOs；没有改动 `.worktree/` 中的运行目录、集成树、二进制或配置。小实验通过 Python 标准库向独立已安装的 Z3 发送内存中的 SMT-LIB 文本，顺序运行，单进程／单求解线程。

# 2. 模型清单

以下路径都从仓库根目录算起。“标准库”特指本机 Sail 0.20.1 所用的 `share/sail/lib`，不把其他版本可能提供的功能算进来。该库没有找到 `count_ones`、clmul、GF乘法或 sbox 的现成 extern；模型自己的 `count_ones` 不能算 Sail 标准库内建。标准库确有 `count_leading_zeros`／`count_trailing_zeros`（`vector.sail:113/118`），以及 `reverse_endianness` 纯 Sail 实现（`reverse_endianness.sail:58`，限8/16/32/64/128位）。后者不是直接绑定 Isla 的字节反转原语。

记号：位0表示最低位；`a(X)=Σ a_i X^i`，系数在 GF(2)；`P=a(X)b(X)`。`N` 是元素数，`W` 是单元素位宽；本轮 VLEN=128，支持的元素宽度仍由具体 clause 的 SEW 条件决定，不能把所有元素都当128位。

## 2.1 多项式乘法、AES 与 SM4

| 函数／运算 | Sail 源文件:行号 | 当前实现、数学定义与位宽 | 可复用入口／判断 |
| --- | --- | --- | --- |
| `carryless_mul`、`carryless_mul_default` | `sail-riscv/model/core/arithmetic.sail:28/39/49` | W轮；若 `a[i]=1`，累积 `b<<i` 的异或。结果是 GF(2) 多项式积 P，输出2W位。 | SYMBOLIC 已声明 `isla_carryless_mul`（:12），经 `__isla_use_extra_ops` 选择。应删掉 SYMBOLIC 内的 default 和选择分支。普通构建原循环可保留。无标准库替代。 |
| `carryless_mulr`、`carryless_mulr_default` | 同文件 `:56/67/77` | W轮条件异或 `b>>(W-i-1)`；等于 `P[2W-2:W-1]`，输出W位。 | 已有 `isla_carryless_mulr`（:13）。也可从完整积取片；无需另造 RISC-V 专用算子。 |
| CLMUL／CLMULH／CLMULR | `extensions/B/zbc_insts.sail:23/41/59`（均位于 `sail-riscv/model/` 下） | XLEN=32或64；分别取 `P[W-1:0]`、`P[2W-1:W]`、`P[2W-2:W-1]`。CLMUL/H 由 Zbc 或 Zbkc 接纳，CLMULR 只属 Zbc。 | 已复用上述两个函数；H没有另一份乘法算法。 |
| VCLMUL_VV／VX、VCLMULH_VV／VX | `extensions/vector_crypto/zvbc_insts.sail:21/65/108/152` | 每个活动64位元素调用 `carryless_mul`，取低／高64位；外层另有 mask 和寄存器组规则。 | 只替换纯乘法；保留活动元素判定和写回。 |
| `carryless_mul_reversed` | `core/arithmetic.sail:84` | 反转两输入，乘法，取低W位再反转；等于 clmulr。当前只用于16位属性 `cmulr_equivalence`（:108）。 | 可作等价验证参考；不是当前未确认指令的新热点。 |
| `xt2`／`xt3` | `extensions/K/types_kext.sail:20/24` | `xt2(x)=(x<<1) xor (x[7]?0x1b:0)`；即 `X·x mod (X⁸+X⁴+X³+X+1)`。`xt3=x xor xt2(x)`。输入／输出8位。 | 当前不是循环，但有数据条件。可用通用“模单首多项式乘法”或“模多项式乘X”原语；参数低项为 `0x1b`。无标准库现成入口。 |
| `gfmul` | `extensions/K/types_kext.sail:27` | 8位x乘4位y；四项条件异或 `xt2^i(x)`。等于上述 GF(2⁸) 乘法，输出8位。当前模型没有另一个通用8×8循环乘法。 | 接通用GF原语时先把y零扩展8位。AES调用中的y为2/3/9/b/d/e等常数，宜常量折叠为线性异或网络。 |
| `aes_mixcolumn_byte_fwd/inv` | 同文件 `:35/40` | 一个8位输入生成32位部分列：正向低字节起为 `[2s,s,s,3s]`，逆向为 `[es,9s,ds,bs]`，乘法均在AES域内。 | 组合GF原语即可，无需加入 `AES32*` 专用原语。 |
| `aes_mixcolumn_fwd/inv`；`aes_mixcolumns_fwd/inv` | 同文件 `:45/58`；`:307/317` | 每32位列做4×4域矩阵乘法；128位版本拼四列。正向首行为 `[2,3,1,1]`，后续行右移；逆向首行为 `[e,b,d,9]`。没有逐位乘法循环，成本来自多个 `xt2/gfmul`。 | 优先复用GF运算并折叠常系数；不必把整套AES轮搬入Isla。 |
| `sbox_lookup`、`aes_sbox_fwd/inv` | 同文件 `:167/172/175` | `table[255-unsigned(x)]`，8→8位查表。AES正向数学定义为 `A(x⁻¹) xor 0x63`，0的逆约定为0；`A(z)=z xor rol8(z,1) xor ... xor rol8(z,4)`，求逆在AES域内；逆向为此置换的逆。 | **当前靠查表，并非用GF求逆循环实现。** Isla已有通用 `vector_access` 的ITE查表；先查其成本，必要时新增参数化查表运算，不加RISC-V指令名字。 |
| `aes_subword_fwd/inv`、`aes_apply_*_sbox_to_each_byte`、`aes_subbytes_fwd/inv` | 同文件 `:179/188`、`:203/216`、`:287/297` | 分别把同一8位置换作用到32/64/128位的各字节；只是组合，不需要新的数学算子。 | 通用查表／字节映射即可。 |
| `aes_shift_rows_fwd/inv`、`aes_rv64_shiftrows_fwd/inv` | 同文件 `:258/273`、`:233/244` | 固定字节置换；128位或两路64位输入。 | 已是 extract/concat；没有需要消除的数据分支，不单列原语。 |
| Zkne／Zknd标量AES调用 | `extensions/K/zkn_insts.sail:95/115/139/159`；`:332/342/350/358/367/375/384` | RV32四入口处理选中字节的sbox／部分列与旋转；RV64密钥扩展、逆MixColumns及四个轮入口组合32/64位helper。 | Zkne用正sbox，Zknd用逆sbox；共享密钥扩展仍需回归。都不需要指令专用Isla原语。 |
| Zvkned向量AES调用 | `extensions/vector_crypto/zvkned_insts.sail:24/82/141/199`；`:252/307/363` | VAESDF/DM/EF/EM、KF1/KF2、Z分别在128位元素组上组合上述运算；外层按vl/vstart遍历组。 | 只把数值helper接成原语；组合法性、VV/VS密钥选择与写回仍在模型。 |
| GHASH 的域乘法 | `extensions/vector_crypto/zvkg_insts.sail:48/98`，所在 execute 从 `:18/73` 开始 | 128轮；按S/Y的每一位决定是否异或H，再按H最高位决定是否异或 `0x87`。是 `a·b mod (X¹²⁸+X⁷+X²+X+1)`，128×128→128位。 | 当前仍直接写在 VGHSH／VGMUL 的执行体里，没有GF extern。优先抽成通用纯运算。 |
| VGHSH_VV／VGMUL_VV 的组合 | 同文件 `:41–56/94–106` | 令B为“每字节反转位序”的brev8，则 VGHSH 写入 `B(GF(B(Y xor X),B(H)))`；VGMUL 写入 `B(GF(B(Y),B(H)))`。输入为每组4×32位。 | B不是整128位反转，也不是字节换序。GF原语不包含寄存器、vl、vstart或写回。 |
| `sm4_sbox`、`zvk_sm4_subword` | `extensions/K/types_kext.sail:196`；`extensions/vector_crypto/zvk_utils.sail:99` | 8→8位固定置换T，32位版本逐字节应用T；T严格由256项表定义，可另用SM4的仿射／域逆电路表达并做256项穷举核验。 | 当前同样查表，没有SM4 sbox循环。模型保留表；Isla复用通用查表，避免硬编码SM4轮。 |
| `zvk_sm4_sbox`、`zvksed_box_lookup` | `extensions/vector_crypto/zvk_utils.sail:97/93` | **名称易误解：这是5→32位的CK轮常数查表，不是8位SM4非线性sbox。** CK[j] 从高到低的第k个字节为 `7(4j+k) mod 256`，k=0..3。 | VSM4K从uimm低3位取得轮次，调用4次CK表；可用同一个通用查表。 |
| `zvk_round_key`／`zvk_sm4_round`；VSM4K／SM4R | `extensions/vector_crypto/zvk_utils.sail:76/78`；`zvksed_insts.sail:18/82` | `X xor S xor rol32(S,13) xor rol32(S,23)`；或旋转量2/10/18/24。指令体显式组合4轮，128位组；每轮4次8位sbox。 | 线性层已是干净位运算；优化对象是查表及外围组循环，不是把 `VSM4K_VI`／`ZVKSM4RTYPE` 注册为原语。 |

上述表中从 `extensions/` 或 `core/` 开始的简写，均补前缀 `sail-riscv/model/`。表中行范围用于指出算法主体，不表示所有代码都要替换。

## 2.2 计数、位排列、前缀和与压缩

| 函数／运算 | Sail 源文件:行号（相对 `sail-riscv/model/`） | 数学定义／当前实现 | 位宽与已有入口 |
| --- | --- | --- | --- |
| `count_ones`、`count_ones_default` | `core/arithmetic.sail:123/136/149` | `popcount(x)=Σ_i x_i`；逐位条件加1，附计数范围断言。SYMBOLIC经开关调用extern或default。 | 任意非负W，返回0..W的Sail整数；已有 `isla_count_ones`，不是标准库builtin。结果用 `ceil(log2(W+1))` 位精确累加，再零扩展到Isla整数表示；W=0单独返回0。 |
| CPOP／CPOPW | `extensions/B/zbb_insts.sail:257/273` | 分别对整个输入和低32位调用 `count_ones`，再转XLEN位输出。 | 32/64→XLEN；无需CPOPW专用核心语义，模型先切片即可。历史问题与修复见第3节。 |
| VCPOP_M | `extensions/V/vext_mask_insts.sail:93/111` | 遍历vlen位并累加 `(mask & vs2_val)[i]`。等价于一次 `count_ones(mask & vs2_val)`。 | 本轮输入128位，输出XLEN位。应直接复用计数extern；保留vstart=0检查和mask构造。 |
| VCPOP_V | `extensions/vector_crypto/zvbb_insts.sail:322/344` | 活动元素内逐位加1。**当前源码从 `initial_result[i]` 开始累加**，表达式是 `initial_result[i]+popcount(vs2[i]) mod 2^SEW`；`vext_utils_insts.sail:387`的SYMBOLIC extra-ops入口把initial_result设为vd_val。不能在“等价替换”里偷偷改成从0计数。 | 元素W=8/16/32/64。可先只替换内部计数；是否应改变初值属于模型正确性议题，应另定。本轮此clause已确认finished，不等于ISA正确性证明。 |
| `reverse_bits` | `prelude/prelude.sail:208` | W次固定赋值，`out[i]=in[W-1-i]`。无数据条件。 | W>0；目前是模型函数，不是标准库extern。新增通用bit-reverse，直接extract/concat。 |
| `brev8`／`rev8` | `core/arithmetic.sail:18/112` | 每字节反转：`out[8j+k]=in[8j+7-k]`；字节反序：`out[8j+:8]=in[W-8-8j+:8]`。都是固定置换循环。 | W为8的倍数；Isla已有 `isla_brev8`／`isla_rev8`，但这两个模型helper当前没有绑定它们。标准库只有上述有限宽度的纯Sail endian helper。 |
| VBREV_V／VBREV8_V／VREV8_V；`vrev8` | `extensions/vector_crypto/zvbb_insts.sail:107/152/194`；`extensions/V/vext_utils_insts.sail:679/687` | VBREV每个元素再做W次固定赋值；VBREV8用brev8；VREV8用vrev8，其default逐元素rev8。 | 元素8/16/32/64；已有 `isla_vector_rev8`。VBREV可复用通用bit-reverse，外层活动lane逻辑保留。 |
| ZIP／UNZIP | `extensions/K/zbkb_insts.sail:73/96` | ZIP：`out[2i]=in[i]`、`out[2i+1]=in[i+16]`；UNZIP为逆置换。固定16轮，无数据分支。 | 本模型仅RV32接纳。无标准库extern；可用通用位排列或interleave/deinterleave。RV64本轮两项均not-applicable，不是超时。 |
| XPERM8／XPERM4 | `extensions/K/zbkx_insts.sail:22/47` | 把输入分成k位块，`out_i = a[b_i]`（`b_i<W/k`），否则0；每块一次带边界判断的动态抽取。 | W=32/64，k=4/8；Isla已有 `isla_xperm4/8`，模型尚无extern绑定。语义可推广为参数k的查表／块排列，不需要ISA名称。 |
| ORCB | `extensions/B/zbb_insts.sail:235` | 每字节非零则输出ff，否则00；可定义为按8位块做非零归约后复制。 | W=32/64；已有eq/ITE/concat足够。不是当前未确认项，低优先级。 |
| VIOTA_M | `extensions/V/vext_mask_insts.sail:312/336` | 设 `q=mask & vs2`，`p_i=Σ_{j<i}q_j`。活动位置写 `p_i mod 2^SEW`，其他位置保留initial_result。当前循环维护符号整数sum，条件递增。 | 输入N位＋输出N个W位元素。没有现成prefix-sum extern；可接通用exclusive scan，或增量构造窄BV前缀，再由模型选择写回。 |
| MVVCOMPRESS | `extensions/V/vext_arith_insts.sail:2053/2080/2095` | 令 `q_i=(i<=vl-1) & vs1[i]`，`p_i=Σ_{j<i}q_j`，m为q的popcount。若q_i为1，把vs2[i]写到p_i；所有j>=m保留vd[j]。当前符号计数驱动动态vector_update，尾部从符号起点循环。 | N元素×W位，N随LMUL/SEW变化。适合抽纯 `stable_pack(q,src,old)`，不适合把带寄存器／vtype检查的execute注册成原语。无标准库现成extern。 |
| VFIRST_M | `extensions/V/vext_mask_insts.sail:132/150` | `q=mask & vs2`，结果为最低置位下标；q=0时-1。当前维护index=-1并逐位判断。 | N=vlen；可由标准库 `count_trailing_zeros(q)` 加零输入选择构成，注意ctz(0)=N与指令结果-1的差异。已确认，非当前急项。 |
| VMSBF_M／VMSIF_M／VMSOF_M | 同文件 `:173/218/263` | 对有效q找首个1的位置k：分别生成位置i满足i<k、i<=k、i=k的位图；无置位时分别全1、全1、全0，最终仍按写掩码选择。当前用“是否已遇到首个1”的循环状态。 | 输入N位。可用ctz／低位提取／通用prefix-or，无须新增三条ISA原语。当前均已确认。 |
| MMTYPE／VID_V | 同文件 `:33/360` | 前者按位逻辑结果与旧值做mask选择；后者活动元素写i。 | 可用现有逻辑／ITE／常量元素构造；不值得分别新增原语。 |

模型中的其余循环主要是向量逐元素执行、访存／segment处理、SHA/SM3消息扩展、规约和状态更新。它们不都是“用低层步骤模拟一个算术运算”。尤其浮点规约有舍入次序和flags，不能用任意结合顺序的sum替代；访存循环还可逐元素产生异常和可观察事件。

# 3. 与当前未确认 clause 的对应

这次候选直接对应 **7项timeout＋5项interrupted＝12项**。同一条可能用到多个helper，不能重复加总。没有证据表明RFWVVTYPE会调用这些密码／位排列helper。

| 当前clause | 最近状态／耗时 | 调用或可抽出的纯计算 | 证据边界 |
| --- | --- | --- | --- |
| VGHSH_VV | timeout，1145.195秒 | GF128乘法＋brev8 | round75旧版；最后合并3861成功、16次has_back_edge。尚未做GF原语对照。 |
| VGMUL_VV | timeout，1146.431秒 | 同上 | round75旧版；2162成功、10次has_back_edge。 |
| VAESDF | timeout，1699.927秒 | AES逆sbox＋固定ShiftRows | round77；有step_budget18、retry_operand3。**本条没有MixColumns**，只改xtime不会直接改善它。 |
| VAESDM | interrupted，88.530秒 | 逆sbox＋逆MixColumns | round77因别项错误取消；不能记为自身超时。 |
| VAESEF | interrupted，622.495秒 | 正sbox＋固定ShiftRows | 同上；没有MixColumns。 |
| VAESEM | interrupted，未启动 | 正sbox＋正MixColumns | round77排队取消，没有自身运行数据。 |
| VSM4K_VI | timeout，1145.262秒 | CK表＋每组16次SM4字节sbox＋线性变换 | round75旧版；19成功、12次has_back_edge。不能仅凭此认定查表是主要慢点。 |
| ZVKSM4RTYPE | timeout，1145.966秒 | 每组16次SM4字节sbox＋线性变换 | round75旧版；45成功、15次has_back_edge。 |
| VCPOP_M | interrupted，未启动 | 对mask & vs2做一次popcount | 当前源码有逐位循环，未取得本轮整条耗时。 |
| VBREV_V | interrupted，312.785秒 | 每个活动元素bit-reverse | round77取消，无独立错误；内部置换循环自身不按数据分叉。 |
| VIOTA_M | timeout，1146.455秒 | exclusive prefix sum | round75旧版；incompatible_state17867、has_back_edge2、retry_operand2；不是round9复验。 |
| MVVCOMPRESS | timeout，1146.470秒 | 稳定压缩＋前缀计数＋尾部选择 | round75旧版；incompatible_state15183、has_back_edge2。已有计数合并修复和General候选调查，不能把旧拒绝数照搬到新版本。 |

其余51项未确认clause：

- RFWVVTYPE：唯一error，实际91.520秒后在 `extensions/FD/fdext_regs.sail:523–527` 的flags相关 `CheckSatAssuming` 报内部60秒超时。它需要浮点查询诊断，不在本报告原语替换的直接解决范围。
- 47项timeout、15项interrupted中扣除上表后，还有40项timeout＋10项interrupted，共50项。以浮点、普通向量算术、比较及访存为主。不能因它们也有循环，就把它们记成GF／popcount的收益。

已确认项也需要保持，而不是当成新增收益：

- CLMUL/H/R在round10历史复验均finished/1；VCLMUL_VV／VX／H_VV／H_VX分别已finished/9，最近耗时108.858／50.599／32.776／49.877秒。
- CPOP／CPOPW曾在600秒外限未完成；早期定位见 [quick failures结果](../isarch_quick_failures_20261110/after-fix-20261110.md)。后续真实栈确认慢在 `check_integer_conversion → i128_to_i64`，不是Sail default循环。
- 计数原语改为最小精确位宽累加后，round27 CPOP在preston 2.458秒、CPOPW在4090 7.542秒，均finished/1。不同机器不能据这两个数比较两条指令快慢。当前状态以 [后续历史摘要](status-history.md) 为准，早期未通过记录仍保留其适用版本。
- VCPOP_V在round77已finished/34、520.583秒。VREV8_V和VBREV8_V已finished/34；XPERM4/8、BREV8、REV8亦已确认。
- VAESKF1_VI／KF2_VI已finished/20，VAESZ_VS已finished/40；若改共享sbox，这些都是受影响回归项。

# 4. Isla 如何接模型 extern

## 4.1 已有调用链

```text
Sail val helper = pure "通用原语名" : 类型
  → isla-sail生成带extern字符串的IR val
  → init_arch调用insert_primops
  → 按字符串在Unary/Binary/Variadic表中找函数指针
  → 执行原语：具体输入直接计算；符号输入构造SMT表达式
  → Solver记录定义，翻译为Z3 AST并化简
```

关键位置：

| 位置 | 当前行为／新增工作 |
| --- | --- |
| `isla/isla-sail/sail_plugin_isla.ml:228` | `initial_ctx ~for_target:"c"`；使用通用绑定或c绑定。不能假定声明一个 `isla:` 后端标签就能生效。 |
| 同文件 `:294–307/340` | `remove_extern_impls` 删除带extern函数的IR函数体。可以有同名Sail实现供其他后端使用；不过本方案用预处理直接排除SYMBOLIC循环，更清楚。 |
| `isla/isla-lib/src/init.rs:226`；`ir.rs:1351/1435` | 加载时把extern调用改写成PrimopUnary／Binary／Variadic等。参数数目在此检查。**普通Sail函数叫carryless_mul，不会仅因同名就自动换成原语**；需要IR的extern声明。 |
| `isla/isla-lib/src/primop.rs:197` | `binary_primop_copy!`：两侧具体则调用Rust计算；有符号值则构造Exp。先规范MixedBits。 |
| 同文件 `:1068/1078/839/865` | 加减用 `add_bits/sub_bits → Bvadd/Bvsub`；乘法走已注册的 `mult_int → Bvmul`。`udiv_int → Bvudiv`在这版是内部helper，未登记extern表；已注册的 `tdiv_int`用Bvsdiv，`ediv_int`另组合修正负数商。不能把内部helper说成对外注册的udiv，也没有实际名叫mul_bits的入口。模型乘法常经整数乘法再截位。 |
| 同文件 `:4901/4955/5083` | clmul已构造无执行分叉的SMT项；count_ones也已有直接实现。新增GF等可以沿用这些抽象，不重写执行器。 |
| 同文件 `:5330/5390/5484` | unary／binary／variadic注册表；已有 `isla_carryless_mul`、`isla_carryless_mulr`、`isla_count_ones`、brev8/rev8/xperm等。以函数声明和表内容为准。 |
| `isla/isla-lib/src/primop/effects.rs:37` | 通用副作用分类；把新的纯原语明确登记为 `Effect::Pure`。仅写Sail的pure不够；不登记会妨碍推演合并。对应effects_tests同步验证。 |
| `isla/isla-lib/src/smt/smtlib.rs:175–185`；`smt.rs:2347–2355` | Exp已有XOR/AND/ITE/Extract/Concat/扩展/移位/加减乘除，翻译为Z3对应项。用这些组合新原语，**无需新增Exp枚举或Z3接口**。 |
| `isla/isla-lib/src/smt.rs:2527/2648/2658` | `define_const/define_bitvector`记录定义；DefineConst翻译为化简后的AST映射，不是每一步新增自由变量再assert等式。bitvector入口还保留Sail位向量分类。 |

常量折叠有两层。原语先对具体输入做Rust计算，例如clmul已有具体值和零／单置位混合值处理；随后Z3 AST构造时再化简表达式。`smtlib.rs:481–499` 的表达式求值也处理部分具体操作；并非所有宽度和操作都只靠该层折叠。

位宽大于 `B::MAX_WIDTH` 时，具体结果未必装得进 `Val::Bits`；现有clmul会用精确的符号常量表达，不应为了“折叠”截断结果。新增操作须覆盖全具体、单侧具体、双侧符号、MixedBits、宽结果和零宽合法情况。GF输入宽度、模多项式参数必须符合约定，不能让无效类型静默通过。

## 4.2 推荐接口

模型负责声明“这个helper是什么数学运算”；Isla负责实现它。建议复用已有通用语义名字，`isla_`只是后端命名空间，不等于RISC-V专属：

| 通用语义 | 建议接口 | 模型负责的组合 |
| --- | --- | --- |
| 多项式乘法 | 复用 `isla_carryless_mul : bits(W)² → bits(2W)` | CLMUL/H/R的切片；原有mulr绑定可保兼容。 |
| 置位计数 | 复用 `isla_count_ones : bits(W) → range(0,W)` | 低32位切片、mask相与、结果转位向量。保留运行版本的降宽修复。 |
| 位／字节排列 | 复用brev8/rev8；新增通用 `isla_reverse_bits` | VBREV的SEW和活动元素判定。ZIP可后续用参数化interleave；不要先做任意排列DSL。 |
| 模单首多项式乘法 | 新增 `gf2_poly_mul_mod(a,b,r)`，三个同宽位向量，输出同宽 | 约定模数为 `X^W+r(X)`；r必须在模型调用中为常量。AES用W=8/r=1b，GHASH用W=128/r=87。这是通用商环运算，不要求所有r都不可约；命名不要把任意r都声称为有限域。 |
| 固定表查询 | 先复用 `vector_access`；若证据显示需要，再做通用 `lookup_bits(index, packed_table, elem_width)` | 表内容、字节序和CK属于模型；Isla不含 `aes_riscv`／`VSM4K`名字。规定index域、块顺序及越界行为，不能替换时顺便改变。 |
| 前缀计数 | 后续 `prefix_popcount(mask)` 或带输出元素位宽的exclusive scan | VIOTA对活动位置选择写回；结果截为SEW位。 |
| 稳定压缩 | 后续纯 `stable_pack(mask,src,old)` | 先由模型生成有效mask，再保留非法检查、寄存器读取／写回、vstart和tail规则。 |

GF可用variadic注册，因为有三个参数。常量r不需要一个RISC-V专用配置项；当前阶段可只实现调用需要的固定宽度或有明确上限的通用宽度，并把支持域写进接口，避免无上限展开。

**不推荐新增配置“某Sail函数=某原语”。** 当前 `const_primops`（`config.rs:1661`）是常量／Reset覆盖，不是带参函数重定向。新建映射机制还要解决类型、纯度、优先级、旧函数体处理及配置遗漏；它把语义契约移出模型，也违背SYMBOLIC中不保留备用算法的目标。若将来必须兼容无法修改的第三方模型，才单独设计显式、可校验的通用函数替换机制，本任务不需要它。

## 4.3 unknown_extern 必须如何处理

`ir.rs:1388` 找不到原语时只打印 `No primop ...`，保留Call；不是加载时一律失败。调用真走到它，普通执行在 `executor.rs:1596–1604` 返回NoFunction，推演模式返回 `UnknownExtern` 拒绝。当前 scheduler 在 MERGE 或 ARM 快照中发现 `unknown_extern` 仍认定为故障并全停，见 `scheduler/native/worker.py:65`、`scheduler/tests/test_stop_policy.py:24`。

因此部署顺序必须是：先构建含注册和pure分类的新Isla，验证小IR能够真正调用新extern，再用它加载新模型IR，最后安排批量。不能把abstract／UF当作unknown_extern的备用实现，也不能把这项错误改成普通合并拒绝后继续跑。未使用的历史extern可能仍只产生警告，不能据此要求一次性实现整个模型所有声明。

# 5. SMT 编码与小实验

“Isla原语”与“SMT原生算子”是两件事。加减乘除有SMT-LIB位向量运算符；clmul没有。把clmul做成Isla原语后，仍需用若干SMT项表达它，但不再让执行器解释Sail循环和数据分支。

## 5.1 可选编码

| 运算 | 推荐精确编码 | 规模／求解特点 | 不推荐的替代 |
| --- | --- | --- | --- |
| clmul | `xor_i (sext(a[i],2W) & (zext(b,2W)<<i))`；也可用ITE在移位值与0之间选择 | W个条件项；位向量项O(W)，位级AND/XOR约O(W²)。Rust循环只构造表达式，不创建符号路径。现有实现已是此类。 | 用普通bvmul不等价，因为它带进位。Z3常规BV API／SMT-LIB没有可直接调用的clmul；宿主CPU的PCLMUL指令只可加速具体值计算。 |
| GF乘法 | W步同时更新 `z ^= mask(a[i]) & h`；`h=(h<<1) xor (mask(old_h[W-1]) & r)`；或完整clmul后按单首多项式约减 | W个位向量阶段，通常O(W²)位级规模。稀疏常数r帮助化简；128位双符号乘法仍可能难。后者可复用clmul，但要避免制造不必要的256位中间项。 | 无约束UF会接纳错误结果。GF128乘法不是普通整数模乘，也不是bvmul后bvurem。 |
| xtime／常系数GF8乘法／MixColumns | 固定线性XOR网络；xtime可用最高位的符号扩展mask；MixColumns在模型中组合 | GF8常系数乘法是GF(2)线性映射，可按输入基向量预计算列，输出位为若干输入位的XOR。无数据分叉。 | 不要用求逆算法重写已有sbox表来“统一GF”，可能反而更慢。 |
| popcount | 提取各位、零扩展到k=`ceil(log2(W+1))`后树形相加，最后扩展为Sail整数 | W-1次窄加法；串行前缀也精确，树形深度O(log W)。降宽已在运行版解决CPOP转换证明；树形是否更快需另测。 | 不依赖新增标准bvpopcount；不能按ceil(log2 W)取宽，W为2的幂时会丢掉“全1”的计数W。 |
| bit-reverse／brev8／rev8／zip | Extract＋Concat固定置换 | O(W)位提取或O(W/8)字节提取；位级主要是重新连线。没有数据条件分叉，也不需要算术约束。 | 不建UF；不把固定置换扩成显式路径。 |
| xperm／sbox／CK | 固定有限表的ITE选择；可比较平衡二叉选择、分高低半字节两级选择、常量拼接后动态移位 | 256项8位表的直接选择约255个ITE；表内容具体，可化简。现有 `vector_access` 已做ITE，不过先做整数索引和边界查询。 | 不能假定原查表会fork256路；当前 `primop.rs:2368` 对向量符号索引已构建ITE。巨型packed-table移位也不保证优于ITE。 |
| viota | `p_0=0; p_{i+1}=p_i+zext(q_i)`，一次构造共享前缀；或树形scan | O(N)次窄加法；依赖深度串行O(N)，并行scan可改善深度但未必减少项数。 | 每个位置重新算一次完整popcount会退化为O(N²)重复工作；不要把sum保留为128位无界式计数链。 |
| compress | 前缀p＋输出选择：`out[j]=ite(∃i:q_i & p_i=j,src[i],old[j])`，利用互斥条件顺序组合ITE | 直接方案O(N²)个元素选择，位级约O(N²W)，比clmul更易吃内存。可研究稳定压缩网络，但证明更复杂。 | 不能通过少选mask情况／固定符号计数换速度。不可照搬曾达208.2GiB的General候选结果当作通过。 |

UF（未解释函数）只有名字和类型，没有运算语义。若仅加交换律、零元、分配律等少量公理，仍不能保证得到唯一正确的clmul/GF结果；错误模型会混入生成结果。给全部输入输出或逐位定义加足够公理，实质上又回到完整展开；量词还会引入实例化成本。可在独立证明中作中间抽象，正式生成和judge应使用无量词精确位向量编码。Z3内部仍会有SAT搜索分支；本报告所谓“没有分叉”只指没有Isla执行路径分叉。

## 5.2 本机实测：clmul

环境：独立已安装的官方 Z3 `5.3.4`，构建 `1fd1d3613c1f34c4dff36cba3209b2234f6c6d2b`；这不是第77轮atomic库性能对照。调用本机安装的z3 shell，通过stdin输入SMT-LIB；`:smt.threads=1`、每查询timeout=5000毫秒，进程外限12秒，顺序执行，无Isla批量、无重新编译或IR生成。

**可达分支组合**：对W位a和b均不加约束，把a的每一种位型作为原循环的一条完整判断序列，逐一push／assert／check／pop。每一种都SAT：

| W | SAT分支组合／检查次数 | 整个shell实测墙钟 |
| ---: | ---: | ---: |
| 4 | 16/16 | 0.034791秒 |
| 8 | 256/256 | 0.060078秒 |
| 12 | 4096/4096 | 0.599353秒 |

这里精确验证的是未合并的逐位条件循环有 `2^W` 种可达判断序列；不是第77轮实际fork计数。普通执行若保留所有这些路径，完整二叉树共 `2^W-1` 个分叉点；循环合并可能及时把它们合回，已有clmul extern更是直接避开它们。因此不能据此声称当前64位CLMUL仍会实际创建 `2^64` 条路径。

静态核对 `primop.rs:4901–4952`：现有双符号clmul生成初始扩展与零结果2个定义，每位5个定义（取位、mask、移位、AND、XOR），共 `5W+2` 个定义。32/64/128位对应162/322/642个；编译为DAG后位向量节点线性增长。用直接Extract和SignExtend可少几项，但这只是局部精简，没有本次整条提速证据。GF128原循环每轮另有约减判断，共256次数据条件测试；原语可全部变成表达式，外围元素组循环仍在。

**等价检查**：比较两种独立构造的结果：原循环更新 `ite(bit,r xor shifted,r)`，新项更新 `r xor (shifted & mask(bit))`。末尾断言二者不等。

| W | 完整展开公式的文本字节数 | Z3结果／shell墙钟 |
| ---: | ---: | --- |
| 8 | 2187 | UNSAT，0.319507秒 |
| 32 | 8268 | UNKNOWN，5.035708秒 |
| 64 | 16785 | UNKNOWN，5.036588秒 |
| 128 | 33740 | UNKNOWN，5.035643秒 |

文本大小含两种表达式和比较声明，不是当前Isla真实dump大小。三个UNKNOWN只表示5秒内未完成，不是反例，也不是大位宽等价已经由Z3整体证明。两种XOR电路整体比较会给求解器增加工作，不能直接拿这个证明任务的时间预测样本生成耗时。

随后只证明任意r、t和布尔c的单步恒等式：

```smt2
; 示例：64位输入clmul的128位累加器
(set-option :smt.threads 1)
(set-option :timeout 5000)
(set-logic QF_BV)
(declare-const c Bool)
(declare-const r (_ BitVec 128))
(declare-const t (_ BitVec 128))
(assert (not (= (ite c (bvxor r t) r)
               (bvxor r (bvand t (ite c (bvnot (_ bv0 128))
                                              (_ bv0 128)))))))
(check-sat)
```

W=8/32/64/128，累加器位宽2W的结果全部UNSAT，墙钟依次0.036285／0.035857／0.053810／0.061088秒。结合相同初值和每轮相同移位项，用循环不变量逐步推出完整结果相等；后续实施应保留此证明链，而不是无限增加整体miter预算。

另用具体整数独立计算GF(2)系数卷积，与原条件移位循环比较：W=4的256对输入、W=8的65536对输入全部相等，分别0.001694／1.078271秒。它核对了小位宽数学定义，未验证Rust实现、Sail编译器或全部指令写回。

可复现构造：完整证明中定义 `r0=p0=0`、`ext=zext(b,2W)`；对i=0..W-1分别定义 `r(i+1)=ite(a[i]=1,r(i) xor(ext<<i),r(i))` 与 `p(i+1)=p(i) xor((ext<<i)&ite(a[i]=1,all_ones,0))`，最后assert不同并check-sat。分支组合实验则仅声明a/b，对k=0..2^W-1检查 `a=k` 的可满足性。以上构造和SMT示例足以重建实验，不依赖临时运行文件。

# 6. 模型侧改法与 IR 重新生成

## 6.1 推荐的模型形态

示意代码，不是本次已实施补丁：

```sail
$ifdef SYMBOLIC
val carryless_mul = pure "isla_carryless_mul" :
  forall 'n, 'n > 0. (bits('n), bits('n)) -> bits(2 * 'n)
$else
val carryless_mul :
  forall 'n, 'n > 0. (bits('n), bits('n)) -> bits(2 * 'n)
function carryless_mul(a, b) = {
  /* 保留普通构建现有实现 */
  ...
}
$endif
```

同样处理count_ones、mulr、反转以及抽出的GF运算。**SYMBOLIC中没有default循环，也没有运行时开关回退；普通模型构建继续使用原算法。** 不能只把 `__isla_use_extra_ops` 默认值改true后保留两套路径。该寄存器仍被其他功能使用，不能因本次删除几个选择点而全局删除它。

新增GF声明可采用下面的类型；普通构建分支定义同名Sail函数。AES调用把4位系数扩成8位，GHASH调用把0x87按目标类型扩成128位。

```sail
$ifdef SYMBOLIC
val gf2_poly_mul_mod = pure "gf2_poly_mul_mod" :
  forall 'n, 'n > 0. (bits('n), bits('n), bits('n)) -> bits('n)
$endif
```

GHASH先从execute抽出两个128位输入的纯GF乘法，原字节位反转和架构规则留在模型。非SYMBOLIC helper保留原128轮算法，SYMBOLIC helper仅声明extern。AES `xt2/gfmul`亦可绑定通用GF，或者在模型组合GF原语；sbox则保留模型中的常量表并走通用查询，不把表复制到Isla。

接线要点：

1. 在新独立候选树固定模型与Isla修改；不从根目录旧Isla覆盖现有round9修复。短期基线选当前集成版本，另按项目要求记录相对共同基准 `0008fae...` 的增量。
2. Sail extern用通用绑定字符串；当前插件读取c目标，不写未经支持的 `isla:` 标签。
3. 普通和SYMBOLIC分别严格类型检查。生成IR后验证目标Call绑定到原语，SYMBOLIC的对应default函数体不存在。
4. 目标函数周围的非法判断、mask、饱和、flags和写回保持模型语义；不以原语为由删除架构行为分界。

这里“普通构建不变”是语义和后端路径不变，不代表不需要模型提交。修改 `sail-riscv/` 仍须形成模型自己的commit；之后先使子模块提交可从正式remote取得，再由父仓显式更新gitlink，见 [GIT.md](../../GIT.md)。不运行 `submodule update --remote`，不reset／clean已有树。本次不提交、不更新gitlink。

## 6.2 生成流程与时间

现成入口是 [regenerate_ir.py](../../isla/scripts/regenerate_ir.py)。它要求模型仓干净、输出目录全新；记录源commit、配置、Sail／插件版本、命令、耗时与IR来源。后续实际实施应在新候选树形成模型提交后执行，不能绕过这个前提在原运行树里覆盖IR。

下面只给模板；`CANDIDATE_*` 指后续新建的独立候选，不是本次运行或改写既有 `.worktree/` 的指令：

```sh
python3 "$CANDIDATE_ISLA/scripts/regenerate_ir.py" \
  --model "$CANDIDATE_MODEL" \
  --plugin "$SAIL_ISLA_PLUGIN" \
  --sail "$SAIL_COMPILER" \
  --config "$CANDIDATE_ISLA/ir/provenance/rv64d.json" \
  --output "$NEW_IR_OUTPUT" --name rv64d
```

脚本实际加 `-D SYMBOLIC --strict-var --strict-bitvector --strict-exponentials --require-version 0.20.1 --all-modules`，保留11个必要函数，包括压缩译码四入口、get_F/set_F/set_V及四个浮点转16位整数helper。普通构建严格类型检查使用同一配置、去掉SYMBOLIC定义与插件输出参数，运行 `sail --just-check ... riscv.sail_project`，在候选模型的model目录执行；不要遗漏配置依赖。

生成后先核对原语声明、结果宽度、函数体消失和clause入口，再核对受修改影响的workaround区域。根据 [IR工作流](../../specs/ir-workflow.md)，配置唯一编辑位置是 `sail-riscv/configs/isla/workarounds/`；只修真正随源码移动／消失的region及锚点。IR来源哈希保留记录，哈希变化本身不要求全量改配置，也不代表旧样本失效。

已记录的同版本工具耗时：`isla/ir/provenance/generation-isarch-rv64d.json` 为458.563秒；当前模型cbb4766f对应的 `generation-isarch-std-gaps-rv64d.json` 为460.226秒，均退出0。因此单个V128 IR生成可先安排 **约8–15分钟**；这是基于旧实测的计划估计，不是本次新测。若扩大到其他配置要逐个重生并各自记录，不能用V128的PASS覆盖它们。本轮没有重新生成IR，也没有运行构建。

# 7. 等价验证与回归验收方案

每个原语先写测试再实现。分三层验证：数学运算、Sail接线、整条clause。任一层通过不能代替另外两层。

| 原语 | 必做等价证明 | 边界／附加检查 |
| --- | --- | --- |
| clmul及低／高／r切片 | 原循环单步ITE与mask表达式的恒等式；相同初值做W步不变量；小W穷举；实际32/64位Rust输出编码再做符号对照 | mulr偏移W-1与mulh偏移W不同；高位2W-1恒0。包含全0、全1、单置位和结果超过具体BV容量。 |
| GF8／xtime／常系数乘法 | GF8乘法可穷举256²；xtime穷举256；同时对约减单步做Z3不等式检查 | 0x1b、8位截断和旧最高位必须正确。MixColumns逐列证明，线性层可核对32个基向量，但只有双方线性已确立时这才足够。 |
| GF128／GHASH | 证明Z与H更新各自的单步等价及循环不变量；再证明GF结果与clmul多项式约减关系。实际128位两侧比较需有UNSAT记录；遇超时可按位／按步拆证明，明确组成完整证明的条件 | 验证r=0x87和brev8边界；分别验证VGHSH的Y xor X与VGMUL的Y，没有额外xor或整体反转。随机测试仅补充，不作全域证明。 |
| popcount | 累加器前缀不变量 `0<=count<=i`；窄加法与128位旧累加编码逐步等价；最终扩展后与旧式不等断言UNSAT | W=0/1/8/16/32/64/128、全1；保留%i→%i64溢出检查。加入模型枚举约束，复现过的CPOP性能边界不能漏。 |
| bit-reverse／brev8／rev8／zip/unzip | 固定置换逐输出位相同，Z3检查W=8/16/32/64/128按支持域分别UNSAT；inverse/involution作补充 | byte内反转、byte反序和整字反转分开；RV32-only的ZIP不强行在RV64造可执行样例。 |
| xperm | 小W穷举，32/64位与原边界判断＋动态切片比较 | 索引越界为0、块编号与拼接顺序；不能只检合法索引。 |
| sbox／CK查表 | 三张8位表逐项256项、CK32项完全枚举；新查表表达式对旧vector_access做符号等价检查 | `255-x`／`31-x`对应Sail向量字面量降序；不把CK当非线性sbox。若用AES域逆电路，必须与表完整对比。 |
| prefix count／VIOTA | 每步 `p_i=Σ_{j<i}q_j`，证明新窄前缀与旧整数循环一致；小N穷举mask；实际N/W比较符号后态 | exclusive不是inclusive；mask关闭的位置不递增；输出按SEW截断、非活动元素保留原值。 |
| stable pack／compress | 用m=popcount(q)、p为前缀证明选中元素稳定映射；小N穷举mask和符号src/old；实际支持N/W逐输出元素分拆证明 | vl=0、全0/全1选择、最后元素选中、m=N、tail保留、非法寄存器重叠；证明和资源预算都需有结果。 |

此外，VCPOP_V必须先由Claude确认采用“保持当前初值＋计数”的等价改写，还是另开模型语义修正。若修正初值导致旧样本不再接纳，应指出具体错误前后态；不能把它归为原语编码等价失败，也不能为了旧样本通过保留已确认的ISA错误。

整条回归使用新IR、新Isla、记录明确的配置／Z3／线程数；本轮后续若仍受≤4线程限制，全部采用 `-T 4` 或更低，Rust构建与测试并发也≤4。旧T16/T32耗时不能与新T4直接当加速比。

实现时需要改动的Isla生产入口限于 `primop.rs` 的语义实现／注册和 `primop/effects.rs` 的pure分类；必要的对应测试放在现有测试位置。不需要改executor、调度停止策略或SMT表达式枚举。完成定向测试后，在独立候选树使用独立构建输出，执行 `cargo fmt --check`、`cargo test -p isla-lib --features smt-thread-interrupt -j 4 -- --test-threads=4`，以及顶层测试与release构建。顶层当前缺IR七项是历史环境失败；须分别核对，不能把新增失败算进历史豁免，也不能伪称全绿。以上是后续验收命令，本次没有运行这些构建／测试。

**888份旧样本与七项回归是同一组的计数，不能混淆为另外七项53份代表样本：**

| round9集成七项 | 原完成用例数／状态 | 旧样本份数 |
| --- | --- | ---: |
| RTYPE | 10／finished | 10 |
| C_LD | 8／finished | 8 |
| CSRReg | 847／finished | 858 |
| JALR | 1／finished | 1 |
| C_FLW | 0／not-applicable | 0 |
| FLI_S | 16／finished | 8 |
| VSETVLI | 3／finished | 3 |
| 合计 | 七项，其中一项不适用 | 888 |

证据：[round9结果](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/results.md)、[机器逐样本汇总](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/regression-results.json)。这是旧版本通过的记录，新原语必须重新用 `--check-samples`／judge接纳这些旧输入并核对后态；不以二进制、IR或文件哈希当作有效性门槛。CSR还有合法非确定结果，关系检查的适用范围见 [CSR旧样本说明](csr-old-samples.md)。

另有第77轮七项53份代表检查：JALR、ADDIW、C_LD、FLI_S、VSETVLI、CSRReg、F_BIN_RM_TYPE_S，其中CSR只取8份、F32全24份。它能补浮点回归，但不能替代前表858份CSR及888总量。两组应分别出具报告。

后续命令模板，在独立新输出目录执行，不覆盖旧样本或旧运行结果：

```sh
"$NEW_ISARCH" -A "$NEW_IR" -C "$VERIFIED_CONFIG" -T 4 \
  --path-merging --timeout 120m --tastic default \
  solve-state --clause="$CLAUSE" \
  --check-samples "$OLD_SAMPLES" \
  --check-samples-report "$NEW_REPORT"
```

验收要求包括：进程退出、finished／not-applicable状态、所有执行／SMT／模型查询超时、unfinished／omitted／pending统计，以及旧样本报告completed且没有未接纳和不一致项。对于被替换的纯计算，内部路径数或最终代表数量可变化；用数学等价和样本成员检查说明覆盖关系，不能只拿JSON行数相等作证明。

新增受影响回归还应覆盖CLMUL/H/R、CPOP/W、四条VCLMUL、VCPOP_V/M、VBREV8/REV8、XPERM、AES密钥扩展和SM4标量调用。先做定向与旧样本检查，再按每步目标对未确认整条clause验证；不因原语改了就盲目重跑全部347条。保留项目规定的 `make solve-MRET` smoke，输出写到新目录。

# 8. 推荐顺序、工作量与不适合原语化的范围

工作量是实施规划估计，按熟悉代码的一人工作日计算，含定向证明和测试，不含排队／长期完整clause耗时；本次未写实现。

| 步骤 | 推荐内容 | 直接涉及的当前未确认项 | 工作量／风险／验收重点 |
| --- | --- | --- | --- |
| 0 | 固定当前集成基线；保留已有计数降宽；SYMBOLIC中的clmul/mulr/count_ones改为直接extern，移除其备用循环 | 0项新增；保护已完成项 | 0.5–1天。接线容易，主要风险是误用根目录旧版覆盖新修复、extern遗漏和其他extra_ops用户。先做小IR、现有乘法／计数证明与IR重生。 |
| 1 | VCPOP_M复用count_ones；VBREV_V及reverse_bits直接原语；brev8/rev8同步绑定 | 2项：VCPOP_M、VBREV_V；还帮助GHASH的brev8 | 0.5–1.5天。数学简单、低风险；取消项没有独立超时结论。先看整条完成和资源，不承诺加速倍数。 |
| 2 | 通用 `gf2_poly_mul_mod`，先128位GHASH；共享8位xtime/GF实现 | 2项：VGHSH_VV、VGMUL_VV；GF8额外影响VAESDM/EM但不另加独立项 | 1.5–3天。收益依据强：确有128轮数据条件；风险是位序、约减、双符号求解规模。先单步证明，再两条整体验证。若只选一项重点投入，优先这步。 |
| 3 | 对sbox／CK现有查表取证；必要时优化通用查询，保持表在模型 | 6项：VAESDF/DM/EF/EM、VSM4K_VI、ZVKSM4RTYPE | 1–3天。涉及项最多，但当前已有ITE查表，新增原语收益不确定。先测整数索引／边界查询与表项成本；不要预先把AES/SM4整轮下沉。 |
| 4 | 纯exclusive prefix count替换VIOTA数值计数 | 1项：VIOTA_M | 1–2天。要处理输出宽度、活动mask和共享前缀；当前旧日志有大量整数合并拒绝，有针对性但还需新版本实证。 |
| 5 | 纯stable_pack，替换compress符号索引＋尾部起点循环 | 1项：MVVCOMPRESS | 2–4天。风险最高，O(N²W)公式和已见内存问题；必须先最大支持N的项规模／RSS小实验，再决定是否实现较复杂压缩网络。 |
| 后续 | xperm、ZIP／UNZIP、ORCB、首置位／prefix mask等统一为已有通用组合 | 当前新增0项 | 按语义整洁目标处理；ZIP在RV64不适用，勿以它校准性能。已确认项不重记收益。 |

建议先批准步骤0–2的具体实现范围；步骤3先做小规模查表取证，步骤4–5各自单独形成明确编码方案。可复用原语的实现总量大致一至两周，压缩网络或大位宽证明若出现新难点会延长；这不是承诺届时63项全部确认。

**以下不适合直接作为新原语：**

- `execute(VAESDF/SM4R/VGHSH/VIOTA/MVVCOMPRESS)`整条执行函数。其非法规则、vl/vstart、mask、寄存器分组和状态写回属于模型；只抽纯值变换。
- 访存／segment循环和异常分支。它们有架构可观察事件，不是无副作用算术。
- 浮点规约整条、NaN类别、舍入与flags更新。求和顺序可能改变结果；RFWVVTYPE当前错误也没有被本方案覆盖。
- 已经是几条干净XOR／旋转／拼接的SM4线性层、SHA的ch/maj/sigma、AES ShiftRows。已有Isla运算足够，不必每个helper都占一个注册入口。
- 以UF替代尚未实现的精确运算，或用函数名／clause名字猜测语义。这会把性能改造变成语义近似。

决策依据是“纯数学语义明确、模型可声明、编码精确且成本可控”。它允许在Isla里用Rust循环构造SMT项；应去掉的是SYMBOLIC模型里由执行器逐位解释的算法和备用路径，而不是禁止构造公式时使用循环。
