# SS 整场停止的 60 秒发布门槛复验

## 结论

**（a）四场均在到限后 60 秒内发布 partial manifest。** 最慢的是原始日志直写 `/data1` 的 LOAD，到限后 59.50 秒首次看到正式文件，离发布门槛约 0.50 秒。该场在到限后 60.20 秒退出。按程序自身计时，末次目录同步已在第 359.706 秒的停止汇总之前完成。四场均由 isarch 自行退出 124，scheduler 确认进程收尾。用同一二进制读回四份缓存，四场读回都退出 0。 [计时与调度汇总][summary] · [最慢场原始日志][slow-log]

## 四场实测

到限秒均为进程启动后的第 300 秒。发布与退出列依次给出从进程启动、从到限起算的秒数。本机时间为 UTC+8。发布探针约每 0.20 秒检查正式 `manifest.json`，取首次可见时间。缓存写出阶段额外包含发布后同步目录的时间。

| 指令 | 原始日志 | 到限时间 | 发布秒／到限后秒 | 退出秒／到限后秒（码） | 正常终态／`ProgramStop` |
| --- | --- | --- | ---: | ---: | ---: |
| LOAD | `/dev/shm` | 09:26:16.181 | 305.09／5.09 | 307.03／7.03（124） | 1／6 |
| STORE | `/dev/shm` | 09:26:46.299 | 302.08／2.08 | 302.69／2.69（124） | 1／5 |
| LOAD | `/data1` | 09:31:28.356 | 359.50／59.50 | 360.20／60.20（124） | 3／4 |
| STORE | `/data1` | 09:31:58.429 | 302.05／2.05 | 302.42／2.42（124） | 1／7 |

四份 manifest 均记录 `partial`、`stop_reason=program-timeout` 和 0 条执行错误路径。 [LOAD 内存盘 manifest][load-shm-manifest] · [STORE 内存盘 manifest][store-shm-manifest] · [LOAD 数据盘 manifest][load-data1-manifest] · [STORE 数据盘 manifest][store-data1-manifest]

## 缓存读回

用同一二进制执行 `--path-cache-read <缓存目录> --path-cache-encoding bin solve-state --clause=<指令>`。四场均完成 manifest 与分片校验，重建结果均为 `dto_equal=true`。

| 指令与原始日志位置 | 读回退出码 | 读回耗时（秒） | 重建路径／分段 |
| --- | ---: | ---: | ---: |
| LOAD · `/dev/shm` | 0 | 16.06 | 1／8 [读回结果][read-load-shm] |
| STORE · `/dev/shm` | 0 | 11.80 | 1／5 [读回结果][read-store-shm] |
| LOAD · `/data1` | 0 | 40.33 | 3／11 [读回结果][read-load-data1] |
| STORE · `/data1` | 0 | 12.15 | 1／5 [读回结果][read-store-data1] |

四场发布结束后，本机 scheduler 的核数已被其他任务预约。撤回了尚未派发的四项读回，改用前台短测，外限 30 秒。数据盘 LOAD 首轮读回已重建 3 条路径，后续恢复求解器检查点触及外限。该读回复验用 60 秒外限并正常退出，四场发布计时来自原始运行。 [撤回记录][readback-cancelled] · [首次读回日志][readback-30s] · [完整读回命令][readback-argv]

## 最慢阶段与 D 状态

日志直写 `/data1` 的 LOAD 在到限后约 58.93 秒才创建缓存目录，时刻取自目录创建后生成的 manifest 批次号。到限至开写之间的 168 次采样均有运行中或可运行的线程，167 次见主线程停在 `futex_do_wait`，未采到 D 状态。缓存写出合计 0.44 秒，其中两个 bincode 分片合计 0.03 秒。主要耗时落在程序等待执行线程收尾的阶段。普通用户 perf 受内核权限限制，随后重新采样时进程已退出，因此未定位到工作线程的具体函数。 [LOAD 数据盘阶段日志][slow-stages] · [线程采样与内核栈][slow-threads] · [perf 记录][slow-perf] · [重新采样记录][slow-perf-root]

| 指令与原始日志位置 | 最慢的可定位阶段 | D 状态证据 |
| --- | --- | --- |
| LOAD · `/dev/shm` | 缓存写出与同步 5.06 秒，分片写出合计 0.04 秒 | 主线程 TID 1278878 对缓存目录执行 `fsync`，在第 301.68 至 306.38 秒之间多次采到 `barrier_all_devices`。三个文件同步线程也进入 btrfs 等待。 [全栈][load-shm-threads] |
| STORE · `/dev/shm` | 到限至创建缓存目录约 1.11 秒，缓存写出与同步 0.84 秒 | 第 301.32 秒采到目录和三个文件的同步线程均处于 D 状态。 [全栈][store-shm-threads] |
| LOAD · `/data1` | 等待执行线程结束至创建缓存目录约 58.93 秒 | 第 359.20 秒采到主线程和三个文件同步线程处于 D 状态，系统调用均为 `fsync`。 [全栈][slow-threads] |
| STORE · `/data1` | 到限至创建缓存目录约 1.22 秒，缓存写出与同步 0.70 秒 | 第 301.68 秒采到目录和三个文件的同步线程均处于 D 状态。 [全栈][store-data1-threads] |

