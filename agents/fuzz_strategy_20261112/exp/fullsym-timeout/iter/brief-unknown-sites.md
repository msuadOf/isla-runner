# 简报：延后模式下 solver_unknown 的具体查询与回退浪费（只读）

## 背景（已确认的事实）

long11 B-retry（`.worktree/isla-long11-20261121/artifacts/B-retry/`，Isla `21a8ae9`）：
- 82 条最终逐路径到限，已回滚 IR 步占 75.5%（逐条中位数 78%）。
- 被拒绝的根区域把大量墙钟浪费掉：`summary.json` 的 `rejection_site_rows` 中，非 success 的根区域累计 13,721 秒，其中 `pt_walk` pc167 solver_unknown 4,217 秒（23 个根区域）、pc220 2,694 秒（21 个）、pc236 1,493 秒（12 个）、`checked_mem_read` pc6/pc13 合计约 2,035 秒、`translateDataAddr` union_payload 约 1,336 秒。也就是区域整段执行完，在出口才因 Unknown 被拒，随后回退重来。
- 延后模式下，Isla 对"必须立刻得到答案"的查询不调用 Z3，直接返回 Unknown：`isla/isla-lib/src/smt.rs:3458`（范围证明 `check_sat_with_for_range` 等，记为 `range_proof`/`general`）、`smt.rs:3630`（`check_sat`，记为 `model_or_general`）；记录在 `note_deferred_mandatory_query`（`smt/deferred_assertions.rs:60`）和 `executor/stats/merge_diagnostics.rs` 的 `record_deferred_query`；`raw.log` 里有最多 128 条 `region_deferred_exit` 诊断（含 `blocked_queries` 与 `first_blocked_source`，file 为文件编号）。区域拒绝入口：`executor/region_merge.rs:189,685,690,716,721`、`region_engine.rs:150,193`、`symbolic_length.rs:742`。

## 目标

写报告 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-sites.md`（中文，先结论后例子），回答：

1. 这些 solver_unknown 拒绝，具体是**哪一种强制查询**（范围证明／一般模型查询／符号长度枚举／出口义务／出口认证）触发的，分别在哪个 Sail 源码位置（把 `first_blocked_source` 的 file 编号映射到文件名，方法见 `limit-causes-paths.md`、`result.md` 里已有的映射做法或 `effective-config.md`/IR 文件表；映射不出的如实写）。重点站点：`pt_walk` pc167/220/236、`checked_mem_read` pc6/13、`vmem_read_addr` pc149。
2. 对每个主要来源给出：Sail 里这是什么表达式、它为什么需要"此刻就有答案"、能否改为（a）延后到出口验证、（b）用已知前提／区间推理在不调用 Z3 的情况下直接得出、（c）把区域拆小在更早处明确失败（避免整段执行后才拒绝）。指明对应的 Isla 代码位置与最小改法，只写意见。
3. 评估"在区域入口就预测会被拒、直接走普通分叉"的可行性：能否在进入区域前（或在遇到第一个强制查询时）就让该根区域失败而不是执行到出口，能省多少（用上面 13,721 秒与站点分账估算上界）。

## 范围

只读：不改源码、不跑 cargo／isarch／scheduler；仅新建上述报告。不得算哈希、不删除文件、不留脱离进程；单步 30 分钟无进展就停下并写明卡点。中文，git 写操作由 Claude 做。

## 汇报格式

开头先给结论（主要来源占比、最小改法排序），再给站点表与例子。
