# 2026-11-26 PM 两小时 LOAD／STORE 长跑

**PM 两场均在 7200 秒整场限时停止，均未生成完整 DAG。** LOAD 仍有 3 个读根在途，STORE 仍有 3 个写根在途。LOAD、STORE 分别在到限后 **5.08 秒、15.54 秒**发布 partial DAG，两场均达到 60 秒发布要求。[LOAD 汇总][load-summary] · [STORE 汇总][store-summary]

**STORE 的 `StateEffect` 拒绝从主线的 19 次降到 0。** 主线在写根准入处直接拒绝，PM 的四个 `vmem_write_addr@106` 入口均进入推演，其中一个用 22.19 秒完成，另三个到限时已各执行约 6817–7011 秒，最后登记在 `clint_store`。LOAD 两个完成的读根各发布 3 叶，与主线相同，根内耗时约 250–255 秒，主线约 43–45 秒。[主线第二轮](result-long-2h-mainline-1126.md) · [STORE 逐根][store-leaves] · [LOAD 逐根][load-leaves]

## 两小时结果并列

| 负载与版本 | 成功根／已认证正常终态 | 到限在途独立根 | 到限未完成路径 | 缓存状态与段／叶 | 限时后发布（秒） | 进程退出（秒） |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| LOAD 主线 `f0d13cf2` | 33／6 | 3 | 3 | partial，21／6 | 8.32 | 7209.44 |
| LOAD PM `1ffb6e09` | 33／6 | 3 | 3 | partial，21／6 | 5.08 | 7206.34 |
| STORE 主线 `f0d13cf2` | 141／23 | 0 | 6 | partial，65／23 | 9.14 | 7211.30 |
| STORE PM `1ffb6e09` | 32／1 | 3 | 3 | partial，4／1 | 15.54 | 7216.75 |

两场 PM 均以 `program-timeout`、退出码 124 结束。各有 3 条路径在缓存摘要中记为 `ProgramStopped`，逐路径超时、缓存异常终态、执行错误叶、panic 和栈溢出均为 0。发布延迟用采集器约 1 秒一次观测到正式 `manifest.json` 的时间减去 7200 秒，与主线第二轮口径相同。[LOAD 发布][load-publication] · [STORE 发布][store-publication] · [两场缓存与进程汇总][load-summary] · [STORE 汇总][store-summary]

## LOAD 逐根对照

五个 `vmem_read_addr@149` 独立根均能按编码入口、完整调用栈和 PC 与主线一一配对。下面的在途耗时取 7200 秒采样前的最后一份根快照。括号内是位置登记距快照的时间。入口叶数按已发布缓存的终态签名回查 `PATH_ACCOUNT` 中的入口任务。[逐根及逐叶对照][load-leaves] · [LOAD 汇总][load-summary]

| 编码入口（task） | 主线根耗时（秒） | PM 根耗时（秒） | 主线／PM 已发布叶 | PM 末次登记位置 |
| --- | ---: | ---: | ---: | --- |
| 0、3（274） | 在途 6467.73 | 在途 6688.55 | 0／0 | `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`（2234.51 秒，682729 步） |
| 1、4（275） | 在途 6890.23 | 在途 7048.59 | 0／0 | `vmem_read_addr@257 / finish_arrivals`（801.73 秒，682745 步） |
| 2（276） | 成功 43.19 | 成功 255.27 | 3／3 | — |
| 5（277） | 成功 44.89 | 成功 250.28 | 3／3 | — |
| 6（278） | 在途 6425.15 | 在途 6446.09 | 0／0 | `vmem_read_addr@257 / finish_arrivals`（113.27 秒，682819 步） |

33 个可一一配对且两侧成功的 LOAD 独立根，在已发布缓存中携带对应根记录的叶数逐根相同。三个未完成根的最后登记步数，主线为 853791、1006034、1006034，PM 为 682729、682745、682819。位置只代表最后登记点。步数也随推演方式变化。[LOAD 逐根对照][load-leaves] · [主线逐根数据][mainline-load]

PM 的推演拒绝为 `RetryOperand` 21 次、`UnknownDeferredMode` 4 次，独立根拒绝为 0，另有 2 个提交前缀的根。主线对应原因是 `RetryOperand` 24 次、`UnknownDeferredMode` 4 次，另有 21 次区域级 `ProgramStopped` 记账。两侧缓存摘要均有 3 条因整场限时遗留的路径。两侧 `StateEffect` 均为 0。[PM 汇总][load-summary] · [主线汇总][mainline-load]

