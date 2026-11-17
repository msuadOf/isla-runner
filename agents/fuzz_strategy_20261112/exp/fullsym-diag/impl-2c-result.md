# 第 2c 块：全符号趋势未证实改善，三次新运行均超时

**没有取得“第 2 块稳定降低全符号分叉与合并拒绝”的证据。** 按简报完成改后 LOAD、改前 STORE、改后 STORE 各一次；改前 LOAD 只复用既有记录。四项全部外层超时、退出 124，没有完整 DAG。LOAD 的绝对 fork／拒绝数下降，但推进到的终态也减少；STORE 的绝对数反而增加，同时推进的终态增多。不能将任何一组解释为相同工作量下的收益或退化。

**拒绝占比的观察也不一致：LOAD 17.76%→18.80%，STORE 16.86%→16.65%。** LOAD 是不利观察，STORE 略低；两者都来自未完成探索的末快照，输入子域与推进进度不一致。此后停止实验，没有修改配置凑数，没有追加消融或重跑。

**简报要求的两类指标未能取得：真实 SMT 查询数／累计线程秒，以及 summary 的 incompatible_state 失败槽／形态前 10。** 指定二进制已移除旧 SMT 打点，而槽 summary 仅在收尾时输出，三次均被 TERM 终止，未产生该输出。全部命令都带了 `--merge-diagnostics summary`。因此本轮运行步骤完成，诊断指标交付不完整，不能写成全项验收通过。

## 设置与受测版本

- 沿用 `inputs/batch.json` 引用的 `fullsym_load`、`fullsym_store` task／bench：IR 为 `exp/cache/inputs/rv64d.ir`，配置为 `inputs/fullsym.toml`；后者与 `exp/ladder/inputs/fullsym.toml` 逐字相同。指令字段保持符号化，无固定指令／前态参数。
- 全部为 T32、path merging、default、DAG-only、双格式缓存写出、`--merge-diagnostics summary`；外层严格为 `timeout --signal=TERM --kill-after=5s 355s`。未加内部超时、执行限制或其他约束。
- 改前：`.worktree/isla-genmerge-20261114/impl-2-evidence/isarch-before`，即第 1 块完成后的程序；改后：同树 `target/release/isarch`，即第 2 块程序。树 HEAD 为 `31a36d2f10ca6a52d2e380640075f35ecadc91d5`，必须结合既有 dirty 与第 2 块补丁理解，不能仅以 HEAD 表示实际代码。
- 继续使用既有系统 loader 与 `runs/ecfg_load/lib` 中的官方 Z3／运行库；环境为 `ISLA_STATS=1`、`RUST_MIN_STACK=67108864`。没有加载旧 fullsym_diag 打点或替换二进制。
- 本机前台运行，不走 scheduler。第一组同时运行改后 LOAD 与改前 STORE；两项退出后单独运行改后 STORE，同时最多 2 个。本轮未修改源码、模型、IR、场景配置、T1 或其他树，没有 Git 提交／合并。

版本及配置对应关系见 [provenance.json](impl-2c-evidence/provenance.json)。每次 `command.json` 保存实际 argv、工作目录、环境与运行前 uptime，`execution.json` 保存退出、总耗时与运行后 uptime。

## 实测对照

| 指标 | LOAD 改前（复用） | LOAD 改后 | STORE 改前 | STORE 改后 |
| --- | ---: | ---: | ---: | ---: |
| 总耗时（秒） | 355.954 | 355.688 | 355.612 | 355.650 |
| 退出码／完整 DAG | 124／未取得 | 124／未取得 | 124／未取得 | 124／未取得 |
| 末快照组号 | 23 | 22 | 23 | 23 |
| 普通 fork | 6149 | 3657 | 3741 | 5903 |
| 区域调用 | 76043 | 45603 | 46511 | 72686 |
| 区域成功 | 62482 | 36987 | 38622 | 60545 |
| 区域拒绝 | 13490 | 8564 | 7831 | 12094 |
| 快照在途（调用−成功−拒绝） | 71 | 52 | 58 | 47 |
| 拒绝：`incompatible_state` | 10635 | 7032 | 5795 | 8699 |
| 拒绝：`region_escaped` | 1523 | 822 | 1023 | 1716 |
| 拒绝：`state_effect` | 1136 | 607 | 879 | 1491 |
| 拒绝：`union_payload` | 196 | 103 | 134 | 188 |
| 拒绝／已结算尝试 | 17.76% | 18.80% | 16.86% | 16.65% |
| incompatible_state／已结算尝试 | 14.00% | 15.44% | 12.47% | 11.98% |
| 日志最终收集 normal 终态 | 3774 | 2244 | 2330 | 3843 |
| 日志最终收集模型异常终态 | 183 | 117 | 100 | 186 |
| 真实 SMT 查询数／累计线程秒 | 不可得 | 不可得 | 不可得 | 不可得 |
| summary 槽／形态前 10 | 未输出 | 未输出 | 未输出 | 未输出 |

