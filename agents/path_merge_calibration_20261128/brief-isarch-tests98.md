# 简报：重构 isarch 相关测试（sol high，2026-12-03）

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-isarch-tests98-20261203`，分支 `test/isarch-tests98-20261203`，基于 isarch `76efeff7`（已建好）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。
  - 构建产物、临时文件、日志放工作树内（`CARGO_TARGET_DIR=<工作树>/target`，`TMPDIR=<工作树>/.tmp`）。
  - 长时间的 isarch 运行交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `it98-` 开头）。
- **总时长上限**：5 小时。

## 背景

isarch 相关测试分散在三处，长期没有统一的入口和门槛，失效和失败积累了很久没人发现：

1. **`test/isarch/` 的脚本**：
   - `test_isarch.sh` 递归跑 `cli/` 下的 shell 脚本。
   - `cli/solve-state/test_isarch_cli_solve-state.sh` 用 27 个 `ISLA_RISCV_*` 环境变量控制行为（如 `ISLA_RISCV_ASSUME_PMP_OFF`、`ISLA_RISCV_BUILTIN_PMP_CHECK`），但 Rust 代码里已经没有任何地方读它们，测试实际已失效。默认 IR 是仓库根的 `rv64d.ir`，配置是 `configs/riscv64_difftest.toml`。
   - 另有 `cli/list-instructions`（期望文件对比）、`misaligned_access/runner.rs`（`Cargo.toml` 第 31 行登记为测试目标）、`fixtures/encdec_guard.{ir,toml}`。
2. **`isla/tests/*.rs` 集成测试**：6 个文件 38 项，用 isla-lib 执行器和 isarch 的 `install_seq_memory` 测执行语义。此前不在合入门槛里；`seq_constrained_diamond_must_preserve_values` 目前失败，另一会话 `seq-diamond96` 正在修。
3. **`src/isarch/` 内嵌单测**：共 342 项。`exec.rs` 6,235 行，第 3,319 行起约 2,900 行是测试；`target.rs` 46 项。建 Symtab/SharedState 的样板在 exec.rs（32 处）、target.rs（28 处）和集成测试里重复。

12-03 起合入门槛已加上 `cargo test -p isla --release`（见公共规则）。

## 要做的

1. **盘点**：先交一份表，写到 `codex-out/inventory-isarch-tests98.md`。逐项列出每个测试文件或脚本：
   - 测什么；
   - 现在能不能跑、过不过（实际运行一次）；
   - 依赖什么输入（IR、配置、环境变量、外部路径）；
   - 和路径合并矩阵（`test/path-merge`）、isla-lib 单测有没有重复。
2. **处理失效测试**：
   - **重写**：测的行为仍然有价值的，用当前配置写法重写（TOML 配置或 CLI 参数，不用环境变量）。
   - **删除**：已被别处覆盖、或测的是已删除的功能的，在报告里写明依据（文件:行号、覆盖它的测试名）。
   - 不靠 `#[ignore]` 绕过。
3. **整理结构**：
   - 把 `exec.rs`、`target.rs` 等大文件的内嵌测试按主题拆到子模块（例如 `exec/tests/<主题>.rs`）。
   - 重复的样板抽成共享的测试夹具函数，只在测试代码里用。
   - 测试名、文件名按功能命名，不带计划编号。
   - 只做搬移和去重，不改被测代码的行为；断言内容不减弱。
4. **统一入口**：
   - 加一个 `make test-isarch` 目标，跑 isla crate 全部测试（单测、集成测试、misaligned runner）以及仍保留的 CLI 脚本。
   - 需要 IR 的测试，用仓库内的小夹具；必须用大 IR 的，就显式传入路径，缺输入时报错退出，不要静默跳过。
   - 总时长控制在几分钟内，跑大 IR 的长测试单独放一个目标。
5. **边界**：
   - 不要改 `isla/tests/wide_operands_and_memory.rs` 里的 `seq_constrained_diamond_must_preserve_values`，它由 `seq-diamond96` 处理；搬移这个文件时保持该测试原样，冲突由 Claude 合并时解决。
   - 不动 `test/path-merge/` 和 `test/property/`。

## 验收

- `make test-isarch` 全过，`seq_constrained_diamond` 那一项允许仍失败。
- `cargo test -p isla-lib --release` 全过。
- 重构前后测试总数对得上：搬移的逐项对应，删除的逐项列出理由。
- 一个主题一个提交，`类型(英文模块): 中文描述`，正文写前后对比。

## 报告

写到 `codex-out/result-isarch-tests98.md`，中文，先写结论：
- 删了哪些、重写了哪些、搬了哪些；
- 新入口怎么用、要跑多久。

单步 30 分钟没有进展就停下汇报。
