# 香山平台参数与 Sail 建模事实调查（2026-11-15，Codex 只读调查，Claude 落盘）

> 香山 3f20ac89e（511ca530d＋页表异常优先级修复），MinimalConfig 单核；Sail-RISC-V 12ce9bba；Isla 4c3557c4。仅静态源码结论，无动态验证。

结论：**香山的平台参数可以部分对齐，但 TLB 不能靠几个 Sail 配置项对齐。** Sail 的 CLINT 是实际设备模型，关闭 Isla 的零区域不会关闭它；`vl/vtype` 的合法关系是从复位执行指令时保持的不变量，直接符号初态需要显式保留；当前 `mstatus` 的约束确实不止 MPP，部分 CSR 配置还把 UXL 的位置写错了。

已完成只读调查，未修改文件、未运行 cargo/isarch/构建、未提交 Git。以下结论来自当前源码及已有构建产物，不是新增动态验证。

为缩短引用，以下路径缩写均相对仓库根目录：

- `X`＝`difftest-xiangshan/xiangshan`
- `XS`＝`X/src/main/scala`
- `CSR`＝`XS/xiangshan/backend/fu/NewCSR`
- `MMU`＝`XS/xiangshan/cache/mmu`
- `S`＝`sail-riscv/model`
- `I`＝`isla`

**A．香山参数与当前配置**

调查版本为香山 `3f20ac89e9310aa36a4cbc29160bdf6f1a878671`，即 `511ca530d` 加页表异常优先级修复；Sail-RISC-V 当前为 `12ce9bba`，Isla 为 `4c3557c4`。已有构建命令明确使用 **MinimalConfig、单核**，见 `difftest-xiangshan/work/xs-build-20261112-6-fixed.log:4`。参考模型为 `X/ready-to-run/riscv64-nemu-interpreter-so`，既有受测记录见 `agents/rust_testcase_20261112/campaign-20261112/report.md:115`。

| 项目 | 香山实际取值／行为 | 来源 |
|---|---|---|
| XLEN | 64 | `XS/top/Configs.scala:71` |
| PAddrBits | **48**；PTE 编码中的最大物理地址位宽 56 不能当作实际 PAddrBits | `XS/system/SoC.scala:57`；`XS/xiangshan/Parameters.scala:64` |
| 虚拟地址 | 普通地址翻译支持 Sv39、Sv48；开启 H 后，内部 `VAddrBits` 取 **50**，以容纳 Sv48x4 客体物理地址 | `XS/xiangshan/Parameters.scala:65`、`:684` |
| 页表模式 | SATP：Bare/Sv39/Sv48；HGATP：Bare/Sv39x4/Sv48x4；不支持 Sv57/Sv57x4 | `CSR/CSRDefines.scala:165`、`:176` |
| ASID／VMID | **16／14 位** | `CSR/NewCSR.scala:28`、`:34` |
| H 扩展 | **支持**，参数和 misa.H 均开启；当前 Sail 的 `hartSupports(Ext_H)` 固定返回 false | `XS/xiangshan/Parameters.scala:60`；`CSR/MachineLevel.scala:681`；`S/core/extensions.sail:71` |
| Svnapot | 支持 **64 KiB NAPOT 页**；其他 NAPOT 编码及超页层级的 N 位受到合法性检查 | `MMU/MMUBundle.scala:780` |
| Svpbmt | 已实现；`menvcfg.PBMTE` 可写、复位为 0，因此“实现支持”和“运行时已开启”要区分 | `CSR/MachineLevel.scala:782`；`MMU/MMUBundle.scala:784` |
| Svinval | 已实现，SINVAL_VMA 使用 sfence 操作；另有 HINVAL 分发 | `XS/xiangshan/backend/vector/Decoder/Uop/ScalaUopTable.scala:696` |
| Sstc | 已开启；`EXT_SSTC=true`，menvcfg.STCE 复位为 1 | `CSR/NewCSR.scala:66`；`CSR/MachineLevel.scala:778` |
| Smcntrpmf | 已实现，包含 mcyclecfg/minstretcfg 和计数过滤逻辑 | `CSR/MachineLevel.scala:413`、`:423`、`:945` |
| Zicbom／Zicboz | 已实现 clean/flush/inval/zero；envcfg 中有相应控制字段 | `XS/xiangshan/backend/vector/Decoder/Uop/ScalaUopTable.scala:587`；`CSR/CSRBundles.scala:75` |
| VLEN／ELEN | **128／64** | `XS/xiangshan/Parameters.scala:53` |
| vl／vstart 位宽 | vl 为 **8 位**，容纳 0…128；vstart 为 **7 位**，可写 0…127 | `CSR/NewCSR.scala:51`；`CSR/Unprivileged.scala:60`、`:113` |
| 向量设置行为 | 正常 `vl=min(AVL,VLMAX)`；非法 vtype 输出 vill、vl=0，其余 vtype 字段清零 | `XS/xiangshan/backend/fu/Vsetu.scala:97`、`:122` |
| misa | **`0x80000000003411af`**；置位扩展为 A/B/C/D/F/H/I/M/S/U/V，MXL=2；这些字段只读 | `CSR/MachineLevel.scala:672` |
| mstatus.SXL／UXL | `[35:34]`／`[33:32]`，均只读为 `10` | `CSR/MachineLevel.scala:588`；`CSR/CSRDefines.scala:152` |
| mstatus.MPP | 合法编码 U=`00`、S=`01`、M=`11`；已有构建 RTL 对写入 `10` 保持原值 | `CSR/CSRDefines.scala:278`；`X/build/rtl/MStatusModule.sv:249` |
| mvendorid | **`0x86f`**＝`16<<7 \| 0x6f` | `CSR/MachineLevel.scala:795` |
| marchid／mimpid | **25／0** | `CSR/MachineLevel.scala:440`、`:444` |
| mhartid | 来自 hartid 输入；此单核配置 hart 号为 **0** | `XS/top/Configs.scala:76`；`CSR/MachineLevel.scala:449` |
| mconfigptr | 当前构建为 **0** | `X/build/rtl/MconfigptrModule.sv:6` |
| 复位 PC | 核本身接收 reset_vector 输入；**SimTop 接为 `0x10000000`**，不能与程序 DRAM 入口 `0x80000000` 混为一谈 | `X/src/test/scala/top/SimTop.scala:143`；`XS/top/Top.scala:490` |

