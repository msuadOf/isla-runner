# Sail 保留值、保留行为与 WARL 分级修改

**已完成简报两步：分类清单定稿，四项明确修改已实现。最终 Sail 严格类型检查/C++ 编译通过，7 项 Sail 单测和 14 项定向检查均符合预期；SATP 保留 MODE 从模型内部异常改为域断言失败。**

日期：2026-11-17。本轮只实施 SATP 保留 MODE 的域断言、medeleg 位 16 屏蔽、无 S 的 SPELP 只读零、无 F 且无 S 的 FS 只读零。六处 reserved_behavior 及其余 LOAD/STORE 兜底只定稿分类。未重生成 Isla IR、未运行 isarch/emu、未提交/合并/push。分类先于源码修改完成；以下保留修改前反例、测试前态修正与最终验证，限定签收本次修改。

## 范围与决策

- 指定工作树 `.worktree/sail-reserved-classify-20261117`，分支 `fix/sail-reserved-classify-20261117`，基于 `sail-riscv@bddb0d29a3f8f0f01a97903c00b0bf53627ae966`；开始时该树干净。根仓已有大量修改，保持原样。
- 按简报不提交、不合并、不 push，不运行 isarch、不重生成 IR，不碰 Sail-RISC-V 主检出、Isla、其他工作树或冻结输入。报告为简报指定的工作树外唯一写入位置；一般状态同步规则在本轮受此范围限制，不另改共享状态表。
- FS 修改位置单一且条件明确，因此实施简报第 4 项。判断“实现了扩展”采用 `hartSupports`，避免把暂时关闭 misa.S/F 与未实现混同；保留 Zfinx 下 FS=0 的既有规定。
- 依据为 [保留值核查](reserved-values-audit.md) 与 [保留行为调查](reserved-behavior-solvable.md)，不重新调查手册或香山。下表对照指定基线的实际源码，行号均为修改前 `model/` 下位置。

## 分类清单（定稿）

