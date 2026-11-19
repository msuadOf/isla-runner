# 简报：无 SMT 长跑第三轮（最新 isarch，LOAD 与 STORE 并行）

## 背景
第二轮（`brief-nosmt-long2.md`，结果见 result.md "无 SMT 长跑（合入后）"，基于旧提交 `4bb6a77b`）：LOAD、STORE 各 2 小时到限，均无完整 DAG。LOAD 终态 363、队列 436→867（持续增长）、RSS 26 GiB；STORE 终态 361、在途区域 0、队列 49、RSS 64 GiB，已接近收尾。此后 isarch 合入了大量改进：`merge_concrete_values`、`prune_constant_branches`、`defer_call_effect_checks`、有限域枚举、局部 Poison 消除缺省开启；读事件修复；有限域前缀索引；增量撤销；`bv_rewrite` 缺省开；分组合并；等等。要在最新代码上重测"能否 2 小时内完成 DAG"。

## 任务
1. 复用 `.worktree/isla-nosmt-long2-20261119/artifacts/` 里的脚本与配置（`run-long.py`、`scenario.toml`、`commands.md`、`progress.tsv` 格式）。在 isla 当前 `isarch` 头新建工作树 `.worktree/isla-nosmt-long3-20261119`（分支 `perf/nosmt-long3-20261119`，只放脚本与记录，不改源码），release 构建，官方 Z3 5.4。配置里**不要再显式写已缺省开启的开关**（让缺省生效，才能验证缺省）；沿用原 IR、全符号前态、无 SMT、PMP 64（32 平台可写）、有限域与两类模型过滤的原口径；`ordered_events` 缺省。
2. **LOAD 与 STORE 同时启动**（本机 128 核，各 `-T 32`，不用 flock，不用 scheduler）。程序限时 7200 秒、外限 7800 秒。每 15 分钟记录一次 RSS、区域根成功、在途区域、排队任务、未认证终态数、重试/拒绝分布到 `artifacts/progress.tsv`。
3. 若某个提前正常结束（生成完整 DAG），记录墙钟、终态数、缓存 manifest，并做一次 `--check-samples`/judge 抽样（沿用既有口径）确认 DAG 有效；另一个继续跑完。
4. 结果写入 result.md 新章节"无 SMT 长跑（最新缺省）"，先结论：是否完成、耗时、终态数、拒绝分布、与第二轮对比（同时刻终态数与队列趋势）。
5. 若出现 `retry_operand`、`union_payload`、`state_effect`、`smt_error` 等拒绝，给出占比与按站点的前 10 名，指向 `merge-principle-audit.md` Top 10 中对应项。

## 规矩
中文；Z3 用官方 5.4；git 写操作只在该工作树分支；不留脱离会话的进程（长跑在本回合内等到结束，每 15 分钟轮询一次进度文件即可，不要轮询过密）；本机另有其他任务，不要碰其进程与文件；单次 30 分钟无进展且 RSS 无增长则停下写报告。汇报先结论后例子。