**PMP 与 PMA 是两套独立机制，不能把条目数相加交给 Sail。**

| 项目 | 香山 | Sail 对应及限制 |
|---|---|---|
| PMP 数量 | 名义空间 64，**有效条目 32**；高位地址条目只读零 | `XS/xiangshan/PMParameters.scala:30`；`CSR/CSRPMP.scala:43` |
| Sail PMP 对应 | 可用 **`memory.pmp.count=64`、`usable_count=32`** 逼近该布局；不能直接设 count=32，因为其允许值只有 0/16/64 | `S/pmp/pmp_regs.sail:11` |
| PMP 粒度 | 香山 **4 KiB**；换成 Sail 的 G 参数为 **10** | `XS/xiangshan/PMParameters.scala:35`；`S/pmp/pmp_regs.sail:19` |
| PMP 模式 | 香山不支持 NA4，配置写入 NA4 会改成 NAPOT | `CSR/CSRPMP.scala:39` |
| PMP 地址位宽 | 香山地址 CSR 有效编码宽度为 46 位；Sail RV64 写入保留低 54 位，仍有差异 | `CSR/NewCSR.scala:53`、`:61`；`S/pmp/pmp_regs.sail:154` |
| PMA 数量 | `NumPMA=64`，**有效条目 32** | `XS/xiangshan/PMParameters.scala:31` |
| Sail PMA 对应 | 使用独立的 `pma_regions` 列表；没有“把 PMA 条目数写进 sys_pmp_count”的对应关系 | `S/sys/pma.sail:94`、`:146`；`I/isla-lib/src/config.rs:844` |
| PMA 属性 | 香山有 R/W/X、cacheable、atomic 等属性；Sail 当前 PMA 尚未完整实现 AMO 支持类型的区分 | `XS/xiangshan/backend/fu/PMA.scala:42`；`S/sys/pma.sail:83`；`S/sys/mem.sail:104` |

香山 PMA 初始化先反转条目再按优先级匹配，不能把 `PMAConfigEntry(base_addr, a=1)` 的地址直接理解为该属性区间的下界。根据 TOR 边界整理后的地图如下，均为左闭右开：

