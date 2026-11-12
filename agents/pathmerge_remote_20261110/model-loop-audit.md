# Sail-RISC-V 循环审计（2026-11-12）
结论：63 个未确认 clause 均未发现 C 类无界语义循环；主要是 A 类固定扫描、B 类有界符号次数及 D 类逐位运算。
全模型有 235 个 `foreach`、2 个 `repeat`、1 个 `while`；当前 IR 保留 228 处，另查到 7 组递归关系（IR 中 6 组）。
唯一没有程序步数上界的 C 类是顶层 `loop`，不在这些单条 clause 的调用链中；RFWVVTYPE 已知错误是 flags 查询超时。
Isla 当前不推导循环次数上界；它在共享步数预算内尝试合并，失败回滚后继续普通执行，不能把 HasBackEdge 等同于无界循环。

## 1. 范围、版本和结论的强度

本次只读调查，仅写本报告。没有运行模型、重建 IR、启动测试或修改配置；没有修改 `.worktree/`、主模型、Isla、状态表及其他报告。以下是源码与既有运行证据的核对，不记新的动态 PASS。

模型以 [IR 生成记录](../../.worktree/pathmerge-ir-20261110-round2/generation.json)和其 [model-source 副本](../../.worktree/pathmerge-ir-20261110-round2/model-source/)为准。生成时 Sail-RISC-V 为 `cbb4766f95370c405bf9070e459045ce5aaa281e` 加记录中的未提交补丁，Sail 为 `0.20.1 @ 446fb477c508853595ccc937ed60765aa685ae31`，使用 `-D SYMBOLIC --all-modules`。IR 为 [rv64d.ir](../../.worktree/pathmerge-ir-20261110-round2/rv64d.ir)，沿用生成记录的来源标识 `642532da…b3b984`，没有重算哈希作为有效性门槛。

主目录 `sail-riscv/` 的 HEAD 同为 `cbb4766f…`，但生成副本多出符号 softfloat 等 6 个 Sail 文件，并修改了 `core/sys_regs.sail` 的随机读取定义。循环所在文件逐文件内容比较相同；不能用主目录缺少符号 softfloat 函数体，推断本 IR 的浮点实现依赖未知外部过程。

Isla 审计对象为 [.worktree/isla-integration-20261110](../../.worktree/isla-integration-20261110/)，HEAD `31a36d2f10ca6a52d2e380640075f35ecadc91d5` 加现有未提交集成改动。生产版本按 [round9 状态](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/status.md)定位：R7 加 R9 除法降宽，不含 R8 General 查询接线。round77 二进制是 `isarch-integration-round9`。本报告没有把当前脏树直接等同于某个干净 commit。

未确认集合严格使用 [round77-monitor-summary.json](../../.worktree/integration-run-20261110/round77-monitor-summary.json)：47 timeout、15 interrupted、1 error，共 63 项。47 个 timeout 中，45 个仍是 `isarch-vstart-domain` 的历史记录，只有 MVVTYPE、VAESDF 是 round9 最新超时。取消项不是失败复现；12 项未启动，3 项启动后取消。详见 [round77 收尾](round77-monitor-results.md)。

## 2. 分类口径与展开上界

“能展开”指能给出保持行为的有限次执行，不等于当前 SMT 公式能在预算内求解完成。A/B 是终止性分类；D 是实现方式分类。表内用 `D（A）` 保留其固定次数事实，避免把 clmul 的固定循环误判为 C。

| 类别 | 本报告的判定 | 次数与约束 |
| --- | --- | --- |
| A | 常数扫描，或用户允许的 SEW/LMUL 等有限配置枚举所决定的扫描 | 每个枚举下次数固定；mask、数据分支不改变循环上界。异常提前返回可缩短执行，仍可用相同固定槽数精确展开 |
| B | 起点、终点、递归提前结束由运行时值决定，且有清楚的小上界 | 包括 `vl`、`vstart`、压缩计数、访存拆分及页表层级；保守把输入字段 `nf`、`nreg` 的循环也列 B，虽然可先枚举转成固定循环 |
| C | 数据/程序状态决定终止，且没有明确有限执行上界，或只剩不可用的巨大上界 | 本模型只找到顶层程序运行循环；不把正常向量语义归入此类 |
| D | 用逐位或逐字节循环实现可单独表达的运算 | 只登记名称、位置、次数，原语选择与等价性见并行完成的 [primitive-operator-survey.md](primitive-operator-survey.md) |

当前生成配置为 XLEN=64、VLEN=128、ELEN=64、PMP count=16、PMA region 数=3。TLB 是源码固定 `2^6=64` 项。以下符号用于后面的逐项表：

| 上界记号 | 定义与依据 | 本 IR 安全上界 |
| --- | --- | ---: |
| N | `get_num_elem(LMUL_pow, SEW) = 2^max(0,LMUL_pow)*VLEN/SEW`，`SEW∈{8,16,32,64}`、LMUL 最大 8；见 `extensions/V/vext_control.sail:307` 附近及枚举断言 | 128；浮点和 widening 的合法子域通常更小 |
| M | mask 指令直接令 `num_elem=vlen` | 128 |
| F | `nfields` 的类型、`assert_nfields` 和编码保证 1..8；`nfields_pow2` 为 1/2/4/8 | 8 |
| E | `elem_per_reg=VLEN/EEW`，EEW 为 8/16/32/64 | 16；全寄存器指令总元素数 F×E≤128 |
| G4 | crypto `max(0, floor(vl/4)-floor(vstart/4))`；合法 `vl≤VLMAX` 且 SEW=32 或 64 | SEW32 时 8，SEW64 时 4 |
| G8 | SM3 `max(0, floor(vl/8)-floor(vstart/8))`，SEW=32 | 4 |
| W | `is_mem_width` 为 `{1,2,4,8}`，拆分保持 `width=n*bytes` 且 `bytes>0` | 拆分次数 n≤8；已证明地址对齐的分支为 n=1 |
| L | 页表递归每次 `level-1`，仅在 `level>0` 递归 | Sv32/39/48/57 至多 2/3/4/5 层读取 |

这些是每个循环的上界，嵌套成本需要相乘。例如普通 segment 扫描保守 N×F≤1024 次字段处理；不能把“各层最多 128”误读成整条指令只执行 128 步。字段数、EMUL 的合法性还可缩小这个保守上界。

## 3. C 类：只发现顶层程序循环

`postlude/step.sail:272–300` 的 `loop()` 在第 275 行执行 `while not(htif_done)`，每次调用 `try_step`。只有被模拟程序或平台把 `htif_done` 置位才退出。第 294 行的 `i` 和 `plat_insns_per_tick` 仅控制时钟更新，不限制总指令数。其 nat 型 `step_no` 也没有退出阈值。

这是程序运行入口，允许被模拟程序持续执行，不能据此说一条 RISC-V 指令的语义不终止。`postlude/step.sail:309` 的 `termination_measure loop while 100` 受 `$iftarget coq` 保护；其前面注释明确写着顶层循环不终止。这个 100 不构成当前 Isla IR 的运行上界。IR 中 `zloop` 的回跳为 PC67→10。

63 项求解以 `encdec/decode/execute` 为入口；调用图中 `zloop→ztry_step→…→zexecute`，没有反向的 `zexecute→zloop`。因此它不能解释本批单 clause 的 timeout 或 RFWVVTYPE 错误。

处理建议：

1. 单指令分析继续调用 `execute`/单步接口。不要为了消除这个顶层循环而改标准指令行为。
2. 若以后要符号分析整段程序，单独提供“执行 K 步”的驱动或配置。其结果必须标为 K 步内的行为，不能把第 K 步强制当成程序正常退出。
3. 没有依据把 HTIF 等待替换成纯原语并宣称程序已终止。新发现的语义 C 类，先证明递减量或合法输入界，再固定槽数并保留原退出、异常、副作用次序；只有确有干净运算时才交 D 类处理。

本轮没有需要给指令模型添加“最大循环次数”的 C 类。对 `vl/vstart` 只保留架构可写域；不能任意固定 vl=1 或截掉合法输入。若去掉合法前态约束，crypto 的 XLEN64 `vl/4` 名义上可达 `(2^64-1)/4`；这是失去合法输入条件后的巨大界，不能冒充当前配置的真实风险。

## 4. B 类为何有界，Isla 能看到什么

| 对象 | 源码位置 | 上界如何成立 | Isla 的现行能力 |
| --- | --- | --- | --- |
| crypto 元素组 | `zvkg/zvkned/zvknhab/zvksed/zvksh_insts.sail` 中所有 `eg_start..eg_len-1` | G4/G8；`vl` 是合法 VLMAX 以下，vstart 只减少次数 | 前态配置已有按 vtype 列举的 `vl≤VLMAX`，循环内还有元素索引断言；逐个 Jump 查询可利用这些条件。没有预计算 G4/G8 的专用算法 |
| MVVCOMPRESS 尾部 | `extensions/V/vext_arith_insts.sail:2093` | 前一循环至多 N 次，每次最多让 `vd_idx+1`，故 `0≤vd_idx≤N`；尾循环只在 `<N` 时执行，至多 N | 可通过展开所得计数表达式/路径条件求解，但没有抽取这个计数不变量的分析器；符号普通整数合并不等于已证明整个循环便宜 |
| whole-register load/store | `extensions/V/vext_mem_insts.sail:533,545,594,609` | start 超过 F×E 立即返回；余数起点在 0..E-1，field 起点在 0..F-1；总≤F×E | 约束和整数除余可进入 SMT；R7/R9 改进表达式成本，未引入循环次数推导 |
| mask load/store | `extensions/V/vext_mem_insts.sail:658` | 固定终点 N=VLEN/8=16，符号 start 只减少次数 | 合法 vstart 为 0..127；超过终点走空循环。该域保证整数转换安全，不要求 vstart<vl |
| nf 字段循环 | `vext_mem_insts.sail`、`read_vreg_seg` | nf 为 1..8，且循环计数每次加 1 | 类型有限集合和 `assert_nfields` 可约束；可先枚举 nf，但当前合并器不自动计算 max(nf) |
| VMVRTYPE | `extensions/V/vext_arith_insts.sail:1495` | nreg 为 1/2/4/8，元素数 nreg×VLEN/SEW≤128 | 与 nf 一样属于有限编码字段，可枚举；不依赖被移动的寄存器数据 |
| misaligned repeat 两处 | `sys/vmem_utils.sail:146,197` | `split_misaligned` 返回 n，`n*bytes=width≤8`；`misaligned_order` 确定 ±1，恰好向 last 前进 | IR 保留 width 的 `isla_type_assume` 有限集合。非对齐允许时可以逐次排除继续分支；不能保证求解必然快速 |
| 页表递归 | `sys/vmem.sail:72,128` | 每层非叶才递归，level 严减，最大 4；读取至多 5 层 | 层数和常数减法对求解可见；数据只决定提前在哪层退出，没有“反复直到读到某个 PTE”的重试环 |

配置依据：[riscv64_difftest.toml](../../.worktree/integration-run-20261110/configs/riscv64_difftest.toml):179–204 已包含完整 vtype/vl 关系及 `vstart≤127`。`vl` 合法域不是仅靠 64 位位宽推测。`get_num_elem` 的 A 类循环通常把 vl、vstart 条件放进 mask；其循环终点仍是 N。fault-only-first 的 `trimmed` 改变后续操作，不延长 N 的扫描。

