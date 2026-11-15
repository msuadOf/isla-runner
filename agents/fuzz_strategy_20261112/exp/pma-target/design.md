# PMA 属性与 CLINT 禁区：调查和设计

> 2026-11-15 用户后续决定：PMA 只用 `[[pma_regions]]`，`atomic`／`backing` 直接作为同表可选字段；本文的命名空间及双写提案已撤回。后续禁区复用现有内存数组约束和配套配置，不再增加调用前置条件接口；本轮不实施。本文其余内容保留其原调查／简报范围，当前交付见 [impl-1-result.md](impl-1-result.md)。

2026-11-15。任务：[brief.md](brief.md)；执行边界：[plan.md](plan.md)。

## 先说结论

**当前实现已经支持大部分 PMA 明细属性，但归属不清楚：RISC-V 的配置类型、默认属性和香山相关的符号 size 默认上界放进了 `isla-lib`，编码又挤在混合多架构的 `target.rs`。推荐集中到 `isarch::target::riscv`，通用库只负责 TOML 装载、IR 值、约束和执行。** PMA 判断仍由 Sail 执行，不在 Rust 里重写一份。

**CLINT 禁区应独立于 PMA。推荐在物理访问检查之前施加范围约束，并在 corpus 导出、变异和 testcase 接纳时复查。** 默认保留 Sail 的 CLINT 访存模型；`plat_clint_size=0` 配完整禁区策略可作为后续性能对照。现有 `memory_regions.region_type="excluded"` 可以复用作后端保护，但它只覆盖实际到达内存后端的访问，不能独自完成这个要求。

例如，PTE 将某个虚拟地址翻译到 `0x38004000`：禁区规则应让这个输入不可满足，而不是把 PTE 的 PPN 改成别的值，也不是让模型产生一个 CLINT access fault 测试。约束会间接缩小 PTE/根页表指针的取值集合；寄存器仍是符号值，但探索范围已缩小，不能称为“没有额外约束的全符号探索”。

需要用户或 Claude 拍板的内容见第 8 节。主要选择是：禁区是否连物理检查前的翻译结果也覆盖，以及是否试验关闭 Sail 的 CLINT 访存窗口。CLINT 不纳入普通测试的方向已由用户确定。**本轮只给设计；没有据此修改任何基础配置。**

## 1. 依据、版本和验证边界

- 静态读取当前主检出：Isla `a9c1181adf2259add982b36e7f271f98fc395940`，Sail-RISC-V `12ce9bba40a8ff186738a91fe26f50fde13108c9`。调查期间主检出由其他会话更新；以下行号以本轮最后读取的文件为准。
- 香山属性来自当前 `difftest-xiangshan/xiangshan` 的 SoC／PMA 源码，对应已有调查的 `3f20ac89e9`。硬件执行结论引用 [physmap/result.md](../physmap/result.md)，本轮没有新增 DUT/NEMU 实验。
- 对照了 [香山平台参数](../../../pathmerge_remote_20261110/xiangshan-platform-params.md)、[全符号基础配置](../../../pathmerge_remote_20261110/fullsym-base-config.md) 和当前 `isla/configs/riscv64_xiangshan_fullsym.toml`。
- 本轮只做源码核对、设计和文档检查，没有运行 cargo、isarch、scheduler 或 DUT，没有修改 Sail、IR、Isla 源码／配置，没有进入 T1 或其他工作树，没有提交。
- 下文路径均相对仓库根。行号是静态证据，不是动态 PASS。新配置、接口和测试名均为提案。

## 2. 现状：哪里通用，哪里属于 RISC-V

