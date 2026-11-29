# 简报：布尔反证逐候选先查活动守卫投影项，再读历史断言（sol high，2026-11-30）

## 依据

[result-seg-scope20.md 的"联合投影为何回读历史"一节](result-seg-scope20.md)。冻结 SD／LOAD 两轮片第二段的 60 次完整布尔反证，共枚举 447 个候选：

| 处理结果 | 候选数 |
| --- | ---: |
| 目标已假 | 122 |
| 逐根判假 | 216（184 次来自本段普通根，32 次来自活动守卫） |
| 残余合取判假 | 54 |
| 仍有幸存者 | 55 |

- 有 141 个候选读过旧缓冲根，合计约 4.6 万次旧根访问。
- 残余合取判假的 54 次，逐项复验后**每次都有一条代入候选后的活动守卫投影项，单独化简即为假**（`structural_bool()`）。
- 另外 32 个候选，是在读完旧根之后才被活动守卫逐根排除的。
- 当前热点全是布尔反证：`check_sat_with_strategy` 的 `BooleanProof` 分支调用 `finite_domain_predicate_impossible`。这些窗口内的值枚举入口 `combined_values(skip_false=false)` 调用次数为 0。

## 目标

在 `finite_domain_predicate_impossible` 所用的联合投影逐候选循环里（`isla-lib/src/smt/finite_domain/arithmetic.rs` 的 `visit_combined_values` 及其断言循环，约 `:783`、`:978`）调整检查顺序：

1. 先判目标是否已假。
2. 再检查活动守卫：做源式与原生投影，并对每一项单独做 `structural_bool()`。任一项为假，就排除该候选，不再读旧缓冲根。
3. 然后检查本段普通根。
4. 最后才是旧根与残余合取，沿用原逻辑。

**不变量**：

- 只改变布尔反证（只交付 Unsat）路径的检查顺序。最终结论必须与原循环逐候选一致：原来被排除的候选仍被排除，原来幸存的候选仍幸存。
- 值枚举（`combined_values` 的精确路径）、认证等级、见证、回调顺序都不变。只在布尔反证入口启用新顺序，不要改通用枚举。
- 守卫取值必须遵循原候选绑定和固定选择。
- 不改事务、回滚、重绑、义务和出口认证。

## 步骤

1. 用 git worktree 建 `.worktree/isla-guard-first29-20261130`，分支 `perf/guard-first29-20261130`，基于 isarch 最新（`79d97c83` 或之后）。复用上述诊断的探针（诊断 worktree 中的 `ea839f36`，或 `output/` 下的补丁），只用于计数，不进生产提交。
2. 先红后绿：写 Rust 单测，前缀里带大量与候选无关的旧断言，加一条代入后为假的活动守卫。
   - 断言修复后旧根访问为 0，结论与修复前一致。
   - 再测"仅残余合取才能判假"的候选，确认仍走原路径。
3. 复验：冻结 SD／LOAD，本机 `-T 32`，程序限时 1200 秒，取 `n=4` 第 2–4 段。与 [seg-account14](result-seg-account14.md)、[native-share15](result-native-share15.md) 的同口径数据对照：
   - 整窗墙钟；
   - 联合投影的断言访问数与旧根访问数；
   - 原生重算次数；
   - 后续段与首段的比值。

   数据够了就取消。
4. 回归：
   - 从上层跑 `make -C isla test-path-merge`，输出放 `output/guard-first29-20261130/`，逐格一致，包括原生查询计数；
   - `cargo test -p isla-lib`，跳过 `i128_to_i64`；
   - `cargo fmt`。

## 规则

- 不复制源码；cargo target 放在 worktree 内。
- 一个功能一个提交，实现和测试放在一起。提交说明用 `类型(范围): 中文描述`，例如 `perf(smt): 布尔反证先查活动守卫投影项`。计划编号和任务名不进代码和提交说明。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。只写本任务报告。
- 不加开关、白名单、探索限制、环境变量。防御性编程，不做 fallback。
- 并行任务：`exit-fix23` 改 `deferred_assertions`、出口；`merge-recheck17b` 改执行器；`loadres-merge28` 改 `smt.rs` 的延迟分支；`pin-merge24` 改回归运行器。提交前 rebase 到 isarch 最新。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-guard-first29.md`，中文：先写结论（旧根访问降了多少、第四段墙钟与比值、逐候选结论是否一致），再写实现位置（文件:行号）、测试、提交号。
