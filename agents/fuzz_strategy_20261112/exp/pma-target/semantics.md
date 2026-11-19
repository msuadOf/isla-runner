# 原子与非对齐访问：标准、香山和 Sail 的行为对照

2026-11-15；任务：[brief-sem.md](brief-sem.md)。本轮只调查和写方案，不改生产代码、配置或 IR，不提交。

## 先说结论

**原子权限应该在 Sail 补上。** RISC-V 允许每段内存分别声明“支持哪些 AMO”和“支持不支持 LR/SC”。香山把两者合在 PMA 的 `atomic` 位里：对齐的 LR 访问 `atomic=false` 区域报 cause **5**，SC／AMO 报 **7**。Sail 已有 LR/SC 的 `reservability` 属性，但 AMO 仍只检查可读、可写；设备区即使不支持 AMO，也可能被模型接纳。这是模型缺少标准规定的 PMA 能力，应补通用的 `atomic_support` 检查，再用配置描述香山，不能在模型里写死“设备都不能原子访问”。

**普通非对齐访问不能统一改成 `alignment_fault`。** 当前香山：可缓存 DRAM 允许普通非对齐 load/store；PMA 不可缓存区和页表 PBMT=IO 区报 **access fault（5／7）**；页表 PBMT=NC 的普通内存报 **address-misaligned（4／6）**。NC 是页表为本次访问选择的内存类型，不等于所有 `cacheable=false` 的 PMA 区域。

| 区域／访问类型 | 应表达的 `misaligned` 值 | 依据与限制 |
| --- | --- | --- |
| 可缓存 DRAM，PBMT=PMA | `no_fault` | 香山普通非对齐访问由硬件完成；RISC-V 允许这样实现。还须打开 Sail 全局支持。 |
| PMA 不可缓存的设备区、PMA 放行但未接设备的低端地址 | `access_fault` | 香山将 `!PMA.c` 归为 MMIO，非对齐报 5／7；标准允许，并建议对有副作用区域这样处理。 |
| 页表 PBMT=IO，即使物理地址位于 DRAM | 本次访问应采用 `access_fault` | 不能通过改整段 DRAM 的静态 PMA 来表达。 |
| 页表 PBMT=NC 的普通内存 | 本次访问应采用 `alignment_fault` | 香山的实现选择；标准允许。当前 Sail 静态 PMA 不能按每个映射分别对齐。 |
| PMA 禁止读写的空洞 | `no_fault`，同时 R/W/X=false | 权限检查本来就报 5／7；不应让 `alignment_fault` 抢先把权限错误改成 4／6。 |

**但上述是目标语义，不是现在改一张表就能保证生效。** Sail 通常先把非对齐 load/store 拆成对齐的小访问，再检查 PMA，原始访问的“不对齐”已经消失。因此只把设备区从 `no_fault` 改成 `access_fault`，仍可能成功。不能据此宣称配置已经对齐；需要另补检查原始访问的模型能力，或暂将这些 testcase 单列为已知差异。

还有两处容易漏掉：

- Sail 的 `Atomic(op, …)` **已经携带 AMO 操作种类**，PMA 中“先扩展 MemoryAccessType”的 TODO 已过时；最小方案可直接复用。
- Sail SC 的正常写回把 `StoreConditional` 变回了 `Store`，可能绕过 `reservability`；全局开启非对齐后，SC 也可能在原始宽度检查前被拆分。补原子权限时应一起修通这两条调用路径，不能只取消字段注释。

## 1. 版本、范围和读法

