# reserved_behavior 的前态、后态与 testcase 可用性调查

## 结论

**保留 `SailException`，可以保留模型停止处的可求解状态，但不能据此给 DUT 指定“应触发非法指令异常”。当前冻结 IR 的六项策略全部不是 Fatal，现有 Rust testcase 生成器也不接纳这六类测试。**

逐处结论如下，修改建议均未实施：

1. **动态 FRM=5/6/7**：前态可以通过 CSR 写入构造；当前手册规定为 reserved，香山源码选择非法指令，故香山平台可保留现有 `Fcsr_RM_Illegal`；Fatal 没有架构陷阱后态。
2. **PMP R=0、W=1**：这是对 WARL 字段的合法写操作，应合法化后继续；保留 `PMP_ClearPermissions`，不能改成非法指令，也不应在写入口 assert 排除。
3. **xenvcfg.CBIE=2**：同属 WARL 写入，保留合法化；Sail 清为 0，当前香山保留旧 CBIE，二者各自符合 WARL，但不能把不同读回值直接判成硬件错误。
4. **xtvec.MODE=2/3**：同属 WARL 写入，保留 `Xtvec_Ignore`；前态的旧 MODE 必须合法，Fatal 不能提供完整陷阱后态。
5. **RV32 Zdinx 奇数寄存器**：手册仅规定 reserved，RV64 香山与当前 IR 均不适用；按用户原则，通用 ISA 测试应排除此未定义行为，若以后保留非法指令测试，须声明平台选择并补译码测试入口。
6. **AMOCAS 的双寄存器奇数编号**：手册仅规定 reserved，当前香山 AMOCAS.Q 译码拒绝奇数 rd/rs2；平台测试可保留 Illegal 策略，但现有执行 clause 的编码准入会排除该输入，不能靠保留 Fatal 终态补出 testcase。

**计数更正：简报所述 9 处是文本命中数，实际只有 6 处调用。另 3 处分别是函数定义、`main` 的异常匹配、打印函数的异常匹配。**

追加审计的主要结论：

- 标准明确规定非法指令的情况应保留，例如 FS/VS=Off 时访问相应状态、权限不足的 CSR 访问；不能因模型内部也有兜底，就统一 assert 掉。
- `satp` 不支持的 MODE 写入应忽略整次写入；普通 PTE 的保留编码应产生页错误；这两类都不能误归为“未定义，所以过滤”。
- 写端多数合法化符合标准允许的选择；发现 `medeleg[16]` 写入未屏蔽、无 F 且无 S 的通用配置仍可写 FS，以及无 S 但支持 Zicfilp 时 SPELP 仍可写等静态差异。它们与任意全符号前态绕过写端是两类问题，见专节。
- LOAD/STORE 相关 `internal_error` 包括非法前态、未实现 H、内部调用不变量、可能需要架构 access-fault 的 TLB 回写失败，不能整体替换为 assert。

## 范围、版本与证据等级

日期：2026-11-17。只读调查，仅新建本报告；不修改源码、配置、模型、已有报告、状态表或 findings；不构建、不提交、不合并、不运行 isarch/emu。报告由 Codex（GPT-6 系列代理）辅助生成，依据命令输出与源码人工式静态核对。

