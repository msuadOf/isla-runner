# 简报：惰性作用域守卫复用修复——按 review 修改测试后集成（sol high，2026-11-30）

## 背景

提交 `256e098e`（`perf(smt): 复用惰性作用域的重复布尔条件`）位于分支 `perf/clint-load18-atomic-20261129`，父提交是 `f41ed31b`。它在 `check_sat_with_strategy` 的延迟分支里加了一个廉价预筛（`smt.rs:4185-4193`）：若目标的否定与活动惰性作用域中某个已保存守卫的 AST 完全相同，就直接判为 Unsat。用户已决定合入主线。

Opus review 的结论是**核心改动可靠，修改测试后合入**，要求如下：

1. **必须改**：`isla-lib/src/smt/dedup/tests.rs:70` 的新测试直接调用了 `RegionOptions { lazy_z3_scope: true, .. }.configure()`。它写的是进程级 OnceLock（`config/region_options.rs:70-73`），会污染同进程的其他测试，或者让它们 panic。按项目惯例改成在子进程里运行，写法照同一文件 `dedup/tests.rs:395` 起的模式：用环境变量加 `current_exe()` 重新启动自身。
2. **补测试**：
   - commit 之后不再命中（现在只测了 rollback）；
   - 嵌套臂：外层守卫靠 `rev()` 遍历才能命中；
   - `with_transaction_condition`（`transaction.rs:472/494`）这个压栈点；
   - `lazy_z3_scope=false` 时结果保持为符号值（同样要放在子进程里）；
   - 关闭 `finite_domain_enumeration`，或用断言把命中来源钉死在新分支上。
3. **可选**：把这几行抽成 `transaction.rs` 里的小函数（例如 `active_lazy_guard_refutes(exp)`），因为该模块拥有 `transaction_condition_scopes`，抽出后 `check_sat_with_strategy` 更好读。若抽，单独说明理由；不抽也可以。

生产逻辑的语义不变，不扩展到非延迟路径。

## 步骤

1. 用 git worktree 建 `.worktree/isla-loadres-merge28-20261130`，分支 `perf/loadres-merge28-20261130`，基于 isarch 最新（`79d97c83` 或之后）。cherry-pick `256e098e`，然后修改测试。实现与测试合成**一个**功能提交。
2. 提交说明写准确，例如 `perf(smt): 延迟布尔证明先比对活动惰性作用域守卫的原生否定`。正文写清三点：
   - 只在开启惰性作用域时生效；
   - 只认目标的否定与某个已保存守卫 AST 完全相同的情形；
   - 生命周期沿用作用域栈。

   不写计划编号和任务名。
3. 回归：
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`），完整跑一次，确认没有因全局配置引起的顺序相关失败；
   - 从上层跑 `make -C isla test-path-merge`，输出放 `output/loadres-merge28-20261130/`，逐格与 isarch 一致；Sail 编译 30 秒外限导致的个别 FAIL 用定向重跑确认；
   - `cargo fmt`。
4. 交付一条能从 isarch 最新头快进的分支，不要 merge；由 Claude 用 `--no-ff` 合入。

## 规则

- 不复制源码；不改 isarch、STATUS.md、子模块指针；不 push。只写本任务报告。
- 不加开关、白名单、环境变量。子进程测试使用的环境变量属于现有测试惯例，不算配置开关。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-loadres-merge28.md`，中文：先写结论（分支头、测试改了什么、矩阵结果），再写证据位置。
