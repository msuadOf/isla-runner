# 全符号基础配置重跑未确认 33 条 clause

**33 条均已有终态。2 小时内无错误完整完成 1 条，墙钟／内部执行超时 19 条，出错 13 条；全部进程退出已确认，panic 0。**

更新：2026-11-15T06:18:29+08:00。只有核对业务摘要、日志和监督退出证据后才计入通过；scheduler 的 finished 本身不代表通过。

唯一通过项为 FVVMTYPE：preston，2377.840 秒（39.6 分钟），108 条 normal 路径，完整摘要中的执行超时、SMT 超时、错误、未完成、遗漏、pending 和 sampled 全部为 0。其余 32 条未完成完整枚举。33 条均已确认进程退出，全部日志未见 panic。

## 执行条件与范围

- 名单来自 [baseline-314](../../docs/baseline-314.md)：浮点 18、fflags 条件 5、seg 9、VISG 1，共 33 条。各条只使用指定的 `isarch-4c3557c4` 二进制与旧任务对应的 IR、loader 和 lib；没有重编、生成 IR 或计算哈希。
- 每条独立复制 [全符号基础配置](../../isla/configs/riscv64_xiangshan_fullsym.toml) 为 `config.toml`，提交前字节比较 33/33 相同。背景和已知模型差异见 [基础配置说明](fullsym-base-config.md)。没有 includes 或局部覆盖，没有 workaround、ordered_symbolic_retries、PPN 绕过、x1 固定或 execution_limits。
- 统一 T2、`--path-merging --timeout 120m --tastic default --path-cache-write cache/CLAUSE --path-cache-format bin`；单次 SMT 默认 60 秒不改。scheduler 外限 125m，供内部 120m 后收尾。每条资源声明 2 核，由现有 scheduler 分配本机、4090、preston，不自行调度。远端现有单任务 scope 上限 32GiB，本机沿现有保护；不改共享配置。
- 队列 ID 均为 `fsr-CLAUSE-r1`。任务定义和全部依赖在数据盘 `t1-fullsym-rerun/{manifest.json,batch.json,tasks/,cases/}`，执行目录为 `scheduler/runtime/t1-fullsym-rerun/cases/`；输入用符号链接或 scheduler 共享缓存引用，不额外复制大 IR、二进制和 lib。
- 通过 `append_queue.py` 追加；追加后逐项确认旧 122 个条目及元数据未改，`fullsym3e-*`、`fullsym4-*` 未动。之后只跟踪本批状态、收取本批结果，没有重启 daemon、取消任务或修改 T2。
- 耗时取 scheduler 的 `elapsed_seconds`，包含初始化、执行和监督收尾；排队时间不计入。跨节点共享负载不同，本表不用于直接比较节点或版本速度。

## 逐条结果

路径栏优先采用缓存 manifest 的精确计数。32 条失败或超时项均未生成最终 manifest，只能报告停止前快照中的已保留终态数和已确认的失败原因；不能把快照终态数当作全部完成路径，也不能给未完成路径编造精确计数。单次 SMT 60 秒超时归求解错误，与整条 120 分钟预算用尽分开。