| 对象 | 本次实际读取范围 |
| --- | --- |
| 根工作区 | `master@d7903c4c`；开始时已有大量 staged、unstaged、untracked 内容，全部保留。 |
| Isla 主源码 | `isla@96c41a826c02937cd11973d734af0fcba053b86b`，本次读取时子仓 `git status --short` 无输出。没有假定它已包含其他工作树的 testcase 功能。 |
| Sail-RISC-V | `sail-riscv@bddb0d29a3f8f0f01a97903c00b0bf53627ae966`，本次读取时子仓状态无输出。下文 Sail 行号均指该树。 |
| 基础配置 | `isla/configs/riscv64_xiangshan_fullsym.toml`；模型配置模板 `sail-riscv/config/config.json.in`。根 `sail-riscv/config.json` 不存在，不能把模板当成某次构建的已生成文件。 |
| 实际冻结 IR | `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，下称 **IR**。近期 `iter/raw/lazy-z3-scope-20261117/lazyscope-20261117-probe-store-on-2m-r1-task.json:39–42` 明确引用它。只读取，不重新生成。 |
| Rust testcase 实现 | `.worktree/isla-ablation-20261114@4c3557c443dd6d537d39429a8045fb1179a9e47d` 加既有未提交内容；实际读取 `src/isarch/fuzz/testcase.rs`、`testcase/sample.rs`、`testcase/program.S`。另核对 `.worktree/isla-testcase-20261112@a38c5e02` 的同类接纳限制。工作树已有修改，均未触碰。 |
| 香山 | `difftest-xiangshan/xiangshan@3f20ac89e9310aa36a4cbc29160bdf6f1a878671`，状态仅见内部 difftest 子模块已有修改。下文香山路径以该目录为前缀，源码结论不冒充某份预构建 emu 的动态结果。 |
| 官方手册 | `riscv/riscv-isa-manual@5f1104a0613af80219232b1e4bc108f9ec2bd6b2`，提交时间 2026-11-14T01:31:40Z。GitHub API 固定提交后，通过 HTTPS 在内存中读取官方原文，未下载进工作区。 |

“静态可构造”表示给出了满足源码触发条件的输入和硬件写入方式，不表示本轮运行 SMT 得到 SAT。对当前配置不可能发生的 Fatal 分支，给出配置常量与分支条件矛盾的证明，不虚构见证。本轮没有新增动态 PASS。

### 手册引用约定

下表所有链接都固定到上述完整提交号；后文 `M:行号`、`S:行号` 等引用均指该提交的原始文件行号，包含注释和空行。引用片段保留手册原词，不把 reserved 静默翻成强制非法指令。

| 简称 | 官方原文 |
| --- | --- |
| M | [src/priv/machine.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/machine.adoc) |
| S | [src/priv/supervisor.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/supervisor.adoc) |
| H | [src/priv/hypervisor.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/hypervisor.adoc) |
| CSR | [src/priv/csrs.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/csrs.adoc) |
| F | [src/unpriv/f-st-ext.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/f-st-ext.adoc) |
| Zfinx | [src/unpriv/zfinx.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/zfinx.adoc) |
| Zacas | [src/unpriv/zacas.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/zacas.adoc) |
| CMO | [src/unpriv/cmo.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/cmo.adoc) |
| I | [src/unpriv/rv32.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/rv32.adoc) |
| Intro | [src/unpriv/intro.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/intro.adoc) |
| Stateen | [src/priv/smstateen.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/smstateen.adoc) |
| Cntr | [src/priv/smcntrpmf.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/smcntrpmf.adoc) |
| Cof | [src/priv/sscofpmf.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/sscofpmf.adoc) |
| QoS | [src/priv/ssqosid.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/ssqosid.adoc) |
| V | [src/unpriv/vector-common.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/vector-common.adoc) |

通用判据：CSR:658–672 写明 WARL “allow any value to be written while guaranteeing to return a legal value whenever read”，并明确 “will not raise an exception on writes of unsupported values”。合法化结果可依赖写入值和旧架构状态，因此“保持旧值”“清为合法值”都可能合法，但具体 CSR 的特殊规则优先，例如 SATP 不支持 MODE 必须保持**整个**旧值。

I:124 为 “The behavior upon decoding a reserved instruction is UNSPECIFIED”；I:128–130 说明平台可以另行要求非法指令。Intro:676–692 解释 UNSPECIFIED 可以由平台或实现进一步约束。这里讨论的是规范没有给出通用唯一期望，不能把它和模型执行器错误等同。

## 九条文本命中与六处实际调用

执行 `rg -n 'reserved_behavior\(' sail-riscv/model -g '*.sail'` 得到下表；逐条检查完整上下文。

| 编号 | 根目录相对位置 | 性质 |
| --- | --- | --- |
| R1 | `sail-riscv/model/extensions/FD/fext_insts.sail:58` | 调用：动态 FRM 保留值。 |
| R2 | `sail-riscv/model/pmp/pmp_regs.sail:111` | 调用：PMP 写 R=0/W=1。 |
| R3 | `sail-riscv/model/core/sys_regs.sail:389` | 调用：写 xenvcfg.CBIE=2。 |
| R4 | `sail-riscv/model/core/sys_regs.sail:472` | 调用：写 xtvec.MODE=2/3。 |
| R5 | `sail-riscv/model/extensions/FD/dext_insts.sail:224` | 调用：RV32 Zdinx 奇数寄存器。 |
| R6 | `sail-riscv/model/extensions/A/zaamo_insts.sail:36` | 调用：双寄存器 AMOCAS 的 rd 或 rs2 为奇数。 |
| N1 | `sail-riscv/model/prelude/errors.sail:24` | 函数定义，执行 `throw Error_reserved_behavior(message)`，不是第七个触发条件。 |
| N2 | `sail-riscv/model/main/main.sail:21` | `catch` 中构造子匹配，只打印错误；没有新的前态/后态。 |
| N3 | `sail-riscv/model/prelude/errors.sail:30` | 打印函数中的构造子匹配，打印 Fatal 信息；没有新的前态/后态。 |

### 手册、香山与 testcase 逐处对照

香山长路径缩写：`XS = difftest-xiangshan/xiangshan/src/main/scala/xiangshan/`。

| 调用 | 标准分类与原文证据 | 香山源码行为与证据 | Fatal 的后态与现有 testcase 结论 | 建议 |
| --- | --- | --- | --- | --- |
| R1 FRM | **reserved，并非当前规范强制非法指令。** F:74–95 指动态 101–111 保留；F:106–112 明说早期强制非法指令的要求已放宽，非法指令仍是允许行为。FRM 存储这些位值本身不等于非法 CSR 写入。 | `XS/backend/fu/NewCSR/Unprivileged.scala:18–38` 允许写 FRM 三位；`NewCSR.scala:1047,1629` 标识 5/6/7；`backend/vector/Decoder/DecodeChannel/SimpleDecodeChannel.scala:148,163,175` 在动态 rm 且使用 rm 的指令上置非法指令。 | Fatal 只给模型异常及停止状态。改选 Illegal 后，FP execute 返回 `Illegal_Instruction()`，但现有 Rust testcase 不支持 FP、FRM 初始化或 cause=2，仍不能生成。 | 香山平台保留现有 Illegal；不改为 Fatal。若做仅依据 ISA 的跨实现测试，按用户原则用域守卫/assert 排除未定义的执行组合，而非禁止 CSR 写 FRM。 |
| R2 PMP RW | **WARL。** M:3409–3410：“R, W, and X fields form a collective WARL field”；CSR:668 禁止因不支持的 WARL 值而抛异常。此处不覆盖 Smepmp.MML=1 的扩展重解释，见 M:2416–2422；当前 Sail 没有实现该模式。 | `XS/backend/fu/NewCSR/PMPEntryModule.scala:39–49` 将 W 置 `W && R`、保留 X；`NewCSR.scala:612–615` 把此结果送入 CSR。旧 `fu/PMP.scala:89–98` 同样清 W。Sail 会把 RWX 全清，写 0x06 时，X 的结果不同。 | 合法旧 PMP 状态 + CSRRW 的源值含 RW=10 可执行；Fatal 没有写完成的后态。现有 Rust testcase 只把 PMP 用作固定初始化，不以 CSR 写为 payload。 | **合法化**。现配置已正确选择此方向。若要精确比较香山 CSR 读回，Sail 需增加/调整平台合法化策略；不能将两个合法 WARL 结果差异判成 ISA 违规。 |
| R3 CBIE | **WARL。** M:2247–2253、S:905–908 将 CBIE 定为 WARL、10 为保留；CMO:637–638 亦说明 envcfg 是 WARL。不能把写 CBIE=2 和合法 CBIE=0 下执行 CBO.INVAL 的非法指令混为一谈。 | `XS/backend/fu/NewCSR/CSRDefines.scala:195–200` 只列 0/1/3；`CSRBundles.scala:77` 定义字段；`CSRModule.scala:29–35` 只在新值合法时更新，因此写 2 保持旧 CBIE。 | Fatal 无写完成后态；ClearPermissions 得到 CBIE=0 的合法后态。现有 testcase 不接纳 CSR payload，且 `sample.rs:230–231` 要求 menvcfg=0。 | **合法化**；当前模型清 0 符合标准但不总等于香山保留旧值。精确平台比较需策略对齐；不应 assert 排除合法的 WARL 写指令。 |
| R4 xtvec | **WARL。** M:1162–1164、1190–1198；S:339–351 为 MODE≥2 reserved。官方 `src/priv/images/bytefield/stvec.edn:20–21` 明标 MODE 为 WARL。 | 当前新 CSR：`XS/backend/fu/NewCSR/CSRBundles.scala:16–19`、`CSRDefines.scala:158–162`、`CSRModule.scala:29–35`，保留旧 MODE、可更新 BASE；`MachineLevel.scala:133–145` 特殊 mtvec reset 分支同样如此。旧 `fu/CSR.scala:283–285,453–455,792,831` 是清 bit1，可能得到不同 MODE；不能混用两代实现。 | Fatal 无 CSR 写完成后态；Ignore 在旧 MODE 合法时给合法 MODE。testcase 骨架设置 mtvec，但不能把任意 mtvec 写作为被测 payload，也不能拿被覆盖的 trap 地址当自由前态。 | **合法化**，保留当前 Ignore。它保留旧 MODE，但 BASE 取新值，不是忽略整次写入。 |
| R5 Zdinx | **reserved。** Zfinx:89–100 规定 RV32 双精度操作数必须偶数起始寄存器，奇数使用为 reserved；I:124 给保留指令的 UNSPECIFIED 口径。没有强制 cause=2。 | 当前香山配置为 RV64（`XS/Parameters.scala:52,55` 默认 XLEN/HSXLEN=64）；`XS/backend/decode/isa/Extensions.scala:162–175` 的实现扩展列表无 Zfinx/Zdinx，不能把 RV64 D 扩展奇数 f 寄存器当成此情形。当前 IR 的 `hartSupports(Zdinx)=false`，且 XLEN=64。 | 触发点在 **encdec 守卫** `validDoubleRegs`，不是 D 指令 execute 主体。当前配置不可达；改变为 RV32/Zdinx 后，Fatal 仍仅有模型异常，Illegal 返回 false 使该编码不匹配。Rust testcase 不支持该架构/指令。 | 当前无需改动；通用 ISA 测试按用户原则**排除该未定义编码**，如需实现应在译码域表达守卫/assert。不要把不可达调用登记为 RV64 新 coverage。 |
| R6 AMOCAS | **reserved。** Zacas:44–49 是 RV32 AMOCAS.D；Zacas:99–104 是 RV64 AMOCAS.Q。RV64 AMOCAS.D 单寄存器不受此奇偶约束；rs1 不受此约束。 | `XS/backend/decode/isa/Instructions.scala:43–46`：AMOCAS.Q BitPat 固定 rs2[0]=rd[0]=0；`backend/vector/Decoder/DecodeChannels.scala:139–144,382–388` 未匹配产生非法 uop；`DecodeStage.scala:135` 接入 illegalInstr。源码支持平台选择非法指令，未做 emu 复测。 | 触发点在 `amo_encoding_valid`/encdec；Illegal=false 后无合法 AMO constructor 编码。现有 testcase 不支持 AMO，也不能通过同一个 execute-clause 入口覆盖被编码准入拒绝的指令。Fatal 无内存/寄存器操作完成的架构期望。 | 香山译码测试可保留 Illegal 选择；仅依 ISA 的测试按用户原则**assert 排除未定义编码**。需要原始指令字的译码测试入口，而不是保留 Fatal 样本冒充 AMO 结果。 |

表内“标准允许”不等于有唯一跨实现后态；“香山源码选择”也不等于本轮已证明某份 emu/NEMU 二进制的行为。

## 模型配置与实际冻结 IR

六项策略来自 `sail-riscv/model/core/platform_config.sail:64–99`，读取 `base.reserved_behavior.*`，并非该 TOML 中的符号寄存器。基础 TOML 没有覆盖这六个 let；直接核对实际 IR，防止只凭模板作结论。

| 调用 | 模型配置键 | 模板与实际 IR 的选项 | 选另一个选项的效果 |
| --- | --- | --- | --- |
| R1 | `base.reserved_behavior.fcsr_rm` | `config.json.in:53`，IR:11213–11217：`Fcsr_RM_Illegal` | Fatal 抛模型异常；Illegal 返回 None，由 FP 调用者返回 `Illegal_Instruction()`。 |
| R2 | `base.reserved_behavior.pmpcfg_write_only` | 模板:57，IR:11219–11223：`PMP_ClearPermissions` | Fatal 停止；Clear 将 R/W/X 清零，A/L 随后继续合法化。 |
| R3 | `base.reserved_behavior.xenvcfg_cbie` | 模板:61，IR:11225–11229：`Xenvcfg_ClearPermissions` | Fatal 停止；Clear 得到 CBIE=0。无 Zicbom 时，调用者直接清 0，不进入此分支。 |
| R4 | `base.reserved_behavior.xtvec_mode` | 模板:65，IR:11231–11235：`Xtvec_Ignore` | Fatal 停止；Ignore 保留旧 MODE、采用新 BASE。 |
| R5 | `base.reserved_behavior.rv32zdinx_odd_register` | 模板:69，IR:11237–11241：`Zdinx_Illegal` | Fatal 在编解码辅助中抛模型异常；Illegal 返回 false。 |
| R6 | `base.reserved_behavior.amocas_odd_register` | 模板:45，IR:11207–11211：`AMOCAS_Illegal` | Fatal 在编解码辅助中抛模型异常；Illegal 返回 false。 |

IR 仍保留 Fatal 分支的代码和异常构造子定义，不表示该常量配置下可执行。以 R1 为例，IR:63674–63692 将 Fatal 分支明确守卫为 `fcsr_rm_reserved_behavior == Fcsr_RM_Fatal`，与 IR:11215 的 Illegal 常量冲突。其余五处同理。IR:11350–11351 确认 Zacas 支持为 true；IR:11413–11417 确认 Zfinx/Zdinx 支持为 false。IR:9131 起的 XLEN 为 64。

**与 LOAD/STORE 的关系**：R2 是 **CSR 写入** 时检查，不是 pmpCheck 每次读取 PMP 时检查。普通 LOAD/STORE 不写 pmpcfg、xenvcfg 或 xtvec；也不选择 FP 舍入模式、不调用 Zdinx/AMOCAS 编码守卫。因此，任意符号 PMP 数组出现 R=0/W=1，并不会自动触发 R2。NA4 在 grain>0 时触发的是现有 assert，另见后文。把这些 Fatal 分支当作当前 LOAD/STORE 已出现的慢终态没有依据。

## 前态是否可满足、是否能真实构造

下表的“假设 Fatal”只作源码条件分析；本轮没有切换策略或修改 IR。六处当前 Fatal 条件均与固定策略矛盾，因而没有当前配置的 `Error_reserved_behavior` 见证；这比“暂时没搜到样本”更强。

| 调用 | 触发条件与静态构造方式 | 架构可达性 | 当前配置/入口的限制与见证结论 |
| --- | --- | --- | --- |
| R1 | F 可用、FS 非 Off；`li t0,5; csrw frm,t0; fadd.s f0,f0,f0,dyn`。rm=DYN 且 FRM∈{5,6,7}，源码 `fext_insts.sail:49–63,448–463`。f0 可取正常 NaN-boxed 单精度数。 | **存储 FRM=5 是可写可达状态**，不是只有符号注入才有；随后 FP 行为在 ISA 层是 reserved。`fdext_control.sail:38–39`、`fdext_regs.sail:514–517` 直接保存三位 FRM。 | 当前走 Illegal，不走 Fatal。本轮未得到此 FP 分支的具体 SMT 样本；静态构造不计 SAT 实测。 |
| R2 | M 态、可写且未锁的 pmpcfg entry；CSR 源值对应字节=0x02 或 0x06。`pmp_regs.sail:99–114,135–150`。 | **前态旧 pmpcfg 合法，写操作数含保留 RW 组合仍是允许的 WARL 写**。合法化后不会建立 R=0/W=1 的可读 PMP 状态。原始符号数组直接注入 RW=10 是另一回事。 | 假设 Fatal，辅助函数触发条件没有自相矛盾；当前 Clear 不抛异常，LOAD/STORE 不调用此写端。无本次 Fatal 见证。 |
| R3 | Zicbom 可用、CSR 权限允许，写 menvcfg/senvcfg 的源值含 CBIE=2，例如 0x20。`sys_regs.sail:385–415,439–442`。 | 旧 CBIE 可以合法；保留值只出现在写操作数中，可正常执行并被合法化。**把 CBIE=2 作为后续指令前态**则不能由合规 WARL 写入得到。 | 当前 Clear；未取 Fatal 见证。普通 LOAD/STORE 不调用该写 helper。 |
| R4 | M 态写 mtvec，或有权限写 stvec，旧 MODE=0/1，新值如 `0x80000102`。`sys_regs.sail:466–475`，`exceptions/sys_exceptions.sail:98–101`。 | 写指令可构造；旧 MODE 合法。Ignore 后 MODE 仍合法。把 MODE=2/3 直接作为原始前态绕过写端，不是合法运行态。 | 当前 Ignore；无 Fatal 见证。LOAD/STORE 的异常处理以后若读到保留 MODE，走另一处 `internal_error`，不是 R4。 |
| R5 | RV32、Zdinx 已启用，D 类编码使用奇数 X 寄存器；`dext_insts.sail:219–229,249–263`。 | 指令字可通过 `.4byte` 构造，不需非法 CSR 前态；执行含义未由通用 ISA 指定。 | 当前 RV64、Zdinx=false，**架构条件也矛盾**；即便只改 Fatal 枚举仍不可达。Illegal 策略在编解码阶段拒绝，不代表执行时已生成陷阱后态。 |
| R6 | RV64/Zacas，AMOCAS.Q 的 rd 或 rs2 为奇数；或 RV32/Zacas 的 AMOCAS.D。`zaamo_insts.sail:25–40,59–61`。 | 原始指令字可构造；内存可设为正常 DRAM，但保留编码本身没有通用 ISA 唯一期望。RV64 AMOCAS.D 不触发。 | 当前 Illegal 编码守卫排除；`isarch/exec.rs:1870–1878` 在 execute 前先构造合法 `encoding_paths`。无当前 Fatal 见证；仅执行 AMO clause 也不能覆盖这些被排除的字。 |

这里必须分开三个问题：SMT 是否允许某组位、真实机器能否建立该前态、该指令是否有规范指定的期望。第一项成立，不能替代后两项。

## SailException 的后态究竟是什么

### 源码链路

1. `sail-riscv/model/prelude/errors.sail:11–24` 定义模型内部 exception，`reserved_behavior` 抛 `Error_reserved_behavior`。这不是 `E_Illegal_Instr`，也不是架构 `Memory_Exception`。
2. IR:8671–8717 的各类型特化构造异常值，写 `current_exception`、`have_exception=true`、`throw_location`，然后 `arbitrary`。`isla/isla-lib/src/executor/frame.rs:444–458` 从这些槽读取异常。
3. `isla/src/isarch/exec.rs:1926–1941` 在样本通道开启且 `Run::Finished` 时，用异常值替换返回槽；不只对 Poison 作类型判断。`:2015–2044` 在完成路径可满足后收集样本/ResidentPath。`:2182–2185` 阻止该终态进入旧式“正常指令 JSON”。
4. `isla/src/isarch/samples.rs:270–293` 由事件取前态，由完成帧的已初始化寄存器取 post；`:303–314` 单独标记 `SailException` 并保存异常值作为 result。不存在“发生 Fatal 就回滚到指令前”的步骤。
5. `isla/isla-lib/src/executor/samples.rs:141–160` 中实际 JSON 字段是 `pre_registers`、`post_registers`、`pre_memory`、`post_memory`，不是顶层 `post`。`:295–319,327–385` 用同一个求解模型具体化寄存器与已发生的访存事件。未访问/未初始化的状态可能缺项，内存前态还允许未知字节；不能承诺所有字段均有完整可比较数值。
6. `samples.rs:546` 的终态类型一致性检查保证 Normal 与 SailException 不能互相认证。judge 能重现异常消息/停止状态，不等于给真实硬件指定了预期 trap。

因此，**post 是执行器收集终态时的状态**；在这些未捕获 throw 路径中通常是抛出点传播后的状态，可能已有先前副作用，不能当成“该指令正常完成后态”或“完整陷阱入口后态”。例如一次 pmpcfg 多字节写可能在后面字节 Fatal 前已更新前面字节；`pmp_regs.sail:138–149` 没有异常事务回滚。

### 与架构非法指令的区别

`sail-riscv/model/sys/insts_begin.sail:16–33` 将 `Illegal_Instruction()` 定义为 **ExecutionResult 的一个返回构造子**；它本身不是模型 throw。`fext_insts.sail:451–452` 的 Illegal 分支返回该构造子。完整取指/执行循环随后由 `postlude/step.sail:215–219` 调用 `handle_exception(..., E_Illegal_Instr())`，此时才形成 cause=2 的陷阱状态。

isarch 的 clause 执行直接运行 execute，不自动再执行整个 step 陷阱处理。因此即使切到 `_Illegal`，也要分清：

- 得到了可解释的 `Illegal_Instruction` **结果标记**，可以据它设计硬件 cause=2 检查；
- 尚未必得到 `mcause/mepc/mtval/PC/mstatus` 全套陷阱入口 post。

特别是 R5/R6 的 `_Illegal` 发生在 encdec 守卫，结果是编码不匹配；还需原始指令字译码入口，不能把“返回 false”说成 execute 已返回 `Illegal_Instruction`。

Sail fatal 时的期望是停止模型运行/报告模型异常。`main/main.sail:12–22` 捕获后打印，`prelude/errors.sail:26–31` 打印 Fatal 文本；没有定义“硬件也应该退出模拟器”或“把此消息翻成 cause=2”的规则。DUT 和 NEMU 是机器状态/陷阱执行者，不能以该模型内部消息为共同架构 golden。

### 已有产物核对

只读遍历 `agents/fuzz_strategy_20261112/exp` 下名称匹配 `*samples*.jsonl` 的文件，逐行解析，限同时含四个字段 `pre_registers/post_registers/result/terminal` 的记录。第一次完成扫描读取到 162 份文件；再次扫描列出 174 个路径，其中 12 个在读取前已不存在（共享区已有他路任务活动），实际有效记录相同：

| 结果构造子 | 带终态的样本记录数 |
| --- | ---: |
| `Retire_Success` | 300 |
| `Memory_Exception` | 408 |
| `Error_internal_error` | 49 |
| `Error_reserved_behavior` | **0** |

49 条内部错误由 26 条 `vmem_pte.sail:152`、19 条 `:153` 的 H 未实现，以及 4 条 `vmem.sail:214` 的 SATP MODE 错误组成。这里有重复导出、不同配置和 truncated 样本，**不得解释为独立路径总数或错误占比**；没有扫描全仓所有命名形式的样本，也没有通过文本不存在证明任意历史版本没有该异常。

可核对的非 truncated 实例：

[agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/pmp-small-count-20261117/pmpcount-20261117-n2-export-store-30s-r1/samples.jsonl](raw/pmp-small-count-20261117/pmpcount-20261117-n2-export-store-30s-r1/samples.jsonl) 第 4 行：

```text
sample_id      = 3
path_signature = 1693221581765226302
truncated      = false
terminal       = SailException { throw_location: prelude/errors.sail:21.41-21.106 }
result         = Error_internal_error("sys/vmem.sail:214: invalid translation mode in satp")
ret_val        = 同一模型异常的格式化表示
pre.satp       = post.satp = 0x1000000000000000
pre.privilege  = post.privilege = Machine
pre_memory     = post_memory = []
mcause/mepc/mtval = 未出现在该样本的寄存器映射中
```

这里 `pre/post` 仅为展示缩写，实际字段名仍是 `pre_registers/post_registers`。该样本的 MPRV=1、MPP=S，故 Machine 当前态仍进入 S 有效特权翻译。此例直接支持“模型异常样本可以有具体前后字段，却没有 cause=2 架构期望”，**不是 R1–R6 的保留行为见证**。四份样本与原 DAG 的对应关系已在 [reserved-values-audit.md A1](reserved-values-audit.md#a1-四份样本在哪里) 登记，本轮重新读取原 JSONL 核对。

## 现有 Rust testcase 生成链能否使用

答案是：**六类原始 Fatal 样本都不能直接用，改选 Illegal 或合法化也不足以单独打通当前链路。**

主 `isla@96c41a82` 的 fuzz 代码仍有 `fuzz/difftest.rs:101–124` 的外部 worker 接口；不能据此声称主树已有通用 Rust 汇编生成器。本次按用户要求，继续读取现存 Rust testcase 工作树，未用历史 Python 脚本推断当前行为。

以 `.worktree/isla-ablation-20261114/src/isarch/fuzz/` 为依据：

| 环节 | 现行约束与证据 | 对本任务的影响 |
| --- | --- | --- |
| 指令恢复 | `testcase/sample.rs:84–109` 只识别 LOAD/STORE；历史展示字符串分支 `:122–130` 只识别 ld/sd。 | FP、CSR、AMOCAS、RV32 Zdinx 均拒绝，不能仅把它们的字符串塞进样本。 |
| 输入状态 | `sample.rs:190–238` 要求 samples v1、非 truncated、Sv39/Sv48、U/S 前态、MPRV=0、menvcfg=0、MDT=0、空 TLB。 | “全符号 SMT 可满足”与该硬件可构造域之间存在实质差距。 |
| 期望恢复 | `sample.rs:312–334` 只接受 Retire_Success 或 Memory_Exception，后者限定 4/5/6/7/13/15；其它返回“不支持此样本结果”。 | `Error_reserved_behavior`、`Error_internal_error`、`Illegal_Instruction` 都不在支持集合中；cause=2 没有现成接纳分支。 |
| 汇编初始化 | `testcase/program.S:8–21` 固定关闭 delegation、清 menvcfg、设置 mtvec 和 PMP；`testcase.rs:79–105` 恢复 satp、通用寄存器及 mstatus。 | 没有恢复任意 FRM/FP、符号 PMP 数组或任意 trap-vector 前态的逻辑。 |
| payload 与检查 | `testcase.rs:113–128` 写 `.4byte` 并比较 trap cause/tval/mepc，`:130–145` 检查 rd/内存。 | 骨架有陷阱观察能力，但必须先扩展输入语义和支持集合。不能从“存在通用 cause 字段”推断 FP/非法编码现已支持。 |

按三种语义分别处理：

- **标准/平台指定非法指令**：需要合法可构造前态、原始编码、明确 cause=2 结果与正确 trap 观察。Fatal 不能代替这些数据；`_Illegal` 提供的标记也不能绕过生成器支持范围。
- **WARL**：测试对象是 CSR 写入及合法化结果，不能拿非法读回状态作运行前态。若 DUT 和 Sail 选择不同合法映射，先明确平台映射或只核验标准允许集合；现有 LOAD/STORE testcase 不承担该 CSR 功能。
- **未定义/UNSPECIFIED**：未声明平台规则时没有唯一 expected。按用户原则，应在适当输入域用 assert 排除，不写一个任意后态让硬件匹配。不可将有规定的页错误/访问错误一并排除。

## WARL 写入保留值的建模是否与 RISC-V 标准一致

### 审计范围与判定方式

对全模型检索 `WARL`、`legalize_*` 定义和所有 `write_CSR`，得到 **34 个 `legalize_*` 函数定义**，下表按同一语义合并列出全部函数；另外检查非此命名的 PMP 写/读辅助、FRM、向量配置、mtval/stval 和 HPM counter 写端。这里审的是现有模型对写入值的处理，不宣称覆盖尚未实现扩展的所有 CSR。

判定中的“一致”是静态规则一致，并要求旧状态由模型正常初始化/合法写入得到；不是全配置动态验收。WARL 合法化只保证合法机器状态下的 CSR 行为；`[symbolic_registers]` 直接覆盖寄存器不会经过这些写端。`Mk_*` 只包装原始 bits，**不会自动清掉 bitfield 未命名的位**，IR:23454–23456 的 `Mk_Medeleg` 是可直接核对的例子。

### 指定重点逐字段核对

| 字段/写端，Sail 路径均在 `sail-riscv/model/` 下 | 手册原文证据 | Sail 的实际行为 | 判定与差异 |
| --- | --- | --- | --- |
| SATP MODE：`core/sys_regs.sail:746–775`、`sys/vmem.sail:183` | S:1049–1052：“if satp is written with an unsupported MODE, the entire write has no effect”。 | 编码未知或相应 Sv 扩展不可用时返回整个 prev_value，保留 MODE/ASID/PPN；支持的模式接收整值。 | **一致**。不是只清 MODE、不是抛非法指令。已注入非法 prev_value 时仍保留旧非法值，不能据此反指正常写端错误。 |
| SATP Bare+其余位非零：同上 `:756,766` | S:1011–1016 明确此写法对剩余字段及翻译/保护行为均有 UNSPECIFIED 效果。 | 接受所写 bits，后续 Bare 按直译处理。 | 标准未约束的一个模型选择，不能作为通用 golden。按用户原则应**在该未定义写法/执行域排除**；不要扩大为过滤所有非 Bare 模式或所有不支持 MODE 的写操作。 |
| SATP ASID/PPN：同上；`core/xlen.sail:24–37` | S:1054–1061：ASIDLEN 可为 0，低位先实现，ASIDMAX 为 9/16；S:988–991：PPN 可以不覆盖所有物理页。 | 模型固定 ASIDLEN=9/16、允许全部相应位，没有 ASID 短宽度配置；注释 `sys_regs.sail:744–745` 有 TODO。PPN 接受字段全宽。 | **作为最大 ASIDLEN/相应 PPN 实现一致**，不是当前已经发现的标准错误。与 ASIDLEN 更短的特定硬件不自动一致；不应凭 TODO 宣称当前配置违规。 |
| PMP R/W/X：`pmp/pmp_regs.sail:99–114` | M:3409–3410 + CSR:658–672。 | 选 Clear 后，RW=10 的 R/W/X 都变 0；Fatal 会停止。locked 时不更新。 | 当前 Clear **一致**；**Fatal 不是合规 WARL 写入结果**。香山清 W、保留 X，与 Sail 可合法不同。Smepmp.MML=1 是其它语义，不能套此判断；当前没有该扩展模式。 |
| PMP A=NA4 与 grain：`pmp_regs.sail:116–130` | M:3521–3530：“When G≥1, the NA4 mode is not selectable”。 | G>0 时 NA4 不支持，映射为 OFF；其它不支持的 A 也转 OFF。 | **一致**；标准不要求一定转 NAPOT。香山 `PMPEntryModule.scala:48–49` 转 NAPOT，是平台差别。当前 TOML grain=10，只影响写端/读端，原始符号 A=2 仍须另约束。 |
| PMPADDR、锁与粒度读回：`pmp_regs.sail:70–89,154–165`；`pmp_control.sail:118–122` | M:3378–3384、3524–3533、3547–3551。 | RV64 存低 54 位；读 NAPOT 强制低 G-1 位为 1，OFF/TOR 强制低 G 位为 0；锁住本项/后项 TOR 锁时禁止地址更新。检查经 `pmpReadAddrReg`，不是直接用裸数组地址。 | 已核对部分 **一致**；没有把“NA4 无法写入”误作“所有符号前态 A 已合法”。未做全粒度/锁组合动态验证。 |
| xtvec.MODE/BASE：`core/sys_regs.sail:466–496` | M:1162–1177、1190–1198；S:328–363；`src/priv/images/bytefield/stvec.edn:20–21`。 | MODE=0/1 原样；2/3 选 Ignore 保留旧 MODE，新 BASE 生效，低地址两位天然 0。 | 当前 Ignore **一致**；Fatal 不提供 WARL 写完成语义。其旧 MODE 必须原本合法。当前新香山与此 MODE 规则一致，旧 CSR 清 bit1 不同。 |
| xenvcfg.CBIE/CBCFE/CBZE：`sys_regs.sail:385–417` | M:2233–2253、S:903–908、CMO:637–638；无相应扩展时读零。 | CBIE=2 清 0；Zicbom/Zicboz 不可用时对应字段清 0；其它支持位接收。 | 当前 Clear **一致**；Fatal 不合 WARL 写语义。Sail 清 CBIE 与香山保留旧值要分开评估。 |
| xenvcfg PBMTE/STCE/LPE：`sys_regs.sail:394–417` | M:2178–2186、2223–2229、2283–2292；S:944–948。 | 按 Svpbmt、Sstc、Zicfilp 支持开关保存或清 0。 | 相关字段的写入合法化方向 **一致**；未实现的其它扩展字段保持原有零初值。不能由全符号注入的任意位推断写端已允许这些值。 |
| xenvcfg.FIOM：`sys_regs.sail:87–89,397,411` | M:2153–2154、S:838–839 给“不支持 S 或只支持 Bare 时可只读零”的具体许可；M:2316–2317 又允许 menvcfg 的 WARL 字段只读零。 | 只受 `sys_enable_writable_fiom` 控制，不按翻译能力检查。模板 true，基础 TOML `:49` 及冻结 current.toml `:49` 改为 false；Sail 注释声称有 S+分页时必须可写。 | **配置/规范解释待确认**：当前基础有分页而固定 FIOM=0，与模型自身注释及手册具体条件有张力；不把“WARL 总可任选合法值”当充分证明，也不把这条静态疑点写成已复现 ISA 违规。保留问题，不能因此过滤正常访存。 |
| mstatus.MPP/SPP：`sys_regs.sail:154–165,237–238` | M:430–439：xPP 只能保存本级和已实现的更低特权级；CSR:658–672。 | MPP=10 或其它不支持模式映射到最低已支持模式；SPP 在无 S 时清 0。 | **一致**。写 MPP=10 不应产生非法指令。直接注入 MPP=10 再 MPRV 访存是非法前态问题。 |
| mstatus.SXL/UXL：`sys_regs.sail:219–221,258–266`，sstatus 经 `:676–698` | M:524–540 明确允许只读固定于 MXLEN；M:542–544 要求 UXLEN≤SXLEN。 | 正常初始化 RV64 取 2，无对应模式取 0；之后写时保持原值。sstatus 写 UXL 也被保持。 | **一致**，不支持动态宽度本身不是缺陷。固定合法初值是前提；全符号注入 0/3 并不因写端存在就自动合法。当前基础已 pin SXL/UXL=2。 |
| mstatus.FS：`sys_regs.sail:232–236` | M:799–845，尤其 `:843`：“If neither the F extension nor S-mode is implemented, then FS is read-only zero”；Zfinx:156–164 要求 Zfinx 下 FS=0。 | 仅在 `hartSupports(Zfinx)` 时清 FS；否则无条件接受 v[FS]。 | 当前有 F/S 的模型可符合；**通用配置差异已确认**：F=false、S=false、Zfinx=false 时仍可写 FS=3，违反上述只读零要求。是条件分支缺失，不能称当前 RV64 F/S 配置已实测出错。 |
| mstatus.VS/XS/SD：`sys_regs.sail:230–255` | M:799–837、856–882。VS 有 v 寄存器时不能只读零；无 v/S 时必须零；XS 是只读汇总；SD 是只读 Dirty 汇总。 | 有 Zve32x 即保存 VS，否则清 0；XS 固定 Off；SD 由 FS/VS/XS 的 Dirty 合成。 | **在当前无其它 XS 上下文的实现范围一致**；VS=0/1/2/3 都有定义，不是 reserved。FS/VS=Off 后使用状态应产生非法指令，不是 assert 的理由（M:884–886，V:92–95）。 |
| mstatus.MBE/SBE/UBE、MPRV、SUM/MXR、TVM/TW/TSR：`sys_regs.sail:167–203,216–229` | M:593、634–636、728–774；相关字段支持/只读规则；M:524–544。 | MBE/SBE 保持旧值；UBE 未建字段，在正常零初态下保持零；MPRV 在无 U 时零；SUM 等按分页或特权支持接收/清零。 | 固定小端等选择在正常初始化与既有实现范围内可符合标准；**没有因为“不接收写入值”就判成 WARL 不一致**。这些字段的执行语义未在本轮逐指令复测。 |
| mstatus.MPELP/SPELP：`sys_regs.sail:213,223` | M:1150–1158，尤其无 S 时 SPELP 只读零。 | 两者仅按 Zicfilp 支持决定保存/清零，SPELP 没再检查是否支持 S。 | **通用配置差异已确认**：Zicfilp=true、S=false 时 SPELP 可写 1，与 M:1158 不符；当前有 S 的配置不触发此差异。 |
| misa：`sys_regs.sail:78–85,102–129` | M:21、31–34、68–71、185–192；扩展依赖另见 V 扩展原文。 | MXL 保持；可写关闭时整个保持；清 C 导致下一条不对齐时保持整值；支持位按模型能力写入，D 依 F，V 依 F/D，S 依 U，I/E 固定。 | **从合法初态出发的这些合法化规则一致**，平台可对扩展位组合施加额外限制。当前 TOML writable_misa=false；任意符号 misa 不会自动满足 F/D/V 依赖，属于注入域问题。未把固定 misa 与符号 misa 当成同一路径。 |
| fcsr.frm/fflags：`extensions/FD/fdext_control.sail:37–39`、`fdext_regs.sail:507–517` | F:56–65、74–95、106–112。规范把保留行为挂在**使用保留舍入模式执行 FP**，没有要求 CSR 写入时清 FRM=5/6/7 或抛异常。 | 截取 3 位 FRM/5 位 flags 直接保存并标记上下文脏；执行 FP 时另选 Illegal/Fatal。 | **写端一致，不应仿照 PMP 把 FRM=5 清 0**。不能把所有“名字叫保留值”的存储都归入 WARL 排除。 |

### 其余全部 legalize 函数及相关写端

| 函数/字段 | Sail 位置与行为 | 手册原文与判定 |
| --- | --- | --- |
| `legalize_mseccfg` | `core/sys_regs.sail:310–325`：MLPE 按 Zicfilp；SSEED/USEED 按模式、Zkr 和配置可写性处理。 | M:2333–2347、2493–2500；正常旧态下相关位处理一致。当前不实现 Smepmp，不把保留的 MML/MMWP/RLB 当作已实现功能。 |
| `legalize_xepc`，另含 `align_pc` | `sys_regs.sail:509–520`：支持 Zca 时写端仅清 bit0，否则清 bit1:0；读端按当前 C/Zca 是否开启掩 bit1。 | M:1685–1696、S:557–561。**一致**，动态 IALIGN=32 时 mepc[1] 仍可写、读时掩零，没有把写端和读端混为一谈。 |
| `legalize_scounteren`、`legalize_mcounteren` | `sys_regs.sail:550–564`：按 sys_writable_hpm_counters 掩 HPM，低 CY/TM/IR 可写，高位舍弃。 | M:1612–1616、S:517–521 允许各位只读零；当前选择与宽度处理一致。关闭某 enable 后低特权读计数器的**非法指令行为应保留**。 |
| `legalize_mcountinhibit` | `sys_regs.sail:581–584`：HPM 掩码，低位 101，禁止 time inhibit。 | M:1625–1651。**一致**；time 不受该机制暂停。 |
| `legalize_sstatus` | `sys_regs.sail:676–698`：只更新 sstatus 可见字段再走 mstatus 合法化。 | 与 M:524–540、799–882 及 sstatus 视图规则一致；共享前述 FS/SPELP 配置边界，不重复算独立问题。 |
| `legalize_mip`、`legalize_mie` | `core/interrupt_regs.sail:29–54`：按支持模式/中断扩展写相关位；STCE=1 时保留软件 STIP 储存位，stimecmp 驱动另算。 | M:1425–1443、2223–2231：WARL/只读位和 SEIP 软件部分处理方向一致。这里只审写端，不替整个外部中断合成路径作验收。 |
| `legalize_mideleg` | `interrupt_regs.sail:56–70`：M 级中断委托位清零，S 级支持位可写。 | M:1260–1270、1312–1314 允许可委托子集，不能固定 M 级位为一。**该选择一致**。 |
| `legalize_medeleg` | `interrupt_regs.sail:89–91`：把全部 v 包成 64 位 Medeleg，只清 bit11。`read_CSR:113` / 写端 `:119–121` 直接读写 bits。 | M:1316–1320 要求 bit11、bit16 只读零。**差异已确认**：写 v=0x10000 后 bit16 保留为 1。IR:23454–23456、23485–23489 证明 Mk 不掩未命名位。这是实际写端遗漏，不能通过“只允许合法前态”消除；应修写端，不能 assert 禁止该 CSR 操作数。 |
| `legalize_sip`、`legalize_sie` | `interrupt_regs.sail:159–187`：通过委托掩码只改可写且可见的同名位。 | S:473–476、M:1425–1443。写端方向一致；不存在保留位触发 Fatal。 |
| `legalize_smcntrpmf` | `extensions/Smcntrpmf/smcntrpmf.sail:11–21`：只更新 MINH/SINH/UINH/VSINH/VUINH，不支持的模式位清零，其余保持。 | Cntr:40、48 要求不实现模式位为零、OF 为零；在正常零保留位旧态下相关位一致。任意符号注入 OF=1 不被这个写端修复，不代表 OF 正常可写。 |
| `legalize_srmcfg` | `extensions/Ssqosid/ssqosid.sail:19–26`：RCID/MCID 分别按配置宽度掩低位。 | QoS:45–47、99–100：均为 WARL，支持位数是平台选择。**一致**；当前最少一位是模型能力限制，未声明穷尽所有合规平台。 |
| `legalize_hpmevent` | `extensions/Zihpm/zihpm.sail:195–205`：低 32 位事件保留；支持 Sscofpmf 时写 OF/xINH；不支持 H 时 VSINH/VUINH 清 0。高半写入口 `extensions/Sscofpmf/sscofpmf.sail:46–48` 也复用。 | M:1534–1548 允许平台定义事件与 WARL 精度；Cof:52–64 要求未实现模式的 inhibit 位为零。**在当前 H 不支持范围一致**；不能推成已支持 H。 |
| `legalize_mstateen0` | `extensions/Stateen/stateen_regs.sail:64–72`：更新受支持的 SE0/ENVCFG/SRMCFG/FCSR/C，其他位从正常零旧态保持。 | Stateen:133–150、177–182、257–277；未实现状态/保留位需零，F=1 时 FCSR 控制位为零。当前支持范围下方向一致；SE0 可只读零必须满足无 H 且对应 sstateen 全零的前提，不能把配置开关当无条件许可。 |
| `legalize_mstateen1/2/3` | `stateen_regs.sail:75–77`：完整保持旧值，正常初始化全零。 | Stateen:161–182。当前无 H、对应 sstateen1/2/3 全零时，bit63 可只读零，**符合此受限配置**；若以后启用 H 则需修改，不能签全配置一致。 |
| `legalize_hstateen0` | `stateen_regs.sail:117–124`：先受 mstateen 掩码，再改支持字段。 | Stateen:129–150、177–182。写端屏蔽方向符合上下级约束；**H 当前未实现，实际 H 配置整体一致性未验证**。hstateen bit63 在 H 实现时必须可写，不能误用 SE0 只读零配置。 |
| `legalize_hstateen1/2/3` | `stateen_regs.sail:127–136`：v 与对应 mstateen 相与；读端 `stateen_csrs.sail:67–74` 再掩码。 | Stateen:133–150、161–182；相关写/读屏蔽规则一致，H 可用性仍未验证；来自非法上级全符号位的结果不当作合法状态证明。 |
| `legalize_sstateen0` | `stateen_regs.sail:169–176`：写 FCSR/C 后受 mstateen/hstateen 掩码；读端 `stateen_csrs.sail:99–102` 同样掩。 | Stateen:137–150、257–263。相关支持位与层级屏蔽方向一致，保留零初态前提同上。 |
| `legalize_sstateen1/2/3` | `stateen_regs.sail:179–181`：保持旧值；正常初始化全零、无已实现字段。 | Stateen:133–139。当前保留位只读零选择一致；任意符号注入这些数组不是正常 CSR 行为。 |

上述表合计覆盖 34 个定义：sys_regs 13、interrupt_regs 6、Smcntrpmf/Ssqosid/Zihpm 各 1、Stateen 12。

为便于逐函数核对，完整名字和定义行号如下（文件均位于 `sail-riscv/model/`）：

| 文件 | 定义清单 |
| --- | --- |
| `core/sys_regs.sail` | `legalize_misa:102`、`legalize_mstatus:205`、`legalize_mseccfg:310`、`legalize_xenvcfg_cbie:385`、`legalize_menvcfg:394`、`legalize_senvcfg:408`、`legalize_tvec:466`、`legalize_xepc:509`、`legalize_scounteren:550`、`legalize_mcounteren:562`、`legalize_mcountinhibit:581`、`legalize_sstatus:696`、`legalize_satp:746`。 |
| `core/interrupt_regs.sail` | `legalize_mip:29`、`legalize_mie:43`、`legalize_mideleg:56`、`legalize_medeleg:89`、`legalize_sip:166`、`legalize_sie:186`。 |
| `extensions/Smcntrpmf/smcntrpmf.sail` | `legalize_smcntrpmf:11`。 |
| `extensions/Ssqosid/ssqosid.sail` | `legalize_srmcfg:19`。 |
| `extensions/Zihpm/zihpm.sail` | `legalize_hpmevent:195`。 |
| `extensions/Stateen/stateen_regs.sail` | `legalize_mstateen0:64`、`legalize_mstateen1:75`、`legalize_mstateen2:76`、`legalize_mstateen3:77`；`legalize_hstateen0:117`、`legalize_hstateen1:127`、`legalize_hstateen2:131`、`legalize_hstateen3:135`；`legalize_sstateen0:169`、`legalize_sstateen1:179`、`legalize_sstateen2:180`、`legalize_sstateen3:181`。 |

还有以下未以 `legalize_*` 命名的相关端点，避免漏掉用户所指的合法化：

| 端点 | Sail 行为、标准与判定 |
| --- | --- |
| HPM counter 写入 | `extensions/Zihpm/zihpm.sail:212–216` 按 sys_writable_hpm_counters 允许写完整 64 位或相应半；M:1541–1548 允许只读零或至多 64 位的 WARL counter。正常初始化/实现掩码范围内一致。 |
| mtval/stval | `core/sys_regs.sail:537,726` 原样保存 xlenbits；M:2086–2089、S:773–777 要求支持所有有效虚拟地址及零，允许不支持其它地址；支持全位宽是合法选择，未遗漏必须发生的非法指令。 |
| vstart | `extensions/V/vext_regs.sail:410–425` 仅保留 VLEN 对应低位；当前 VLEN=128 即 0..127。V:557–571 明确只需能表示最大元素索引，当前 vtype 越界值仅 reserved、trap 是建议而非强制。当前掩码一致；不应强制 vstart<vl 当可写性条件。 |
| vtype/vl（不是任意 CSR 写） | `extensions/V/vext_vset_insts.sail:52–82,95–137,168–181`：不支持配置设 vill=1、其余位及 vl 清零；vsetvl 检查所有 reserved/vill 位；合法 AVL 选 ceil 或 VLMAX。V:151–153、1259–1287、1315、1345–1356 规定此机制。**一致**；这是有规范后态的配置结果，不能把非法 vtype 输入全部 assert 掉。 |
| vxrm/vxsat/vcsr | `vext_regs.sail:416–425` 截取已定义位，vxrm 的 4 种编码均有定义（V:603–636）；不是 FRM 的保留舍入情况。相关写端一致。 |
| mcause/scause | `sys_regs.sail:486,725` 原样保存；M:1732、S:588–591 将异常码定为 **WLRL**，不能按 WARL“任何写都必须读合法值”的条件判错。未支持异常码不是这次 WARL 合法化遗漏的同类证据。 |
| tselect 调试占位 | `sys_regs.sail:778–788` 是未实现 trigger 的占位读写；完整正确性取决于另一本 Debug 规范，不在本次官方 ISA 手册对照的已验证范围。没有将它签为 WARL 一致，也没有扩展为新的调试调查。 |

### 已确认差异与未证实问题的处置

- **需要模型修正的静态差异**：`legalize_medeleg` 漏清 bit16；FS 在无 F/无 S/无 Zfinx 配置下应只读零；SPELP 在无 S 配置下应只读零。只列证据与最小方向，不改源码、不运行验证。
- **选 Fatal 才有的 WARL 不一致**：PMP/xenvcfg/xtvec 不支持值写入应形成合法后态；Fatal 不应作为硬件 golden。当前六项策略没有选 Fatal，不能误写成现行配置必经错误。
- **模型选择与香山不同，但各自可能合规**：PMP 清 X、NA4 转 OFF/NAPOT、CBIE 清零/保持旧值、旧/新 CSR 的 xtvec 规则。需要做平台语义对齐或集合式判断，不先判 DUT 错。
- **待确认**：FIOM 的当前固定配置；未来 H/更短 ASIDLEN 等配置。只读检查不足以为所有组合签收。

## 与 LOAD/STORE 路径相关的 internal_error 逐处归类

本节覆盖 [reserved-values-audit.md A4](reserved-values-audit.md#a4-其他相关兜底按字段分组区分可疑前态与正常故障) 的全部分组及其边界，并补入附近实际调用。不求全模型所有 internal_error 的穷尽。以下路径默认相对 `sail-riscv/model/`。

分类含义：

- **非法指令**：标准/平台明确规定的指令错误，保留架构返回与 trap，不用 assert 替代。
- **未定义→assert**：确属没有通用期望的输入；过滤范围必须只覆盖该输入。
- **WARL 写入端合法化**：正确机器不能通过写端建立该非法可读状态；写入操作数本身不可过滤。符号注入时可表达机器状态不变量，不能把正常访存错误一起删除。
- **其它**：模型缺功能、内部不变量或应返回另一种架构故障；不能靠用户“未定义→assert”原则自动改写。

| A4 对应项/调用位置 | 触发、手册证据与当前域 | 归类与建议 |
| --- | --- | --- |
| SATP：`sys/vmem.sail:214`，写端 `core/sys_regs.sail:746–775` | 当前有效 S/U 翻译读到不能译码的 MODE；已有四份 MODE=1/2 具体样本。S:1049–1052 明确不支持 MODE 的**写入**整次忽略。 | **WARL 写入端合法化**。正常 LOAD/STORE 不应因该值成为非法指令。写端目前正确，裸前态应约束可读 MODE；若改兜底，assert 只能表示合法状态不变量，不能宣称规范要求执行 load 时非法指令。 |
| SATP Bare+非零其它字段（无该专用 internal_error） | S:1011–1016 明确 UNSPECIFIED。源码接受后以 Bare 翻译。 | **未定义→assert**，如要按用户原则排除，应识别该特定组合；它与上行 MODE=1/2 不同。直接过滤全部非零 SATP 或全部 Bare 均错误。 |
| XLEN：`core/types.sail:61`，入口 `core/sys_regs.sail:284–294` | MXL/SXL/UXL=00 被解码成 Architecture 时抛错。M:31–34、524–544 定义 MXL/合法可用宽度；合法写端不产生此有效宽度。当前基础已固定 RV64 三字段。 | **写端/初始化合法性与符号域不变量**，不是非法指令。若在取符号前态时 assert 限制它，理由是排除非法机器状态，不是声称标准把所有此类 load 定为未定义。 |
| RV128：`sys/vmem.sail:209`；`:205` 是 assert，不是 internal_error | Architecture enum 仍有 RV128，但翻译只实现 RV32/64。当前官方 M:42–44 将 MXL=3 列为 Reserved，当前基础也 pin 2。 | **其它：未支持架构/保留架构编码**。当前应排除该架构域；不把它换成 load 的非法指令。只有明确测试保留宽度的未定义行为时，才按用户原则过滤，不能据 enum 名称宣称 RV128 已支持。 |
| MPP/MPRV：`core/types.sail:78`，经 `sys/sys_control.sail:11–14` | 有效特权级由 MPRV/MPP 得出，MPP=10 等不在映射中。M:430–439 要求 xPP 仅保存可用特权级；写端 `sys_regs.sail:237` 已合法化。当前 MPP 约束限 00/01/11。 | **WARL 写入端合法化 + 符号状态不变量**。不能把 MPRV 本身关掉；有效降权访存及其页错误/访问错误均应保留。 |
| 虚拟 cur_privilege：`core/sys_regs.sail:292–293,452–453,815–816`；`extensions/cfi/zicfilp_regs.sail:31–32`；`sys/vmem_pte.sail:152–153` | 模型明确 “Hypervisor extension not supported”；H:51–59 明确定义 VS/VU 与两阶段翻译，合法 H 机器的行为不是未定义。当前配置排除虚拟态并关闭 H。 | **其它：模型能力缺口**。当前无 H 目标可用配置能力域排除；如果以后目标包括 H，需实现模型，不能用 assert 隐藏模型不支持而声称完成硬件覆盖。 |
| Trap 虚拟态/非法目标：`exceptions/sys_exceptions.sail:25–27,45–47,55–57`；`sys/sys_control.sail:169–171,220–222,235–237`；CFI `zicfilp_regs.sail:75–77` | U 作为 trap 保存目标或 M→S 委托不符合当前 trap 协议；M:1278–1285 明确陷阱不能从高特权降到低特权。虚拟分支仍是 H 未实现。 | **其它：内部路由不变量/H 缺口**。应检查 caller/委托域；不能统一变成非法指令。真实访存的 page/access fault 不因保存后态某分支缺实现而成为未定义。 |
| tvec 保留模式：`exceptions/sys_exceptions.sail:31`，经 `core/sys_regs.sail:489–496` | 访存错误在完整 step/trap_handler 下读取 mtvec/stvec，MODE=2/3 得 None。写端 `:466–475` 在合法旧态下只产生 MODE=0/1；标准见 M:1162–1198、S:339–363。 | **WARL 写端合法化/符号前态不变量**。可以过滤非法 trap-vector 前态，不能过滤引发陷阱的合法页错误。isarch 直接 execute 通常只返回 Memory_Exception，未进入整个 step；须先核实实际入口，不能说每次访存异常必触发此处。 |
| PMP A=NA4 且 G≥1：`pmp/pmp_control.sail:75–80` | **已有 assert，不是 internal_error**。M:3524 明确 NA4 不可选；写端 `pmp_regs.sail:118–130` 转 OFF。当前 grain=10，符号数组仍可注入 A=2。 | **WARL 写入端合法化**；读端 assert 可表达合法状态不变量。不要 assert 过滤“写 NA4”这条合法 CSR 操作。现有 assert 的具体死臂性能问题不在本报告重测。 |
| 有效 TLB PTE 的 W⇒R：`sys/vmem_pte.sail:123–143` | **已有 assert**；helper 声明 PTE 已验证。普通页表 PTE W=1/R=0 必须在 pagewalk 第 3 步报 page fault（S:1724–1728）；`vmem_pte.sail:82–103` 先检查它。 | **其它：内部有效 PTE 不变量**。保持正常页表错误路径；不能把 assert 移到页表读入前，以免丢掉检查硬件漏报页错误的 testcase。任意注入 TLB 时需额外约束其有效性。 |
| 在 Machine 做分页权限检查：`sys/vmem_pte.sail:151` | `check_PTE_permission` 本应处理分页后的 S/U；S:1721–1722 要求 SATP active 的有效特权为 S/U；正常 M 的 translationMode 返回 Bare（`vmem.sail:199`）。 | **其它：内部调用不变量**。如果合法前态也触发，查调用/翻译流程，不应把普通 load 变成非法指令或归为规范未定义。 |
| TLB PTE 回写失败：`sys/vmem.sail:269–274` | 先修改 TLB 再 `write_pte`；该 helper 经 `mem_write_value_priv(..., Supervisor,...)`（`:43–48`）仍可能返回 PMP/PMA 写错误。S:1739–1749 明确 A/D 更新的 PTE 写若违反 PMP/PMA，应报原访问类型的 **access-fault**。 | **其它：须保留架构 access-fault 的候选问题**，不能一概 assert。若仅非法注入 TLB 可达，应约束其不变量；若 PMP/PMA 后续变化或合法 TLB 状态可达，则模型需返回正确故障/正确重试。当前 dirty_update=false、TLB 正常为空，本轮未证明合法动态触发，不能把候选写成已复现 bug。 |
| aq/rl/res 不可能组合：`sys/mem.sail:52–59,65–72` | 普通 LOAD/STORE 从 `extensions/I/base_insts.sail:292–306,334–347` 固定传 false/false/false，不会因符号 CSR 自动改变这些实参。该元组不是一条 RISC-V 指令字。 | **其它：helper 协议不变量**。不能看到 “unreachable” 字样就宣称标准未定义。若改 assert 只表达内部前提，须证明 caller 不会传合法的新扩展语义；本轮不实施。 |
| 非法 fault 类型：`sys/mem.sail:162` | alignment/access priority helper 只接收 6 个地址对齐/访问故障构造子。M:1934–1946 允许非对齐与页/访问故障相对优先级是实现选择。 | **其它：内部枚举/调用不变量**。实际 fault 应保留，不能把未知构造子一律降级为非法指令。 |
| 分拆宽度、SC 一致性：`sys/vmem_utils.sail:89,245` | **已有 assert**；前者检查分拆算术，后者检查 res 与 SC access 类型一致。普通 LOAD/STORE 的宽度来自编码，res=false。 | **其它：内部不变量**，不是 CSR 保留值语义；没有证据表明需要更换其架构结果。 |
| LOAD/STORE 宽度：`base_insts.sail:289,331`；PMP CSR 奇偶索引 `pmp_regs.sail:58,145` | **已有 assert**，分别是译码/CSR helper 的前置条件；守卫见 `base_insts.sail:323–325`、`pmp_regs.sail:255`。 | **其它：编码域约束**。原始非法指令字若按平台应报非法指令，要经译码入口验证；不能拿人工无合法编码的 constructor payload 当硬件指令。 |
| HTIF 禁用却访问：`sys/platform.sail:256,276`；物理接口未使用类型 `core/phys_mem_interface.sail:90–91,131–132` | HTIF 属模型/平台设备协议，内存 kind 分派是内部接口，不是 ISA 手册规定的保留指令。 | **其它：平台路由或内部接口错误**。标准无相应唯一值，不能因此把正常 MMIO 故障都 assert 丢掉；需先证明实际分派错误来源。未验证本配置可达性。 |
| CBO 读到 CBIE=2：`extensions/Zicbom/zicbom_insts.sail:45`（附近 `:59–60,120` 为 H 缺口） | 与普通 LOAD/STORE 邻近的缓存访问类别；写端合法化见 R3。M:2247–2253、S:905–911 明确 CBIE=0 下 CBO.INVAL 可有**非法指令**期望。 | 保留值状态本身属 **WARL 写端合法化/前态约束**；合法 CBIE=0 下的非法指令**必须保留**，不能用过滤 helper 的办法删除。H 未实现另列“其它”。 |
| 不存在/权限不足 CSR 的末尾兜底：`postlude/csr_end.sail:17,23`，实际前置检查 `extensions/Zicsr/zicsr_insts.sail:43–47` | 非普通访存，但关联 WARL 写审计。CSR:46–51 明确权限不足/写只读 CSR 地址的非法指令；`:53` 将不存在 CSR 地址称 reserved。 | **已明确非法指令的访问保留为 Illegal**；fallback helper 是检查遗漏时内部错误。不能混淆“读写 CSR 地址只读”和“可写 CSR 中某 WARL 字段值不支持”。不存在 CSR 的当前模型 Illegal 是实现选择，按该版手册不能无注解称通用强制。 |

特别说明：A4 内没有一条可由“函数名是 internal_error”就直接归成“手册强制非法指令”。目前明确的标准非法指令例子出现在相应指令/访问控制检查，不在这些机器状态兜底中；明确的 UNSPECIFIED 例子则是 SATP Bare+非零剩余字段。分类后应分别保留架构异常、过滤未定义输入、修写端或补模型能力。

## 可实施方向与本轮未验证项

### 后续最小方向（仅建议）

1. **当前配置不为这六处改成 Fatal**。保留 FRM 的香山 Illegal、三项 WARL 合法化；Zdinx 维持当前不适用，AMOCAS 保留平台译码拒绝选择。
2. 对标准强制异常与平台明确选择的 Illegal，后续 Rust testcase 需显式支持 FP/CSR/原始编码、状态恢复及 cause=2；不能用异常消息推测 cause，也不能把已有访存 result 分支当作已支持。
3. 按用户原则排除 ISA 未定义行为时，将 assert 放在具体未定义组合或合法机器状态不变量处。对已有 WARL 写操作数，要执行合法化；对非法 PTE，要保留页错误；对 PTE 回写故障，要先判明是否应是 access-fault。
4. 若后续修 Sail，优先处理已有明确静态反例：medeleg bit16，以及相关通用配置下 FS/SPELP。FIOM、H/Stateen 全配置行为、TLB 回写合法可达性另作窄范围验证，不将这些未证实问题混成这次 reserved_behavior 已解决的结论。

### 为什么没有追加小实验

简报将小实验列为可选。当前冻结 IR 六项均非 Fatal，且最近任务声明确实使用这份 IR；为了在现配置下采到这六处 Fatal，必须改变策略/覆盖配置或换 IR，违反本轮“不改源码/配置/模型”的限制。普通 LOAD/STORE 又不调用六处 helper。已有非 truncated 模型异常样本与 collector 源码足以确认字段语义，因此选择不投无信息增益的 scheduler 任务。

本轮 scheduler 提交数=0，isarch/emu 启动数=0，无本轮计算进程需要取消；没有执行构建或后台任务。没有以“查询未运行”写 PASS。

未验证项：

- 没有 R1–R6 在 Fatal 配置下的具体 SMT 前态/后态见证；静态可构造方案没有冒充求解实测。
- 没有执行 FRM Illegal 的新 FP 样本导出、原始 AMOCAS/Zdinx 非法编码测试或 testcase 构建。
- 没有将香山源码结论绑定到预构建 emu 的具体构建配置，也未验证 NEMU 对这六类情形的实际运行结果。
- 没有证明全部历史缓存里均无 reserved_behavior；只读样本扫描范围及共享文件变化已明确记录。
- WARL 部分为全现有写端清单的静态对照，H、短 ASIDLEN、所有锁/粒度组合与 FIOM 解释没有动态验收；Debug tselect 的专门规范审查不在本轮范围。
- A4 清单各处除既有四份 SATP 样本外，没有新增路径可达性证明；TLB 回写 access-fault 仅为需核实的合法场景候选。

### 复核命令与操作边界

执行过的关键只读命令/方法：

```sh
git status --short
git -C isla rev-parse HEAD
git -C isla status --short
git -C sail-riscv rev-parse HEAD
git -C sail-riscv status --short
git -C isla worktree list
git -C difftest-xiangshan/xiangshan rev-parse HEAD
git -C difftest-xiangshan/xiangshan status --short
rg -n 'reserved_behavior\(' sail-riscv/model -g '*.sail'
rg -n 'WARL|legalize_' sail-riscv/model -g '*.sail'
rg -n '^function clause write_CSR' sail-riscv/model -g '*.sail'
rg -n 'internal_error\(' sail-riscv/model -g '*.sail'
rg -n 'SailException|AssertionFailure|Poison' isla/src/isarch/exec.rs
```

官方手册使用 Python `urllib.request` 读取 GitHub API 的固定 commit/tree 及 `raw.githubusercontent.com` 原文，在内存中 `splitlines()` 编行号；样本使用 `pathlib` 遍历和 `json.loads` 只读解析，未运行模型、未改写数据、未重算文件哈希。源文件用 `nl -ba`/`sed` 核对行号。最终只创建本报告，不执行一般协作流程中的状态同步或提交，因为本次用户明确限定“仅新建报告文件”。
