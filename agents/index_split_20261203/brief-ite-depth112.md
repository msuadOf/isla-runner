# 路径合并回归：`ite-depth` 结构判定与下标拆片场景 ite-depth112（sol high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-ite-depth112-20261203`，分支 `test/ite-depth112-20261203`，基于 isarch `4e0b90b0`。

计划（只读，必读）：`/data2/baiyifan/workplace/isla-runner/agents/index_split_20261203/plan.md`。本任务做计划“步骤”的第 1、2 步：测试运行器支持 `ite-depth`，写 S1、S2、S4 三个场景。**不做 S3，不改 Isla 引擎（`isla-lib/`、`src/`）。**

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志放工作树内（`codex-out/`、`.tmp/`、`output/`），不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。中文注释与报告。

## 1. 运行器支持 `ite-depth`

涉及文件（都在 `test/path-merge/`）：

- `shape_expectations.py`
  - `parse_node`（约 52 行）已把 KDL 属性收进 `props`。
  - `structure` 的叶子事实检查（约 115–118 行）当前要求 `not fact.props`。改成：`reg` 事实只允许一个可选属性 `ite-depth`，值是十进制非负整数字符串；`guard`、`return` 仍不许有属性，其他属性名一律报错。
  - `Comparator.compare_leaf`（约 297 行）在 Z3 等价判定之外，对写了 `ite-depth` 的 `reg` 事实再做层数判定。值和层数两项独立，都对才 PASS。
  - `render`（约 395 行）生成形状初稿时，要能原样写回 `ite-depth`，保证重新渲染不丢属性。
- 层数计算放在新函数里（例如 `shape_expectations.py` 内的 `ite_depth(term)`，或者新的 `smt_depth.py`，按现有代码组织选择）。输入是比较值时用的**同一个**交付路径原始符号项（看 `compare_leaf`／`leaf_witness` 现在拿到的是什么：SMT-LIB 文本、定义列表还是别的结构，就在那个层面上算）。定义如下：
  - 先展开 `define-const`／`define-fun`（零参）／`let` 的绑定；
  - `depth(ite c a b) = 1 + max(depth c, depth a, depth b)`；其他应用取子项的最大值；变量、常量记 0；
  - 共享子项按 DAG 记忆化，同一绑定被多处引用不累加；
  - **不经 Z3 化简**，也不调用 Z3。
- 不等时报 FAIL，信息写：场景、模式、叶子、寄存器、期望层数、实际层数，以及实际项（超过 2,000 字符就截断，并把全文写到该场景的输出目录，在信息里给出路径）。信息不写“退化”“变好”之类的判断，只写“层数不符，需查原因”。
- `README.md`（`test/path-merge/README.md`）在形状文件说明处补一段：`ite-depth` 的语法、定义、判定方式，以及“不等即 FAIL，不预设含义”。

单元测试加在 `test_run_scenarios.py`（或 `test_shape_flow.py`，选现有比较器测试所在的那个），先写红测：

1. 期望 1，实际项是三层槽号比较链 → FAIL；
2. 期望 3，实际一层 → FAIL；
3. 值等价但层数不等 → FAIL；层数相等但值不等价 → FAIL；
4. 同一个 `ite` 子项经绑定被引用两次，层数按嵌套算，不因重复引用累加；
5. `ite` 出现在条件位置也计层；
6. 不写 `ite-depth` 的事实不做层数判定；
7. 解析：`guard` 带属性、`reg` 带未知属性、`ite-depth="x"`／负数 → 报错；
8. `render` 往返后 `ite-depth` 保留。

## 2. 三个场景（放 `test/path-merge/scenarios/loops/`）

计划里给了每个场景的 Sail 草图、期望值和期望结构。按现有场景格式写（参考 `loops/loop-register-readback.sail` 与同名 `.shape.kdl`：文件头 TOML、`expected_outcomes` 穷举全部输入、`join_probes`、`mode off`／`mode merged`，必要时 `profile="long"`）。

- **S1 `slot-select-start-split`**：计数器选寄存器槽，对应已合入的 `228a74b2`。寄存器组必须用能触发 Isla 选槽识别的写法：识别条件见 `isla-lib/src/ir/regions/loop_control/register_index.rs`（关键是 IR 里出现 `READ_REGISTER_FROM_VECTOR`／`WRITE_REGISTER_FROM_VECTOR` 调用，即 Sail 里 `vector(N, register(bits(8)))` 加 `*regs[i]` 解引用或赋值的形式；可对照 sail-riscv 向量寄存器 `vreg` 的写法）。先用 `--path-merge-filter` 单跑该场景，在日志里确认识别命中（`indexed`／按具体起点拆片）后再写期望。
- **S2 `slice-by-segment-count`**：计数器作切片下标，段数 `n` ∈ {1, 2}。
- **S4 `affine-base-index`**：`4*n + i` 下标，只观察。

每个场景的期望值照计划写。`ite-depth` 的写法：先跑出 `merged` 模式的实际项，**核对它是计划里写的期望结构**（S1：每个槽只有出口合并的一层，不是逐轮的 `(ite (= i k) …)` 链；S2：一层；S4：如实记录），确认后把实际层数写死。若实际结构与计划不符（例如 S1 跑出逐轮链、S2 出现移位／掩码式符号切片），**不要改期望去迁就**，在报告里写清实际项和你判断的原因，场景标 `status = "xfail"` 并写 `reason`。`mode off` 不写 `ite-depth`。

计划写的期望值若与 Sail 实际语义不符（例如寄存器初值、切片位序），以 Sail 语义为准修正期望值，并在报告里列出改了哪里、为什么。

## 验收

- `.tmp/venv/bin/python -m unittest discover -s test/path-merge` 全过（venv 若不存在，按 `test/path-merge/README.md` 建在工作树 `.tmp/venv`）。
- `make -C <工作树> test-path-merge PATH_MERGE_PYTHON=<工作树>/.tmp/venv/bin/python PATH_MERGE_OUTPUT_DIR=<工作树>/output/path-merge-scenarios` 全矩阵 0 FAIL（xfail 按现有规则计）。只本机跑，不用 scheduler。
- `cargo fmt` 不涉及（不改 Rust）；Python 跟随现有风格。

## 停止条件与报告

- 总时长上限 3 小时；单步 30 分钟没有进展就停下汇报。
- 按功能提交两个：`test(path-merge): 形状事实支持 ite-depth 层数判定`、`test(path-merge): 新增下标拆片的三个循环场景`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告写到 `codex-out/result-ite-depth112.md`：先写结论（单元测试和全矩阵结果，三个场景各自的实际层数、是否与计划期望结构一致），再给每个场景 merged 模式的实际项摘录，最后列出对计划期望值的修正。