| 地址区间 | R/W/X | 可缓存 | 支持 atomic |
|---|---|---|---|
| `[0, 0x10000000)` | RW（不可执行；2026-11-15 修订，原写全否有误） | 否 | 否 |
| `[0x10000000, 0x20000000)` | RWX | 否 | 否 |
| `[0x20000000, 0x38020000)` | RW | 否 | 否 |
| `[0x38020000, 0x38021000)` | RWX | 否 | 否 |
| `[0x38021000, 0x39002000)` | RW | 否 | 否 |
| `[0x39002000, 0x3a000000)` | 全否 | 否 | 否 |
| `[0x3a000000, 0x80000000)` | RW | 否 | 否 |
| **`[0x80000000, 0x80000000000)`** | **RWX** | **是** | **是** |
| `[0x80000000000, 2^48)` | 全否 | 否 | 否 |

其中合并了属性完全相同的相邻区间。原始边界和属性见 `XS/system/SoC.scala:59`，反转规则见 `CSR/CSRPMA.scala:82`，优先匹配见 `XS/xiangshan/backend/fu/PMA.scala:241`。**PMA 允许访问不代表那个地址一定接了实际设备**；SimMMIO 对未映射地址另接错误设备，见 `X/src/test/scala/top/SimMMIO.scala:72`、`:98`。

下面“当前配置”明确指 `I/configs/riscv64_difftest.toml`；FD 配置相同项另见该目录的 `riscv64_difftest_fd.toml:69`。

| 平台项 | 香山值 | 当前配置值 | 是否一致 |
|---|---|---|---|
| PMP | 64 个名义位置、32 个有效条目，启用 | `sys_pmp_count=0`、`plat_enable_pmp=false`，`:78` | **否** |
| PMP 粒度 | 4 KiB，Sail G=10 | 通用 TOML 未指定 | 未对齐 |
| PMA 地图 | 上表 | 通用 TOML 未配置 `pma_regions`，继承 IR 默认地图 | **未建立一致性** |
| 实际物理地址宽度 | 48 | Sail RV64 物理地址容器固定 64 位 | **否**；见 `S/core/xlen.sail:19` |
| ASID | 16 | Sail RV64 固定 16 | 是；`S/core/xlen.sail:26` |
| 页表模式 | Bare/Sv39/Sv48，另有 H 两阶段 | Sail 还可支持 Sv57；H 不支持 | **否** |
| `plat_clint_base` | **`0x38000000`** | `0x02000000`，`:88` | **否** |
| `plat_clint_size` | **`0x10000`** | `0xc0000`，`:89` | **否** |
| `plat_enable_dirty_update` | 软件处理 A/D 缺页 | false，`:80` | **是** |
| `plat_enable_misaligned_access` | 普通 load/store 硬件支持；并非所有访问类别都支持 | false，`:81`，另有 `__isla_always_aligned=true`，`:62` | **否** |
| writable_misa | false，misa 字段只读 | true，`:75` | **否** |
| writable_fiom | FIOM 只读零 | true，`:74` | **否**；香山见 `CSR/CSRBundles.scala:80` |
| misa 值 | `0x80000000003411af` | `0x800000000034112f`，`:55` | **否，缺 H 位** |
| VLEN／ELEN | 128／64 | 当前联合约束按 128／64 编写，`:175` | 约束一致；具体任务仍须使用对应 IR |
| vstart 合法范围 | 0…127 | 0…127，`:204` | 是 |
| DRAM 平台范围 | `[0x80000000,0x80000000000)` | RAM base=`0x80000000`、size=`0x4000000`，`:84` | 基址相同，范围不同；不能用这两个旧参数替代 PMA 地图 |
| 复位地址 | SimTop=`0x10000000` | TOML 未设；Sail `pc_reset_address` 初始化 0 | **否**；`S/sys/sys_control.sail:362` |
| TLB | 见 C | Sail 固定 64 槽，初始为空 | **结构不同** |

香山非对齐支持开关来源为 `XS/xiangshan/Parameters.scala:197`。Sail 的非对齐总开关与各 PMA 区间的非对齐行为仍是两层检查，不能只打开总开关就声称完全一致。

**CLINT／PLIC 的位置及 difftest 行为**