## STORE 逐根对照

表中四个编码入口都在 `execute@881 → vmem_write@22` 调用 `vmem_write_addr@106`（`sys/vmem_utils.sail:239:6`）。主线在 `@135` 拒绝这些推演，之后有些路径从相同站点再次进入。表中主线拒绝次数汇总同站点记录。叶数按编码入口归属，包含主线退回普通执行后发布的叶。[STORE 逐根及逐叶对照][store-leaves] · [主线逐根数据][mainline-store]

| 编码入口（task） | 主线 `@106` 根结果 | PM 根结果与耗时（秒） | 主线／PM 已发布叶 | PM 末次登记位置 |
| --- | --- | --- | ---: | --- |
| 0（273） | `StateEffect` 拒绝 4 次 | 在途 7010.98 | 8／0 | `clint_store@119 / finish_arrivals`（200.23 秒，1017092 步） |
| 1（274） | `StateEffect` 拒绝 3 次 | 在途 6816.96 | 7／0 | `clint_store@101 / finish_arrivals`（554.50 秒，1016576 步） |
| 2（275） | `StateEffect` 拒绝 2 次 | 在途 6947.59 | 5／0 | `clint_store@119 / finish_arrivals`（237.77 秒，1017092 步） |
| 3（276） | `StateEffect` 拒绝 1 次，0.00317 秒 | 成功 22.19 | 3／1 | — |

编码 3 的写根可一一配对。主线根被拒后的普通路径发布了 3 叶，PM 发布的 1 叶带有成功写根的记录。编码 0–2 在 PM 到限时仍处于写根内，三个入口均尚无缓存叶。主线到限时所有独立根已结束，`task 273、274、275` 各有 3、2、1 条普通路径未完成。[STORE 逐根及逐叶对照][store-leaves] · [主线第二轮](result-long-2h-mainline-1126.md)

两侧有 18 个成功独立根能一一配对，其中 9 对可逐根核对其缓存叶。编码 3 的 `translateAddrWithPBMT@13`、`translateDataAddr@6`、`translationMode@2` 在两侧都成功，主线各随 3 叶发布，PM 各随 1 叶发布。其他 6 对是编码 0–2 各两个 `split_misaligned` 根，叶数随入口分别为 8／0、7／0、5／0。另 9 对在同一站点有多次根记录，缓存只能核对站点对应的叶。主线 `pmpCheck`、`pmpMatchAddr` 和 `pmpReadAddrReg` 各有 10 个独立成功根，PM 侧这些函数无独立成功根，逐根可比范围随根的划分变化。[STORE 逐根及逐叶对照][store-leaves]

PM 的 39 次推演拒绝均为 `RetryOperand`，在 `sail_mem_write@44` 记 27 次，在 `clint_store@454` 记 12 次。主线 `RetryOperand` 为 11 次，`StateEffect` 为 19 次。其中 13 次 `StateEffect` 导致独立根拒绝，10 次来自 `vmem_write_addr@106`，3 次来自 `@218`。PM 独立根拒绝为 0，也没有 `@218` 独立根启动记录。[PM 拒绝原因][store-summary] · [主线拒绝原因][mainline-store]

## 30 分钟采样

每格依次为成功根、已认证正常终态、当前 RSS（GiB）。进程峰值 RSS 为 LOAD 主线／PM **17.68／16.30 GiB**，STORE 主线／PM **21.27／30.97 GiB**。[PM LOAD 采样][load-summary] · [PM STORE 采样][store-summary] · [主线 LOAD 采样][mainline-load] · [主线 STORE 采样][mainline-store]

| 启动后 | LOAD 主线 | LOAD PM | STORE 主线 | STORE PM |
| --- | --- | --- | --- | --- |
| 30 分钟 | 33／6 · 8.27 | 33／6 · 8.02 | 82／16 · 9.14 | 32／1 · 12.02 |
| 60 分钟 | 33／6 · 12.82 | 33／6 · 10.17 | 119／17 · 19.21 | 32／1 · 16.89 |
| 90 分钟 | 33／6 · 13.37 | 33／6 · 15.34 | 139／20 · 20.33 | 32／1 · 29.45 |
| 120 分钟 | 33／6 · 16.76 | 33／6 · 15.36 | 141／23 · 19.45 | 32／1 · 30.49 |

