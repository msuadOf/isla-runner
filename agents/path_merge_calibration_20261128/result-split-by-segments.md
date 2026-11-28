# STORE 固定写根按分段结构执行的实测结果

SD 四档中只有 **(1,8)** 交付了根，耗时 **53.34 秒**。其余三档各耗尽 600 秒，四档根内观测墙钟合计 **1,853.34 秒（30.89 分钟）**。未分段的 SD 对照也在 600 秒处截止，完整执行的耗时比仍未知。SB 根 **15.82 秒**完成，唯一发布叶的样本复核通过。四档 SD 和未分段 SD 对照都发布了 0 叶，无法据此核验完整叶并集的语义等价性。

| 情形 `(n, bytes)` | 根内墙钟（秒） | 根完成 | 发布叶 | PMP 进入／返回 | 单次 PMP 秒数（已返回均值与范围） | 原生化简次数／秒 | 输入 DAG 中位数／P90 | 原生 Z3 检查次数／秒 |
| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: |
| SD (1,8) | 53.34 | 是 | 0 | 1／1 | 9.98 | 41,079／30.459 | 435／6,307 | 1／2.131 |
| SD (2,4) | 600 | 否 | 0 | 8／8 | 45.71（9.46–66.18） | 99,441／358.571 | 514／19,607 | 0／0 |
| SD (4,2) | 600 | 否 | 0 | 22／22 | 11.17（2.94–42.88） | 255,124／375.888 | 488／38,492 | 0／0 |
| SD (8,1) | 600 | 否 | 0 | 15／14 | 22.55（7.48–88.40），末次 ≥32.23 | 95,882／333.723 | 486／28,773 | 0／0 |
| SB (1,1) | 15.82 | 是 | 1 | 1／1 | 2.93 | 37,364／9.085 | 431／6,882 | 1／0.602 |
| 历史 SD 未分段，同基点详细档 | 600 | 否 | 0 | 8／— | 未采集调用起止 | 67,859／356.535 | 17,993／22,141 | 0／0 |

逐次 PMP 记录附调用编号、调用栈、进入和返回时刻、回边数。未返回的末次调用仅统计从进入到 600 秒截止的观察下界。DAG 输入观察另耗 SD 四档 **15.506、175.357、173.170、162.622 秒**，SB **4.508 秒**，已包含在根内墙钟。最后一列只含 `CheckSat` 与 `CheckSatAssuming`，根前分类查询和模型求值另计。 [逐次 PMP 表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/pmp-calls.tsv) · [历史详细档](result-s1-simplify.md) · [历史固定根](result-s1-diag.md)

## 每段成本