配置还写有 `__isla_always_aligned=true`，但本 IR 及当前集成器源码没有对该标识的读取。实际对齐判断在 `sys/mem.sail:41–45`，根据地址与 width 计算。本次保守使用 W≤8，不能仅凭这个配置字段把所有访存拆分缩为 1。配置默认 satp=0 使当前直接访存走 Bare；页表递归作为完整模型的条件调用路径保留登记。

## 5. Isla 当前如何处理循环合并

当前实现没有静态归纳变量分析，没有读取 Sail `termination_measure` 求展开界，也没有为 A/B/C 分类。`bounded_loops` 是“允许候选区域含环”的开关名，不是已经证明上界的标记。

| 步骤 | 当前源码证据 | 实际行为 |
| --- | --- | --- |
| 启用 | `src/isarch/exec.rs:1269–1275` | solve-state 在 path_merging 开启时同时开启 region_global_state 和 region_loop_analysis |
| 建区域 | `isla-lib/src/ir/regions.rs:398–445,660–684` | 校验共同出口及区域所有出边，DFS 检查环。旧模式返回 HasBackEdge；新模式只对“其余边界验证通过、单独发现环”的候选设置 `has_back_edge=true`。无共同出口等仍可拒绝 |
| 执行区域 | `isla-lib/src/executor/region_merge.rs:193–229,551–610` | 调用真实执行器；当前两臂、调用和嵌套区域共享 8192 个推演指令步数，不是 8192 次循环。每次回边照常扣预算 |
| 循环再分支 | `region_merge.rs:339–356,1194–1379` | 同层同出口的循环轮次用显式工作栈接续，保留 guard、状态和事务；普通布尔分支仍用 SMT 检查可行性，没有先选一个固定循环次数 |
| 深度与事务 | `region_merge.rs:10,428–482` | 真正嵌套合并最多 16 层；同层后续轮次不重复增加层数。所有效应验证、求解与状态合并必须通过才提交 |
| 拒绝/回滚 | `region_merge.rs:482,495–539` | 步数耗尽记 step_budget；SMT、效应、状态等失败也拒绝。回滚区域事务和临时帧；默认 Adaptive 在原分支继续普通执行。Force 模式有单独失败报告，不能等同于默认策略 |

因此 C 类有三种可能：静态无共同出口而先拒绝；进入推演后耗尽预算而回滚；某次 SMT 操作或普通执行先超时。回滚只表示放弃本次合并，不会使无界程序终止，也不会把未完成路径变成成功。恢复的普通执行仍可能持续展开到全局超时；普通执行中的 SMT timeout 仍按真实错误上报。

R7 的 MVVCOMPRESS 报告已记录：有限尾循环仍能在普通 Jump 上触发 60 秒 SMT timeout。R8 改查询入口候选又出现约 208.2GiB RSS，故生产不采用；这两件事均不能由“循环有界”直接解决。证据分别见 [R7 状态](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round7/status.md)、[R8 状态](../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round8/status.md)。

RFWVVTYPE 的主循环是 `vext_fp_red_insts.sail:138` 的 A 类 N 扫描。`139–142` 的 mask 分支调用 `fp_add` 后涉及 `accrue_fflags`；实际超时源为 `fdext_regs.sail:523–527` 的 `fcsr[FFLAGS] != (fcsr[FFLAGS] | flags)` 判断。这个函数没有循环；不能凭调用发生在向量循环内，就归因为数据控制的无界循环。现有证据证明内部 CheckSatAssuming 超时，未证明某个循环改写能消除它。

## 6. 逐项审计的方法和阅读说明

读取生成副本全部 162 个 `.sail` 文件，去除注释和字符串后枚举循环关键字，再对照 IR 的 2056 个函数。IR 指令 PC 从 0 计数；228 条后向跳转都能回指一个源码循环，没有额外的编译器生成语义循环。递归另用源码函数调用图和 IR 调用图做强连通分组，并逐组核对实参递减/有限依赖。

源码显式循环共 238 处；10 处不在 IR，分别是：非 SYMBOLIC 的算术循环 3 处、非 SYMBOLIC 的 vector_select_masked 与 SHA2 各 1 处、RV32 专用 PMP 写与 ZIP/UNZIP 共 3 处、RV64 中被消去的 validDoubleRegs 1 处、裁剪的 ISA 字符串生成 1 处。未因裁剪而跳过源码登记。

后面的表分别给出：全部源码循环及 IR 回跳；全部递归组；63 个 clause 的循环；已有 HasBackEdge 的位置。表中路径均相对于生成副本，点击路径会进入该副本。原语候选只登记、不展开其实现方案。

## 7. 全部显式循环（238 处）

按主分类计，A 174 处、B 39 处、C 1 处、D（A）24 处。当前 IR 对应 A 170、B 38、C 1、D（A）19，共 228 处。D 的“可替换”登记不表示本报告批准了任何新原语。

IR 栏是“函数 PC回跳→PC入口”，与运行日志里的候选区域 branch_pc 不同。`zexecute` 中不同 funct6 的循环是互斥选择，不把 21 个 VVTYPE 循环串行相加。`—` 表示当前 IR 没保留该源码循环。