| 问题 | 结论与来源 |
|---|---|
| CLINT 地址 | 当前 SoC 的 TIMER 位于 **`[0x38000000,0x38010000)`**；msip 偏移 0、mtimecmp 偏移 `0x4000`、mtime 偏移 `0xbff8`。见 `XS/system/SoC.scala:75`；`XS/device/TIMER.scala:33` |
| CLINT 在哪里 | 当前 `UsePrivateClint=false`。TIMER 在 SoC 的 MemMisc 中实例化，经总线访问并向核提供中断；**不是 XSCore 内的 MMIO 寄存器组**。见 `XS/system/SoC.scala:130`、`:483`；`XS/top/Top.scala:202` |
| PLIC 地址 | **`[0x3c000000,0x40000000)`**，核外 SoC 外设。见 `XS/system/SoC.scala:78`、`:462`；大小公式见 `X/rocket-chip/src/main/scala/devices/tilelink/Plic.scala:38` |
| DUT 怎样标记跳过 | `isSkipDiff = isMMIO \|\| isNCIO \|\| isPerfCnt`；提交时送到 `DiffInstrCommit.skip`。见 `XS/xiangshan/backend/Bundles.scala:1461`；`XS/xiangshan/backend/rob/Rob.scala:2247` |
| NEMU 怎样处理本次 MMIO 提交 | difftest 收到 skip 后调用 `skip_one`，**不走普通的 `ref_exec(1)`**。推进参考 PC，并同步 DUT 的目的寄存器结果。见 `X/difftest/src/test/csrc/difftest/checkers/instructions.cpp:152`；`…/refproxy.h:299` |
| 能否据此验证 CLINT 设备正确性 | **不能。** 这条链路主要避免参考设备状态与 DUT 设备状态不同导致误报，不构成独立的 CLINT 结果比较 |
| bundled NEMU 内部设备地图 | **未查清。** 本地使用预编译 `.so`，此次已确认调用侧跳过行为，没有把其他版本 NEMU 的设备实现当作该二进制的事实 |
| 旧 Sail CLINT 地址 `0x02000000` 在香山上如何处理 | 它落在香山上述 PMA 的禁止区间，不能当作当前香山 TIMER 的别名；不能概括为“所有访问都会成功后被 skip” |

**B．Sail 建模事实**

**1．CLINT 确实有专门语义。**

访问必须完整落在 CLINT 区间内，才被 `within_clint` 接纳；通过物理权限检查后，读写转入 `clint_load/clint_store`。它们读写 `mip.MSI`、`mtimecmp`、`mtime`，而不是普通内存；没有实现的偏移或访问宽度会产生 access fault。

来源：`S/sys/platform.sail:23`、`:73`、`:142`、`:332`；`S/sys/mem.sail:202`、`:264`。

| 配置动作 | 实际效果 |
|---|---|
| 只设 `clint_enabled=false` | 仅取消 Isla 默认添加的 `[0x02000000,0x020c0000)` 零区域；**Sail CLINT 仍启用**。见 `I/src/isarch/memory_builder.rs:31`、`:52`、`:216` |
| 取消 Sail 的 CLINT MMIO 分支 | 最小方式是把 **`plat_clint_size` 设为 0**；在 Isla 中同时设 `clint_enabled=false`，避免保留无用途的零区域 |
| 访问原 CLINT 地址会怎样 | 继续接受 PMA/PMP 检查；若权限允许，则走普通 RAM 后端；若 PMA 无匹配区间或拒绝权限，则产生 access fault。**不会仅因 CLINT size=0 自动变成异常** |
| 是否同时停止定时器／中断更新 | **不会。** `tick_clock` 仍增加 mtime 并调用 `clint_dispatch`，见 `S/sys/platform.sail:205`。此次未找到一个配置项能关闭全部这类行为 |

对应最小配置形式为：

```toml
# 顶层
clint_enabled = false

[const_primops]
plat_clint_size = "0x0000000000000000"
```

Isla 支持用 `const_primops` 覆盖顶层 let，见 `I/isla-lib/src/init.rs:66`。上述配置结论来自静态源码，本次没有运行验证。

受影响的是所有可能访问该物理区间的访存路径，包括标量 LOAD/STORE、原子访问、向量访存，以及可能访问到该区间的页表读取；纯算术 clause 不会因此直接改变结果。若本意是“不考虑外设访问”，还需要明确原区间是普通内存还是 PMA 禁止区间。

**2．`vl/vtype` 的全部写入位置支持保留合法不变量。**

