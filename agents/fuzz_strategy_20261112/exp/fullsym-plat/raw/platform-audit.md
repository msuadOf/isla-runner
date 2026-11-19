# 平台事实核对（2026-11-15）

本次按本地源码和已有构建证据核对；没有运行或重建 DUT/NEMU。XiangShan 为 `3f20ac89e9310aa36a4cbc29160bdf6f1a878671`，已有构建命令指定 MinimalConfig、单核（`difftest-xiangshan/work/xs-build-20261112-6-fixed.log:5`）。以下路径均相对根仓。

| 项目 | 核实的行为 | 源码位置 |
| --- | --- | --- |
| PMP 数量 | 名义64、有效32；PMA另有64/32，不能相加 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/PMParameters.scala:30`；`top/Configs.scala:75` 沿用该参数 |
| PMP 上半区 | pmpaddr32–63、对应高配置寄存器只读零 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/CSRPMP.scala:16`、`:43` |
| PMP 粒度 | PlatformGrain=log2Ceil(4096)，即4 KiB；Sail G=10 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/PMParameters.scala:35`；`sail-riscv/model/pmp/pmp_regs.sail:19` |
| 非对齐 | 硬件 LOAD/STORE 非对齐开关均true，MinimalConfig没有覆盖这两项 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/Parameters.scala:197`；`top/Configs.scala` |
| LOAD 拆分 | 跨8字节但不跨16字节bank时读完整bank；跨16字节bank时注入尾请求，形成两次DCache访问 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala:259`、`:289` |
| STORE 拆分 | 检测跨16字节bank、注入尾请求；head/tail分别翻译与传播异常 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewStoreUnit.scala:153`、`:399` |
| 非对齐范围限制 | 普通缓存DRAM访存可成功；MMIO非对齐产生access fault，PBMT.NC标量非对齐产生地址不对齐异常；原子访问另有限制 | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala:935`；`NewStoreUnit.scala:623`；`AtomicsUnit.scala:270` |
| A/D | LOAD A=0、STORE A=0或D=0进入页表异常，由软件处理；不硬件写PTE | `difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/mmu/TLB.scala:562`；Sail对应 `plat_enable_dirty_update=false` |
| DRAM | PMA可缓存RWX/atomic区间为 `[0x80000000,0x80000000000)`，物理地址宽48位 | `difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala:57`、`:59` |
| CLINT/TIMER | `[0x38000000,0x38010000)`，msip偏移0、mtimecmp偏移0x4000、mtime偏移0xbff8 | `difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala:75`；`device/TIMER.scala:33` |
| 其他MMIO | BEU 0x38010000/0x1000；SYSCNT 0x38040000；PLIC `[0x3c000000,0x40000000)`；PMA许可和设备实际映射是两层 | `difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala:76`；`src/test/scala/top/SimMMIO.scala:72` |

## 变体与限制

- **V1**：只开 `plat_enable_misaligned_access`。Sail按既有 `split_misaligned` 策略拆为较小访问，不冒称与香山16字节bank拆分、异常顺序、部分写入行为完全一致。源码为 `sail-riscv/model/sys/vmem_utils.sail:81`、`:139`。
- **V2**：有效PMP开启，采用Sail合法平台参数 `sys_pmp_count=64`、`sys_pmp_usable_count=32`、`sys_pmp_grain=10`，保留原 `plat_enable_pmp=true` 键。实际IR没有 `plat_enable_pmp` 符号，生效的是 `pmpCheck` 对 `sys_pmp_count` 的检查；不能把这个不存在的布尔键当作生效证据。原fullsym的 count=0 由指定版本通用let覆盖入口生效。
- **V3**：V1+V2。
- **V4**：基于原fullsym把 `plat_clint_base/size`、对应符号内存区以及原MMIO PMA窗口迁到上述香山地址；ROM/RAM的PMA地址、范围和属性与原IR保持一致。原IR `rv64d.ir:54245` 的MMIO许可区只有 `[0x02000000,0x04000000)`，若不迁移，`0x38000000` 的设备访问会在PMA处被拒绝；因此PMA迁移是这个地址变体生效所必需的平台配置。V4仍不是完整香山PMA地图（如DRAM上界仍为原IR的0x100000000）。保持 `clint_enabled=false`，以免注入全零内存前态；这不是关闭Sail设备。Sail `within_clint` 及设备模型本来就运行，见 `sail-riscv/model/sys/platform.sail:23`；Isla的这个开关只控制自动内存区，见 `isla/src/isarch/memory_builder.rs:31`、`:216`。因此V4应称“地址对齐”，不能称“新开启CLINT”。
- 不增加 dirty_update=true：香山A/D策略与原false一致，开启反而不对齐。
- 各变体 `[registers]`、`[symbolic_registers]` 与原场景一致，无新增 constraints、--prestate、固定编码或前态钉值。pmpcfg_n/pmpaddr_n 在原IR只声明无初始化，首次读取由通用符号化入口递归生成符号值（`isla/isla-lib/src/init.rs:158`、`register.rs`/`primop_util.rs`）；没有套用PMP全许可配置。

**PMP无法在本轮边界内声称完全对齐。** Sail声明的count合法值只有0/16/64；`usable_count=32` 只门控CSR写入，`pmpCheck`仍遍历count项，`pmpReadCfgReg/pmpReadAddrReg`不将高32项自动变成零。任意符号前态绕过reset/CSR写入后，高32项仍可参与匹配。4 KiB粒度不等于初态已满足WARL限制；Sail地址写入54位与香山46位也不同。证据：`sail-riscv/model/pmp/pmp_regs.sail:11`、`:48`、`:70`、`:135`、`:154`，`model/pmp/pmp_control.sail:118`；对应本轮IR `rv64d.ir:29345`。

可选后续方案（本轮均不做）：
1. 放宽“其余寄存器不得钉值”后，将硬件只读零高项设零，并约束硬件WARL域；会改变当前明确要求的全自由前态，不推荐在本任务中偷加。
2. 经用户批准后调整模型的平台PMP读取/有效项规则，并重生成IR，保留已经实现的标准行为；先独立讨论上半区、粒度与地址宽度的语义边界。若目标是完整硬件平台对齐，推荐此方向，不能用本轮结果冒充已完成。
3. 保持本轮合法配置和自由前态，只称“64名义/32可用的Sail平台变体”，硬件差分时过滤已知平台不一致；这就是本轮采用的范围。

## NEMU来源与未能核实项

本地参考库为 `difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so`。ready-to-run HEAD `4cf9983569432035d41956c65e6a58724b5954be` 的提交说明明确标注 NEMU commit `513786c4c597dd628c6126144937372d6f7fc92e`，普通单核库配置为 `riscv64-xs-ref_defconfig`；完整说明保存在 [nemu-ready-history.txt](nemu-ready-history.txt)。这是来源声明，不是已取得对应.config的证据。

本地未找到该NEMU checkout；按这个精确commit取 defconfig、Kconfig、MMU、PMP、CLINT源码均HTTP 404，GitHub commit查询HTTP 422，记录见 [nemu-source/fetch.json](nemu-source/fetch.json) 和 [commit-lookup.json](nemu-source/commit-lookup.json)。没有拿另一个NEMU版本或系统里无关的riscv32 NEMU配置代替。因此此库内部PMP数量、非对齐策略、A/D配置与CLINT地址**未核实**。

库符号确认存在PMP检查、非对齐检查和CLINT实现，但不据符号名推断开关/数量。香山difftest提交MMIO时走skip_one、同步DUT结果，不走普通逐指令参考执行；见 `difftest-xiangshan/xiangshan/difftest/src/test/csrc/difftest/checkers/instructions.cpp:152`、`refproxy.h:299`。这不能证明两边设备语义一致。

原IR非对齐拆分参数为 `order_decreasing=false`、`byte_by_byte=false`、`allowed_within_exp=0`（`rv64d.ir:58586`）。本轮V1/V3仅打开总开关，不调整拆分策略。
