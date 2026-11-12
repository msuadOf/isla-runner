# Codex 任务书 2：求解时对自由变量填随机值（Isla 导出样本）

你是实现者，按本任务书做，不自行改方案。中文，先结论再数字（见仓库根 `GPT_SAY.md`）。先读：仓库根 `AGENTS.md`、当前工作树 `AGENTS.md`（isla 规则：中文、TDD、`cargo fmt`、禁止 fallback、不过度封装、复用已有抽象、新代码放合适的文件）。术语：corpus / corpus entry / mutant。

## 背景

导出的样本里没有约束的值大多是 0：Isla 导出时要求 Z3 做"补全模型"（`set_complete_model(true)`，见 `isla-lib/src/executor/samples.rs:287`、`:600`，`isla-lib/src/smt.rs:1927` 的 `get_val` 强制补全），Z3 对没有出现在模型里的变量取默认值 0。仿真里没写过的内存也是 0，于是"读错地址、写错数据"这类 CPU 错误和期望值（0）一样，看不出来。STORE 的数据尤其严重：初始 corpus 里 609/609 是 0，变异后仍约 98% 是 0（数据来自上一轮实验，见 `agents/fuzz_strategy_20261112/exp/x4/result.md`，只读）。

## 目标与技术路径（用户已确认）

1. **没有约束的变量**：不补全时 Z3 返回 `ModelVal::Arbitrary`（`smt.rs` 约 2073–2080）。这类变量在 Isla 里填随机值，不动 Z3 的参数。
2. **有约束但解不唯一的变量**：用变异器里现成的"逐位随机偏好加可行性检查"（`isla-lib/src/executor/sample_mutation.rs` 约 436–505）。要**复用**这段逻辑：把它抽成两处共用的函数，不要复制一份。
3. **随机种子**：用 `src/isarch/fuzz/mod.rs` 的 `random_stream(seed, scenario, sample_id)`（每个样本一个独立流），保证同一个种子产生同样的样本。
4. 填值必须保持一致性：被选的随机值要作为偏好断言加进求解器并判可行，可行才保留；后态按最终前态重新求值，不能前态随机了而后态还是旧值。

## 范围

- 工作树：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-randfill-20261112`（分支 `feat/random-fill-20261112`，基于 a38c5e02）。**只写这个目录。**
- 新增一个选项（如 `--samples-random-seed N`），不传时行为和现在完全一致（保证现有测试与金标准不变）；fuzz campaign 默认把它的 `random_seed` 传进去。具体命名与接线遵循 `options.rs`、`src/isarch/samples.rs` 现有写法。
- 覆盖：寄存器前态（含 STORE 的数据寄存器）、前态内存字节。不改变守卫类的判定，不改变类内唯一性认证（`--check-samples`）。
- 不改：别的 `.worktree/`（T1 正在后台运行，绝不碰）、`scheduler/`、`sail-riscv/`、仓库根。不做 git 写操作。输出放工作树内（在 `/data1`），不写 `/home`。

## 步骤与验收（TDD）

1. 先写测试：① 一个最小测试确认"补全模型下无约束的位向量为 0、不补全返回 `Arbitrary`"（这是我们的推断，需要实测证实；若不成立如实报告）；② 同一种子两次填值完全相同、不同种子不同；③ 填值后的样本仍满足路径约束，后态与前态一致。
2. 实现并让测试通过；`cargo fmt --check` 通过；相关 `cargo test --lib` 全过；不留未使用变量；内部不变量违反直接 panic。
3. 真实验证：选用现有 fuzz 用的 IR 与场景配置（`src/isarch/fuzz/` 的测试与 `agents/path_merge_call_support/fuzz-step8.md` 记录了命令；备份 `/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/` 可只读使用），对 Sv39 LOAD 和 Sv39 STORE 各导出初始 corpus（class_cap=1）：关闭与打开随机填值各一份，报告：(a) 非零数据寄存器、非零内存字节的占比；(b) 打开后用 Isla 的 `--check-samples`/judge 重新确认，接纳率（期望 100%，否则列出原因）；(c) 同一种子两次导出逐字节一致。找不到所需的 IR 或配置就停下写明缺什么。
4. 资源：cargo `-j 16`、`CARGO_TARGET_DIR=<工作树>/target`；求解线程 ≤ 8；**磁盘紧张（/data1 仅剩约 170GB），本任务新增占用不得超过 40GB**，超过就停下报告。停止条件：同一步 30 分钟无进展，或总用时超过 3 小时。

## 汇报

先一句话结论，再列：步骤 3 的三组数据（表格）；改动文件清单；测试清单与结果；没做或有风险的地方（不要把"实现完成"写成"验证通过"，没测的写"未测"）。把最终报告也写到工作树的 `agents/rust_testcase_20261112/report-codex-randfill.md`。
