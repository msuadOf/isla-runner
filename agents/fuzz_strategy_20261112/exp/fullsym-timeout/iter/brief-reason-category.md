# 简报：拒绝原因枚举加 `category()`，统计和部分提交按类别汇总

工作树：从 Isla `isarch`（当前含 `33d18fcc`）新建 `.worktree/isla-category-20261124`（分支 `feat/reason-category-20261124`），不动其他工作树。

## 目标
1. 给拒绝原因枚举（`SpeculativeRejectReason`、`SmtErrorKind` 一类，凡 `qualified_reason_enum!` / `reason_name()` 覆盖的枚举，见 `isla-lib/src/error.rs:69` 附近）加 `category()`，返回统一的 `ReasonCategory` 枚举，六类：
   - `Indeterminate`（未判定）：Z3 未判定、有限域未知、延迟模式未知等“没算出来”。
   - `Limit`（限额）：Z3 超时、资源耗尽、路径超时、逐路径限时等控制层面的限制。
   - `NeedsConcretization`（需要具体化）：符号长度、符号位宽、需先具体化才能继续的情形。
   - `StateIncompatible`（状态不兼容）：合并时各臂状态不可合（payload、状态效果、内存、字符串等）。
   - `Unsupported`（结构不支持）：当前引擎不支持的结构（嵌套形态、外部调用等）。
   - `SemanticPolicy`（语义与策略）：由模型语义或配置策略决定的拒绝。
2. 每个现有变体归入且仅归入一类；`match` 不留通配分支，新增变体必须在编译期强制归类。归类拿不准的先按变体名与产生位置判断，把拿不准的清单写进报告，由 Claude 复核。
3. 统计和 JSON：在 `MERGE_STATS_SNAPSHOT`、`ARM_UNSUPPORTED_SNAPSHOT` 等已有的 `reason_counts` 旁边增加 `category_counts`（类别名 → 计数），原 `reason_counts` 保持不变。
4. 部分提交：`[execution_limits.path_merge]` 里已有按原因拆分的 `partial_commit_*` 开关保持原样，另增加一个按类别的批量开关集合的**只读汇总**（日志里打印各类别当前是否启用部分提交即可），不改变任何现有开关语义，不引入旧字段兼容。

## 先写测试（TDD）
- 穷举测试：遍历所有枚举变体，断言 `category()` 与一张手写预期表一致（表写在测试里）。
- 统计测试：构造含多种原因的计数，断言 `category_counts` 为各原因计数按类别求和。
- 现有 JSON 名称（`Type::Variant`）测试不得变。

## 验收
`cargo fmt`；isla-lib 全库测试全绿（已知失败 `primop i128_to_i64` 除外）；isla 套件与 Sail I1–I5 不退步。不需要跑 LOAD/STORE。

## 规则
中文；遵循 `isla/AGENTS.md`；不 git 提交；不编辑 `STATUS.md`；输出放 /data1。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-reason-category.md`，先结论后例子，含归类总表和拿不准的清单。
