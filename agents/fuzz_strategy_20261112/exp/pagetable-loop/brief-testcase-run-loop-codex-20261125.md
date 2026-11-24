# 实施简报：Rust testcase 的本地 emu / DiffTest 运行入口

这是授权的 RISC-V 处理器模型回归与差分测试工程，不涉及安全攻防。上一阶段的导出与编译提交已在 `feat/rust-testcase-loop-20261124@5cf0d111`。本阶段的核心目标是让同一 Rust isarch 内的已导出 testcase 送入仓库已有的 XiangShan emu，并取得每例的统一出口与 DiffTest 结果；不得再次把“仅生成和交叉编译”写成完成。

## 工作树、范围与已有输入

- 只在 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-loop-20261124` 的现有分支工作；先检查提交 `5cf0d111` 及工作树状态。允许修改该工作树的 `src/isarch/fuzz/`、`src/isarch_main.rs`、相关 Rust 测试；不修改 `tools/fuzz/*.py`、`difftest-xiangshan/` 下 Python 或 shell、XiangShan/NEMU 源码、其他 worktree。
- 结果只写根仓 `agents/fuzz_strategy_20261112/exp/pagetable-loop/result-testcase-loop.md` 与同目录 `status.md`；不要改 `STATUS.md`、`specs/TODOs.md`、`docs/RESULTS.md`，它们有其他未提交修改。
- 已导出的真实短测在本工作树 `output-testcase-loop/actual-load/`、`actual-store/`，每个各 3 个 `program.elf`；其输入/导出证据在 `output-testcase-loop/smoke/`。先复核这些目录和 `summary.json`，不要重建 XiangShan。
- 只读参考：根仓 `difftest-xiangshan/README.md`、`run-local-xiangshan.sh`、`run.sh`，以及 `difftest-xiangshan/emu-baseline-a13efc877-20261112/`、`emu-baseline-bundle-3f20ac89e-20261112/` 中现有可执行 emu 与匹配 NEMU SO。命令形态是 `emu -i program.elf --diff riscv64-nemu-interpreter-so -C <cycles>`；不要调用或扩展 Python pipeline。

## 既有 Rust 抽象，必须复用

- 导出路径：`src/isarch/fuzz/testcase/export.rs`，`testcase.rs::{Generated,Built,build_program,check_exit_layout}`，`testcase/sample.rs`。现有导出应保留原 PTE、CSR、初始化字、汇编/链接脚本与确定性编译行为。
- 已有硬件观察路径：`src/isarch/fuzz/ablation.rs::Runtime`，`src/isarch/fuzz/ablation/emu.rs::{probe,run}`，以及 `classify::classify_log`、`observe::finish_result`。必要时只将现有函数/类型的可见性收窄地提升到 `pub(in crate::isarch::fuzz)`；不要复制 emu 命令、超时循环、日志分类或 DiffTest 判断逻辑。
- `Runtime::read` 已能解析/规范化现有消融 runtime（loader、library_path、emu、unpatched、nemu、observer、compiler、platform、timeout_seconds 等）；运行入口必须吃这一格式，而不是新写一套路径硬编码。

## 所需设计与实现细节

1. 在 CLI 增加 `--fuzz-mode run-testcase`（或等价、明确的 Rust 子模式），只接受 `fuzz` 子命令、既有测试用例目录、新输出目录和现有完整 runtime JSON。新增选项命名遵循现有 `--fuzz-*` 风格，例如 `--fuzz-testcase-dir`。输出目录仍必须新建。`--help` 写可执行命令。
2. 让导出器在每个成功 case 目录写入可反序列化的原始 `sample.json`，并在 metadata/summary 中列出该文件。不得删除现有产物或破坏此前确定性；补相应 golden 文件清单测试。
3. runner 对每个已导出 case：读取 `sample.json`、`program.elf`、`symbols.txt` 和运行配置；用同一 `Platform` 重新生成 `Generated` 只作一致性/观察所需对象，**实际传给 emu 的必须是该 case 目录已有的 `program.elf`**，不重新编译/不替换 ELF。解析既有符号并先用 `check_exit_layout` 做静态核对。缺文件、样本/生成不一致、符号缺失、平台不符均生成单 case 的结构化基础设施失败结果，不能静默跳过或重新导出。
4. 运行时复用既有 `emu::probe`（或从它提取的一份共享、无行为变化的底层函数）：现有 loader、`--diff`、NEMU SO、超时、进程组清理、stdout/stderr、GOODTRAP/失败出口分类与 native trace 判断必须保持。每例在 `--out/case-.../fixed/` 落已有日志和 `result.json`，汇总 `run-summary.json` 与 JSONL。结果至少有 case、sample_id、ELF 路径、emu command、退出码/超时、是否到统一 good exit、DiffTest 一致/差异/基础设施失败、分类 bucket、日志路径。
5. 默认只运行修复/当前 emu，避免双倍耗时；如果 runtime 含 `unpatched`，仅在 `--fuzz-testcase-baseline` 显式开启时运行作对照。绝不能把 emu 进程启动/崩溃/超时称作无差异。
6. TDD：先写纯 Rust fixture 测试，至少覆盖 CLI 解析；已导出 case 的缺 ELF/符号时结构化失败；已导出 sample/PTE 改动导致的一致性拒绝；成功路径将实际 ELF 路径传给共享运行调用（用现有可控 mock/抽取命令构造测试，不能需要真实 emu）。已有 export 测试必须保持通过。不得新引入 Python 测试路径。

## 实测与资源规则

1. 先用现有基线 emu 和其同目录匹配 NEMU SO，针对 `actual-load/`、`actual-store/` 各 3 例跑新 Rust runner。每 case 程序先用 `-C 100000` 或已有 probe 值，外限 35 秒；`-T 32`。总共 6 例先串行或低并发，输出放工作树 `output-testcase-loop/run-<timestamp>/`。
2. 若任一例因启动/环境立即失败，停在该短档，收集二进制存在性、动态库依赖、实际命令、stdout/stderr 与退出码；不重建香山、不反复换路径猜测。若短档正常但到不了出口，最多把单 case 提到程序 2 分钟、外限 130 秒；仍不行即停止该例并报告。
3. 若本机确需超过 35 秒，使用 `scripts/codex_supervisor.py` 同目录的 `run_detached.py` 登记，并在本回合 `wait` 到 `exit.json`；绝不使用 `&`、`nohup`、`setsid`。节点优先 4090，禁止 preston；任何 scheduler 项写 `-T 32`、程序限时和外限。
4. 实测完成后更新报告结论第一句，逐例表列 LOAD/STORE、case、编译状态、emu 到统一出口、DiffTest 结果、时间、日志；有差异写最小 ELF/命令与初步归因。环境阻塞则开头写 0（未验证）和准确阻塞项。

## 验收与交付

- 局部 Rust 测试、`cargo fmt`、`cargo fmt --check`、`git diff --check`；不要全库长回归。
- 代码/验证完成后由你不要做 Git 写操作；主 agent 会复核并提交。最终汇报先结论，再列实际 6 例结果、测试和限制。没有用户提问环节，遇到设计细节按最保守可回退方案决定并记录。