| 位置 | 当前行为与归属 |
| --- | --- |
| `isla/isla-lib/src/config.rs:166–220,303–337` | 定义 `PmaMisalignedFault`、`PmaReservability`、`PmaAttributes`、`PmaRegionConfig`、`PmaSize`。它们直接镜像 Sail-RISC-V PMA，属于 target 配置。尤其 `SYMBOLIC_SIZE_DEFAULT_MAX=0x80000000000` 来自旧香山 emu 观察，不是通用 Isla 常量。实际 size 约束为闭区间，注释里的 `[4KiB,2^43)` 不精确。 |
| 同文件 `:223–299` | `from_alias`、`detailed_default` 定义 ram/rom/mmio/hole 属性组合；属于 RISC-V 适配约定，不能让任意 Sail 模型被迫继承。 |
| 同文件 `:844–1008` | `get_pma_regions` 解析、拒绝未知字段、检查非空／溢出／重叠，按 base 降序输出。字段及别名语义应迁出；整数解析、区间校验这类无 ISA 含义的工具可留通用层。符号 size 用最大值保守检查重叠。 |
| 同文件 `:2655–2656,2741` | `ISAConfig.pma_regions` 和装载接线让通用配置结构依赖 RISC-V 类型；也应迁移。 |
| `isla/src/isarch/target.rs:57–87` | 已有 `Target` trait，却直接暴露 `PmaRegionConfig`、PMA size 绑定；这是跨架构接口泄漏。不能只移动 helper 后留下这些依赖。 |
| 同文件 `:742,878–1050` | 已有 `RISCV` trait、`RV32`、`RV64`、`ARM`，**已有承载对象，没有独立的 riscv 子模块**。RV32 solve-state 当前会 panic，不能承诺本设计已验证 RV32。 |
| 同文件 `:1159–1275` | 构造 `Val::List/Struct/Enum` 的机制通用；`PMA_Region`、字段 `attributes/base/size`、`NoFault/RsrvNone` 等名字及其含义是 Sail-RISC-V 绑定。按 IR 类型核对并报错的策略应保留。 |
| 同文件 `:1283–1347` | 具体 PMA 写 `default_registers`；符号 size 在本次 solver 声明、加上下界后写执行寄存器。`pma_regions` 经 zencode 得到 `zpma_regions`，不是跨模型可约定的固定名字。 |
| `isla/src/isarch_main.rs:642–661,839–851` | CLI 提前注入具体表，符号表交给 RV64；这里应只选择 target、调用 target 初始化，不解析 PMA 含义。 |
| `isla/src/isarch/exec.rs:1773–1816` | setup_pre_state 之后、首次 SAT 检查和 checkpoint 之前注入符号属性并加初态约束；生命周期正确，应通过通用 target 初始化接口保留。 |
| `isla/src/isarch/target.rs:552–563`；`isla/src/isarch/path_cache.rs:431,687–693` | 符号 size 的模型值输出和缓存恢复也引用 target 的 PMA 绑定；迁移必须一起处理。 |
| `isla/src/isarch/memory_builder.rs:5–55,153–230` | builder 依赖 `RISCV/RiscvPte`，会建页表，还默认添加 Spike 地址的 CLINT 零区域；它本来就不是通用内存 builder。搬到 riscv 范围或明确命名，普通区间装配可继续复用 `Memory`。 |
| `isla/src/isarch/memory_model.rs:1–29,244–249,309–315` | 字节数组和排除区间约束可以通用；当前小端、reservation 行为及 RV64 64 位安装方式属于 RISC-V 使用方式。本轮只拆 PMA，不顺带重构整个数组模型。 |
| `isla/isla-lib/src/memory.rs:1291–1335` | `smt_excluded_constraint` 仅按地址、长度、排除区间构造约束，不解释 PTE、CLINT 或 PMA，可留通用库。 |

当前基础配置已经包含九段 PMA，低地址第一段现在是 **RW、X=false**。physmap 报告中的“第一段仍为 hole”只对应它调查时的旧配置，不能继续当作当前缺陷。当前配置把多个低端区间设为 `attr="mmio", misaligned="no_fault"`；这不会自动创建对应设备，更不能据此声称设备非对齐行为已对齐。

### 现有别名必须原样兼容

下表来自 `config.rs:228–278`。T/F 表示 true/false；R/W/X、C/coh、读写幂等均按列中顺序。

| attr | R/W/X | C/coh | 读／写幂等 | CBO.zero | misaligned | reservability | device tree |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ram | T/T/T | T/T | T/T | T | no_fault | eventual | T |
| rom | T/F/F | T/T | T/T | F | no_fault | none | F |
| mmio | T/T/F | F/T | F/F | F | alignment_fault | none | F |
| hole | F/F/F | F/F | F/F | F | no_fault | none | F |

解析顺序是“别名底座 → 逐项明细覆盖”，`mmio + executable=true` 合法。没有 attr 时，除 `include_in_device_tree=true` 外使用 false／NoFault／None 底座，并要求至少一个明细字段。迁移保持这些旧语义；不要顺便把 rom 改成可执行，也不要把 mmio 的 coherent 改成 false。旧 attr 没有 atomic 字段，迁移后应保留“未声明”，不能凭 ram/mmio 名字补出新的执行限制。

## 3. Sail 能表达什么，实际检查什么

依据 `sail-riscv/model/sys/pma.sail:21–104`、`sys/mem.sail:75–185`。必须区分“有字段”“会检查”“能复现硬件行为”。