| 写入入口 | 行为 | 是否保持合法关系 |
|---|---|---|
| 复位 | vl=0；vtype 仅 vill=1，其余字段清零 | 是；`S/sys/sys_control.sail:424` |
| VSETVLI／VSETIVLI／VSETVL 正常设置 | 检查 SEW、LMUL 和组合合法性，再计算 VLMAX，vl 经 `calculate_new_vl` 限制 | 是；`S/extensions/V/vext_vset_insts.sail:73`、`:95`、`:119` |
| 不支持或非法 vtype | 设置 `vtype=1<<(XLEN-1)`、vl=0 | 是；同文件 `:52` |
| VSETVL 从通用寄存器读取 vtype | 显式检查 vill 和全部保留位；非法时走上述处理 | 是；同文件 `:168` |
| fault-only-first load | 在有效元素 i 发生后续异常时把 vl 缩为 i；不重新扩大 vl | 是；`S/extensions/V/vext_mem_insts.sail:118`、`:141` |
| CSR 写 vl／vtype | CSR 地址 `0xc20/0xc21` 属于只读区，写访问在 CSR 权限检查处被拒绝 | 不能借此任意写入；`S/extensions/V/vext_regs.sail:387`；`S/sys/sys_control.sail:43` |
| Isla 直接符号初态 | 独立符号化 vl、vtype，绕过指令设置路径 | **不会自动保持**；`I/src/isarch/target.rs:996` |

因此：

- 从复位状态执行模型指令，构造不出 `vl>VLMAX`。
- vill=1 的可达状态为 vl=0、其余 vtype 位清零。
- vtype 保留位非零、SEW 保留编码、LMUL=`100`、不支持的 SEW/LMUL 组合，不能通过这些指令保存在 vtype 中。
- FOF 的写入不直接调用钳位函数，但只会缩短已有合法 vl，仍保持不变量。
- 当前 `riscv64_difftest.toml:177` 的联合约束表达了这些合法状态，而非单纯把 vl 固定成某个值。

模型中 SEW、LMUL 的保留编码检查见 `S/extensions/V/vext_regs.sail:330`；香山自身也有相同方向的检查和非法结果归一化，见 `XS/xiangshan/backend/fu/Vsetu.scala:102`、`:126`。

**3．Sail TLB 的结构、更新与符号化**

| 项目 | 当前实现 |
|---|---|
| 结构 | **64 槽 `option(TLB_Entry)`**；每项含 ASID、global、VPN、levelMask、PPN、缓存 PTE、PTE 物理地址。见 `S/sys/vmem_tlb.sail:24`、`:68` |
| 查找／替换 | VPN 低 6 位选唯一槽位；同槽新项覆盖旧项，属于**直接映射**，不是 64 路全相联。见同文件 `:75`、`:116`、`:159` |
| 初态／复位 | 全部 None；`reset_TLB` 清空。见同文件 `:73`、`:83` |
| 填充 | 成功页表遍历后填入；若需要 A/D 更新且平台禁止更新，则返回错误而不走成功填充。见 `S/sys/vmem.sail:294` |
| 命中 | 使用缓存 PTE，再按当前访问类别、特权级、MXR、SUM 检查权限，不重读内存中的 PTE。见同文件 `:242` |
| A/D | 命中和未命中都检查 A/D；`dirty_update=false` 时要求更新就报页表异常；true 时可写回 PTE。见同文件 `:253`、`:298` |
| 失效 | reset 或按 ASID／地址调用 `flush_TLB`；指定 ASID 时保留 global 项。见 `S/sys/vmem_tlb.sail:96`、`:165` |
| 改页表但不 sfence | 缓存未被替换／失效时，可以继续使用旧 PPN 和旧权限；未命中则重新遍历页表 |
| 符号初态能否表达 | Isla 底层能递归表示定长数组、Union/Option 和结构体，见 `I/isla-lib/src/primop_util.rs:739`、`:760`、`:781` |
| 能否直接加 TOML 启用 | **当前不能。** `symbolic_registers` 入口只支持位向量、单 bits 字段结构体和枚举；整个 tlb 会被拒绝。`initial_state` 也有类型限制。见 `I/src/isarch/target.rs:101`、`:165`、`:351` |
| 代价 | 每槽七个字段加 Option 选择，共约 **512 个符号分量**；查找包含符号索引和 Option 分支，sfence 要检查 64 槽。具体耗时／内存增幅**未测**，不能给倍数 |