手册固定提交为 `riscv/riscv-isa-manual@5f1104a0613af80219232b1e4bc108f9ec2bd6b2`。沿用输入报告的文件简称和原始行号：M=[machine.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/machine.adoc)，S=[supervisor.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/supervisor.adoc)，H=[hypervisor.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/hypervisor.adoc)，CSR=[csrs.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/priv/csrs.adoc)，F=[f-st-ext.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/f-st-ext.adoc)，Zfinx=[zfinx.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/zfinx.adoc)，Zacas=[zacas.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/zacas.adoc)，I=[rv32.adoc](https://github.com/riscv/riscv-isa-manual/blob/5f1104a0613af80219232b1e4bc108f9ec2bd6b2/src/unpriv/rv32.adoc)。每个简称均指这一完整提交，未另引浮动版本。

A=标准或有手册依据的平台非法指令；B=未定义输入或不可达前态/内部前提，以 assert 表达域；C=WARL 写入合法化；D=能力缺口或真实模型问题。B 中内部不变量并非手册把对应合法指令定义为未定义；合法输入若触发仍须查 bug。D 中已明确未实现者建议使用 not_implemented，待调查的故障不能草率改成 assert 或假装已经实现。

| 文件:行号 | 当前写法 | 手册规定（上述固定提交） | 级别 | 建议改法与本轮处理 |
| --- | --- | --- | --- | --- |
| extensions/FD/fext_insts.sail:58 | 动态 FRM 保留值选择 reserved_behavior 或返回 None，调用者 Illegal_Instruction | F:74–95、106–112；允许非法指令。香山固定源码 3f20ac89 的选择见输入报告 R1 | A（香山）；无平台选择时 B | 香山保留 Fcsr_RM_Illegal；Fatal 建议改为平台明确的 Illegal 或通用未定义执行域 assert。FRM=5/6/7 的 CSR 写本身仍合法，不过滤。只列清单。 |
| pmp/pmp_regs.sail:111 | R=0/W=1 选择 reserved_behavior 或清 RWX | M:3409–3410；CSR:658–672：不支持 WARL 值的写入不能抛异常 | C | 保留合法化，不 assert 写操作数。Fatal 选项不能作架构 golden；香山清 W、保留 X 与 Sail 全清是平台差别。只列清单。 |
| core/sys_regs.sail:389 | CBIE=2 选择 reserved_behavior 或清 0 | M:2247–2253；S:905–908；CSR:658–672 | C | 保留清 0；若精确对齐香山须可选保持旧 CBIE，不能过滤合法 CSR 写入。只列清单。 |
| core/sys_regs.sail:472 | xtvec.MODE=2/3 选择 reserved_behavior 或保留旧 MODE | M:1162–1164、1190–1198；S:339–351 | C | 保留 Xtvec_Ignore，BASE 仍采用新值；Fatal 不提供合规写完成结果。只列清单。 |
| extensions/FD/dext_insts.sail:224 | RV32 Zdinx 奇数寄存器，Fatal 或编码守卫 false | Zfinx:89–100；I:124、128–130：reserved 为 UNSPECIFIED，可由平台约束 | B；如平台指定 Illegal 则 A | 通用域排除该编码；如需 assert 应放译码域，不能禁止 RV64 普通 D 的奇数 f 寄存器。当前 RV64/无 Zdinx 不适用。只列清单。 |
| extensions/A/zaamo_insts.sail:36 | 双寄存器 AMOCAS 奇数 rd/rs2，Fatal 或编码守卫 false | Zacas:44–49、99–104；I:124、128–130 | A（香山）；通用 B | 保留香山 Illegal 的译码拒绝选择，未来用原始指令字入口形成架构异常；不把 execute constructor 的编码域拒绝当成已有 cause=2 testcase。只列清单。 |
| sys/vmem.sail:205 | RV64 有效架构要求 xlen≥64，已有 assert | M:31–44、524–544 | B（内部宽度不变量） | 保留现有 assert，不是 internal_error；不改。 |
| sys/vmem.sail:209 | RV128 分支 internal_error | M:42–44 将编码 3 列 reserved；模型无 RV128 翻译 | B（当前保留编码）；未来支持缺口 D | 当前限定架构域；将来承诺 RV128 支持才涉及能力实现。不可改成 LOAD 的非法指令。只列清单。 |
| sys/vmem.sail:214 | satpMode_of_bits=None 时 internal_error | S:1049–1052：不支持 MODE 的整次写入无效；S:1075–1085 | B（读到不可达存储状态）；写端 C | **本轮改 assert(false) 并保留类型占位返回**；注释注明写入不支持 MODE 不会改任何字段。不动 legalize_satp。 |
| core/sys_regs.sail:746–775 | 不支持 SATP MODE 返回整个 prev_value | S:1049–1052；CSR:658–672 | C | 已合规，保持原样；不改成部分忽略或抛异常。 |
| core/sys_regs.sail:756,766（无专用错误） | Bare 且其余字段非零仍接收 | S:1011–1016 明确 UNSPECIFIED | B（此特定未定义组合） | 后续在写法/执行域专门 assert，不扩大到所有 Bare；本轮明确保留 legalize_satp，故只列清单。 |
| core/types.sail:57–61，经 core/sys_regs.sail:284–294 | architecture 编码 00 internal_error，枚举还包含 RV128 | M:31–44、524–544 | B（有效宽度域） | 对被使用的 MXL/SXL/UXL 表达合法域；无 S/U 时相应字段零不能全局误滤，当前基础已 pin RV64。只列清单。 |
| core/types.sail:72–78，经 sys/sys_control.sail:11–14 | privLevel_bits 对 MPP=10 等 internal_error | M:430–439，xPP 只保存可用特权级 | B（读取）；C（写入） | 读处可 assert 有效特权级；保留 sys_regs:237 的 MPP 合法化和正常 MPRV 降权访存。只列清单。 |
| core/sys_regs.sail:292–293,452–453,815–816；extensions/cfi/zicfilp_regs.sail:31–32；sys/vmem_pte.sail:152–153 | 虚拟 cur_privilege internal_error：H 不支持 | H:51–59 定义 VS/VU 与两阶段翻译 | D | 明确用 not_implemented 表达 H 能力缺口；无 H 平台可约束能力域，但不能声称合法 H 行为未定义。只列清单。 |
| exceptions/sys_exceptions.sail:25–27,45–47,55–57；sys/sys_control.sail:169–171,220–222,235–237；CFI zicfilp_regs.sail:75–77 | 虚拟 trap 分支或非法保存目标 internal_error | H:51–59；M:1278–1285：不能向更低特权陷入 | D（H）；B（内部路由前提） | H 分支用 not_implemented；路由错误须核对 caller，不能过滤有效 page/access fault。只列清单。 |
| exceptions/sys_exceptions.sail:19–31，经 core/sys_regs.sail:489–496 | tvec_addr=None 后 internal_error | M:1162–1198；S:339–363 | B（读取）；C（写入） | 保留 MODE 写入合法化，读处可 assert 合法存储 MODE；不删除导致陷阱的合法访存故障。只列清单。 |
| pmp/pmp_control.sail:75–80 | NA4 且 G≥1 已 assert | M:3521–3533，NA4 不可选 | B（读取）；C（写入） | 已有 assert 保留；pmp_regs:118–130 的 NA4→OFF 合规。香山→NAPOT 是平台合法化选择，不在本轮改动。 |
| sys/vmem_pte.sail:123–143 | 已验证 PTE 的 W⇒R 等已有 assert | S:1724–1728，普通 PTE W=1/R=0 应 page fault | B（内部有效 PTE 前提） | 保留检查顺序和普通页表 page fault；不将 assert 移到原始 PTE 入口。只列清单。 |
| sys/vmem_pte.sail:151 | Machine 调用分页权限检查 internal_error | S:1721–1722：SATP active 仅有效 S/U | B（内部调用前提） | 可用 assert 表达 caller 不变量；合法输入触发应调查流程，不能直接称未定义指令。只列清单。 |
| sys/vmem.sail:269–274 | 更新 TLB 后 PTE 回写失败 internal_error | S:1739–1749：A/D 写违反 PMP/PMA 须报原访问类型 access-fault | D（架构故障候选，合法动态可达性待确认） | 先确认可达性，再传播 access-fault/正确重试并核对 TLB 更新顺序；不能统一 assert，更不能假称已补标准行为。只列清单。 |
| sys/mem.sail:52–59,65–72 | 不可能 aq/rl/res 元组 internal_error/unreachable | ISA 没有该 helper 元组规定；输入报告已核对 base_insts:292–306,334–347 固定实参 | B（内部调用前提） | 可在调用协议层 assert，先证明新扩展 caller 不合法可达；不套“指令未定义”。只列清单。 |
| sys/mem.sail:162 | 故障优先级 helper 收到未支持枚举 internal_error | M:1934–1946 允许非对齐相对 page/access fault 优先级由实现选择 | B（内部枚举前提）；合法新故障未支持则 D | 保留真实故障，核对 caller/类型再改；不统一变 Illegal。只列清单。 |
| sys/vmem_utils.sail:89,245 | 分拆宽度/SC 一致性已有 assert | 属内部接口不变量，不是手册新增未定义行为 | B | 保留，不扩大到过滤合法普通非对齐输入。 |
| extensions/I/base_insts.sail:289,331；pmp/pmp_regs.sail:58,145 | 编码宽度/CSR 索引已有 assert | I:124、128–130；CSR:46–53，区分原始编码与 helper 域 | B（constructor/helper 域）；原始编码平台 Illegal 为 A | 保留前置条件；如测非法编码需真实译码入口，不能当合法 constructor 输入。只列清单。 |
| sys/platform.sail:256,276；core/phys_mem_interface.sail:90–91,131–132 | HTIF/物理访问 kind 路由 internal_error | 非 ISA 保留值规定；手册未给此内部接口唯一期望 | B（路由不变量）；未实现合法设备行为则 D | 先核对平台路由，不过滤正常 MMIO 故障，不冒称已有可达 bug。只列清单。 |
| extensions/Zicbom/zicbom_insts.sail:45；:59–60,120 | 读取保留 CBIE 的错误、H 未实现 | M:2247–2253；S:905–911；H:51–59 | B（保留存储值）；D（H）；合法 CBIE=0 的异常 A | 读状态域、能力缺口与合法指令应陷阱三者分开；写端仍 C。只列清单。 |
| postlude/csr_end.sail:17,23；Zicsr/zicsr_insts.sail:43–47 | CSR helper 兜底 internal_error，前置权限检查返回 Illegal | CSR:46–53：权限不足/写只读地址 Illegal，不存在地址为 reserved | A（明确权限异常）；B（检查后 helper 不变量） | 保留架构异常，检查遗漏须修检查，不能 assert 掉权限违规测试。只列清单。 |
| core/interrupt_regs.sail:89–91 | medeleg 只屏蔽 bit11，bit16 未屏蔽 | M:1316–1320：11 和 16 只读零 | C | **本轮补清 bit16**，不扩大保留位掩码，不改其它委托能力。 |
| core/sys_regs.sail:213,223 | MPELP/SPELP 仅按 Zicfilp 支持保存 | M:1150–1158：无 S 时 SPELP 只读零 | C | **本轮仅 SPELP 再要求支持 S**；MPELP 不变。 |
| core/sys_regs.sail:232–236 | 只在 Zfinx 时将 FS 清零 | M:799–845（843）；Zfinx:156–164 | C | **本轮增加无 F 且无 S 时 FS 清零**；保留有 S 无 F 的 emulation 选择和 Zfinx 清零。 |

六处实际调用计数不含 `prelude/errors.sail:24` 的定义、`:30` 和 `main/main.sail:21` 的匹配。没有把它们当额外触发条件。

## 改动 diff 摘要（修改后行号）

相对上述 bddb0d29 基线，本次生产修改只涉及三个文件：

| 工作树内位置 | 修改 |
| --- | --- |
| `model/sys/vmem.sail:213–218` | None 分支改为 assert(false)，随后 Bare 仅满足返回类型。注释给出固定手册版本与整次写入无效的依据。Machine 分支和合法 MODE 解码不变。 |
| `model/core/interrupt_regs.sail:89–91` | 在既有清 bit11 的基础上，掩掉输入 bit16；没有新增其它保留位策略。 |
| `model/core/sys_regs.sail:224` | SPELP 写入要求同时支持 Zicfilp、S；MPELP 原逻辑不变。 |
| `model/core/sys_regs.sail:233–236` | 无 F/无 S 或支持 Zfinx 时 FS 清零；其余配置保留 FS 写入与原有 SD 汇总。 |
| `model/unit_tests/test_mstatus.sail:23,35` | 新增 SPELP/MPELP、四种 FS 值的 CSR 写回测试；保存并恢复 mstatus。 |
| `model/unit_tests/test_csr_warl.sail:3,15` | 新增 medeleg 位 11/16 及其它可写位、RV64 所有保留 MODE 整次写入忽略测试；保存并恢复寄存器。 |
| `model/riscv.sail_project:571` | 将新测试文件接入现有 unit_tests 模块。 |

`legalize_satp` 整个函数保持原文；未修改 reserved_behavior 六处调用或其策略配置。按本次 diff 做有限自审：清位只影响 bit16，FS/SPELP 根据实现能力而非 misa 临时启用状态决定；没有将写入保留值改成异常，也没有过滤普通页错误或访问错误。

## 验证

### 环境与修改前反例

工作树仍为 `bddb0d29` 加本次未提交修改。编译器为 `Sail 0.20.1 (HEAD @ 446fb477c508853595ccc937ed60765aa685ae31)`；Sail 调用 PATH 中 Z3 4.16.0。CMake 4.2.3，Release（原生编译 -O3，断言保持开启），并行度 4。配置、C++ 生成物、对象、可执行程序和日志全部在指定工作树 `build/`；后续构建另设 `TMPDIR=$PWD/build/tmp` 存临时文件。

先加入测试，再跑未修改生产代码的版本：

| 检查 | 修改前实际结果 |
| --- | --- |
| 新测试的严格 Sail 类型检查 | 退出 0；`build/typecheck-tests.log`。只有既有弃用/被抑制警告。 |
| `cmake --build build --target unit_tests -j 4` | 退出 0；`build/build-red.log`。 |
| 原生默认单测套件 | 退出 1，在 `test_csr_warl.sail:7` 检出 medeleg 只读零失败。 |
| 单独 medeleg 检查 | 退出 1，同上。 |
| 无 S、有 F、有 Zicfilp 的 SPELP 检查 | 退出 1，在 `test_mstatus.sail:29` 检出 SPELP 仍可写。 |
| 无 F/无 S、有 Zicfilp 的 FS 检查 | 退出 1，在 `test_mstatus.sail:43` 检出 FS 仍可写。 |
| 注入 RV64 SATP.MODE=1 后调用 translationMode(Supervisor) | 测试包装器退出 3，检测到 have_exception；日志为 `uncaught model exception for invalid SATP`。 |

上述反例由实际 CSR/helper 调用得到，不是源码字符串匹配。汇总 `build/red-results.json`；逐项输出 `build/red-*.log`。最初包装器在静态库尚未生成时链接失败，属构建顺序问题；待库完成后重新链接成功（`build/runner-build-red-final.log`），未计为语义失败。

### 可复验命令与测试方式

从指定工作树运行：

```sh
mkdir -p build
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
sail --strict-var --strict-bitvector --strict-exponentials \
  --require-version 0.20.1 --memo-z3-path build/typecheck.smt \
  --all-modules --just-check model/riscv.sail_project
mkdir -p build/tmp
TMPDIR="$PWD/build/tmp" cmake --build build --target unit_tests -j 4
ctest --test-dir build -R '^unit_tests$' --output-on-failure
python3 build/compile_warl_runner.py
python3 build/run_warl_matrix.py
build/warl_runner build/no-s.json pelp
build/warl_runner build/no-f-no-s.json fs
build/warl_runner build/s-no-f.json fs
build/warl_runner build/no-cfi.json pelp
build/warl_runner build/zfinx.json fs
build/warl_runner build/config/rv64d_v256_e64.json valid-satp
build/warl_runner build/config/rv64d_v256_e64.json invalid-satp
```

普通回归沿用 `$[test]`、`model_test()` 与 CTest。额外的 `build/warl_runner.cpp` 仅为本轮验证包装器：复用相同生成模型/运行时/静态库，加载指定 JSON，`model_init()` 后先要求 `config_is_valid()` 为真，再调用新 Sail 测试；结束时 `model_fini()`。`build/compile_warl_runner.py` 复用 CMake 的编译参数与链接库，不另抄被测合法化函数。

五份小配置从 CMake 的 `rv64d_v256_e64.json` 派生：先关闭 extensions 下所有 supported 开关、将 V.support_level 置 Disabled，再启用 U/Zicsr/Svbare，并按名字启用 F/S/Zicfilp/Zfinx。无新增平台策略，未改冻结输入。no-s=(F,S,Zicfilp,Zfinx)=(1,0,1,0)，no-f-no-s=(0,0,1,0)，s-no-f=(0,1,1,0)，no-cfi=(1,1,0,0)，zfinx=(0,1,1,1)。这五份只运行新增的相应字段测试，不把默认套件中要求 S/U 的历史 reset 测试外推到无 S 配置。

断言失败不能放进普通 `$[test]` 套件中作为成功项，因此用包装器单进程单例检查 `invalid-satp`：RV64 MODE=1、Supervisor 应在 Sail 域断言处退出，并核对输出来源，不能仅凭非零退出码算通过。`valid-satp` 分别检查 S 态 Bare、S 态 Sv39、以及 Machine 下任意 SATP 仍返回 Bare，且没有未捕获模型异常。

### 修改后结果

首轮修改后的 `build/build-green.log` 构建退出 0；10 项配置字段检查及两项 SATP 读取检查通过（`build/green-fields-initial.json`）。首次完整 CTest 退出 8，前六项通过，第七项 SATP 写入测试在第 19 行失败：测试仅做 model_init，而这一步初始化的 misa 只有 MXL，没有启用 S/U，所以支持的 Sv39 写入被正常忽略。这是新增测试的前态遗漏，未归为生产缺陷。

已在测试内保存 misa、显式启用配置已支持的 S/U、结束时恢复；同时无 S 配置跳过此 SATP 测试。四项生产修改没有再变。

| 最终验证 | 实际结果与证据 |
| --- | --- |
| Sail 严格类型检查、生成 C++、编译并链接 unit_tests | **PASS**，退出 0。`TMPDIR="$PWD/build/tmp" cmake --build build --target unit_tests -j 4`，`build/build-green-final.log`；类型检查严格选项与上文 CMake 入口一致。未另跑全套后端。 |
| CTest 默认 RV64 配置 | **PASS**，退出 0。`ctest --test-dir build -R '^unit_tests$' --output-on-failure -V`，`build/ctest-green-final.log`；1 个 CTest 内部 7/7 Sail 测试，包括 4 项新增测试及 3 项既有测试。实际总耗时 0.01 秒。 |
| 重新链接的定向包装器 | **PASS**，退出 0。`python3 build/compile_warl_runner.py`，`build/runner-build-green-final.log`。 |
| 五份合法配置 × FS/SPELP | **PASS**，10/10，均先通过 config_is_valid，退出 0；FS 覆盖四种字段值，PELP 同时检查 MPELP 未被误清。 |
| 默认配置 medeleg、SATP WARL 写入、合法读取/Machine 直通 | **PASS**，3/3，退出 0。所有 12 个 RV64 保留 MODE 的写入均保持 MODE/ASID/PPN 整个旧值；读取检查覆盖 Bare/Sv39 和 Machine 分支。 |
| 保留 MODE 直接注入后的域断言 | **PASS（预期失败测试）**：退出 1，精确输出 `Assertion failed: sys/vmem.sail:217.20-217.21`，不再由包装器报告未捕获模型异常；不是把任意非零退出码算作通过。 |
| 本次改动检查 | `git diff --check` 退出 0；逐字对照基线确认 legalize_satp 函数原文相同。本次有限自审未发现需扩大范围的问题，没有再做全仓 review。 |

后四项定向检查由 `python3 build/run_warl_matrix.py` 统一记录：**14/14**，脚本退出 0；`build/final-results.json` 保存每项实际命令、预期/实际退出码、输出和判定，`build/final-*.log` 为逐项输出。普通成功项为 13 个退出 0，域断言项为 1 个预期退出 1。四种 FS 写值不另拆作 40 个“测试通过”计数。

最终工作树 HEAD/分支仍为原 bddb0d29 / fix/sail-reserved-classify-20261117；5 个已有文件修改、1 个新 Sail 测试文件，均未暂存。构建/测试进程已退出，本轮 scheduler 提交数为 0，无在途计算任务。

## 未验证项与后续确认范围

- 六处 reserved_behavior 的策略/API 分级替换、原始非法编码测试入口、TLB 回写故障传播均未实施，需后续单独确认范围。
- SATP 修改仅覆盖原来的 satpMode_of_bits=None 兜底；已能解码但该配置不支持的 Sv 模式是否还需额外前态约束，未在本轮扩大实现。Bare+非零其它字段的 UNSPECIFIED 域仍只列清单。
- 不重生成 IR，本轮结果不适用于现有冻结 IR 的行为或性能，也不声称 fullsym DAG 已改善。
- 动态回归限定 RV64 默认配置及五份小配置；未单独运行 RV32 配置，也未穷尽所有扩展组合。
- 不运行 isarch/judge/emu；Sail 定向回归只验证本次模型改动，不作为 DUT 差分验证。


后续需单独确认的工作为：是否取消各 Fatal 策略或显式拆分 A/B/C 级 API；香山 PMP/CBIE 的平台合法化选择如何表达；TLB 回写 access-fault 的合法动态可达性与故障传播；H 能力缺口的实现范围。按简报本轮不实施这些项目。IR 重生成及消费新 IR 的 isarch/judge 验证留给后续独立任务，旧冻结实验结论不改署本次 Sail 修改。