| 属性 | Sail 表达／执行情况 | 与香山对齐的限制 |
| --- | --- | --- |
| R/W/X | 有三个 bool；`pmaCheck` 按访问类别检查，拒绝时返回对应 access fault | 可配置；跨界访问须整段命中某个 PMA，不能只检查起点。 |
| cacheable／coherent | 两个 bool；PMA 注释明确当前不影响执行 | 不能模拟缓存、uncache 总线路由、一致性或 MMIO skip。香山 `PMA.scala:217` 用 `!cfg.c` 产生 mmio，Sail 设备分派却只看 CLINT/HTIF 地址。 |
| read_idempotent／write_idempotent | 有 bool，当前读取位置主要为 PMA 文本输出 | 不能表达设备读清零、写触发动作等副作用。不能由“不可缓存”推导“非幂等”。 |
| atomic 支持类型 | 声明 `AMONone/AMOSwap/AMOLogical/AMOArithmetic/AMOCASW/D/Q` 枚举，**PMA record 的 atomic_support 字段被注释** | `mem.sail:104–106` 的 AMO 只检查 R&W，默认所有 AMO 都支持。香山低端 atomic=false 无法靠现有 PMA 表准确表达。设 reservability=none 只限制 LR/SC，挡不住 AMO。 |
| reservability | none/non_eventual/eventual；LR/SC 要求 R 或 W 且非 none | 不区分 eventual 成功保证，也不模拟硬件 reservation 粒度／失效时机。与 atomic 独立。 |
| misaligned | no_fault/access_fault/alignment_fault；PMA 检查物理地址和本次宽度 | 还受全局 `plat_enable_misaligned_access` 和 LR/SC/AMO 检查影响。普通访存可能先拆成小访问，PMA 看到的是拆分后的宽度。 |
| supports_cbo_zero | bool，CBO.zero 检查 W 和该位；manage 检查 R 或 W | 不能由此推出缓存时序／一致性正确。 |
| include_in_device_tree | 有 bool；只控制设备树输出 | 不影响权限和设备分派。 |
| 非对齐原子粒度、内存排序 PMA | 注释 TODO，没有可用字段 | 留模型侧建议，不能在 target 自造异常。 |

Sail 的 PMA 匹配是列表中首个完整包含访问区间的条目（`pma.sail:107–123`）；无匹配产生 access fault。设置 `attr="hole"` 会保留这类异常测试，正因如此，**hole 不能代替“不考虑这段地址”**。

香山本身的 `PMAConfigEntry` 只有 c/atomic/a/x/w/r 等字段（`xiangshan/backend/fu/PMA.scala:42–52`），没有每段 misaligned、coherent、幂等或 eventual 属性。普通非对齐开关见 `xiangshan/Parameters.scala:197–198`。不能把 Sail 别名中这些值记成已查明的香山硬件属性。

模型侧建议单列：补上真正参与 AMO 检查的 atomic_support 和操作类型；区分需要的 LR/SC 保证；评估 PBMT/uncache 的可观察行为；需要设备专项时建具体设备模型；需要时补非对齐原子粒度和排序规则。以上都应另立模型任务，按标准和实现证据审查，本轮不改标准行为。

## 4. 配置提案：属性表、设备接线和测试范围分别表达

推荐新写法为 `[[targets.riscv.pma_regions]]`。旧 `[[pma_regions]]` 原样接纳，由 RISC-V target 负责解释；两种同时出现时报冲突，不暗中拼表。现有 includes 的数组整体替换规则不变。

新条目保留所有旧字段，增加两类 target 元数据：

- `atomic: bool`：平台是否允许当前已启用 ISA 的原子访问；可以省略，表示旧配置未声明。将来若需要细分，再增加与 Sail 枚举对应的 `atomic_support`，不能由 true 推出支持所有 Zacas 宽度。
- `backing = "memory" | "device_bus" | "denied"`：供 testcase 分类。device_bus 表示该平台总线范围，可能是设备也可能未接设备；不是“整段都有 MMIO 设备”的断言。denied 要求 R/W/X 全 false；它仍产生模型异常。字段不参与 Sail MMIO 分派。

**atomic 当前只记录硬件能力和 testcase 支持范围，不编码成不存在的 Sail 字段。** 启动／报告明确列出未建模属性。若用户要求“模型必须检查 atomic”，直接报不支持；不能悄悄用 R/W 或 reservability 近似。对模型允许而硬件不支持的 atomic 输入，硬件测试阶段记录 `unsupported_model_atomic_pma` 并跳过，不能修改期望异常后声称 judge 通过。

九段范围来自 `system/SoC.scala:59–73`；TOR 条目反转和优先级另见 `backend/fu/NewCSR/CSRPMA.scala:81–82`、`PMA.scala:241–263`。合并同属性邻段后的表如下。CLINT 位于第三段，PMA 本身不挖掉它。

| name | [base,end) | size | R/W/X | cacheable | atomic | backing |
| --- | --- | --- | --- | --- | --- | --- |
| xs0 | [0,0x10000000) | 0x10000000 | RW | F | F | device_bus |
| xs1 | [0x10000000,0x20000000) | 0x10000000 | RWX | F | F | device_bus |
| xs2 | [0x20000000,0x38020000) | 0x18020000 | RW | F | F | device_bus |
| xs3 | [0x38020000,0x38021000) | 0x1000 | RWX | F | F | device_bus |
| xs4 | [0x38021000,0x39002000) | 0xfe1000 | RW | F | F | device_bus |
| xs5 | [0x39002000,0x3a000000) | 0xffe000 | — | F | F | denied |
| xs6 | [0x3a000000,0x80000000) | 0x46000000 | RW | F | F | device_bus |
| xs7 | [0x80000000,0x80000000000) | 0x7ff80000000 | RWX | T | T | memory |
| xs8 | [0x80000000000,0x1000000000000) | 0xf80000000000 | — | F | F | denied |

