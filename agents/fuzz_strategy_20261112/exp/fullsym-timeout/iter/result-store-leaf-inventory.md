# STORE 两小时缓存逐叶清单与分叉树

`isarch@e80727c4` 的 STORE 缓存发布了 **23 条叶**，其中 **6 条成功、17 条返回 `Memory_Exception`**。另有 **6 条 `ProgramStop`**，分叉序列均可用缓存中的兄弟臂和日志还原。冻结 IR 显示 task **273、274、275、276** 分别对应 **SD、SW、SH、SB**。终场统计的 **30 次**推演拒绝均已对到 task 和分叉位置。 [运行版本和参数](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/command.json) · [缓存签名和计数](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/cache/STORE/manifest.json#L54) · [入口任务](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L575) · [终场分叉与拒绝统计](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300836)

| task | 编码入口编号 | `funct3`／指令／标称宽度 | 编码阶段 fork ID/臂 | 成功 | 返回访存异常 | ProgramStop |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| 273 | 0 | `011` SD · 8 B | `E0/0 E1/0 E2/0` | 2 | 6 | 3 |
| 274 | 1 | `010` SW · 4 B | `E0/0 E1/0 E2/1` | 2 | 5 | 2 |
| 275 | 2 | `001` SH · 2 B | `E0/0 E1/1` | 1 | 4 | 1 |
| 276 | 3 | `000` SB · 1 B | `E0/1` | 1 | 2 | 0 |

编码阶段三个普通分叉的原始源位置是 IR 生成位置 `1524`、`1533`、`1542`，分别对应 `core/types.sail:404–406` 的宽度匹配。执行阶段重新从 fork ID 0 计数。标称宽度来自编码，实际内存事件可能按子访问拆分。 [冻结宽度映射 IR](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/rv64d.ir#L13219) · [Sail 编码](../../../../../sail-riscv/model/extensions/I/base_insts.sail#L312) · [宽度映射](../../../../../sail-riscv/model/core/types.sail#L397) · [子访问拆分](../../../../../sail-riscv/model/sys/vmem_utils.sail#L215)

## 已发布的 23 条叶

- `L01` 至 `L23` 是 `paths.bin` 的一基条目序号。分叉序列按 `ID＋分叉字母/缓存臂号` 记录。`v编号` 是该叶检查点内的符号，`断言` 累加该叶父链与共享前缀中的 `Smt(Assert)` 事件。写内存列统计 `WriteMem`，带守卫的事件只在守卫为真时提交。寄存器列是 `WriteReg` 记录，包含区域汇合后发布的值。 [缓存分段](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/cache/STORE/manifest.json#L81) · [事件读取脚本](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/extract_cache.py) · [样本提交守卫](../../../../../isla/isla-lib/src/executor/samples.rs#L382)
- 23 条叶在缓存里的终态类型均为 `Normal`。其中 `Memory_Exception` 是 STORE 返回给外围 `step` 的访存异常，叶内 `mcause`、`mtval` 写入均为 0。表给出进入 M 态 trap handler 时的对应 CSR 值。冻结 IR 对这三种异常均从载荷取 `xtval`，也就是发生异常的子访问虚址。对齐、访问、页分别指 `E_SAMO_Addr_Align`、`E_SAMO_Access_Fault`、`E_SAMO_Page_Fault`。符号构造子列出缓存候选，已导样本的实际异常种类另见样本表。 [STORE 返回](../../../../../sail-riscv/model/extensions/I/base_insts.sail#L316) · [外围异常处理](../../../../../sail-riscv/model/postlude/step.sail#L215) · [异常号](../../../../../sail-riscv/model/core/types.sail#L241) · [M 态写回](../../../../../sail-riscv/model/sys/sys_control.sail#L190) · [冻结 xtval 配置](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/rv64d.ir#L10806)

| 叶 | task／指令 | 路径签名 | 返回 | `mcause` | `mtval` | 写内存（地址／次数／宽度） | 寄存器写记录 | 执行分叉序列 | 断言 | 来源 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| L01 | 273 SD | `046187e0b86f05d8` | `Retire_Success` | — | — | `v48244` ×1，8 B | tlb | `0A/0 1B/0 2C/1 3R/0` | 358 | `paths.bin` 字节 43 · raw [101075](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L101075) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L1) |
| L02 | 274 SW | `06f015bdded6f223` | `Memory_Exception` 访问 | 7 | `v765` | 0 | tlb、mtime=`v48628`、mip.bits=`v48629`、mtimecmp=`v48630` | `0A/0 1B/0 2C/0 3D/1` | 386 | `paths.bin` 字节 322142 · raw [101785](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L101785) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L2) |
| L03 | 276 SB | `09d87183816ecc0f` | `Memory_Exception` 访问 | 7 | `v468` | `v41052` ×1，1 B（有守卫） | tlb、mip.bits=`v41068`、mtimecmp=`v41069` | `0A/0 1D/1` | 353 | `paths.bin` 字节 654524 · raw [90674](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L90674) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L3) |
| L04 | 274 SW | `0cf5fc3e4e9e3bd1` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v765` | 0 | tlb | `0A/1` | 342 | `paths.bin` 字节 942492 · raw [90849](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L90849) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L4) |
| L05 | 274 SW | `2a231b452707cb6f` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48258` | `v48246` ×1，1 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4R/1 5A/1` | 620 | `paths.bin` 字节 1229470 · raw [283571](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L283571) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L5) |
| L06 | 273 SD | `38c95c8ccb545c60` | `Memory_Exception` 访问 | 7 | `v765` | 0 | tlb、mtime=`v48626`、mip.bits=`v48627`、mtimecmp=`v48628` | `0A/0 1B/0 2C/0 3D/1` | 386 | `paths.bin` 字节 1835967 · raw [100891](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L100891) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L6) |
| L07 | 275 SH | `4c1a2ca3389d09ec` | `Memory_Exception` 访问 | 7 | `v755` | 0 | tlb | `0A/0 1B/0 2C/0` | 362 | `paths.bin` 字节 2168349 · raw [230831](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L230831) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L7) |
| L08 | 275 SH | `4e627f753fab9bd4` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48248` | `v48236` ×1，1 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4A/1` | 615 | `paths.bin` 字节 2491119 · raw [240285](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240285) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L8) |
| L09 | 273 SD | `5d72dafec2596a21` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v765` | 0 | tlb | `0A/1` | 342 | `paths.bin` 字节 3097616 · raw [88423](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L88423) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L9) |
| L10 | 273 SD | `739faaa8615b9c90` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48256` | `v48244` ×1，4 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4R/0 5A/1` | 619 | `paths.bin` 字节 3384594 · raw [276654](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L276654) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L10) |
| L11 | 276 SB | `73fd77cf520ccb5e` | `Memory_Exception` 候选访问/页 | 7/15 | `v468` | 0 | tlb | `0A/1` | 323 | `paths.bin` 字节 3991091 · raw [77954](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77954) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L11) |
| L12 | 276 SB | `75a94dfb8ddc692c` | `Retire_Success` | — | — | `v41052` ×1，1 B（有守卫） | tlb、mip.bits=`v41068`、mtimecmp=`v41069` | `0A/0 1D/0` | 353 | `paths.bin` 字节 4236807 · raw [88867](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L88867) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L12) |
| L13 | 273 SD | `893da220206d8b3e` | `Retire_Success` | — | — | 0 | tlb、mtime=`v48626`、mip.bits=`v48627`、mtimecmp=`v48628` | `0A/0 1B/0 2C/0 3D/0` | 386 | `paths.bin` 字节 4524739 · raw [99102](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L99102) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L13) |
| L14 | 273 SD | `8f4d3a782dec0e0f` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48256` | `v48244` ×1，1 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/1 6A/1` | 620 | `paths.bin` 字节 4857085 · raw [285919](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L285919) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L14) |
| L15 | 273 SD | `9ce722e6d6891cfe` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48256` | `v48244` ×1，2 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/0 6A/1` | 620 | `paths.bin` 字节 5463582 · raw [284294](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L284294) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L15) |
| L16 | 275 SH | `9f7f9ecef369457d` | `Retire_Success` | — | — | `v48236` ×1，2 B | tlb | `0A/0 1B/0 2C/1 3R/0` | 356 | `paths.bin` 字节 6070079 · raw [101605](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L101605) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L16) |
| L17 | 273 SD | `b03ad52120247c70` | `Memory_Exception` 访问 | 7 | `v765` | 0 | tlb | `0A/0 1B/1` | 356 | `paths.bin` 字节 6392178 · raw [92730](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92730) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L17) |
| L18 | 275 SH | `b1243f24ad25e6dd` | `Memory_Exception` 访问 | 7 | `v755` | 0 | tlb | `0A/0 1B/1` | 354 | `paths.bin` 字节 6713852 · raw [94533](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94533) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L18) |
| L19 | 274 SW | `bb9c252b00c764a8` | `Memory_Exception` 访问 | 7 | `v765` | 0 | tlb | `0A/0 1B/1` | 356 | `paths.bin` 字节 7035526 · raw [92409](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92409) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L19) |
| L20 | 275 SH | `ccb56585722b0eeb` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v755` | 0 | tlb | `0A/1` | 340 | `paths.bin` 字节 7357200 · raw [89816](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L89816) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L20) |
| L21 | 274 SW | `d766806e60c01372` | `Memory_Exception` 候选对齐/访问/页 | 6/7/15 | `v48258` | `v48246` ×1，2 B | tlb ×2 | `0A/0 1B/0 2C/1 3R/1 4R/0 5A/1` | 620 | `paths.bin` 字节 7644178 · raw [269339](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L269339) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L21) |
| L22 | 274 SW | `da934a84d3be11ce` | `Retire_Success` | — | — | `v48246` ×1，4 B | tlb | `0A/0 1B/0 2C/1 3R/0` | 358 | `paths.bin` 字节 8250675 · raw [101969](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L101969) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L22) |
| L23 | 274 SW | `f5f165a2c2f42f0e` | `Retire_Success` | — | — | 0 | tlb、mtime=`v48628`、mip.bits=`v48629`、mtimecmp=`v48630` | `0A/0 1B/0 2C/0 3D/0` | 386 | `paths.bin` 字节 8572774 · raw [100884](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L100884) · [提取](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl#L23) |

CLINT 寄存器写记录在三个兄弟叶对中分别来自同一份父段事件。SD 为 L06／L13，SW 为 L02／L23，SB 为 L03／L12。上表给出了这些记录中的符号值，样本表列出具体前后态的值变化。 [CLINT 寄存器事件及字节偏移](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl)

## 代表样本

已导出 **14/23** 条叶的代表样本，其中 **14** 条经原二进制在对应单叶缓存上给出 `accepted=1, consistent=1, inconsistent=0`。首个 `vaddr` 按 `X(rs1) + sign_extend(imm)` 计算，写入拆分后故障虚址可以不同。CLINT 使用 Sail 的平台区间参数，按物理区间 `[0x38000000, 0x38010000)` 判定，优先采用已提交的 RAM 写地址和明确进入 `clint_store` 的路径。前态 TLB 为空且样本含完整 PTE 字节时，可重算首个虚址对应的物址。有先写后异常的样本，RAM 地址来自已提交的子写。 [样本提取与判定](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/sample-facts.json) · [虚址计算](../../../../../sail-riscv/model/sys/vmem_utils.sail#L304) · [satp 编码](../../../../../sail-riscv/model/core/types.sail#L370) · [有效特权级](../../../../../sail-riscv/model/sys/sys_control.sail#L11) · [M 态旁路](../../../../../sail-riscv/model/sys/vmem.sail#L198) · [冻结 CLINT 配置](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml#L58) · [判定式](../../../../../sail-riscv/model/sys/platform.sail#L23)

| 叶 | `vaddr[11:0]` | `satp.MODE` | CLINT | 样本异常号／故障虚址 | 样本中 CLINT 寄存器值变化 | 样本与认证来源 |
| --- | --- | --- | --- | --- | --- | --- |
| L01 | `0x040` | Sv57 | 否（已写子访问），`0x4000000040` | — | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/readback/samples.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L01/check.json) |
| L02 | `0x004` | Sv57 | 是，`0x38002004` | 7／`0x7fda211004` | 无 | [样本第 2 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/readback/samples.jsonl#L2) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L02/check.json) |
| L03 | `0xfff` | Sv39 | 否，`0x92642c73fff` | 7／`0xffffffffffffffff` | 无 | [样本第 3 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/readback/samples.jsonl#L3) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L03/check.json) |
| L04 | `0xe1f` | Sv39 | 译址返回错误 | 15／`0x6802107f8fed1e1f` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L04/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L04/check.json) |
| L05 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L05/exit.json) |
| L06 | `0x080` | Sv39 | 是 | 7／`0x80` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L06/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L06/check.json) |
| L07 | `0xe04` | Sv48 | 是，`0x3800ce04` | 7／`0xfffffffffffffe04` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L07/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L07/check.json) |
| L08 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L08/exit.json) |
| L09 | `0x3fd` | Sv39 | 译址返回错误 | 15／`0xdd00027fff4443fd` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L09/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L09/check.json) |
| L10 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L10/exit.json) |
| L11 | `0x010` | Sv48 | 译址返回错误 | 15／`0x8f070060003ff010` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L11/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L11/check.json) |
| L12 | `0x001` | Sv57 | 否（已写子访问），`0x1ff18001` | — | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L12/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L12/check.json) |
| L13 | `0x000` | Sv57（M 态旁路） | 是，`0x38000000` | — | mip | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L13/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L13/check.json) |
| L14 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L14/exit.json) |
| L15 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L15/exit.json) |
| L16 | `0x440` | Sv57（M 态旁路） | 否（已写子访问），`0x440` | — | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L16/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L16/check.json) |
| L17 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L17/exit.json) |
| L18 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L18/exit.json) |
| L19 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L19/exit.json) |
| L20 | `0x231` | Sv48 | 译址返回错误 | 7／`0x231` | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L20/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L20/check.json) |
| L21 | — | — | — | — | — | 到限，无完整样本 · [执行结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L21/exit.json) |
| L22 | `0x204` | Sv39 | 否（已写子访问），`0x3d40000204` | — | 无 | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L22/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L22/check.json) |
| L23 | `0xffc` | 0x1（M 态旁路） | 是，`0x3800bffc` | — | mtime | [样本第 1 行](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback/L23/sample.jsonl#L1) · [接纳且一致](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check/L23/check.json) |

源 manifest 标记 `partial`，逐样本报告里的整批标记为 `completed=false`。逐样本结论依据该签名的接纳和一致计数。 [整批标志来源](../../../../../isla/src/isarch/exec.rs#L1605) · [报告生成](../../../../../isla/src/isarch/exec.rs#L1689)

## 分叉位置和按 task 展开

| 代号 | 执行位置 | Sail 源位置 | 原因／臂 |
| --- | --- | --- | --- |
| A | `vmem_write_addr@106` | `sys/vmem_utils.sail:239:6–239:15` | `StateEffect` 拒绝后回退。0 是译址成功，1 是译址失败 |
| B | `checked_mem_write@6` | `sys/mem.sail:287:4–287:11` | `StateEffect` 部分提交后发布。0 是物理检查放行，1 是物理检查拒绝 |
| C | `checked_mem_write@13` | `sys/mem.sail:289:6–294:7` | `StateEffect` 拒绝后分臂。0 是 MMIO，1 是 RAM |
| D | `vmem_write_addr@218` | `sys/vmem_utils.sail:264:14–264:20` | `StateEffect` 拒绝后回退。0 是写操作返回 `Ok`，1 是 `Err` |
| R | `sail_mem_write@44` | `concurrency_interface/read_write_v1.sail:241:20–241:68` | `RetryOperand` 具体化。0 是当前宽度候选，1 是其余宽度 |

实际执行分叉的 `Fork` 后紧接 `Assert`。缓存还有用于记账的 `Fork(0, …)` 和 `Merge` 对。按此提取的 **25** 个执行节点，加上编码阶段的 **3** 个普通分叉，逐位置与 `FORK_STATS` 一致。B 的缓存臂号来自部分提交组，路径签名按组号位递推。用这些规则复算的签名与 23 条已发布路径逐条相等。 [终场计数与位置](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300836) · [汇合标记](../../../../../isla/isla-lib/src/executor/region_engine.rs#L637) · [部分提交组编号](../../../../../isla/isla-lib/src/executor/region_merge/delivery.rs#L86) · [具体化分叉](../../../../../isla/isla-lib/src/executor/concrete_values.rs#L234) · [含字节偏移的 JSON 树](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/trees.json)

```text
task 273 SD
  0A vmem_write_addr@106
    0 → 1B checked_mem_write@6
      0 → 2C checked_mem_write@13
        0 → 3D vmem_write_addr@218
          0 → L13
          1 → L06
        1 → 3R sail_mem_write@44，0 臂写宽 8 B
          0 → L01
          1 → 4R sail_mem_write@44，0 臂写宽 4 B
            0 → 5A vmem_write_addr@106
              0 → P294
              1 → L10
            1 → 5R sail_mem_write@44，0 臂写宽 2 B
              0 → 6A vmem_write_addr@106
                0 → P297
                1 → L15
              1 → 6A vmem_write_addr@106
                0 → P299
                1 → L14
      1 → L17
    1 → L09