- 香山：`difftest-xiangshan/xiangshan`，HEAD `3f20ac89e9310aa36a4cbc29160bdf6f1a878671`；源码无本轮改动，内部 difftest 有既存修改。本轮不改它。
- Sail：`sail-riscv`，HEAD `12ce9bba40a8ff186738a91fe26f50fde13108c9`；本轮只读。
- 标准：官方 `riscv/riscv-isa-manual` 发布快照 **`riscv-isa-release-facc545-2026-11-09`**，commit `facc5459c11526977f70f58acb82a0b25dc4e73f`。下文标准出处均固定到该快照；特权部分标题为 **Machine-Level ISA, Version 1.13**。发布快照日期不代表其中每个扩展新获得了批准，也不代表香山实现了其中全部可选扩展。
- 行号对应本次读取的源码。为避免长路径影响阅读，`X/` 表示 `difftest-xiangshan/xiangshan/src/main/scala/`，`S/` 表示 `sail-riscv/model/`；两者都从仓库根解释。
- 结论默认指合法的标量指令、无触发器干扰、地址翻译和 PMP 允许。向量、CBO、页表隐式访问不套用普通标量结论；有多种错误时须另看异常优先级。
- 本机 M/Bare 小探针及限制见 [实测证据](sem-evidence/probes.md)。未运行 Sail／Isla、cargo 或 scheduler，未触碰 T1 和其他工作树；没有新增生产实现。

## 2. 标准到底规定什么

### 2.1 原子支持分两类，不是一项“可读写”权限

官方出处：[Physical Memory Attributes／Supported Access Type PMAs／Atomicity PMAs](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L2936)，特别是 `:2978–3075`。

原文：“Support for atomic instructions is divided into two categories: LR/SC and AMOs.” AMO 支持级别为 `AMONone`、`AMOSwap`、`AMOLogical`、`AMOArithmetic`，后一级包含前一级；Zacas 另加 `AMOCASW/D/Q`。例如，一个区域可以允许普通读写，却不允许 AMO；也可以只允许 swap 和位运算，不允许 add/min/max。

LR/SC 则用 `RsrvNone`、`RsrvNonEventual`、`RsrvEventual` 表达。`RsrvNone` 不支持 LR/SC；后两者支持，但只有 `RsrvEventual` 提供满足约束的循环最终成功保证。这不意味着任意一次 SC 必须成功。

**标准规定的是按区域声明并遵守能力；哪些区域支持什么由平台决定。** 不能从“有 A 扩展”推出所有地址都支持 AMO，也不能从“设备区”推出标准一律禁止 AMO。AMO 支持和 LR/SC 支持在标准上独立；香山用一个布尔位控制两者，是该实现的选择。

PMA 一般规则原文：“Precisely trapped PMA violations manifest as instruction, load, or store access-fault exceptions”（[同文件 `:2889–2899`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L2889)）。故本模型采用精确陷入时，不支持的 LR 对应 load access fault **5**，SC／AMO 对应 store/AMO access fault **7**，不是 illegal instruction，也不是普通 SC 失败返回值。

这里要保留标准限定：精确 PMA 陷入是强烈建议；规范也允许某些旧总线以不精确 bus-error 中断报告失败。不能把“所有平台必须精确报 5／7”写成无例外强制要求。当前香山和 Sail 的精确异常路径适用上面的 5／7 分类。

### 2.2 普通非对齐 load/store：标准允许多种结果

