# 简报：循环能力回归并到 isarch 最新，复测 L 组，修 L14 长跑崩溃（sol high，2026-11-28）

## 背景

- [循环能力回归结果](result-loop-capability.md)：L1–L14 已在 `perf/loop-capability-tests-20261128`（最终 `cb566775`，基点 `9b21fb84`）。L 组 168 格：100 PASS、64 XFAIL、4 FAIL。
- 4 个 FAIL：**L14 有限递归在长跑配置下，B64／B129 的 recursive、flat 都以信号 11 退出**。这是真实崩溃，必须修。
- isarch 此后已前进到 `77c628e2`：含 S1、合并条件选边（`528aab60`、`6bcca963`，和 L6／L7 的 R6 直接相关）、配置单份定义（TOML／运行时／CLI 由 `define_path_merge_fields!` 生成）。

## 步骤

1. 在 `.worktree/isla-loop-capability-20261128` 从 `perf/loop-capability-tests-20261128` 新开 `perf/loop-tests-isarch-20261128`，`git merge isarch`。若测试运行器或诊断代码与配置单份定义冲突，按新的配置声明方式改。
2. 复跑 `make -C isla test-path-merge PATH_MERGE_FILTER='^L'`，与 `cb566775` 的 L 组结果逐格对照，重点写清 L6、L7 在合并条件选边合入后有无变化（`decided_merge_refs`、各轮守卫节点）。
3. **修 L14 崩溃**：先定位信号 11 的原因（多半是栈溢出：取 core 或在 debug 下跑出回溯；长跑配置相对缺省配置的哪个选项触发）。修复根因，不靠调大栈规避，除非证明这是合法的深递归且与 `deferred_prefix_long_guard_on_small_stack` 之前的处理同类；若最终调整栈大小，写明依据。修复要有先红后绿的定向测试。
4. 全矩阵 `make -C isla test-path-merge` 两种位宽，原有 88 场景与 isarch 基点逐格一致；L 组只允许 PASS／XFAIL，不得有 FAIL。`cargo test -p isla-lib`（已知 `i128_to_i64` 一项可跳过并注明）、`cargo test -p isla`、`python3 -m unittest discover -s test/path-merge`、`cargo fmt`。

## 规则

- 只修 L14 崩溃；不实现入口拆分等循环合并能力（另有设计任务）；不放宽任何场景期望。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；私有分支按功能提交（中文）。
- 不加开关、环境变量或探索限制。判据不看成功根、路径、叶的数量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-loop-tests-integrate.md`：先结论（能否合入 isarch），再列 L14 根因与修复（文件:行号、测试）、L 组新旧对照表、全矩阵对照、提交号。