task 274 SW
  0A vmem_write_addr@106
    0 → 1B checked_mem_write@6
      0 → 2C checked_mem_write@13
        0 → 3D vmem_write_addr@218
          0 → L23
          1 → L02
        1 → 3R sail_mem_write@44，0 臂写宽 4 B
          0 → L22
          1 → 4R sail_mem_write@44，0 臂写宽 2 B
            0 → 5A vmem_write_addr@106
              0 → P296
              1 → L21
            1 → 5A vmem_write_addr@106
              0 → P298
              1 → L05
      1 → L19
    1 → L04

task 275 SH
  0A vmem_write_addr@106
    0 → 1B checked_mem_write@6
      0 → 2C checked_mem_write@13
        0 → L07
        1 → 3R sail_mem_write@44，0 臂写宽 2 B
          0 → L16
          1 → 4A vmem_write_addr@106
            0 → P295
            1 → L08
      1 → L18
    1 → L20

task 276 SB
  0A vmem_write_addr@106
    0 → 1D vmem_write_addr@218
      0 → L12
      1 → L03
    1 → L11

```

## 六条 ProgramStop

停止叶的最后登记位置来自 `PATH_ACCOUNT`。P298、P299 的末次地标各早一层，通过本线程的写根拒绝、已发布兄弟臂和终场总计补齐。其余四条的复算签名已在末次地标出现。六条线程最后一条可定位的 SMT 返回均在 `sys/mem.sail:42:2` 的物址对齐检查。到限时正在执行的下一次检查缺少位置记录。 [停止计数](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/cache/STORE/manifest.json#L60) · [原线程对账](result-store-write-root-locate.md#主线六条-programstop-路径) · [还原数据](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/stops.json) · [还原脚本](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/inventory.py)

| 停止叶 | task／指令 | 日志段／线程 | 最后地标签名 | 补齐后的执行分叉序列 | 最后 `PATH_ACCOUNT` 位置 | 最后已记录 SMT 返回 |
| --- | --- | --- | --- | --- | --- | --- |
| P294 | 273 SD | 294／21 | `c4bf50a4ee135d14` | `0A/0 1B/0 2C/1 3R/1 4R/0 5A/0` | `vmem_write_addr:184` · `sys/vmem_utils.sail:262:35`，raw [244417](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L244417) | raw [292574](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L292574) |
| P297 | 273 SD | 297／24 | `c6cb4f878b0d2d2b` | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/0 6A/0` | `vmem_write_addr:121` · `sys/vmem_utils.sail:245:8`，raw [244237](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L244237) | raw [293650](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L293650) |
| P299 | 273 SD | 299／26 | `514141b1654013d6` → `70e5fba9ea4a75f1`（推得） | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/1 6A/0` | `translateDataAddr:13` · `sys/vmem_utils.sail:127:7`，raw [258022](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L258022) | raw [295450](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L295450) |
| P296 | 274 SW | 296／23 | `eb835965baa86d1d` | `0A/0 1B/0 2C/1 3R/1 4R/0 5A/0` | `pmpReadAddrReg:40` · `pmp/pmp_regs.sail:75:2`，raw [240692](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240692) | raw [290584](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L290584) |
| P298 | 274 SW | 298／25 | `d338c2950755c5ae` → `7c7cd1d3fc85db90`（推得） | `0A/0 1B/0 2C/1 3R/1 4R/1 5A/0` | `translateDataAddr:67` · `sys/vmem_utils.sail:125–144`，raw [240683](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240683) | raw [275018](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L275018) |
| P295 | 275 SH | 295／22 | `3cdd01eda329ba14` | `0A/0 1B/0 2C/1 3R/1 4A/0` | `range_subset:12` · `core/range_util.sail:22:2`，raw [240470](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240470) | raw [259029](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L259029) |

## 30 次推演拒绝

六种终场键分别为 `vmem_write_addr@106 → @135` 10 次、`sail_mem_write@44 → @44` 6 次、`clint_store@454 → @454` 5 次、`checked_mem_write@6 → sail_mem_write@44` 3 次、`checked_mem_write@13 → sail_mem_write@44` 3 次、`vmem_write_addr@218 → @135` 3 次。拒绝落点 `vmem_write_addr@135` 是 `sys/vmem_utils.sail:246:21–246:54`，`clint_store@454` 是 `sys/platform.sail:147:16–147:23`，其余见上表。前缀按已发生或区域内对应的树臂书写。表中编号按证据行排序。`RetryOperand` 局部拒绝在区域内登记，树上的 R 是恢复后发布的执行分叉。 [终场六键](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300837) · [机器可读逐条对账](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/rejections.jsonl)

诊断按键最多保留 3 条逐笔记录。表中标 `推得` 的项按失败子尝试或相邻快照增量定位。SW 的两次 RAM 局部具体化有逐笔记录，接下来的 SD、SH 各两次根据同键计数 `2→4→5→6` 和根区间定位。最后两次 CLINT 局部具体化根据 `3→4→5` 和两个 `clint_store@38` 区间定位。 [诊断明细上限](../../../../../isla/isla-lib/src/executor/stats/merge_diagnostics.rs#L950) · [快照及区间索引](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/raw-index.json)

| 编号 | task | 原因 | 统计入口 → 拒绝位置 | 所在分叉前缀 | 对应节点或阶段 | raw.log 行 |
| --- | --- | --- | --- | --- | --- | --- |
| Q01 | 276 SB | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | 入口 | A（ID 0）回退前 | [70634](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L70634)、[70635](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L70635) |
| Q02 | 273 SD | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | 入口 | A（ID 0）回退前 | [77945](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77945)、[77946](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77946) |
| Q03 | 274 SW | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | 入口 | A（ID 0）回退前 | [77962](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77962)、[77963](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77963) |
| Q04 | 275 SH | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | 入口 | A（ID 0）回退前 | [78115](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L78115)、[78116](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L78116) |
| Q05 | 276 SB | `StateEffect` | `vmem_write_addr@218` → `vmem_write_addr@135` | `0A/0` | D（ID 1）回退前 | [88863](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L88863)、[88864](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L88864) |
| Q06 | 274 SW | `RetryOperand` | `clint_store@454` → `clint_store@454` | `0A/0 1B/0 2C/0` | 区域内 MMIO 臂，clint_store@38 的局部具体化 | [92034](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92034) |
| Q07 | 274 SW | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 1 次局部具体化，早于普通 R 分叉 | [92344](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92344) |
| Q08 | 274 SW | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 2 次局部具体化，早于普通 R 分叉 | [92356](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92356) |
| Q09 | 274 SW | `StateEffect` | `checked_mem_write@6` → `sail_mem_write@44` | `0A/0` | 外层 B（ID 1），根尝试 37979 | [92363](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92363)、[92370](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92370) |
| Q10 | 274 SW | `StateEffect` | `checked_mem_write@13` → `sail_mem_write@44` | `0A/0 1B/0` | 内层 C（ID 2），失败尝试 37982（推得） | [92370](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92370)、[300837](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300837) |
| Q11 | 273 SD | `RetryOperand` | `clint_store@454` → `clint_store@454` | `0A/0 1B/0 2C/0` | 区域内 MMIO 臂，clint_store@38 的局部具体化 | [92392](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92392) |
| Q12 | 273 SD | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 1 次局部具体化，早于普通 R 分叉 | [92710](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92710) |
| Q13 | 273 SD | `StateEffect` | `checked_mem_write@6` → `sail_mem_write@44` | `0A/0` | 外层 B（ID 1），根尝试 38054 | [92719](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92719)、[92726](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92726) |
| Q14 | 273 SD | `StateEffect` | `checked_mem_write@13` → `sail_mem_write@44` | `0A/0 1B/0` | 内层 C（ID 2），失败尝试 38057（推得） | [92726](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92726)、[300837](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300837) |
| Q15 | 273 SD | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 2 次局部具体化，早于普通 R 分叉（推得） | [92734](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92734)、[92726](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L92726) |
| Q16 | 275 SH | `RetryOperand` | `clint_store@454` → `clint_store@454` | `0A/0 1B/0 2C/0` | 区域内 MMIO 臂，clint_store@38 的局部具体化 | [94198](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94198) |
| Q17 | 275 SH | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 1 次局部具体化，早于普通 R 分叉（推得） | [94338](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94338)、[94526](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94526) |
| Q18 | 275 SH | `StateEffect` | `checked_mem_write@6` → `sail_mem_write@44` | `0A/0` | 外层 B（ID 1），根尝试 38142 | [94519](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94519)、[94526](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94526) |
| Q19 | 275 SH | `StateEffect` | `checked_mem_write@13` → `sail_mem_write@44` | `0A/0 1B/0` | 内层 C（ID 2），失败尝试 38145（推得） | [94526](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94526)、[300837](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300837) |
| Q20 | 275 SH | `RetryOperand` | `sail_mem_write@44` → `sail_mem_write@44` | `0A/0 1B/0 2C/1` | 区域内 RAM 臂第 2 次局部具体化，早于普通 R 分叉（推得） | [94538](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94538)、[94526](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L94526) |
| Q21 | 273 SD | `RetryOperand` | `clint_store@454` → `clint_store@454` | `0A/0 1B/0 2C/0` | MMIO 臂恢复后，clint_store@38 内再次局部具体化（推得） | [98218](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98218)、[98355](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98355)、[98359](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98359) |
| Q22 | 274 SW | `RetryOperand` | `clint_store@454` → `clint_store@454` | `0A/0 1B/0 2C/0` | MMIO 臂恢复后，clint_store@38 内再次局部具体化（推得） | [98728](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98728)、[98885](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98885)、[98889](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L98889) |
| Q23 | 273 SD | `StateEffect` | `vmem_write_addr@218` → `vmem_write_addr@135` | `0A/0 1B/0 2C/0` | D（ID 3）回退前 | [99075](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L99075)、[99076](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L99076) |
| Q24 | 274 SW | `StateEffect` | `vmem_write_addr@218` → `vmem_write_addr@135` | `0A/0 1B/0 2C/0` | D（ID 3）回退前 | [99294](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L99294)、[99295](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L99295) |
| Q25 | 275 SH | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1` | A（ID 4）回退前 | [196572](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L196572)、[196573](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L196573)、[240470](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240470) |
| Q26 | 274 SW | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1 4R/0` | A（ID 5）回退前 | [218240](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L218240)、[218241](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L218241)、[240692](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240692) |
| Q27 | 273 SD | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1 4R/0` | A（ID 5）回退前 | [230274](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L230274)、[230275](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L230275)、[244417](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L244417) |
| Q28 | 273 SD | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/0` | A（ID 6）回退前 | [236195](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L236195)、[236196](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L236196)、[244237](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L244237) |
| Q29 | 274 SW | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1 4R/1` | A（ID 5）回退前 | [240685](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240685)、[240686](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240686)、[240683](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240683) |
| Q30 | 273 SD | `StateEffect` | `vmem_write_addr@106` → `vmem_write_addr@135` | `0A/0 1B/0 2C/1 3R/1 4R/1 5R/1` | A（ID 6）回退前 | [262309](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L262309)、[262310](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L262310)、[258022](../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L258022) |