非空 TLB 可以用指令流预热构造：设置页表和 SATP，执行 sfence，再对目标虚拟页执行真实访存；需要旧翻译时，在预热后修改 PTE，再执行目标访问。**预热后不能再 sfence，否则旧上下文被清掉。**

这种方法只能构造“由该模型执行得到的上下文”，不能保证香山保留相同条目。两边的取指、替换、预取和页表缓存不同，尤其不能把任意符号 TLB 快照直接解释成一段必然可重放的硬件前史。

**C．Sail 与香山 TLB 的差异，以及参数能做到什么**

先给实际容量：**MinimalConfig 的一级 TLB 是 4 路，不是默认参数中的 48 路。**

| 部件 | MinimalConfig 实际配置 | 来源 |
|---|---|---|
| ITLB | 1 组、4 路，全相联、PLRU | `XS/top/Configs.scala:215`；`MMU/MMUConst.scala:27` |
| Load／Store／Prefetch TLB | 分开配置，各 4 路；数据侧实际实例见 MemBlock | `XS/top/Configs.scala:221`；`XS/xiangshan/mem/MemBlock.scala:667` |
| 其他一级 TLB 参数 | hybrid、bitmap TLB 也设为 4 路；不能仅凭参数声明断言每一种均独立实例化 | `XS/top/Configs.scala:233`、`:245` |
| L2 页表缓存 L3／L2 | 各 4 项，全相联，缓存较高层非叶 PTE | `XS/top/Configs.scala:249`；`MMU/PageTableCache.scala:249` |
| L2 页表缓存 L1 | 4 组×4 路，每条缓存线 8 个 PTE，即最多 128 个 PTE 位置 | `XS/top/Configs.scala:252`；`MMU/MMUConst.scala:281` |
| L2 页表缓存 L0 | 4 组×8 路，每条线 8 个 PTE，即最多 256 个 PTE 位置 | `XS/top/Configs.scala:255`；`MMU/MMUConst.scala:289` |
| 超页缓存 | 4 项 | `XS/top/Configs.scala:258` |
| 替换策略 | 一级及全相联缓存使用 PLRU，组相联页表缓存使用 set-PLRU | `MMU/MMUConst.scala:35`、`:41`；`MMU/TLBStorage.scala:365` |
| 附加机制 | 页表预取、miss 队列、bitmap cache 等，不能把以上数字简单相加成一个“等价 TLB 大小” | `MMU/MMUConst.scala:62`、`:75`、`:85` |

| 比较点 | Sail | 香山 |
|---|---|---|
| 层级 | 单层、取指与数据共用 | 独立 ITLB、访存 TLB，再接共享 L2 页表缓存／walker |
| 相联与替换 | 64 槽直接映射，同索引覆盖 | 一级全相联 PLRU；页表缓存另有组相联结构 |
| 上下文标识 | ASID、global；TLB_Entry 无 VMID 和两阶段标识 | ASID、VMID、翻译阶段；部分页表缓存元数据使用哈希标识 |
| 超页 | 用 levelMask 匹配、拼接 PPN | sector 条目、独立超页缓存，另支持 NAPOT |
| 旧翻译 | 命中旧项可继续使用；miss 完整走页表 | 一级 miss 后仍可能命中旧的 L2 叶 PTE 或非叶 PTE；因此一级 miss 不等于重新读取完整新页表 |
| A/D | 可选硬件写回或异常 | 当前实现通过缺页异常处理 A/D，与 Sail dirty_update=false 对应 |
| 权限检查 | 命中后检查缓存 PTE 和当前特权状态 | 使用缓存权限，结合当前访问类别、SUM/MXR 等检查；另支持两阶段权限和 guest-page fault |
| sfence.vma | 按地址、ASID精确筛选单层条目 | 按地址／ASID筛选各层；**不是一律全清**。sector、哈希和虚拟化场景可能扩大失效范围 |
| Svinval | SINVAL_VMA 直接执行 SFENCE_VMA；两个顺序指令按顺序模型实现为空操作 | 有 fence 管线与提交约束，SINVAL 共用失效分发；不能比较为相同周期行为 |

