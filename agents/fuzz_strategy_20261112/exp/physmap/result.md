# 当前香山 emu／NEMU 物理地址分布实测（2026-11-15）

**当前两边共同可作为普通 RAM 使用的范围是 `[0x80000000, 0x80000000000)`，容量 8190GiB（8TiB 减去低端 2GiB）。`0x90000000` 合理，没有越过实际模拟 RAM。** 17 个 DRAM 主探针全部正常读写；另 4 个探针在 `cbo.flush` 后仍读回原写入值，包括绝对地址 1TiB 和 DRAM 最后一个字。256MiB 外地址与对应低地址能保留不同数据，排除了“256MiB 循环别名”的解释。顶界及其以上受测地址，两边都是 load cause=5、store cause=7。这是当前 emu 模拟平台的结论，不代表实体板卡安装了这么多 DDR。

**PMA 放行的设备区不能当作 RAM。** 受测空洞在 DUT 上往往正常返回 0、写入无效果，独立 NEMU 则报 access fault；flash 写入在 DUT 上被忽略，在独立 NEMU 中直接触发宿主断言。43 个主程序虽然全部 GOOD TRAP，但其中 19 个程序的三个目标访存全部标记 `(S)`，即跳过比较。不能把这些 GOOD 当成设备行为一致。

**T1 的 DRAM PMA 值应保留；低端第一段需要纠正。** 当前香山源码的 `[0,0x10000000)` 是 RW、不可执行、不可缓存，而非原调查表／T1 所写的全禁。建议修改这段 PMA 属性，DRAM 继续 `base=0x80000000, size=0x7ff80000000, attr="ram"`。设备副作用和空洞行为无法靠 PMA 表对齐，须在 testcase 范围和判定规则中单独处理。本次只给建议，没有改配置。

**CLINT 不是通用内存：** DUT 的 8 字节 MSIP 写入只保存相应 hart 的 bit0；mtimecmp 可以完整读回；mtime 是只读运行时钟，写入被忽略。NEMU 的 MSIP 会保存整个 64 位字、mtime 可写，Sail 也允许写 mtime。当前 difftest 对这些访存全部 skip。普通 LOAD／STORE 的三方精确值比较应先排除 CLINT；设备专项测试可纳入，但需要独立设备判定。

## 方法与受测版本

本机顺序运行，emu 单例、默认线程设置，不传 `--ram-size`，不走 scheduler。M 态、satp=Bare，MPRV／中断关闭，每个地址独立复位。每个程序依次执行 8 字节 LD、SD、fence、LD，统一写入 **W=`0x123456789abcdef1`**；陷入处理记录 mcause／mtval，将 mepc 加 4 后续跑。探针无压缩指令。入口跳到 `0x80010000`，所以测试 `0x80000000` 只覆盖已执行的启动跳转，不覆盖当前代码。结果区与栈分别在 `0x80020000`、`0x80040000` 附近。

- DUT：当前 `difftest-xiangshan/xiangshan/build/emu`，启动自报 `3f20ac89e9, dirty: 0`，编译时间 Nov 12 2026 14:34:39；MinimalConfig 单核，使用既有修复版构建，没有重新构建。
- XiangShan 源码：`3f20ac89e9310aa36a4cbc29160bdf6f1a878671`；difftest `ecdf41e225a93699b9a1141ec4d0fc1ff485b890`，既有 `verilator.mk` 四行改动保留。
- NEMU：当前 `ready-to-run/riscv64-nemu-interpreter-so`；ready-to-run `4cf9983569432035d41956c65e6a58724b5954be`，ELF Build ID `aa235b4ec5ce7ae2c5201c8040c9b659774f73e6`。独立进程通过该 so 的 difftest API 执行相同 flash 复位程序，再读取结果内存，没有借 DUT skip 结果代填 NEMU。
- NEMU 源码：bundled 提交说明的短 SHA `513786c4`，GitHub 解析为 `513786c4efec658cea72116b839d00550777698e`。说明中长 SHA 无法解析，见 [源码来源](raw/nemu-source/README.md)。动态结论始终针对实际 so；没有宣称二进制全部源码已逐字认证。
- Sail-RISC-V `12ce9bba40a8ff186738a91fe26f50fde13108c9`；Isla 主目录 `78a2f132e9e8406c1dc80d3e1b7c84295fe0a5df`。对照当前 `isla/configs/riscv64_xiangshan_fullsym.toml`，未运行 Isla、未改 Sail／IR／任何生产代码，未进入 T1 或其他工作树。
- 启动前资源：128 CPU、可用内存约184GiB、无 swap，机器已有较高负载。每次 emu 最多12000周期／50秒外限。最终43个主探针及4个补测全部完成，无 DUT 超时。独立 NEMU 41/43完成，两个 flash STORE 触发宿主断言，记为 ABORT。