下面是完整九段的**提案示例，不是当前可执行配置**。它明确列出 R/W/X、cacheable、atomic 和 misaligned。其余属性严格继承上面的旧别名表。低端 `alignment_fault` 是保守的 Sail 测试配置，DRAM `no_fault` 配合普通非对齐支持；**低端未逐设备验证，不作为硬件事实**。它与当前基础配置的低端 no_fault 不同，实施第一步只移动代码时必须保持原配置，不能同时切这个选择。

```toml
[[targets.riscv.pma_regions]]
name = "xs0"
base = "0x0"
size = "0x10000000"
attr = "mmio"
readable = true
writable = true
executable = false
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs1"
base = "0x10000000"
size = "0x10000000"
attr = "mmio"
readable = true
writable = true
executable = true
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs2"
base = "0x20000000"
size = "0x18020000"
attr = "mmio"
readable = true
writable = true
executable = false
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs3"
base = "0x38020000"
size = "0x1000"
attr = "mmio"
readable = true
writable = true
executable = true
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs4"
base = "0x38021000"
size = "0xfe1000"
attr = "mmio"
readable = true
writable = true
executable = false
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs5"
base = "0x39002000"
size = "0xffe000"
attr = "hole"
readable = false
writable = false
executable = false
cacheable = false
atomic = false
misaligned = "no_fault"
backing = "denied"

[[targets.riscv.pma_regions]]
name = "xs6"
base = "0x3a000000"
size = "0x46000000"
attr = "mmio"
readable = true
writable = true
executable = false
cacheable = false
atomic = false
misaligned = "alignment_fault"
backing = "device_bus"

[[targets.riscv.pma_regions]]
name = "xs7"
base = "0x80000000"
size = "0x7ff80000000"
attr = "ram"
readable = true
writable = true
executable = true
cacheable = true
atomic = true
misaligned = "no_fault"
backing = "memory"

[[targets.riscv.pma_regions]]
name = "xs8"
base = "0x80000000000"
size = "0xf80000000000"
attr = "hole"
readable = false
writable = false
executable = false
cacheable = false
atomic = false
misaligned = "no_fault"
backing = "denied"
```

新写法继续支持 `coherent`、读写幂等、`reservability`、`supports_cbo_zero`、`include_in_device_tree` 明细覆盖，以及 `size="symbolic"/size_bounds`。平台固定表用具体 size；符号边界实验保留旧默认范围以兼容，并提示它是历史默认。新配置推荐显式 bounds。不要把默认范围改成平台 PA 位宽而无声改变旧实验。

`uncache` 不再增加第二个 bool，以免与 cacheable 矛盾；配置使用 `cacheable=false`。PBMT 是 PTE 属性，保留模型原有解释，禁止为统一内存属性而清理 PTE 的 PBMT 位。

## 5. 模块和接口边界

推荐最小目录：

```text
isla/src/isarch/target.rs               # 通用 Target、PreStateCtx；原路径可暂时 re-export
isla/src/isarch/target/riscv/mod.rs     # RISCV、RV32/RV64、注册和初始化
isla/src/isarch/target/riscv/pma.rs     # 类型、别名、解析、校验、IR编码
isla/src/isarch/target/riscv/platform.rs # 平台能力、模型名字绑定、CLINT窗口配置
isla/src/isarch/fuzz/platform.rs       # 接纳策略与拒绝原因；新增，服务 Rust fuzz/testcase
```

不为迁移 PMA 一次搬完所有 CSR/PMP/页表代码。`MemoryBuilder` 的 RISC-V 部分后续放 `target/riscv/memory_builder.rs`，原模块 re-export 过渡。`ARM` 不接收 PMA 配置，传了 RISC-V 配置就报错。

接口形状如下，名称是提案，不是现有 API：

```rust
// 通用 TOML 装载只做 includes、合并和基础配置解析。
// 让调用方取得合并后的 Value；不在 isla-lib 里识别 RISC-V 字段。
LoadedConfig { isa: ISAConfig<B>, merged: toml::Value }

// isarch 根据已选 target 调用；旧顶层键的兼容也只在这里解释。
RiscvPlatformConfig::from_merged_toml(&loaded.merged) -> Result<Self, ConfigError>

// Target 只暴露生命周期动作，不再暴露 PmaRegionConfig。
Target::configure_model(&mut self, symtab, type_info, defaults) -> Result<(), Error>
Target::initialize_execution(&mut self, regs, solver, shared) -> Result<(), Error>
Target::model_bindings(&self) -> &[(String, Sym)]
Target::restore_model_bindings(&mut self, bindings) -> Result<(), Error>
```

保留 `ISAConfig::from_file` 给其他工具使用，内部复用一次 includes 装载；isarch 使用可同时返回 merged Value 的入口。通用 loader 不知道 `pma_regions`、CLINT 或香山。类型、名字解析和“当前模型缺此功能”的错误全部在 RISC-V target。原有整表默认值注入和 solver 生命周期不变。

