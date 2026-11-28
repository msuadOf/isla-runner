# 简报：3.1 LOAD 有限域逐锚点扫描——只测量（sol high）

工作树：`.worktree/isla-anchor-measure-20261128`，分支 `probe/anchor-measure-20261128`，基点 isarch `630141d6`。这是**测量探针分支，不合入**；不改算法、不改语义，只加计数与计时。算法方向由 Claude 看数据后定。

## 背景

[分析](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/analysis-load-concrete-length-1128.md) 末节、[切片结果](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-concrete-length-slice.md)：锚点切片合入后，LOAD 最慢一次 `concrete_length` 入口（`vmem_utils.sail:193`，task 275 符号 `94376` 一类）仍要 133 秒。`isla-lib/src/smt/finite_domain.rs` 的 `compute_finite_domain`（约 619 行）沿目标定义链把每个带 `prefix.bounds` 的上游符号都当锚点，各调一次 `project_finite_values`；只有 `Known` 才提前返回，否则全部扫完取最小上界（并在延后模式下取交集）。最慢入口试了 1,267 个锚点、2,551 个候选，最后上界只有 3 个值。

## 要回答的问题（每次入口记录一条结构化记录）

对每次 `compute_finite_domain` 调用（只记墙钟 ≥ 1 秒的入口，另给全部入口的汇总）：

1. 入口：目标符号、调用来源（`concrete_length` 的 Sail 位置，沿用测量提交 `f62a2c12` 的入口标识方式，见 `.worktree/isla-load-long-20261126` 的 `probe/concrete-length-20261127` 分支）、墙钟、最终结果种类与值数。
2. 锚点序列（按实际访问顺序）：每个锚点的符号、到目标的定义链距离（BFS 层数）、候选数、该锚点 `project_finite_values` 的墙钟、返回种类与值数（`Bounded` 时给值集大小，并标记它是否已等于最终结果的值集）。
3. 由此算出：
   - **首次达到最终值集的锚点序号**及此前累计耗时占比（如果第 1–几个锚点就已给出最终 3 值上界，后面全是白做）；
   - 不同锚点给出的值集有几种；交集是否真的缩小过上界（延后模式分支，记录缩小发生的次数）；
   - “前沿锚点”（自身定义里不含其他锚点的符号，或反过来：不被其他锚点的定义链覆盖的符号，两种都算）的数量，以及只用前沿锚点时得到的值集是否与最终结果相同；
   - 同一定义子图被不同锚点重复投影的规模：所有锚点的 `project_finite_definition` 访问定义数之和 vs 去重后的定义数；
   - `Known` 为何一次都没出现：`project_finite_values` 返回 `Bounded` 而非 `Known` 的具体条件（读源码找出判定点，逐锚点记录是哪个条件不满足）。
4. 末尾 `exact` 分支（约 663 行起）是否执行、耗时多少。

## 怎么跑

- 复用 `merge2h-load` 冻结输入与配置（与 [result-deferred-prefix.md](result-deferred-prefix.md) LOAD 对照同一来源，见其 `artifacts/measurement/window1/batch.json` 指向的输入）。release 构建，`-T 64`，程序限时 600 秒，外限 690 秒，走 scheduler（本机优先，节点由 scheduler 定）。先跑一次 120 秒短测确认记录格式能出数据，再跑 600 秒。
- 计数用 `#[cfg]` 之外的普通代码直接写在探针分支即可（反正不合入），输出到 `--merge-diagnostics` 现有结构化日志或单独的 jsonl 文件。计时用 `Instant`，不加求解。
- 数据整理成 jsonl + 汇总表；挑最慢 5 次入口逐锚点画出“锚点序号 → 当前最优值集大小、累计耗时”的表。

## 硬性规则

- 中文；只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针；可在本探针分支提交。
- `TMPDIR=/data1/baiyifan/tmp-codex`，产物全放 `/data1`，`CARGO_TARGET_DIR` 用本工作树 `target`。
- Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler 提交，在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息里写明还有哪些进程在跑、结果写到哪。节点选择全交给 scheduler。
- 单步 30 分钟无进展就停下写明卡点。不要过度测试；不提出算法方案（那是 Claude 的事），只给数据和源码事实。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-anchor-scan-measure.md`：先给第 3 节几个问题的直接答案（数字），再给最慢 5 次入口的逐锚点表，最后给原始数据路径。