| # | Sail 源码 | 所属函数 / clause | 类别 | 单个循环展开上界 | IR 回跳 |
| ---: | --- | --- | --- | --- | --- |
| 1 | [core/arithmetic.sail:21](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L21) | `brev8` | D（A） | 'm/8≤16 | brev8 47→23 |
| 2 | [core/arithmetic.sail:31](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L31) | `carryless_mul` | D（A） | 'n≤64（当前 clmul/popcount 调用） | — |
| 3 | [core/arithmetic.sail:41](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L41) | `carryless_mul_default` | D（A） | 'n≤64（当前 clmul/popcount 调用） | carryless_mul_default 56→27 |
| 4 | [core/arithmetic.sail:59](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L59) | `carryless_mulr` | D（A） | 'n≤64（当前 clmul/popcount 调用） | — |
| 5 | [core/arithmetic.sail:69](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L69) | `carryless_mulr_default` | D（A） | 'n≤64（当前 clmul/popcount 调用） | carryless_mulr_default 52→23 |
| 6 | [core/arithmetic.sail:115](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L115) | `rev8` | D（A） | 'm/8≤16 | rev8 57→23 |
| 7 | [core/arithmetic.sail:125](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L125) | `count_ones` | D（A） | 'n≤64（当前 clmul/popcount 调用） | — |
| 8 | [core/arithmetic.sail:138](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/arithmetic.sail#L138) | `count_ones_default` | D（A） | 'n≤64（当前 clmul/popcount 调用） | count_ones_default 50→23 |
| 9 | [extensions/B/zbb_insts.sail:238](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/B/zbb_insts.sail#L238) | `ORCB` | D（A） | XLEN/8=8 | execute 3689→3606 |
| 10 | [extensions/FD/dext_insts.sail:221](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/dext_insts.sail#L221) | `validDoubleRegs` | A | n≤4（调用方寄存器列表） | — |
| 11 | [extensions/K/zbkb_insts.sail:77](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/K/zbkb_insts.sail#L77) | `ZIP` | D（A） | XLEN/2；RV32实际16，RV64该clause非法 | — |
| 12 | [extensions/K/zbkb_insts.sail:100](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/K/zbkb_insts.sail#L100) | `UNZIP` | D（A） | XLEN/2；RV32实际16，RV64该clause非法 | — |
| 13 | [extensions/K/zbkx_insts.sail:26](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/K/zbkx_insts.sail#L26) | `XPERM8` | D（A） | XLEN/8=8 | execute 41076→40933 |
| 14 | [extensions/K/zbkx_insts.sail:51](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/K/zbkx_insts.sail#L51) | `XPERM4` | D（A） | XLEN/4=16 | execute 41205→41119 |
| 15 | [extensions/V/vext_arith_insts.sail:97](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L97) | `VVTYPE / VV_VADD` | A | N≤128 | execute 11856→11830 |
| 16 | [extensions/V/vext_arith_insts.sail:100](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L100) | `VVTYPE / VV_VSUB` | A | N≤128 | execute 11905→11879 |
| 17 | [extensions/V/vext_arith_insts.sail:103](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L103) | `VVTYPE / VV_VAND` | A | N≤128 | execute 11954→11928 |
| 18 | [extensions/V/vext_arith_insts.sail:106](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L106) | `VVTYPE / VV_VOR` | A | N≤128 | execute 12003→11977 |
| 19 | [extensions/V/vext_arith_insts.sail:109](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L109) | `VVTYPE / VV_VXOR` | A | N≤128 | execute 12052→12026 |
| 20 | [extensions/V/vext_arith_insts.sail:112](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L112) | `VVTYPE / VV_VSADDU` | A | N≤128 | execute 12150→12075 |
| 21 | [extensions/V/vext_arith_insts.sail:116](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L116) | `VVTYPE / VV_VSADD` | A | N≤128 | execute 12248→12173 |
| 22 | [extensions/V/vext_arith_insts.sail:120](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L120) | `VVTYPE / VV_VSSUBU` | A | N≤128 | execute 12371→12271 |
| 23 | [extensions/V/vext_arith_insts.sail:126](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L126) | `VVTYPE / VV_VSSUB` | A | N≤128 | execute 12469→12394 |
| 24 | [extensions/V/vext_arith_insts.sail:130](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L130) | `VVTYPE / VV_VSMUL` | A | N≤128 | execute 12631→12492 |
| 25 | [extensions/V/vext_arith_insts.sail:138](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L138) | `VVTYPE / VV_VSLL` | A | N≤128 | execute 12684→12654 |
| 26 | [extensions/V/vext_arith_insts.sail:142](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L142) | `VVTYPE / VV_VSRL` | A | N≤128 | execute 12737→12707 |
| 27 | [extensions/V/vext_arith_insts.sail:146](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L146) | `VVTYPE / VV_VSRA` | A | N≤128 | execute 12824→12760 |
| 28 | [extensions/V/vext_arith_insts.sail:151](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L151) | `VVTYPE / VV_VSSRL` | A | N≤128 | execute 12897→12847 |
| 29 | [extensions/V/vext_arith_insts.sail:157](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L157) | `VVTYPE / VV_VSSRA` | A | N≤128 | execute 13004→12920 |
| 30 | [extensions/V/vext_arith_insts.sail:164](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L164) | `VVTYPE / VV_VMINU` | A | N≤128 | execute 13063→13027 |
| 31 | [extensions/V/vext_arith_insts.sail:168](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L168) | `VVTYPE / VV_VMIN` | A | N≤128 | execute 13134→13086 |
| 32 | [extensions/V/vext_arith_insts.sail:172](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L172) | `VVTYPE / VV_VMAXU` | A | N≤128 | execute 13193→13157 |
| 33 | [extensions/V/vext_arith_insts.sail:176](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L176) | `VVTYPE / VV_VMAX` | A | N≤128 | execute 13264→13216 |
| 34 | [extensions/V/vext_arith_insts.sail:180](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L180) | `VVTYPE / VV_VRGATHER` | A | N≤128 | execute 13389→13287 |
| 35 | [extensions/V/vext_arith_insts.sail:189](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L189) | `VVTYPE / VV_VRGATHEREI16` | A | N≤128 | execute 13521→13411 |
| 36 | [extensions/V/vext_arith_insts.sail:279](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L279) | `NVSTYPE` | A | N≤128 | execute 13833→13726 |
| 37 | [extensions/V/vext_arith_insts.sail:354](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L354) | `NVTYPE` | A | N≤128 | execute 14170→14038 |
| 38 | [extensions/V/vext_arith_insts.sail:418](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L418) | `MASKTYPEV` | A | N≤128 | execute 14425→14359 |
| 39 | [extensions/V/vext_arith_insts.sail:535](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L535) | `VXTYPE / VX_VADD` | A | N≤128 | execute 14734→14712 |
| 40 | [extensions/V/vext_arith_insts.sail:538](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L538) | `VXTYPE / VX_VSUB` | A | N≤128 | execute 14779→14757 |
| 41 | [extensions/V/vext_arith_insts.sail:541](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L541) | `VXTYPE / VX_VRSUB` | A | N≤128 | execute 14824→14802 |
| 42 | [extensions/V/vext_arith_insts.sail:544](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L544) | `VXTYPE / VX_VAND` | A | N≤128 | execute 14869→14847 |
| 43 | [extensions/V/vext_arith_insts.sail:547](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L547) | `VXTYPE / VX_VOR` | A | N≤128 | execute 14914→14892 |
| 44 | [extensions/V/vext_arith_insts.sail:550](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L550) | `VXTYPE / VX_VXOR` | A | N≤128 | execute 14959→14937 |
| 45 | [extensions/V/vext_arith_insts.sail:553](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L553) | `VXTYPE / VX_VSADDU` | A | N≤128 | execute 15053→14982 |
| 46 | [extensions/V/vext_arith_insts.sail:557](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L557) | `VXTYPE / VX_VSADD` | A | N≤128 | execute 15147→15076 |
| 47 | [extensions/V/vext_arith_insts.sail:561](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L561) | `VXTYPE / VX_VSSUBU` | A | N≤128 | execute 15262→15170 |
| 48 | [extensions/V/vext_arith_insts.sail:567](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L567) | `VXTYPE / VX_VSSUB` | A | N≤128 | execute 15356→15285 |
| 49 | [extensions/V/vext_arith_insts.sail:571](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L571) | `VXTYPE / VX_VSMUL` | A | N≤128 | execute 15514→15379 |
| 50 | [extensions/V/vext_arith_insts.sail:579](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L579) | `VXTYPE / VX_VSLL` | A | N≤128 | execute 15563→15537 |
| 51 | [extensions/V/vext_arith_insts.sail:583](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L583) | `VXTYPE / VX_VSRL` | A | N≤128 | execute 15612→15586 |
| 52 | [extensions/V/vext_arith_insts.sail:587](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L587) | `VXTYPE / VX_VSRA` | A | N≤128 | execute 15695→15635 |
| 53 | [extensions/V/vext_arith_insts.sail:592](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L592) | `VXTYPE / VX_VSSRL` | A | N≤128 | execute 15764→15718 |
| 54 | [extensions/V/vext_arith_insts.sail:598](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L598) | `VXTYPE / VX_VSSRA` | A | N≤128 | execute 15867→15787 |
| 55 | [extensions/V/vext_arith_insts.sail:605](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L605) | `VXTYPE / VX_VMINU` | A | N≤128 | execute 15922→15890 |
| 56 | [extensions/V/vext_arith_insts.sail:609](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L609) | `VXTYPE / VX_VMIN` | A | N≤128 | execute 15989→15945 |
| 57 | [extensions/V/vext_arith_insts.sail:613](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L613) | `VXTYPE / VX_VMAXU` | A | N≤128 | execute 16044→16012 |
| 58 | [extensions/V/vext_arith_insts.sail:617](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L617) | `VXTYPE / VX_VMAX` | A | N≤128 | execute 16110→16066 |
| 59 | [extensions/V/vext_arith_insts.sail:700](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L700) | `NXSTYPE` | A | N≤128 | execute 16401→16302 |
| 60 | [extensions/V/vext_arith_insts.sail:774](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L774) | `NXTYPE` | A | N≤128 | execute 16721→16593 |
| 61 | [extensions/V/vext_arith_insts.sail:854](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L854) | `VXSG` | A | N≤128 | execute 17121→16894 |
| 62 | [extensions/V/vext_arith_insts.sail:922](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L922) | `MASKTYPEX` | A | N≤128 | execute 17358→17296 |
| 63 | [extensions/V/vext_arith_insts.sail:975](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L975) | `MOVETYPEX` | A | N≤128 | execute 17529→17513 |
| 64 | [extensions/V/vext_arith_insts.sail:1038](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1038) | `VITYPE / VI_VADD` | A | N≤128 | execute 17718→17696 |
| 65 | [extensions/V/vext_arith_insts.sail:1041](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1041) | `VITYPE / VI_VRSUB` | A | N≤128 | execute 17763→17741 |
| 66 | [extensions/V/vext_arith_insts.sail:1044](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1044) | `VITYPE / VI_VAND` | A | N≤128 | execute 17808→17786 |
| 67 | [extensions/V/vext_arith_insts.sail:1047](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1047) | `VITYPE / VI_VOR` | A | N≤128 | execute 17853→17831 |
| 68 | [extensions/V/vext_arith_insts.sail:1050](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1050) | `VITYPE / VI_VXOR` | A | N≤128 | execute 17898→17876 |
| 69 | [extensions/V/vext_arith_insts.sail:1053](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1053) | `VITYPE / VI_VSADDU` | A | N≤128 | execute 17992→17921 |
| 70 | [extensions/V/vext_arith_insts.sail:1057](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1057) | `VITYPE / VI_VSADD` | A | N≤128 | execute 18086→18015 |
| 71 | [extensions/V/vext_arith_insts.sail:1061](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1061) | `VITYPE / VI_VSLL` | A | N≤128 | execute 18147→18109 |
| 72 | [extensions/V/vext_arith_insts.sail:1065](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1065) | `VITYPE / VI_VSRL` | A | N≤128 | execute 18208→18170 |
| 73 | [extensions/V/vext_arith_insts.sail:1069](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1069) | `VITYPE / VI_VSRA` | A | N≤128 | execute 18303→18231 |
| 74 | [extensions/V/vext_arith_insts.sail:1074](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1074) | `VITYPE / VI_VSSRL` | A | N≤128 | execute 18384→18326 |
| 75 | [extensions/V/vext_arith_insts.sail:1080](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1080) | `VITYPE / VI_VSSRA` | A | N≤128 | execute 18498→18406 |
| 76 | [extensions/V/vext_arith_insts.sail:1158](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1158) | `NISTYPE` | A | N≤128 | execute 18795→18696 |
| 77 | [extensions/V/vext_arith_insts.sail:1232](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1232) | `NITYPE` | A | N≤128 | execute 19121→18993 |
| 78 | [extensions/V/vext_arith_insts.sail:1312](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1312) | `VISG` | A | N≤128 | execute 19527→19300 |
| 79 | [extensions/V/vext_arith_insts.sail:1360](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1360) | `masktypei_result` | A | N≤128 | masktypei_result 83→23 |
| 80 | [extensions/V/vext_arith_insts.sail:1439](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1439) | `MOVETYPEI` | A | N≤128 | execute 19837→19821 |
| 81 | [extensions/V/vext_arith_insts.sail:1495](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1495) | `VMVRTYPE` | B | nreg∈{1,2,4,8}；nreg*VLEN/SEW≤128 | execute 20044→20025 |
| 82 | [extensions/V/vext_arith_insts.sail:1563](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1563) | `MVVTYPE` | A | N≤128 | execute 20821→20209 |
| 83 | [extensions/V/vext_arith_insts.sail:1686](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1686) | `MVVMATYPE` | A | N≤128 | execute 21088→20987 |
| 84 | [extensions/V/vext_arith_insts.sail:1760](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1760) | `WVVTYPE` | A | N≤128 | execute 21522→21292 |
| 85 | [extensions/V/vext_arith_insts.sail:1838](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1838) | `WVTYPE` | A | N≤128 | execute 21838→21721 |
| 86 | [extensions/V/vext_arith_insts.sail:1910](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1910) | `WMVVTYPE` | A | N≤128 | execute 22165→22041 |
| 87 | [extensions/V/vext_arith_insts.sail:1986](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1986) | `VEXTTYPE` | A | N≤128 | execute 22479→22372 |
| 88 | [extensions/V/vext_arith_insts.sail:2079](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2079) | `MVVCOMPRESS` | A（D交叉） | N≤128 | execute 22798→22741 |
| 89 | [extensions/V/vext_arith_insts.sail:2093](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2093) | `MVVCOMPRESS` | B（D交叉） | max(0,N-vd_idx)≤128 | execute 22850→22833 |
| 90 | [extensions/V/vext_arith_insts.sail:2164](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2164) | `MVXTYPE` | A | N≤128 | execute 23642→23018 |
| 91 | [extensions/V/vext_arith_insts.sail:2297](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2297) | `MVXMATYPE` | A | N≤128 | execute 23880→23795 |
| 92 | [extensions/V/vext_arith_insts.sail:2371](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2371) | `WVXTYPE` | A | N≤128 | execute 24271→24069 |
| 93 | [extensions/V/vext_arith_insts.sail:2449](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2449) | `WXTYPE` | A | N≤128 | execute 24567→24466 |
| 94 | [extensions/V/vext_arith_insts.sail:2521](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2521) | `WMVXTYPE` | A | N≤128 | execute 24900→24755 |
| 95 | [extensions/V/vext_arith_insts.sail:2578](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2578) | `VMVSX` | A | N-1≤127 | execute 25075→25058 |
| 96 | [extensions/V/vext_control.sail:349](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_control.sail#L349) | `read_vreg_default` | A | N≤128 | read_vreg_default 124→112 |
| 97 | [extensions/V/vext_control.sail:472](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_control.sail#L472) | `write_vreg_default` | A | group_size≤8 | write_vreg_default 231→122 |
| 98 | [extensions/V/vext_control.sail:474](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_control.sail#L474) | `write_vreg_default` | A | E≤16；两层乘积≤128 | write_vreg_default 224→154 |
| 99 | [extensions/V/vext_fp_insts.sail:64](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L64) | `FVVTYPE` | A | N≤128 | execute 25556→25259 |
| 100 | [extensions/V/vext_fp_insts.sail:149](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L149) | `FVVMATYPE` | A | N≤128 | execute 25876→25736 |
| 101 | [extensions/V/vext_fp_insts.sail:229](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L229) | `FWVVTYPE` | A | N≤128 | execute 26154→26089 |
| 102 | [extensions/V/vext_fp_insts.sail:301](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L301) | `FWVVMATYPE` | A | N≤128 | execute 26462→26366 |
| 103 | [extensions/V/vext_fp_insts.sail:372](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L372) | `FWVTYPE` | A | N≤128 | execute 26716→26670 |
| 104 | [extensions/V/vext_fp_insts.sail:438](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L438) | `VFUNARY0` | A | N≤128 | execute 27346→26874 |
| 105 | [extensions/V/vext_fp_insts.sail:563](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L563) | `VFWUNARY0` | A | N≤128 | execute 28055→27536 |
| 106 | [extensions/V/vext_fp_insts.sail:698](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L698) | `VFNUNARY0` | A | N≤128 | execute 28811→28227 |
| 107 | [extensions/V/vext_fp_insts.sail:838](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L838) | `VFUNARY1` | A | N≤128 | execute 29234→28971 |
| 108 | [extensions/V/vext_fp_insts.sail:982](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L982) | `FVFTYPE` | A | N≤128 | execute 29889→29564 |
| 109 | [extensions/V/vext_fp_insts.sail:1080](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1080) | `FVFMATYPE` | A | N≤128 | execute 30166→30058 |
| 110 | [extensions/V/vext_fp_insts.sail:1159](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1159) | `FWVFTYPE` | A | N≤128 | execute 30419→30366 |
| 111 | [extensions/V/vext_fp_insts.sail:1230](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1230) | `FWVFMATYPE` | A | N≤128 | execute 30698→30618 |
| 112 | [extensions/V/vext_fp_insts.sail:1301](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1301) | `FWFTYPE` | A | N≤128 | execute 30942→30904 |
| 113 | [extensions/V/vext_fp_insts.sail:1359](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1359) | `VFMERGE` | A | N≤128 | execute 31197→31128 |
| 114 | [extensions/V/vext_fp_insts.sail:1415](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1415) | `VFMV` | A | N≤128 | execute 31367→31348 |
| 115 | [extensions/V/vext_fp_insts.sail:1462](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1462) | `VFMVSF` | A | N-1≤127 | execute 31558→31541 |
| 116 | [extensions/V/vext_fp_red_insts.sail:59](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_red_insts.sail#L59) | `RFVVTYPE` | A | N≤128 | execute 37960→37916 |
| 117 | [extensions/V/vext_fp_red_insts.sail:138](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_red_insts.sail#L138) | `RFWVVTYPE` | A | N≤128 | execute 38173→38150 |
| 118 | [extensions/V/vext_fp_vm_insts.sail:58](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_vm_insts.sail#L58) | `FVVMTYPE` | A | N≤128 | execute 37038→36970 |
| 119 | [extensions/V/vext_fp_vm_insts.sail:130](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_vm_insts.sail#L130) | `FVFMTYPE` | A | N≤128 | execute 37252→37186 |
| 120 | [extensions/V/vext_mask_insts.sail:53](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L53) | `MMTYPE` | D（A） | M=128 | execute 32863→32774 |
| 121 | [extensions/V/vext_mask_insts.sail:112](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L112) | `VCPOP_M` | D（A） | M=128 | execute 32998→32977 |
| 122 | [extensions/V/vext_mask_insts.sail:151](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L151) | `VFIRST_M` | D（A） | M=128 | execute 33148→33116 |
| 123 | [extensions/V/vext_mask_insts.sail:195](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L195) | `VMSBF_M` | D（A） | M=128 | execute 33316→33277 |
| 124 | [extensions/V/vext_mask_insts.sail:240](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L240) | `VMSIF_M` | D（A） | M=128 | execute 33480→33441 |
| 125 | [extensions/V/vext_mask_insts.sail:285](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L285) | `VMSOF_M` | D（A） | M=128 | execute 33650→33605 |
| 126 | [extensions/V/vext_mask_insts.sail:337](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L337) | `VIOTA_M` | A（D交叉） | N≤128 | execute 33839→33796 |
| 127 | [extensions/V/vext_mask_insts.sail:380](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L380) | `VID_V` | A | N≤128 | execute 33985→33961 |
| 128 | [extensions/V/vext_mem_insts.sail:66](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L66) | `process_vlseg` | A | N≤128 | process_vlseg 322→99 |
| 129 | [extensions/V/vext_mem_insts.sail:69](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L69) | `process_vlseg` | B | F≤8 | process_vlseg 319→239 |
| 130 | [extensions/V/vext_mem_insts.sail:77](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L77) | `process_vlseg` | B | F≤8 | process_vlseg 207→130 |
| 131 | [extensions/V/vext_mem_insts.sail:132](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L132) | `process_vlsegff` | A | N≤128 | process_vlsegff 456→115 |
| 132 | [extensions/V/vext_mem_insts.sail:135](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L135) | `process_vlsegff` | B | F≤8 | process_vlsegff 453→352 |
| 133 | [extensions/V/vext_mem_insts.sail:148](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L148) | `process_vlsegff` | B | F≤8 | process_vlsegff 330→253 |
| 134 | [extensions/V/vext_mem_insts.sail:156](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L156) | `process_vlsegff` | B | F≤8 | process_vlsegff 220→143 |
| 135 | [extensions/V/vext_mem_insts.sail:210](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L210) | `process_vsseg` | A | N≤128 | process_vsseg 213→65 |
| 136 | [extensions/V/vext_mem_insts.sail:213](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L213) | `process_vsseg` | B | F≤8 | process_vsseg 210→108 |
| 137 | [extensions/V/vext_mem_insts.sail:273](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L273) | `process_vlsseg` | A | N≤128 | process_vlsseg 334→121 |
| 138 | [extensions/V/vext_mem_insts.sail:276](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L276) | `process_vlsseg` | B | F≤8 | process_vlsseg 331→261 |
| 139 | [extensions/V/vext_mem_insts.sail:284](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L284) | `process_vlsseg` | B | F≤8 | process_vlsseg 229→152 |
| 140 | [extensions/V/vext_mem_insts.sail:337](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L337) | `process_vssseg` | A | N≤128 | process_vssseg 213→75 |
| 141 | [extensions/V/vext_mem_insts.sail:340](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L340) | `process_vssseg` | B | F≤8 | process_vssseg 210→118 |
| 142 | [extensions/V/vext_mem_insts.sail:404](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L404) | `process_vlxseg` | A | N≤128 | process_vlxseg 340→125 |
| 143 | [extensions/V/vext_mem_insts.sail:407](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L407) | `process_vlxseg` | B | F≤8 | process_vlxseg 337→265 |
| 144 | [extensions/V/vext_mem_insts.sail:415](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L415) | `process_vlxseg` | B | F≤8 | process_vlxseg 233→156 |
| 145 | [extensions/V/vext_mem_insts.sail:472](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L472) | `process_vsxseg` | A | N≤128 | process_vsxseg 219→79 |
| 146 | [extensions/V/vext_mem_insts.sail:475](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L475) | `process_vsxseg` | B | F≤8 | process_vsxseg 216→122 |
| 147 | [extensions/V/vext_mem_insts.sail:533](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L533) | `process_vlre` | B | E-elem_to_align≤16 | process_vlre 118→51 |
| 148 | [extensions/V/vext_mem_insts.sail:545](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L545) | `process_vlre` | B | F≤8 | process_vlre 232→142 |
| 149 | [extensions/V/vext_mem_insts.sail:546](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L546) | `process_vlre` | A | E≤16 | process_vlre 229→160 |
| 150 | [extensions/V/vext_mem_insts.sail:594](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L594) | `process_vsre` | B | E-elem_to_align≤16 | process_vsre 140→51 |
| 151 | [extensions/V/vext_mem_insts.sail:609](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L609) | `process_vsre` | B | F≤8 | process_vsre 280→164 |
| 152 | [extensions/V/vext_mem_insts.sail:611](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L611) | `process_vsre` | A | E≤16 | process_vsre 277→206 |
| 153 | [extensions/V/vext_mem_insts.sail:658](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L658) | `process_vm` | B | max(0,16-start_element)≤16 | process_vm 169→30 |
| 154 | [extensions/V/vext_red_insts.sail:57](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_red_insts.sail#L57) | `RIVVTYPE` | A | N≤128 | execute 37462→37423 |
| 155 | [extensions/V/vext_red_insts.sail:124](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_red_insts.sail#L124) | `RMVVTYPE` | A | N≤128 | execute 37746→37617 |
| 156 | [extensions/V/vext_utils_insts.sail:264](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L264) | `write_velem_quad` | A | 4 | write_velem_quad 102→21 |
| 157 | [extensions/V/vext_utils_insts.sail:279](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L279) | `write_velem_oct_vec` | A | 8 | write_velem_oct_vec 34→15 |
| 158 | [extensions/V/vext_utils_insts.sail:290](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L290) | `write_velem_quad_vec` | A | 4 | write_velem_quad_vec 34→15 |
| 159 | [extensions/V/vext_utils_insts.sail:342](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L342) | `init_masked_result_default` | A | N≤128 | init_masked_result_default 169→60 |
| 160 | [extensions/V/vext_utils_insts.sail:411](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L411) | `vector_select_masked` | A | N≤128 | — |
| 161 | [extensions/V/vext_utils_insts.sail:434](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L434) | `init_masked_source` | A | N≤128 | init_masked_source 100→48 |
| 162 | [extensions/V/vext_utils_insts.sail:472](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L472) | `init_masked_result_carry_default` | A | N≤128 | init_masked_result_carry_default 115→52 |
| 163 | [extensions/V/vext_utils_insts.sail:531](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L531) | `init_masked_result_cmp_default` | A | N≤128 | init_masked_result_cmp_default 149→54 |
| 164 | [extensions/V/vext_utils_insts.sail:591](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L591) | `read_vreg_seg` | B | F≤8 | read_vreg_seg 116→94 |
| 165 | [extensions/V/vext_utils_insts.sail:594](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L594) | `read_vreg_seg` | A | N≤128 | read_vreg_seg 258→136 |
| 166 | [extensions/V/vext_utils_insts.sail:596](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L596) | `read_vreg_seg` | B | F≤8 | read_vreg_seg 255→187 |
| 167 | [extensions/V/vext_utils_insts.sail:681](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_utils_insts.sail#L681) | `vrev8_default` | A | N≤128 | vrev8_default 33→21 |
| 168 | [extensions/V/vext_vm_insts.sail:54](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L54) | `VVMTYPE` | A | N≤128 | execute 34244→34130 |
| 169 | [extensions/V/vext_vm_insts.sail:116](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L116) | `VVMCTYPE` | A | N≤128 | execute 34453→34385 |
| 170 | [extensions/V/vext_vm_insts.sail:183](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L183) | `VVMSTYPE` | A | N≤128 | execute 34733→34625 |
| 171 | [extensions/V/vext_vm_insts.sail:247](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L247) | `VVCMPTYPE` | A | N≤128 | execute 35000→34880 |
| 172 | [extensions/V/vext_vm_insts.sail:316](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L316) | `VXMTYPE` | A | N≤128 | execute 35236→35130 |
| 173 | [extensions/V/vext_vm_insts.sail:376](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L376) | `VXMCTYPE` | A | N≤128 | execute 35424→35364 |
| 174 | [extensions/V/vext_vm_insts.sail:442](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L442) | `VXMSTYPE` | A | N≤128 | execute 35683→35583 |
| 175 | [extensions/V/vext_vm_insts.sail:506](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L506) | `VXCMPTYPE` | A | N≤128 | execute 35943→35817 |
| 176 | [extensions/V/vext_vm_insts.sail:580](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L580) | `VIMTYPE` | A | N≤128 | execute 36153→36085 |
| 177 | [extensions/V/vext_vm_insts.sail:639](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L639) | `VIMCTYPE` | A | N≤128 | execute 36338→36293 |
| 178 | [extensions/V/vext_vm_insts.sail:704](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L704) | `VIMSTYPE` | A | N≤128 | execute 36569→36509 |
| 179 | [extensions/V/vext_vm_insts.sail:766](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L766) | `VICMPTYPE` | A | N≤128 | execute 36811→36715 |
| 180 | [extensions/Zvabd/zvabd_insts.sail:45](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zvabd/zvabd_insts.sail#L45) | `VABS_V` | A | N≤128 | execute 50672→50635 |
| 181 | [extensions/Zvabd/zvabd_insts.sail:91](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zvabd/zvabd_insts.sail#L91) | `ZVABDTYPE` | A | N≤128 | execute 50879→50805 |
| 182 | [extensions/Zvabd/zvabd_insts.sail:155](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zvabd/zvabd_insts.sail#L155) | `ZVWABDATYPE` | A | N≤128 | execute 51233→51086 |
| 183 | [extensions/bfloat16/zvfbfmin_insts.sail:48](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfmin_insts.sail#L48) | `VFNCVTBF16_F_F_W` | A | N≤128 | execute 52003→51966 |
| 184 | [extensions/bfloat16/zvfbfmin_insts.sail:101](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfmin_insts.sail#L101) | `VFWCVTBF16_F_F_V` | A | N≤128 | execute 52210→52181 |
| 185 | [extensions/bfloat16/zvfbfwma_insts.sail:50](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfwma_insts.sail#L50) | `VFWMACCBF16_VV` | A | N≤128 | execute 52454→52409 |
| 186 | [extensions/bfloat16/zvfbfwma_insts.sail:104](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfwma_insts.sail#L104) | `VFWMACCBF16_VF` | A | N≤128 | execute 52673→52636 |
| 187 | [extensions/vector_crypto/zvbb_insts.sail:46](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L46) | `VANDN_VV` | A | N≤128 | execute 41378→41347 |
| 188 | [extensions/vector_crypto/zvbb_insts.sail:88](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L88) | `VANDN_VX` | A | N≤128 | execute 41549→41522 |
| 189 | [extensions/vector_crypto/zvbb_insts.sail:129](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L129) | `VBREV_V` | A | N≤128 | execute 41770→41685 |
| 190 | [extensions/vector_crypto/zvbb_insts.sail:132](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L132) | `VBREV_V` | D（A） | SEW≤64 | execute 41762→41730 |
| 191 | [extensions/vector_crypto/zvbb_insts.sail:174](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L174) | `VBREV8_V` | A | N≤128 | execute 41931→41906 |
| 192 | [extensions/vector_crypto/zvbb_insts.sail:216](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L216) | `VREV8_V` | A | N≤128 | execute 42092→42067 |
| 193 | [extensions/vector_crypto/zvbb_insts.sail:258](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L258) | `VCLZ_V` | A | N≤128 | execute 42267→42228 |
| 194 | [extensions/vector_crypto/zvbb_insts.sail:301](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L301) | `VCTZ_V` | A | N≤128 | execute 42442→42403 |
| 195 | [extensions/vector_crypto/zvbb_insts.sail:344](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L344) | `VCPOP_V` | A | N≤128 | execute 42647→42578 |
| 196 | [extensions/vector_crypto/zvbb_insts.sail:346](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L346) | `VCPOP_V` | D（A） | SEW≤64 | execute 42644→42613 |
| 197 | [extensions/vector_crypto/zvbb_insts.sail:393](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L393) | `VROL_VV` | A | N≤128 | execute 42841→42798 |
| 198 | [extensions/vector_crypto/zvbb_insts.sail:436](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L436) | `VROL_VX` | A | N≤128 | execute 43016→42977 |
| 199 | [extensions/vector_crypto/zvbb_insts.sail:480](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L480) | `VROR_VV` | A | N≤128 | execute 43208→43165 |
| 200 | [extensions/vector_crypto/zvbb_insts.sail:523](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L523) | `VROR_VX` | A | N≤128 | execute 43383→43344 |
| 201 | [extensions/vector_crypto/zvbb_insts.sail:566](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L566) | `VROR_VI` | A | N≤128 | execute 43566→43527 |
| 202 | [extensions/vector_crypto/zvbb_insts.sail:618](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L618) | `VWSLL_VV` | A | N≤128 | execute 43843→43778 |
| 203 | [extensions/vector_crypto/zvbb_insts.sail:672](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L672) | `VWSLL_VX` | A | N≤128 | execute 44102→44051 |
| 204 | [extensions/vector_crypto/zvbb_insts.sail:725](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L725) | `VWSLL_VI` | A | N≤128 | execute 44357→44306 |
| 205 | [extensions/vector_crypto/zvbc_insts.sail:44](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbc_insts.sail#L44) | `VCLMUL_VV` | A | N≤128 | execute 44598→44549 |
| 206 | [extensions/vector_crypto/zvbc_insts.sail:87](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbc_insts.sail#L87) | `VCLMUL_VX` | A | N≤128 | execute 44823→44778 |
| 207 | [extensions/vector_crypto/zvbc_insts.sail:131](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbc_insts.sail#L131) | `VCLMULH_VV` | A | N≤128 | execute 45077→45022 |
| 208 | [extensions/vector_crypto/zvbc_insts.sail:174](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbc_insts.sail#L174) | `VCLMULH_VX` | A | N≤128 | execute 45308→45257 |
| 209 | [extensions/vector_crypto/zvkg_insts.sail:38](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L38) | `VGHSH_VV` | B | G4≤8（SEW64则≤4） | execute 45643→45464 |
| 210 | [extensions/vector_crypto/zvkg_insts.sail:48](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L48) | `VGHSH_VV` | D（A） | 128 | execute 45626→45540 |
| 211 | [extensions/vector_crypto/zvkg_insts.sail:91](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L91) | `VGMUL_VV` | B | G4≤8（SEW64则≤4） | execute 45928→45763 |
| 212 | [extensions/vector_crypto/zvkg_insts.sail:98](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L98) | `VGMUL_VV` | D（A） | 128 | execute 45911→45825 |
| 213 | [extensions/vector_crypto/zvkned_insts.sail:42](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L42) | `VAESDF` | B | G4≤8（SEW64则≤4） | execute 46108→46050 |
| 214 | [extensions/vector_crypto/zvkned_insts.sail:100](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L100) | `VAESDM` | B | G4≤8（SEW64则≤4） | execute 46290→46230 |
| 215 | [extensions/vector_crypto/zvkned_insts.sail:159](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L159) | `VAESEF` | B | G4≤8（SEW64则≤4） | execute 46470→46412 |
| 216 | [extensions/vector_crypto/zvkned_insts.sail:217](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L217) | `VAESEM` | B | G4≤8（SEW64则≤4） | execute 46652→46592 |
| 217 | [extensions/vector_crypto/zvkned_insts.sail:279](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L279) | `VAESKF1_VI` | B | G4≤8（SEW64则≤4） | execute 47053→46875 |
| 218 | [extensions/vector_crypto/zvkned_insts.sail:332](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L332) | `VAESKF2_VI` | B | G4≤8（SEW64则≤4） | execute 47483→47246 |
| 219 | [extensions/vector_crypto/zvkned_insts.sail:381](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L381) | `VAESZ_VS` | B | G4≤8（SEW64则≤4） | execute 47636→47603 |
| 220 | [extensions/vector_crypto/zvknhab_insts.sail:44](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvknhab_insts.sail#L44) | `VSHA2MS_VV` | B | G4≤8（SEW64则≤4） | execute 49164→48628 |
| 221 | [extensions/vector_crypto/zvknhab_insts.sail:117](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvknhab_insts.sail#L117) | `ZVKSHA2TYPE` | B | G4≤8（SEW64则≤4） | — |
| 222 | [extensions/vector_crypto/zvknhab_insts.sail:188](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvknhab_insts.sail#L188) | `ZVKSHA2TYPE` | B | G4≤8（SEW64则≤4） | execute 49685→49320 |
| 223 | [extensions/vector_crypto/zvksed_insts.sail:37](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L37) | `VSM4K_VI` | B | G4≤8（SEW64则≤4） | execute 48075→47768 |
| 224 | [extensions/vector_crypto/zvksed_insts.sail:100](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L100) | `ZVKSM4RTYPE` | B | G4≤8（SEW64则≤4） | execute 48467→48197 |
| 225 | [extensions/vector_crypto/zvksh_insts.sail:39](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksh_insts.sail#L39) | `VSM3ME_VV` | B | G8≤4 | execute 50129→49825 |
| 226 | [extensions/vector_crypto/zvksh_insts.sail:42](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksh_insts.sail#L42) | `VSM3ME_VV` | A | 8 | execute 49940→49857 |
| 227 | [extensions/vector_crypto/zvksh_insts.sail:47](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksh_insts.sail#L47) | `VSM3ME_VV` | A | 8 | execute 50040→49958 |
| 228 | [extensions/vector_crypto/zvksh_insts.sail:88](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksh_insts.sail#L88) | `VSM3C_VI` | B | G8≤4 | execute 50523→50258 |
| 229 | [pmp/pmp_control.sail:118](../../.worktree/pathmerge-ir-20261110-round2/model-source/pmp/pmp_control.sail#L118) | `pmpCheck` | A | sys_pmp_count=16 | pmpCheck 119→45 |
| 230 | [pmp/pmp_control.sail:136](../../.worktree/pathmerge-ir-20261110-round2/model-source/pmp/pmp_control.sail#L136) | `reset_pmp` | A | 64 | reset_pmp 37→15 |
| 231 | [pmp/pmp_regs.sail:138](../../.worktree/pathmerge-ir-20261110-round2/model-source/pmp/pmp_regs.sail#L138) | `pmpWriteCfgReg` | A | 4 | — |
| 232 | [pmp/pmp_regs.sail:146](../../.worktree/pathmerge-ir-20261110-round2/model-source/pmp/pmp_regs.sail#L146) | `pmpWriteCfgReg` | A | 8 | pmpWriteCfgReg 117→37 |
| 233 | [postlude/device_tree.sail:94](../../.worktree/pathmerge-ir-20261110-round2/model-source/postlude/device_tree.sail#L94) | `generate_isa_string` | A | 固定扩展列表长度=101 | — |
| 234 | [postlude/step.sail:275](../../.worktree/pathmerge-ir-20261110-round2/model-source/postlude/step.sail#L275) | `loop` | C | 无有限程序步数界；htif_done | loop 67→10 |
| 235 | [prelude/prelude.sail:211](../../.worktree/pathmerge-ir-20261110-round2/model-source/prelude/prelude.sail#L211) | `reverse_bits` | D（A） | 'n；当前调用宽度≤128 | reverse_bits 41→23 |
| 236 | [sys/vmem_tlb.sail:167](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_tlb.sail#L167) | `flush_TLB` | A | 2^6=64 | flush_TLB 55→25 |
| 237 | [sys/vmem_utils.sail:146](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L146) | `vmem_read_addr` | B | W≤8；n*bytes=width | vmem_read_addr 248→100 |
| 238 | [sys/vmem_utils.sail:197](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L197) | `vmem_write_addr` | B | W≤8；n*bytes=width | vmem_write_addr 269→57 |

除 24 处逐位/逐字节内核外，原语调研还把 VIOTA_M 的扫描（#126）及 MVVCOMPRESS 的主体/尾部（#88/#89）列为纯函数候选。这三处按终止性保留 A/B 主分类，同时标 D 交叉；运算定义与方案直接参见原语报告第 2.2 节。本报告不重复其方案。

D 类内核的名字和位置已在上述 24 行登记；包括 reverse_bits、brev8/rev8、carryless_mul/mulr、count_ones、ORCB、ZIP/UNZIP、XPERM、mask 逻辑/首位扫描、VBREV/VCPOP 的内层，以及 GF(2^128) 两处内层。向量外层仍分别按 A/B 记，不把固定逐位运算称为停机风险。原语接口、编码及语义证明参见并行原语调研。

## 8. 全部递归关系（源码 7 组，IR 6 组）

源码调用图含 926 个函数名（同名 clause 合并），7 个递归强连通组共 15 个函数名；IR 6 组共 14 个。把扩展枚举实参纳入节点后，扩展查询依赖形成有限 DAG；函数名字上的互递归不代表输入状态可使其无限重入。

| 组 / 函数 | Sail 定义与递归调用 | 类别 | 可展开上界及理由 |
| --- | --- | --- | --- |
| hartSupports | `core/extensions.sail:51,216,389–422,446,450`；measure:503–521 | A | measure 最大 2；同函数链最多 3 层。每个节点调用确定的其他扩展，配置只决定布尔结果 |
| currentlyEnabled | `core/extensions.sail:441`；`core/sys_regs.sail:134–146,500`；各扩展的 currentlyEnabled clause；完整定义位置见下表 | A | SCC 的 measure 最大 11，严格下降，最多 12 层；hartSupports 的独立有限调用另计。misa/fcsr 等可改变返回值及短路，但不能提高依赖层级 |
| virtual_memory_supported | `core/sys_regs.sail:145–151` → 四个 Sv* 查询 | A | measure=3，SCC 链最多 4 层；每个 Sv* 只依赖 S→Zicsr |
| is_hstateen_accessible | `extensions/Stateen/stateen_regs.sail:13,16` | A | measure=5，SCC 链最多 6 层；查询 H/Smstateen/Ssstateen |
| is_sstateen_accessible | 同文件:14,17 | A | measure=2，SCC 链最多 3 层；查询 S/Smstateen/Ssstateen |
| get_hstateen | 同文件:103–113 | A | measure=6，SCC 链最多 7 层；调用 is_hstateen_accessible |
| get_sstateen | 同文件:154–165 | A | measure=3，SCC 链最多 4 层；调用 is_sstateen_accessible |
| check_stateen_bit | 同文件:183–194 | A | measure=7，SCC 链最多 8 层；按 Privilege 选择读取，不改递减关系 |
| is_zfinx_enabled_by_stateen | 同文件:196–198 | A | measure=8，SCC 链最多 9 层；调用 check_stateen_bit |
| get_xLPE | `extensions/cfi/zicfilp_regs.sail:9–37` | A | measure=2，SCC 链最多 3 层；仅 User 分支递归查询 S |
| matching_pma_bits_range | `sys/pma.sail:108–114` | B | 地址决定找到哪一项即退出，但列表每次取 rest。当前配置 3 项，最多检查 3 项/调用 4 层；任意配置为 list length+1 |
| check_pma_regions | `postlude/validate_config.sail:201–211` | A | 固定配置列表每次取 rest；当前最多 3 项/调用 4 层，启动校验用途 |
| pt_walk | `sys/vmem.sail:72,128,174` | B | level 非叶时减 1；至多 L=5 层，不重试当前层。当前 satp=0 的 Bare 访问不走此路径 |
| execute 的压缩/别名转调 | `extensions/FD/zcf_insts.sail:19,35,53,71`；`zcd_insts.sail:19,34,51,68`；`extensions/Svinval/svinval_insts.sail:18` | A | 8 个压缩浮点 clause 转为普通 LOAD_FP/STORE_FP，SINVAL_VMA 转为 SFENCE_VMA；这些目标不再如此转调，最多增加 1 层，合计 2 层 execute |
| generate_dts_memories | `postlude/device_tree.sail:102–119` | A | rest 每次缩短；配置 3 项，最多调用 4 层。当前 IR 裁剪掉此函数 |

上表的递归层数是栈深度界，不是所有平级调用数。例如同时检查四种 Sv 模式会发生四次有限查询。用枚举实参展开调用依赖（保守计算所有条件臂）可验证依赖图无环；这里不以粗略指数树界把这些小型配置查询误归 C。所有进入该 SCC 的递归调用均落在固定扩展枚举或上述 helper 之间。

`currentlyEnabled` 有递归边的源码定义如下；其中数据状态只控制短路与返回值。

| 文件 | 有递归依赖的 clause 定义起始行 |
| --- | --- |
| [core/extensions.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/extensions.sail#L441) | 441 |
| [core/sys_regs.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/core/sys_regs.sail#L134) | 134, 135, 137, 139, 140, 141, 142, 143, 500 |
| [extensions/A/zaamo_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/A/zaamo_insts.sail#L10) | 10, 11, 12 |
| [extensions/A/zalrsc_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/A/zalrsc_insts.sail#L9) | 9, 10, 11 |
| [extensions/B/zba_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/B/zba_insts.sail#L10) | 10 |
| [extensions/B/zbb_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/B/zbb_insts.sail#L9) | 9 |
| [extensions/B/zbs_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/B/zbs_insts.sail#L9) | 9 |
| [extensions/C/zcb_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/C/zcb_insts.sail#L9) | 9 |
| [extensions/FD/dext_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/dext_insts.sail#L212) | 212 |
| [extensions/FD/fdext_control.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/fdext_control.sail#L18) | 18, 19, 20 |
| [extensions/FD/fext_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/fext_insts.sail#L28) | 28, 29 |
| [extensions/FD/zcd_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/zcd_insts.sail#L9) | 9 |
| [extensions/FD/zcf_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/zcf_insts.sail#L9) | 9 |
| [extensions/FD/zfa_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/zfa_insts.sail#L9) | 9 |
| [extensions/FD/zfh_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/FD/zfh_insts.sail#L9) | 9, 10 |
| [extensions/H/hext_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/H/hext_insts.sail#L10) | 10 |
| [extensions/I/base_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/I/base_insts.sail#L13) | 13 |
| [extensions/M/mext_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/M/mext_insts.sail#L14) | 14 |
| [extensions/Smcntrpmf/smcntrpmf.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Smcntrpmf/smcntrpmf.sail#L1) | 1 |
| [extensions/Sscofpmf/sscofpmf.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Sscofpmf/sscofpmf.sail#L10) | 10 |
| [extensions/Ssqosid/ssqosid.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Ssqosid/ssqosid.sail#L17) | 17 |
| [extensions/Stateen/stateen_regs.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Stateen/stateen_regs.sail#L9) | 9, 10 |
| [extensions/V/vext_control.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_control.sail#L17) | 17, 18, 19, 20, 21, 23, 25, 26 |
| [extensions/Zicntr/zicntr_control.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zicntr/zicntr_control.sail#L8) | 8 |
| [extensions/Zihpm/zihpm.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zihpm/zihpm.sail#L10) | 10 |
| [extensions/Zvabd/zvabd_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/Zvabd/zvabd_insts.sail#L9) | 9 |
| [extensions/bfloat16/zfbfmin_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zfbfmin_insts.sail#L11) | 11 |
| [extensions/bfloat16/zvfbfmin_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfmin_insts.sail#L9) | 9 |
| [extensions/bfloat16/zvfbfwma_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/bfloat16/zvfbfwma_insts.sail#L9) | 9 |
| [extensions/cfi/zicfilp_regs.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/cfi/zicfilp_regs.sail#L39) | 39 |
| [extensions/vector_crypto/zvbb_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbb_insts.sail#L9) | 9, 10 |
| [extensions/vector_crypto/zvbc_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvbc_insts.sail#L9) | 9 |
| [extensions/vector_crypto/zvkg_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L9) | 9 |
| [extensions/vector_crypto/zvkned_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkned_insts.sail#L9) | 9 |
| [extensions/vector_crypto/zvknhab_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvknhab_insts.sail#L9) | 9, 10 |
| [extensions/vector_crypto/zvksed_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L9) | 9 |
| [extensions/vector_crypto/zvksh_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksh_insts.sail#L9) | 9 |
| [mops/Zcmop/zcmop_insts.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/mops/Zcmop/zcmop_insts.sail#L9) | 9 |
| [sys/vmem_pte.sail](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_pte.sail#L75) | 75, 76, 79 |

## 9. 63 个未确认 clause 的逐项对应

本表列当前配置下的 Sail 循环调用链，不把“源码存在”当成“本次日志证明执行过”。默认 `__isla_use_extra_ops=true`，read_vreg/write_vreg、init_masked_result/carry/cmp、clmul、count_ones 等走其原语入口；其 default 循环仍在第 7 节登记，但不作为本批必经循环。init_masked_source 不受此开关替代，归约和向量 store 仍调用它。

所有 clause 的解码/合法性查询还可能用到第 8 节扩展查询 A 类递归，表中统一省略该重复项。访存链另可能调用 matching_pma_bits_range（B，至多 3 项）和 pt_walk（B，至多 5 层；satp=0 时不进入）；地址、权限和异常可使表内后续调用不发生。

“显式循环”用第 7 节编号精确对应，并给行号和类别；辅助循环列实际函数及编号。没有列出循环，表示该部分没有 Sail 循环，不能据此推断 SMT 简单。

| 状态 | clause | clause 内显式循环 | 辅助函数循环 | 总分类 / 上界 |
| --- | --- | --- | --- | --- |
| timeout | `FVFMATYPE` | #109 1080行 A | 无 | A；N≤128 |
| timeout | `FVFMTYPE` | #119 130行 A | 无 | A；N≤128 |
| timeout | `FVFTYPE` | #108 982行 A | 无 | A；N≤128 |
| timeout | `FVVMATYPE` | #100 149行 A | 无 | A；N≤128 |
| timeout | `FVVMTYPE` | #118 58行 A | 无 | A；N≤128 |
| timeout | `FVVTYPE` | #99 64行 A | 无 | A；N≤128 |
| timeout | `FWFTYPE` | #112 1301行 A | 无 | A；N≤128 |
| timeout | `FWVFMATYPE` | #111 1230行 A | 无 | A；N≤128 |
| timeout | `FWVFTYPE` | #110 1159行 A | 无 | A；N≤128 |
| timeout | `FWVTYPE` | #103 372行 A | 无 | A；N≤128 |
| timeout | `FWVVMATYPE` | #102 301行 A | 无 | A；N≤128 |
| timeout | `FWVVTYPE` | #101 229行 A | 无 | A；N≤128 |
| timeout | `F_BIN_RM_TYPE_D` | 无 | 无 | 无显式循环；符号 softfloat 数值/flags 函数无 Sail 循环 |
| timeout | `MVVCOMPRESS` | #88 2079行 A；#89 2093行 B | 无 | A / B，D交叉；主体N、尾部≤N；两段共≤2N |
| timeout | `MVVTYPE` | #82 1563行 A | 无 | A；N≤128 |
| timeout | `VAESDF` | #213 42行 B | `write_velem_quad` #156 A | A / B；≤8组，写回每组4 |
| timeout | `VFWUNARY0` | #105 563行 A | 无 | A；N≤128 |
| timeout | `VGHSH_VV` | #209 38行 B；#210 48行 D（A） | `brev8` #1 D（A）；`write_velem_quad` #156 A；`reverse_bits` #235 D（A） | A / B / D（A）；≤8组×128；brev8每次16×8，写回4 |
| timeout | `VGMUL_VV` | #211 91行 B；#212 98行 D（A） | `brev8` #1 D（A）；`write_velem_quad` #156 A；`reverse_bits` #235 D（A） | A / B / D（A）；≤8组×128；brev8每次16×8，写回4 |
| timeout | `VICMPTYPE` | #179 766行 A | 无 | A；N≤128 |
| timeout | `VIMSTYPE` | #178 704行 A | 无 | A；N≤128 |
| timeout | `VIMTYPE` | #176 580行 A | 无 | A；N≤128 |
| timeout | `VIOTA_M` | #126 337行 A，D交叉 | 无 | A，D交叉；N≤128 |
| timeout | `VISG` | #78 1312行 A | 无 | A；N≤128 |
| timeout | `VLRETYPE` | 无 | `process_vlre` #147 B；`process_vlre` #148 B；`process_vlre` #149 A；`pmpCheck` #229 A；`vmem_read_addr` #237 B | A / B；总元素≤128；每元素拆分≤8 |
| timeout | `VLSEGFFTYPE` | 无 | `process_vlsegff` #131 A；`process_vlsegff` #132 B；`process_vlsegff` #133 B；`process_vlsegff` #134 B；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_read_addr` #237 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VLSEGTYPE` | 无 | `process_vlseg` #128 A；`process_vlseg` #129 B；`process_vlseg` #130 B；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_read_addr` #237 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VLSSEGTYPE` | 无 | `process_vlsseg` #137 A；`process_vlsseg` #138 B；`process_vlsseg` #139 B；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_read_addr` #237 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VLXSEGTYPE` | 无 | `process_vlxseg` #142 A；`process_vlxseg` #143 B；`process_vlxseg` #144 B；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_read_addr` #237 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VSM4K_VI` | #223 37行 B | `write_velem_quad_vec` #158 A | A / B；≤8组，写回每组4 |
| timeout | `VSRETYPE` | 无 | `process_vsre` #150 B；`process_vsre` #151 B；`process_vsre` #152 A；`pmpCheck` #229 A；`vmem_write_addr` #238 B | A / B；总元素≤128；每元素拆分≤8 |
| timeout | `VSSEGTYPE` | 无 | `process_vsseg` #135 A；`process_vsseg` #136 B；`init_masked_source` #161 A；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_write_addr` #238 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VSSSEGTYPE` | 无 | `process_vssseg` #140 A；`process_vssseg` #141 B；`init_masked_source` #161 A；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_write_addr` #238 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VSXSEGTYPE` | 无 | `process_vsxseg` #145 A；`process_vsxseg` #146 B；`init_masked_source` #161 A；`read_vreg_seg` #164 B；`read_vreg_seg` #165 A；`read_vreg_seg` #166 B；`pmpCheck` #229 A；`vmem_write_addr` #238 B | A / B；N×F≤128×8=1024；每元素拆分≤8 |
| timeout | `VVCMPTYPE` | #171 247行 A | 无 | A；N≤128 |
| timeout | `VVMSTYPE` | #170 183行 A | 无 | A；N≤128 |
| timeout | `VVMTYPE` | #168 54行 A | 无 | A；N≤128 |
| timeout | `VVTYPE` | #15 97行 A；#16 100行 A；#17 103行 A；#18 106行 A；#19 109行 A；#20 112行 A；#21 116行 A；#22 120行 A；#23 126行 A；#24 130行 A；#25 138行 A；#26 142行 A；#27 146行 A；#28 151行 A；#29 157行 A；#30 164行 A；#31 168行 A；#32 172行 A；#33 176行 A；#34 180行 A；#35 189行 A | 无 | A；N≤128 |
| timeout | `VXCMPTYPE` | #175 506行 A | 无 | A；N≤128 |
| timeout | `VXMSTYPE` | #174 442行 A | 无 | A；N≤128 |
| timeout | `VXMTYPE` | #172 316行 A | 无 | A；N≤128 |
| timeout | `VXTYPE` | #39 535行 A；#40 538行 A；#41 541行 A；#42 544行 A；#43 547行 A；#44 550行 A；#45 553行 A；#46 557行 A；#47 561行 A；#48 567行 A；#49 571行 A；#50 579行 A；#51 583行 A；#52 587行 A；#53 592行 A；#54 598行 A；#55 605行 A；#56 609行 A；#57 613行 A；#58 617行 A | 无 | A；N≤128 |
| timeout | `WMVVTYPE` | #86 1910行 A | 无 | A；N≤128 |
| timeout | `WMVXTYPE` | #94 2521行 A | 无 | A；N≤128 |
| timeout | `WVVTYPE` | #84 1760行 A | 无 | A；N≤128 |
| timeout | `WVXTYPE` | #92 2371行 A | 无 | A；N≤128 |
| timeout | `ZVKSM4RTYPE` | #224 100行 B | `write_velem_quad_vec` #158 A | A / B；≤8组，写回每组4 |
| interrupted | `RFVVTYPE` | #116 59行 A | `init_masked_source` #161 A | A；N≤128 |
| interrupted | `RIVVTYPE` | #154 57行 A | `init_masked_source` #161 A | A；N≤128 |
| interrupted | `RMVVTYPE` | #155 124行 A | `init_masked_source` #161 A | A；N≤128 |
| interrupted | `VAESDM` | #214 100行 B | `write_velem_quad` #156 A | A / B；≤8组，写回每组4 |
| interrupted | `VAESEF` | #215 159行 B | `write_velem_quad` #156 A | A / B；≤8组，写回每组4 |
| interrupted | `VAESEM` | #216 217行 B | `write_velem_quad` #156 A | A / B；≤8组，写回每组4 |
| interrupted | `VBREV_V` | #189 129行 A；#190 132行 D（A） | 无 | A / D（A）；N≤128×SEW≤64 |
| interrupted | `VCPOP_M` | #121 112行 D（A） | 无 | D（A）；128位扫描 |
| interrupted | `VFNCVTBF16_F_F_W` | #183 48行 A | 无 | A；N≤128 |
| interrupted | `VFNUNARY0` | #106 698行 A | 无 | A；N≤128 |
| interrupted | `VFUNARY0` | #104 438行 A | 无 | A；N≤128 |
| interrupted | `VFUNARY1` | #107 838行 A | 无 | A；N≤128 |
| interrupted | `VFWCVTBF16_F_F_V` | #184 101行 A | 无 | A；N≤128 |
| interrupted | `VFWMACCBF16_VF` | #186 104行 A | 无 | A；N≤128 |
| interrupted | `VFWMACCBF16_VV` | #185 50行 A | 无 | A；N≤128 |
| error | `RFWVVTYPE` | #117 138行 A | `init_masked_source` #161 A | A；N≤128 |

VIMTYPE/VIOTA_M 的进位或前缀计数依赖数据，但 for 的终点仍是 N；VISG 的 gather 索引依赖数据，但遍历结果元素的次数仍是 N。RIVVTYPE/RMVVTYPE/RFVVTYPE/RFWVVTYPE 的归约值也依赖数据，其循环仍固定扫描 num_elem_vs。取消的 15 项在此仅获静态分类，未据此新增运行确认。

## 10. 运行记录里的 HasBackEdge：58 个不同位置

读取主 results.jsonl 中截至第77轮、本 63 项的最新记录（排除调查期间新增的 round78），并扫描各自 client console 的全部 ARM_UNSUPPORTED_SNAPSHOT，再与记录内最后快照合并去重。得到 44 个 clause、64 条 clause—位置对应，共 58 个不同位置；它们均来自旧 vstart-domain 超时。round9 的 MVVTYPE/VAESDF 无该拒绝。下表完整列出本范围内现有快照暴露的位置，不能保证日志 top 列表之外从未存在其他位置；源码/IR 的全量循环不依赖这个采样清单。

候选分支可能在循环前的非法检查上：如 FVVTYPE 的 branch_pc=25160 在 42 行，真正 foreach 在 64 行。这是候选区域穿过后续循环，不是 42 行自己有一个循环。target_pc 是拒绝来源 PC，也不是第 7 节的回跳目标。

| clause | 候选 function:branch_pc | 拒绝 target_pc | Sail 报告位置 | 区域涉及的循环类别 |
| --- | --- | ---: | --- | --- |
| `FVFMATYPE` | `execute:29959` | 29959 | [extensions/V/vext_fp_insts.sail 1059:2 - 1062:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1059) | A |
| `FVFMTYPE` | `execute:37095` | 37095 | [extensions/V/vext_fp_vm_insts.sail 110:2 - 112:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_vm_insts.sail#L110) | A |
| `FVFTYPE` | `execute:29465` | 29465 | [extensions/V/vext_fp_insts.sail 960:2 - 964:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L960) | A |
| `FVVMATYPE` | `execute:25637` | 25637 | [extensions/V/vext_fp_insts.sail 127:2 - 131:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L127) | A |
| `FVVMTYPE` | `execute:36879` | 36879 | [extensions/V/vext_fp_vm_insts.sail 37:2 - 40:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_vm_insts.sail#L37) | A |
| `FVVTYPE` | `execute:25160` | 25160 | [extensions/V/vext_fp_insts.sail 42:2 - 46:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L42) | A |
| `FWFTYPE` | `execute:30789` | 30789 | [extensions/V/vext_fp_insts.sail 1278:2 - 1281:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1278) | A |
| `FWVFMATYPE` | `execute:30501` | 30501 | [extensions/V/vext_fp_insts.sail 1208:2 - 1210:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1208) | A |
| `FWVFTYPE` | `execute:30249` | 30249 | [extensions/V/vext_fp_insts.sail 1137:2 - 1139:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L1137) | A |
| `FWVTYPE` | `execute:26555` | 26555 | [extensions/V/vext_fp_insts.sail 349:2 - 352:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L349) | A |
| `FWVVMATYPE` | `execute:26249` | 26249 | [extensions/V/vext_fp_insts.sail 278:2 - 281:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L278) | A |
| `FWVVTYPE` | `execute:25972` | 25972 | [extensions/V/vext_fp_insts.sail 206:2 - 209:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L206) | A |
| `MVVCOMPRESS` | `execute:22665` | 22665 | [extensions/V/vext_arith_insts.sail 2061:2 - 2067:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2061) | A / B |
| `VFWUNARY0` | `execute:27427` | 27427 | [extensions/V/vext_fp_insts.sail 542:2 - 544:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L542) | A |
| `VFWUNARY0` | `execute:27547` | 27547 | [extensions/V/vext_fp_insts.sail 564:4 - 630:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_fp_insts.sail#L564) | A |
| `VGHSH_VV` | `execute:45380` | 45380 | [extensions/vector_crypto/zvkg_insts.sail 23:2 - 26:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L23) | A / B / D（A） |
| `VGHSH_VV` | `execute:45464` | 45464 | [extensions/vector_crypto/zvkg_insts.sail 38:2 - 57:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L38) | A / B / D（A） |
| `VGMUL_VV` | `execute:45687` | 45687 | [extensions/vector_crypto/zvkg_insts.sail 78:2 - 80:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L78) | A / B / D（A） |
| `VGMUL_VV` | `execute:45763` | 45763 | [extensions/vector_crypto/zvkg_insts.sail 91:2 - 107:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvkg_insts.sail#L91) | A / B / D（A） |
| `VICMPTYPE` | `execute:36634` | 36634 | [extensions/V/vext_vm_insts.sail 749:2 - 750:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L749) | A |
| `VIMSTYPE` | `execute:36410` | 36410 | [extensions/V/vext_vm_insts.sail 682:2 - 685:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L682) | A |
| `VIMTYPE` | `execute:36004` | 36004 | [extensions/V/vext_vm_insts.sail 563:2 - 564:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L563) | A |
| `VIOTA_M` | `execute:33717` | 33717 | [extensions/V/vext_mask_insts.sail 317:2 - 321:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mask_insts.sail#L317) | A |
| `VISG` | `execute:19207` | 19207 | [extensions/V/vext_arith_insts.sail 1292:2 - 1296:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1292) | A |
| `VLRETYPE` | `process_vlre:9` | 9 | [extensions/V/vext_mem_insts.sail 524:2 - 527:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L524) | A / B |
| `VLRETYPE` | `process_vlre:33` | 33 | [extensions/V/vext_mem_insts.sail 532:2 - 543:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L532) | A / B |
| `VLRETYPE` | `process_vlre:51` | 51 | [extensions/V/vext_mem_insts.sail 533:4 - 541:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L533) | A / B |
| `VLRETYPE` | `process_vlre:142` | 142 | [extensions/V/vext_mem_insts.sail 545:2 - 555:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L545) | A / B |
| `VLRETYPE` | `vmem_read_addr:6` | 6 | [sys/vmem_utils.sail 131:4 - 132:65](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L131) | B |
| `VLSEGFFTYPE` | `process_vlsegff:121` | 121 | [extensions/V/vext_mem_insts.sail 155:6 - 161:7](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L155) | A / B |
| `VLSEGFFTYPE` | `process_vlsegff:233` | 233 | [extensions/V/vext_mem_insts.sail 134:6 - 152:7](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L134) | A / B |
| `VLSEGFFTYPE` | `vmem_read_addr:6` | 6 | [sys/vmem_utils.sail 131:4 - 132:65](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L131) | B |
| `VLSEGTYPE` | `process_vlseg:110` | 110 | [extensions/V/vext_mem_insts.sail 67:4 - 81:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L67) | A / B |
| `VLSEGTYPE` | `vmem_read_addr:6` | 6 | [sys/vmem_utils.sail 131:4 - 132:65](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L131) | B |
| `VLSSEGTYPE` | `process_vlsseg:132` | 132 | [extensions/V/vext_mem_insts.sail 274:4 - 288:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L274) | A / B |
| `VLSSEGTYPE` | `vmem_read_addr:6` | 6 | [sys/vmem_utils.sail 131:4 - 132:65](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L131) | B |
| `VLXSEGTYPE` | `process_vlxseg:136` | 136 | [extensions/V/vext_mem_insts.sail 405:4 - 419:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L405) | A / B |
| `VLXSEGTYPE` | `vmem_read_addr:6` | 6 | [sys/vmem_utils.sail 131:4 - 132:65](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L131) | B |
| `VSM4K_VI` | `execute:47682` | 47682 | [extensions/vector_crypto/zvksed_insts.sail 23:2 - 25:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L23) | A / B |
| `VSM4K_VI` | `execute:47768` | 47768 | [extensions/vector_crypto/zvksed_insts.sail 37:2 - 61:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L37) | A / B |
| `VSRETYPE` | `process_vsre:9` | 9 | [extensions/V/vext_mem_insts.sail 585:2 - 588:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L585) | A / B |
| `VSRETYPE` | `process_vsre:33` | 33 | [extensions/V/vext_mem_insts.sail 593:2 - 607:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L593) | A / B |
| `VSRETYPE` | `process_vsre:51` | 51 | [extensions/V/vext_mem_insts.sail 594:4 - 605:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L594) | A / B |
| `VSRETYPE` | `process_vsre:164` | 164 | [extensions/V/vext_mem_insts.sail 609:2 - 621:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L609) | A / B |
| `VSSEGTYPE` | `process_vsseg:76` | 76 | [extensions/V/vext_mem_insts.sail 211:4 - 223:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L211) | A / B |
| `VSSEGTYPE` | `vmem_write_addr:5` | 5 | [sys/vmem_utils.sail 183:2 - 184:63](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L183) | B |
| `VSSSEGTYPE` | `process_vssseg:86` | 86 | [extensions/V/vext_mem_insts.sail 338:4 - 350:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L338) | A / B |
| `VSSSEGTYPE` | `vmem_write_addr:5` | 5 | [sys/vmem_utils.sail 183:2 - 184:63](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L183) | B |
| `VSXSEGTYPE` | `process_vsxseg:90` | 90 | [extensions/V/vext_mem_insts.sail 473:4 - 485:5](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_mem_insts.sail#L473) | A / B |
| `VSXSEGTYPE` | `vmem_write_addr:5` | 5 | [sys/vmem_utils.sail 183:2 - 184:63](../../.worktree/pathmerge-ir-20261110-round2/model-source/sys/vmem_utils.sail#L183) | B |
| `VVCMPTYPE` | `execute:34799` | 34799 | [extensions/V/vext_vm_insts.sail 228:2 - 231:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L228) | A |
| `VVMSTYPE` | `execute:34526` | 34526 | [extensions/V/vext_vm_insts.sail 160:2 - 164:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L160) | A |
| `VVMTYPE` | `execute:34049` | 34049 | [extensions/V/vext_vm_insts.sail 35:2 - 38:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L35) | A |
| `VVTYPE` | `execute:11708` | 11708 | [extensions/V/vext_arith_insts.sail 70:2 - 74:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L70) | A |
| `VXCMPTYPE` | `execute:35738` | 35738 | [extensions/V/vext_vm_insts.sail 489:2 - 490:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L489) | A |
| `VXMSTYPE` | `execute:35486` | 35486 | [extensions/V/vext_vm_insts.sail 420:2 - 423:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L420) | A |
| `VXMTYPE` | `execute:35051` | 35051 | [extensions/V/vext_vm_insts.sail 299:2 - 300:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_vm_insts.sail#L299) | A |
| `VXTYPE` | `execute:14623` | 14623 | [extensions/V/vext_arith_insts.sail 515:2 - 518:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L515) | A |
| `WMVVTYPE` | `execute:21929` | 21929 | [extensions/V/vext_arith_insts.sail 1885:2 - 1888:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1885) | A |
| `WMVXTYPE` | `execute:24645` | 24645 | [extensions/V/vext_arith_insts.sail 2497:2 - 2499:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2497) | A |
| `WVVTYPE` | `execute:21180` | 21180 | [extensions/V/vext_arith_insts.sail 1735:2 - 1738:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L1735) | A |
| `WVXTYPE` | `execute:23959` | 23959 | [extensions/V/vext_arith_insts.sail 2347:2 - 2349:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/V/vext_arith_insts.sail#L2347) | A |
| `ZVKSM4RTYPE` | `execute:48121` | 48121 | [extensions/vector_crypto/zvksed_insts.sail 87:2 - 89:35](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L87) | A / B |
| `ZVKSM4RTYPE` | `execute:48197` | 48197 | [extensions/vector_crypto/zvksed_insts.sail 100:2 - 128:3](../../.worktree/pathmerge-ir-20261110-round2/model-source/extensions/vector_crypto/zvksed_insts.sail#L100) | A / B |

第77轮汇总取 MERGE 快照，has_back_edge 合计 7445；截至该轮的 ARM 位置快照合计 7441。两个统计独立加锁、分别采样（`executor/stats.rs:125–137,198–218`），不是同一原子快照，不将差额 4 擅自补到某个位置。上表覆盖了 ARM 快照暴露的全部 58 个位置。重复次数不是循环轮数，也不是路径数。

MVVCOMPRESS、VGHSH/VGMUL 的某个外部 guard 区域同时覆盖 A/B 或 B/D；表内保留组合分类，没有把候选 guard 强行算成一种新循环。memory helper 的 guard 同理：第 131 行非对齐检查被拒，是区域覆盖到第 146 行的有限 repeat。

本清单解释已有拒绝位置及其有限性，不能证明这些拒绝就是整项超时的唯一原因。当前 round9 是否使另外 45 项完成，仍待按原验收方式复跑；本次没有启动复跑。

## 11. 面向后续工作的建议

- 对 A：允许按 SEW/LMUL 有限枚举展开；保留 mask、异常、flags、寄存器写回及归约顺序。不要因合并器报回边，给指令再加执行次数限制。
- 对 B：优先让已有架构上界可见。crypto 可固定遍历配置最大元素组，再用原区间条件保护整个组的所有副作用；压缩尾部可固定扫描 N 槽并以原 vd_idx 条件保护。对 whole-register 和 misaligned，保留原元素/字段访问顺序、首次异常及部分完成状态。这里只提等价改写方向，不宣称实施或提速。
- 对 D：交原语调研，只对确定运算做等价替换；不把“循环固定”当作逐位编码高效的证明。当前已有 extra_ops 接口的循环需先看开关，避免重复优化实际未走的 default。
- 对 C：顶层程序循环采用有明确分析范围的 K 步驱动。若未来在单指令调用链找到新的 C 类，必须先确认它是否属于标准规定的等待/重试；不能任意加界后声称标准行为不变。
- 对本批：RFWVVTYPE 优先分析既有 flags 查询公式及调用形态；其循环终止性已能给界。45 项旧超时与 round9 两项超时分别对待，合并拒绝、SMT 单查询超时和整项外限分别记录。

## 12. 复核与限制

已完成静态核对：238 处源码循环全部有分类及上界；228 条 IR 后向跳转全部对应源码；10 处差异逐项说明；源码/IR 递归组分别覆盖 7/6 组；63 个目标与 round77 集合逐项一致；HasBackEdge 快照位置去重覆盖 44 项/58 个位置。未调用运行器、未执行 SMT 重放、未做性能实验。

本报告给出当前模型与配置下的终止性依据。它不是对 Sail 全语言的形式化终止性证明，也不保证有限循环在给定 SMT 时间/RSS 内完成。任意未来模型、合法配置或输入域变化，应重新核对对应上界及行为，不凭文件身份整体作废旧结果。

清点数可在仓库根目录用下面的只读命令复核。它仅重现词法/IR 清点；A/B/C/D 及递归实参的判断仍以本报告的源码依据为准。

```sh
python3 - <<'PY'
from pathlib import Path
import collections, re
root = Path('.worktree/pathmerge-ir-20261110-round2')
counts = collections.Counter()
for path in (root / 'model-source').rglob('*.sail'):
    text = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"',
                  lambda m: '\n' * m[0].count('\n'), path.read_text(), flags=re.S)
    for line in text.splitlines():
        if not line.startswith('termination_measure'):
            counts.update(re.findall(r'\b(foreach|repeat|while)\b', line))
ir = (root / 'rv64d.ir').read_text()
funcs = list(re.finditer(r'^fn (\w+)\([^\n]*\) \{\n(.*?)^\}', ir, re.M | re.S))
backs = sum(1 for f in funcs for pc, line in enumerate(f[2].splitlines())
            if (m := re.search(r'\bgoto (\d+)', line)) and int(m[1]) <= pc)
print(dict(counts), 'IR函数', len(funcs), 'IR后向跳转', backs)
PY
```

本次输出为 `foreach=235, repeat=2, while=1；IR函数=2056；IR后向跳转=228`。另外已在 IR 调用图上检查 `zexecute` 的 1080 个传递可达函数，确认其中不含 `zloop`。