区域调用是尝试次数，包含负缓存拒绝；拒绝均为推演合并拒绝，不能当成模型错误。“已结算尝试”为成功加拒绝，在途单列。各次 merge／fork／拒绝位置均来自同组末快照；它们依次打印，不是原子截面的严格账本。改后 LOAD 只输出到第 22 组，其余为第 23 组，不能假定快照对应完全相同执行时刻。

normal／模型异常数取进程终止前整份日志的 `PATH_CACHE_TERMINAL`，晚于末快照；不能拿最终终态数与末快照的 fork 数强作相等关系。这些是**已收集子集**，不是完整路径数。全部没有 manifest，未知尚有多少终态，不把未完成／遗漏填 0。

日志未见 panic、崩溃、执行错误或 SMT 超时报错；退出 124 是本轮预算用尽，不能据此签收整项成功。模型异常终态不是执行器崩溃。

## 如何理解趋势

LOAD 改后 fork 为 3657，低于改前 6149；拒绝为 8564，低于 13490。但 normal／异常终态同时从 3774／183 变为 2244／117。较少的推进量本身即可降低绝对计数，加上第 2 块能改变解释器路径表示，这组数据不能单独证明减少了真实工作。

STORE 改后 fork 为 5903，高于改前 3741；拒绝为 12094，高于 7831，normal／异常终态也从 2330／100 增为 3843／186。运行时负载和并发条件不同，探索到的子域也不同，因此这同样不能单独证明实现退化。未发现可确认为崩溃、错误结果或同工作量性能退化的事件；没有为解释计数差异修改参数。

对已结算区域尝试计算拒绝占比，可以提醒后续关注 LOAD 的不利趋势，但不是固定输入域的配对比较。上述推断只限这一次预算观测，不作墙钟加速比，也不将 E-cfg 的语义补验推广为全符号语义等价。

## 共享机负载

| 运行 | 开始→结束（本机时间） | uptime 前 load average（1/5/15 分钟） | uptime 后 load average |
| --- | --- | --- | --- |
| LOAD 改前 | 12:07:13→12:13:09 | 原记录缺失，未补造 | 原记录缺失 |
| after-fullsym-load | 14:06:06→14:12:02 | 78.19, 78.09, 82.96 | 145.97, 124.14, 102.19 |
| before-fullsym-store | 14:06:06→14:12:02 | 78.19, 78.09, 82.96 | 145.97, 124.14, 102.19 |
| after-fullsym-store | 14:12:39→14:18:34 | 112.31, 118.19, 101.11 | 111.33, 112.91, 104.05 |

日期均为 2026-11-14。第一组运行期间一分钟负载约从 78 升至 146；改后 STORE 单独运行时约 112→111。load average 是整机观测，包含本批自身影响，不能据它分离其他用户负载或计算校正后的加速比。改前 LOAD 的旧记录没有 uptime，依简报不重跑，不补推历史负载。

## 拒绝热点与缺失指标

改后位置快照中，LOAD 最多的是 `pmaCheck@3→pmaCheck@3` 的 1204 次，STORE 同处为 1691 次；随后主要是 `clint_load` 和调用到这些位置的外层区域。完整位置前 10 分别见 [incompatible-sites.md](impl-2c-evidence/incompatible-sites.md)。这份表没有变量槽、字段递归路径、原始初始化状态或两侧值形态，不能把历史 E-cfg 的 `$3`／`Struct` 结论自动填进当前全符号表。

各次 `diagnostics.jsonl` 为空，表示收尾 summary 未输出，**不是 incompatible_state 为 0**。其实际拒绝数已列在对照表。真实 SMT 查询统计也不可从 fork／路径数或 CPU 时间反推。具体源码入口与限制见 [diagnostic-limitations.md](impl-2c-evidence/diagnostic-limitations.md)。本轮的只读范围不允许补周期槽汇总或真实查询打点，因此如实留缺，不实施新方案。

## 证据与收尾

- [总表 comparison.json](impl-2c-evidence/comparison.json)、[日志解析入口](impl-2c-evidence/summarize.py)、[前台执行入口](impl-2c-evidence/run.py)。解析不实现 fuzz 或模型语义，仅整理 Rust 日志。
- [改前 LOAD 复用命令](impl-2c-evidence/before-fullsym-load/command.json)、[改后 LOAD 命令](impl-2c-evidence/after-fullsym-load/command.json)、[改前 STORE 命令](impl-2c-evidence/before-fullsym-store/command.json)、[改后 STORE 命令](impl-2c-evidence/after-fullsym-store/command.json)。对应目录均可追溯 `raw.log` 与 `execution.json`；旧基线使用只读符号链接，未改旧证据。
- 三次新运行均小于 360 秒，总耗时分别 355.688、355.612、355.650 秒；没有任何改后项在预算内完整结束。没有单步 30 分钟无进展，也未追加测试。
- [最终进程及只读核对](impl-2c-evidence/final-check.json)：本批 recorder／timeout／payload 已退出，候选树状态及两份程序的大小、修改时间与运行前一致。只写本轮证据目录与本报告，未更新其他话题文档，没有提交、推送或留下脱离进程。
