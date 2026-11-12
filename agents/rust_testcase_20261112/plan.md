# T3 testcase 生成与差分执行迁到 Rust：方案（草案）

日期：2026-11-12。状态：用户已决定迁（"管线太长，迁到 Rust"），具体步骤待实施前最后确认。本文只有调研，没有改实现。术语：corpus / corpus entry / mutant（见 AGENTS.md）。

## 1. 为什么迁

fuzz 主线在 Rust isarch 内，但差分这一步仍是：Rust 把每个样本写成 `certified.jsonl` → 拉起 `python3 isla/tools/fuzz/paging_worker.py` → Python 读 JSON、解码页表、拼汇编、gcc、跑 emu 和 NEMU、解析日志、判三方 → 写 `result.json` → Rust 读回。依据：`isla/src/isarch/fuzz/difftest.rs:107`、`options.rs:105`。

问题：管线长；每个样本一次 Python 进程和两次文件往返；批跑、多访问序列、取值随机化都要改这一段；Python 侧还依赖 `difftest-xiangshan/paging_replay.py`、`paging_fuzz.py` 和 `pt_decode.py`，默认路径指向 `.worktree/replay-p0` 等易失目录。

## 2. 现状：Python worker 实际做的事（要迁的范围）

| 层 | 内容 | 来源 | 规模 |
| --- | --- | --- | --- |
| L1 汇编与构建 | `platform_case`（校验、补诱饵内存）→ `paging_assembly`（拼汇编）→ gcc → `check_exit_layout`（静态检查出口布局） | `paging_replay.py` | 约 200 行 |
| L2 运行与分类 | 启 emu（带 NEMU 作 diff so）、超时与进程组清理、`classify_log` | `paging_replay.py` `run_probe`；`paging_worker.py` | 约 150 行 |
| L3 观察与三方判定 | `observe_run`（解析 NEMU trace、判 Isla/XS/NEMU 谁一致）、`MismatchTable`、`KNOWN_MISMATCH_RULES` | `paging_fuzz.py` | 约 200 行，另依赖 `pt_decode.py`（686 行）解码页表信息 |

先迁 L1+L2，再迁 L3。L3 依赖的页表解码，要先查清哪些信息 Rust 的 `Sample` 里已有（Isla 是裁决，期望 cause/tval/rd 可直接取自样本后态），再决定是否还需要解码器。

## 3. 参考：isla-testgen 怎么做（已读 `~/workplace-local/isla-testgen/src/generate_object_cheriot.rs`）

**它没有模板文件和占位符替换**，写法是：

- Rust 里 `writeln!(asm_file, "...")` 逐行输出；固定的启动、检查、出口代码是写死的字符串，变化部分用 `format!` 拼。
- **初始内存和寄存器值不用 `li`/`sd` 写进代码**，而是输出成数据：每个内存区域一个段（`.section .dataN` 加 `.byte`/`.dword`，全零压成 `.zero`），再由 Rust 生成的链接脚本（`.ld`，`SECTIONS { 段名 起始地址 : {...} }`）把每个段放到样本指定的地址；寄存器初值放在 `initial_cap_values` 数据表里，开头用 `clc`/`ld` 逐个读入。
- 期望值也放成数据表（`check_dataN` 与 `final_cap_values`），结尾用循环逐字节比较。
- 汇编器、链接器命令来自配置文件，`std::process::Command` 调用。

可以借鉴的：Rust 里分段写汇编的结构、数据段加生成链接脚本的内存布置、数据表加循环的检查。我们已有的固定骨架（开头、trap handler、出口桩）适合做成 `include_str!` 的骨架文本加少量命名占位符，也就是你说的模板做法，页表和寄存器值仍由 Rust 输出为数据。

## 4. 要先验证的前提（步骤 0，用一个小探针）

当前 Python 路径是用 `li t0,地址; li t1,值; sd` 把每个内存字写进去，没有用 ELF 数据段。原因不明（也许是 emu 对 ELF 装载有限制，Python 代码里有"ELF 只能在 0x80000000–0x80100000 的代码窗口"的自检）。若改成数据段，需要先确认：XiangShan emu 能否从 ELF 把数据装到样本地址（0x80100000 以上，页表等所在）；若不能，仍用代码写内存，但改成数据表加循环，仍比逐字 `li` 紧凑。

## 5. 步骤（TDD，实现交给 Codex 在独立 `.worktree/` 里做）

1. 步骤 0：上面的 ELF 装载探针（不改 Rust，只验证 emu 行为），同时测当前"逐字 li/sd"的指令数与运行时间占比。
2. L1：新增 Rust 模块（放在 `isla/src/isarch/fuzz/` 下独立文件，不堆进 `difftest.rs`），输入内存里的 `Sample`，输出 `program.S`、链接脚本和 ELF。**金标准测试**：对同一批真实样本，新生成的汇编与 `paging_assembly` 输出在语义上一致（逐字比较或指令级比较），出口布局检查同样通过。
3. L2：Rust 直接启动 emu，沿用现有 `difftest.rs` 的进程组、超时与取消清理，去掉 Python worker 这一层；`classify_log` 迁成 Rust。
4. L3：三方判定与已知问题规则迁成 Rust；页表解码按第 2 节结论取舍。
5. 去掉 `certified.jsonl` 往返和 Python 启动开销后，重测每例服务时间，作为批跑（X1，约 3×）的新基线，再做批跑。
6. 取值随机化（独立小项，见 `agents/fuzz_strategy_20261112/status.md`）：初始 corpus 导出时给不受约束的数据字段随机取值；变异时给数据字段固定被选概率。

## 6. 约束与风险

- 本机和 T1 共享，emu 并发 ≤ 4；不碰 `.worktree/` 里 T1 的运行目录。
- 改 `isla/` 要遵循 `isla/AGENTS.md`：中文、TDD、`cargo fmt`、禁止 fallback。
- L3 的已知问题规则（R-XS-001 等）迁移后行为必须一致，用同一批历史结果回归。
- 旧 Python 保留为备份，不删除、不扩展。