版本／资源见 [provenance](raw/provenance.txt)。一次性探针：[probe.c](raw/probe.c)、[链接脚本](raw/probe.ld)；执行入口：[run.py](raw/run.py)、[独立 NEMU](raw/nemu_probe.py)、[刷新补测](raw/retention.py)。这些 Python 只编译、启动和读日志，不调用、不开发历史 Python fuzz 管线。

复现入口（仓库根运行，顺序运行 emu）：

```sh
python3 agents/fuzz_strategy_20261112/exp/physmap/raw/run.py
python3 agents/fuzz_strategy_20261112/exp/physmap/raw/retention.py
```

`run.py` 保留 summary 已有地址；完整重跑应先在新的证据目录运行。每个 `.diff.log` 顶部有具体命令，末尾有退出码／耗时。独立 NEMU 最终采用 `*.nemu-final.log`：初期探针省略 flash 初始化，异常后进入 PC=0；修正为相同启动代码后，全43地址独立重跑。早期六个 DUT 日志未排空最后一项结果快照，读回值从同次目标 LD 的提交日志提取，没有拿 NEMU 值补 DUT。原日志保留，这些探针问题不算硬件挂死。

## 逐地址实测

`AF5/7` 表示初读／写／再读依次为 cause **5／7／5**，三次 mtval 都等于本行地址；`OK→X` 表示三次都正常（记录的 cause/tval 均为0），最终读回 X；W 表示读回等于写入。检查表示目标访存无 skip（异常通过陷入流程比较），跳过表示三条目标访存实际均带 `(S)`。所有主程序都到达 GOOD TRAP。

Sail 列是当前 T1、同为 M/Bare 且 PMP 不阻挡、同一对齐宽度下的源码推断，未逐地址跑 Isla。T1 的特权级／PMP 本身是符号值，不能声称所有初态都得到该结果。“RAM后端”表示 PMA 放行后走符号内存，不代表真的有设备。

