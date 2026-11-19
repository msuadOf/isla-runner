## STORE 64GiB 整条运行（本机）

**结论：本机实际执行一次 STORE，仍未收敛；scope 约 125 秒触到 64 GiB，约 182 秒发生 OOM，scheduler 在 188.841 秒完成收尾，退出码 137。PMP 完整 64 轮提交 32 次，之后推进到 PMA／物理访问检查，但正常终态 0、SailException 终态 9，无完整 DAG。本次 64 GiB 条件下未达成整条 STORE ≤2h 的目标；延长到原外限不能挽回已经发生的内存失败。**

上一节“STORE 64GiB 整条运行”保留为原 4090 预检记录。本节依据最新 [brief 的节点变更](brief-store-64g.md)，只在本机运行，不更改其历史结论。

### 准入、冻结输入与实际启动

2026-11-17 23:08:18（北京时间）预检本机，scheduler 实际节点名为 `public-Super-Server`，来自 `scheduler/nodes.conf` 的 `local=true` 条目；简报提到的 `scheduler/config/` 下没有节点条目，因此采用实际生效配置，不改配置文件。物理内存 **247.444 GiB**，可用 **201.378 GiB**，128 核；两秒差分采样空闲约 **122.85 核**，扣除 scheduler 静态预留、已有 8 核预约及外部负载后准入余量约 **113.84 核**，满足 T32。见 [本机预检](raw/store-64g-20261117/local-preflight.json)。

沿用原 [STORE 任务](raw/whole-clause-20261117/wholeclause-20261117-store-7200s-r1-task.json) 的冻结 `isarch-lazy-scope`、完整 `rv64d.ir`、`current.toml`、T32、defer／见证快路／lazy scope、全部原诊断、`--memory-stats` 和双格式 `--path-cache-write`，不加 `--smt-timeout`。程序来源仍是原冻结候选；没有重新构建或把当前源码 HEAD 当成本次二进制版本。实际 [任务定义](raw/store-64g-20261117/store64g-local-20261117-7200s-r3-task.json) 与 [来源说明](raw/store-64g-20261117/provenance.json) 保留完整参数。

提交前已明确程序限时 **7200 秒**，包装 `timeout --signal=TERM --kill-after=5s 7200s`，scheduler 外限 **7500 秒**；通过共享 daemon 提交，固定 `nodes:["public-Super-Server"]`，daemon 的 `--continue-on-timeout --continue-on-error` 均已确认。没有提交到 4090／preston，也没有修改或取消 PMA 查询重放任务。

本机节点的 scheduler `memory_guard` 为 `none`。沿用此前 `mem-run` 的显式 scope 做法，在本任务包装中设置 `MemoryMax=68719476736`、`MemorySwapMax=0`；另用本任务 `jobs` 覆盖将 RSS 轮询上限设为同一 64 GiB，避免默认 32 GiB 提前结束。实际 scope 属性已核实，[包装脚本](raw/store-64g-20261117/local-launch-7200-64g-v2.sh) 和 [单任务资源记录](raw/store-64g-20261117/local-resource-policy.json) 可复核；没有修改 scheduler 通用默认。

启动前有两项失败，均未进入 STORE：r1 的本机目录未铺设输入链接，0.285 秒以 127 退出；补齐链接后，r2 的旧包装属性 `MemoryOOMGroup=yes` 被本机 `systemd-run` 拒绝，0.284 秒以 1 退出。r3 使用 scheduler 原生 scope 同样支持的 `MemoryMax`／`MemorySwapMax`，完成本轮唯一一次实际 STORE 执行。两项启动失败原样保留，未冒充探针数据。scope 名称沿用 `isla-store64g-local-20261117-r1.scope`，实际执行队列 ID 为 `store64g-local-20261117-7200s-r3`；不是三次 STORE 重跑。见 [本机计划与启动记录](raw/store-64g-20261117/local-plan.md)。

### 内存曲线、观察窗口与增长类别

