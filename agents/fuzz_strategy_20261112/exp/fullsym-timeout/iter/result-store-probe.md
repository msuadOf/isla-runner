# 全符号 STORE 的 Unknown／拒绝短探针（2026-11-22）

## 结论

当前 `isarch@75390184` 的全符号 STORE 在固定 `public-Super-Server`、T64、程序限时 300 秒／外限 420 秒下，**没有出现 `solver_unknown`、区域拒绝或最终逐路径超时**。根结果为 22 个 success，所有层级为 17,968 个 success；因此没有满足 `partial_commit_solver_unknown` 的触发条件，按简报不提交开关对照，也不升到 600 秒。

这说明已合入的 LOAD 修复没有在该 STORE 窗口产生新的 Unknown／拒绝来源；它不表示 STORE 已完成完整 DAG：程序限时触发时仍有 4 个活动执行、56 个在途区域，且没有已认证终态。

## 配置与执行证据

- Isla 独立 worktree：`exp/store-probe-20261122`，`isarch@75390184`；release 二进制在该 worktree 用 `ISLA_Z3_PREFIX=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb`、`--locked --features smt-thread-interrupt -j 12` 构建。未改源码。
- 输入和诊断支架来自 `artifacts-engine-profile-600s-t64-20261122`；该目录实际缺少 `observe-z3.c`、`scope-ranges.h`、`effective-config.md`，三者从同一 slice-enum worktree 的 `artifacts-full1h` 复制。前两个文件与相邻 `artifacts-intchain` 同字节；运行时实际使用的是指定目录的 `observe-z3.so`、`run-diag.py`、场景和 `rv64d.ir` 链接。
- 实际命令含 `-T 64 --path-merging --merge-diagnostics detail --path-cache-only --path-cache-write cache/STORE --solver-on-unknown dead --on-path-timeout dead solve-state --clause=STORE --timeout 3600s`。程序限时 300 秒，脚本外限 420 秒，scheduler 外限 420 秒，单任务 RSS 上限 64 GiB。
- 队列项 `store-probe-baseline-t64-300s-path3600-20261122` 在 `public-Super-Server` 正常结束：303.834 秒、`return_code=0`、`execution_confirmed=true`、无资源终止。脚本本身在 302.249 秒以 `program_limit` 对子进程发送 SIGTERM，未产生 complete manifest；峰值 RSS 10,665,120 KiB（约 10.17 GiB）。

原始证据在 [STORE 诊断目录](../../../../../.worktree/isla-store-probe-20261122/artifacts-store-probe-20261122/) 的 `B-retry/summary.json`、`B-retry/raw.log`、`B-retry/progress.tsv`，以及 `scheduler/runtime/daemon/run/results.jsonl` 的同名 id。

## 结果

| 项目 | 观测值 |
| --- | --- |
| `root_outcomes` | `success=22` |
| `all_outcomes` | `success=17,968` |
| `solver_unknown`／`REGION_SMT_REJECT` | 0／0 |
| `timeout_final`／根级 timeout | 0／0 |
| `rejection_site_rows` | 空 |
| `PATH_ACCOUNT` | `finished=276`，`progress=16` |
| 结束时状态 | 4 active、56 in flight、0 terminal candidate、0 resident path |
| 合并诊断 SMT | 120 query、15.742 秒，单次最大 3.018 秒 |

`progress.tsv` 的末行与 `summary.json` 一致；它的 `active=4` 是活动执行数，不能误读为已完成的正常终态。`rejection_site_rows` 为空，故没有可列的 STORE 拒绝站点或对应 Sail 操作。运行中较慢的成功路径处于 `pt_walk`／`pmpReadAddrReg` 上下文；采样到的 `sys/vmem_utils.sail:89` 是 `split_misaligned` 的长度断言，`sys/vmem.sail:388–391` 是 Bare 翻译分支。它们都不是 Unknown 或拒绝原因。

## 与 LOAD 的关系及最小改法意见

历史 LOAD T64／600 秒探针使用的是较早的 `isarch@584bc535`，其 7 个根级 `solver_unknown` 全部位于 `core/regs.sail:280` 的 `get_X@16` 符号寄存器索引范围检查（`general`，深度 1）；它与本次 STORE 不是同一源码版本，不能作严格吞吐或数量对照。该 LOAD 来源已由当前版本的“范围义务延后到区域出口”修复；当前 600 秒 LOAD 探针也记录该 7 个根成功、根级 Unknown 为 0，见 [get_X 结果](result-getx-defer.md)。

本次 STORE 的正确结论是“在当前窗口未发现新来源”，不是“STORE 永远不会产生 Unknown”。没有站点证据支撑新的最小改法，因此不改源码、不建议为开关单独加策略；后续只有在同版本 STORE 出现嵌套 `solver_unknown` 时，才应以该站点为样本，保持 T64 后比较 `partial_commit_solver_unknown=false/true` 的 root outcomes、normal 终态和根 success。
