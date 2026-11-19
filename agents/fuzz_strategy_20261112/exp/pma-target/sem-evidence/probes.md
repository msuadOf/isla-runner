# 原子／非对齐访问小探针证据

2026-11-15。对应 [语义报告](../semantics.md)。这是一次性调查探针，不是生产testcase生成器。

## 结论与边界

六个有效程序完成、退出0且到达GOOD TRAP，结果快照完整。第七个程序在第一条非对齐MMIO LD处发生DUT／NEMU异常类别分歧，退出1；后面的SD／LD没有执行。计划中的空洞和DRAM顶界两个程序未运行。**不记整组PASS。**

另有一次准备运行使用 `--no-diff`：程序退出0／GOOD，但该构建没有输出可解析的commit快照，不能作为cause／tval实测。保留 [初次日志](atomic_dram.log) 和 [不完整记录](summary.json)。随后使用既有physmap调查已验证的 `--diff` 日志路径取得下表结果，没有重新构建或修改emu。

## 受测版本与配置

- DUT：`difftest-xiangshan/xiangshan/build/emu`，自报commit `3f20ac89e9, dirty: 0`，编译时间 `Nov 12 2026, 14:34:39`；既有MinimalConfig单核构建。
- 当前源码完整commit：`3f20ac89e9310aa36a4cbc29160bdf6f1a878671`；difftest HEAD `ecdf41e225a93699b9a1141ec4d0fc1ff485b890`，既存本地修改未动。
- 参考：`difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so`；ready-to-run HEAD `4cf9983569432035d41956c65e6a58724b5954be`。本轮没有独立运行NEMU来补填DUT结果。
- 编译器：`riscv64-unknown-elf-gcc (14.2.0+19) 14.2.0`。
- M态、satp=Bare、mstatus=0、mie=0；无分页、无中断、无压缩指令；每个程序独立复位。自带flash复位程序不改。
- 入口跳转至 `0x80010000`；栈在 `0x80040000`，结果区在 `0x80020000`；目标DRAM数据位于 `0x80018000` 附近，不覆盖代码、结果区和栈。
- 不传 `--ram-size`，日志自报 `Using simulated 8386560MB RAM`。单个emu顺序运行，最大12000周期／35秒外限，不走scheduler；全部自有进程已退出。

## 实际结果

`W=0x123456789abcdef1`。原子程序顺序执行LR.D、SC.D、AMOADD.D；普通程序顺序执行LD、SD、fence、LD。陷入处理保存mcause／mtval、mepc加4并返回。目标操作前清空记录，操作后保存到结果数组，最后由12条LD在commit日志中输出快照。

| 程序／地址 | 指令结果 | tval | 退出／耗时 | 直接证据 |
| --- | --- | --- | --- | --- |
| atomic_dram／`0x80018000` | LR成功，SC成功返回0，AMO成功读到SC写入的W | 无异常，记录0 | 0／16.651s | [日志](atomic_dram.diff.log) |
| atomic_mmio／`0x38004000` | LR cause5；SC cause7；AMO cause7 | 三次均 `0x38004000` | 0／3.574s | [日志](atomic_mmio.diff.log) |
| atomic_dram_unaligned／`0x80018001` | LR cause4；SC cause6；AMO cause6 | 三次均 `0x80018001` | 0／13.747s | [日志](atomic_dram_unaligned.diff.log) |
| atomic_mmio_unaligned／`0x38004001` | LR cause4；SC cause6；AMO cause6 | 三次均 `0x38004001` | 0／16.108s | [日志](atomic_mmio_unaligned.diff.log) |
| ls_dram／`0x80018001` | LD／SD／LD均无异常；再读W | 无异常，记录0 | 0／11.603s | [日志](ls_dram.diff.log) |
| ls_dram_cross16／`0x8001800d` | 跨16字节的LD／SD／LD均无异常；再读W | 无异常，记录0 | 0／9.811s | [日志](ls_dram_cross16.diff.log) |
| ls_mmio／`0x38004001` | 第一条LD：DUT cause5，NEMU cause4；随后中止 | 未取得DUT陷入处理后的快照；源码预期是原始地址 | 1／11.915s | [失败日志](ls_mmio.diff.log) |
| ls_hole／`0x39002001` | 未运行 | 未测 | — | 前项分歧后停止 |
| ls_dram_end／`0x7fffffffffd` | 未运行 | 未测 | — | 前项分歧后停止 |

完整的六组12字段快照及第七组空快照见 [结构化记录](diff-summary.json)。原子数组格式为 `[addr, lr_cause, lr_tval, lr_rd, sc_cause, sc_tval, sc_rd, amo_cause, amo_tval, amo_rd, 0, 0]`；普通数组格式为 `[addr, ld_cause, ld_tval, ld_rd, sd_cause, sd_tval, ld2_cause, ld2_tval, ld2_rd, 0, 0, 0]`。异常后的rd保留探针哨兵值，不把它当指令写回结果。

没有新增PBMT=NC／IO、分页跨页、跨PMA边界、向量或Sail／Isla实测；这些结论只由源码支持。普通MMIO SD的cause7也只记源码结论，不把未执行的SD补成实测。

## 失败日志怎样解释

`ls_mmio.diff.log:218` 为：

```text
mcause different ... right = 0x0000000000000004, wrong = 0x0000000000000005
```

`difftest-xiangshan/xiangshan/difftest/src/test/csrc/difftest/refproxy.cpp:233–252` 显示 `right` 是参考模型值，`wrong` 是DUT值。它们是比较器的字段标签，**不是标准正确性裁决**。目标LD的mepc在参考寄存器转储中为 `0x800100bc`，可由 [反汇编现场](ls_mmio.disasm) 核对；不使用分歧消息中的格式化PC作为目标指令地址。

标准允许非对齐设备访问报address-misaligned或access fault；DUT的5和NEMU的4在这里不构成标准违规。它证明此输入需要已知mismatch分类，不能要求每次小探针都GOOD。为了保持调查范围，本轮保存失败后停止，没有修改参考模型、跳过比较或反复尝试。

## 复现命令和源码

源文件现场为 [普通探针](probe-ls.c)、[原子探针](probe-atomic.c)、[链接脚本](probe.ld)。普通探针复用physmap一次性探针；原子探针只替换目标操作为LR.D／SC.D／AMOADD.D，保持同一启动、陷入和快照方法。没有调用历史Python fuzz管线。二进制、日志和C源码作为现场产物保留，不新增长期二进制归档；本Markdown保留处理后的结果。

仓库根目录示例，原子MMIO一项的实际编译／运行形式如下。每项 `ADDR`、探针源和输出前缀按上表替换；日志首行保存该项完整调用。

```sh
riscv64-unknown-elf-gcc -O1 -march=rv64ima_zicsr -mabi=lp64 \
  -mcmodel=medany -mno-relax -ffreestanding -nostdlib -fno-builtin \
  -ffixed-x28 -ffixed-x29 -ffixed-x30 -ffixed-x31 -DADDR=0x38004000UL \
  -T agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/probe.ld \
  agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/probe-atomic.c \
  -o agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/atomic_mmio.elf
riscv64-unknown-elf-objcopy -O binary \
  agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/atomic_mmio.elf \
  agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/atomic_mmio.bin
timeout 35s difftest-xiangshan/xiangshan/build/emu \
  -i agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/atomic_mmio.bin \
  -C 12000 --dump-commit-trace \
  --diff difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so
```

本轮调用用Python `subprocess.run(timeout=35)`约束相同外限；没有后台脱离会话的进程。不是逐条对标准所有输入的穷举验收。
