# Codex 任务书 6：testcase 差分执行迁到 Rust（L2、L3）

中文汇报，先结论再数字（见仓库根 `GPT_SAY.md`）。遵循 `isla/AGENTS.md`（TDD、中文、`cargo fmt`、禁止 fallback、不过度封装、复用已有抽象、新代码放合适的文件、不留未使用变量）。**必须做完并写出报告才能结束回合；不要以提醒或计划结束回合**（XiangShan 仓库的 AI 使用提醒用户已知晓）。你常因流断开中途失败：**每完成一个阶段，把进展追加写到 `agents/rust_testcase_20261112/l2l3-progress.md`（工作树内）并保持工作树可编译**，下一个会话可接着做。你有完整权限和网络。

## 背景

fuzz 主线要全在 Rust isarch 内（见仓库根 `AGENTS.md` 的“fuzz 主线只在 Rust isarch 内”）。现在差分一步由 Rust（`src/isarch/fuzz/difftest.rs:107`）拉起 Python worker（`tools/fuzz/paging_worker.py`，它调用 `difftest-xiangshan/paging_replay.py`、`paging_fuzz.py` 与 `pt_decode.py`），再读 `result.json`。方案见 `agents/rust_testcase_20261112/plan.md`；L1（Rust 生成汇编、链接脚本并编译）已完成并通过测试，在本工作树：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-20261112`（分支 `feat/rust-testcase-20261112`，**有未提交的 L1 改动，保留并在其上继续**；L1 的实施报告 `agents/rust_testcase_20261112/report-codex-1.md`）。步骤 0 结论：高地址不能由 ELF 装载，内存与寄存器初值用数据表加循环（L1 已按此实现）。

## 目标

**L2**：Rust 直接启动 emu，去掉 Python worker 这一层：
- 构建 ELF 用 L1 模块；运行 emu（带 NEMU 作 diff so，命令形如 `emu -i program.elf --diff <so> -C 100000`），沿用 `difftest.rs` 已有的进程组、超时、取消与清理（子进程树清理、`PR_SET_PDEATHSIG`、子收割者等）；
- 把 `paging_replay.py` 的 `classify_log`（日志分类：GOOD/BAD TRAP、ABORT、limit、framework-abort 等）与 `run_probe` 迁成 Rust；
- **emu 运行位置可配置**：本机，或通过 ssh 在远端节点运行（因为用户要求把高负载实验放到其他机器）。远端运行包（emu、NEMU so、自带 glibc）已部署：本机 `/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/emu-baseline-bundle-3f20ac89e-20261112/`，远端 `public-4090server` 与 `baiyifan@192.168.103.89`（preston）的 `~/isla-runner/emu-bundle-3f20ac89e/`，用其中的 `run-emu.sh <emu 参数>` 运行；远端没有 riscv 交叉编译器，ELF 只能本机构建。设计一个小的“emu 宿主”抽象（本机/ssh 两种实现、每宿主并发上限、取回日志和产物），选项放 `options.rs` 并沿用其现有写法。另一个会话可能正在写 Python 侧的远程 emu 包装脚本（`difftest-xiangshan/remote-emu/`），只作参考，不依赖。

**L3**：三方判定与已知问题规则迁到 Rust：
- `paging_fuzz.py` 的 `observe_run`（解析 NEMU trace，判 Isla/XS/NEMU 谁与谁一致）、`MismatchTable`、`KNOWN_MISMATCH_RULES`（目前只有 R-XS-001，对应 `xs_leaf_ppn_af_over_permission_pf`，注意 R-XS-001 已在修复版 emu 上不再触发，但规则要原样迁移以便对旧 emu 的历史结果回归）；
- Python 靠 `pt_decode.py` 得到页表条目；Rust 已有 `RiscvPte` 与 L1 的最小页表遍历，**优先复用**，只迁移判定需要的信息，不整体迁移 `pt_decode.py`。
- 观察器需要的 NEMU trace（`native-nemu-trace.jsonl`，worker 通过 `PAYLOAD_PC`、`EXIT_LOW`、`EXIT_HIGH`、`XIANGSHAN_DIFF_SO` 等环境变量让 NEMU so 产生）要弄清并在 Rust 里复现同样的调用方式。

接入：`difftest.rs` 的执行器新增“Rust 原生”后端，作为默认；Python worker 后端保留为备份选项，不删除。

## 验收（TDD）

1. 先写测试。**金标准**：对备份里的历史结果（`/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/fuzz-step7|8/**/difftest/input-*/`，含 `result.json`、`difftest.log.gz`、`native-nemu-trace.jsonl`、`case.json`），Rust 的日志分类与三方判定要与旧 `result.json` 的 `bucket`、`agree`、`isla_cause`/`xs_cause`/`nemu_cause`、`isla_consistent_side`、`mismatch.known_rule` 一致；至少覆盖 200 个样本，含 agree、R-XS-001 命中、超时/取消等各类（如备份里有）。不一致的要逐例分析原因，不能掩盖。
2. 实机对照：用**修复版 emu**（`/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/emu`，NEMU so 同目录 `ready-to-run/riscv64-nemu-interpreter-so`）跑 30 个样本，Rust 原生后端与 Python 后端的分类结果必须一致；其中至少 10 个强制走远端宿主验证远程运行结果与本机一致。
3. 取消与清理测试沿用 `difftest.rs` 现有测试（取消时不遗留 emu 进程）。
4. `cargo fmt --check` 通过，相关 `cargo test --lib` 全过。

## 范围与资源

- 只改本工作树，不改别的 `.worktree/`（T1 的运行目录和 `scheduler/` 绝不碰）。不做 git 写操作（Claude 负责提交）。
- cargo 用 `CARGO_TARGET_DIR=<工作树>/target`、`-j 16`；Z3 链接与运行用的 rpath 设置见 L1 报告。emu 并发本机 ≤ 4，远端遵守：`public-4090server` ≤ 16、preston ≤ 6。磁盘紧张（`/data1` 约 140GB），新增占用 ≤ 20GB。
- 停止条件：同一步 30 分钟无进展，或总用时超过 6 小时。

## 汇报

先一句话结论，再列：L2、L3 各完成了什么；金标准对照结果（一致数/不一致数及原因）；实机对照结果；远程宿主验证结果；改动文件清单；没做或有风险的地方（不要把“实现完成”写成“验证通过”）。报告写到 `agents/rust_testcase_20261112/report-codex-l2l3.md`（工作树内）。
