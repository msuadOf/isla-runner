# 简报：path merge 回归判据修正（sol high，2026-12-01）

Claude 逐个审查了 `test/path-merge/scenarios/` 下 47 个新增和修订的场景，逐输入期望均正确，但判据有以下问题。用户的要求：

- 执行结果是一个固定的形状，有任何偏差都要报错；
- 语义上不必要的次序不能纳入比较；
- 语义上必要的次序必须比较。

本任务只改测试、运行器和场景，不改执行器。

## 1. 访存次序口径（运行器 `test/path-merge/run_scenarios.py`）

**现状**

- `ordered_memory_events` 缺省为 `True`（第 44 行），按全局交错次序比较访存与抽象调用；
- 只有 `merge-everything` 组在第 293 行改为 `False`，也就是纯多重集合。

前者太严：写不同地址只是先后不同，就会报差异。后者太松：同一地址的两次写交换次序后最终值不同，纯多重集合却判为相同。

**改为**：`ordered_events = false`（缺省）时，所有组统一用下面的语义口径。

- **读**：每笔读的地址、字节数、读到的数据，按多重集合比较。读到的值已经体现了因果关系。
- **写**：
  - 按多重集合比较；
  - 同时按"每个字节地址的写入序列"比较，也就是同一字节地址上写入数据的先后。最终值由它决定，这是语义必要的次序。
  - 不同地址之间的先后不比较。
  - 写入宽度不同、地址范围重叠时，按字节拆开来比较。
- **抽象调用**（如 `branch_announce`、周期原语）：
  - 按多重集合比较，并带上参数；
  - 某个原语的语义确实依赖次序时，在场景里显式声明，例如 `ordered_primitives = ["name"]`。
- **寄存器**：保持现状，读写按多重集合比较，最终值由 `values` 核对。同一寄存器的写序已经由最终值覆盖，不额外比较。
- **`ordered_events = true`**：保持现状，比较完整的交错次序。

**处理方式**

- 删掉 `ordered_memory_events` 字段及第 293 行的分组特判。这个字段遇到旧写法时直接报错，不留兼容。
- 同步 README 第 57–58 行的说明。
- 补运行器单测，覆盖三种情况：
  - 不同地址交换写序 → 相同；
  - 同一地址交换写序 → 不同；
  - 重叠宽度写入 → 按字节比较。
- 全矩阵中，因为这次口径变化而改变判定的格逐一列出并解释。

## 2. 形状全部写死

以下场景缺少 `.shape` 或 `.off.shape`，划分没有固定下来：

- **合并后 4 条路径却没有形状**：`values/symbolic-bitwidth-abstract`。
- **off 模式多条路径没有 `.off.shape`**：
  - `join-grouping/four-fragments`、`join-grouping/overlap`；
  - `loops/` 下：loop-local-table-proof、loop-split-descending-first-read、loop-split-shared-first-read、shared-flag-value-arms、shifted-bounds-share-iterations；
  - `symbolic-width/device-access-width`；
  - `values/` 下：boolean、concrete-diff-string、distinct-int、distinct-width、enum、equal-int、equal-string、init-slot、list、option-tag、struct、symbolic-bitwidth-abstract、union-equal、union-payload、union-string、union-tag、union-width、value-concrete-diff-bits、vector；
  - `width/` 下：affine-slice、chosen-slice-size、descending-index、extend-width、mapping-width、match-width、two-consumers、union-width-append、vpn-index。

**要求**

- 按 Sail 语义写出每组的守卫，不抄实现输出。合并后只有 1 组的，形状写 `true`。
- 运行器加一条规则：任何场景，只要某模式期望路径数大于 1，就必须有对应的形状文件，否则直接 FAIL。另加单测。
- `loops/unbounded-symbolic-count` 是"报告型"场景，不写路径数，保持现状。

## 3. 补漏检

`merge-everything/conditional-branch-announcement` 只核对了返回值。要在 `accesses` 里登记 `branch_announce` 原语：

- x=1 有一次，参数为 64 和 `0x1080`；
- x=0 没有。

off 和合并模式都要核对。如果运行器无法观测这个原语，就补上观测，并配单测。

## 4. 实现细节不作判据

`control/comparison-guarded-merge`、`state-events/guarded-vector-read-assertion` 中的 `expect_native_checks` 写死了 Z3 原生查询次数。这是性能指标，不是执行结果。

- 运行器改为：只输出这项诊断，不再判 FAIL。字段改名为 `report_native_checks`，旧名报错。
- 在 README 里写明：性能回归另行观测，不进入语义判据。

## 5. 非缺省配置场景补缺省版本

`incompatible/` 下以下 6 个场景都显式设置了 `merge_concrete_values = false`，测的是受限配置下"不得过度合并"，保留不动，但在头部注明"非缺省配置"：

- fewest-paths-equivalent-fragments
- four-level-middle-incompatible
- no-over-merge-distinct-labels
- sequential-top-level-product
- top-level-dead-string-split
- two-level-inner-incompatible

另外，为其中**会因此变化**的 4 个（four-level-middle-incompatible、no-over-merge-distinct-labels、sequential-top-level-product、two-level-inner-incompatible），在 `merge-everything/` 各补一个缺省配置版本：

- 按"全部能合并"原则，期望合并为 1 条路径，`finish` 只进入一次；
- 逐输入结果与原场景相同；
- 当前实现尚未达到的，用 `capability_xfails` 登记形状差距，写清是哪项能力。

## 6. `capability_xfails` 的收尾规则

19 个场景带 `capability_xfails`。本任务**不动**现有的登记：并行的 join-relocate51、value-split51 会在实现转绿时删掉它们。

本任务在运行器里加一条规则：登记项实测已经通过（XPASS）时，输出明确警告，并在汇总中单列"应删除的登记"。这样以后不会靠残留的登记掩盖回退。

## 验收

- 全矩阵在本分支跑完：
  - 原有格的判定变化只能来自第 1 项口径变化或第 2 项新增形状，每一处都要解释；
  - 新增场景 PASS，或者按第 5 项登记为待实现；
  - 不得放宽逐输入结果。
- `python3 -m unittest discover -s test/path-merge` 通过。

## 规则

- **工作树**：`.worktree/isla-tests-fix56-20261201`，分支 `perf/tests-fix56-20261201`，基于 isarch 最新头。用 git worktree，不复制源码，在工作树内就地构建。
- **提交**：
  - 运行器口径一个提交，形状与场景一个提交；
  - 提交说明用 `test(path-merge): 中文描述`；
  - 代码和提交说明里不出现计划编号或任务名。
- **禁止事项**：
  - 不改执行器、不改 isarch、STATUS.md、子模块指针；
  - 不 push、不 merge；
  - 不加开关、环境变量。
- **并行冲突**：join-relocate51、value-split51 也在改测试目录（主要是删 `capability_xfails`）。交付前 rebase 到 isarch 最新头，冲突按"以对方删除登记为准、以本任务的口径和形状为准"解决。
- **长任务**：交给 scheduler，不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。全矩阵按 6–8 片并行跑，只构建一次。单步 30 分钟没有进展就停下汇报。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-tests-fix56.md`，中文，专业词汇保留英文。先写结论，再写每项改动（文件:行号）、判定变化清单和提交号。
