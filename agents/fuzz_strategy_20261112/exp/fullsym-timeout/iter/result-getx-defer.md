# get_X 符号寄存器号范围义务

## 结论

`get_X@pc16` 的符号寄存器号范围检查已从延后区域内的 `general` 查询改为出口义务。
600 秒 LOAD 探针中，历史的 7 个该类根不再以 `solver_unknown` 拒绝：`get_X@16`
有 7 个成功区域，根级 `solver_unknown` 为 0。它们的范围条件都作为
`register_index_obligation` 登记；出口仍负责认证，未从模型任选寄存器号。

本窗口没有已检查的正常终态，完整 DAG 为 false。因此本结果只签收“消除这 7 个
get_X `general` 未判定根”，不签收完整 LOAD 或正常终态数量的性能结论。

## 实现

`isla-lib/src/executor.rs::read_register_from_vector` 在多寄存器、符号索引、且区域查询
已延后时，以原始位宽构造 `index < regs.len()`，调用
`Solver::defer_safety_check(..., "register_index_obligation", ...)`。该调用把条件登记为
出口义务，并在当前候选中假设它成立；后续仍使用原来的截断及 31 路 ITE，读取足迹不变。
非延后路径保留原有候选／反例查询和错误行为。

新增两项回归：

- 可取 0 与 31 的 8 位索引能在区域内完成读取，但出口认证得到 `Sat` 反例并拒绝。
- 已约束为 `<31` 的 8 位索引不发起内部 `general` 查询，出口认证为 `Unsat`；31 个候选的
  抽象读取足迹保留，逐项固定索引时返回原 ITE 对应的寄存器值。

## 本地验证

在 `.worktree/isla-getx-defer-20261122` 运行：

```text
cargo fmt --check
cargo test -p isla-lib read_register -- --test-threads=1
cargo test -p isla-lib finite_domain -- --test-threads=1
cargo test -p isla-lib merge_diagnostics -- --test-threads=1
ISLA_Z3_PREFIX=<官方 Z3 前缀> \
  cargo build --release --locked --bin isarch --features smt-thread-interrupt -j 12
```

格式及 diff 检查通过；`read_register` 4 项、`finite_domain` 24 项、
`merge_diagnostics` 8 项均通过。构建只有既有未使用变量／函数警告。

## 600 秒探针

新目录为 `.worktree/isla-getx-defer-20261122/artifacts-getx-defer-20261122/`；复用
intchain 的诊断脚本、场景、Z3 observer 和冻结 IR 符号链接。scheduler 条目
`getx-defer-load-600s-rss64-20261122` 固定 `public-Super-Server`，T32，程序限时
600 秒、脚本外限 720 秒、scheduler 外限 780 秒、RSS 限额 64 GiB。任务已确认退出：
scheduler 返回 0，实际墙钟 610.935 秒，无资源杀死。

| 指标 | 历史基线 | 本次 |
| --- | ---: | ---: |
| `get_X@16` 的 `general` 未判定根 | 7 | 0 |
| `get_X@16` 成功区域 | 0 | 7 |
| 根级 `solver_unknown` | 7（该根因） | 0 |
| 根级 `success` | 未作同窗口对照 | 31 |
| 已检查正常终态 | 未作同窗口对照 | 0 |

本次 `summary.json` 的根结果只有 `success: 31`，全层结果只有 `success: 31436`。
原始日志的 `region_deferred_query_summary` 记录
`register_index_obligation@regs.sail:280:9-280:36 = 7`；随后的
`region_first_unknown_summary` 的 roots 为空，`get_X@16` 的 7 条站点记录均为
`success`。程序在 603.290 秒按程序限时发送 TERM，峰值 RSS 为 18,754,332 KiB；
这属于脚本设计的正常收尾，不是 scheduler 超时或 OOM。

历史“7 个根”的口径来自 `result-full1h-attr.md`；其与本次 600 秒窗口的其它终态数
不构成同二进制性能对照，表中未把它们作差。

原始证据：

- [探针摘要](../../../../../.worktree/isla-getx-defer-20261122/artifacts-getx-defer-20261122/B-retry/summary.json)
- [探针日志](../../../../../.worktree/isla-getx-defer-20261122/artifacts-getx-defer-20261122/B-retry/raw.log)
- [scheduler 结果](../../../../../scheduler/runtime/daemon/run/results.jsonl)

## 交付边界

源码和测试仅在 `perf/getx-defer-20261122` 独立工作树内，尚未执行 Git 提交或合并；这是
brief 指定的“Git 写操作由 Claude 做”边界。未删除文件，未计算哈希，未运行全量测试。