| clause | 节点 | 秒 | 结果／原因 | 路径统计（完整摘要／停止快照） | panic |
| --- | --- | ---: | --- | --- | --- |
| FVFMATYPE | public-Super-Server | 7210.873 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| FVFMTYPE | preston | 2895.593 | 出错：内存保护／OOM | 不完整；终态快照 162；OOM；未完成数未知 | 否 |
| FVFTYPE | public-4090server | 3736.530 | 出错：SMT 60 秒超时；extensions/FD/fdext_regs.sail 523:6 - 523:23 | 不完整；终态快照 2；SMT错误≥1；未完成数未知 | 否 |
| FVVMATYPE | public-Super-Server | 7205.740 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| FVVMTYPE | preston | 2377.840 | 通过：全部路径完成 | complete；normal 108；执行超时/SMT超时/错误/未完成=0/0/0/0 | 否 |
| FVVTYPE | public-Super-Server | 4260.768 | 出错：SMT 60 秒超时；extensions/FD/fdext_regs.sail 523:6 - 523:23 | 不完整；终态快照 2；SMT错误≥1；未完成数未知 | 否 |
| FWFTYPE | preston | 7500.363 | 超时：外层墙钟超时 | 不完整；终态快照 4；预算耗尽；未完成数未知 | 否 |
| FWVFMATYPE | public-4090server | 7257.106 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| FWVFTYPE | public-Super-Server | 175.888 | 出错：SMT 60 秒超时；extensions/FD/fdext_regs.sail 523:2 - 527:3 | 不完整；终态快照 2；SMT错误≥1；未完成数未知 | 否 |
| FWVTYPE | preston | 7212.136 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| FWVVMATYPE | public-4090server | 769.732 | 出错：SMT 60 秒超时；extensions/FD/softfloat_symbolic.sail 27:6 - 27:17 | 不完整；终态快照 2；SMT错误≥1；未完成数未知 | 否 |
| FWVVTYPE | public-4090server | 262.320 | 出错：SMT 60 秒超时；extensions/FD/fdext_regs.sail 523:6 - 523:23 | 不完整；终态快照 2；SMT错误≥1；未完成数未知 | 否 |
| F_BIN_RM_TYPE_D | public-Super-Server | 111.531 | 出错：SMT 60 秒超时；extensions/FD/fdext_regs.sail 523:6 - 523:23 | 不完整；终态快照 1；SMT错误≥1；未完成数未知 | 否 |
| RFVVTYPE | preston | 7493.839 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 7；预算耗尽；未完成数未知 | 否 |
| RFWVVTYPE | public-4090server | 1282.187 | 出错：SMT 60 秒超时；extensions/FD/softfloat_symbolic.sail 27:6 - 27:17 | 不完整；终态快照 4；SMT错误≥1；未完成数未知 | 否 |
| VFNCVTBF16_F_F_W | public-4090server | 7229.942 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 3；预算耗尽；未完成数未知 | 否 |
| VFNUNARY0 | public-4090server | 7213.360 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| VFUNARY0 | public-Super-Server | 7218.399 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 2；预算耗尽；未完成数未知 | 否 |
| VFUNARY1 | public-4090server | 7500.431 | 超时：外层墙钟超时 | 不完整；终态快照 7；预算耗尽；未完成数未知 | 否 |
| VFWCVTBF16_F_F_V | public-Super-Server | 7501.244 | 超时：外层墙钟超时 | 不完整；终态快照 5712；预算耗尽；未完成数未知 | 否 |
| VFWMACCBF16_VF | public-Super-Server | 7500.652 | 超时：外层墙钟超时 | 不完整；终态快照 709；预算耗尽；未完成数未知 | 否 |
| VFWMACCBF16_VV | preston | 4322.996 | 出错：SMT 60 秒超时；extensions/FD/softfloat_symbolic.sail 26:6 - 26:17 | 不完整；终态快照 123；SMT错误≥1；未完成数未知 | 否 |
| VFWUNARY0 | preston | 7217.094 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 31；预算耗尽；未完成数未知 | 否 |
| VISG | public-4090server | 7500.283 | 超时：外层墙钟超时 | 不完整；终态快照 22；预算耗尽；未完成数未知 | 否 |
| VLRETYPE | public-Super-Server | 7322.285 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 220；预算耗尽；未完成数未知 | 否 |
| VLSEGFFTYPE | preston | 484.238 | 出错：SMT 60 秒超时；sys/vmem_utils.sail 165:7 - 165:21 | 不完整；终态快照 6；SMT错误≥1；未完成数未知 | 否 |
| VLSEGTYPE | public-4090server | 1493.225 | 出错：SMT 60 秒超时；sys/vmem_utils.sail 165:7 - 165:21 | 不完整；终态快照 6；SMT错误≥1；未完成数未知 | 否 |
| VLSSEGTYPE | public-4090server | 1322.942 | 出错：SMT 60 秒超时；sys/vmem_utils.sail 165:7 - 165:21 | 不完整；终态快照 6；SMT错误≥1；未完成数未知 | 否 |
| VLXSEGTYPE | public-Super-Server | 5381.545 | 出错：SMT 60 秒超时；core/range_util.sail 22:2 - 22:20 | 不完整；终态快照 3；SMT错误≥1；未完成数未知 | 否 |
| VSRETYPE | public-Super-Server | 7500.609 | 超时：外层墙钟超时 | 不完整；终态快照 378；预算耗尽；未完成数未知 | 否 |
| VSSEGTYPE | preston | 7348.639 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 74；预算耗尽；未完成数未知 | 否 |
| VSSSEGTYPE | public-4090server | 7353.563 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 23；预算耗尽；未完成数未知 | 否 |
| VSXSEGTYPE | public-Super-Server | 7335.317 | 超时：内部 120m 执行预算耗尽 | 不完整；终态快照 10；预算耗尽；未完成数未知 | 否 |

