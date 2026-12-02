# 简报：复核回归判据集成与寄存器次序判据改正（astra high，只读，2026-11-30）

**总时长上限 60 分钟。不得产生二级子代理。只读：不改文件，不跑 cargo 或 isarch；必要时可以跑 `python3 -m unittest`。只写报告。**

## 被审对象

isla 仓库，分支 `perf/order-fix25-20261130`，相对 isarch `07910acd`：

- `perf/pin-merge24-20261129` 的 4 个提交（基于 `89b0135e`）：
  - `aa7fcb84`：运行器写死划分并导出逐输入观测；
  - `061c0195`：循环拆片出口跳过失活槽；
  - `46910d1d`：场景判据；
  - `4eccca66`：循环头按控制量组合拆片。

  集成报告见 [result-pin-merge24.md](result-pin-merge24.md)，全矩阵 1,320 PASS。
- 其上 1 个提交 `edff4292`（`test(path-merge): 缺省按多重集合核对寄存器读写，不比较次序`），由 haiku 按 [brief-order-fix25.md](brief-order-fix25.md) 实施。改动：
  - `run_scenarios.py`：在 `verify_expected_outcomes` 中，`ordered_events` 为假时，寄存器读写按 `Counter` 比较，访存和抽象事件仍按序比较；
  - 新增单测；
  - 把现有单测 `test_interleaving` 的场景显式设为 `ordered_events=True`；
  - C14 补回 S 写；
  - 更新 README。

  验证：Python 29 项、5 个场景 60 格 PASS。

## 重点复核 `edff4292`

1. **规则是否正确落实**。配置缺省 `ordered_events=false`（`isla-lib/src/executor/execution_limits.rs:172`），即缺省忽略寄存器和变量的读写次序。请确认四点：
   - 缺省时只比较寄存器读写的多重集合，包括名字、值、次数；
   - 访存之间的次序仍按 `ordered_memory_events` 处理；
   - 只有显式开启 `ordered_events` 时才比较交错时序；
   - 寄存器事件与访存事件之间的相对次序，缺省时确实不比较。
2. **其他比较路径**。除 `verify_expected_outcomes` 外，运行器在 `summarize_paths`、off 与合并的逐输入对照，以及 `register_reads` 计数等地方，是否还有按时序比较寄存器的逻辑与该规则冲突？若有，点出文件:行号。
3. **`test_interleaving` 改为 `ordered_events=True` 是否合理**。它测的是交错比较本身，还是被新规则误伤后改成了掩盖问题？
4. C14 的新期望是否符合 Sail 语义。
5. README 的表述是否准确。

## 宏观复核 pin-merge24 的 4 个提交

只看架构与意图是否一致，小问题不必找：

- 运行器新增的判据设施是否只核对与实现无关的量；
- 场景期望是否从 Sail 语义推出；
- 两处执行器修复（失活槽、控制量组合拆片）的意图与实现是否一致，有没有明显的语义风险；
- 提交说明和代码里有没有计划编号或任务名（按 [GIT.md](../../GIT.md) 末节；已有场景文件名不算）。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-order-review31.md`，中文：

- 结论：可合入／修改后合入／不建议，附一句理由；
- 问题清单：文件:行号、问题、建议改法。
