# Sv39 配置审计

场景由当前 R9 集成树 `configs/riscv64_difftest.toml` 复制，删去 `satp` 与 `mstatus` 默认值，添加 `symbolic_registers.satp`，仅固定高四位为8。未沿用 E2 的 U/S 限定、PMP 全许可、RAM-only PMA 或内存排除区域；未使用 PPN 偏好、固定编码、GPR 地址约束或 CLI 具体前态。

- `Target::setup_pre_state` 对 `reg_list` 主动建立符号状态，RV64 清单包括 x1–x31、mstatus、fcsr、vtype、vl、vstart、vcsr；x0 与入口 PC 保留模型/执行器语义。mstatus 不是单靠删默认才变成符号值。
- cur_privilege 经现有合法域表限定为 Machine/Supervisor/User；mstatus 只保留原配置的 SXL/UXL=2、MPP=U/S/M 合法域；其余位未新增掩码。Sv39 的 MODE=8 不代表每个输入均实际走翻译：Machine 或有效特权级仍可绕过翻译。
- satp 的 ASID 和根 PPN 符号化；未用 page_table_config 预填具体页表。默认数组内存允许全地址范围符号内容，PMA/PMP 按模型判定可访问性；不以内存配置排除异常路径。
- 仍固定的配置默认：Isla 四个向量/额外操作开关、misa、mcountinhibit、mcyclecfg、minstretcfg、mtimecmp、stimecmp、__isla_always_aligned=true。平台 primop、扩展能力、内存地图尺寸与回调采用原配置值；不把整台机器所有状态称为全符号。
- 没有配置 pmpcfg_n/pmpaddr_n 默认，也没有覆盖 PMA 地图，保留当前 IR 的模型初值/按需初始化语义；不声称这些寄存器全属 corpus 显式输入。PMP 64 项的模型族循环可能增加求解开销。
- 保留 CLINT 默认设备回调；实际地址在设备区时不保证是普通 RAM 内容。对照用同一配置和同次路径快照。
- 枚举 class_cap=1；path_cap=1000000 是导出上限，若触达必须报告截断。探索 T8、每终态枚举单线程；探索线程在回调内等待枚举结束，不额外并发探索求解。

精确字段以 `sv39.toml`、`enumeration.toml` 和实际 argv 为准。IR 复用旧 cache/inputs/rv64d.ir，本任务不生成新 IR、不修改模型。

已核对本次 IR：`sys_pmp_count` 与 `sys_pmp_usable_count` 都固化为16，配置里的同名 const_primop=0 不能改写 let。`pma_regions` 初始化为 ROM `[0x1000,0x2000)`、MMIO `[0x02000000,0x04000000)`、RAM `[0x80000000,0x100000000)`；不是旧 E2 的8TB RAM-only地图。PMP 两个族寄存器没有显式初始化体，读取时的符号值是否完整进入前态，以生成样本与 judge 认证为证据。RV64 `reg_list` 还包含 f0–f31、vr0–vr31；它们同样主动符号化，即使 LOAD/STORE 不消费它们。

远端节点配置另存为 `remote-nodes.conf`，只把远端 work_dir 改到用户允许的 `~/isla-runner/cache-fuzz-20261112/scheduler/runtime`；运行入口显式指定 public-4090server。scheduler 原生检查目录输入的旧 isarch 适配器不支持 `--path-cache-read DIR`，因此用其已存在的 `--command-task`，显式列出本次二进制、运行库、IR、ISA/枚举配置和缓存文件。不修改 scheduler，不扩 Python fuzz 流程，不写 SSH 脚本。

LOAD 实际启动期报告 `__isla_always_aligned` 在当前 IR 不存在，配置默认被忽略；因此它是配置中残留字段，不是本次生效的对齐限制。另有 parse_hex_bits、emulator_write_tag、emulator_read_tag、valid_reservation 未绑定 primop 的启动提示，是否构成执行错误须看路径运行和最终摘要，不能仅凭提示判完整失败或完整成功。

现场采用 `enumeration.toml` 的枚举1线程，配T8探索；缓存启动改用 `cache-enumeration.toml` 的枚举8线程，配T8且没有探索任务，路径逐条处理。只改变枚举并行度，不改变 class_cap、path_cap、stride 或模型输入域，仍比较完整规范类身份集合；模型生成、认证分阶段执行，不叠加为16个活动求解线程。

## 当前采用PMP全许可场景（用户2026-11-13确认）

后续真实验证使用 `sv39-pmp-open-proposed.toml`，已获用户明确授权，不再仅是草稿。与 `sv39.toml` 的模型输入差异仅为 `[registers.defaults]` 新增 pmpcfg_n 全64项0x1f（L=0、NAPOT、RWX）、pmpaddr_n 全64项全1；第一项匹配全部物理地址。不是CLI具体前态，不固定GPR、指令字段或satp根PPN。其他CSR/PMA/设备/扩展限制沿用本审计。

此场景不能覆盖符号PMP配置及拒绝相关守卫类；原符号PMP长跑保留但没有缓存或完整覆盖结果。每个新探索严格7200秒硬预算，任一超时停止整个本轮，不再使用旧的无整项外限解释。