`--memory-stats` 的进程 RSS 如下；时间关联到紧邻的 probe 事件，为近似探针秒，不是独立内存时钟：

| 近似秒 | 15.18 | 30.21 | 44.98 | 60.40 | 75.41 | 90.45 | 105.50 | 120.49 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 进程 RSS（GiB） | 4.441 | 7.735 | 13.584 | 17.950 | 26.371 | 44.888 | 54.886 | 62.021 |

有独立采样时刻的 scope 曲线为：8.60s／2.816 GiB，38.67s／10.324 GiB，64.21s／18.536 GiB，79.24s／28.045 GiB，94.27s／47.041 GiB，124.34s／63.748 GiB，125.36s／64.000 GiB。8.60–38.67s、49.18–79.24s、79.24–94.27s 的区间增长约 **14.98、27.24、75.85 GiB/min**；这是各窗口端点斜率，不是全程线性拟合。RSS 的 75.41–90.45s 近似增长也约 74 GiB/min。详见 [scope 曲线 CSV](raw/store-64g-20261117/local-scope-memory.csv) 与 [逻辑分账 CSV](raw/store-64g-20261117/local-logical-memory.csv)。

| 观察窗口 | 推进与内存判断 |
| --- | --- |
| 0–45 秒 | 29.676–41.545 秒完成全部 32 次 PMP 64 轮提交；开始返回 PMA `range_subset` 查询，RSS 已约 13.6 GiB，无正常终态／DAG |
| 45–90 秒 | 更多 PMA 查询返回并进入后续检查；RSS 从约 13.6 增至约 44.9 GiB，增长加快，仍无正常终态／DAG |
| 90–125 秒 | 可观测到 `pmaCheck`／`phys_access_check` 的查询或必需查询拒绝；RSS 继续增至约 62 GiB，scope 达 64 GiB |
| 125–182 秒及收尾 | scope 被上限压住，出现大量 `memory.events:max` 和回收扫描；最后 probe 在 133.243 秒，之后没有新的正常终态或完整根路径证据。约 182 秒 scope OOM，188.841 秒 scheduler 收尾 |

触线后的平台不能解释为自然收敛：170.43 秒样本中 `memory.events:max=656924`，`pgscan_direct=78162548`，匿名内存约 63.87 GiB；当时 `oom_kill=0`，随后 systemd 明确记录本 scope `Result=oom-kill`，峰值 **68,719,476,736 字节**。最后一次外部进程 RSS 约 **63.892 GiB**；日志采样 HWM 62.021 GiB 低于峰值是采样停止较早，二者不矛盾。见 [逐次原始观测](raw/store-64g-20261117/local-observations.jsonl)、[scope 最终属性](raw/store-64g-20261117/local-scope-final.txt) 与 [scope 日志](raw/store-64g-20261117/local-scope-journal.txt)。

| `--memory-stats` 逻辑类别 | 首次 → 最后（GiB） | 净增长（GiB） | 窗口内峰值（GiB） |
| --- | ---: | ---: | ---: |
| 活动执行帧 | 0.0057 → 2.1790 | **2.1733** | 2.1790 |
| 活动 checkpoint | 0.0046 → 0.4195 | 0.4148 | 0.4195 |
| 活动 solver 容器 | 0.0003 → 0.6412 | 0.6410 | 1.5691 |
| 排队帧／checkpoint | 0 → 0.0787／0.0158 | 0.0787／0.0158 | 同末值 |
| resident 路径 | 0.0015 → 0.0015 | 0 | 0.0015 |

可观测逻辑类别中，活动执行帧净增长最大；resident 始终 9 条，没有新增正常终态带来的 resident 增长。逻辑 census 的活动样本可能陈旧，最大年龄约 75.2 秒，各类别可能重叠，并明确排除 Z3 opaque storage、分配器及 region work-stack 等。因此不能将这些列相加拟合 RSS，也不能把差额全部归给 Z3；本轮没有逐对象确认 64 GiB 的所有者。

### 最远推进与 PMA 后续查询