`model_bindings` 是不解释名字的标量输出绑定，足以携带现有 region size。迁移时保留旧输出键 `pma_regions.<name>.size` 和 cache 的 `pma_sizes` 兼容适配；不要为了重命名 trait 就强制改数据格式。未知绑定、IR 字段或类型不匹配必须报错，内部不变量违反直接 panic。

### 物理访问约束接口

现有 `[constraints].initial` 在初态建立后只执行一次（`exec.rs:1811`），不能引用将来每次访问才出现的局部 paddr。`function_assumptions` 会在参数匹配时**跳过函数体并返回指定值**（`ir.rs:1173–1176`、`executor.rs:2739–2781`），也不是“给调用参数加约束再执行原函数”的机制。不能拿它替代 PMA 检查。

推荐后续在通用执行器增加很小的“调用前置条件”接口：配置绑定到函数 Name 和参数位置；回调把当前参数转换成 SMT 条件；执行器加约束后继续原函数体。接口不认识 `phys_access_check`、`Physaddr`、PTE 或 CLINT。具体绑定和结构拆包由 `target/riscv/platform.rs` 注册并做类型验证。

首个注册点选 **`phys_access_check(access,priv,paddr,width,res_or_con)`**。该点位于 PMA/PMP 检查之前，覆盖普通物理访问、PTE 读写、MMIO、取指权限检查、CBO 和失败 reservation 的 SC 检查；后三项必须逐调用方验证，不能只测 LOAD/STORE。SC 失败仍调用该函数，见 `vmem_utils.sail:208–218`；CBO 见 `extensions/Zicbom/zicbom_insts.sail:90–94`。

它仍不是“所有成功翻译结果”的完整记录：LR/SC/AMO 的早期非对齐异常可能在此之前返回，普通访存也可能在翻译前失败（`mem.sail:221,283`、`vmem_utils.sail:125–132,182–184`）。推荐定义禁区作用于**实际发起的物理访问检查和内存操作**；翻译前失败没有目标 PA，不为它凭空生成 PA。若用户要求连“已经翻译但随后提前报非对齐”的地址也必须排除，应另加 target 的翻译成功结果观察点，携带实际访问宽度／拆分上下文；不能仅靠 phys_access_check 宣称全覆盖。

通用库只实现参数条件执行、路径约束和作用域保存。RISC-V target 注册模型绑定，Rust fuzz 将当前测试策略传入这个初始化入口。缺少接口前，现有配置不能单独实现该完整设计。

## 6. 禁区可行性和推荐

### 6.1 现在已经能做的部分

下面是**当前已支持的语法**，不是完整方案的替代品：

```toml
# 均放在相应层级；实际文件的顶层项必须在表声明之前。
clint_enabled = false

[[memory_regions]]
name = "ignore_clint"
base = "0x38000000"
size = "0x10000"
region_type = "excluded"

[const_primops]
plat_clint_base = "0x0000000038000000"
plat_clint_size = "0x0000000000000000"
```

`MemoryBuilder` 把 excluded 转成通用排除约束（`:37–55,210–212`）。它校验所有内存区间不重叠（`:153–198`）；不能把 excluded 再叠进一个覆盖低端地址的大 symbolic 区域，需分段或使用将来的独立策略。PMA 列表独立，不参与该重叠检查。没有配置 symbolic 白名单时，数组模型仍默认全域符号内存，不必为排除 CLINT 把 DRAM 声明成唯一允许内存。

`smt_excluded_constraint` 检查访问的整个字节跨度，包括从禁区前跨入和位向量回绕。`SeqMemory` 的符号读写追加条件，立即查 SAT 后才发内存事件（`memory_model.rs:244–249,309–315`；`memory.rs:1083–1099,1143–1148`）。具体地址命中直接报 BadRead/BadWrite，不是 Sail 架构 access fault。

**PTE 也覆盖，但有前提。** `read_pte/write_pte` 走 `mem_read_priv/mem_write_value_priv`（`vmem.sail:42–55`），到达普通内存后端的页表读写同样被 excluded 限制。不需要改 PTE 格式或掩掉 PPN。可是 PMA/PMP 提前报错、CLINT/HTIF 设备分派不进入普通内存后端，已有 excluded 看不到它们。仅扫描 ReadMem/WriteMem 也会漏掉这些情况。

已有 excluded 的 unsat 以 BadRead/BadWrite 返回，可能计为执行错误，而不是干净的测试范围过滤。当前 collector 对一般错误的处理见 `isarch/exec.rs:2750–2772`。后续必须单独统计 `excluded_by_policy`，保留真正的模型／执行错误；不能把新增错误当成“DAG 已完整且无错误”。

### 6.2 用户参考做法的判断

