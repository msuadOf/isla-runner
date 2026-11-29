# 路径划分与逐输入观测判据（2026-11-29）

运行器里程碑为 `6180717e`。L16、L17 的循环出口修复 `fd50d466` 通过 24 格验证，合并模式各收敛为一条，逐输入结果与原规格一致。A24 保留四条，12 格均核对到 0、9、18、27 位实参。全矩阵等分组任务补齐必需的形状文件后复跑。

按调整后的分工，各组补充场景划分与逐输入结果的工作由分组任务执行。运行器沿用 Ruby 形状检查器和 Z3 逐输入重放。两种模式各有自己的形状文件，完成路径数必须显式登记。调用检查把 SMT 符号值与带守卫备选统一视为非具体值，按实参多重集合核对调用次数和具体值。

## 必需的元数据迁移

| 场景 | 补上的旧缺省值 |
| --- | --- |
| A1、A3、C1、C3、H1、H2 | off 2，合并 1 |
| B1、C15 | 合并 1 |
| C2 | off 2 |
| D2 | TODO 占位，显式写 0／0 |
| L9 | 静态报告允许省略路径数 |

C3、H1 的条数沿用旧缺省值，其 off 形状由对应组补齐。L12 继续用 `"symbolic"` 匹配 `write_middle` 的一次非具体实参。运行器要求的 44 份 off 形状和 17 个场景的逐输入期望均由后续分组任务提交。

## 工作树与调度

- 候选在 `.worktree/isla-pin-shape13-20261129`，分支 `perf/pin-shape13-20261129`。基线在 `.worktree/isla-pin-shape13-baseline-20261129`，detached `f41ed31b`。两棵树使用各自的 `target/`，矩阵与证据写入数据盘 `output/pin-shape13-20261129/`。
- 目录规范更新后，先核对旧调度任务均已进入终态，再从旧暂存目录迁出基线工作树，移走构建产物，清理旧目录并执行 `git worktree prune`。本机具备 Sail 插件构建工具，且可直接使用同一工作树，从本机独立 scheduler 执行。
- 基点完整矩阵的命令限时 750 秒，调度外限 780 秒。基线执行到 I8 后到限，未生成矩阵汇总。候选首次完整矩阵从上层执行 `make -C isla test-path-merge`，在 `A21-mixed-int.off.shape` 缺失处退出 2，符合严格元数据校验。全格对照等各组形状入树后执行。 [基线日志](../../output/pin-shape13-20261129/baseline-make.log) · [候选日志](../../output/pin-shape13-20261129/candidate-make.log) · [调度终态](../../output/pin-shape13-20261129/original-matrix-queue-status.json)

## 运行器里程碑

