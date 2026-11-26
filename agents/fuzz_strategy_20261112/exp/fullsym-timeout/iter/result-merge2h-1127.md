# 2026-11-27 合入 LOAD 长根优化后的 2 小时 LOAD 长跑

**合入 `isarch@e80727c4`（LOAD 长根优化四个提交）后，2 小时 LOAD 仍未生成完整 DAG，但三个长根全部推进到 100 万 IR 步以上，task 278 达到 132.7 万步。** 根结果与主线 `f0d13cf2` 完全一致：33 个成功根、2 个部分提交前缀、6 条已认证正常终态、0 错误。到限后 **7.10 秒**发布 partial 缓存，达到 60 秒门槛。峰值 RSS 17.02 GiB，比主线 18.53 GiB 低 1.51 GiB。[STORE 侧见同目录 result-merge2h-store-1127.md](#) · [候选与审查报告](result-load-long-root.md)

## 与主线并列

| 版本 | 成功根／已认证终态 | 到限在途独立根 | 未完成路径 | 到限后发布（秒） | 峰值 RSS（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 主线 `f0d13cf2` | 33／6 | 3 | 3 | 8.32 | 18.53 |
| 合入后 `e80727c4` | 33／6 | 3 | 3 | 7.10 | 17.02 |

两场退出码均为 124、`signal_received` 为 null，即都是 `--program-timeout 7200` 主动到限，没有 panic、栈溢出或逐路径超时丢弃。

## 三个长根的推进

下表为 `vmem_read_addr@149` 的五个独立根；末列为该根到限前最后一次登记的步数（位置只代表登记点，复杂 Rust 操作中步数可长时间不变）。

| 根（task） | 主线末次步数 | 合入后末次步数 | 合入后末次登记位置 | 主线末次登记位置 |
| --- | ---: | ---: | --- | --- |
| 274 | 853,791 | 1,006,377 | `vmem_read_addr@257 / finish_arrivals` | `pmpCheck@80 / fold_exit_frontiers` |
| 275 | 1,006,034 | 1,006,265 | `vmem_read_addr@257 / finish_arrivals` | `sail_mem_read@57 / instruction` |
| 278 | 1,006,034 | 1,326,857 | `MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | `read_kind_of_flags@23 / instruction` |

- **task 274 提升最大**：主线到限只有 853,791 步，合入后越过 100 万步（+18%）。它在 600 秒窗里本就未入场，2 小时窗里已追平另外两个根。
- **task 278 达到 132.7 万步**（+32%），是三个根里走得最远的，末次登记的 `sample_age_seconds` 只有 54.7 秒，说明它还在活跃推进，不是停在原地。
- **task 275 步数与主线几乎相同**（1,006,265 对 1,006,034），但末次登记的 `sample_age_seconds` 从 274.8 秒降到 225.2 秒；它在 600 秒同窗里本来就从 304–319 秒降到 158.7 秒到 365k 里程碑，2 小时窗里两侧都早已越过 100 万步，绝对步数差异不再显著。
- 两个短读根（task 276、277）两侧均在 44,486 步成功，各发布 3 叶，与主线一致。

## 30 分钟采样

每格为成功根数、已认证正常终态数、当前 RSS。

| 启动后 | 主线 | 合入后 |
| --- | --- | --- |
| 30 分钟 | 33／6 · 8.27 GiB | 33／6 · 9.28 GiB |
| 60 分钟 | 33／6 · 12.82 GiB | 33／6 · 12.58 GiB |
| 90 分钟 | 33／6 · 13.37 GiB | 33／6 · 13.18 GiB |
| 120 分钟 | 33／6 · 16.76 GiB | 33／6 · 16.09 GiB |

成功根与终态数从第一个采样点起就是终值（33／6），与主线相同——本轮优化没有改变已完成根的数量或已认证终态，只推进仍在途的三个长根。RSS 全程不高于主线，末窗低 0.67 GiB、峰值低 1.51 GiB。

## 缓存与退出

manifest 记录 `completeness: partial`、6 条正常终态路径、1 个段；到限后 7.10 秒首次可见正式 `manifest.json`，程序第 7207.56 秒主动退出 124。scheduler 确认任务以 `timeout` 结束、未发信号、`oom_killed` 为 false，memory guard 记录 `oom` 与 `oom_kill` 均为 0。

读回用同一 `isarch@e80727c4` 二进制执行 `--path-cache-read`：退出码 0，`cache_manifest` 0.60 秒、`cache_read_bin` 0.14 秒读入 6 条路径 21 个段、`cache_validate` 0.08 秒、`dto_rebuild` 0.50 秒且 `dto_equal=true`。与主线那轮相比，manifest 的 `path_signatures`、`normal_paths`、`execution_error_paths`、`completeness`、`certification`、`category_counts` 全部相同——即合入后发布的路径与主线逐签名一致，本轮优化没有改变已发布路径的内容，只推进仍在途的长根。

## 受测版本与口径

- 合入版本 `e80727c40e80c18105a0dba2253fc02ad28b8308`，是 `f0d13cf2..e80727c4` 的快进（四个提交：`0de37342` 选择图证明候选上界可表示、`50b10cac` 独立析取项见证跳过整组投影、`35e64943` 延迟事务出口检查未决窄化、`e80727c4` 深定义链栈深保护）。二进制 build-id `4b069a5c780a6761fb77fb4b78e52f4d86ceb9bf`，与合入前 600 秒复测、486 格 Sail 所用为同一次构建。
- 复用主线第二轮的冻结 RV64D／VLEN128／ELEN64 IR 与逐字节相同的场景，官方 Z3 5.4.0（`d6c9b4fbb`）、`-T 64`（scheduler 申报 48 核以匹配 4090 节点）、`--program-timeout 7200`、外限 7500 秒、进程栈软限 64 MiB、systemd `MemoryMax=32 GiB`。LOAD 走 4090 上的 emu loader，与主线那轮同一节点、同一 loader 包。
- 独立根按编码入口、函数、PC 和完整调用栈匹配。已认证正常终态按 `terminal=normal certification=checked` 事件计数。步数与位置取最后一次 `merge_inflight` 登记；`sample_age_seconds` 是距最近指令或汇合采样的间隔。

## 结论与下一步

三个长根仍未收尾，完整 DAG 仍未生成，但本轮合入让 2 小时窗内三个根全部达到 100 万步以上（主线 274 只有 85.4 万步），且 RSS 更低、发布更快。末段瓶颈仍是 `concrete_length → proven_symbolic_i128_in_scope`（占 3600 秒窗末段 45.5%），已登记为排期第 1 项。是否继续攻该点、以及是否把逐路径限时从 7200 秒再放宽，等 STORE 侧结果与下一轮定位数据出来后统一决定。
