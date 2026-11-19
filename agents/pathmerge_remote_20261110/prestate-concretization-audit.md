# prestate 具体化彻查报告（2026-11-14，Codex 只读审查，Claude 落盘）

> 适用版本：isla isarch@4c3557c4（对照基线 c3e5ab71）。仅静态审查，无新增动态验证；未修改 314 项历史记录。

---

**结论与适用范围**

1. 所有本次指定配置均包含 B 类限制：`satp` 等整寄存器默认值、`mstatus` 字段限制、`vtype/vl` 联合约束和特权级允许集合。当前副本另有 `vstart <= 127`。
2. **配置中的 `mstatus=0x600/0x6600` 会被 `setup_pre_state` 重新符号化覆盖。** 不能把它记成实际执行时整寄存器固定；但后续 `constraints.initial` 仍会限制新符号。
3. `satp`、`misa`、计数和定时器 CSR 不在 RV64 自动符号化清单中，其默认值会保留。
4. 默认启用模型寄存器初始化。即使删掉 TOML 默认值，`menvcfg/mseccfg/senvcfg`、12 个 `stateen` 寄存器等仍可能保持 IR 的具体初态。
5. `match_reservation=true` 固定了外部 reservation 判断；Rust 内存构造器默认将 CLINT 区域置零。
6. 314 项确认实际为 **293 项 `finished`＋21 项 `not-applicable`**。它们来自不同轮次、配置与二进制，不能统一解释为“最终版本、全符号 prestate 的 314 项 PASS”。

本报告按任务中的原则分类：

| 类别 | 判断口径 |
|---|---|
| A | 仅在 bitfield 层面启用或禁用扩展 |
| B | 整寄存器固定，或与扩展启停无关的初态约束，应恢复符号化 |
| C | 平台参数、模型内部状态或生成见证策略，是否属于所要求的全符号状态边界尚需明确 |

“可能需复验”表示旧结果不足以证明扩大初态域后的完整性，**不表示已有样例计算错误，也不自动判定样例失效**。

**配置清单与实际用途**

以下路径以仓库根目录为基准；外部稳定资产目录记为：

`NEW = /data1/baiyifan/t1-newbin/assets`

为避免反复复制相同内容，配置与问题表通过下面的模板关联。每个配置均逐文件读取并解析；相同结论来自内容比较。

| 配置文件 | 模板 | 实际用途 |
|---|---|---|
| `NEW/float18/config.toml` | F | 当前18项浮点 |
| `NEW/seg/config.toml` | I | 当前9项 seg |
| `NEW/visg/config.toml` | I | 当前 VISG |
| `NEW/fflags/inputs/riscv64_difftest_fd-lazy.toml` | F＋lazy | 五项 fflags 原配置；新版在加载阶段拒绝该 lazy 键 |
| `NEW/fflags/inputs/riscv64_difftest_fd-compatible.toml` | F | 五项 fflags 补排配置 |
| `.worktree/t1-shared-20261114/configs/baseline-fd.toml` | F | 共享队列18项浮点 |
| `.worktree/t1-shared-20261114/configs/fflags-fd.toml` | F＋lazy | 共享 fflags 配置副本 |
| `.worktree/t1-shared-20261114/configs/fflags-int.toml` | I＋lazy | 共享 fflags 配置副本 |
| `.worktree/integration-run-20261110/configs/riscv64_difftest.toml` | I | 历史整数、系统、整数向量等 |
| `.worktree/integration-run-20261110/configs/riscv64_difftest_fd.toml` | F | 历史浮点 |
| `.worktree/integration-run-20261110/configs/riscv64_difftest_vabs_v.toml` | V | VABS_V、ZVABDTYPE、ZVWABDATYPE |
| `.worktree/primop-run-20261112/abc/remote-v2/configs/riscv64_difftest.toml` | I | 原语及 R84 集成验收 |
| `.worktree/primop-run-20261112/abc/remote-v2/configs/riscv64_difftest_fd.toml` | F | 原语运行目录中的 FD 副本 |
| `.worktree/bf16-judge-20261110/configs/riscv64_difftest_fd.toml` | F0 | FCVT_S_BF16 |
| `.worktree/ecall-judge-20261110/configs/riscv64_difftest.toml` | I0 | ECALL |
| `.worktree/fcvmod-judge-20261110/configs/riscv64_difftest_fd.toml` | F0 | FCVTMOD_W_D |
| `.worktree/fence-judge-20261110/configs/riscv64_difftest.toml` | I0 | FENCE |
| `.worktree/fmaxmd-judge-20261110/configs/riscv64_difftest_fd.toml` | F0 | FMAXM_D |
| `.worktree/fmaxms-semantic-20261110/check/configs/riscv64_difftest_fd.toml` | F0 | FMAXM_S |
| `.worktree/fminmd-semantic-20261110/check/configs/riscv64_difftest_fd.toml` | F0 | FMINM_D |
| `isla/configs/riscv64_difftest.toml` | I | 当前源码配置，与上述集成运行副本语义相同 |
| `isla/configs/riscv64_difftest_fd.toml` | F | 同上 |
| `isla/configs/riscv64_difftest_vabs_v.toml` | V | 同上 |
| `.worktree/isla-fflagscond-20261112/configs/riscv64_difftest_fd-lazy.toml` | F＋lazy | fflags 原始来源 |
| `.worktree/isla-fflagscond-20261112/configs/riscv64_difftest-lazy.toml` | I＋lazy | fflags 原始来源 |
| `.worktree/seg-fix-20261112/seg-evidence/riscv64_difftest.toml` | I | seg 原始来源 |