| 物理地址 | DUT：初读；状态／读回 | 独立NEMU：初读；状态／读回 | difftest | 当前Sail/T1预期 | 证据 |
| --- | --- | --- | --- | --- | --- |
| `0x80000000` | `0x1006f`；OK→W | `0x1006f`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_base.diff.log)／[NEMU](raw/dram_base.nemu-final.log) |
| `0x80fffff8` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_16m_-8.diff.log)／[NEMU](raw/dram_16m_-8.nemu-final.log) |
| `0x81000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_16m_+0.diff.log)／[NEMU](raw/dram_16m_+0.nemu-final.log) |
| `0x81000008` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_16m_+8.diff.log)／[NEMU](raw/dram_16m_+8.nemu-final.log) |
| `0x83fffff8` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_64m_-8.diff.log)／[NEMU](raw/dram_64m_-8.nemu-final.log) |
| `0x84000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_64m_+0.diff.log)／[NEMU](raw/dram_64m_+0.nemu-final.log) |
| `0x84000008` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_64m_+8.diff.log)／[NEMU](raw/dram_64m_+8.nemu-final.log) |
| `0x8ffffff8` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_256m_-8.diff.log)／[NEMU](raw/dram_256m_-8.nemu-final.log) |
| `0x90000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_256m_+0.diff.log)／[NEMU](raw/dram_256m_+0.nemu-final.log) |
| `0x90000008` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_256m_+8.diff.log)／[NEMU](raw/dram_256m_+8.nemu-final.log) |
| `0xa0000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_20000000.diff.log)／[NEMU](raw/dram_offset_20000000.nemu-final.log) |
| `0xc0000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_40000000.diff.log)／[NEMU](raw/dram_offset_40000000.nemu-final.log) |
| `0x100000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_80000000.diff.log)／[NEMU](raw/dram_offset_80000000.nemu-final.log) |
| `0x180000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_100000000.diff.log)／[NEMU](raw/dram_offset_100000000.nemu-final.log) |
| `0x480000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_400000000.diff.log)／[NEMU](raw/dram_offset_400000000.nemu-final.log) |
| `0x10080000000` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_offset_10000000000.diff.log)／[NEMU](raw/dram_offset_10000000000.nemu-final.log) |
| `0x7fffffffff8` | `0x0`；OK→W | `0x0`；OK→W | GOOD／检查 | RAM后端→W | [DUT](raw/dram_last.diff.log)／[NEMU](raw/dram_last.nemu-final.log) |
| `0x80000000000` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/pma_end.diff.log)／[NEMU](raw/pma_end.nemu-final.log) |
| `0x80000000008` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/pma_end_plus8.diff.log)／[NEMU](raw/pma_end_plus8.nemu-final.log) |
| `0xfffffffffff8` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/pa48_last.diff.log)／[NEMU](raw/pa48_last.nemu-final.log) |
| `0x1000000000000` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/pa48_end.diff.log)／[NEMU](raw/pa48_end.nemu-final.log) |
| `0x1000000000008` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/pa48_plus8.diff.log)／[NEMU](raw/pa48_plus8.nemu-final.log) |
| `0x0` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | AF5/7 | [DUT](raw/io_0.diff.log)／[NEMU](raw/io_0.nemu-final.log) |
| `0x8` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | AF5/7 | [DUT](raw/io_8.diff.log)／[NEMU](raw/io_8.nemu-final.log) |
| `0x2000000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | AF5/7 | [DUT](raw/io_2000000.diff.log)／[NEMU](raw/io_2000000.nemu-final.log) |
| `0xffffff8` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | AF5/7 | [DUT](raw/io_ffffff8.diff.log)／[NEMU](raw/io_ffffff8.nemu-final.log) |
| `0x10000000` | `0x10029b74446073`；OK→`0x10029b74446073` | 初读 `0x10029b74446073` 正常；SD宿主ABORT；再读未执行 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_10000000.diff.log)／[NEMU](raw/io_10000000.nemu-final.log) |
| `0x10001000` | `0x0`；OK→`0x0` | 初读 `0x0` 正常；SD宿主ABORT；再读未执行 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_10001000.diff.log)／[NEMU](raw/io_10001000.nemu-final.log) |
| `0x1ffffff8` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_1ffffff8.diff.log)／[NEMU](raw/io_1ffffff8.nemu-final.log) |
| `0x20000000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_20000000.diff.log)／[NEMU](raw/io_20000000.nemu-final.log) |
| `0x28000000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_28000000.diff.log)／[NEMU](raw/io_28000000.nemu-final.log) |
| `0x30000000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_30000000.diff.log)／[NEMU](raw/io_30000000.nemu-final.log) |
| `0x38000000` | `0x0`；OK→`0x1` | `0x0`；OK→W | GOOD／跳过 | MSIP→1 | [DUT](raw/io_38000000.diff.log)／[NEMU](raw/io_38000000.nemu-final.log) |
| `0x38004000` | `0xffffffffffffffff`；OK→W | `0x0`；OK→W | GOOD／跳过 | mtimecmp→W | [DUT](raw/io_38004000.diff.log)／[NEMU](raw/io_38004000.nemu-final.log) |
| `0x3800bff8` | `0x15`；OK→`0x17` | `0x0`；OK→W | GOOD／跳过 | mtime可写，时钟另推进 | [DUT](raw/io_3800bff8.diff.log)／[NEMU](raw/io_3800bff8.nemu-final.log) |
| `0x3800c000` | `0x0`；OK→`0x0` | `0x0`；OK→W | GOOD／跳过 | 未实现偏移：AF5/7 | [DUT](raw/io_3800c000.diff.log)／[NEMU](raw/io_3800c000.nemu-final.log) |
| `0x38020000` | AF5/7 | AF5/7 | GOOD／检查 | RAM后端→W | [DUT](raw/io_38020000.diff.log)／[NEMU](raw/io_38020000.nemu-final.log) |
| `0x38021000` | `0x0`；OK→`0x183c5c7898bcdcf9` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_38021000.diff.log)／[NEMU](raw/io_38021000.nemu-final.log) |
| `0x39002000` | AF5/7 | AF5/7 | GOOD／检查 | AF5/7 | [DUT](raw/io_39002000.diff.log)／[NEMU](raw/io_39002000.nemu-final.log) |
| `0x3a000000` | `0x0`；OK→W | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_3a000000.diff.log)／[NEMU](raw/io_3a000000.nemu-final.log) |
| `0x3a001000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_3a001000.diff.log)／[NEMU](raw/io_3a001000.nemu-final.log) |
| `0x50000000` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_50000000.diff.log)／[NEMU](raw/io_50000000.nemu-final.log) |
| `0x7ffffff8` | `0x0`；OK→`0x0` | AF5/7 | GOOD／跳过 | RAM后端→W | [DUT](raw/io_7ffffff8.diff.log)／[NEMU](raw/io_7ffffff8.nemu-final.log) |

共43地址：17个DRAM、7个双方一致的异常地址、19个MMIO skip地址。NEMU的41个完整结果中，24个与DUT的初读及异常／读回完全相同，17个存在差异；另两个flash STORE宿主ABORT。[完整字段](raw/summary.json)保留每次cause、tval、读回与目标指令PC／skip。读异常后的 `0xdeadbeefdeadbeef` 是探针哨兵值，不是内存数据。

16／64／256MiB三点分别为DRAM基址加大小后减8、恰界、加8；其他容量主矩阵也按DRAM基址偏移计，补测另含绝对地址1TiB。

### 刷新与地址独立性补测

正常写／读之后执行 `cbo.flush`、fence，再LD。以下两边都正常，CBO的cause／tval均为0，均GOOD TRAP。

| 地址 | 即时读回 DUT／NEMU | 刷新后 DUT／NEMU | 额外检查 | 证据 |
| --- | --- | --- | --- | --- |
| `0x80018000` | W／W | W／W | — | [DUT](raw/retain_low.diff.log)／[NEMU](raw/retain_low.nemu.log) |
| `0x90018000` | W／W | W／W | 低地址 `0x80018000` 仍为 `0xfedcba9876543210`，与高地址不同 | [DUT](raw/retain_256m_alias.diff.log)／[NEMU](raw/retain_256m_alias.nemu.log) |
| `0x10000000000` | W／W | W／W | — | [DUT](raw/retain_1t.diff.log)／[NEMU](raw/retain_1t.nemu.log) |
| `0x7fffffffff8` | W／W | W／W | — | [DUT](raw/retain_last.diff.log)／[NEMU](raw/retain_last.nemu.log) |


## 源码核对

以下路径均相对仓库根；`X` 表示 `difftest-xiangshan/xiangshan`。下载的 NEMU 文件在本目录 `raw/nemu-source/`，行号对应所标版本。

| 要核对的事实 | 源码位置与含义 |
| --- | --- |
| 当前 emu 的真实默认容量 | `difftest-xiangshan/xiangshan/difftest/config/config.h:40–48` 为 KMHV3 定义 `DEFAULT_EMU_RAM_SIZE=0x7ff80000000`，基址 `0x80000000`；`X/src/test/csrc/common/ram.h:29` 的256MiB只是 `#ifndef` 后备值。启动日志实际为 `Using simulated 8386560MB RAM`，与前者一致。 |
| emu 如何存数据 | `X/difftest/src/test/csrc/common/ram.cpp:286–299` 用连续虚拟地址 `mmap(MAP_NORESERVE)`，按需占用宿主物理页，不是预先占满8190GiB，也不是用户态稀疏映射表。映射失败会尝试128MiB；本轮没有触发。 |
| RAM 越界行为 | 同文件 `:375–403`：read在开启 PMEM_CHECK 时越界返回0，否则按大小取模；write越界打印错误并丢弃。CPU前端PMA仍可先阻止请求，不能拿后端取模逻辑推断CPU越界访问成功。顶界探针实际先报5／7。 |
| RTL 对接与地址范围 | `X/src/test/scala/top/SimTop.scala:120–126` 将 `debugOpts.SimMemSize` 交给 AXI4MemorySlave；`X/src/main/scala/xiangshan/Parameters.scala:611` 默认8190GiB；`X/device/AXI4Memory.scala:172–175` 算字索引；`X/system/SoC.scala:57–61` 定义48位地址及 DRAM／PMA上界。 |
| SimMMIO 空洞 | `X/src/test/scala/top/SimMMIO.scala:72–98` 从低2GiB减去所有设备，剩余接 AXI4Error；`X/utility/src/main/scala/utility/AXI4Utils/AXI4Error.scala:59–62,82–84` 读回0、读／写响应均 DECERR。当前受测空洞最终仍正常退休，说明不能仅从错误设备名推出CPU必有access fault。本轮没有进一步定位错误响应在整条总线／提交链上的最终处理，不据此认定某个RTL模块有bug。 |
| flash | `X/src/main/scala/device/AXI4Flash.scala:33–40` 只有读路径，地址偏移取低位；`X/difftest/src/test/csrc/common/flash.cpp:31–45` 对实际1MiB flash越界读打印警告并回0。`[0x10000000,0x20000000)` 总线窗口不等于整段独立可写存储，可能出现别名和越界零值。 |
| 低地址 PMA 修订 | `X/system/SoC.scala:71–73` 的 TOR entry `0x10000000` 明确 `w=true,r=true,x=false`；按 `X/xiangshan/backend/fu/NewCSR/CSRPMA.scala:81–82` 的反转顺序，覆盖 `[0,0x10000000)`。此前表将这一段写成全禁是分析错误，本轮源码与低地址正常退休共同纠正。 |
| NEMU容量及普通RAM | `raw/nemu-source/configs/riscv64-xs-ref_defconfig:166–179`：MBASE=`0x80000000`、MSIZE=`0x7ff80000000`、USE_MMAP、低2GiB MMIO空间；`src/memory/paddr.c:32,227–245` 按 MEMORY_SIZE mmap；`include/memory/paddr.h:52–62` 判断实际pmem范围。实际 so 导出 MEMORY_SIZE 也为该值。 |
| NEMU越界／无设备 | `raw/nemu-source/src/memory/paddr.c:278–300` 先查PMP/PMA，`:381–417,573–614` 仅pmem或真实设备允许读写，未挂设备或范围外产生access fault；`src/device/io/mmio.c:38–72` 区分MMIO地址空间和实际设备。 |
| NEMU flash异常 | `raw/nemu-source/src/device/flash.c:30–32` 明确 `Assert(!is_write)`；受测两个flash地址初读正常，SD宿主断言退出，不是架构cause7。 |
| DUT CLINT | `X/src/main/scala/device/TIMER.scala:33–41,119–137`：MSIP每hart仅bit0可写，mtimecmp完整64位，mtime用 `RegField.r`；`:92` 初始mtimecmp为全1。 |
| NEMU CLINT | `raw/nemu-source/src/isa/riscv64/clint.c:49–63`：映射一整段64KiB普通设备缓冲区，mtime写回调用set_mtime。实际 so 的MSIP／未实现偏移均能保存完整W，mtimecmp复位值也与DUT不同。 |
| difftest skip | `X/src/main/scala/xiangshan/backend/Bundles.scala:1456–1461` 为 MMIO／NCIO／性能计数器置skip；`X/difftest/src/test/csrc/difftest/checkers/instructions.cpp:152–158` 调skip_one，不执行普通参考指令；`X/refproxy.h:299–319` 推进参考PC并复制DUT目的寄存器。所有19个跳过地址均由实际提交日志的 `(S)` 确认。 |
| Sail 的权限及设备分发 | `sail-riscv/model/sys/pma.sail:108–124` 要求整个访问落在一个PMA区间；`model/sys/mem.sail:75–105,171–205,264–273` 先PMP/PMA，再只对已实现MMIO特殊处理；`model/sys/platform.sail:333–345` 主要识别CLINT／HTIF，其余PMA放行地址走RAM后端。 |
| Sail CLINT差异 | `sail-riscv/model/sys/platform.sail:73–135,142–189`：MSIP保留bit0、mtimecmp可写、mtime也可写，未实现偏移access fault。`:205` 的tick_clock还会推进时钟；不能以写后数值相等作为mtime判定。 |

