# Codex 任务书 1：testcase 生成迁到 Rust（步骤 0 + L1）

你是实现者，按本任务书做，不自行改方案。表达遵循仓库根 `GPT_SAY.md`：先结论，再数字，再例子；中文。先读：仓库根 `AGENTS.md`、本目录 `plan.md`（背景和范围）、当前工作树里的 `AGENTS.md`（isla 的规则：中文、TDD、`cargo fmt`、禁止 fallback、不过度封装、复用已有抽象）。

## 背景（一句话）

fuzz 主线在 Rust isarch 里，但"样本 → 汇编 → 编译 → 跑 emu → 判定"这一步现在由 Rust 拉起 Python worker（`src/isarch/fuzz/difftest.rs:107` 启动 `tools/fuzz/paging_worker.py`）。用户决定把它迁到 Rust。Python 只作备份，不改、不扩展。本任务只做步骤 0 和 L1。

## 工作位置与权限

- 你的工作树：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-20261112`（分支 `feat/rust-testcase-20261112`，基于 a38c5e02）。**只写这个目录。**
- 只读可读：仓库根其他位置（`../../difftest-xiangshan/` 的 Python 脚本和 `README.md`、`../../agents/`）；历史实验备份 `/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/`（里面 `output/fuzz-step8/` 等有真实 `certified.jsonl` 样本、profile/lock/files 配置；`tools/fuzz/`）。需要时复制小文件进工作树，不整份复制。
- 不碰 `.worktree/` 下其他目录（T1 批量任务正在后台运行）、不改 `scheduler/`、`sail-riscv/`、仓库根文件。
- 不做 git 写操作（不 add/commit/stash/checkout）。
- 日志、输出放工作树内（在 `/data1`），不写 `/home`。

## 资源

- 本机 T1 占用大量核。cargo 用 `CARGO_TARGET_DIR=<工作树>/target`、`-j 16`；首次编译慢，先只编译和运行与本任务相关的测试（`cargo test fuzz::testcase` 一类过滤）。
- emu 并发 ≤ 4；任何求解类命令线程 ≤ 8。
- 停止条件：同一步 30 分钟无进展，或总用时超过 3 小时，停下写报告说明卡在哪。

## 步骤 0：emu 能否从 ELF 数据段装载内存（不改 Rust，先做）

问题：现在 Python 路径用 `li t0,地址; li t1,值; sd t1,0(t0)` 把样本内存逐字写进去（`difftest-xiangshan/paging_replay.py` 的 `paging_assembly`）。isla-testgen（`~/workplace-local/isla-testgen/src/generate_object_cheriot.rs`，只读）则把内存输出成 ELF 数据段，用生成的链接脚本放到指定地址。我们要知道 XiangShan emu 能不能直接装载 ELF 里 0x80100000 以上的数据段。

做法：
1. 找到可用的 emu、NEMU diff so 路径（见 `difftest-xiangshan/README.md`，备份里的 `files.json`/profile，或 `difftest-xiangshan/xiangshan/build/emu`），记下路径与源码提交（应为 a13efc87）。
2. 写一个小探针程序：链接脚本把一个数据段放在如 `0x80200000`、`0x80300008` 等样本地址，里面放已知值；代码读这些地址并与期望值比较，一致走 GOOD trap，不一致走 BAD trap（沿用 `paging_assembly` 末尾的 `.4byte 0x0005006b` 出口方式，参考 `paging_replay.py`）。同时做一个等价的"逐字 li/sd"版本作对照。
3. 用 emu（带 NEMU diff so）各跑一次：数据段版本是否装载成功、结果 GOOD 还是 BAD；记录两种版本的指令数与运行时间（每个版本跑 3 次取中位数，并发 1）。
4. 结论写进 `probe/result.md`（工作树内）：一句话结论；命令；数据表；失败/未测。如果数据段装不上，写明现象（日志原文）和你认为的原因，不要硬凑。

## L1：Rust 里生成汇编、链接脚本并编译

目标：新增 Rust 模块（独立新文件，如 `src/isarch/fuzz/testcase.rs`，在 `mod.rs` 注册），输入内存里的 `Sample`（`isla_lib::executor::samples::Sample`）和平台描述，输出 `program.S`、链接脚本、ELF，并做出口布局静态检查。对应 Python：`paging_replay.py` 的 `platform_case`（构造诱饵内存、期望值）、`instruction_binding`（ld/sd 编码）、`paging_assembly`、`build_case`、`check_exit_layout`。

技术路径（用户已确认）：
- 固定骨架（开头清 CSR、trap handler、出口桩、失败桩）写成 `include_str!` 的汇编骨架文件加少量命名占位符，放 `src/isarch/fuzz/` 下合适的目录；变化部分（寄存器初值、被测指令、期望值、内存）由 Rust 生成。
- 内存与寄存器初值的输出方式：若步骤 0 证明 ELF 数据段可用，用数据段加 Rust 生成的链接脚本；否则用"数据表加循环"写内存（不要逐字 `li`/`sd`）。以步骤 0 的实测为准，并在报告里写明选了哪种。
- 汇编器与链接器命令不要写死，用 `std::process::Command`，编译器路径沿用现有默认 `riscv64-unknown-elf-gcc`，可通过选项覆盖；复用 `options.rs` 里已有的选项写法。
- 实现入口模式 `mprv`（默认）和 `s`（真 S 态入口），两者 `paging_assembly` 里都有。

TDD 与验收：
1. 先写测试。**金标准**：从备份 `output/fuzz-step8/` 里取至少 20 个真实样本（LOAD、STORE 各半，含正常和页异常，尽量覆盖 Sv39 与 Sv48），用 Python 的 `platform_case` + `paging_assembly` 生成"旧汇编"存入测试数据目录（小文件，放工作树的 `tests` 或模块旁的 fixtures 目录），Rust 新实现生成的结果与之在语义上一致：因为内存初始化方式会变，逐字比较不现实，改为比较 ①寄存器初值 ②被测指令编码 ③期望 cause/tval/rd ④最终内存检查集合（地址与期望值）⑤出口符号布局。测试里写清楚比较的是什么。
2. ELF 编译通过，`check_exit_layout` 的检查迁成 Rust 后对这些样本全部通过，并对故意破坏的布局报错（至少两个反例测试）。
3. 对其中 5 个样本，用 emu 跑旧 ELF 和新 ELF，结果分类一致（agree 或同一失败桶）。emu 并发 ≤ 4。
4. `cargo fmt` 后 `cargo fmt --check` 通过，相关测试全过；不留未使用变量；内部不变量违反直接 panic。

需要你先查清并在报告里说明的问题：`platform_case` 为每个 PTE 旁边放"诱饵"槽，需要知道样本里哪些地址是 PTE（Python 靠 `pt_decode.py` 解码页表得到 `entries`）。请查 Rust 的 `Sample` 和已有页表信息（如 `isarch` 的 Sv39/Sv48 目标、`samples.rs`）里能否直接得到 PTE 地址；如果不能，实现最小的页表遍历（只走样本实际读到的 PTE），不要整体迁移 `pt_decode.py`。L3 的三方判定和已知问题规则**不在本任务内**。

## 汇报格式

先一句话结论，再列：步骤 0 的实测结论与数据；L1 完成了什么、选了哪种内存初始化方式及原因；测试清单与结果（命令和通过数）；没做完或有风险的地方；改动文件清单。不要把"实现完成"写成"验证通过"，没测的写"未测"。