模板差异：

- **I**：通用配置。
- **F**：FD 配置；`mstatus` 默认值为 `0x6600`，通用配置为 `0x600`。
- **V**：在 I 基础上设置 `sys_enable_experimental_extensions=true`；从该处之后行号增加1。
- **I0/F0**：旧 judge 副本，其他配置内容相同，但没有后来追加的 `vstart <= 127`。
- **lazy**：额外包含 `execution_limits.lazy_region_conditions=true`。

`.worktree/int-vector-r84` 没有本地 `configs/`。其集成验收任务实际引用的是 **primop-run 的配置**，来源见 [launch_acceptance.py](/data1/baiyifan/workplace/isla-runner/.worktree/int-vector-r84/integration-v1/launch_acceptance.py:39)。

历史配置路径存在原地修订。尤其 `vstart` 约束是在第72轮加入，不能把当前文件内容倒签给更早的运行。七份旧 judge 配置仍保留了修订前的四条 initial 约束。

**具体化与约束总表**

下表行号适用于对应模板中的每个文件。V 的 defaults 行号与 I 相同，`cur_privilege` 和 initial 约束行号为 I＋1。

| 编号 | 寄存器／内容与原文 | I 行号 | F 行号 | 分类及实际效果 |
|---|---|---:|---:|---|
| B1 | `satp = "0x0000000000000000"` | 54 | 50 | **B**；不在自动符号化清单，固定 Bare 初态 |
| B2 | `misa = "{ bits = 0x800000000034112f }"` | 55 | 51 | **B**；整寄存器固定。扩展位可以单独按 A 保留，MXL及其他位不能随整值固定 |
| B3 | `mstatus = "{ bits = 0x0000000000000600 }"`；F为 `0x6600` | 56 | 53 | **B 配置项，但执行前被重新符号化覆盖**；当前不会整值固定实际 prestate |
| B4 | `mcountinhibit = " { bits = 0x00000000 }"` | 57 | 54 | **B**；整值固定 |
| B5 | `mcyclecfg = "{ bits = 0x0000000000000000 }"` | 58 | 55 | **B**；整值固定 |
| B6 | `minstretcfg = "{ bits = 0x0000000000000000 }"` | 59 | 56 | **B**；整值固定 |
| B7 | `mtimecmp = "0x0000000000000000"` | 60 | 57 | **B**；整值固定 |
| B8 | `stimecmp = "0x0000000000000000"` | 61 | 58 | **B**；整值固定 |
| B9 | `allowed = ["Machine", "Supervisor", "User"]` | 165 | 111 | **B**；排除 IR 枚举中的 VirtualUser／VirtualSupervisor，不属于 bitfield 扩展启停 |
| B10 | `= ((_ extract 35 34) mstatus.bits) #b10` | 170 | 116 | **B**；固定 SXL |
| B11 | `= ((_ extract 33 32) mstatus.bits) #b10` | 171 | 117 | **B**；固定 UXL |
| B12 | `or (= ((_ extract 12 11) mstatus.bits) #b00) (= ((_ extract 12 11) mstatus.bits) #b01) (= ((_ extract 12 11) mstatus.bits) #b11)` | 173 | 119 | **B**；排除 MPP=`10`，不是扩展启停 |
| B13 | `vtype/vl` 联合约束，详见下文 | 177–201 | 123–147 | **B**；限制两寄存器组合 |
| B14 | `bvule vstart #x000000000000007f` | 204 | 150 | **B**；限制 vstart 高位。I0/F0无此项 |
| B15 | `match_reservation = "true"` | 98 | 95 | **B**；reservation 不匹配分支不可达 |
| C1 | `cancel_reservation = "()"`、`load_reservation = "()"` | 99、100 | 96、97 | **C**；外部 reservation 状态建模边界，与 B15 联合考虑 |
| C2 | `__isla_vector_gpr/vpr/fpr=true`、`__isla_use_extra_ops=true` | 50–53 | 46–49 | **C**；执行表示开关，不是架构寄存器输入 |
| C3 | `__isla_always_aligned = "true"` | 62 | 无 | 当前四份 IR 均无该符号；解析时会忽略，不应记成实际对齐限制 |