“给访问 PA 加禁区约束，使相关分支 unsat”在逻辑上可行；**现成配置只实现了内存后端版本**。要在设备分派或 PMA/PMP 异常前剪掉，需要第 5 节的调用前置条件入口。

对每次访问 `(p,w)`，条件应为该访问与 `[B,E)` 不重叠，而非只有 `p<B || p>=E`。对不回绕的数学地址可写 `p+w<=B || p>=E`；位向量实现直接复用已有跨度算法，禁止手写会溢出的 `p+w`。宽度是符号值时，先按 Sail 有限合法宽度分派或生成等价的位向量表达式；不可任取一个默认宽度。

`plat_clint_size=0` 时，对所有正宽访问 `within_clint` 都为 false（`platform.sail:23–32`）。`clint_enabled=false` 只取消 Isla 的默认零区域；二者含义不同。关 size 不会将原窗口变成 hole：PMA 允许时它会落到 RAM 后端。**所以 size=0 必须配禁区策略。**

关窗口也不停止 `mtime` 增长和 `clint_dispatch`（`platform.sail:201–206`），不能宣称整个定时器／中断模型已关闭。HTIF 是另一条设备分派；不能因 CLINT 已关闭就推断所有设备访问都已覆盖。

### 6.3 三个候选的比较

| 选择 | DAG 与成本 | 正确性及局限 | 路径合并 |
| --- | --- | --- | --- |
| (i) 在求解时给每次 PA 加禁区条件 | 能去掉仅在禁区可满足的后续终态；越早加越少浪费。增加条件和 SAT 成本，净收益未测 | 完整覆盖需新前置条件入口；现有 excluded 只覆盖后端。是明确缩小测试域，不改 PTE 内容或异常优先级 | 条件在逻辑臂内必须受该臂守卫保护，并随事务提交／回滚。不能在推演一臂时全局限制另一臂 |
| (ii) 缓存不变，只在 corpus 导出和变异拒绝 | 不缩原 DAG；复用旧缓存方便。只事后丢一个代表可能把仍有合法输入的类全部错删 | 必须对同一类加范围条件重新求解，确实 unsat 才标该类在当前策略下无输入。要观察被检查 PA，不能只看成功内存事件 | 不动原合并结构；在常驻 solver 的事务内追加条件，退出清理 |
| (iii) size=0，再配 (ii) | 去掉 CLINT 访存分支有缩小机会；静态效应摘要和定时器分支未必减少。仍保留禁区中的普通内存解直到筛除 | 裸改 size 会改变禁区内行为；仅当该域严格不交付 testcase 时，才可作为域外简化。旧 CLINT 缓存不能因新配置就被“改造成”无 CLINT 缓存 | 在域外简化前后比较域内样本语义，不用路径条数相同作门槛 |

**推荐最终使用 (i)+(ii)，默认保留 Sail 的 CLINT 访存窗口；分步实施先完成可靠的 (ii)，再加 (i) 提前剪枝。** 不能把“先有 (ii)”说成已经满足“求解也不落禁区”。先测完整前置条件能否直接剪掉 CLINT，再按需要做 (iii) 的性能对照。size=0 的配置只有在完整过滤上线后启用，避免中途把 CLINT 当普通 RAM 交付。

提案配置单独声明测试范围：

```toml
[targets.riscv.exploration]
exclude_at = "physical_access_check"

[[targets.riscv.exploration.exclude_physical]]
name = "clint_deferred"
base = "0x38000000"
size = "0x10000"
reason = "CLINT 留给设备专项"
```

此表不是 PMA，也不分配存储或制造 fault。“所有物理访问检查”包括页表取 PTE、A/D 写回和目标访存；PTE 自身内容仍来自符号数组。翻译到禁区的 PPN 组合会不可满足，页表指针指向禁区也会不可满足。无效 PTE 若在形成目标 PA 前已经产生页故障，不能拿任意 PPN 位当成实际访问地址并过滤。

### 6.4 DAG 与合并必须满足的合同

禁止把条件登记成一个“纯函数返回值替换”，也不能为 RISC-V 名字跳过通用效应检查。`executor/region_summary.rs:18–24,39–60` 已区分纯计算与效应；新入口必须登记为会增加路径条件的行为。

对于 `if g {访问 p} else {无访问}`，合法条件是 `g => allowed(p,w)`，不能无条件断言 allowed。排除一臂后保留另一臂；整个臂不可满足应记录策略过滤，不是模型异常。checkpoint、缓存序列化、常驻 solver、region 合并提交／回滚都要保留这个条件。失败推演回到原执行后也必须仍执行同样的禁区检查，不得因回滚丢约束。

因此，不能承诺“禁区分支在整个 DAG 从来没生成”：执行器可能先建节点再证明 unsat，合并也可能把域内外行为放到同一节点。验收要求应是**交付 DAG 不含可满足的禁区访问见证**，另测节点数、终态数、SMT 时间、合并拒绝数和总耗时。关窗口可能帮助静态合并，也可能因分析未传播常量而没有效果；本轮未测。

