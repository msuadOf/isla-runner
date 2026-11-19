

## 整条 clause 运行

**结论：PMP 通过后，本轮明确观测到的下一个慢点是 PMA 范围匹配的真实查询，首先卡在 `range_subset`（`sail-riscv/model/core/range_util.sail:22`），随后也有 `matching_pma_bits_range`（`sys/pma.sail:112`）的慢查询。STORE 约 226 秒触发 32 GiB scope OOM；LOAD 数据足够后提前取消。两者各完成 32 次 PMP 的完整 64 轮提交，但正常终态均为 0，没有完整 DAG，不能签收整 clause ≤2h。**

### 输入、命令与停止选择

沿用冻结程序 `raw/lazy-z3-scope-20261117/inputs/isarch-lazy-scope`、完整 IR `../../cache/inputs/rv64d.ir`（以上路径以本报告位置为准，实际文件清单见 provenance）及 `raw/merge-iterate-20261116/inputs/current.toml`，不改 PMP、非对齐或字段域。历史 `source.json` 将该程序记为 `a286b00c` 加候选补丁；本轮只读确认候选工作树 HEAD 为 `96549e1687435cb2c6ca8a6f6780cc01c8348b7f`。没有重新构建或把当前 HEAD 当作二进制一致性的独立证明。Z3 沿用冻结的官方 d6c9b4fbb/5.4.0 库。下文源码行号均来自受测 IR 的文件表和 SourceLoc，并用 IR 内函数归属核对；当前 Sail HEAD 为 bddb0d29，`vmem_utils.sail` 已有后续变动，不能把冻结 IR 的行号直接当作当前 checkout 的同一段文本。

两条线都是 T32、`nodes:["public-4090server"]`、Default、defer/见证快路/lazy scope 开启，`ISLA_STATS`、`ISLA_PROFILE_SMT`、`ISLA_REGION_PROGRESS`、`ISLA_PROBE_ROUND_COST`、`ISLA_PROBE_QUERY_TIMINGS` 均为 1，启用 `--verbose -D s --merge-diagnostics summary --memory-stats`。请求 `--path-cache-write cache/{STORE,LOAD} --path-cache-format both --path-cache-only`，不加 `--smt-timeout`。共享 daemon 已有 `--continue-on-timeout --continue-on-error`；只通过既有 `append_queue.py` 追加两项，由 scheduler 串行调度到同一台 4090，未抢占或修改 PMP judge 的任务。

| clause | 提交前程序预算／scheduler 外限 | 实际 scheduler 墙钟 | 结束原因 |
| --- | --- | ---: | --- |
| STORE | 7200s／7500s | 226.083s | 原 32 GiB scope 内存保护，`oom=1, oom_kill=1` |
| LOAD | 首档 600s／900s | 195.651s | 178.090s 数据快照已能定位，定向取消，含调度及收尾 |

`--timeout` 是逐路径预算，因此包装另用 `/usr/bin/timeout --signal=TERM --kill-after=5s {7200,600}s` 限制整个进程。两种限时都在提交前记入 [计划](raw/whole-clause-20261117/plan.md)及任务 JSON。STORE 保持原内存保护，OOM 后不抬上限、不重跑；LOAD 取消前已得到 32 次目标提交、27 次同位置下游查询，按“数据够就停”不升 30/60 分钟。两线均仅在该节点执行一次，没有修改生产源码、基础配置或模型，也未执行 Git 写操作。

提交命令为 `python3 scheduler/scripts/append_queue.py --batch agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/whole-clause-20261117/batch.json`。准确 argv、全部环境变量和库输入见 [STORE 任务](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-task.json)、[LOAD 任务](raw/whole-clause-20261117/wholeclause-20261117-load-600s-r1-task.json)；[停止选择](raw/whole-clause-20261117/stop-decisions.json)保留取消命令与依据。

### 推进与结束情况

| clause | 最远轮号 | 完整 64 轮目标提交 | 首次／末次提交（探针秒） | 正常终态 | SailException 终态 | 完整 DAG |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| STORE | 64 | 32 | 81.811／122.180 | 0 | 9 | 无 |
| LOAD | 64 | 32 | 79.793／116.488 | 0 | 7 | 无 |

64 轮提交指 `pmpCheck@76` 的回边计数到 64 且随后出现 `region_commit`，不是只到第 64 轮。整条 clause 有模型异常终态，但没有正常完成的路径；异常构造子未逐条解析，不能拿这 9/7 个终态代表有效正常吞吐。最终观测的根区域结果为 STORE：success 183、solver_unknown 24、region_escaped 71、state_effect 8、未结束 4；LOAD：176、23、81、4、未结束 1。它们是**区域尝试**，不是 clause 的完整根路径。末尾未结束区域均为 `matching_pma_bits_range@22`。