B9–B14 都会施加到执行寄存器中的符号值上。执行入口见 [exec.rs](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:1774)。

B13 的约束原文见 [通用配置](/data1/baiyifan/workplace/isla-runner/isla/configs/riscv64_difftest.toml:177)。其完整取值限制为：

```text
普通域：
  vtype.bits <= 0xff
  k = vtype.bits & 0x3f
  下列各项取 OR：
    k=0x00, vl<=0x10    k=0x01, vl<=0x20
    k=0x02, vl<=0x40    k=0x03, vl<=0x80
    k=0x05, vl<=0x02    k=0x06, vl<=0x04
    k=0x07, vl<=0x08    k=0x08, vl<=0x08
    k=0x09, vl<=0x10    k=0x0a, vl<=0x20
    k=0x0b, vl<=0x40    k=0x0e, vl<=0x02
    k=0x0f, vl<=0x04    k=0x10, vl<=0x04
    k=0x11, vl<=0x08    k=0x12, vl<=0x10
    k=0x13, vl<=0x20    k=0x17, vl<=0x02
    k=0x18, vl<=0x02    k=0x19, vl<=0x04
    k=0x1a, vl<=0x08    k=0x1b, vl<=0x10

或者 vill 域：
  vtype.bits = 0x8000000000000000
  vl = 0
```

这不仅限制 SEW/LMUL，还限制保留位、`vill` 的表示和 `vl`。即使这些约束意在描述模型可写状态，也不符合本次“其余寄存器保持全符号”的要求。

**其他配置段**

| 段／设置 | 核查结果 | 分类 |
|---|---|---|
| `[registers]` | 所有指定配置均为空表，没有额外赋值 | 无新增限制 |
| `[symbolic_registers.*]` | 指定配置仅声明 `cur_privilege.allowed`；没有为 satp 等补符号声明 | B9 |
| `[constraints]` | 当前有5条 initial，旧 judge 副本有4条；未发现额外 reset 约束 | B10–B14 |
| `[mmu]` | `page_table_base=0x300000`、页大小4096及同值s2参数；本次 `solve-state` 内存构造不据此预填页表或固定 satp | 不构成该入口的 prestate 具体化 |
| `[threads]` | `base=0x80100000, top=0x80300000, stride=0x10000`；未用于限制本次寄存器／访存地址 | 同上 |
| `[symbolic_addrs]` | `base=0x80310000, top=0x80410000, stride=0x10`；未用于本次地址域限制 | 同上 |
| `[pmp]`、`[[memory_regions]]`、`[page_table_config]` | 指定配置中只有注释示例，没有生效配置 | 无配置注入 |
| `[execution_limits]` | 只有三个 lazy 副本及其来源文件启用 `lazy_region_conditions`；它是合并策略，不是固定初态 | C；新版拒绝此键 |
| `ordered_symbolic_retries` | 指定配置、已核对任务命令中未发现 | 未启用 |
| workaround 文件 | 已核对任务没有 `--execution-limits-config` | 未加载 |

`const_primops` 不能仅凭名字判断是否生效。当前 Rust 既支持替换外部原语，也会按同名覆盖顶层 let，见 [init.rs](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/init.rs:75)。

