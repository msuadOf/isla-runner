# T1 全符号前态基础配置与局部覆盖

2026-11-15。本次只修改独立工作树 t1-fullsym-config 的配置、通用配置加载器及本文；未修改 Sail、scheduler、稳定资产、其他议题文档或状态表，未作 Git 写操作。

## 结论与范围

新增一份香山基础配置和两个可选的标量 clause 配置。原 isarch-4c3557c4 使用基础配置完成 C_ADD、FLI_S 两条试点；修复后的候选也完成了 FLI_S 局部配置试点。三次成功运行均全部路径完成，无执行错误、SMT 超时或 panic。路径缓存直接记录了符号前态，最终 JSON 的具体值只是选出的见证。

基础配置针对 VLEN=128、ELEN=64。扩展位、FS/VS 在基础配置中保持符号；局部配置只调整与 clause 有关的扩展字段。没有执行限制、workaround、重试策略、固定 x1 或固定 satp。

这不是 347 条 clause 的整体验收，也没有重跑 33 条未确认项。旧样例是否仍有效，应按当前模型用 `--check-samples` / judge 确认，不以二进制或文件身份作失效门槛。

## 实施与交付文件

按指定路线核对配置入口、编写配置、先写失败测试再实现配置叠加、通过现有 scheduler 提交短试点、核查符号前态。代码改动仅限通用配置加载器，没有加入 RISC-V 专用名称。

| 文件 | 内容 |
| --- | --- |
| [基础配置](../../isla/configs/riscv64_xiangshan_fullsym.toml) | 平台参数、符号 CSR、合法状态约束、九段 PMA |
| [标量整数局部配置](../../isla/configs/riscv64_xiangshan_fullsym_scalar_int.toml) | 关闭 F/D/V，FS/VS=Off |
| [标量浮点局部配置](../../isla/configs/riscv64_xiangshan_fullsym_scalar_fd.toml) | F/D 开启、V 关闭，FS 保持符号、VS=Off |
| [通用加载器及测试](../../isla/isla-lib/src/config.rs) | includes、递归覆盖、循环与错误检查；修正 UXL 示例 |

依据是主检出尚未提交的 [前态审计](prestate-concretization-audit.md) 和 [香山参数核查](xiangshan-platform-params.md)，并与当前源码、float18 的 rv64d.ir 重新核对。背景文档只读，没有迁移。

工作树的 isla/ 开始时为空。本次用主检出 isla@2542b1f5 的 `git archive HEAD` 只读导出源码，未初始化子模块 Git 元数据。改动已写入上述文件；父仓 git status 因此不能显示子模块内的 dirty 内容。交付时由 Claude 保留文件后处理子模块检出与提交，不能直接重置覆盖。完整子模块补丁保存在 `output/fullsym-config/isla-config.patch`。

## 旧值 → 新值 → 依据

旧值指稳定 float18 配置和审计中的通用 difftest 配置。两者不一致时单独注明。

