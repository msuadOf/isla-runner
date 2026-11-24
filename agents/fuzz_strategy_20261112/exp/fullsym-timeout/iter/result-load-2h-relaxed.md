# 放宽逐路径超时后的两小时 LOAD

## 结论

**LOAD 在 7200 秒内未生成完整 DAG，也未发布 partial 缓存。** 已记录 6 条经检查的正常终态、0 条错误叶。`translateDataAddr@6` 的 7 个根全部成功，`vmem_read_addr@149` 的 7 个根中有 2 个成功、5 个在程序到限时仍在探索。日志中观察到的逐路径超时丢弃数为 0。 [退出记录][exit] · [求解日志][raw] · [根事件][roots]

## 退出与缓存

| 项目 | 结果 |
| --- | --- |
| 退出 | `exit.json` 的原因是 `program_limit`。监督器在第 7200 秒发送 SIGTERM，isarch 退出值为 `-15`，含收尾共 7201.576 秒。scheduler 确认执行并记录 `timeout / 124`，7500 秒外限未触发。 |
| 日志 | 无 panic 或栈溢出，scope 的 OOM 计数为 0。逐路径超时丢弃在日志中为 0。程序到限时未生成完成探索后的汇总，不能从 manifest 交叉确认该计数。末尾统计另有 4 次 `UnknownDeferredMode` 合并拒绝。 |
| 终态与缓存 | 正常终态 6 条，错误叶 0 条。`cache/LOAD` 未创建，`manifest*` 和 bincode 分片均不存在。6 条终态只留下日志计数，未写入缓存。 |
| 读回与抽样 | 缺少本轮缓存，无法用 `--path-cache-read ... --path-cache-encoding bin --path-cache-recompute-facts` 读回或用 `--check-samples` 抽样。 |
| 资源 | 产物大小按 600 秒采样，从 22.9 MB 增至到限前 121.7 MB。11 次栈采样均返回 0，峰值 RSS 为 13.67 GiB。scheduler 预约已归零，isarch 进程已退出，scope 已停止。 |

[调度结果][scheduler] · [调度收尾][ended] · [磁盘、RSS 与栈采样记录][monitor]

## 根结束时刻

日志共记录 54 个根开始、49 个根结束，其中 47 个成功、2 个部分提交前缀。下表的开始与结束以 isarch 启动为零点，由 5 秒轮询读取日志，记录值晚于事件实际发生时间。已完成根的用时取 isarch 的 `elapsed_seconds`，在途根的用时取结束信号触发的 `merge_inflight`。所有根的时间及结果见原始记录。 [根事件][roots] · [信号触发的在途快照][raw]

| 根 | task | 开始（秒） | 结束（秒） | 用时（秒） | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| `translateDataAddr@6` | 279 | 666.2 | 686.2 | 20.5 | 成功 |
| `translateDataAddr@6` | 276 | 711.2 | 736.2 | 20.6 | 成功 |
| `translateDataAddr@6` | 278 | 821.2 | 1041.3 | 219.0 | 成功 |
| `translateDataAddr@6` | 277 | 961.3 | 1186.3 | 223.8 | 成功 |
| `translateDataAddr@6` | 280 | 1001.3 | 1235.3 | 232.4 | 成功 |
| `translateDataAddr@6` | 274 | 1026.3 | 1255.3 | 227.4 | 成功 |
| `translateDataAddr@6` | 275 | 1076.3 | 1295.4 | 216.4 | 成功 |
| `vmem_read_addr@149` | 279 | 686.2 | 916.2 | 227.9 | 成功 |
| `vmem_read_addr@149` | 276 | 736.2 | 956.3 | 222.5 | 成功 |
| `vmem_read_addr@149` | 274 | 1260.3 | — | 5942.6 | 到限时在途 |
| `vmem_read_addr@149` | 278 | 1295.4 | — | 5908.6 | 到限时在途 |
| `vmem_read_addr@149` | 277 | 1370.4 | — | 5831.7 | 到限时在途 |
| `vmem_read_addr@149` | 275 | 1455.4 | — | 5747.7 | 到限时在途 |
| `vmem_read_addr@149` | 280 | 1495.4 | — | 5705.3 | 到限时在途 |