| 实际生效项 | 值 | I／F行号 | 判断 |
|---|---|---|---|
| `sys_pmp_count` | `0 : %i64` | 78／75 | **C**；固定平台 PMP 数量，从而不探索非零 PMP 平台 |
| `sys_enable_writable_fiom` | true | 74／71 | **C**；固定可写能力，不是 prestate 位值 |
| `sys_enable_writable_misa` | true | 75／72 | **C**；同上 |
| `sys_enable_experimental_extensions` | false；V为true | 77／74；V为78 | **C**；静态扩展能力选择，不是 bitfield 初态 |
| `plat_enable_dirty_update` | false | 80／77 | **C**；固定页表 A/D 更新策略 |
| `plat_enable_misaligned_access` | false | 81／78 | **C**；固定平台未对齐访问策略 |
| `plat_insns_per_tick` | 10 | 83／80 | **C**；平台时钟参数 |
| `plat_clint_base` | `0x2000000` | 88／85 | **C**；平台地址地图 |
| `plat_clint_size` | `0xc0000` | 89／86 | **C**；平台地址地图 |
| reservation 三项 | true／unit／unit | 98–100／95–97 | B15、C1 |

在已核对的原始和集成 IR 中，下列配置名既不对应同名外部原语，也不对应同名顶层 let，不能据配置文字声称它们控制了当前模型：

```text
get_config_print_reg, get_config_print_instr,
get_config_print_platform, get_config_print_mem,
sys_enable_fdext, sys_enable_zfinx, sys_enable_rvc,
sys_enable_next, sys_enable_vext, sys_enable_bext,
plat_enable_pmp, plat_mtval_has_illegal_inst_bits,
plat_ram_base, plat_ram_size, plat_rom_base, plat_rom_size,
plat_htif_tohost, plat_get_16_random_bits, plat_term_write,
print_reg, print_platform, print_instr, print_mem_access,
speculate_conditional,
csr_full_write_callback, mem_read_callback,
xreg_full_write_callback, mem_write_callback,
mem_exception_callback, pc_write_callback,
get_config_rvfi, plat_enable_htif, get_config_use_abi_names
```

因此，FD配置的 `sys_enable_fdext=true` 注释本身不能证明当前 IR 的扩展能力；需要看 IR 的能力定义、misa 和实际守卫。

**Rust 及 IR 的隐含初态**

审查源码为当前 `isla@4c3557c4`，并核对了基线 `c3e5ab71`。两版 `target.rs` 没有差异；相关初始化链路保留。

| 编号 | 位置／行为 | 结论 |
|---|---|---|
| R1 | [target.rs:996](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/target.rs:996) | RV64自动符号化仅包括 x1–x31、f0–f31、vr0–vr31、cur_privilege、mstatus、fcsr、vl、vstart、vtype、vcsr |
| R2 | [target.rs:334](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/target.rs:334) | 上述寄存器重新创建符号值，覆盖已初始化值，并同步记录 prestate |
| R3 | [isarch_main.rs:630](/data1/baiyifan/workplace/isla-runner/isla/src/isarch_main.rs:630) | 默认执行模型寄存器初始化；本次任务没有 `--no-model-reg-init` |
| R4 | [init.rs:141](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/init.rs:141) | TOML默认值优先；否则按默认开关执行IR初始化 |
| R5 | [register.rs:120](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/register.rs:120) | 无默认值、无有效初始化的寄存器，读取时创建符号值；不在 reg_list 不等于自动固定0 |
| R6 | [target.rs:483](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/target.rs:483) | 当前 RV64 没有额外硬编码的 `constrain_pre_state` 条件；默认钩子为空 |
| R7 | [exec.rs:1819](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:1819) | `apply_symbolic_pmp_to_registers` 调用被注释；不能依赖此钩子保证 PMP 符号化 |
| R8 | [memory_builder.rs:215](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/memory_builder.rs:215) | 默认 `clint_enabled=true`，对 `[0x2000000,0x20c0000)` 添加零区域。**B：内存初态具体化** |
| R9 | [exec.rs:2240](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:2240) | ordinary JSON生成阶段，对 official_float77 中的clause优先尝试 FS=`11`且VS=`11`；可满足才加入。属于扩展字段的见证选择，**A范围内，但不是全程初态固定** |
| R10 | [exec.rs:1076](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:1076) | Illegal路径会为指令载荷选择具体有限域代表；不直接固定寄存器prestate，**C：见证选择** |

四份当前 IR 均有182个寄存器，其中38个带初始化。除被 R2 覆盖的 mstatus 和配置明确设置的 misa 外，需注意以下具体状态。表中行号采用 `NEW/fflags/inputs/rv64d.ir`：