32 次目标提交的出口检查中位 STORE/LOAD 为 22.195/20.423ms，提交中位 120.854/123.813ms；全部目标出口检查共 0.769/0.727 线程秒、提交共 3.899/3.942 线程秒。PMP 推演自身仍需时间，但出口检查和提交不是本轮下游等待的主要部分。

### 耗时分账

下表以逐线程事件区间重建，同一线程的重叠区间只计一次；分母为 `T32 × 实际 scheduler 墙钟`，再除 32 得到等效墙钟秒。**这表示 32 个 worker 的时间容量分配，不是串行阶段相加的实际经过时间。** 已返回查询按其开始/结束时间归属；退出、收尾、未返回调用、未观测的 solver 操作等留在“其余／未观测”，不能把它们全部称作 Z3 check。入口准备成本按首轮/尾段计时补入，属于近似时间重建，细小差异不解释为性能差异。

| 归属 | STORE 等效秒／占比 | LOAD 等效秒／占比 |
| --- | ---: | ---: |
| 区域内展开及入口准备 | 83.157／36.78% | 75.429／38.55% |
| 出口义务、检查与提交 | 0.166／0.07% | 0.163／0.08% |
| PMP 提交后、同执行上下文已返回的真实查询 | 63.948／28.29% | 43.634／22.30% |
| 其它已返回真实查询 | 24.571／10.87% | 8.308／4.25% |
| step_budget 失败 | 0／0%（本窗口未观测到） | 0／0%（本窗口未观测到） |
| 必需查询被拒的区域尝试 | 0.550／0.24% | 1.235／0.63% |
| 其余／未观测／未返回 | 53.691／23.75% | 66.882／34.18% |

PMP 后同上下文的查询位置全部是 `range_subset`。仅这些**已返回**查询的实际墙钟区间并集，STORE 为 123.663 秒，占整次 226.083 秒的 **54.70%**；LOAD 为 96.209 秒，占 195.651 秒的 **49.17%**。区间并集表示“至少一个 worker 在查询”的实际经过时间，与上表的容量占比口径不同。

| 查询位置（Sail 函数／源码） | STORE 次数／累计线程秒／最大秒 | LOAD 次数／累计线程秒／最大秒 |
| --- | ---: | ---: |
| `range_subset`，`sail-riscv/model/core/range_util.sail:22:2` | 31／2046.337／117.110 | 27／1396.298／92.774 |
| `matching_pma_bits_range`，`sail-riscv/model/sys/pma.sail:112:6` | 9／659.097／97.068 | 1／72.118／72.118 |
| `vmem_write_addr`，`sail-riscv/model/sys/vmem_utils.sail:191:28` | 3／49.636／29.371 | 0 |
| `vmem_write_addr`，`sail-riscv/model/sys/vmem_utils.sail:189:21` | 6／30.538／21.173 | 0 |
| `vmem_read_addr`，`sail-riscv/model/sys/vmem_utils.sail:141:28` | 0 | 5／95.019／32.980 |
| `vmem_read_addr`，`sail-riscv/model/sys/vmem_utils.sail:138:21` | 0 | 10／47.408／20.897 |

表内后五行取全日志已返回查询，不冒称它们都有跨 fork 的 PMP 提交身份关联；同上下文标记在 `task_restore` 时清空。两处 PMA 查询合计 STORE/LOAD 2705.434/1468.416 线程秒，占各自 T32 时间容量 37.40%/23.45%，包含于前一张表，不重复相加。`range_subset` 的返回样本中位为 **65.634/47.492 秒**，且均没有 SMT timeout；全量逐次位置、起止时间、耗时和关联标记在 [STORE checks.csv](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-checks.csv)、[LOAD checks.csv](raw/whole-clause-20261117/wholeclause-20261117-load-600s-r1-checks.csv)。

冻结 IR 中 `matching_pma_bits_range` 在 `sys/pma.sail:112` 调用 `range_subset`；后者在 `core/range_util.sail:22` 比较访问范围与 PMA 范围。这解释了位置所属的操作；本轮没有证明慢查询内部究竟多少时间花在位爆破、搜索或其它 Z3 工作上。

### 预算失败与必需查询拒绝的位置