| 项目 | 旧值 | 新值与依据 |
| --- | --- | --- |
| satp | 整值 0，Bare | `symbolic_registers.satp="symbolic"`；模式、ASID、PPN 保持符号 |
| misa | 整值 0x800000000034112f | 符号值；pin mask=0xfffffffffc000000、value=0x8000000000000000，只固定扩展位之外的 MXL/保留位 |
| misa 扩展 | 随整值固定 | I=1；A/B/C/D/F/M/S/U/V 保持符号；其余低 26 位关闭，包括 H。局部配置按 clause 调整 |
| writable_misa / writable_fiom | true / true | false / false，对齐香山只读能力；真实 let 为 sys_enable_writable_misa / sys_enable_writable_fiom |
| mstatus | defaults=0x600 / 0x6600，实际被主动符号化覆盖 | 删除整值 defaults，显式符号声明，只保留指定的位级合法域 |
| SXL/UXL | 均约束为 10；另一些旧配置错用 UXL[44:43] | 正确为 SXL[35:34]、UXL[33:32]；mask=0xf00000000、value=0xa00000000。修正解析器示例 |
| MPP | 00/01/11 | 保留该集合，排除不可构造的编码 10；其余 mstatus 位不收紧 |
| FS/VS | defaults 注释称 Dirty，实际另受符号化及约束影响 | 基础均为符号；标量整数局部关闭二者；标量浮点只关闭 VS，FS 保留全部四值 |
| 计数及比较 CSR | mcountinhibit/mcyclecfg/minstretcfg/mtimecmp/stimecmp=0 | 全部显式符号化 |
| 环境及 stateen CSR | IR 初始化具体零，删 defaults 仍会生效 | 显式符号化 mseccfg、menvcfg、senvcfg 和 m/h/sstateen0..3，覆盖 IR 初始化 |
| 外部 reservation | match_reservation=true | undefined : %bool，保留匹配/不匹配；load/cancel 外部操作仍为 unit，未新建硬件 reservation 模型 |
| 特权级 | U/S/M | 保留；当前 Sail 不实现虚拟特权级，与 H=0 一致 |
| vl/vtype | 合法联合域 | 保留 22 组 SEW/LMUL 的 VLMAX 上限及 vill=1、vl=0 分支；vta/vma 自由 |
| vstart | 当前资产已为 0..127 | 保留，允许 vstart≥vl |
| PMP | count=0、关闭 | count=64、usable_count=32、grain=10，即 4 KiB；PMP 数组没有 defaults，读取时符号化 |
| PMA | 继承 IR 默认地图 | 显式注入香山九段地图，见下表 |
| CLINT | base=0x02000000、size=0xc0000；Isla 另加零区域 | Sail base=0x38000000、size=0x10000；clint_enabled=false 只取消 Isla 零区域，保留 Sail 设备及定时器语义 |
| 非对齐 | 旧参数 false；通用配置另有 always_aligned | plat_enable_misaligned_access=true，不写 always_aligned；允许区间的 PMA misaligned=no_fault。原子等仍由 Sail 指令检查 |
| 复位 PC | pc_reset_address=0 | 0x10000000，对应香山 SimTop；不固定当前 PC |
| 身份 | IR 默认均为 0 | mvendorid=0x86f、marchid=25、mimpid=0、mhartid=0；mconfigptr=0，取当前香山构建值 |
| TLB | 64 槽 None | 保留空初态，不新增符号 TLB |

`memory.pmp.count/usable_count/grain` 是 Sail 生成配置路径，不是当前 Isla TOML 的表。本配置通过 const_primops 覆盖真实顶层 let：

~~~toml
[const_primops]
sys_pmp_count = "64 : %i64"
sys_pmp_usable_count = "32 : %i64"
sys_pmp_grain = "10 : %i64"
plat_enable_pmp = true
~~~

当前 IR 不存在 plat_enable_pmp；这一兼容声明本身不启用 PMP，非零 sys_pmp_count 才是有效入口。init.rs::initialize_letbinding 已支持同名 let 覆盖，无需改模型。PMP 两个数组无初始化，RegisterBindings 在读取时递归生成符号值。不能依赖 `[pmp] symbolic=true`：当前执行入口注释掉了对应注入钩子，且 symbolic_registers 不支持整个数组；本次没有启用或修改该钩子。

### 香山 PMA 九段地图

区间全部左闭右开。parser 按 base 降序整理，并验证非空、无溢出和无重叠。

| 区间 | R/W/X | 可缓存 | 香山 atomic |
| --- | --- | --- | --- |
| [0,0x10000000) | RW（不可执行） | 否 | 否 |
| [0x10000000,0x20000000) | RWX | 否 | 否 |
| [0x20000000,0x38020000) | RW | 否 | 否 |
| [0x38020000,0x38021000) | RWX | 否 | 否 |
| [0x38021000,0x39002000) | RW | 否 | 否 |
| [0x39002000,0x3a000000) | 无 | 否 | 否 |
| [0x3a000000,0x80000000) | RW | 否 | 否 |
| [0x80000000,0x80000000000) | RWX | 是 | 是 |
| [0x80000000000,0x1000000000000) | 无 | 否 | 否 |

使用现有 hole/mmio/ram 属性底座，显式覆盖 executable 和 misaligned。只确认 R/W/X、cacheable 和普通访存非对齐方向；其他别名属性来自现有 Sail 建模，未逐项实测香山。Sail 没有独立 atomic 属性，不能完整表达上表最后一列。PMA 允许也不代表地址实际接有设备。

