# Codex 任务书 2（修订版）：用 Z3 的 `sat.phase=random` 让导出样本的取值随机

这份取代 `brief-codex-randfill.md`。用户已决定：**用 Z3 参数 `sat.phase=random`（方法一），舍弃"逐位随机偏好加可行性检查"（方法二，开销太大）**。你上一轮（已被取消）按方法二做了不少改动，现在要纠正方向。中文，先结论再数字（见仓库根 `GPT_SAY.md`）。规则同上一份任务书：当前工作树 `AGENTS.md`（中文、TDD、`cargo fmt`、禁止 fallback、不过度封装、复用已有抽象）。术语：corpus / corpus entry / mutant。

## 先处理上一轮的半成品

工作树 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-randfill-20261112`（分支 `feat/random-fill-20261112`）里有未提交改动（`git diff --stat`：`merge_enumeration.rs`、`merge_parallel.rs`、`sample_mutation.rs`、`samples.rs`、`region_merge_tests.rs`、`src/isarch/exec.rs`、`src/isarch/samples.rs`、`src/isarch_main.rs`，新文件 `isla-lib/src/executor/sample_random.rs`）。先读 `git diff`，逐文件判断：
- **要撤回**：方法二相关——把 `sample_mutation.rs` 里的逐位偏好逻辑抽成共用函数的重构，以及为它加的断言、事件重放改动。允许你对自己的未提交改动用 `git checkout -- <文件>` 撤回（这个工作树只有你在写）。变异器 `sample_mutation.rs` 最终应与基线（a38c5e02）相比没有行为改变。
- **可保留**：选项接线（`--samples-random-seed` 一类）、种子派生、测试脚手架，只要它们对方法一仍然有用。保留的部分要说明理由。

## 目标与技术路径

1. **有约束的变量**：在**导出样本用的求解器**上设 Z3 参数 `sat.phase=random` 加 `sat.random_seed=<种子>`。已在 Z3 5.4.0 命令行实测：tactic `qfaufbv` 下这组参数让 `x > 5` 的 x 在不同种子得到 `0x3e0c69738de05c96`、`0x16af1ac38fed84cc` 等随机合法值，而默认总是最小值 6；`smt.phase_selection` 在 `qfaufbv` 下无效；种子参数是 `sat.random_seed`（Isla 目前设的是不带前缀的 `seed`/`random_seed`，见 `isla-lib/src/smt.rs` 的 `configure_tastic`、`Solver::new_with_symbol_namer`）。你要查清通过 C API（`Z3_solver_set_params`）设置它的正确写法（参数名是否带 `sat.` 前缀、`phase` 是 symbol 参数需用 `Z3_params_set_symbol`），并沿用 `configure_tastic` 的做法**按实际加载的 Z3 探测参数是否存在**，不存在直接 panic，不做 fallback。
2. **只作用于导出样本的求解器**，不得改变符号执行阶段任何求解器的行为（T1 的 2 小时预算依赖它们）。样本导出时代表模型的获取路径见 `isla/agents/path_merge_call_support/enumeration.md` 约 583 行：`merge_enumeration.rs` 为每个类新建独立 `Context` 与 `Solver::new_seeded(..., 0)`，重放事件后查 Sat 并缓存模型。把"随机相位"做成该求解器的一个显式构造选项，普通路径行为不变。
3. **完全无约束的变量**：Z3 补全模型时总给 0，任何参数都改不了。这类变量不出现在断言里，读非补全模型得到 `ModelVal::Arbitrary`（`smt.rs` 约 2073–2080）。对它们由 Isla 填随机值：取值来自 `random_stream(seed, scenario, sample_id)`（`src/isarch/fuzz/mod.rs`），填完把"变量 = 值"作为断言一次性加入并做**一次**最终 `check_sat` 确认可行；不可行属于内部不变量被破坏，直接 panic。**不得逐位、逐组反复询问求解器。**
4. 随机种子：同一种子导出的样本必须逐字节一致。
5. 选项：新增一个选项（如 `--samples-random-seed N`），不传时行为与现在完全一致（保证现有测试与金标准不变）。fuzz campaign 默认把自己的 `random_seed` 传入。

## 范围与资源

- 只写这个工作树。不碰别的 `.worktree/`（T1 正在运行）、`scheduler/`、`sail-riscv/`、仓库根。除上面允许的撤回外不做 git 写操作。输出放工作树内（`/data1`），不写 `/home`。
- cargo `-j 16`、`CARGO_TARGET_DIR=<工作树>/target`；求解线程 ≤ 8；**磁盘紧张，新增占用不得超过 40GB**；同一步 30 分钟无进展或总用时超过 3 小时就停下报告。

## 验收（TDD）

1. 先写测试：① 同一种子两次导出完全一致、不同种子不同；② 打开随机相位后样本仍满足路径约束、后态与前态一致，并通过 judge（`--check-samples`）；③ 对一个小的自建公式（如 `x > 5`、`y` 低 8 位固定、`u` 无约束），断言 x 随种子变化、`u` 由 Isla 填值；④ 不传选项时输出与基线字节一致。
2. `cargo fmt --check` 通过，相关 `cargo test --lib` 全过，不留未使用变量。
3. 真实验证：沿用你上一轮已找到的 IR/场景配置，对 Sv39 LOAD、Sv39 STORE 各导出初始 corpus（class_cap=1），关闭与打开各一份，报告：
   (a) 非零数据寄存器与非零内存字节的占比、STORE 数据寄存器的零位占比；
   (b) 打开后 judge 接纳率（期望 100%，否则列原因）；
   (c) 同一种子两次导出逐字节一致；
   (d) **开销**：导出同样数量 corpus entry 的耗时，打开与关闭的比值（用户最关心开销）；
   (e) **剩余缺口**：打开后仍为 0 的位有多少，主要来自哪类变量（完全无约束被 Isla 填了没有、被约束变量里未约束的高位等），如实写，不要掩盖。
4. 汇报：先一句话结论，再列数据表、改动文件清单、测试清单、没做或有风险的地方。把最终报告写到工作树的 `agents/rust_testcase_20261112/report-codex-randfill.md`。