| 寄存器／状态 | 初值 | IR行号 | 分类 |
|---|---|---:|---|
| `mseccfg` | `legalize_mseccfg(Mk_Seccfg(0),0)` | 20686 | **B**；整值初始化；仅具体使能字段可改写为A |
| `menvcfg` | `legalize_menvcfg(Mk_MEnvcfg(0),0)` | 21389 | **B**；同上 |
| `senvcfg` | `legalize_senvcfg(Mk_SEnvcfg(0),0)` | 21407 | **B**；同上 |
| `mstateen0..3` | 整值0 | 30052起 | **B**；不能因包含使能位就允许固定整个寄存器 |
| `hstateen0..3` | 整值0 | 30426起 | **B**；实际影响取决于扩展可达性 |
| `sstateen0..3` | 整值0 | 30773起 | **B**；同上 |
| `mvendorid/mimpid/marchid/mhartid/mconfigptr` | 0 | 22104起 | **C**；平台身份／只读能力，需明确是否纳入全符号输入 |
| `pma_regions` | 固定ROM、CLINT、RAM地图及属性 | 54119 | **C**；平台地图，不是TOML地址窗口限制 |
| `tlb` | 64个None | 56601 | **C**；固定空TLB，是否把微架构缓存状态纳入prestate需明确 |
| `pc_reset_address` | 0 | 51324 | **C**；复位参数，不等于当前PC固定0 |
| `hart_state` | `HART_ACTIVE` | 395201 | **C**；运行状态边界 |
| HTIF状态 | None、false或0 | 51732、53157起 | **C**；平台设备内部状态 |
| `__monomorphize_reads/writes`及四个`__isla_*`开关 | false或配置true | 9362起 | **C**；执行表示／内部控制 |

float18／VISG 的环境CSR初始化分别位于其IR的 `20307/21010/21028`；seg与fflags相同。四份IR的上述初始化对象集合一致。

特别核实：

- **没有发现默认把 x1 固定为某个地址。** x1在自动符号化清单内。
- 当前PC在IR中没有具体初始化；未纳入reg_list不能据此断言固定0。
- PMP数组在IR中没有具体初始化；指定配置也没有生效的PMP规则。`sys_pmp_count=0`使PMP能力不参与，和“PMP寄存器被钉0”是两回事。
- `initial_state`、`symbolic_registers.pin_mask/nonzero_groups/derive_bit`、CLI `--prestate`、编码分片及value hints都能增加约束；本次指定配置及核对任务未启用这些额外输入。
- 普通入口的指令参数按IR类型符号化，再经过真实编码映射守卫。没有发现普通入口偷偷固定rs1/rd。编码分片模块确有默认寄存器号，但未被本次任务启用。
- `--fuzz-avoid-known-ppn-overflow`未出现在核对命令中；当前Rust解析该选项会报错。
- 最终求解模型具体化输出、编码回环检查使用具体副本，不应混同为探索前固定prestate。

**全部347项的配置对应关系**

以下按最终确认记录中的实际配置来源分组。同组每个clause对应前述模板的全部B/C项；这是一份配置风险清单，尚未逐条证明每个clause实际读取哪些CSR。

来源：[final-status.json](/data1/baiyifan/workplace/isla-runner/.worktree/integration-run-20261110/final-status.json)、运行 `command.json`、R84验收batch及原语验收来源。远端 `effective_argv` 的相对路径结合原任务恢复，未直接按本机cwd错误拼接。

**293项 finished：均属于“基于存在B/C项的配置，扩大初态域后可能需复验”清单。**

| 配置来源 | 项数 | 对应问题 |
|---|---:|---|
| integration-run通用配置 | 188 | I模板B/C项；早于第72轮的运行不能倒签B14 |
| integration-run FD配置 | 54 | F模板B/C项；同上 |
| primop-run通用配置 | 41 | I模板B/C项 |
| integration-run实验扩展配置 | 3 | V模板B/C项 |
| 七份独立judge配置 | 7 | I0/F0模板B/C项，无B14 |

188项通用配置：

