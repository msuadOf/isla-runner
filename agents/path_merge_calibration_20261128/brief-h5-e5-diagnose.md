# 简报：H5 长跑超时与 E5 长跑 SymbolicAssertion——只诊断（sol high）

工作树：`.worktree/isla-h5-e5-diag-20261128`，分支 `probe/h5-e5-diag-20261128`，基点 isarch `a2cecf68`。**只收集数据、定位源码，不改生产代码、不提方案**（方案由 Claude 定）。可加临时诊断打印，放在探针分支，不合入。

## 背景

[第 0 阶段结果](result-phase0.md)：
- **H5**（`test/path-merge/scenarios/H5-split-store-loop.*`）：长跑配置（`test/path-merge/long.toml`）下 recursive／flat 在 B64／B129 均超时；缺省配置和长跑 off 都通过。[延后义务前缀报告](result-deferred-prefix.md) 记录：长跑 recursive 在累计 400 条义务的回边处 62,411 步、0 次区域 SMT 查询；模型真实上界是 4 次写循环，延后模式仍在推演超出此上界的符号回边。
- **E5**（`E5-translate-result.*`）：场景里显式写了 `defer_exit_check=false` 才通过；用长跑原值时在 `translate@17` 的断言处报 `SymbolicAssertion`，交 5 叶（目标 1 叶）。

## 要回答的问题

**H5**
1. 循环每次回边时，循环条件（或计数变量）的符号形式是什么；有限域／区间信息在第 5 次及以后的回边处能否给出“不可达”（打印 `prefix.bounds`、`compute_finite_domain` 对计数变量的结果）。
2. 延后模式下，回边的可行性检查是在哪里被推迟（函数:行号），推迟后谁、何时才检查；为什么 0 次区域 SMT 查询。对比 `defer_exit_check`、`lazy_z3_scope`、`witness_eval`、`arm_error_leaf` 四项长跑开关：逐个单独打开（其余为缺省），看哪一项单独就能复现超时。
3. 超时前回边推演了多少次、义务数和前缀大小随回边的增长曲线（每 10 次回边一行）。

**E5**
4. `translate@17` 的断言在延后出口检查下为何变成 `SymbolicAssertion`：断言表达式、它依赖的符号、即时认证时如何被证明（或被哪个守卫排除）、延后时缺了哪部分前缀或守卫。给出相关源码位置。
5. 同样逐个开关定位：是 `defer_exit_check` 单独导致，还是与另一项组合。

## 怎么跑

- 用第 0 阶段的运行器：`PATH_MERGE_FILTER=H5 make -C isla test-path-merge` 一类，或直接调 `test/path-merge/run_scenarios.py`，结果用 `PATH_MERGE_OUTPUT_DIR` 放到本工作树 `artifacts/`。debug 构建即可；单次运行外限 60–180 秒，逐步放宽，不要一上来就跑长的。
- 不需要 scheduler（都是秒级小场景，本机直接跑）。

## 硬性规则

- 中文；只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针。
- `TMPDIR=/data1/baiyifan/tmp-codex`；产物全放 `/data1`；`CARGO_TARGET_DIR` 用本工作树 `target`，`CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1`。遇 `Disk quota exceeded` 先清本工作树可重建产物再重试。
- 不许留下脱离会话的进程（`nohup`、`setsid`、`&`）。总时长上限 2 小时；单步 30 分钟无进展就停下写明卡点。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-h5-e5-diagnose.md`（300 行以内）：先逐题回答（数字、源码位置），再给原始数据链接。