## 命令与产物

- 全缓存用冻结运行目录的 `isarch`、`rv64d.ir` 和 `scenario.toml` 直接读回。开启 `ISLA_EXPORT_SAMPLES`，保持守卫类枚举关闭，每叶最多取一个模型。结构核对为 `dto_equal=true`、23 路径／65 段。该次在样本导出时中断，保留已写完的样本。 [命令](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/read-samples.sh) · [结构读回日志](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/readback/readback.log#L279)
- 单叶缓存复制原路径和父链的二进制记录，调整段和共享前缀的引用编号及 manifest 条目数。这样单叶的慢查询不会挡住其他叶。恢复时只处理缺少完整样本的条目，读回程序限时 360 秒、外限 365 秒，再留 5 秒收尾。随后逐样本 `--check-samples`，程序限时 210 秒、外限 215 秒，再留 5 秒收尾。恢复后的两阶段依次进行，每阶段最多 2 个前台 isarch。 [单叶读回命令](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/read_leaf_samples.py) · [恢复读回结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-readback-resumed.log) · [样本复核命令](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/check_leaf_samples.py) · [恢复复核结果](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-check-resumed.log)
- 逐叶提取及分叉还原使用同一份冻结原始数据。 [二进制解码](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/extract_cache.py) · [逐叶 JSONL](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/leaf-inventory.jsonl) · [分叉树](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/trees.json) · [停止路径明细](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/stops.json) · [拒绝明细](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/rejections.jsonl) · [报告生成](../../../../../.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/render_report.py)
