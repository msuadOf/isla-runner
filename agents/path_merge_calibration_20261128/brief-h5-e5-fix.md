# 简报：修 H5 长跑超时与 E5 长跑 SymbolicAssertion（sol high）

工作树：`.worktree/isla-h5-e5-fix-20261128`，分支 `perf/h5-e5-fix-20261128`，基点 isarch `a2cecf68`。依据 [诊断报告](result-h5-e5-diagnose.md)（两例都由 `defer_exit_check` 单独复现）。方案已由 Claude 定，按下面三项实现，各自独立提交。

## A. 有限域布尔判定收集比较对象时穿过 `Ite`

`isla-lib/src/smt/finite_domain.rs` 约 291 行 `comparison_subjects` 只遍历比较、否定、合取、析取，遇到顶层 `Ite` 不下钻，导致 H5 回边条件 `¬Fⱼ`（`Fⱼ = ite(Pⱼ, true, Fⱼ₋₁)`）从未对循环索引 `i` 计算有限域，而 `compute_finite_domain(i)` 在第 4 次回边起就是 `Known([])`。

- 让 `comparison_subjects` 同时遍历 `Ite` 的条件与两个分支（迭代实现，不递归，表达式可能很深）。只改“收集哪些对象去算域”，判定逻辑不变；先读 `finite_domain.rs` 约 478 行有限域布尔入口，确认收集到的对象如何被使用，保证加入 `Ite` 分支里的比较不会改变已有判定的正确性（例如分支里的比较只在对应条件下成立，要按入口现有对子表达式的处理方式求值，不能把分支比较当成无条件事实）。
- 单测：H5 形状的 `Ite` 链在第 4 次回边被判为不可达；以及一个 `Ite` 分支里的比较不能被误当成全局事实的反例。

## B. 延后模式下，判不了的循环回边当场检查

`executor.rs` 约 2748 行 `run_loop_inner` 在 `@154` 这类循环条件上调用 `feasible` → `region_merge.rs` 约 295 行 → `smt/dedup.rs` 约 39 行 `check_sat_with_for_branch`：延后且结构／有限域都没证伪时只计数并返回 `None`，被当作可行。对**循环回边（重新进入循环体）**这一种情况，改为当场用统一求解入口做一次可行性检查（复用即时模式下同一位置的检查方式，不另写求解路径）；普通前向分支仍按现有延后策略。理由：回边不检查会让延后模式在循环上不终止。

- 先找清楚“这次分支是回边”的现有判别依据（`execute_loop_region`／`run_loop_inner` 里已有循环、回边或重访的概念，约 749 行“循环重访”），复用它，不新造标记。
- 单测：延后模式下，一个只有 SMT 才能证明边界的循环（有限域判不了）在真实上界处停止展开。

## C. 延后模式下的符号断言改为登记义务

E5：`smt.rs` 约 4066 行 `check_sat_with_strategy` 对 `BooleanProof` 在延后时返回 `Unproven(DeferredQuery)`，`try_concretize_bool_exp`（`primop.rs` 约 145 行）保留符号，`executor.rs` 约 3142 行在区域内遇到符号断言条件直接报 `SymbolicAssertion`，整根回滚。

- 先在 `BooleanProof` 延后分支里尝试有限域布尔判定（A 修好后应能证明 E5 的 `w <= 64`：`w ∈ {32,39,48,57}`）；能证明就直接给出具体布尔值。
- 仍证不出来时，执行器在区域内遇到符号断言条件，不再立即拒绝，改为登记一条延后义务（`前缀 ∧ 守卫 ∧ ¬条件` 不可满足），复用 `smt/deferred_assertions.rs` 现有的 `defer_assertion`／`defer_safety_check` 机制，区域出口统一认证；认证失败按现有延后义务失败的处理（错误叶或拒绝），不要自创。悲观／乐观断言模式的语义差异要保持：读 `src/property.rs` 约 86 行与执行器断言原语，确认登记义务与“悲观断言必须证明恒真”等价。
- 去掉 `test/path-merge/scenarios/E5-translate-result.sail` 里的 `defer_exit_check=false` 局部覆盖。

## 验收

- `make -C isla test-path-merge`（从上层运行，全矩阵）：H5 长跑 recursive／flat 由 FAIL 变 PASS（1 条），E5 去掉覆盖后长跑仍 PASS（1 条），其余格与基点逐格一致（C15、B15、I8 的 XFAIL、D2 的 TODO 不变）。
- `cargo fmt --check`；`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`；`cargo test -p isla -- --test-threads=8`（工作树根链接 `rv64d.ir`：`ln -s /data1/baiyifan/workplace/isla-runner/.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir rv64d.ir`，不提交）；`make -o build-isarch solve-MRET -j 8 THREADS=8`。
- 一次 STORE 300 秒与一次 LOAD 300 秒短测（`merge2h-store`／`merge2h-load` 冻结输入，release，`-T 64`，程序限时 300 秒，外限 360 秒，走 scheduler），与基点同窗对比成功根数、未完成路径、原生 Z3 检查次数（B 会增加回边检查，要报增加了多少、耗时多少），确认无回退。

## 硬性规则

- 中文提交、中文注释；TDD；`cargo fmt`；防御性编程，内部不变量违反直接 panic，不加 fallback；不新增开关、不用环境变量。
- 只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针；可在本私有分支按功能提交。另有 S1 任务在改 `region_merge.rs` 的准入部分，本任务尽量不碰 `preflight`／`region_summary.rs`。
- `TMPDIR=/data1/baiyifan/tmp-codex`；产物全放 `/data1`；`CARGO_TARGET_DIR` 用本工作树 `target`，`CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1`。遇 `Disk quota exceeded` 先清本工作树可重建产物再重试，不删别处文件。
- 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler，在本回合内轮询到出结果、写入报告后才结束回合。总时长上限 4 小时；单步 30 分钟无进展就停下写明卡点。不要过度测试。报告 300 行以内。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-h5-e5-fix.md`：先结论（三项各改了什么、提交号、矩阵变化、短测对比表），再列遗留问题。A、B、C 中任何一项与上述判断不符（例如 A 会引入错误判定、B 找不到回边判别依据），停下写明，不要换方案。