## override 的写法、顺序与冲突

当前 CLI 在 src/opts.rs 用 optopt 注册 -C，通过 opt_str 读取，不支持多个 -C 合并。本次在通用 `ISAConfig::from_file` 增加顶层 includes，没有扩展 CLI。

~~~toml
# my_clause.toml；路径相对于本文件。
includes = ["riscv64_xiangshan_fullsym.toml"]

[initial_state]
# 右端是 bit0；只将 VS[10:9] 置为 Off，其余位不约束。
mstatus = "0b00?????????"
~~~

~~~sh
isarch -A "$IR" -C isla/configs/riscv64_xiangshan_fullsym.toml solve-state --clause=C_ADD
isarch -A "$IR" -C isla/configs/riscv64_xiangshan_fullsym_scalar_fd.toml solve-state --clause=FLI_S
~~~

- includes=["base.toml","extra.toml"] 按顺序加载，extra 覆盖 base，当前文件最后覆盖。包含文件可以继续包含其他文件。
- 表递归合并；字符串、数值、布尔和数组整体替换。pma_regions、constraints.initial、nonzero_groups 都是数组，不自动追加。
- 局部扩展开关优先放 initial_state 或符号声明的位约束中。不要只写一条 constraints.initial 而意外删掉基础合法域；确需替换时写出完整数组。
- "symbolic" 可以整体替换带约束的符号声明表，反向替换亦然。表内只覆盖部分字段时，其余字段继承；没有另设删除语法。
- 合并后仍走原 parser。registers.defaults 与 symbolic_registers 同名仍报错，不会静默删除一份。位约束矛盾由既有初态可满足性检查报告。
- 缺失文件、非法 includes、递归环立即报错，并带文件路径。基础文件出现在不同包含分支中是允许的。
- 字符串入口 ISAConfig::parse 缺少文件目录，遇到 includes 明确报错，要求使用 from_file。

原 isarch-4c3557c4 只用于不含 includes 的基础配置试点，不能用于新局部配置；旧版可能忽略 includes 键。局部配置必须使用包含本次改动的候选。

scheduler 的单一 config 字段可直接指向局部文件。本次没有修改其输入推断；远端普通 argv 模式还须显式包含引用的文件，建议用 command_task.inputs 声明全部配置依赖。

## 验证记录

### TDD 与格式

首次 red：新增测试调用未实现函数，报 E0425。实现后加入 API 集成、冲突保留及字符串入口拒绝检查。符号链接试点失败后，先补回归并确认 red，再修复路径解析。最终四项全部通过，未执行无关全套测试。

在工作树根目录执行，Z3_LIB 指向可链接的本机 Z3 目录：

~~~sh
TMPDIR="$PWD/output/fullsym-config/tmp" \
CARGO_TARGET_DIR="$PWD/output/fullsym-config/target" \
LIBRARY_PATH="$Z3_LIB" LD_LIBRARY_PATH="$Z3_LIB" \
cargo test --manifest-path isla/Cargo.toml -p isla-lib config_includes --lib -j 8
cargo fmt --manifest-path isla/Cargo.toml --all
~~~

日志：output/fullsym-config/tdd-red.log、tdd-green.log、tdd-final.log。最终 4 passed、0 failed，格式化完成；符号链接 red 日志为 output/fullsym-config/symlink-red.log。生成文件、编译输出均在数据盘的本工作树。

### 原二进制的基础配置试点

二进制为稳定资产 t1-newbin/isarch-4c3557c4，IR 为 t1-newbin/assets/float18/rv64d.ir，均只读。使用同组 lib/ 的 loader 与库，未重编试点二进制。配置为本次基础文件。每项 T2、path merging、default 策略，内部 120 秒、SMT 60 秒、scheduler 外限 180 秒；没有执行限制文件。

经已有 daemon 的共享队列提交，没有创建新调度脚本或新常驻进程：

~~~sh
python3 "$SCHEDULER_ROOT/scripts/append_queue.py" \
  --home "$SCHEDULER_HOME" --batch output/fullsym-config/pilot-batch.json
~~~

每条实际命令如下，CLAUSE 分别为 C_ADD、FLI_S。完整任务定义在 output/fullsym-config/C_ADD-task.json、FLI_S-task.json。