## 7. corpus、缓存和 testcase

### 当前 Rust 入口与接纳设计

当前主检出的 `isarch/fuzz/corpus.rs:27–77` 负责 corpus 重新认证，`fuzz/mutator.rs:33–87` 从路径 checkpoint 建常驻变异器，`fuzz/generation.rs:47–83` 执行求解变异，`fuzz/campaign.rs:121–163` 建 corpus 和调度。禁区／硬件能力接纳应在这些 Rust 入口共享同一策略；不要在旧 Python fuzz 脚本里另建地图。

当前主检出的 `fuzz/difftest.rs:101–123` 仍通过 worker 进程桥接执行，没有在这些文件中找到完整 Rust testcase 汇编器。其他议题在整合 Rust testcase，不在本轮读取其他工作树或以其未合入状态推断主线。后续实施必须先核实当时 Rust testcase 的正式入口，再接入同一策略；这不是让历史 Python 管线承载新功能。

推荐每条候选先重新求解／judge，再进行策略接纳；禁区条件应在求解候选时已经生效，具体结果复查作兜底。拒绝原因逐条输出，区分“策略排除”“模型能力不足”“testcase 暂不支持”“模型不接纳”“实际差异”。mutant 只有通过认证且带来新覆盖后才进入 corpus。

| 地址或属性 | 普通内存差分 testcase 的处理 |
| --- | --- |
| DRAM `[0x80000000,0x80000000000)` | 作为普通 RAM；目标访问和需要真实存放的 PTE／初始化字节均检查完整跨度、可用属性和与代码／栈／记录区冲突。范围正确不保证任意符号 CSR、PMP、页表模式都能被 testcase 恢复。 |
| CLINT `[0x38000000,0x38010000)` | 严格策略排除，既不做普通 RAM，也不产生以该地址为访问对象的 access fault 用例。 |
| 其他低端 device_bus，包括未接设备的空洞 | 普通精确值差分跳过并记录原因；保留以后设备专项的分类。不因 PMA 为 RW 就写初始化数据、读回或计算普通内存期望值。 |
| PMA denied／无匹配产生的访问异常 | 不应全删；可保留经过重新 judge 的硬件支持异常用例。正常访存不得在此存放前态数据。物理 PA 超硬件宽度及异常优先级还需单独核对，不能从七个探针推全域一致。 |
| R/W/X 不允许 | 保留模型对应异常；不能过滤到只剩成功路径。取指 X 也用于检查生成程序自身的布局。 |
| atomic=false 但模型 AMO 允许 | 标记未建模能力差异，跳过硬件 testcase；不能假造 Sail atomic fault。 |
| 非对齐／跨页／跨 PMA 边界 | 按拆分后的全部访问和前面已发生的副作用检查；实现不能只看最终 fault 的地址。当前不支持的组合显式跳过。 |

physmap 的 19 个低端 MMIO 地址虽然 GOOD，但目标提交均 skip；DUT/NEMU 的设备／空洞行为不一致，不能计作普通语义 agree。该结果也不代表所有 PMA 禁止区都 skip：例如上界访问有双方一致的异常，必须按实际类别处理。

### 缓存 schema 与来源身份

当前 path cache 是 **schema 3**，不是历史 schema 2（`path_cache.rs:568,757`）；manifest 有 pre_state、PMA size 绑定、路径／段和来源记录（`:415–433`）。

1. **只迁移配置／编码代码且编码值不变：不需要升级 schema。** 保留输出名、`pma_sizes`、字节／SMT 表达式格式和当前 fixture。Rust 内部类型移动不会天然改变缓存格式。
2. **新增求解约束：来源场景发生语义范围变化。** 新生成 checkpoint 含约束，通常可沿用现有 SMT 序列化，不一定要改 schema；若增加新的访问观察记录且参与离线过滤，必须检查现有 DTO 能否保存其地址／宽度／守卫。新必需字段确实无法兼容时才升级 schema，并给迁移或明确拒绝说明。
3. **旧缓存不会因为当前配置加禁区就自动受限。** 变异器从旧 checkpoint 恢复；必须显式叠加策略条件。旧缓存若没有 fault／设备检查地址记录，不能宣称可以完整做 (ii)，需重建相关缓存或用真实模型重放补足信息。成功 ReadMem/WriteMem 不够。
4. **只增加硬件接纳策略不改原探索：不改原 DAG schema。** 策略及范围作为独立来源记录，统计当前策略下覆盖；一个旧类的首代表被过滤，应继续寻找类内合规输入。
5. 来源记录中的 IR／配置／二进制身份只用于追溯。当前 `write_provenance` 对差异给 warning（`:804–815`），不应改成“哈希变化整体作废”。includes 依赖和展开后的有效配置也应记录，避免只记录顶层文件而遗漏基础表；有效性用当前 `--check-samples`／judge 重认。