```text
ADDIW, AES64DS, AES64DSM, AES64ESM, AES64IM, AES64KS2,
AMO, BREV8, BTYPE, CLMULH, CLMULR, CLZ, CLZW, CPOPW,
CSRImm, CTZ, CTZW, C_ADD, C_ADDI, C_ADDI16SP, C_ADDI4SPN,
C_ADDIW, C_ADDW, C_AND, C_ANDI, C_BEQZ, C_BNEZ, C_EBREAK,
C_ILLEGAL, C_J, C_JALR, C_JR, C_LBU, C_LDSP, C_LH, C_LHU,
C_LI, C_LUI, C_LW, C_LWSP, C_MUL, C_MV, C_NOP, C_NOT,
C_NTL, C_OR, C_SB, C_SD, C_SDSP, C_SEXT_B, C_SEXT_H, C_SH,
C_SLLI, C_SRAI, C_SRLI, C_SUB, C_SUBW, C_SW, C_SWSP, C_XOR,
C_ZEXT_B, C_ZEXT_H, C_ZEXT_W, DIV, DIVW, EBREAK, FENCEI,
FENCE_TSO, ILLEGAL, ITYPE, JAL, LOAD, LOADRES, MASKTYPEI,
MASKTYPEV, MASKTYPEX, MMTYPE, MOVETYPEI, MOVETYPEV, MOVETYPEX,
MRET, MUL, MULW, MVVMATYPE, MVXMATYPE, MVXTYPE, NISTYPE,
NITYPE, NTL, NVSTYPE, NVTYPE, NXSTYPE, NXTYPE, ORCB, PAUSE,
REM, REMW, REV8, RORI, RORIW, RTYPEW, SFENCE_INVAL_IR,
SFENCE_VMA, SFENCE_W_INVAL, SHA256SIG0, SHA256SIG1, SHA256SUM0,
SHA256SUM1, SHA512SIG0, SHA512SIG1, SHA512SUM0, SHA512SUM1,
SHIFTIOP, SHIFTIWOP, SINVAL_VMA, SLLIUW, SM3P0, SM3P1, SM4KS,
SRET, STORE, STORECON, UTYPE, VAESKF2_VI, VAESZ_VS, VANDN_VV,
VANDN_VX, VBREV8_V, VCLMULH_VV, VCLMULH_VX, VCLMUL_VV,
VCLMUL_VX, VCLZ_V, VCPOP_V, VCTZ_V, VEXTTYPE, VFIRST_M,
VID_V, VIMCTYPE, VITYPE, VMSBF_M, VMSIF_M, VMSOF_M, VMTYPE,
VMVRTYPE, VMVSX, VMVXS, VREV8_V, VROL_VV, VROL_VX, VROR_VI,
VROR_VV, VROR_VX, VSETIVLI, VSETVL, VSHA2MS_VV, VSM3C_VI,
VSM3ME_VV, VVMCTYPE, VWSLL_VI, VWSLL_VV, VWSLL_VX, VXMCTYPE,
VXSG, VXTYPE, WFI, WRS, WVTYPE, WXTYPE, XPERM4, XPERM8,
ZBA_RTYPE, ZBA_RTYPEUW, ZBB_EXTOP, ZBB_RTYPE, ZBB_RTYPEW,
ZBKB_PACKW, ZBKB_RTYPE, ZBS_IOP, ZBS_RTYPE, ZCMOP, ZICBOM,
ZICBOP, ZICBOZ, ZICOND_RTYPE, ZIMOP_MOP_R, ZIMOP_MOP_RR,
ZVKSHA2TYPE
```

54项FD配置：

```text
C_FLD, C_FLDSP, C_FSD, C_FSDSP, FCVT_BF16_S,
FLEQ_D, FLEQ_H, FLEQ_S, FLI_D, FLI_H,
FLTQ_D, FLTQ_H, FLTQ_S, FMAXM_H, FMINM_H, FMINM_S,
FROUNDNX_D, FROUNDNX_H, FROUNDNX_S, FROUND_D, FROUND_H, FROUND_S,
F_BIN_F_TYPE_D, F_BIN_F_TYPE_H, F_BIN_RM_TYPE_H, F_BIN_RM_TYPE_S,
F_BIN_TYPE_F_S, F_BIN_TYPE_X_S, F_BIN_X_TYPE_D, F_BIN_X_TYPE_H,
F_MADD_TYPE_D, F_MADD_TYPE_H, F_MADD_TYPE_S,
F_UN_F_TYPE_D, F_UN_F_TYPE_H,
F_UN_RM_FF_TYPE_D, F_UN_RM_FF_TYPE_H, F_UN_RM_FF_TYPE_S,
F_UN_RM_FX_TYPE_D, F_UN_RM_FX_TYPE_H, F_UN_RM_FX_TYPE_S,
F_UN_RM_XF_TYPE_D, F_UN_RM_XF_TYPE_H, F_UN_RM_XF_TYPE_S,
F_UN_TYPE_F_S, F_UN_TYPE_X_S, F_UN_X_TYPE_D, F_UN_X_TYPE_H,
LOAD_FP, STORE_FP, VFMERGE, VFMV, VFMVFS, VFMVSF
```