~~~sh
./lib/ld-linux-x86-64.so.2 --library-path ./lib ./isarch \
  -A rv64d.ir -C config.toml --verbose -D s -T 2 \
  --path-merging --timeout 120s --smt-timeout 60s --tastic default \
  --path-cache-write "cache/$CLAUSE" --path-cache-format both \
  solve-state --clause="$CLAUSE"
~~~

| clause | 队列 ID | 节点 | 监督耗时 | 路径结果 |
| --- | --- | --- | --- | --- |
| C_ADD | fullsym-config-C_ADD-r1 | public-4090server | 10.991 秒 | complete，1 条 normal，全部错误/超时/未完成计数为 0 |
| FLI_S | fullsym-config-FLI_S-r1 | public-Super-Server | 15.797 秒 | complete，16 条 normal，全部错误/超时/未完成计数为 0 |

两项实际 exit=0、execution_confirmed=true、cancelled=false，scheduler 已回收。监督耗时含启动、初始化和导出，不作节点间性能比较。

FLI_S 的 cache/FLI_S/manifest.json 直接记录 satp=Symbolic(123)、mstatus.bits=Symbolic(102)、misa.bits=Symbolic(116)、mcountinhibit.bits=Symbolic(112)、mcyclecfg.bits=Symbolic(113)、minstretcfg.bits=Symbolic(115)、mtimecmp=Symbolic(122)、stimecmp=Symbolic(129)、x1=Symbolic(1)。环境及 stateen CSR 也有符号记录。C_ADD 远端 manifest 已只读取回，关键三项同样为符号值。最终样本即使给 satp 选到 0，也只是具体见证。

FLI_S 样本还确认 mvendorid=0x86f、marchid=25、mimpid/mhartid=0、pc_reset_address=0x10000000，并包含注入的九段 PMA。试点没有访问 PMP、CLINT 或页表，相应行为仅经配置入口与源码核对，不声称访存动态验收。

本地证据在 output/fullsym-config/：两个 fullsym-config-*-r1-result.json、C_ADD-remote-manifest.json、pilot/FLI_S/cache/FLI_S/manifest.json、pilot/FLI_S/output/samples.jsonl。C_ADD 完整产物仍在 scheduler 记录的远端 attempt，未搬运大产物。

### 局部配置的候选构建与首次试点

为验证新增 includes，另编译 isla@2542b1f5 加本次改动的独立 debug 候选，启用 smt-thread-interrupt；没有替换稳定资产二进制。正确链接的构建日志为 output/fullsym-config/build-linked.log；修复符号链接解析后的最终构建日志为 output/fullsym-config/build-final.log：

~~~sh
TMPDIR="$PWD/output/fullsym-config/tmp" \
CARGO_TARGET_DIR="$PWD/output/fullsym-config/target" \
LD_LIBRARY_PATH="$Z3_LIB" \
cargo rustc --manifest-path isla/Cargo.toml --bin isarch \
  --features smt-thread-interrupt -j 8 -- -Lnative="$Z3_LIB"
~~~

Z3_LIB 使用已安装的 z3-official-d6c9b4fbb/lib，其版本为 5.4.0.0。readelf 已确认最终候选依赖 libz3.so.5.4。

首次将稳定资产整个 lib/ 放进 LD_LIBRARY_PATH，cargo 在编译前退出 139；随后缩小库搜索范围。只设置 LIBRARY_PATH 的第一次构建虽然成功，但候选实际仍链接系统 libz3.so.4。队列 fullsym-config-FLI_S-override-r1 于 1.137 秒退出 101，原因是现有 Z3 最低版本断言检测到 4.8.12.0，尚未开始指令执行。稳定资产库实际为 5.4.0.0，不是库文件名与实际版本不符。失败原始日志保留在 output/fullsym-config/override-r1.stdout，结果在 FLI_S-override-result.json；不计为配置通过。之后用上面的显式 -Lnative 重新链接。第二次队列 fullsym-config-FLI_S-override-r2 仍以 101 退出，耗时 0.365 秒：daemon 的 controller.frozen 按来源路径复用同一轮首次冻结的输入，远端 ELF 仍依赖 libz3.so.4，而本地候选已依赖 libz3.so.5.4。读取本地冻结对象和远端 readelf 结果确认了这一点；未重算文件身份，未改 scheduler。第二次日志保留在 output/fullsym-config/override-r2.stdout、FLI_S-override-r2-result.json。最终把已正确链接的候选复制为新的独立输入路径 output/fullsym-config/isarch-includes-z3-5.4，再用新队列 ID 重试；不能在常驻 daemon 中原地替换已冻结的来源文件。