## 缓存读回与退出

- LOAD 的 bincode 在读回命令第 5.55 秒完成结构校验和 DAG 重建（`dto_equal=true`）。后续求解回放触及 120 秒外限，命令于 122.37 秒退出 124。STORE 在第 1.28 秒完成同一结构检查（`dto_equal=true`），完整读回命令用时 20.92 秒，退出码为 0。[LOAD 读回][load-readback] · [STORE 读回][store-readback]
- scheduler 确认两个 PM 任务均已退出，未向监督器发终止信号，也未触发 7500 秒外限。4090 的 scope 记录 OOM 为 0。两场各派发一次。本任务的轮询器已停止，本机 scheduler 继续处理该批次随后收到的其他任务。[LOAD 调度退出][load-scheduler] · [STORE 调度退出][store-scheduler] · [调度状态][store-queue]

## 受测版本与计数口径

- PM 为指定工作树的分离头 `1ffb6e09fc89a68cbb868887fe26a212ccc70f41`，Rust 1.93.1 执行 `cargo build --release` 用时 1 分 46 秒。主线第二轮为 `f0d13cf26366741e45fb436b24cb03324a62d20a`。两处提交从 `c06bd9a4` 分岔，版本间的差值包含其他提交的影响。[简报](brief-pm-2h.md) · [构建日志][build] · [主线报告](result-long-2h-mainline-1126.md)
- 两场复用主线第二轮的冻结 RV64D、VLEN128、ELEN64 IR 与逐字节相同的场景，SHA-256 前缀分别为 `94c807fab1ef`、`f65d46bba464`。沿用官方 Z3 5.4.0（`d6c9b4fbb`）、`-T 64`、`--timeout 7200s`、缺省逐路径超时处理和 `--program-timeout 7200`。scheduler 外限 7500 秒，进程栈软限 64 MiB。LOAD 走 4090 上的 emu loader，scheduler 申报 48 核以匹配节点，程序仍用 64 线程。STORE 固定本机并申报 64 核。[冻结输入][inputs] · [LOAD 实参][load-command] · [STORE 实参][store-command]
- 两场同时提交。LOAD 于北京时间 15:25:28 启动。STORE 等另一批本机实验释放调度权，约 3 小时 39 分钟后于 19:03:09 启动。采样以各进程启动为零点。STORE 的首个 30 分钟采样后，其他本机任务陆续从同一 scheduler 批次启动，共享机负载可能影响耗时。[调度轮询][scheduler-watch] · [运行与采样记录][live-progress] · [STORE 进程采样][store-monitor]
- 已认证正常终态按 `terminal=normal certification=checked` 事件计数，只描述日志观测。按入口统计的 DAG 叶来自发布缓存，路径签名与 `PATH_ACCOUNT` 中的任务对账。独立根以编码入口、函数、PC 和完整调用栈匹配。缓存的最外层合并记录可用于追踪发布叶，运行日志缺少逐根完整出口叶计数。同一站点有多次尝试而缓存无法区分，或根回滚或仍在途时，逐根对照保留空值。[LOAD 逐根及逐叶对照][load-leaves] · [STORE 逐根及逐叶对照][store-leaves] · [对照脚本][leaf-script]

[load-summary]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load/summary.json
[load-leaves]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load-leaf-comparison.json
[load-publication]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load/publication.json
[load-readback]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load/readback/result.json
[load-scheduler]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load/scheduler-run/results.jsonl
[store-summary]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/summary.json
[store-leaves]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store-leaf-comparison.json
[store-publication]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/publication.json
[store-readback]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/readback/result.json
[store-scheduler]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/scheduler-result.json
[store-monitor]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/monitor.jsonl
[store-queue]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/scheduler-run/queue-status.json
[mainline-load]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/summary.json
[mainline-store]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/summary.json
[build]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/build-pm2h.log
[inputs]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/frozen-inputs.sha256
[load-command]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/load/command.json
[store-command]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/command.json
[leaf-script]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/compare-leaves.py
[scheduler-watch]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/scheduler-watch.jsonl
[live-progress]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/live-progress.jsonl