纯模块迁移不应无故改变 path signature；插入条件可能改变路径划分／守卫类。旧 corpus 的输入语义仍可有效，但新目录的类号和路径身份要重新认证，不要求不同 DAG 的 class_id 相等，也不把旧目录重标后当成新覆盖证据。

## 8. 实施顺序、TDD 和待拍板项

每步先补会失败的测试，再实现，单独留下源码和验证结果。均在独立 `.worktree/` 实施，不动 T1。以下是未来验收，**本轮均未运行**。

| 步骤 | 涉及文件 | 最小验收 |
| --- | --- | --- |
| 1. 原样迁移 PMA | `config.rs`、`target.rs`、新增 `target/riscv/pma.rs`、`isarch_main.rs`、`exec.rs` | 先移植旧 `pma_regions_*` parser／编码／符号注入测试；锁定 ram/rom/mmio/hole、明细覆盖、缺字段、溢出、重叠、size 闭区间、缺 IR 类型报错。旧配置编码值一致，不切属性。 |
| 2. 清理接口与新配置 | target 生命周期、通用 merged TOML 装载、新 riscv config | 先测旧／新写法等价、双写冲突、includes 整表替换、错误架构拒绝、atomic 只记录不编码；symbolic size 在 checkpoint 前注入、输出名／缓存恢复不变。 |
| 3. Rust 策略接纳与观察信息 | `fuzz/platform.rs`、corpus／mutator／generation／正式 testcase 入口；必要时通用调用观察接口 | 先测禁区内、首尾边界、跨入、回绕、PTE 地址、PMA/PMP 提前 fault、设备调用、失败 SC；一个类首代表被拒绝但仍能重新求得域内代表。旧缓存缺信息明确拒绝策略完整性，不能默许。 |
| 4. 提前剪枝 | 通用执行器调用条件入口及效应／事务处理；riscv 注册 | 先测相同程序关／开合并均保留域内行为；一臂禁区、一臂合法，禁止把臂条件泄漏；嵌套调用、循环、checkpoint、回滚重执行、unknown/timeout 不算 unsat。过滤单独计数，无模型 fault 替代。 |
| 5. CLINT 场景配置 | 新实验配置，不原地改 T1 基础表 | 先测 size=0 与 retained-size 两场景，在域内同一批输入 judge 结果一致；域内成功和 fault 都保留，页表访问禁区被排除；mtime/中断行为仍按模型。再测少量 LOAD/STORE、LR/SC 或 CBO 代表，不跑 347 项。 |
| 6. 缓存与 testcase 小闭环 | cache DTO 如确有必要、来源记录、Rust fuzz/testcase | 旧 schema3 fixture 可读；新缓存断网独立加载仍执行策略；class_cap=1 初始 corpus 重新认证、少量 mutant 不落禁区、DRAM testcase 可执行、MMIO skip 不算 agree、正常异常不被抹除。记录 DAG 大小和耗时，不预设提速。 |

定向命令示例（测试过滤名由实现时确定）：

```sh
cargo test -p isla-lib --lib config::tests::pma_regions
cargo test -p isla --lib pma_regions
cargo test -p isla --lib path_cache
cargo test -p isla --lib physical_access_policy
cargo fmt --all --check
```

第一步后 PMA 测试迁入 `isla` 包，更新命令，不继续把“通用库测试已无匹配项”当成通过。只跑相关模块和少量端到端检查；无关全库、全 clause、长时间性能实验不作为本设计实施的默认门槛。

| 决定 | 选项与推荐 |
| --- | --- |
| 禁区与全符号口径 | A 保留全部地址、只标记设备；B 符号前态保留但限制访问范围。用户已要求不纳入 CLINT，**推荐 B**，明确写出 PPN／页表指针集合被间接限制。 |
| 是否关闭 Sail CLINT 窗口 | A 保留 size，使用前置条件；B size=0 配完整策略。**推荐先 A**，先减少平台改动；B 留可选性能对照。两者都不停止定时器／中断推进。 |
| “不落禁区”的精确定义 | A 所有物理访问检查及内存操作；B 连成功翻译后、物理检查前报错的地址也排除。**推荐 A**；若要求 B，增加翻译结果观察与宽度上下文，不能只注册一个函数。 |
| atomic 缺口 | A 先记录能力、过滤不支持的硬件 testcase；B 先补 Sail 模型。**推荐 A** 完成本次结构整理，B 单列模型任务；对要求精确 atomic 建模的实验直接标未支持。 |
| 低端非对齐 | A 移动时保持现有 no_fault；B 同时换保守 alignment_fault。**推荐先 A**，本设计示例展示 B 的独立选择；普通差分先排除低端设备，不能拿配置假设当香山事实。 |
| 配置入口 | A 保留旧 root 名永久作为别名；B 强制新 namespace。**推荐 A**，新文档用 namespace，兼容代码在 RISC-V target。 |

上述选择是下一轮实施前的决策清单，不是本轮未完成的调查工作。当前交付范围已完成；尚未实现和动态验证的部分明确留在计划中。
