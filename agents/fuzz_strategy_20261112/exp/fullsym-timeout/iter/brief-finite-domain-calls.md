# 简报（Astra）：有限域联合候选收窄与定义投影的 `Z3_simplify` 降一个数量级

## 依据
[result-first-read-simplify.md](result-first-read-simplify.md)：FR 合入后（isarch 当前）LOAD 同窗 `Z3_simplify` 739,003 次，最大两处：有限域联合候选收窄 262,324 次（`isla-lib/src/smt/finite_domain.rs`、`finite_domain/batch.rs`）、定义投影取位向量 209,693 次，合计 65.8%。FR 已把已赋值布尔根批量化简（`f_batch`），可沿用。
## 做法
1. 先读报告的逐站点计数与 `finite_domain.rs` 调用点，找出这两类调用里“输入即输出”“重复子式”“同一定义反复投影”的比例（探针计数要在 API 调用前、窗口关闭后落盘）。
2. 方向（先验证再做）：定义投影结果按定义符号缓存并在增量重写下复用；联合候选收窄把同一约束集合的多次收窄合并为一次批量化简；能在 Rust 侧精确判定的（常量、已知域）不进 Z3。语义必须与现在逐位一致，不得影响剪枝结果（FR 已证明全量延迟会改变 `Some(true)` 判定，需保留结构判定点）。
3. 目标：这两处合计 48.6 万次降到 ≤5 万次；不加开关、不放 execution_limits，旧字段报错。
## 验收
红绿测试；cargo fmt；isla-lib 全库测试（已知 i128_to_i64 除外）、Sail I1–I6、MRET；本机 -T 64 对照 600 秒窗，基线与候选同窗，记录 Z3_simplify 总数、CPU、成功根数（共享机波动照实写）。
## 规则
中文；TDD；遵循 isla/AGENTS.md；工作树自己建分支，阶段性成果后在私有分支上提交（按功能拆，中文说明），不合并 isarch、不改 STATUS.md、不 push；输出放 /data1；长任务交 scheduler 并在回合内等结果。报告写到 result-finite-domain-calls.md，先结论后例子。