官方出处：[RV32I／Load and Store Instructions `:684–758`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/unpriv/rv32.adoc#L684)，规则同样用于 RV64 对应普通访存。

原文：“may either complete execution successfully or raise an exception”；异常可以是 address-misaligned，也可以是 access fault。如果不应由软件拆成小访问来模拟，例如区域访问有副作用，可以改报 access fault。

因此三种情况都可能符合标准：DRAM 非对齐成功、NC 非对齐报 4／6、MMIO 非对齐报 5／7。标准没有要求所有不可缓存内存都使用同一种异常，也不保证普通非对齐访问是一个不可分割的内存操作。

[Svpbmt `:14–36`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/svpbmt.adoc#L14) 分别定义NC为不可缓存、幂等的普通内存，IO为不可缓存、非幂等的I/O，并明确“Implementations may override additional PMAs not explicitly listed”。因此页表属性还可能改变非对齐、原子等能力；香山在PBMT=NC／IO拒绝原子访问不能仅凭底层DRAM的atomic=true就判成标准错误。

[Idempotency PMAs `:3261–3287`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L3261) 的说明建议：非幂等区域的非对齐访问 **should raise access-fault exceptions rather than address-misaligned exceptions**，避免软件拆分引入额外副作用。这里是说明性建议，不是“全部 I/O 必须报 access fault”的硬性规则。

### 2.3 AMO、LR/SC 和 Zama16b 的对齐要求

- [Zaamo／AMO 对齐 `:16–39`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/unpriv/zaamo.adoc#L16)：通常要求自然对齐；不满足时产生 address-misaligned 或 access fault。MAG 可放宽其中部分要求。
- [Zalrsc／LR/SC 对齐 `:74–88`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/unpriv/zalrsc.adoc#L74)：LR/SC 必须自然对齐；非对齐不能拆分后正常成功。
- [Misaligned Atomicity Granule PMA `:3077–3118`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L3077)：MAG 是保证某范围内的非对齐访问仍为一个原子内存操作的属性；适用指令和宽度有明确范围。**LR/SC 不受 MAG 放宽，向量访存也不因此获得原子保证。**
- [Zama16b](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/unpriv/zama.adoc)：实现该扩展时，符合条件的主存访问在同一自然对齐 16 字节范围内获得非对齐原子性保证。它是可选扩展，不能因香山能完成普通非对齐 LD/SD，就推断其实现了 Zama16b。当前 AtomicsUnit 对非对齐 AMO 提前报错，故本报告不为香山声明该扩展。

### 2.4 多种错误同时存在时，别把实现选择误报成标准错误

[Machine Cause `:1930–1947`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L1930) 明确允许 address-misaligned 比 page/access fault 优先，也允许反过来。标准中的“First encountered page fault or access fault”也提醒：拆分顺序会影响先遇到哪个错误。

[Machine Trap Value `:1995–2029`](https://github.com/riscv/riscv-isa-manual/blob/facc5459c11526977f70f58acb82a0b25dc4e73f/src/priv/machine.adoc#L1995)：平台可以规定哪些异常将 tval 置零。写入有效地址时，即使是物理权限错误，分页下仍填**出错虚拟地址**；非对齐访问中途失败，则填出错部分的虚拟地址，不一定是整条访问的起点。

## 3. 香山当前源码：异常在哪里产生

### 3.1 实际使用的是新 LSU，不是旧 MisalignBuffer

`X/xiangshan/mem/MemBlock.scala:513–515` 实例化 **NewLoadUnit／NewStoreUnit**。在当前源码中没有 `LoadMisalignBuffer`／`StoreMisalignBuffer` 的类定义或实例；`mem/Bundles.scala:336–347,427` 留有旧接口名和注释，不能拿它们推断当前硬件行为。

`X/xiangshan/Parameters.scala:197–198` 的两个 `EnableHardware*Misalign` 默认 true；`:831–832` 还导出它们。但当前新 LSU 的拆分和异常公式直接见下文，不能只凭这两个开关推断区域行为；本轮未找到新流水线用它们包住这些公式。旧 `backend/fu/CSR.scala:556–575` 的复位拼值也不能替代当前实例化路径证据。

### 3.2 对齐的原子访问：PMA／PMP 检查后，在 AtomicsUnit 返回异常

| 环节 | 当前源码与作用 |
| --- | --- |
| PMA 地图 | `X/system/SoC.scala:59–73`：低端区 `atomic=false,c=false`；`[0x80000000,0x80000000000)` 为 `atomic=true,c=true`。TOR 边界按已有平台报告解释，不能把表项地址当区间起点。 |
| 访问类型 | `X/xiangshan/cache/mmu/MMUBundle.scala:372–382`：LR=`atom_read`；SC／AMO=`atom_write`，`isAmo` 包含 SC。 |
| PMA 属性检查 | `X/xiangshan/backend/fu/PMA.scala:212–218`：LR 在 `!atomic` 时设置 `resp.ld`；SC／AMO 在 `!atomic` 或 `!w` 时设置 `resp.st`；`!c` 另产生 `mmio`。 |
| 合并权限 | `X/xiangshan/backend/fu/PMP.scala:591–617` 合并 PMA／PMP 响应；`mem/MemBlock.scala:767–778,1233–1238` 接到 AtomicsUnit。M 态也不能绕过 PMA。 |
| 发起翻译 | `X/xiangshan/mem/pipeline/AtomicsUnit.scala:500–505` 根据 LR 或其他原子选择上述命令。 |
| 形成异常 | 同文件 `:297–320` 的 `s_pm`：PMA/PMP 拒绝，或 PMA 不可缓存、PBMT=IO/NC，停止访问并形成 LR cause5、SC／AMO cause7。PBMT=NC 即使落在 atomic=true 的 DRAM，也被拒绝。 |
| tval | 同文件 `:258–260,473–479` 保存并上送 `fullva`；`NewCSR/NewCSR.scala:902` 接入；`NewCSR/CSREvents/TrapEntryMEvent.scala:60,69–97` 将内存异常地址写到 tval。M/Bare 下它就是访问地址；分页时为虚拟地址。 |

异常编号来自 `X/xiangshan/package.scala:693–709`：4／5 是 load misaligned／access fault，6／7 是 store/AMO misaligned／access fault；页错误为13／15。

**非对齐原子访问有一个重要例外：先报 4／6。** `AtomicsUnit.scala:263–292` 一旦发现不对齐，直接转 `s_finish`，不进入 `s_pm`。所以当前源码下，非对齐 LR 报4、非对齐 SC／AMO 报6，**即使地址在 MMIO**。`:321–323` 虽有“MMIO 原子先报 access fault”的注释和清位逻辑，却不能覆盖没有进入该状态的访问。本轮 MMIO 非对齐原子探针印证了 4／6；不能只摘这句注释声称报5／7。

### 3.3 普通标量 load/store：PMA 不可缓存、PBMT=IO 与 PBMT=NC 分开处理

| 输入条件 | load 的源码结果 | store 的源码结果 | 检查位置 |
| --- | --- | --- | --- |
| 可缓存 DRAM、PBMT=PMA、非对齐 | 不因对齐产生异常 | 不因对齐产生异常 | `NewLoadUnit.scala:929–952`；`NewStoreUnit.scala:622–650` |
| PMA.c=false、PBMT=PMA、非对齐 | `afUnalignMMIO`，cause5 | `afUnalignMMIO`，cause7 | 同上 `:930,937,941–952`／`:623,630–650` |
| PBMT=IO、非对齐 | cause5 | cause7 | 同一 `isMMIO` 公式 |
| PBMT=NC、非对齐，PMP允许 | `am`，cause4 | `am`，cause6 | 同上 `:929,943,951`／`:622,633,649` |
| PMA/PMP 禁止访问 | access fault5 | access fault7 | 同上 `:927,935,941`／`:617,627,632`；NC 的 `am` 受权限错误抑制 |
| 仅 atomic=false，但 c=true 且允许普通读写 | 不因 atomic 位拒绝普通 load | 不因 atomic 位拒绝普通 store | `PMA.scala:214–215` 的 atomic 检查只针对原子命令；与非对齐能力不是一回事 |

MMIO／NC 错误在正常进入 uncache 事务前已被标记。`NewStoreUnit.scala:638,748–750` 对异常停止正常 DCache 路径并写回；load 的异常／结果合并在 `NewLoadUnit.scala:1430–1439`。不是先向设备发几个小读写，再由设备碰巧拒绝。

向量是另一类：`NewLoadUnit.scala:936`、`NewStoreUnit.scala:628` 将 uncache 向量访问列为 access fault，**即使自然对齐**。不能把上表当作向量通用配置结论。

### 3.4 硬件怎样拆分，跨页／跨 PMA 边界怎么办

普通可缓存访问在一个16字节 bank 内可以直接取数；跨16字节边界时，新流水线生成头尾两次访问，最后拼接。证据：

- load：`NewLoadUnit.scala:261–319,325–328` 检查自然对齐和跨 bank；`:654–669` 将尾地址设置为下一个16字节边界，尾部**重新查询 TLB**；`:1388–1439` 合并结果及异常。
- store：`NewStoreUnit.scala:155–202` 检查跨16字节和跨4KiB；`:370–381` 生成尾访问；`:399–414` 等待两部分翻译，并将跨页第二物理地址交给 UnalignQueue；`:754–774` 合并头尾异常。

因此跨页本身不必异常。两页有效、权限允许且都为可缓存内存时，可以完成；第二页无效则按对应翻译错误报13／15，PMP/PMA不允许则报5／7。头部已有异常时优先保留头部，否则保留尾部；tval 跟随失败部分，见 load `:1433–1444,1688–1695`、store `:762–774,824–831`。本轮没有新增分页实测。

当前 PMA 边界以4KiB粒度安排，跨边界的普通小宽度访问也会跨16字节边界，故头尾各自接受翻译／PMA 检查。跨到 MMIO 部分报5／7；跨到禁止区域同样报5／7；两边都允许缓存访问时不因“表项不同”自动失败。当前地图没有专供本轮验证的“两侧都可缓存”边界，最后一种只是流水线推论。

不要把 `PMA.scala:244` 的 `aligned` 直接读成“自然对齐检查”：它调用 `PMP.scala:248–260`，主要判断所检查的访问是否完整符合条目边界；当前 `lgMaxSize=4` 不大于4KiB平台粒度时直接为 true。普通自然对齐由新 LSU 的上述公式另查。本轮尚未执行DRAM顶界跨界探针；尾部拒绝、tval和部分写入的上述结论属于源码分析，不是动态验证。

## 4. Sail 现在做什么，差在哪里

| 场景 | 标准 | 香山当前行为 | Sail 当前行为／差异 |
| --- | --- | --- | --- |
| 对齐 AMO，R/W=true，AMONone | 不支持该 AMO；精确 PMA 陷入为7 | atomic=false 时7 | `S/sys/mem.sail:104–106` 仅查R/W，可能执行成功；**缺少标准能力** |
| 对齐 LR，RsrvNone | 不支持 LR，精确陷入为5 | atomic=false 时5 | `mem.sail:102` 正确检查 readable 与 reservability；可配置对齐 |
| 对齐 SC，RsrvNone | 不支持 SC，不能成功写入 | atomic=false 时7 | `mem.sail:103` 有规则，但正常写回可能绕过，见下文 |
| DRAM 普通非对齐 LD/SD | 允许完成，普通访问不自动保证原子性 | 硬件完成 | 全局开关开且 PMA 允许时通常拆分完成；单核具体值可能对齐，拆分方式并不相同 |
| MMIO 普通非对齐 LD/SD | 允许 access fault，副作用区域建议如此 | 5／7 | PMA 有 AccessFault 枚举，但拆分后可能不再检测到不对齐；单改配置不足 |
| PBMT=NC 普通非对齐 LD/SD | 允许4／6 | 4／6 | 当前物理检查拿不到本次 PBMT 类型，静态 PMA 不足以逐映射对齐 |
| 非对齐 LR／AMO | 没有对应放宽时必须异常 | 4／6，MMIO也如此 | LR 在虚拟入口查对齐；AMO 在执行函数查对齐，二者均提前异常 |
| 非对齐 SC，全局支持开启 | 仍必须异常 | 6 | 原始 SC 可能先拆成小访问，不能保证在拆分前报6；属于模型缺口 |
| 跨页／边界途中失败 | 异常与 tval 跟随出错部分；可能存在部分写入 | 检查头尾并合并异常 | 小访问逐次翻译／检查，tval可随拆分粒度不同；中途失败前已写入的部分可能不同 |

### 4.1 真实调用顺序解释了为什么配置不一定有效

1. `S/sys/vmem_utils.sail:111–133,182–189`：普通访问先查全局开关；关闭时报4／6，开启则进入拆分。LR 在 `:125–129` 无论全局开关如何都检查原始宽度。
2. 同文件 `:30–43,70–90`：`allowed_within_exp=0` 时，非对齐访问通常按起点能满足的对齐宽度拆分；也可选择逐字节。默认配置见 `sail-riscv/config/config.json.in:89–94`：支持开启、非逐字节、地址递增、`allowed_within_exp=0`。本轮没有根据该默认值猜测任何旧IR的真实构建参数。
3. `vmem_utils.sail:138–153,189–225`：每个小访问分别翻译后进入物理访存。例：8字节 LD 从 `0x38004001` 开始，可能拆成8次1字节读取；PMA 检查到的每次访问都是对齐的。
4. `S/sys/mem.sail:75–106`：PMA 按**本次物理地址和本次宽度**判断不对齐，先查 misaligned_fault，再查权限。`S/sys/pma.sail:107–123` 要求某一条目完整包含这次访问；无匹配即 access fault。
5. `mem.sail:171–184,199–206,264–271`：PMP与PMA合并后，才分派具体设备或 RAM。cacheable/coherent 当前不驱动执行，见 `pma.sail:68–71`。

`allowed_within_exp` 可以让某些原始宽度不拆分，从而使 PMA 的非对齐配置生效；但它是**全局范围参数**，最大为11，只覆盖一部分地址，跨该范围仍拆分。调大它不是完整解决办法，也不能借此宣称实现了 MAG／Zama16b；AMO入口和区域范围都没有相应能力。

当前 PBMT 源码可核实的是 `S/sys/vmem_pte.sail:74–103` 对扩展启停和 PTE 编码的检查。本轮通读的 `vmem.sail`／`vmem_ptw.sail` 和物理API没有将PBMT作为每次访问的PMA覆盖参数传入；不能仅凭“配置支持 Svpbmt”就声称 NC／IO 的异常选择已实现。

### 4.2 SC 的两处缺口，需要与“已有规则”分开记

`S/extensions/A/zalrsc_insts.sail:68–89` 以 `StoreConditional(Data)` 调用 `vmem_write`。但 `S/sys/vmem_utils.sail:208–227` 分为两路：

- reservation 不匹配：`:216` 用原访问类型调用 `phys_access_check`，因此会检查 `reservability`，之后才允许返回 SC 失败。
- reservation 匹配：`:220–225` 走 `mem_write_ea` 和 `mem_write_value`。后者经 `S/sys/mem.sail:309–311,301–305` **重新构造 Store(payload)**，再进入 `checked_mem_write`；`StoreConditional` 身份丢失，PMA只检查 writable。`mem_write_ea:246–250` 也不补这项权限检查。

所以“LR/SC 都已按 reservability 检查”只描述了 `pmaCheck` 的分支，不覆盖所有调用路径。当前可复用结论应修订为：**LR 有实际检查，SC 规则已有但成功写回路径存在漏检**。这不是本轮动态反例；没有运行 Sail／Isla。

此外，`vmem_write_addr:182–189` 没有像LR一样对 `res=true` 先查原始宽度。后面的 `mem_write_ea:248`／`mem_write_value_priv_meta:283` 只能检查拆分后的宽度。因此全局支持开启后，非对齐SC不能靠它们可靠拒绝。最终会返回失败、产生异常还是写部分数据，还受 reservation 外部实现和前态影响；本轮不把它泛化成“必定成功”。

## 5. 建议方案：只写，不实施

### 5.1 原子：补标准能力，同时保留已有标准行为

1. 在 `S/sys/pma.sail:66–92` 恢复 `atomic_support : AtomicSupport`，沿用现有枚举，不增加香山专用布尔语义。同步所有 PMA 构造／配置、文本输出和 Rust target 的 IR 值编码，避免新增字段使旧配置无法加载。
2. 在 `S/sys/mem.sail:pmaCheck` 的 `Atomic(op, …)` 分支，保留R/W检查，再检查 `op`／`width` 是否属于该区域支持级别。不支持时经已有 `accessFaultFromAccessType` 返回 `E_SAMO_Access_Fault`（7）。检查必须发生在读取／设备副作用之前，AMOCAS比较失败也不能绕过。
3. **无需扩展 MemoryAccessType。** `S/core/types.sail:106–113` 已有 `Atomic : (amoop, …)`；`S/extensions/A/zaamo_insts.sail:69,91–95` 已将操作传到读侧。旧TODO与当前结构不一致。swap、logical、arithmetic、CAS按标准级别和CAS宽度逐项匹配，不能只判断枚举是否非AMONone。
4. LR/SC 保持独立的 `reservability`，拒绝时分别为5／7。修正 `vmem_write_addr` 的SC正常写回路径，让原始 `StoreConditional` 类型持续传到权限检查；可复用现有显式 access 的 `mem_write_value_priv_meta`，并保持原有效特权级和元数据。也可在进入写回前统一查SC权限，须覆盖成功和失败两路。不要仅凭 `con=true` 把访问判为SC，因为AMO也使用这个标志。
5. SC 在拆分前加入原始宽度对齐检查，复用LR／AMO现有自然对齐语义；报 `E_SAMO_Addr_Align`（6）。不为普通LD/SD关闭硬件支持，不改已有异常编号与特权处理。
6. 香山配置映射：`atomic=false` → `AMONone`＋`RsrvNone`；支持经典A扩展AMO的DRAM至少 `AMOArithmetic`＋适当的reservability。若启用Zacas，按实际支持的CAS宽度配置更高等级，**不能凭 atomic=true 就推断最大CAS宽度**。未来其他平台仍可配置“AMO允许、LR/SC不允许”等组合。

兼容性：未配置新字段的旧平台应明确采用原来“支持其已启用AMO”的默认级别，保持既有接纳范围，不能默认为AMONone而让旧RAM全部拒绝。DRAM正常A扩展行为保留；只新增原来漏掉的区域／操作拒绝，以及SC标准对齐和权限检查。现有 corpus entry 不因字段／二进制变化整体作废，用 judge／`--check-samples` 按新语义重新确认。

后续实现的最小验证范围：一个只支持swap的RW区域、AMONone的RW区域、普通DRAM；检查LR／SC的RsrvNone与SC两条reservation路径；检查非对齐SC仍报6；CAS失败比较也须拒绝不支持的区域。本轮不实施、不运行这些模型测试。

### 5.2 非对齐：先按区域表达意图，再补通用检查能力

按当前香山九段地图，目标配置如下。表中值只针对普通标量访存，PBMT=PMA。

| 左闭右开物理区间 | 目标 `misaligned` | 其他必要属性 |
| --- | --- | --- |
| `[0,0x10000000)` | `access_fault` | RW、X=false；不可缓存；非普通RAM |
| `[0x10000000,0x20000000)` | `access_fault` | RWX；不可缓存 |
| `[0x20000000,0x38020000)` | `access_fault` | RW；不可缓存；CLINT仍按既定范围规则排除普通测试 |
| `[0x38020000,0x38021000)` | `access_fault` | RWX；不可缓存；真实后端仍可能独立拒绝对齐访问 |
| `[0x38021000,0x39002000)` | `access_fault` | RW；不可缓存 |
| `[0x39002000,0x3a000000)` | `no_fault` | R/W/X=false，靠权限产生access fault |
| `[0x3a000000,0x80000000)` | `access_fault` | RW；不可缓存 |
| `[0x80000000,0x80000000000)` | `no_fault` | RWX、可缓存、原子支持另配 |
| `[0x80000000000,2^48)` | `no_fault` | R/W/X=false |

设备区现写 `no_fault` 的目标语义不符，建议改为 `access_fault`，**不建议统一改成 `alignment_fault`**。但要与模型的“拆分前检查”能力配套实施／验证。只改配置、保留拆分绕过，不算完成对齐。

普通访存的补全方向：在决定／执行拆分时保留原始VA、原始宽度和每个物理部分的属性；在对非幂等区域产生小访问副作用前，按原始不对齐情况执行区域策略。跨页时不能拿起点PA加宽度代替第二页翻译，也不能为了预查第二页就悄悄改变已实现的异常优先级和部分写入行为。该改动比AMO字段大，应单独立项，先明确标准允许的选择，再实现可配置策略。

PBMT=NC／IO 需要把当前映射类型传到物理属性检查，用覆盖后的属性作决定；不能把DRAM的所有地址静态设为 `alignment_fault` 来模拟NC。当前不能准确对齐的访问先分类，不改Sail现有标准允许行为来凑香山结果。

## 6. testcase 的分类和 mismatch 处理

后续接纳、变异、testcase生成与分类均应在 Rust `isarch` fuzz 主线实现；本轮没有改这些入口，也不开发历史Python fuzz管线。

| 输入类别 | 应怎样处理 |
| --- | --- |
| 合法DRAM、对齐原子、普通非对齐LD/SD | 保留；核对完整访问范围、页表与权限，不能仅看起始PA。 |
| AMONone区域的AMO、RsrvNone区域的LR/SC | 是有意义的异常测试，应保留或单列；模型补齐前标记明确的能力差异，不能把当前Sail成功结果直接指定为DUT期望。 |
| MMIO／设备非对齐，或PBMT=NC／IO | 单列访问类别和原因；当前普通RAM精确比较中排除或按已知mismatch分类。不可因emu GOOD／skip就判三方一致。 |
| 非对齐SC | 当前模型缺口分类；修复后按标准异常测试，不把拆分成功作为合法期望。 |
| 跨页／PMA边界 | 记录原始VA、宽度、每段翻译与属性、失败部分tval；结果须与选定平台策略匹配。对合法的异常优先级／部分写入差异单独过滤，不能过滤全部access fault。 |
| PMA禁止区 | 可保留5／7异常测试；与PMA放行但无实际设备的地址分开，后者的总线行为见physmap调查。 |
| reservation导致的SC失败 | 属于标准允许结果，应与异常、成功写回区分；单指令SC没有“必须成功”保证。 |
| CLINT和其他有副作用设备 | 遵循既定禁区／专项测试决定；不能把前态字节初始化当作设备状态还原。 |

匹配已知差异时，条件应包括访问种类、原始宽度、实际翻译／PMA/PBMT、Sail结果及DUT cause/tval；保存每类计数与代表。没有翻译到物理访问就已page fault的输入，不按“可能的设备PA”误过滤。Sail内部错误／不支持扩展另列，不混进架构异常。

## 7. 验证结论与历史记录修订

本轮完成标准原文与当前源码交叉核对，并运行有限本机探针；逐项命令、受测版本、结果与未测范围见 [证据](sem-evidence/probes.md)。动态结果只印证所测输入，不是全域等价证明，也不是Sail补丁验收。

对 [原设计](design.md) 第3节的两处描述补充适用边界：原“LR/SC要求非RsrvNone”是PMA分支规则，SC成功写回路径还须修通；原“PMA支持三类misaligned值”只说明字段和物理API能力，普通访问拆分后可能看不到原始不对齐。原设计保留，本报告给出当前调用链依据，不静默改写历史结论。
