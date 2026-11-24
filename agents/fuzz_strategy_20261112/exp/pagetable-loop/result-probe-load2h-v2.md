# T1 LOAD 两小时缓存的 fuzz/main 读回探针（v2）

## 结论

**缓存可由 fuzz/main 成功读回，但本轮未导出 corpus。** 两个 120 秒对照均在 `public-4090server` 读回 6 条路径、21 个片段，并完成缓存校验和 DTO 重建；随后在导出阶段以 124 超时，未生成 `export-complete.json` 或 `sampling-summary.json`，也没有 corpus entry。

因此目前没有 `classes_total`、`original_ok`、`replaced`、`empty_in_domain` 或 `budget_exhausted` 的数据，不能与 merged-run LOAD 的“64 类抽样、6 个 corpus entry”作数量比较，也没有证据将此缓存接入四臂实验。

120 秒后按逐级放宽规则登记了两项 300 秒重试；共享 scheduler 在第一项写入 driver SQLite 时发生 `database is locked`，其后等待 proxy 收尾超时而退出，两个条目均被取消（130）。已按 brief 只重启一次；重启后的 4090 预检报“节点被其他 controller 占用”，故 300 秒重试尚未实际运行。未改缓存、源码或 scheduler 代码。

## 已完成的 120 秒对照

| 设置 | 程序／外限 | 实际耗时 | 读回 | 结果 |
| --- | --- | ---: | --- | --- |
| `domain_witness=true` | 120／150 秒 | 120.257 秒 | 6 paths、21 segments、DTO equal | 124 超时；0 corpus entry |
| `domain_witness=false` | 120／150 秒 | 120.217 秒 | 6 paths、21 segments、DTO equal | 124 超时；0 corpus entry |

两项均为 `-T 32`、显式 `nodes:["public-4090server"]`，使用 T1 同目录的 `rv64d.ir`、`scenario-B-retry.toml` 与只读 bincode 缓存。读回阶段的时间如下：

| 设置 | manifest | binary read | validate | DTO rebuild |
| --- | ---: | ---: | ---: | ---: |
| `domain_witness=true` | 0.404 s | 1.033 s | 9.890 s | 2.265 s |
| `domain_witness=false` | 0.395 s | 1.147 s | 9.527 s | 2.404 s |

两个 fetched archive 中均有空的 `corpus/initial-corpus.jsonl`；`domain_witness=true` 的 `corpus/domain-witness.jsonl` 同样为空。二者都没有完成摘要，故不能把空文件解释成“守卫类为零”。

## 调度器阻塞记录

- 首次 300 秒批次的第一项已获 4090 执行证据，但 daemon 在 `export_driver_result` 建立 `driver_results` 表时收到 `sqlite3.OperationalError: database is locked`；随后 proxy 等待 40 秒超时，controller 退出码为 1。
- 依 brief 重启一次后，daemon 已就绪；4090 预检报 `native worker: 节点被其他 controller 占用`，节点暂停接单。本轮不重启第二次、不删除 owner 锁、不修改 scheduler，也不改投本机或 preston。
- 因此 300 秒重试没有可用的程序耗时或导出数据。恢复条件是占用 4090 的 controller 结束并使该节点通过预检；届时应以新的队列 ID 重提两项 300 秒任务，再按 10／20 分钟阶梯决定是否继续，保持总程序时间不超过一小时。

## 原始证据

- 任务定义、采样域和 120／300 秒队列：`raw/probe-load2h-v2/`。
- 已取回的 120 秒远端产物：`raw/probe-load2h-v2/domain-witness-120s-fetch.tar.gz` 与 `raw/probe-load2h-v2/baseline-120s-fetch.tar.gz`。
- 共享 controller 的崩溃尾部在 `scheduler/runtime/daemon/run/controller.log`；它是运行时证据，未改写。

## 补充（2026-11-24，本机 600 秒补跑）

调度器当天又因 sqlite `database is locked` 崩过一次；重启后 4090 被另一个 controller 的 worker 占着（`owner.lock` 由别人的 stage3 任务持有），派不上去。已把本探针的两项从队列撤掉，改在本机直接跑（`-T 64`，程序限时 600 秒，外限 `timeout` 同值，同一份新二进制与同一份缓存，数据在 `raw/probe-load2h-local/`）。

| 设置 | 耗时 | 结果 |
| --- | ---: | --- |
| `domain_witness=true` | 608.9 秒（124 超时） | 读回成功；0 个 `[CORPUS_EXPORT]` 路径完成；`initial-corpus.jsonl`、`domain-witness.jsonl` 为空 |
| `domain_witness=false` | 608.4 秒（124 超时） | 同上 |

结论：缓存的 6 条路径一条都没在 10 分钟内完成 `class_cap=1` 的导出（每条路径单线程，`-T 64` 也不会更快）。这份缓存的路径比现有 LOAD 缓存重得多，当前导出方式拿不到 corpus entry，所以暂不适合接进四臂实验。要继续只能给更长时限（20～30 分钟），或先看单条路径的耗时分布；未做。