## 失败原因与超时分组

- 浮点18（11 条）：FVFMATYPE, FVVMATYPE, FWFTYPE, FWVFMATYPE, FWVTYPE, RFVVTYPE, VFNCVTBF16_F_F_W, VFWMACCBF16_VF, VFNUNARY0, VFWCVTBF16_F_F_V, VFWUNARY0。
- fflags条件（2 条）：VFUNARY0, VFUNARY1。
- seg（5 条）：VLRETYPE, VSSEGTYPE, VSSSEGTYPE, VSXSEGTYPE, VSRETYPE。
- VISG（1 条）：VISG。

其中 13 条由内部 `120m` 预算触发 `执行错误: Timeout(Timeout)`，另 6 条由 scheduler 的 `125m` 外限收尾。监督耗时包含启动与退出，故内部超时项可超过 7200 秒；这不算两小时内通过。scheduler 将内部 `Timeout(Timeout)` 显示为 error，本报告按真实原因统一归为超时。临时收取表曾把这 13 条计为错误，终验已更正；原始观察和更正依据保存在数据盘 `evidence/{observations.jsonl,classification-corrections.json}`，没有改原日志或重跑。

从现有日志能支持的疑似原因如下，均不当作单因素因果证明：

- 浮点算术与转换：FVFMATYPE、FVVMATYPE、FWVTYPE 的末次合并推演拒绝中分别有 145、105、157 次 `smt_error`，涉及 `ieee_operand_invalid`、浮点运算和 fflags；这些拒绝会回到普通执行，不等于相同数量的真实执行错误。重复求解和合并失败可能消耗预算。
- BF16：VFWCVTBF16_F_F_V 停止快照为 5712 个已保留终态、34405 次 fork、11728 次 `incompatible_state`；VFWMACCBF16_VF 为 709 个终态、1726 次同类拒绝。它们一直有进度，但状态分歧使枚举增长，是明确的规模线索。VFWUNARY0 另有 28 次 `step_budget` 拒绝；这是合并推演的局部限制，不是本批添加了 execution_limits。
- seg：VLRETYPE、VSRETYPE 分别有 204、406 次 `state_effect` 拒绝，访存副作用妨碍局部合并；VLRETYPE、VSSEGTYPE、VSSSEGTYPE 的结束调用栈经过 `checked_mem_* → phys_access_check → pmpCheck`，VSXSEGTYPE 的末次快照也含 PMP/PMA 相关拒绝。全符号 PMP、PMA、地址翻译检查是调查方向，当前没有对照实验量化各自成本。
- VISG：最后快照仅有 22 个终态、31 个已提交任务，合并推演拒绝只记录 `state_effect`/`retry_operand`，没有大量 `smt_error`；末尾有 encoding 阶段的 SMT 重放记录。因此不能仅凭本次超时断言 VISG 是路径数爆炸或内存不足。
- fflags 条件族中 VFUNARY0、VFUNARY1 用尽整条预算，其他三项因单次 SMT 超时退出；不能把整族都归为同一种停止原因。

