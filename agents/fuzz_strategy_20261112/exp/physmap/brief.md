# 香山真实物理内存分布核对：哪些物理地址真能访问、行为是什么（emu 与 NEMU 与 Sail 配置对照）

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`、`agents/pathmerge_remote_20261110/xiangshan-platform-params.md`（尤其 PMA 九段、CLINT、SimMMIO 错误设备）、`difftest-xiangshan/README.md`（"emu 实测有效 RAM 顶界 0x80000000000"的说法，是旧 Python 管线时期的历史结论，需要在当前 emu 上重新验证，别直接信）、`agents/rust_testcase_20261112/status.md`。中文，先结论后细节，白话。

## 背景（用户的担忧）
全符号化后，页表 PTE 的物理页号是符号，求解器可以选任意物理地址。用户希望求解出的物理地址要符合香山的真实物理内存分布——如果真实可用内存只是 0x80000000 起的一小段，那么求解出一个落在更远处的地址（例如 0x90000000）就不合理。T1 的基础配置按 PMA 把 DRAM 写成 `[0x80000000, 0x80000000000)`（8TiB，RWX、可缓存、支持原子），而 emu 的默认 RAM 大小是 256MiB（`DEFAULT_EMU_RAM_SIZE`），NEMU 参考模型也有自己的 pmem 大小。**PMA 允许不等于那个地址一定接了真实内存**（SimMMIO 对未映射地址另接错误设备）。需要实测，不靠推断。

## 任务（只做调查，不改任何生产代码；不提交）
1. 用**当前**修复版 emu（`difftest-xiangshan/xiangshan/build/emu`）和当前 NEMU（`ready-to-run` 的 so）实测。为避免页表干扰，用 M 态、satp=Bare 的最小裸机程序，对一系列物理地址各做一次 8 字节 load 和一次 8 字节 store（store 后再 load 读回）：
   - DRAM 内：0x80000000 起的 16MiB、64MiB、256MiB 边界前后、512MiB、1GiB、2GiB、4GiB、16GiB、1TiB、`0x7fffffffff8`（8TiB 前一个字）、`0x80000000000`（PMA 上界）、2^48 上界附近；
   - 非 DRAM：`[0,0x10000000)`（PMA 全禁）、`0x10000000`（含复位 PC 附近）、`0x2xxxxxxx`、CLINT `0x38000000`（msip 偏移 0、mtimecmp 0x4000、mtime 0xbff8）、`0x38020000`、`0x39002000`（全禁区间）、`0x3a000000`、以及未映射空洞。
   对每个地址记录：emu（DUT）的结果（正常、access fault 及 cause/tval、挂死/超时）、读回值是否等于写入值（判断是否真有存储）、NEMU 参考的结果，以及 difftest 是否判定一致/跳过。每个地址一个独立小程序或同一程序顺序试探（出异常时靠 M 态陷入处理续跑），自行选最稳妥的方式；用 Rust L1 或手写汇编均可，但**不要开发/扩展 Python 管线**，一次性辅助脚本可以。
2. 读源码确认：emu 的 RAM 模型（大小、稀疏与否、越界行为）、SimMMIO 对未映射地址的处理、NEMU 的 CONFIG_MSIZE/pmem 与越界处理，给出文件与行号。
3. 对照 Sail：用 T1 基础配置 `isla/configs/riscv64_xiangshan_fullsym.toml` 的 pma_regions/ram 参数，说明 Sail 模型对上述各地址的预期（可读配置推断，必要时用 Isla 对单地址小 clause 求解/judge 验证少量几个）。
4. 结论要回答：(a) DUT 与 NEMU 实际可访问且有存储的物理地址范围是什么？（b) 哪些地址 PMA 放行但实际没有存储/会出错，Sail 的 PMA 表要怎样写才与硬件一致（建议 pma_regions 的具体取值）？(c) CLINT 区间 DUT/NEMU 的实际行为，difftest 怎样处理（skip 机制），LOAD/STORE 访问 CLINT 能否纳入测试、怎样判定？(d) 对 testcase 生成的含义：求解出的物理地址落在哪些范围需要过滤或特殊处理。

## 运行与边界
本机直接跑（连接不稳；一次一个，emu 单例 -T 默认即可，同时最多 2 个）；不走 scheduler；不留脱离进程；不改 Sail、IR、isla 源码、emu/NEMU 源码；不动 T1 目录、其他工作树；不提交；失败/未测如实标注，不过度测试。

## 交付
`exp/physmap/result.md`：顶部白话结论（真实可访问内存范围、与 PMA 表的差异、建议的 Sail 配置取值、CLINT 行为），然后逐地址实测表（证据放 `exp/physmap/raw/`）；在 `agents/fuzz_strategy_20261112/status.md` 局部追加摘要。