41项primop-run通用配置：

```text
AES64ES, AES64KS1I, CLMUL, CPOP, CSRReg, C_LD, FLI_S, JALR,
MVVCOMPRESS, MVVTYPE, RIVVTYPE, RMVVTYPE, RTYPE, SM4ED,
VAESDF, VAESDM, VAESEF, VAESEM, VAESKF1_VI, VBREV_V, VCPOP_M,
VGHSH_VV, VGMUL_VV, VICMPTYPE, VIMSTYPE, VIMTYPE, VIOTA_M,
VSETVLI, VSM4K_VI, VVCMPTYPE, VVMSTYPE, VVMTYPE, VVTYPE,
VXCMPTYPE, VXMSTYPE, VXMTYPE, WMVVTYPE, WMVXTYPE,
WVVTYPE, WVXTYPE, ZVKSM4RTYPE
```

实验扩展配置3项：

```text
VABS_V, ZVABDTYPE, ZVWABDATYPE
```

七份独立judge配置：

| clause | 配置 |
|---|---|
| FCVT_S_BF16 | `bf16-judge-20261110/configs/riscv64_difftest_fd.toml` |
| ECALL | `ecall-judge-20261110/configs/riscv64_difftest.toml` |
| FCVTMOD_W_D | `fcvmod-judge-20261110/configs/riscv64_difftest_fd.toml` |
| FENCE | `fence-judge-20261110/configs/riscv64_difftest.toml` |
| FMAXM_D | `fmaxmd-judge-20261110/configs/riscv64_difftest_fd.toml` |
| FMAXM_S | `fmaxms-semantic-20261110/check/configs/riscv64_difftest_fd.toml` |
| FMINM_D | `fminmd-semantic-20261110/check/configs/riscv64_difftest_fd.toml` |

以上七条路径均位于 `.worktree/` 下。

**21项 not-applicable：单列为适用性复核清单，不冒充执行PASS。**

| 配置 | clause |
|---|---|
| integration-run通用 | AES32DSI, AES32DSMI, AES32ESI, AES32ESMI, BITYPE, C_JAL, LPAD, SHA512SIG0H, SHA512SIG0L, SHA512SIG1H, SHA512SIG1L, SHA512SUM0R, SHA512SUM1R, UNZIP, ZIP |
| integration-run FD | C_FLWSP, C_FSW, C_FSWSP, FMVH_X_D, FMVP_D_X |
| primop-run通用 | C_FLW |

编码预检使用当前符号寄存器和初态约束。若“不适用”只来自不可编码的RV64指令族，扩大CSR取值域未必改变结论；若来自状态相关守卫，则需重新判断。本次未逐项做新的动态验证。

**33项未确认：逐项映射如下。**

| 当前组／配置 | clause | 对应问题 |
|---|---|---|
| float18／`NEW/float18/config.toml` | FVFMATYPE, FVFMTYPE, FVFTYPE, FVVMATYPE, FVVMTYPE, FWFTYPE, FWVFMATYPE, FWVFTYPE, FWVTYPE, FWVVMATYPE, F_BIN_RM_TYPE_D, RFVVTYPE, VFNCVTBF16_F_F_W, VFNUNARY0, VFWCVTBF16_F_F_V, VFWMACCBF16_VF, VFWMACCBF16_VV, VFWUNARY0 | F全部B/C项 |
| fflags／`NEW/fflags/inputs/riscv64_difftest_fd-compatible.toml` | FVVTYPE, FWVVTYPE, RFWVVTYPE, VFUNARY0, VFUNARY1 | F全部B/C项；r1使用lazy原件，r2输入映射到compatible |
| VISG／`NEW/visg/config.toml` | VISG | I全部B/C项 |
| seg／`NEW/seg/config.toml` | VLRETYPE, VLSEGFFTYPE, VLSEGTYPE, VLSSEGTYPE, VLXSEGTYPE, VSRETYPE, VSSEGTYPE, VSSSEGTYPE, VSXSEGTYPE | I全部B/C项 |

这33项的历史主记录中，23项浮点使用integration-run FD配置，VISG与9项seg使用integration-run通用配置。当前稳定任务的分组及输入映射已从 `case.json`、任务JSON和 `manifest.json` 核实。