到限时，5 个在途长根最近登记的位置均为 `MemoryOpResult_add_meta<b>@1 / finish_arrivals`，步数为 372,540。最新位置记录已有 741–1079 秒未更新，因此只代表最近一次登记的位置。上轮用的是 Isla `33d18fcc` 和本机 T64，本轮是 Isla `f3f3da2e` 和 4090 T48，耗时差异不能单独归因于逐路径时限。 [本轮日志][raw] · [上轮记录](result-load-2h-bincode.md#第三次栈修复后2026-11-24)

## 受测版本与配置

- 从 `isarch` 建立独立工作树，冻结 Isla `f3f3da2e905d2529d7a101bb64b5a0ef76cea9b0`。使用 `cargo build --locked -j 16 --release --bin isarch` 构建，Rust 1.93.1。二进制复制到工作树的 `artifacts/load2h/isarch`。源码未改。 [构建日志][build]
- 复用第三次两小时 LOAD 的 `rv64d.ir` 和 `scenario-B-retry.toml`，逐字节一致。IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，TOML SHA-256 为 `3642f7aad24e66887a652c9f2be1263a4d69e5ae1cd26e3903e10dd0841f43f7`。 [上轮结果](result-load-2h-bincode.md#第三次栈修复后2026-11-24)
- 使用 `solve-state --clause=LOAD --timeout 7200s` 和 `--path-cache-only --path-cache-write cache/LOAD --path-cache-format bin`。符号标量入口、P-F 和有限域直接求值开启，`partial_commit_prefix` 和各 `partial_commit_*` 开启，阶段 2／3／4 和 P-G 沿用缺省关闭。探索限制沿用原不限设置。环境保留 `ISLA_STATS=1`、`ISLA_PATH_ACCOUNT=1` 和 `RUST_BACKTRACE=1`。 [实参][argv] · [场景配置][config]
- 队列只允许 `public-4090server`。节点实际有 48 个逻辑核，故 `-T 48`。程序限时 7200 秒，调度外限 7500 秒。scheduler 单项 RSS 限额和 scope 的 `MemoryMax` 均为 96 GiB。节点物理内存约 62.5 GiB，开跑时可用约 50 GiB。节点无 `/data1`，任务所在可写文件系统开跑前剩余 4,516,536,520,704 字节。每 600 秒检查产物大小，阈值 120,000,000,000 字节。 [调度任务][task] · [重试队列][batch]
- 4090 缺少本机的官方 Z3 安装路径，且两机 glibc 分别为 2.35 和 2.43。用 scheduler 的 ELF 依赖打包逻辑将本机官方 Z3 `d6c9b4fbb`、glibc loader 和所需动态库随任务传送，isarch 在 attempt 内从该目录加载。首次派发的脚本误从调度器缓存读取 `argv.json`，在 isarch 启动前退出。随后把工作目录来源改为 scheduler 提供的 cwd，在同一节点重新提交。 [启动失败记录][first] · [采集脚本][wrapper]

运行期间，仓库提交 `8c02757c` 收入了报告草稿。最终结果和状态摘要留在当前工作区。

[build]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/build.log
[argv]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/argv.json
[config]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scenario-B-retry.toml
[task]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/task.json
[batch]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/batch-retry.json
[first]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scheduler-run/results.jsonl
[wrapper]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/run-load.py
[scheduler]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scheduler-retry/results.jsonl
[ended]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scheduler-retry/ended.json
[exit]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/exit.json
[monitor]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/monitor.jsonl
[raw]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log
[roots]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/roots.jsonl
