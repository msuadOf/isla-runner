# 简报：T3 testcase 生成与差分执行候选的统一审查，并移植到 isarch 最新（sol high，2026-11-28）

## 背景

- T3 把“样本 → 汇编 → 编译 → 跑 emu → 三方判定”整条链从 Python 迁到 Rust isarch（[方案](plan.md)、[状态](status.md)）。
- 候选在 `.worktree/isla-testcase-20261112`（分支 `feat/rust-testcase-20261112`，基于 `a38c5e02`，落后 isarch 407 个提交），**未提交**：改动 `src/isarch/fuzz/{difftest.rs,io.rs,mod.rs,options.rs,oracle.rs}`、`src/isarch_main.rs` 等，新增 `src/isarch/fuzz/testcase.rs`、`testcase/`、`difftest/`、`tests/difftest_fixtures/`、`tests/testcase_fixtures/`。L1（Rust 生成汇编与 ELF）、L2／L3（启动 emu 与三方判定）已实现，本机与 4090 各 10 份实机对照通过（[L2／L3 交付](../../.worktree/isla-testcase-20261112/agents/rust_testcase_20261112/report-codex-l2l3.md)）。随机填值见 `brief-codex-randfill*.md`，先核对它是否已在该工作树里实现。
- fuzz 主线只在 Rust isarch 内；Python 脚本只作历史参考。

## 步骤

1. **先保全**：在原工作树把全部未提交改动按功能拆成几个中文提交（L1、L2／L3、随机填值、测试夹具、文档），不丢任何文件；日志类文件（`codex-*.log`、`probe/`）不提交。
2. **审查**（只针对这些改动，一次收集尽可能多的问题）：正确性（汇编与链接脚本、ELF 数据段装载、寄存器与内存初值、emu 启动参数与超时、三方判定逻辑与 mismatch 过滤）、错误处理是否违反“禁止 fallback”、与 Isla 通用性要求（PTE／MMU／CSR 等限制做成配置，不硬编码）、可读性。审查结论写进报告，发现的问题在同一轮直接修复。
3. **移植**：从 isarch 最新开新工作树 `.worktree/isla-testcase-port-20261128`、分支 `feat/rust-testcase-port-20261128`，把上述提交 cherry-pick 或重放到 isarch 上，解决冲突（isarch 之后的 fuzz／executor 改动以 isarch 为准）。
4. **验证**：`cargo test`（相关测试；已知 `i128_to_i64` 一项基点即失败，可跳过并注明）、`cargo fmt`、`cargo build --release`；用 `tests/testcase_fixtures/`、`tests/difftest_fixtures/` 跑定向测试；再交 scheduler 跑本机 5 份、4090 5 份实机对照（emu 用 `difftest-xiangshan/xiangshan/build/emu`，远端用自带 glibc 的 emu 包），与原工作树结果一致即可，不扩大规模。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；私有分支可提交。
- 不加环境变量配置（开关用 TOML 或 CLI flag）；不改 Sail 模型。
- 香山构建一律 `EMU_THREADS=4`、`-j16`、clang；本任务不需要重新构建 emu。
- 长任务交 scheduler（`remote-run` 技能），优先 4090，不指定 preston；不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。不要过度测试；单步 30 分钟无进展停下汇报。

## 汇报

`agents/rust_testcase_20261112/report-review-port.md`：先结论（能否合入 isarch），再审查问题清单（问题、位置、修复）、移植冲突处理、测试与实机对照结果、提交号。
