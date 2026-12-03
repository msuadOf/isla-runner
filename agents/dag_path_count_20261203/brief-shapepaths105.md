# 简报：`.shape.kdl` 总路径数回归（shapepaths105，sol high，2026-12-03）

## 目标

用户要求：复用 `test/path-merge/` 场景做功能回归，在 `.shape.kdl` 里写期望的总路径数，即合并执行后各合并块之间组合出来的全部可能路径数。运行器实测计算并核对，不一致即 FAIL。

设计见主仓 `agents/dag_path_count_20261203/shape-total-paths.md`。背景（守卫记录丢失导致少算）见同目录 `report.md` 与 `brief-reccompact104.md`。

## 工作树与分支关系

- `/data2/baiyifan/workplace/isla-runner/.worktree/isla-shapepaths105-20261203`，分支 `test/shapepaths105-20261203`，从测试重构分支 `perf/pm-tests102-20261203` 的 `f001a84c` 开出。
- 公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。
- 并行任务：`pm-tests102-r4`（测试重构收尾）、`reccompact104`（修 `merge_history.rs` 的记录压缩，另一工作树）。**不读写它们的工作树，不改 `merge_history.rs`、`region_merge/loop_fold.rs`**。两条分支之后由 Claude 用 `--no-ff` 合到一起，所以改动尽量集中、少做无关格式化。

## 语法（规格新增，只此一项）

`mode` 节点下的第一个子节点：

```kdl
mode merged {
    paths 4
    // 原有 fork／join／leaf
}
```

- `paths N`：N 为非负整数，每个 `mode` 至多一个，必须排在该模式其他节点之前。
- 含义：该模式全部交付路径的**守卫类数之和**，即合并枚举（`path_merge.enumeration`，`mode="count"`）的 `counted_classes` 逐条路径求和。不用 `counted_paths`（它还乘了类内被测位片组合）。
- `mode off` 不写 `paths`（off 的路径数就是叶子数）。
- 同一场景同一配置档有 `mode off` 时，`merged`／`recursive`／`flat` 的 `paths` 必须等于 off 模式实测交付路径数。运行器把这条作为独立检查。`paths` 的值由人写定，**不得**用合并模式的实测值回填。
- `long` 档沿用现有的 `profile=long` 写法。

同时把这个节点写进 `test/path-merge/README.md`（规格文档在主仓，由 Claude 更新）。

## 实现

### A. property 导出每条路径的守卫类数

- `src/property/paths.rs` 的路径收集处（`report` 约 200 行起可见 `--dump-paths` 的输出；路径结构里已有 `merge_records`）增加字段 `guard_classes`。
- 取值方式参照 `src/execute-function.rs:384` 的 `frame.enumerate_merges(&mut solver, state, shared_state, &val)`；返回的 JSON 里取 `counted_classes`。枚举关闭或该路径没有合并记录时，该路径计 1。
- 枚举必须在任何改动 solver 约束的步骤（代表值钉选、模型抽取）之前、用该路径原约束执行；做完后其他导出结果（守卫、返回值、observe 值、控制事件）不变。
- 异常、断言、exit 终态的交付路径同样要计数。先查清这些终态有没有可用的帧；拿不到的情况写进报告，不要静默按 1 计。
- 枚举有 `path_truncated`／`truncated_classes` 时视为失败。
- 先写红测：两个顺序独立菱形，off 为 4 条，merged 为 1 条交付路径、`guard_classes = 4`。

### B. 运行器

- `test/path-merge/shape_expectations.py`：解析、结构规则检查（重复、位置错误、负数、写在 off 里均报格式错）、`render`／`--bless` 输出。
- `--bless` 生成时 `paths` 取 **off 模式的实测路径数**；没有 off 模式的场景不自动生成该行。
- `run_scenarios.py`：对带 `paths` 的模式，在生成的场景 TOML 里启用枚举计数（约 881–900 行的配置合成处；运行器自己加，场景文件不用写）。比对失败信息要给出：场景、模式、期望、实测、off 实测、各交付路径的 `guard_classes`。
- 不一致进 `result.errors`。
- `test_run_scenarios.py` 补解析与比对单测。

### C. 给场景补数

- 所有同时有 off 与合并模式的场景都补 `paths`。数值按 off 模式实测并与人工推导核对（分支乘加）。
- 若某场景合并实测与 off 不等，**不要改期望值、不要删**。逐个分类写进报告：（a）守卫记录丢失（修复 `reccompact104` 后应相等）；（b）合并时用纯表达式线性化，本来就不产生守卫记录；（c）别的原因。（b）类是否算缺陷由用户决定：报告里给出清单和具体例子，场景上暂时保留实测不等的 FAIL，不加 XFAIL 掩盖。
- 个别场景枚举耗时明显过长（单格超过约 60 秒）可以先不写 `paths`，列入报告。

### D. 新回归场景

在 `test/path-merge/scenarios/loops/` 新增场景（建议名 `loop-inner-branch-early-return`），形状同 `pmpCheck`：

- 固定次数（至少 3 轮）的 `foreach`；
- 每轮调用一个匹配函数，函数内部按该轮独立的符号输入再分叉（至少两层嵌套，例如先看类型字段，再看范围条件），返回三值枚举（不匹配／部分／匹配）；
- 匹配或部分匹配时提前返回，不匹配则继续下一轮。

写死逐输入结果和 `paths`（按每轮分支数手算，推导写在场景注释里）。**在本分支（未含记录修复）上，这个场景的 `paths` 必须 FAIL**；若它通过了，说明没有复现到丢记录，调整场景直到复现。保留红色，不加 XFAIL。

## 验收

- 单测全部通过。
- `make -C <工作树> test-path-merge` 全矩阵：除“合并 `paths` 与 off 不等”这一类外不新增 FAIL；该类逐格列表并分类。原有判定结果与基点逐格一致。
- `cargo test -p isla --release` 与 isla-lib 单测不新增失败；`cargo fmt`。

## 提交与汇报

- 提交按功能拆分（property 导出、运行器、场景补数、新回归），格式 `类型(范围): 中文描述`。
- 总时长上限 5 小时，单步 30 分钟无进展停下汇报。
- 报告 `codex-out/result-shapepaths105.md`：中文，先结论（多少场景相等、多少不等、各属哪类），再例子，最后提交号。