本窗口两线均未记录到已结束的 `step_budget` 根区域，`pt_walk@157/@210/@226` 的预算失败计数均为 0；冻结 IR 将这三个起点分别映射到 `sail-riscv/model/sys/vmem.sail:104:4`、`:116:6`、`:124:8`。不能把它解释为页表阻塞被修复：本轮在 PMA 链路已受内存/观察窗口限制，没有完整跑到所有后续工作。

| 必需查询拒绝位置 | STORE 次数／本类占比／根线程秒 | LOAD 次数／本类占比／根线程秒 |
| --- | ---: | ---: |
| `get_X`：实际阻塞 `sail-riscv/model/core/regs.sail:283:9`（区域起点 @16，281 行） | 12／50.00%／17.411 | 9／39.13%／39.267 |
| `split_misaligned`：实际阻塞 `sail-riscv/model/sys/vmem_utils.sail:87:31`（区域起点 @11，84 行） | 12／50.00%／0.188 | 14／60.87%／0.238 |

分别记录 General 请求 12/9 次、RangeProof 请求 12/14 次。`solver_unknown` 在这里是 defer 主动拒绝必需查询，不能记成 Z3 超时。计数分母为各自 24/23 次必需查询拒绝；根线程秒来自最后完整 timing snapshot，与逐事件重建有亚毫秒级差异。[失败位置明细](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-failures.csv)及 LOAD 同名文件包含 IR 指令和源码位置。

### RSS 与保护

| clause | RSS 采样趋势（近似探针秒 → GiB） | 已采样 HWM | 保护结果 |
| --- | --- | ---: | --- |
| STORE | 15.8→2.114，76.0→7.511，131.5→13.796，181.1→20.543，211.3→29.908 | 29.908 GiB | 226.083s，32 GiB scope OOM，oom_kill=1 |
| LOAD | 15.8→2.459，76.0→7.695，120.4→11.994，151.1→18.855，178.1→21.213 | 21.213 GiB | 主动取消，scope OOM=0 |

STORE 后段 RSS 增长加快。采样峰低于保护上限是因为两次采样之间触发 OOM，不能据此否定保护证据；scope 也不等同于单进程 VmRSS。内存记录没有独立时钟，表中时间关联到最近探针事件，故仅为近似；没有用它精确拟合增长斜率。全部 `--memory-stats` 分账保留在原始日志；这些逻辑容量估计排除了 Z3 opaque storage 等项目，不能加总成 RSS，也不能据此断言增长全部属于 Z3。

### 判断、未验证项与收尾

此前“PMP 提交后有 22–26 秒查询”的方向得到确认，并在本轮扩大为几十至上百秒；位置现在明确到 PMA 范围匹配。`get_X`/`split_misaligned` 的必需查询拒绝也仍存在。此前 `pt_walk` 预算失败没有在本轮窗口重现，仍是未解决且本轮不足以重新评定的后续问题。

LOAD 的目标推演和已返回下游查询样本比 STORE 短，STORE 先触发内存保护，与“暂把 STORE 当复杂线”的粗判相容；但正常终态都为 0，截止时间不同、查询有删失，也没有重复试验，**不能据此确认整 clause 的复杂度排序或加速比**。没有更换两条线的预算。

两项退出码均为 143，分别来自 scope OOM 与定向取消。未观测到 panic、执行错误行或路径超时行，不等于无未完成路径：强制结束已明确留下未完成工作。请求了双格式路径缓存，但结束后没有缓存文件或 manifest，因此无 DAG 可用于完整性检查；没有执行 judge，也不替并行语义任务签收。probe 三类上限均未触发 truncation；最后 timing snapshot 早于最终退出，未返回查询仍存在，分账保留 23.75%/34.18% 的未知项。

本轮只新增报告、任务与分析/采集文件，不提交、不合并、不 push、不移动 gitlink。scheduler 已逐项确认 `execution_confirmed=true`、`retrieval=complete`、`remaining_group_cleanup=false`，本轮两项无在途或排队。未删除远端目录，未干预其他任务。[退出审计](raw/whole-clause-20261117/exit-audit.json)、[STORE scheduler 结果](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-scheduler.json)、[LOAD scheduler 结果](raw/whole-clause-20261117/wholeclause-20261117-load-600s-r1-scheduler.json)保存 OOM/取消证据。

完整数据见 [汇总表](raw/whole-clause-20261117/tables.json)、[STORE 汇总](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-summary.json)、[LOAD 汇总](raw/whole-clause-20261117/wholeclause-20261117-load-600s-r1-summary.json)；原始日志、RSS CSV、任务定义和取回/分析脚本均在 `raw/whole-clause-20261117/`。后续聚焦对象是带完整 PMP 前提的 PMA 真实查询及其内存增长；本轮不实施新机制。
