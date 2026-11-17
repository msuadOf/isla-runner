# SATP 保留值与 PMP NA4 只读核查

**A：4 份 SATP.MODE=1/2 样本来自同一份 PMP=2、STORE 基线 partial DAG；全符号前态绕过 CSR 写入合法化，Sail 抛出的内部错误被 isarch 保存为 `SailException`，并非架构规定的访存异常。**

**B：G=10 时 NA4 不可选符合手册，但两边的写入处理确有差异：Sail 把 A=2 改为 OFF，香山把它改为 NAPOT；这是合法 WARL 选择不同，不是 Sail 缺失标准规定的 NA4 行为。**

日期：2026-11-17。按[任务简报](brief-reserved-values-audit.md)执行，只读取源码、既有产物和官方手册，仅新建本报告。未修改源码、模型、配置、状态表或 findings，未编译、运行 isarch/emu、提交 scheduler 任务或 Git 提交。现有未提交内容保留；本任务明确限制只建报告，因此不执行一般工作流程中的状态同步或合并。

## 证据范围与版本

| 对象 | 本次依据 |
| --- | --- |
| 四份样本的实际程序 | `raw/witness-eval-20261117/inputs/isarch-witness-fast`；本路径相对本报告所在目录。既有 `result.md:1364` 记录其来源为 Isla `26f76c97`。直接核对该提交的 collector、执行器和区域代码，未把当前主树行号冒充冻结版本行号。 |
| 当前 Isla 源码 | `isla@96c41a826c02937cd11973d734af0fcba053b86b`，本次 `git status --short` 无输出。下文未注明提交的 Isla 行号均指该树。`26f76c97` 与当前树的 `src/isarch/exec.rs`、`src/isarch_main.rs`、`src/isarch/samples.rs` 无差异。 |
| 当前 Sail 模型 | `sail-riscv@bddb0d29a3f8f0f01a97903c00b0bf53627ae966`，本次 `git status --short` 无输出。 |
| 受测 IR | `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，由任务声明与缓存 manifest 确认；直接检查了实际 IR 中的 `translationMode` 和 `internal_error`，未重新生成 IR。 |
| 香山源码 | `difftest-xiangshan/xiangshan@3f20ac89e9310aa36a4cbc29160bdf6f1a878671`；工作树状态仅显示内部 `difftest` 子模块有既有修改，未触碰。当前树包含新、旧两套 CSR 实现，须分别描述。 |
| 手册 | 官方 `riscv/riscv-isa-manual@5f1104a0613af80219232b1e4bc108f9ec2bd6b2`，提交时间 2026-11-14。通过 GitHub API 固定提交后读取原文，未向工作区下载文件。 |

哈希只沿用已有 provenance，不作为样本语义有效性的门槛，也没有重新计算文件哈希。本报告结论属于产物核对与静态调查，不新增动态 PASS。

## A1. 四份样本在哪里

下列相对路径均从本报告所在目录起算：

- 产出任务：`raw/pmp-small-count-20261117/pmpcount-20261117-n2-store-baseline-30s-r1-task.json`；scheduler ID 为 `pmpcount_20261117_n2_store_baseline_30s_r1`。
- 原始缓存：`raw/pmp-small-count-20261117/pmpcount-20261117-n2-store-baseline-30s-r1/cache/STORE/`，其中 `manifest.json`、`paths.json`、`paths.bin` 是本次核对对象。
- 读回任务：`raw/pmp-small-count-20261117/pmpcount-20261117-n2-export-store-30s-r1-task.json`。
- 具体样本：`raw/pmp-small-count-20261117/pmpcount-20261117-n2-export-store-30s-r1/samples.jsonl`。
- 原调查提取结果：`raw/pmp-small-count-20261117/model-exceptions.json`；本次重新解析原始 `paths.json` 和 `samples.jsonl`，与之相符。

任务声明为 `--clause=STORE --path-merging --tastic default -T 32 --timeout 30s --path-cache-write cache/STORE --path-cache-format both --path-cache-only`，配置为 `inputs/pmp2.toml`。该配置包含 `base-frozen.toml`，只覆盖 `sys_pmp_count=2`；基础副本仍设 grain=10、usable_count=32。程序输入指向上述 **isarch-witness-fast 基线**，`ISLA_REGION_WITNESS_EVAL=1`、`ISLA_REGION_DEFER_EXIT_CHECK=0`，不是 deadarm 候选。节点为 4090，见同任务 `-scheduler.json` 与既有 `pair-audit.json`。

manifest 为 `clause=zSTORE`、`completeness=partial`、31 个正常终态、4 个模型异常终态，共 35 个路径条目；另有 41 个 execution timeout。因此不能称完整 STORE DAG。缓存 batch ID 为 `2790848-1794912812800662940`。manifest 已记二进制来源 SHA256 `c0b20d6e1ced12abfe0b1ef2b5b68017950beaaea3df69eb6949d73e0ecf7b40`，此处仅转录来源。

| sample_id / paths.entries 下标 | JSONL 行号 | path_signature | SATP 前态 | cur_privilege / MPRV / MPP | 已有合并记录数 |
| --- | --- | --- | --- | --- | --- |
| 3 | 4 | 1693221581765226302 | `0x1000000000000000`，MODE=1 | Machine / 1 / 1 | 10 |
| 14 | 15 | 5483744575818107372 | `0x1000000000000000`，MODE=1 | User / 1 / 1 | 10 |
| 18 | 19 | 6429488743548902303 | `0x1000000000000000`，MODE=1 | Supervisor / 0 / 1 | 9 |
| 28 | 29 | 15173382323401559212 | `0x2000000000000000`，MODE=2 | Supervisor / 0 / 1 | 11 |

四份样本的 SXL/UXL 均为 2，即 RV64。Machine 那份仍会访问 SATP：当前模型 `sys/sys_control.sail:11–14` 在非取指且 MPRV=1 时使用 MPP，样本 MPP=1，所以有效特权级为 Supervisor；不是 Machine 地址翻译绕过失效的证据。

四份终态完全相同：

```text
terminal = SailException { throw_location: "prelude/errors.sail:21.41-21.106" }
result   = Error_internal_error("sys/vmem.sail:214: invalid translation mode in satp")
```

原始 paths 中 SATP 仍是符号变量 123；表内十六进制数是读回枚举所得的具体见证，不代表这些路径只允许 MODE=1/2。其他不支持的 MODE 是否在同一路径条件下可行，本次未求解。

对本批所有现存 `*/cache/*/manifest.json` 重新遍历，只有上述一份可读 manifest。count=4 STORE 的碎片不能据此计为第二份带这四个错误的 DAG；也没有证据把这四份归到 LOAD、count=0/4 或候选二进制。参见既有[result 的 PMP 条目数诊断](result.md#pmp-条目数-024-诊断2026-11-17)及[原始表格](raw/pmp-small-count-20261117/tables.md)。

## A2. internal_error 为什么没有按 assert 丢弃

### 从全符号前态到异常终态

1. `base-frozen.toml:67–68` 直接声明 `satp="symbolic"`。`isla/src/isarch/exec.rs:1797–1817` 在前态设置后注入符号 CSR；`target.rs:125` 的 `apply_symbolic_csrs_to_registers` 创建/复用符号值，按配置添加字段约束并赋给执行帧，而不是执行一条 CSR 写指令。因此不经过 `write_CSR` 或 `legalize_satp`。
2. `sail-riscv/model/sys/vmem.sail:384–386` 用有效特权级调用 `translationMode`；`:198–215` 在非 Machine 下读取 SATP.MODE，无法解码时调用 `internal_error`。
3. `model/prelude/errors.sail:11–21` 定义了 Sail 的 `exception` union；`internal_error` 实际是 `throw Error_internal_error(...)`，没有返回 Rust `ExecError::AssertionFailure`。
4. **实际受测 IR** `rv64d.ir:8604–8620` 将该 helper 编译为构造异常值、写 `current_exception`、置 `have_exception=true`、写 `throw_location`、最后 `arbitrary`；`:57856` 起是 `translationMode`，`:57920` 为本次报错调用。`arbitrary` 在普通执行中给返回槽 `Val::Poison`，经调用者返回后成为 `Run::Finished`，而异常状态仍在帧中。冻结 `26f76c97:isla-lib/src/executor.rs:3133–3152` 与当前 `executor.rs:3093–3117` 可对照。
5. `LocalFrame::get_exception`（当前 `executor/frame.rs:444–458`）从上述通用异常槽读取异常；`exec.rs:1926–1941` 在样本通道启用且 `Run::Finished` 时，**明确用异常值替换返回槽**。路径可满足后，`:2025–2044` 计入 `model_exception_paths` 并保存 `ResidentPath`；`samples.rs:303–314` 标成 `Terminal::SailException`。
6. `path_cache.rs:767–790` 将这些路径和正常路径一起写入缓存，另记异常数；没有按构造子过滤。读缓存再枚举自然仍导出四份。`exec.rs:2182–2185` 只阻止它们进入旧式正常指令 JSON，不阻止类型化样本/缓存通道保存。

`SampleSession::enabled`（`samples.rs:147–152`）包含 path cache、fuzz、writer、checker 和 resident。这里即使 `--path-cache-only` 不导出 JSONL，仍启用了保存异常的通道。无这些通道时，异常返回槽可能作为未知 Poison 报未完成（`exec.rs:1996–2002`），不能把这种结果误称为已经按 assert 过滤。

### 普通执行与区域合并的区别

| 情况 | 普通执行（区域合并关闭，或合并拒绝后回到普通分叉） | 区域合并内部 |
| --- | --- | --- |
| Sail `internal_error` / 未捕获 `throw` | 写通用异常槽，经 `arbitrary` 返回；上述 collector 保存为 `SailException`。 | 对静态判为不返回的调用，preflight 在执行副作用前拒绝该区域；异常检查分支也不作为普通可合并区域。拒绝后普通执行仍能到达该异常终态，**不意味着丢弃整条路径**。 |
| Sail `assert` 失败 | solve-state/fuzz 将 assert 改为成功/失败两臂；失败臂产生 `ExecError::AssertionFailure`，collector 计入 `assertion_filtered_paths`，不保存样本、不提交普通 trace。乐观 assert 原语若直接使用，则仅保留可满足的成功条件，失败时同样返回该错误。 | 已识别的断言失败臂可用 `commit_dead_transaction` 记录该守卫不可取，并保留其他成功臂；无法安全归类的失败须拒绝合并并回放，不能直接删臂。 |
| 其他 `ExecError`，如类型错误、Timeout、SMT 错误 | 不走 `Run::Finished` 样本保存分支；普通错误仍诊断/计数，MatchFailure 单列，不能与断言过滤混同。 | 通常回滚区域事务，按拒绝原因回退普通执行；这只是拒绝本次合并，不是成功终态，也不是通用“忽略错误”。 |

行号证据：

- `isarch_main.rs:597–601,631`：solve-state/fuzz 在初始化前将 assert 转跳转，同时选择 `AssertionMode::Optimistic`。`isla-lib/src/ir.rs:1519–1551`：转换的失败臂是 `ExitCause::AssertionFailure`。因此不能只凭“乐观模式”推断此任务没有 assert 失败分支。
- `primop.rs:289–317`：乐观 assert 的可满足性查询、成功条件断言和失败返回；`exec.rs:1966–1991,2772–2795`：过滤、计数与普通错误分流。`error.rs:190–195` 还要求推演控制信号不能泄漏到普通 collector。
- 冻结 `26f76c97:executor/region_merge.rs:252–265`：不返回调用导致 `RegionEscaped`；`:780–808,1938–1967`：断言死臂与其他错误处理。当前对应 `:240–253,667–695,1502–1531`。
- 当前 `ir/regions.rs:215–224,683–690`：分析异常控制边和拒绝异常检查分支；`region_merge.rs:443–492,507–556`：事务回滚和外层 `Rejected`；`executor.rs:2173–2193`：拒绝后继续普通分叉。

四份缓存带 9–11 条前序合并记录，只说明此前用过合并；不能据此断言 `internal_error` 本身被合进正常返回的 ITE。源码给出的通路是异常边回到普通执行后保存；本次没有新启逐指令跟踪来重建每份历史路径的全部动态回退序列。

## A3. 手册判据：不支持 MODE 的写入有确定行为

官方固定版本原文：

- [supervisor.adoc:1049–1052](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/supervisor.adoc#L1049)：`if satp is written with an unsupported MODE, the entire write has no effect; no fields in satp are modified.`
- [同文件:1075–1085](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/supervisor.adoc#L1075)：SXLEN=64 时 1–7 为标准保留，8/9/10 分别为 Sv39/Sv48/Sv57；不能把 RV32 的 MODE=1（Sv32）套到这四份 RV64 样本。
- [csrs.adoc:658–672](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/csrs.adoc#L658)：WARL 允许尝试任意写值，读回必须合法；写不支持的值不会因此产生异常。SATP 还有更具体的“整次写入无效”要求，不能随意映射为另一个 MODE。

**Sail 写入端符合这条规定。** 简报提到的 `vmem.sail:183` 是调用点；实际 `legalize_satp` 定义在 `model/core/sys_regs.sail:746–775`。RV64 分支在 `satpMode_of_bits` 返回 None 或模式扩展未启用时返回 **整个 `prev_value`**。解码表在 `core/types.sail:372–379`，RV64 的 1/2 均返回 None。它不会因这两个写值发非法指令，也不会只保留旧 MODE、改写 ASID/PPN。

**香山两套实现也都拒绝这两个 MODE，但支持集合不同。**

| 香山实现 | 支持集合与写入处理 |
| --- | --- |
| 旧 `backend/fu/CSR.scala:978–986` | `check_apt_mode` 只接受 0/8；不支持时把写数据换成整个旧 SATP。 |
| 当前接线使用的新 CSR | `NewCSR/CSRDefines.scala:165–173` 的合法集合为 **0/8/9**；`SupervisorLevel.scala:146–156` 只有 `wen && wdata.MODE.isLegal` 才更新 MODE/ASID/PPN，否则整寄存器保持。`wrapper/CSR.scala:65` 实例化 `NewCSR`。 |
| 现有生成 RTL | `build/rtl/SatpModule.sv:65–71` 明确只在 0/8/9 时写入，支持上行静态判断。不能继续笼统写“当前香山只支持 Sv39”。 |

按用户原则应分开处理两个对象：

1. **一条有权限的 CSR 指令试写 MODE=1/2**：属于手册明确定义的正常 WARL 行为，须保留，结果为整次写入无效。既不改判非法指令，也不能用 assert 删除这条合法写入路径。访问权限、TVM 等另外引发的非法指令不受此结论影响。
2. **直接注入“RV64 SATP 已存有 MODE=1/2”的前态**：绕过了正常写入端，不能由上述 WARL 写入建立；它不属于该平台的合法寄存器状态域。应在前态域检查/模型不变量层拒绝，或按显式策略过滤其未捕获模型异常。不能把该前态执行出的内部错误当作架构异常，也不能由“reserved”一词推出手册要求本次 LOAD/STORE 报非法指令。

这不是手册将“不支持 MODE 的写入”定义为未定义。另有 `MODE=Bare` 且其他字段非零的写入在 `supervisor.adoc:1011–1016` 标为 UNSPECIFIED，须另行按用户原则审定，不能与本次 MODE=1/2 的规定混用。

## A4. 其他相关兜底：按字段分组，区分可疑前态与正常故障

对全模型执行 `rg -n 'internal_error|assert\s*\(|unreachable' sail-riscv/model --glob '*.sail'`，得到 411 行文本命中，包含注释、单测和其他指令；再按 LOAD/STORE 调用链筛选。以下是静态候选清单，不声称逐项已用求解器证明可达。

| 字段/状态组 | 兜底与源码位置（均在 `sail-riscv/model/`） | LOAD/STORE 关联及本配置边界 |
| --- | --- | --- |
| SATP.MODE | `sys/vmem.sail:205,209,214`；写端 `core/sys_regs.sail:746` | 本次已由四份样本证实 MODE=1/2。RV128 分支为其他架构状态不变量，不是 RV64 正常翻译行为。 |
| `misa.MXL`、`mstatus.SXL/UXL` | `core/sys_regs.sail:284–294` 读字段决定有效架构；`core/types.sail:57–61` 对架构编码 00 抛 internal_error；`vmem.sail:209` 不支持 RV128。`legalize_mstatus:219–221` 保持 SXL/UXL，初始化 `:258–266` 设合法值。 | 任意原始位模式会绕过这些初始化/写入不变量。**当前基础副本 `:91–99` 已固定 MXL、SXL、UXL 为 RV64**，不能据候选清单宣称本批仍可触发。 |
| `mstatus.MPP` / MPRV | `sys/sys_control.sail:11–14` 经 `privLevel_bits` 取有效特权级；`core/types.sail:72–78` 对非法名义特权编码抛错；正常写入 `legalize_mstatus:237` 会合法化 MPP。 | LOAD/STORE 直接相关；本批 `base-frozen.toml:111–112` 已限定 MPP=U/S/M，排除编码 10。MPRV 仍可符号化，不应因此删除正常降权访存行为。 |
| `cur_privilege` 的虚拟态 | `core/sys_regs.sail:292–293,815–816`；`extensions/cfi/zicfilp_regs.sail:9–32` 的 `get_xLPE`；`sys/vmem_pte.sail:152–153`；`sys/sys_control.sail:221–222` | 类型允许 VirtualUser/VirtualSupervisor，但当前模型相关实现报 H 不支持；可经访存准备、权限检查或异常保存进入。**本批 `base-frozen.toml:101–103` 已限 U/S/M，H 也关闭**。这类错误可能表示模型缺功能，不能统一宣称为手册未定义。 |
| `mtvec/stvec.MODE` | `exceptions/sys_exceptions.sail:19–31` 经 `tvec_addr` 得 None 后 internal_error；`core/sys_regs.sail:466–475,489–496` 的写入合法化/地址解释。 | LOAD/STORE 的页错误、访问错误等进入 trap_handler 后读取，见 `sys/sys_control.sail:190–233`。直接注入保留 MODE 可绕过写端；需检查实际前态约束，不能过滤原本有效的页错误本身。 |
| `pmpcfg_n[i].A` | `pmp/pmp_control.sail:75–80` 在 NA4 且 G≥1 时 assert；`pmp_regs.sail:118–130` 的写端会映射为 OFF。 | 与本问题 B 同源：原始符号数组绕过 CSR 写端，所以仍能看到 A=2，随后被断言过滤。写端“不可写”不等于符号数组“已自动约束”。 |
| TLB 条目的 PTE/PTE 物理地址 | `sys/vmem_pte.sail:123–153` 对有效 PTE 假设作 assert，并拒绝 Machine/虚拟特权的权限检查；`sys/vmem.sail:269–274` 对 TLB PTE 回写失败报 internal_error。 | 人为任意填入 TLB 时须保证条目语义不变量；也可能暴露缓存后的平台状态问题。当前 `vmem_tlb.sail:73,83` 初始化/重置为空，不能把它当作本批已触发错误。此处回写失败是否存在合法动态场景，仍待专门验证。 |

三个需避免误分类的边界：

- **普通内存 PTE 的非法编码应产生页错误**。`vmem_pte.sail:82–103` 识别 V=0、W=1/R=0、保留位、非法 PBMT/NAPOT 等；`vmem.sail:116–119` 返回 `PTW_Invalid_PTE`。权限检查内的 `assert(pte_W ==> pte_R)` 是“已检查有效 PTE”的内部前提，不能移到页表读取入口来过滤所有 W=1/R=0 PTE。
- `sys/mem.sail:52–72` 的不可能 acquire/release 组合、`:162` 的非法异常类型、`vmem_utils.sail:89,245` 的分拆宽度/SC 一致性断言主要受调用参数约束，不是单改一个 CSR 就必能触发。普通 LOAD/STORE 在 `extensions/I/base_insts.sail:292–306,334–347` 传固定访问种类和标志，未证实会走到这些内部错误。
- `base_insts.sail:289,331` 的宽度断言来自译码域；PMP 配置 CSR 奇偶索引断言 `pmp_regs.sail:58,145` 属于 CSR 访问辅助逻辑。它们不是本次普通 LOAD/STORE 的新前态漏洞。未将向量、AES、单测中的大量 grep 命中混入清单。

## A5. 最小通用修正方案（仅描述）

建议新增**通用、可配置的未捕获模型异常终态策略**，例如 `model_exception_policy = "record" | "filter" | "error"`；名称仅为方案示意，当前不存在该选项。默认沿用 `record`，显式选 `filter` 时把未捕获的 Sail 异常从待测域剔除；需要审计模型缺陷时可选 `error`。

实施边界如下：

1. 在 `exec.rs:1926` 附近、任何求见证/保存 `ResidentPath`/计正常完成之前，复用 `frame.get_exception()` 的**通用异常槽**作终态分类。`filter` 只增加专门的过滤计数和原因记录，然后结束此路径；不按函数、源码文件、行号、异常文本、ISA 或模型名匹配。与 assert 的效果相同是“不进入待测 DAG/样本”，但统计项保留区别，便于发现输入域或模型缺陷。
2. 普通分叉和合并后的路径共享这一个收集边界；先不改区域算法。内部异常仍按既有拒绝/普通回放处理，不能把“合并失败”偷换为“路径无效”。此方案是终态筛选，**不保证减少到达错误前的 SMT 开销**，也不会约束从未读取 SATP 的其他路径。
3. 缓存读回、resident、fuzz、样本检查也须使用同一策略。仅在新探索 collector 加 return，旧缓存仍会重新导出/入 corpus。策略应随输出记录，旧缓存无需因程序或哈希变化整体作废；按终态和实际语义重新筛选/认证即可。被过滤的检查输入应报告“域外”，不能伪记为 judge 一致。
4. 正常指令退休、模型通过正常返回和架构寄存器表达的页错误/访问错误/非法指令等，继续保留。Rust `ExecError::Type`、SMT/执行超时、未知 Poison、panic 均不能顺带归为“域外”；否则真实失败会被隐藏。

优点是改动集中、跨 clause 通用，不要求 isarch 理解 SATP 或 NA4。代价是“所有未捕获 Sail 异常都是域外”属于**显式测试策略，不是手册自动证明**：可能隐藏 `not_implemented`、模型 bug，或其他模型用 Sail throw 表达的正常架构异常。因此不能默认全局启用后宣称所有 clause 无错误；每个模型须先确认异常接口约定，并保留计数/诊断。

若要只过滤“内部错误”而保留其他 Sail 异常，可让配置通过通用构造子 ID/名称声明分类集合，执行器只做类型化匹配，不内置任何模型的构造子名称；未配置的异常默认继续记录/报错。相较整类 `SailException`，这能缩小影响，但仍不能证明某次内部错误一定源于非法前态。

从语义上更准确的长期处理是模型在适当入口用 assert 表达**合法存储状态不变量**，同时完整保留标准规定的 CSR WARL 写入行为；本次不修改模型，也不以 isarch 过滤代替修复合法输入触发的模型缺陷。这个方案会影响所有触发该终态类别的 clause；正常架构异常是否不受影响，需以合成模型的返回/throw/断言/ExecError 对照及实际 clause 输入认证确认，本次未实施。

## B1. 手册不要求 G≥1 时仍支持 NA4

- [machine.adoc:3347–3349](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/machine.adoc#L3347)：所有 PMP CSR 字段为 WARL，可为只读零。
- [同文件:3440–3456](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/machine.adoc#L3440)：A=0/1/2/3 对应 OFF/TOR/NA4/NAPOT。
- [同文件:3521–3533](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/machine.adoc#L3521)：粒度为 `2^(G+2)` 字节；原文 **“When G ≥ 1, the NA4 mode is not selectable.”** G≥2 且为 NAPOT 时地址低 G−1 位读为全一，OFF/TOR 时低 G 位读为全零；切换模式不改变底层地址存储位。

结合 A3 的 WARL 通则，写 A=2 时必须读回某个支持的合法值，**手册没有强制必须保持旧值、忽略整个写入或改成 OFF**。保持旧合法值、OFF 或 NAPOT 的具体选择须看实现。也不能因为试写 A=2 就报非法指令或 assert；不合法的是 G≥1 却将 **NA4 保留为可选存储模式并按 4 字节执行**。

Sail `pmp_regs.sail:121–130` 明确注释这是本实现的选择：grain 非零时 NA4 不支持，选不支持模式则改 OFF。因此“G=10 写不进 NA4”本身不是建模错误。

## B2. 香山实际将 NA4 请求改为 NAPOT

`PMParameters.scala:35` 为 `PlatformGrain=log2Ceil(4*1024)=12`；`PMP.scala:33,108` 的 `PMPOffBits=2`，所以 G=10、最小粒度 4KiB。Sail 基础副本 `base-frozen.toml:53` 同样设 `sys_pmp_grain=10`。

### 写入与读回

旧/分布式 PMP 处理位于 `backend/fu/PMP.scala:89–104,139–152`。旧条目未锁定且 `CoarserGrain=true` 时：

```text
A_out = Cat(A_in[1], OR(A_in))
00 -> 00
01 -> 01
10 -> 11
11 -> 11
```

因此 NA4 请求 `10` 变成 **NAPOT `11`**。`:53–54` 的 `na4=false`、`napot=a[1]` 也明确不支持 NA4；不能因代码里有 `na4` 方法或 NA4 枚举就推断硬件支持 4 字节范围。

当前 NewCSR 路径给出同样结果，且接线可核对：

- `NewCSR/PMPEntryModule.scala:38–59` 在 L=0 时对 A 作同一个变换，同时更新匹配 mask。
- `NewCSR/NewCSR.scala:470–475,612–614` 将写请求送入该模块，再将 `pmpCfgWData` 送给各配置字节寄存器。
- `NewCSR/CSRPMP.scala:32–40` 另有显式 `A=2 ? 3 : A`，注释为 `no support Na4`；`:69–75` 将这些寄存器读值拼成 pmpcfg CSR。锁定条目保持旧值的逻辑在上游 `PMPEntryModule.scala:44–45`，不能遗漏 L 条件。
- **现有生成 RTL** `build/rtl/Pmp0cfgModule.sv:76,112` 同样显示 `w_wdata[4:3]==2 ? 3 : w_wdata[4:3]`，读回输出包含转换后的 `reg_A`。

| 条件：旧条目 L=0，其他模式支持开启，G=10 | Sail | 香山 |
| --- | --- | --- |
| 写 A=2 后的 A | 0（OFF） | 3（NAPOT） |
| pmpcfg 读回 | OFF | NAPOT |
| pmpaddr 读回低位 | 低 10 位为 0 | 低 9 位为 1，第 9 位保留底层值 |
| 范围匹配 | 本条目不匹配 | 按 NAPOT mask 匹配，最小 4KiB，不是 NA4 的 4 字节 |
| 旧条目 L=1 | 保持旧配置 | 保持旧配置 |

地址读回证据：Sail `pmp_regs.sail:70–89`；香山旧 `PMP.scala:107–116`、新 `PMPEntryModule.scala:117–126`。新生成 RTL `PMPEntryHandleModule.sv:1082–1087` 直接展示 NAPOT 拼 `9'h1FF`，OFF/TOR 拼 `10'h0`，支持 **G=10** 的静态判断。香山上述读地址注释（旧 `PMP.scala:156`、新 `PMPEntryModule.scala:110`）把 NAPOT 写成 “read as zeros”，与实际 `set_low_bits/setLowBits` 及 RTL 不符；判断应以实际全一逻辑为准。

匹配证据：`PMP.scala:84–86` 强制粒度 mask，`:200–202` 用 A[1] 选择 NAPOT，`:237–240` 作掩码匹配，`:434–443` 再结合条目优先级、权限、M-mode/L 和访问对齐。OFF 在 Sail `pmp_control.sail:65–80` 返回 NoMatch；NA4 在 grain=10 时触发 assert。这解释了原始符号前态 A=2 的失败臂，而不是证明硬件能够写入 A=2。

一个可核算的静态例子：旧 L=0，底层 `pmpaddr=0x20000000`，写配置字节 `0x11`（A=NA4、R=1、W=X=0）。Sail 得 `pmpcfg=0x01`、地址读回 `0x20000000`，条目 OFF；香山得 `pmpcfg=0x19`、地址读回 `0x200001ff`，匹配 `[0x80000000,0x80001000)` 的 4KiB NAPOT 区域。后续访问是否最终被允许还取决于其余条目/权限/特权状态；本例未运行 emu。

### 差异意味着改哪里

两边都满足“不选择 NA4”，无需把 Sail 或香山改成在 G=10 下支持 4 字节 NA4；也不能把 grain 改成 0 来掩盖差异。标准也未要求两种合法 WARL 映射相同。

若目标是**精确复现香山平台的 CSR 写入和读回**，差异应在 Sail 的平台可选 WARL 行为中表达，例如让 `pmpWriteCfg` 可配置地选 OFF 或 NAPOT 映射，并在匹配/读回中保持一致；不应把香山策略硬编码进通用 isarch。这是平台对齐需求，不能标成“Sail 缺失的标准 NA4 行为”。当前仅有 grain 参数不足以统一映射。原始符号前态 A=2 在两边都不是该平台经 CSR 写入可建立的状态，过滤此状态不等于过滤试写 A=2 的合法 CSR 指令。

## B3. emu 构建有没有覆盖 PlatformGrain

本次实际命令：

```sh
rg -n 'PlatformGrain|PMParameKey|PMParameters\(' \
  difftest-xiangshan/xiangshan/src/main/scala \
  difftest-xiangshan/xiangshan/src/test
rg -n 'PlatformGrain|grain|CONFIG|YAML_CONFIG' \
  difftest-xiangshan/xiangshan/Makefile
rg -n 'PlatformGrain|PMParameters|PMParameKey' \
  difftest-xiangshan/xiangshan/src/main/scala/top
```

结果：

1. `top/Configs.scala:70–76` 的 BaseConfig 用 `PMParameters()` 默认值；`MinimalConfig:93–98` 建立在 BaseConfig 上。源码搜索没有找到第二处 `PMParameKey` 参数构造/覆盖，也没有 `PlatformGrain=...` 的其他赋值。已检查 `src/test`，未发现测试构建覆盖。
2. `Makefile:50,189–190,323–325` 支持 `CONFIG`、`YAML_CONFIG`；`top/ArgParser.scala:85,260–261` 加载 Config 类和 YAML。但 `YamlParser.scala:35–67` 的配置字段及 `:69` 起的处理没有 PlatformGrain 或 PMParameters/PMParameKey 入口，PMAConfigs/PmemRanges 并不改变 PMP grain。现成 Makefile/CLI/YAML **未发现可直接改 grain 的开关**。
3. 现有 `build/time.log:4` 记录 `top.XiangShanSim --config MinimalConfig ... --num-cores 1 ...`，该记录未带 `--yaml-config`。上节生成 RTL 的低 9 位全一/低 10 位全零进一步确认该份 RTL 使用 G=10，不只是依据源码默认值猜测。
4. CDE 架构允许将来新增自定义 Config 类去改 PMParameKey，这需要新增/修改 Scala 配置并重新生成硬件，不能称现有 emu 已有该覆盖选项。且当前 `CSRPMP.scala:39` 无条件把 2 改 3；即使新构建改为 G=0，也不能只凭 grain 参数就宣布 NewCSR 已支持 NA4。

因此，此前“构建是否覆盖 grain”可收窄为：**当前可见源码构建入口没有覆盖，现有生成 RTL 也为 G=10；实际使用的每份远端/历史 emu 二进制是否对应这份源码和 RTL，仍未逐份确认。** 未对 emu 执行 CSR 读写，也未重建模拟器。

## 复核命令与未验证项

本次除 `rg`、`nl -ba`、`sed`、`ls`、`git rev-parse/status/show/diff` 外，只用标准库 Python 读取 JSON/JSONL、计算字段值，以及 `urllib.request` 读取官方手册/API；没有执行历史目录里的 Python 脚本。

四份样本可用以下只读命令复核（从仓库根目录执行）：

```sh
python3 - <<'PY'
import json
from pathlib import Path
r = Path('agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/pmp-small-count-20261117')
p = r / 'pmpcount-20261117-n2-store-baseline-30s-r1/cache/STORE'
m = json.loads((p / 'manifest.json').read_text())
print(m['clause'], m['completeness'], m['normal_paths'], m['model_exception_paths'])
d = json.loads((p / 'paths.json').read_text())
for i, e in enumerate(d['entries']):
    if e['path']['terminal'] != 'Normal':
        print(i, e['signature'], e['path']['terminal'], e['path']['result'])
q = r / 'pmpcount-20261117-n2-export-store-30s-r1/samples.jsonl'
for line, raw in enumerate(q.open(), 1):
    s = json.loads(raw)
    if s['terminal'] == 'Normal':
        continue
    satp = int(s['pre_registers']['satp']['bits'], 2)
    ms = int(s['pre_registers']['mstatus']['struct']['bits']['bits'], 2)
    print(line, s['sample_id'], s['path_signature'], hex(satp),
          satp >> 60, (ms >> 17) & 1, (ms >> 11) & 3, s['result'])
PY
git -C isla show 26f76c97:src/isarch/exec.rs
git -C isla show 26f76c97:isla-lib/src/executor/region_merge.rs
rg -n 'internal_error|assert\s*\(|unreachable' sail-riscv/model --glob '*.sail'
```

未验证项明确保留：

- 未新跑无合并/有合并两种模式复现；执行通路依据冻结源码、实际 IR 和既有样本，未取得每条历史路径完整逐指令回退跟踪。
- 未重新执行 `--check-samples`/judge；四份能从缓存导出仅说明工具保留了这些模型异常，不能作为合法硬件输入认证或 DUT 异常 cause。
- 未证明 A4 全部候选可达，也未穷尽所有非法前态；合法输入触发 internal_error 时仍须调查模型 bug，不能靠过滤结案。
- A5 仅为方案，未实施过滤配置、缓存迁移、跨 clause 回归或性能验证；对完整 DAG 收敛时间没有新结论。
- 未运行真实 CSR 写入/读回或访存 emu 测试；NA4→NAPOT/OFF 的区别和示例均为源码/生成 RTL 静态结论。未逐份绑定远端、历史 emu 与当前 RTL 的构建来源。
- 未扩大调查到 Smepmp 等扩展下的全部 PMP WARL 策略；示例刻意取 R=1/W=0、未锁定条目，避免混入另一个保留权限组合问题。

本轮没有等待用户选择：在歧义处采用固定手册版本、同时列出香山新旧实现、保持原配置和异常策略不变的可回退处理，仅交付报告。