- 根内墙钟按各档名义段数摊销，SD 四档依次为 **53.34、300、150、75 秒／段**。后三项是截止时的摊销下界。SB 完成档为 **15.82 秒／段**。已返回 PMP 的均值也均高于 SB，约为 SB 的 **3.4、15.6、3.8、7.7 倍**。历史未分段的 75 秒来自 600 秒除以 8 次 PMP，包含其他根内工作。 [逐次 PMP 表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/pmp-calls.tsv)
- SB 与 SD (4,2) 均在 preston 执行。该 SD 档四次写侧 PMP 从 **2.94** 秒升到 **13.28、25.68、40.31** 秒，首扫接近 SB 的 **2.93** 秒。SD (2,4) 和 (4,2) 的最后一次 PMP 在根内 **487.67** 和 **422.21** 秒返回，两档到截止前的最后记录均为根的到达前沿汇合。SD (8,1) 截止时仍在第三次写侧 PMP 中。4090 和 preston 均为共享节点。 [SD (2,4) 根终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/raw.log#L54058) · [SD (4,2) 根终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/raw.log#L95776) · [SD (8,1) 根终点](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/raw.log#L76638)

## 输入覆盖

使用 `438662e3` 上的本地探针分支 `probe/split-segments-20261128`，运行二进制来自 `db971bbd`。五档沿各自固定任务的真实前缀进入 `execute@881 → vmem_write@22 → vmem_write_addr@106`，仅 SD task 273 加分段约束。四档均在装载后的 IR `vmem_write_addr@47` 读取 `split_misaligned` 写入的两个返回槽，先在原前缀上查询四组「实际返回对等于目标值」与地址低位条件逐一等价的反例。四档反例查询均为 `Unsat`，所选返回对均为 `Sat`。随后断言真实返回对相等，再具体化两个槽。根入口再次核对两个值。SB task 276 沿原执行，段数为 1，段宽槽仍保留原符号表示。 [探针源码](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/s1_diag.rs#L575) · [SB 槽位](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/raw.log#L650)

| SD 返回对 | 地址类 | 覆盖的地址低三位（十进制） | 反例查询 |
| --- | --- | --- | --- |
| (1,8) | `addr & 7 == 0` | 0 | [Unsat](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/raw.log#L718) |
| (2,4) | `addr & 7 == 4` | 4 | [Unsat](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/raw.log#L718) |
| (4,2) | `addr & 3 == 2` | 2、6 | [Unsat](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/raw.log#L699) |
| (8,1) | `addr & 1 == 1` | 1、3、5、7 | [Unsat](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/raw.log#L718) |

低三位的八个取值各落入恰好一类。结合原前缀下的等价查询，四个约束互斥并覆盖原 SD 固定根的输入；四档实际都进了目标根。地址分类单元测试与 `cargo fmt --check` 通过。 [测试日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/rust-test-final.log)

## 发布叶与样本复核

SD (1,8) 在根交付后另有 120 秒供外层执行和发布缓存，最终进程返回 124，缓存清单为 0 叶。其余三档在根内截止，缓存也为 0 叶。历史未分段详细档写出的缓存为 0 叶。样本检查覆盖本轮全部已发布叶，共 1 叶。 [SD (1,8) 根交付](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/raw.log#L26222) · [发布窗口源码](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/s1_diag.rs#L285) · [历史缓存写出](../../.worktree/isla-s1-simplify-20261128/artifacts/s1-simplify/fixed-600/raw.log#L55111)

| 情形 | 叶签名 | 导出秒 | 检查秒 | 接纳／一致／不一致 | 产物 |
| --- | --- | ---: | ---: | ---: | --- |
| SB | `1091057d2c52421f` | 236.65 | 40.56 | 1／1／0 | [样本](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/R2/sample.jsonl) · [检查报告](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/R2/check.json) · [退出记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/R2/leaf-result.json) |

样本任务复用原缓存的叶及父链，按原 IR 与配置读回并取同签名的一个样本。前两次启动在远端系统 `timeout` 加载库时失败，第二次仍取到了已暂存的旧脚本。第三次用新脚本文件名，限定随任务携带的运行库只供 isarch 的显式加载器使用，导出和 `--check-samples` 均退出 0。 [首次启动日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/original/export.log) · [第二次启动日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/R1/export.log) · [最终任务定义](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/leaves/L01/task-R2.json)

## 原始数据

五档均使用 `-T 64`，scheduler 每档预约 8 核并自动派发。根限时 600 秒，程序总限时 1,980 秒，包含前缀、根和收尾。调度外限 2,070 秒。三档根截止后的末次快照额外记录了 **0.851、0.505、0.653 秒**的清理尾差。全部任务已结束，调度器未记录遗留进程组或内存超限。isarch 文件哈希经调度输入和两个节点核对一致。显式 ELF 加载时缓存清单的 `source.binary` 取自 `/proc/self/exe`，该字段记录的是加载器。 [实验批次](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/batch.json) · [调度结果](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/scheduler/results.jsonl) · [调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/scheduler/ended.json) · [本地哈希](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/provenance.sha256) · [调度输入](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/scheduler/jobs/226efc06f36b46c7b0be288beb472456/state.json)

| 情形 | 根与 PMP | 原生化简 | 发布 |
| --- | --- | --- | --- |
| SD (1,8) | [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/raw.log) · [汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/summary.json) | [逐调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/simplify-calls.tsv) · [分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/simplify-joins.json) | [缓存清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD1/cache/STORE/manifest.json) |
| SD (2,4) | [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/raw.log) · [汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/summary.json) | [逐调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/simplify-calls.tsv) · [分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/simplify-joins.json) | [缓存清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/cache/STORE/manifest.json) |
| SD (4,2) | [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/raw.log) · [汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/summary.json) | [逐调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/simplify-calls.tsv) · [分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/simplify-joins.json) | [缓存清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD4/cache/STORE/manifest.json) |
| SD (8,1) | [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/raw.log) · [汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/summary.json) | [逐调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/simplify-calls.tsv) · [分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/simplify-joins.json) | [缓存清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD8/cache/STORE/manifest.json) |
| SB | [日志](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/raw.log) · [汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/summary.json) | [逐调用](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/simplify-calls.tsv) · [分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/simplify-joins.json) | [缓存清单](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SB/cache/STORE/manifest.json) |
