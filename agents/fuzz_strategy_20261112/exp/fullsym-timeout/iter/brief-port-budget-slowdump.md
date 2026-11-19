# 移植：把"区域步数预算可配置（-1 关闭）"与"慢 SMT 查询导出"两个已完成特性移植到最新 isarch，然后可合入

## 背景（用户 2026-11-18：做完且无异议的分支可以合并）
isarch 现在是 `4ad4cc2f`（已含模型异常终态过滤、分段＋去重＋defer/死臂线，及 16 项环境变量迁移为 `[execution_limits.region_options]` TOML＋CLI；见 result.md「分段去重线环境变量改配置」「模型异常终态过滤」）。下面两个特性原本叠在延迟 Z3 作用域线（lazy-z3-scope@96549e16）上，延迟作用域因 judge 语义尚未签收，**不进入本次合并**，所以要把它们各自的增量移植到 isarch：
1. **区域步数预算可配置**：`fix/fullsym-no-budget-20261117@8c2aef57`（result.md「区域预算可配置（-1 关闭）」）：TOML `[execution_limits] region_step_budget = -1` / `--region-step-budget=-1`；默认 8192 不变；-1 关闭共享与逐轮独立预算；合成 IR 测试 2 项新增（区域 118 通过）。
2. **慢 SMT 查询导出**：`fix/fullsym-pma-query-20261117@ef1fc4e1`（result.md「PMA 范围查询重放」）：`--slow-query-dump-dir/--slow-query-threshold/--slow-query-dump-limit`，默认关闭，通用，记录 solver 身份、statistics、断言数与 DAG 大小；7 项转储测试。
注意：我试过 `git cherry-pick 8c2aef57` 到 isarch，在 `isla-lib/src/config.rs`、`isla-lib/src/executor/tests/region_merge_tests.rs`、`src/isarch_main.rs` 冲突（isarch 新增了 `region_options` 与模型异常过滤）。另有**功能重叠**：`fix/pmp-judge-samples-20261117@ae69da1c` "支持配置区域推演步数预算"（PMP 验证线，未合入）与 `region_step_budget` 做同一件事——只对齐、不合并该分支：读它的实现，两者若冲突，保留 `region_step_budget` 这一个对外配置项（语义：缺省 8192；正整数有限；-1 关闭；0/其它负数报错），并在报告里列出 ae69da1c 的差异，供我后续处理。

## 工作树
`.worktree/isla-budget-slowdump-20261118`，分支 `merge/budget-slowdump-20261118`，基于 `isarch@4ad4cc2f`（已建好，干净）。两个特性依次移植，各自一个干净的提交（由我来做提交，你只改工作树；先预算、后慢查询）。

## 步骤
1. 对照两个源提交的 diff（`git show 8c2aef57`、`git show ef1fc4e1`；注意它们的基线含延迟作用域的 `smt.rs`/`transaction.rs` 改动，**不要带入延迟作用域代码**；仅移植各自特性）。
2. 按 isarch 现有风格接入：预算的配置字段放进现有 `[execution_limits]`（与 `region_options` 并存、不冲突）；慢查询导出的开关放进现有配置/CLI 结构（可考虑进 `region_options`，或沿用其自带 flag——以最贴合现有结构为准，在报告里说明）；**不用环境变量**。默认行为完全不变。
3. 测试：把源提交里的新增测试一并移植；跑区域套件（应为 111＋新增预算测试 2＝113，5 忽略）、去重/义务 14、配置读取、CLI、转储 7 项；`cargo fmt`；release 构建。记录数目与基线对比（isarch@4ad4cc2f 基线：区域 111/5 忽略、去重/义务 14、exec 7 项缺 `rv64d.ir` 的既有失败保持）。
4. 默认输出一致：同冻结输入一条小编码默认配置，移植前后 1 行样本逐字节一致（同 result.md「分段去重线环境变量改配置」的做法），慢查询导出关闭时无额外输出。
5. 若某个特性在 isarch 基线上与分段/死臂代码有语义冲突（例如步数预算站点位置变化），按 isarch 的最新代码重新确认各预算站点（文件:行号），写清处理。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树；不改 `fix/fullsym-*` 的其它分支。
- 通用：Isla 代码不得含 RISC-V/模型名/函数名/位置特判；防御性编程不写 fallback；不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 无长实验，不需要 scheduler。构建与测试使用独立 `CARGO_TARGET_DIR`，沿用此前做法（`RUST_MIN_STACK=67108864`，官方 Z3 库路径同前，见 result.md 对应章节）。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「预算与慢查询导出移植到 isarch」（写前重读、局部编辑，有其它任务也在追加）；中文，先结论后证据，写清未验证项与 ae69da1c 差异。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。
