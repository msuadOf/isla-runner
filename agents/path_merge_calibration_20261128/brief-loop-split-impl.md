# 简报：实现循环入口按控制量拆片（方案第 1–3 步，sol high，2026-11-28）

## 依据

完整实施方案：[plan-loop-split-astra.md](plan-loop-split-astra.md) 第 1、2 节与第 4 节表格的顺序 1–3。**按该方案的技术路径实现，不另选方案**；方案中“建议”的文件位置、要复用的函数（`separate_nested_fragments`、`retry_partition`、`eval_operands_before_concrete_choice`、`concrete_consumer`、`prepare_region_base`、`advance_region_arm`、`finish_arrivals`、`finite_domain`／`resolve_scalar`、`guarded_integer_expr` 等）与“执行契约”表全部照做。遇到方案与代码不符、无法照做之处，写进报告并选最保守、可回退的做法，不要自行换方向。

能力定义与回归：[capability.md](loop-capability/capability.md)、L1–L14 场景。验收目标：R3、R11、R13、R14 对应的 L2、L4、L5、L10、L12、L13 由 XFAIL 转 PASS；其余场景与原有 88 场景不退。

## 工作树

从 isarch 最新（`be425348`）开 `.worktree/isla-loop-split-20261128`，分支 `perf/loop-split-20261128`；先 `git merge perf/loop-tests-isarch-20261128`（取 L 组测试与观测；该分支另有 L14 修复在进行，之后再并一次）。另一个任务同时在 `.worktree/isla-merge-select-20261128` 改 `region_merge/specialize.rs`、`smt/join_selection.rs`、`region_engine/join_groups.rs`（方案第 4 步），本任务尽量不改这三个文件，必须改时把改动限制在最小并在报告中列出。

## 测试与验收

- TDD：方案第 4 节顺序 1–3 列出的定向单测逐项先红后绿。
- `make -C isla test-path-merge PATH_MERGE_FILTER='^L'`、全矩阵 `make -C isla test-path-merge`（B64／B129 × 缺省／长跑 × off／recursive／flat）；`cargo test -p isla-lib`（已知 `i128_to_i64` 与 release 下 `diagnostics_state_effect_rejections_name_the_instruction` 两项基点即失败，可跳过并注明）；`cargo fmt`。
- 真实指令短测（scheduler，程序 120 秒、外限 150 秒起，不够再放宽到 600 秒）：未固定段数的 SD 写根，确认入口按 n=1、2、4、8 分片（方案第 4 节末段）。不跑 2 小时长测。

## 规则

- 不加开关、环境变量、枚举截断或探索限制（内部优化原生合入）；不改 Sail 模型；不写函数名／PC 白名单。
- 判据不看成功根、路径、终态、叶的数量。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；私有分支按方案步骤分别提交（中文）。
- 长任务交 scheduler（优先 4090，不指定 preston），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-loop-split-impl.md`：先结论，再按步骤列实现位置（文件:行号）、测试、L 组逐格新旧对照、全矩阵对照、SD 分片短测、与方案的偏差、提交号。