## Sail 配置建议及 testcase 的含义

T1 当前文件没有 `plat_ram_base`／`plat_ram_size`，也没有 `[[memory_regions]]` 的RAM窗口；本次权限地图的实际入口是 `pma_regions`。旧 `riscv64_difftest.toml:84–85` 的64MiB参数不能套到T1，更不能拿它裁剪当前模拟器的RAM。`clint_enabled=false` 只取消 Isla 默认CLINT零区域；T1 的 `plat_clint_base=0x38000000`、`plat_clint_size=0x10000` 仍让 Sail CLINT 生效。

建议的硬件 PMA 九段如下，均左闭右开。**只有第一段与当前T1不同**；这张表描述权限，不承诺设备语义一致。

| base | size | 属性 |
| --- | --- | --- |
| `0x0` | `0x10000000` | mmio，RW，X=false |
| `0x10000000` | `0x10000000` | mmio，RWX |
| `0x20000000` | `0x18020000` | mmio，RW，X=false |
| `0x38020000` | `0x1000` | mmio，RWX（debug访问还受额外限制） |
| `0x38021000` | `0xfe1000` | mmio，RW，X=false |
| `0x39002000` | `0xffe000` | hole |
| `0x3a000000` | `0x46000000` | mmio，RW，X=false |
| `0x80000000` | `0x7ff80000000` | ram，RWX，可缓存，`misaligned="no_fault"` |
| `0x80000000000` | `0xf80000000000` | hole，至2^48 |