fflags历史六组回归另使用：

- 通用lazy：VCPOP_V、VMTYPE、VSETVLI。
- FD lazy：F_BIN_RM_TYPE_S、F_UN_RM_FF_TYPE_D、FLI_S。

共享目录中存在配置副本，不代表任务一定引用该副本；应以任务argv及inputs映射为准。

**B项恢复全符号的建议**

以下仅为修改建议，未应用。

| 问题 | 最小修改方向 | 预估风险 |
|---|---|---|
| B1、B4–B8 | 删除defaults中的satp、mcountinhibit、mcyclecfg、minstretcfg、mtimecmp、stimecmp赋值；显式声明symbolic | satp自由后会出现分页、地址检查和异常路径，成本可能明显上升 |
| B2 | 删除整值misa默认值；仅对扩展位设置mask，其余位保持符号 | MXL等值自由后，模型可能出现此前未访问的架构选择或非法值路径 |
| B3 | 删除mstatus整值默认值；如需启用F/D/V，只保留对应FS/VS字段要求 | 删除默认值对当前普通求解影响有限，因为已经被覆盖；译码辅助入口仍需保持一致 |
| B9 | 删除cur_privilege.allowed整段，使用reg_list已有的枚举符号 | VirtualUser／VirtualSupervisor会进入求解，可能暴露模型不支持的状态 |
| B10–B12 | 删除SXL、UXL、MPP三条initial约束 | 可能进入保留值、未支持XLEN或异常路径 |
| B13 | 删除整个vtype/vl联合约束 | 高位、保留编码、超大vl及不一致组合将可达；可能增加循环、异常和转换错误 |
| B14 | 删除vstart上界约束 | 历史已记录大值导致Sail整数到%i64转换溢出；应作为模型／执行器问题保留，不能再靠初态域排除 |
| B15 | 去掉恒true的reservation判断，恢复符号reservation输入及其一致性语义 | STORECON会新增reservation失败路径；不能只给每次调用无关联的随机Bool |
| IR环境CSR及stateen整值初始化 | 求解前显式符号化；只对确认属于扩展启停的字段保留约束 | CSR读写、权限和扩展检查可能出现新路径 |
| R8 CLINT零区域 | 内存初始化不再默认加入具体零值；按设备建模边界保留未知初态 | 设备读值及相关行为增多；直接关闭CLINT不能代替恢复符号化 |

对不在自动符号化清单中的寄存器，建议显式保留声明：

```toml
[symbolic_registers]
satp = "symbolic"
mcountinhibit = "symbolic"
mcyclecfg = "symbolic"
minstretcfg = "symbolic"
mtimecmp = "symbolic"
stimecmp = "symbolic"

menvcfg = "symbolic"
mseccfg = "symbolic"
senvcfg = "symbolic"

mstateen0 = "symbolic"
mstateen1 = "symbolic"
mstateen2 = "symbolic"
mstateen3 = "symbolic"
hstateen0 = "symbolic"
hstateen1 = "symbolic"
hstateen2 = "symbolic"
hstateen3 = "symbolic"
sstateen0 = "symbolic"
sstateen1 = "symbolic"
sstateen2 = "symbolic"
sstateen3 = "symbolic"
```

声明前必须删除同名defaults，否则当前解析器会报冲突。`mstatus/fcsr/vtype/vl/vstart/vcsr`已在自动清单中，删除额外约束后仍保持符号；不必为保持符号而重复声明。

如果维持当前misa的扩展选择，可将整值赋值改成只限制低26个扩展位：

```toml
[symbolic_registers.misa]
pin_mask = "0x0000000003ffffff"
pin_value = "0x000000000034112f"
```

这里设置A、B、C、D、F、I、M、S、U、V扩展位，其余低26位禁用；MXL及更高位保持符号。这属于A类扩展启停，不保留原来的整寄存器固定。

F/D/V运行态若需要启用，可只声明相应非零字段，例如：

```toml
[symbolic_registers.mstatus]
nonzero_groups = [[9, 10], [13, 14]]
```

分别表示VS和FS非Off；其他位不加约束。该示例适用于要求这两个上下文均启用的配置。

本次只给出静态审查结论。**没有新增动态PASS，没有把现有样例整体判废，也没有修改314项历史记录。** 报告落盘这一交付步骤仍受本会话只读权限阻挡。