最远轮号 64，完整目标提交 **32 次**；目标出口检查中位 **8.433ms**、累计 0.256 线程秒，提交中位 **52.403ms**、累计 1.810 线程秒。出口检查／提交不是本窗口主要耗时。

最外层**区域尝试**的已结束结果为 success 199、solver_unknown 35、region_escaped 81、state_effect 4，另有 4 项未结束。这说明存在完整结束的区域尝试，不能把它们解释成整条 STORE 根路径完成。正常终态 **0**，SailException 终态 **9**，异常构造子未逐条分类；没有整条正常根路径完成证据。结束时没有缓存文件或 manifest，故无完整 DAG，也没有可用于完整性／judge 验收的新缓存。

下表按冻结 IR 的 Sail 源码位置统计**全日志已返回**的查询；单位为秒，P90/P95 使用线性插值。`range_subset` 的 32 条有同执行上下文的 PMP 提交关联，`task_restore` 后关联清空；其余行不强行绑定到某次 PMP 提交，也不代表所有路径必经的串行步骤。

| 查询位置（`sail-riscv/model/` 下） | 次数 | 中位／P90／P95／最大秒 | 累计线程秒 |
| --- | ---: | --- | ---: |
| `range_subset`，`core/range_util.sail:22:2` | 32 | 23.188／37.462／47.267／82.534 | 807.948 |
| `matching_pma_bits_range`，`sys/pma.sail:112:6` | 33 | 36.189／57.207／64.539／71.115 | 1207.406 |
| `pmaCheck`，`sys/mem.sail:83:4` | 30 | 12.801／20.697／29.373／33.363 | 378.408 |
| `pmaCheck`，`sys/mem.sail:86:18` | 19 | 1.570／10.986／12.830／18.091 | 79.526 |
| `pmaCheck`，`sys/mem.sail:91:8` | 4 | 0.104／9.573／11.599／13.626 | 13.921 |
| `phys_access_check`，`sys/mem.sail:181:5` | 6 | 1.579／2.996／3.062／3.128 | 9.556 |
| `phys_access_check`，`sys/mem.sail:182:5` | 2 | 6.732／12.008／12.668／13.327 | 13.465 |
| `vmem_write_addr`，`sys/vmem_utils.sail:191:28` | 5 | 1.896／7.246／8.339／9.433 | 18.545 |
| `vmem_write_addr`，`sys/vmem_utils.sail:189:21` | 10 | 0.449／1.399／2.977／4.556 | 8.473 |

最后 4 个未结束区域为 `matching_pma_bits_range@22` 三个、`phys_access_check@5` 一个；最后事件显示仍在 execute 阶段。未返回查询及 OOM 前的回收停滞没有完整耗时样本，不能据表中返回分布判断它们已解决。完整分布及逐次事件见 [查询 CSV](raw/store-64g-20261117/store64g-local-20261117-7200s-r3-checks.csv)、[汇总](raw/store-64g-20261117/store64g-local-20261117-7200s-r3-summary.json) 与 [补充分账表](raw/store-64g-20261117/local-tables.json)。

### 耗时分账与必需查询拒绝

沿用上一轮分析口径：逐线程区间去重，以 **32 × 188.841 秒**为分母，再除 32 得到等效秒；不是把并发阶段当作串行实际经过时间。仅已返回查询有完整区间，未返回查询、收尾与未观测操作留在未知项。

| 归属 | 等效秒 | T32 时间容量占比 |
| --- | ---: | ---: |
| 区域内展开与入口准备 | 47.148 | 24.97% |
| 出口义务、检查与提交 | 0.082 | 0.04% |
| PMP 后同上下文已返回查询 | 25.248 | 13.37% |
| 其他已返回真实查询 | 54.563 | 28.89% |
| 必需查询拒绝的区域尝试 | 0.366 | 0.19% |
| step_budget 失败 | 0（本窗口未观测） | 0% |
| 其余／未观测／未返回 | 61.432 | **32.53%** |