第三次队列 fullsym-config-FLI_S-override-r3 已进入新加载器，8.921 秒后退出 1：原实现先 canonicalize 配置路径，再解析相对 includes，导致 scheduler 的配置符号链接被解析到缓存对象目录，而不是任务目录。原始日志为 output/fullsym-config/override-r3.stdout，结果为 FLI_S-override-r3-result.json。已按 TDD 增加“配置及基础文件均为缓存符号链接”的回归；修复为只用规范路径检测递归环，按调用方给出的配置路径定位相对 includes。该修复属于通用配置层，不修改 scheduler。

### 最终局部配置试点：通过

最终候选为 output/fullsym-config/isarch-includes-staged-z3-5.4，基于 isla@2542b1f5 加本次改动；对应 build-final.log。通过原 daemon 提交 output/fullsym-config/override-r4-batch.json，队列 ID 为 fullsym-config-FLI_S-override-r4，节点 public-4090server。实际命令与基础试点相同，改用新候选和标量浮点局部配置；command_task.inputs 同时声明 config.toml 与被包含的 riscv64_xiangshan_fullsym.toml。

结果：exit=0、execution_confirmed=true、cancelled=false，监督耗时 69.586 秒。manifest 为 complete、16 条 normal，执行错误、SMT 超时、未完成等全部计数为 0。debug 候选与 release 原二进制版本和构建方式不同，该耗时不用于性能比较。

缓存中 satp、mstatus.bits、misa.bits 仍是符号值。读取的一条样本为 misa=0x8000000000000128，即 F=1、D=1、V=0；mstatus.VS=0、FS=1，符合局部配置且 FS 没有被钉为 Dirty。没有额外限制 satp。

结果、manifest、单条样本分别保存为 output/fullsym-config/FLI_S-override-r4-result.json、FLI_S-override-r4-manifest.json、FLI_S-override-r4-one-sample.json。各次失败记录仍保留，不计为通过。所有本次提交任务均已结束，没有新建或遗留常驻进程；既有 daemon 继续由原会话管理。

最后检查：cargo fmt --check、差异空白检查、针对主检出原始 isla 的 git apply --check 均通过。未执行 Git 写操作，完整补丁仍为 output/fullsym-config/isla-config.patch。标量整数局部文件没有单独动态运行；其位模式已人工核对。基础配置的 C_ADD 和局部配置的 FLI_S 是本次两个指令种类。

## 已知差异与未验证部分

- 香山 misa 含 H，当前 Sail 不实现 H；配置关闭 H，不能覆盖虚拟特权级和两阶段翻译。
- 香山实际物理地址 48 位，Sail 容器 64 位，PMP 地址 CSR 写入宽度也不同。PMA 在 2^48 结束可拒绝域外物理访问，但不等价于改变地址类型；没有给 satp/PTE 加额外截断约束。
- Sail 还支持 Sv57；本配置没有固定 satp.MODE、PPN 或屏蔽已有标准行为。分页 clause 仍须单列能力差异。
- Sail PMA 没有独立 atomic 支持属性，无法完整表达香山仅缓存 DRAM 支持 atomic 的差别；未改模型补齐。
- Sail 的 64 槽共用直接映射 TLB 与香山分层、独立、带 PLRU/页表缓存的结构不同。初态为空不代表后续行为一致；未测旧翻译驻留或预热一致性。
- writable_fiom=false 对齐只读能力；menvcfg/senvcfg 仍按要求保持符号，没有把整值归零。任意符号 CSR 不自动等价于硬件从复位可编程构造的状态，除指定合法域外未额外收紧。
- Sail CLINT 设备及外部中断推进与香山仍有模型差别；没有以 difftest 的 MMIO skip 当作设备正确性验证。
- 未重跑 33/347 条，未做硬件差分或旧样例认证；没有新增输入身份锁。