`6180717e` 基于 isarch `f41ed31b`。28 项 Python 单测通过。完成路径数和形状文件在读取元数据时校验，执行时分别用 off 与合并形状和实际守卫作多重集合比较。合并至少留一条记录的宽松分支已经删除。 [Python 日志](../../output/pin-shape13-20261129/python-final.log) · [元数据](../../.worktree/isla-pin-shape13-20261129/test/path-merge/run_scenarios.py#L234) · [执行](../../.worktree/isla-pin-shape13-20261129/test/path-merge/run_scenarios.py#L936)

各组都可用 `loop_entries` 和尾段次数。逐输入规格只比较所选事件，按实际时序核对寄存器读写、抽象原语及访存。观察抽象原语的位向量字面量同时指定值和位宽，`#b` 为零位宽。寄存器初始化位可独立于值登记。property 的写入观测记录 Sail 赋值本身，合并出口补发的状态摘要仍沿用原语义。 [场景语法](../../.worktree/isla-pin-shape13-20261129/test/path-merge/README.md) · [事件重放](../../.worktree/isla-pin-shape13-20261129/test/path-merge/run_scenarios.py#L414) · [事件导出](../../.worktree/isla-pin-shape13-20261129/src/property/paths.rs)

## A24、L16 与 L17

| 场景 | Sail 推导与基点实测 |
| --- | --- |
| A24 | `shift = unsigned(level) * 9` 分别得到 0、9、18、27。Sail 把这些位宽直接交给 `audit_observe`，事件导出前实参须收束到具体位宽。普通执行迹的抽象事件字段只有原语、实参与返回值，逐臂条件只在本次 property 诊断导出。保留四条完成路径，让普通迹消费者得到每个输入调用所需的原位宽。基点 B64 缺省递归为四条且性质通过。 |
| L16 | 升序时共用下标 0 的表读取，再按 1 段与 2 段执行。各片以最后一次表读取结果返回，Sail 循环之后只读取 `data`。基点两片到达 `walk@73` 时仍试合并已失活的 `segment_range.last`，走出两条完成路径。 |
| L17 | 倒序时首读下标由段数确定，分别从 0、1 开始。两片独立读写，返回前同到 `walk@75`。基点因试合并已失活的 `segment_range.first` 走出两条路径。 |

基点的 L16、L17 逐输入返回值、读写地址、宽度、数据及次序均通过原规格重放。两项缺口仅出现在出口路径划分。 [L16 明细](../../output/pin-shape13-20261129/detail/L16-shared-first-read/retry.log) · [L17 明细](../../output/pin-shape13-20261129/detail/L17-descending-first-read/retry.log) · [A24 基点](../../output/pin-shape13-20261129/detail/A24-symbolic-bitwidth-abstract/retry.log) · [逐输入重放](../../output/pin-shape13-20261129/baseline-oracle-replay.log)

- `310d221d` 将 L16、L17 的合并期望改为一条，保留原逐输入结果和调用规格，并在 A24 头部记录四条的表示依据。Sail 执行体一致。
- `fd50d466` 将修复限定在控制量拆片对应的被调函数循环出口。通过既有 `slot_unused_at` 检查 CFG 后续用途与地址逃逸，只略过已失活的局部槽。保留返回值、活跃状态和原先的事务交付。 [汇合状态准备](../../.worktree/isla-pin-shape13-20261129/isla-lib/src/executor/region_engine.rs#L881) · [槽位活跃性](../../.worktree/isla-pin-shape13-20261129/isla-lib/src/ir/regions.rs#L625)

## 验证结果

- 候选 `fd50d466` 使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）及 Z3 5.4.0（`d6c9b4fbb`）。定向执行从上层运行 `make -C isla test-path-merge`，覆盖 B64／B129、缺省／长跑、off／recursive／flat。A20、A24、C17、L1、L3、L10、L12、L15、L16、L17 共 120 格 PASS。与 `30ef4849` 已存矩阵对照，104 格的状态、路径数、错误、形状与能力判据一致。其余 16 格是 L16、L17 的合并路径数各由 2 降为 1。 [定向矩阵](../../output/pin-shape13-20261129/targeted-final/results.json) · [逐格对照](../../output/pin-shape13-20261129/targeted-comparison.json)
- 新建临时 Sail 夹具 E99 覆盖非 L 组调用观测和尾段次数，以及按序核对实际寄存器写入、访存和抽象事件、校验未初始化分支。12 格 PASS。A24 对导出的 `audit_observe` 事件另做 12 格 Z3 重放，各输入恰一次调用，实参均为对应位宽的全 1，包含零位宽。 [夹具规格](../../output/pin-shape13-20261129/milestone-fixture/E99-observation-order.sail) · [夹具矩阵](../../output/pin-shape13-20261129/milestone-smoke/results.json) · [A24 事件重放](../../output/pin-shape13-20261129/a24-width-replay.log)
- 最终全矩阵在 `A21-mixed-int.off.shape` 缺失处退出，分组形状是完整矩阵的前置条件。基线与候选的全格对照尚缺。把每个修改过的 `.sail` 与基点比较，13 个场景的 Sail 执行体逐字一致。 [最终全矩阵日志](../../output/pin-shape13-20261129/full-final.log)
- Python 单测 28 项通过。`cargo test --locked -j 4 -p isla-lib -- --test-threads=8 --skip i128_to_i64` 的库单测为 1,568 通过、27 忽略、3 项按名称跳过，集成与文档测试通过。运行过 `cargo fmt`，最终 `cargo fmt --check`、`git diff --check` 通过。 [Python 日志](../../output/pin-shape13-20261129/python-final-head.log) · [Rust 日志](../../output/pin-shape13-20261129/library.log) · [退出码](../../output/pin-shape13-20261129/verification-exit-codes)
- 数据盘 I/O 等待使本机 scheduler 多次超过启动等待窗，直接 120 秒构建探针也到限。按更新后的目录规则，最终在 `/tmp/isla-pin-shape13-verification.rwjEYY/isla` 建立可跟踪的 detached Git 工作树，版本为 `fd50d466`，在该树的 `target/` 构建。合并验证任务命令限时 1,020 秒、调度外限 1,050 秒，夹具、定向矩阵及库测试退出 0。所有输出保留在数据盘。确认调度作业终态后，均用 `git worktree remove` 清理基线和临时验证树，再执行 `git worktree prune`。候选分支继续保留在原 `.worktree/` 路径。 [命令参数](../../output/pin-shape13-20261129/temp-final-batch.json) · [调度终态](../../output/pin-shape13-20261129/verification-queue-status.json)