两处 PMA 范围位置合计 **2015.354 线程秒，占 33.35%**，已包含在表中，不重复相加。仅 `range_subset` 已返回查询的实际墙钟区间并集为 **85.713 秒／45.39%**；这表示至少一个 worker 正在该查询的经过时间，与容量占比口径不同。不能把未知的 32.53% 全记成 Z3 check 或 PMA 耗时。

| 必需查询实际拒绝位置 | 次数／本类占比 | 所属根区域／最后 snapshot 根线程秒 |
| --- | ---: | --- |
| `core/regs.sail:283:9` | 12／34.29% | `get_X@16`／8.957 |
| `sys/vmem_utils.sail:87:31` | 12／34.29% | `split_misaligned@11`／0.137 |
| `sys/mem.sail:86:18` | 10／28.57% | `pmaCheck@3`／2.171 |
| `sys/mem.sail:184:10` | 1／2.86% | `phys_access_check@5`／0.453 |

共 **35 次**拒绝，其中 General 23、RangeProof 12；这是 defer 拒绝必需查询，不是 SMT timeout。根区域的起点位置与实际拒绝位置分开记录，详见 [失败位置 CSV](raw/store-64g-20261117/store64g-local-20261117-7200s-r3-failures.csv)。`pt_walk@157/@210/@226` 的 step_budget 在本窗口均未重现，不能据此宣布页表预算问题已解决。源码行号均按受测冻结 IR，不改署当前 Sail checkout。

### 与上一轮比较、限制与退出确认

原 4090／32 GiB STORE 是 226.083 秒 scope OOM，本机／64 GiB 是 scope 181.767 秒 OOM、scheduler 188.841 秒退出；两轮各 32 次 PMP64 提交、正常终态 0、无 DAG。`range_subset` 返回样本由 31 条／中位 65.634 秒变成 32 条／23.188 秒，`matching_pma_bits_range` 由 9 条返回增至 33 条，本机新增观测到 `pmaCheck`／`phys_access_check` 的必需查询拒绝。这说明本次确实看到了更多下游工作，仍被内存和 PMA／物理检查阻塞。

节点、CPU、内存上限与实际执行轨迹同时不同，不能计算单独提高内存的加速比，不能用较早 OOM 断言 64 GiB 反而更差，也不能预测更大内存下必然失败。本次已经证明的是：**冻结程序在本机 T32／64 GiB 下未自然收敛且未完成**。完整 clause 的实际完成时间、全部路径覆盖、未完成路径总数、全部内存所有者及 PMP 开启侧 judge 语义仍未验证。日志未发现 panic、执行错误行或路径超时行，probe 未触发 truncation；强制 OOM 留下未完成工作，不能签“无未完成路径”或完整性 PASS。

scope 在北京时间 **23:10:52–23:13:54** 运行，systemd 明确记录 OOM；包装于 **23:14:01** 返回 137。因为本机采用任务内部 scope，scheduler 将任务记录为 `FAILED/task_error`，没有自动分类成原生 `rss_resource_terminated`；OOM 原因由 scope 独立证据确认，不是单凭 137 猜测。没有为收集更多数据再次运行或增加资源。

三项 scheduler 请求均已确认 `execution_confirmed=true`、`retrieval=in_place`、`remaining_group_cleanup=false`；实际 isarch PID 已消失，scope ControlGroup 为空，本路无排队或在途工作。本轮临时 `jobs` 资源覆盖已移除，未改源码、模型、基础配置、scheduler 通用默认或 gitlink，无 Git 提交／合并／push，未干预其他会话。见 [退出审计](raw/store-64g-20261117/local-exit-audit.json)、[scheduler 实际结果](raw/store-64g-20261117/store64g-local-20261117-7200s-r3-scheduler.json)、[资源覆盖清理](raw/store-64g-20261117/local-resource-cleanup.json)。

本章节写入前重读最新 `result.md`，只追加本章节，保留上一次预检章节和全部既有正文。后续可在现有并行 PMA 查询调查中处理范围／物理访问查询与内存增长；本任务不实施新机制或擅自扩大到更高内存。