第一段的具体建议（替换原段，不与它重叠追加）：

```toml
[[pma_regions]]
name = "xiangshan_0"
base = "0x0000000000000000"
size = "0x0000000010000000"
attr = "mmio"
executable = false
misaligned = "no_fault"
```

**不能用“把全部MMIO改成hole”实现完整硬件对齐。** 当前DUT对许多空洞正常回0、对flash写入忽略，对CLINT和PLL也有正常设备行为；把这些地址全改成hole会凭空增加DUT没有的异常。反过来，只保留mmio属性，Sail又会对大部分地址当普通RAM，允许保存任意字节。PMA没有“写入丢弃”“时钟只读但写不报错”“MSIP按位保留”等表达能力。NEMU与DUT在这些区域也确实不同，所以不存在一份仅改PMA就让三方完整一致的表。Sail的PMA不支持独立atomic属性也是既有限制；本轮未扩展AMO测试。

对 Rust isarch 的 testcase 生成／判定，建议按以下范围处理，不开发Python主线：

1. **普通成功访存和页表存储：** 完整访问范围须在 `[0x80000000,0x80000000000)`；8字节对齐起始地址上限为 `0x7fffffffff8`。页表每个PTE和最终物理访问都要检查；还要避开当前程序、栈、结果区及其他有意保留内存。不要因为物理地址大于 `0x90000000` 就过滤，也不要使用256MiB上界。
2. **PMA异常：** 不能把DRAM以外全过滤掉而丢失异常覆盖。本轮 `[0x39002000,0x3a000000)`、DRAM上界及48位边界探针双方异常一致，可作为该版本的异常测试依据；`0x38020000` 也受测一致，但debug区有独立规则，不等同于普通空洞。对齐、宽度、跨边界、PMP与页表阶段仍按实际样本语义重新确认，本轮仅验证M/Bare对齐LD／SD。
3. **低2GiB设备和空洞：** 在普通三方精确值比较中单独过滤／标记为设备范围；即使判定器看到emu GOOD，也须确认目标指令没有skip。不得把这里的任意前态字节通过ELF或初始化SD当普通RAM设置，更不能据此判定模型生成器算错。
4. **CLINT专项：** 可以纳入设备测试，但需要明确的DUT检查：MSIP核对有效bit，mtimecmp写读按64位比较，mtime在写入后保持运行时钟而非W，保留偏移按当前设备实测处理。所有中断保持关闭，测试中断递送另立条件。NEMU结果只记录，不拿其MMIO缓冲区语义替代DUT。Sail目前能直接精确复用的主要是MSIP bit0和mtimecmp的已初始化值读写；mtime写语义、时钟精确数值、保留偏移均需特殊处理，不能标成现有三方差分PASS。

本轮未改任何生产配置／源码、未提交，所有自有emu／NEMU进程已回收。历史README的8TiB顶界在当前版本得到重新验证；原平台调查的低地址“全禁”结论被本轮纠正，旧报告保留其原适用说明。
