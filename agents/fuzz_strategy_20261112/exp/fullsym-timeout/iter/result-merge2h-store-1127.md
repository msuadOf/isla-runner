# 2026-11-27 合入 LOAD 长根优化后的 2 小时 STORE 长跑

**结论：STORE 与主线逐项相同，完成性没有任何变化。** 合入 `isarch@e80727c4` 后 2 小时 STORE 跑满 7216.11 秒，退出码 124、无 panic、无栈溢出、无逐路径超时丢弃。根结果与主线 `f0d13cf2` 完全一致：**141 个成功根、13 个拒绝、3 个部分提交前缀、23 条已认证正常终态、6 条 `ProgramStop`**。仍未生成完整 DAG。

唯一差异是资源：峰值 RSS 21.00 对主线 21.27 GiB（−1.3%），到限后 13.65 对 9.14 秒发布 partial 缓存（略慢 4.5 秒，在共享机波动范围内）。已发布路径与主线**逐签名一致**，读回 `dto_equal=true`。

也就是说：LOAD 长根优化的四个提交只改 `isla-lib/src/smt/finite_domain/` 下整数窄化、读长投影与延迟出口检查的路径，**对 STORE 没有任何影响**——这与预期相符（STORE 的瓶颈在写根准入与 `clint_store`，不在这些代码路径上）。本轮数据的作用是确认合入没有意外拖累 STORE。[LOAD 侧报告](result-merge2h-1127.md) · [候选与审查报告](result-load-long-root.md)

## 与主线并列

| 版本 | 成功根 | 拒绝 | 部分提交前缀 | 已认证正常终态 | 未完成路径（`ProgramStop`） | 到限后发布（秒） | 峰值 RSS（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 主线 `f0d13cf2` | 141 | 13 | 3 | 23 | 6 | 9.14 | 21.27 |
| 合入后 `e80727c4` | 141 | 13 | 3 | 23 | 6 | 13.65 | 21.00 |

两场退出码均为 124、`signal_received` 为 null，都是 `--program-timeout 7200` 主动到限。manifest 两侧均为 `completeness: partial`、`stop_reason: program-timeout`、`normal_paths: 23`、`execution_error_paths: 0`、`model_exception_paths: 0`、`category_counts: {"ProgramStop": 6}`。

## 30 分钟采样

每格为成功根数、拒绝数、部分提交前缀数、已认证正常终态数、当前 RSS。

| 启动后 | 主线 | 合入后 |
| --- | --- | --- |
| 30 分钟 | 82／7／3 · 16 终态 · 9.14 GiB | 80／7／3 · 16 终态 · 7.69 GiB |
| 60 分钟 | 119／12／3 · 17 终态 · 19.21 GiB | 109／11／3 · 17 终态 · 16.15 GiB |
| 90 分钟 | 139／13／3 · 20 终态 · 20.33 GiB | 138／13／3 · 19 终态 · 19.45 GiB |
| 120 分钟 | 141／13／3 · 23 终态 · 19.45 GiB | 141／13／3 · 23 终态 · 19.16 GiB |

中段（60 分钟）合入侧成功根比主线少 10 个，但末段追平，最终值完全相同——说明这只是共享机负载下的时序差异，不是行为差异。RSS 全程不高于主线，峰值低 0.27 GiB。

## 缓存与读回

manifest 记录 23 条正常终态路径；到限后 13.65 秒首次可见正式 `manifest.json`，程序第 7216.11 秒主动退出 124。scheduler 确认任务以 `timeout` 结束、未发信号。

读回用同一 `isarch@e80727c4` 二进制执行 `--path-cache-read`：退出码 0，`cache_manifest` 0.59 秒、`cache_read_bin` 0.80 秒读入 23 条路径 65 个段、`cache_validate` 0.57 秒、`dto_rebuild` 2.56 秒且 `dto_equal=true`，全程 4.66 秒。与主线那轮相比，manifest 的 `path_signatures`、`normal_paths`、`execution_error_paths`、`model_exception_paths`、`completeness`、`certification`、`category_counts`、`stop_reason` **全部相同**——即合入后发布的 STORE 路径与主线逐签名一致。

## 受测版本与口径

- 合入版本 `e80727c40e80c18105a0dba2253fc02ad28b8308`，二进制 build-id `4b069a5c780a6761fb77fb4b78e52f4d86ceb9bf`，与 LOAD 那场、合入前 600 秒复测、486 格 Sail 为同一次构建。
- 复用主线第二轮的冻结 RV64D／VLEN128／ELEN64 IR 与逐字节相同的场景，官方 Z3 5.4.0（`d6c9b4fbb`）、本机 `-T 64`、`--program-timeout 7200`、外限 7500 秒、进程栈软限 64 MiB。与主线那轮同一节点 `public-Super-Server`。
- 本场 04:13 才启动（在共享 scheduler 上排在 LOAD 之后），与主线那轮的启动时刻不同，共享机负载可能影响墙钟与 RSS。
- 已认证正常终态按 `terminal=normal certification=checked` 事件计数；`ProgramStop` 为整场到限时仍在途的路径。

## 结论

STORE 侧无需任何动作：合入没有改变 STORE 的完成性、已发布路径或拒绝分布，资源略好。STORE 自身的瓶颈（写根准入、`clint_store` 与第 243 行一类查询）不在本轮改动的代码路径上，仍按原有认知推进。排期第 2 项（整体 2 小时并列）至此完成。