这些统计来自停止前快照。全符号配置同时开放多个状态域，跨节点又存在共享负载，不能据此将超时单独归因于 satp、PMP、某个 CSR 或版本变化。

- SMT 60 秒超时，`extensions/FD/fdext_regs.sail 523:6 - 523:23`：FVVTYPE, FWVVTYPE, FVFTYPE, F_BIN_RM_TYPE_D。
- 内存保护／OOM，`未记录 Sail 位置`：FVFMTYPE。
- SMT 60 秒超时，`extensions/FD/fdext_regs.sail 523:2 - 527:3`：FWVFTYPE。
- SMT 60 秒超时，`extensions/FD/softfloat_symbolic.sail 27:6 - 27:17`：FWVVMATYPE, RFWVVTYPE。
- SMT 60 秒超时，`extensions/FD/softfloat_symbolic.sail 26:6 - 26:17`：VFWMACCBF16_VV。
- SMT 60 秒超时，`sys/vmem_utils.sail 165:7 - 165:21`：VLSEGFFTYPE, VLSSEGTYPE, VLSEGTYPE。
- SMT 60 秒超时，`core/range_util.sail 22:2 - 22:20`：VLXSEGTYPE。

12 条真实求解错误均为 `CheckSatAssuming` 的单次 SMT 超时：fflags 更新 5 条（`fdext_regs.sail:523`），浮点算术包装 3 条（`softfloat_symbolic.sail:26/27`），页表辅助 3 条（`vmem_utils.sail:165`），地址范围辅助 1 条（`range_util.sail:22`）。60 秒是配置的单次 SMT 上限，日志实际墙钟可超出；例如 VLSEGFFTYPE 记录 209.607 秒，不把它称为整个 clause 的两小时超时。

FVFMTYPE 在 preston 的 32GiB scope 内发生 OOM：`memory_events.oom=1`、`oom_kill=1`、`oom_killed=true`，监督耗时 2895.593 秒。它属于资源失败，不能据此声称再延长预算就能完成。

实际错误触发 scheduler 的单项保护后可出现 `cancelled=true`、退出 143；以错误日志与监督证据解释，不能当作用户取消或两小时超时。合并推演中的 `failure_reasons.smt_error` 单独出现不算真实执行错误。

## 证据、产物与适用限制

- 数据盘 `t1-fullsym-rerun/cases/CLAUSE/{scheduler-result.json,business-evidence.json,score.json}` 保存监督结果、处理后的业务摘要、错误位置和评分；`evidence/observations.jsonl` 保存约每五分钟一次的快照。原始完整日志由 scheduler 按 job/attempt 留存，`score.json` 记录 job_id。
- 已结束且确认退出的缓存，在保存 completeness／错误／路径摘要后只清理本任务的 `cache/CLAUSE`，不清理共享输入对象、旧实验或 T2。已在确认 33 条退出后清理本批所有路径缓存及 timeout-smt 诊断文件，记录见数据盘 `evidence/final-cleanup.json`。本批路径缓存模式没有自动生成 samples，也未额外运行样本导出或 judge，不能据此声称已认证旧样例。数据盘准备与结果记录合计约 2.2 MB，无二进制、IR 或 lib 副本。
- 前一轮因 daemon 已退出而未运行；该历史报告保留在数据盘 `evidence/pre-restart-report.md`。本轮用户告知 Claude 已恢复 daemon，随后继续跟踪同一组 ID，没有重复提交。
- 本轮没有 Git 写操作；主检出仅更新本报告，不修改状态表或其他已提交文件。