香山上下文、sector 和失效实现见 `MMU/TLBStorage.scala:40`、`:122`；页表缓存的标识见 `MMU/PageTableCache.scala:250`、`:281`、`:320`；A/D 与权限见 `MMU/TLB.scala:538`；多级 sfence 见 `MMU/PageTableCache.scala:1087`、`:1240`。虚拟化情况下，一级 `hfence.vvma` 明确有忽略地址、扩大冲刷的处理，见 `MMU/TLBStorage.scala:168`。

另有一个需要保留的静态细节：Sail `add_to_TLB` 先把超页 VPN 的低位清零，再对这个 VPN 取哈希；lookup 对输入 VPN 直接取低位。因此不能仅凭同文件 `:155` 的注释认定超页在所有子页索引上都能稳定命中，实际代码见 `S/sys/vmem_tlb.sail:141`、`:159`。此次未运行超页命中实验。

| 能否靠配置逼近 | 结论 |
|---|---|
| A/D 异常策略 | **可以**：保留 `memory.translation.dirty_update=false` |
| PMP／PMA／非对齐／扩展开关 | **可以部分逼近**；分别调整，不能把它们当作 TLB 结构参数 |
| VLEN／ELEN、vl 选择策略 | **可以**；Sail `vl_use_ceil=false` 使用 VLMAX 分支，方向上匹配香山的 min 策略。见 `sail-riscv/config/config.json.in:226` |
| Sail TLB 容量 | **没有现成运行时配置项**。`num_tlb_entries_exp=6` 是源码固定类型常量；改它需要改模型并重生成 IR |
| 改成 4 槽就对齐一级 TLB | **不能**：仍然是直接映射和共用 TLB，无法得到香山的独立 4 路全相联结构 |
| 多级页表缓存、sector、PLRU、预取 | **不能仅靠现有 Sail 参数做到** |
| VMID、H 两阶段翻译 | **不能靠把 misa.H 设为 1 做到**；当前 Sail 明确不支持 H |
| 未 sfence 时固定取得哪个结果 | **不能靠容量参数保证一致**；双方都可能保留旧信息，但保留位置和替换条件不同 |

**补充：MPP 与其余 mstatus 约束**

“除 MPP 外没有其他约束”不成立，且必须区分配置：

| 配置／入口 | 实际限制 |
|---|---|
| 通用与 FD 配置 | `constraints.initial` 固定 SXL=`10`、UXL=`10`，并限制 MPP∈{00,01,11}。见 `I/configs/riscv64_difftest.toml:170`；`…/riscv64_difftest_fd.toml:116` |
| CSR 符号配置，例如 `_csr_sym_vs.toml` | 另有 pin_mask/pin_value、FS/VS 非零组和 SD 派生关系。见 `I/configs/riscv64_difftest_mem_excluded_pma_csr_sym_vs.toml:120` |
| UXL 配置错误 | 上述 pin mask 把 **[44:43]** 当作 UXL，实际 UXL 是 **[33:32]**；因此它错误地限制了 44、43 位，而真正 UXL 又被后面的 initial 约束限制。配置注释和解析器示例也有该错误 |
| Rust 自动初态 | 自动符号化 mstatus，并不主动为它硬编码 SXL/UXL/MPP 合法集合；声明的位约束随后按通用配置机制注入。见 `I/src/isarch/target.rs:996`、`:219` |
| 原生“某字段取若干数值”语法 | **没有通用字段取值集合语法**。`allowed` 只支持整个枚举寄存器；位向量支持 pin_mask、nonzero_groups、derive_bit。见 `I/isla-lib/src/config.rs:1256`；`I/src/isarch/target.rs:121` |
| MPP 当前 SMT 写法 | 对 `[12:11]` 写三个相等式的 OR，能够表达所需集合，可继续使用 |

错误 mask 的实际置位是 `{35,34,36,37,43,44}`；它没有钉住真正的 UXL 位 `{32,33}`。此外，通用配置里的 mstatus 整值默认值会被 `setup_pre_state` 的主动符号化覆盖，因此不能将那份默认值当作最后生效的整寄存器约束，见 `I/src/isarch/target.rs:382`。

本次仍未查清的是：预编译 NEMU 内部完整的 CLINT 设备实现、任意符号 TLB 初态的实际求解成本，以及给定预热序列在双方产生相同缓存驻留状态的保证；这些都没有作为已验证事实使用。