代表性内核栈为 `__x64_sys_fsync → do_fsync → btrfs_sync_file → btrfs_sync_log → write_all_supers → barrier_all_devices`。分片和临时 manifest 的栈还记录了 `wait_log_commit`。本轮 btrfs 同步都在发布门槛内恢复，因此未重跑。共享机负载与完成路径数有变化，两轮的时间差无法归因于日志位置。 [完整采样汇总][summary]

## 复现与留档

在独立工作树 `.worktree/isla-ss-gate-20261126` 的分离 HEAD `832598ef7236ca381b3a2f97b3208030042d00b8` 构建。使用 rustc 和 Cargo 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）及缺省 Cargo features。沿用 SS 报告的 release 优化并关闭调试信息，减少构建写盘。 [构建记录][build] · [版本记录][build-provenance] · [运行库][runtime]

```bash
cd .worktree/isla-ss-gate-20261126
ISLA_Z3_PREFIX="$HOME/.local/opt/z3-official-d6c9b4fbb" \
CARGO_PROFILE_RELEASE_DEBUG=0 cargo build --release --locked --offline -j 16
```

四场复用 SS 报告的 RV64D IR 与 `scenario-B-retry.toml`。LOAD 沿用 SS 的实参，STORE 取同一批长跑的对应实参，两份 IR 和配置逐字节相同。每场使用 `-T 64`、`--program-timeout 300s`，逐路径限时 7200 秒。经 scheduler 的 `t1` 固定到本机 `public-Super-Server`，外限 390 秒。两轮只切换 isarch 的 stdout／stderr 去向，缓存与阶段日志均落在 `/data1` 的 btrfs，观测时使用率 94%，可用空间约 248 GiB。内存盘日志在四场退出后收回。 [SS 复现命令][old-repro] · [IR 来源][ir-source] · [文件系统状态][fs] · [四场队列项][batch] · [观测器][observer]

最慢 LOAD 的复现用数据盘原始日志、相同的实参和 390 秒外限。重新提交时为该队列项使用新 ID 和空目录，避免沿用旧缓存目录。 [LOAD 实参][slow-argv] · [LOAD scheduler 任务][slow-task]

四场发布作业已确认退出，读回已回收，本轮无遗留进程。只新增报告及实验产物。 [最终收尾核对][final-check]

[summary]: ../../../../../output/ss-gate-recheck-20261126/summary.json
[slow-log]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/raw.log
[load-shm-manifest]: ../../../../../output/ss-gate-recheck-20261126/load-shm-r1/cache/LOAD/manifest.json
[store-shm-manifest]: ../../../../../output/ss-gate-recheck-20261126/store-shm-r1/cache/STORE/manifest.json
[load-data1-manifest]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/cache/LOAD/manifest.json
[store-data1-manifest]: ../../../../../output/ss-gate-recheck-20261126/store-data1-r1/cache/STORE/manifest.json
[slow-stages]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/output/path-cache-stages.jsonl
[slow-threads]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/threads.jsonl
[slow-perf]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/perf-precache.log
[slow-perf-root]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/perf-precache-root.log
[load-shm-threads]: ../../../../../output/ss-gate-recheck-20261126/load-shm-r1/threads.jsonl
[store-shm-threads]: ../../../../../output/ss-gate-recheck-20261126/store-shm-r1/threads.jsonl
[store-data1-threads]: ../../../../../output/ss-gate-recheck-20261126/store-data1-r1/threads.jsonl
[build]: ../../../../../output/ss-gate-recheck-20261126/build.log
[build-provenance]: ../../../../../output/ss-gate-recheck-20261126/build-provenance.txt
[runtime]: ../../../../../output/ss-gate-recheck-20261126/runtime-libraries.txt
[old-repro]: ../../../../../.worktree/isla-stop-simplify-20261125/result-stop-simplify.md#900-秒-load
[ir-source]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt
[fs]: ../../../../../output/ss-gate-recheck-20261126/filesystems.txt
[batch]: ../../../../../output/ss-gate-recheck-20261126/batch-load-shm-r1-store-shm-r1-load-data1-r1-store-data1-r1.json
[observer]: ../../../../../output/ss-gate-recheck-20261126/observe.py
[slow-argv]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/argv.json
[slow-task]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/task.json
[read-load-shm]: ../../../../../output/ss-gate-recheck-20261126/load-shm-r1/readback/result.json
[read-store-shm]: ../../../../../output/ss-gate-recheck-20261126/store-shm-r1/readback/result.json
[read-load-data1]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/readback/result.json
[read-store-data1]: ../../../../../output/ss-gate-recheck-20261126/store-data1-r1/readback/result.json
[readback-cancelled]: ../../../../../output/ss-gate-recheck-20261126/readback-queue-cancelled.json
[readback-30s]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/readback-30s/raw.log
[readback-argv]: ../../../../../output/ss-gate-recheck-20261126/load-data1-r1/readback/argv.json
[final-check]: ../../../../../output/ss-gate-recheck-20261126/final-check.json
