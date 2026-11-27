# 2026-11-26 主线 LOAD／STORE 两小时预算长跑

**主线 `f0d13cf2` 的 LOAD 和 STORE 都在 7200 秒整场限时前因逐路径超时收尾，均未生成完整 DAG。** LOAD 在第 4727.51 秒退出，发布 6 条正常路径。STORE 在第 4382.31 秒退出，发布 18 条正常路径。两份 bincode 缓存均为 `partial`，均通过结构读回和 DAG 重建。[LOAD 汇总][load-summary] · [STORE 汇总][store-summary] · [简报](brief-long2h-mainline.md)

**LOAD 上一轮的五个长入口，本轮合为三个实际执行的长根，三者均以 `PathTimeout` 结束。STORE 的内存增长仍在，当前 RSS 从 30 分钟的 10.23 GiB 升至 60 分钟的 20.94 GiB。** 本轮同时包含多项主线优化，记录的是合入后的整体表现。[LOAD 根事件][load-summary] · [STORE 采样][store-summary]

## 与上一轮并列

| 指令、版本 | 节点／线程 | 进程退出（秒） | 成功根／已认证正常终态 | 末尾在途独立根 | 峰值 RSS（GiB） | DAG |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| LOAD，本轮 `f0d13cf2` | 4090／64 | 4727.51 | 33／6 | 0 | 13.16 | partial，21 段／6 路径 |
| LOAD，[上一轮两小时](result-long-1125b.md#load) `4a98d3ce` | 4090／48 | 7816.32 | 47／6 | 5 | 14.89 | 未发布 |
| STORE，本轮 `f0d13cf2` | 本机／64 | 4382.31 | 137／18 | 0 | 21.26 | partial，52 段／18 路径 |
| STORE，[上一轮两小时](result-long-1125b.md#store) `4a98d3ce` | 本机／64 | 7230.03 | 65／13 | 0 | 24.84¹ | partial，42 段／13 路径 |

¹ 上一轮 STORE 的 24.84 GiB 取自 7200 秒档的历时峰值采样，其 manifest 另记 5 项 `ProgramStop` 未完成路径。两轮使用同一冻结 IR。逐路径限时从上一轮的 7200 秒改为本次 1800 秒对照命令中的 3600 秒。TOML 的两项区域限额由显式 `-1` 改为省略，当前缺省均为不限。LOAD 的线程数和独立入口数也有变化。[上一轮实参](result-long-1125b.md#受测版本与命令) · [本轮 LOAD 实参][load-command] · [本轮 STORE 实参][store-command]

简报点名的另两份参考记录中，栈修复后的 LOAD `33d18fcc` 在约 5927 秒发布 6 条路径、21 段，记 10 条路径超时。STORE `42ded6f1` 是 600 秒短窗，到限时已认证终态为 0，峰值 5.66 GiB，未发布 DAG。该窗的四个初始翻译根均在 550 秒内完成。[LOAD 栈修复后长跑](result-load-2h-bincode.md#第三次栈修复后2026-11-24) · [STORE 短窗](result-within-clint.md#store-基线)

## 拒绝、收尾与缓存

| 核查项 | LOAD | STORE |
| --- | --- | --- |
| 独立根结束 | 成功 33、拒绝 3、提交前缀 2 | 成功 137、拒绝 13、提交前缀 3 |
| 独立根拒绝 | `PathTimeout` 3，均在 `vmem_read_addr@149` | `StateEffect` 13，均在 `vmem_write_addr@135` 拒绝，根入口 @106 有 10 次、@218 有 3 次 |
| 全部推演拒绝 | `RetryOperand` 19、`UnknownDeferredMode` 4、`PathTimeout` 3 | `StateEffect` 19、`RetryOperand` 11 |
| 路径摘要 | `PathTimeout` 6 | `PathTimeout` 11 |
| 缓存内异常终态／执行错误叶／未完成路径 | 0／0／0 | 0／0／0 |
| panic／栈溢出 | 均未见 | 均未见 |
| manifest 首次观测 | 第 4726.59 秒 | 第 4380.35 秒 |
| 从探索结束到缓存写完的阶段计时 | 1.45 秒 | 3.02 秒 |
| bincode 结构读回 | 21 段／6 路径，`dto_equal=true` | 52 段／18 路径，`dto_equal=true` |

两场都由 isarch 以退出码 1 结束，日志和 manifest 记录逐路径限时。整场限时及 scheduler 外限均未触发，**7200 秒整场到限后 60 秒内发布**这一项待复验。两个 scheduler 均确认任务退出且节点预约归零。LOAD 的 scope 记录 OOM 为 0。日志未见磁盘中断，两场探索各派发一次。[LOAD 调度结果][load-sched] · [STORE 调度结果][store-sched] · [LOAD 缓存阶段][load-stages] · [STORE 缓存阶段][store-stages] · [LOAD manifest][load-cache] · [STORE manifest][store-cache]

读回使用本轮 isarch、相同 IR 和场景，以及 `--path-cache-read --path-cache-encoding bin`。LOAD 命令 80.15 秒退出 0。STORE 首次在约 3.26 秒完成 DAG 重建，随后命令仍在回放，在 120 秒外限及 10 秒回收宽限后被终止。将 STORE 读回外限放宽为 300 秒后，命令用时 289.89 秒，退出 0。两份缓存均完成结构核对及同版 CLI 读回。[LOAD 读回][load-read] · [STORE 首次读回][store-read] · [STORE 完整读回][store-read-retry]

## LOAD 的五个旧长根

本轮在冻结 IR 的 `vmem_read_addr@149`（`sys/vmem_utils.sail:183:6`）执行五个独立根，其中两个在 48.61 和 41.79 秒成功，对应上一轮的两个短根。其余三个承接旧的五个长入口。旧版按编码顺序分配 task 274–280，本轮日志明确记录共享对 `0+3` 和 `1+4`，另一个长入口为编码 6。表按编码位置对应，运行间的 task 号会重排。[旧根时间线](result-long-1125b.md#根时间线) · [新入口日志][load-raw] · [逐根记录][load-summary] · [入口分组源码][entry]

| 上一轮长根 task | 原编码位置 | 本轮 task／根 attempt | 本轮根内耗时（秒） | 退出前最后登记 |
| --- | --- | --- | ---: | --- |
| 274、277 | 0、3，共享 | 274／54945 | 4027.18 | `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`，685671 步 |
| 275、278 | 1、4，共享 | 275／37962 | 3673.81 | `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`，685583 步 |
| 280 | 6 | 278／53531 | 3628.23 | `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`，685657 步 |

三个根在 60 分钟时都在途，最后均在臂内以 `PathTimeout` 拒绝。最后的位置登记距末次快照约 1263–1307 秒。退出日志中，每个 task 随后在 `vmem_read_addr@162`、`@150` 各记一次路径超时，总计 6 条。STORE 的 60 分钟截点只剩 task 273 的 `pmpCheck@80` 独立根在途（attempt 95892），随后成功，根内用时 20.87 秒。STORE 的 11 条普通路径超时分布在 `vmem_write_addr@109` 5 条、`range_subset@12` 4 条、`matching_pma_bits_range@23` 2 条。[LOAD 原始日志][load-raw] · [STORE 原始日志][store-raw]

## STORE RSS 与两场进度

| 启动后时刻 | LOAD 成功根／已认证终态 | LOAD RSS／历时峰值（GiB） | STORE 成功根／已认证终态 | STORE RSS／历时峰值（GiB） | 上一轮 STORE 历时峰值（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 30 分钟 | 33／6 | 8.65／8.65 | 84／16 | 10.23／10.23 | 6.52 |
| 60 分钟 | 33／6 | 13.16／13.16 | 134／18 | 20.94／21.15 | 13.77 |
| 各自退出 | 33／6 | —／13.16 | 137／18 | —／21.26 | 24.84（120 分钟档） |

两场在 90 分钟采样点前均已结束。表中当前 RSS 为 `VmRSS`，历时峰值取 `VmHWM`，退出峰值取进程回收数据。STORE 在 30 到 60 分钟间增长 10.72 GiB，缓存转换开始时回落至 12.67 GiB。到 60 分钟时 STORE 的峰值高于上一轮同刻的 13.77 GiB。UW 合入后整场的 RSS 增长仍然存在。本轮有多项改动及逐路径限时差异，无法单独估计 UW 的内存贡献。[本轮 LOAD 采样][load-summary] · [本轮 STORE 采样][store-summary] · [旧 STORE RSS](result-long-1125b.md#目录大小与峰值-rss)

成功根按 `merge_root_end` 的 `success` 计数，已认证终态按每条 `PATH_CACHE_TERMINAL` 的 `checked` 事件计数。复核脚本按各采样的日志字节边界重算终态数，校正采集器对累计 `paths=` 字段的误加。[采集器][wrapper] · [复核脚本][summarizer]

## 受测版本与调度

- 指定工作树为分离头 `f0d13cf26366741e45fb436b24cb03324a62d20a`，是本轮冻结的无 PM 主线。Rust 1.93.1 下执行 `cargo build --release`，1 分 29 秒完成构建。两项均使用这次构建的 isarch 和官方 Z3 5.4.0（`d6c9b4fbb`）。[构建日志][build]
- 共用 RV64D／VLEN128／ELEN64 冻结 IR，SHA-256 前缀 `94c807fab1ef`，场景 TOML 相同，前缀 `f65d46bba464`。STORE 直接取 1800 秒对照的基线命令，LOAD 取候选 LOAD 命令，两个命令引用同一冻结 IR，场景文件内容逐字节相同。保留 `--timeout 3600s --on-path-timeout dead` 和 bin 路径缓存，加 `--program-timeout 7200`。scheduler 外限 7500 秒。[1800 秒参考命令][reference-store] · [LOAD 参考命令][reference-load] · [LOAD 实参][load-command] · [STORE 实参][store-command]
- 选择 LOAD 放 4090、STORE 放本机，沿用上一轮的负载分配。4090 有 48 个逻辑核，scheduler 申报 48 核以适配节点容量，进程实参仍为 `-T 64`。两场用各自固定节点的前台 scheduler 批次，栈软限 64 MiB。4090 经现有 emu 包的 glibc 2.43 loader 启动，同任务分发 Z3。该加载方式使 manifest 的 `source.binary` 记录 loader 的路径和散列，受测 isarch 由 scheduler 输入映射和构建记录追溯。[LOAD 队列][load-batch] · [STORE 队列][store-batch] · [LOAD 任务][load-task] · [调度监控][watch]
- 运行产物已收回至指定工作树的 `artifacts/`，本轮只增加实验产物和本报告。两场的监督器、执行进程和本轮轮询器均已回收。[LOAD 调度结果][load-sched] · [STORE 调度结果][store-sched] · [调度监控][watch]

[load-summary]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/summary.json
[store-summary]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/summary.json
[load-raw]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/raw.log
[store-raw]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/raw.log
[load-command]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/command.json
[store-command]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/command.json
[load-batch]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/batch.json
[store-batch]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/batch.json
[load-task]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/task.json
[load-sched]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/scheduler-run/results.jsonl
[store-sched]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/scheduler-run/results.jsonl
[load-stages]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/output/path-cache-stages.jsonl
[store-stages]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/output/path-cache-stages.jsonl
[load-cache]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/cache/LOAD/manifest.json
[store-cache]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/cache/STORE/manifest.json
[load-read]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load/readback/result.json
[store-read]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/readback/result.json
[store-read-retry]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store/readback-retry/result.json
[entry]: ../../../../../.worktree/isla-long2h-20261126/src/isarch/exec/entry.rs#L204
[build]: ../../../../../.worktree/isla-long2h-20261126/build-long2h.log
[watch]: ../../../../../.worktree/isla-long2h-20261126/artifacts/scheduler-watch.jsonl
[wrapper]: ../../../../../.worktree/isla-long2h-20261126/artifacts/run-window.py
[summarizer]: ../../../../../.worktree/isla-long2h-20261126/artifacts/summarize.py
[reference-store]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/baseline-STORE/command.json
[reference-load]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/review2-fix/green/candidate-LOAD/command.json

## 第二轮｜逐路径限时与整场一致（7200 秒）

**两场均到达 7200 秒整场限时，均未生成完整 DAG。** LOAD 到限时有 3 个 `vmem_read_addr@149` 根在途。STORE 的独立根已全部结束，仍有 6 条普通路径待完成。按采集器时钟，两份 partial 缓存分别在到限后 **8.32 秒、9.14 秒**观测到正式 manifest，均达到 60 秒发布要求。[LOAD 汇总][r2-load-summary] · [STORE 汇总][r2-store-summary]

**STORE 的 RSS 从 30 分钟的 9.14 GiB 升到 90 分钟的 20.33 GiB，两小时档回落到 19.45 GiB。** 峰值 21.27 GiB，与第一轮 21.26 GiB 接近。LOAD 的 RSS 在两小时档为 16.76 GiB，峰值 17.68 GiB。UW 合入后的 STORE 前段仍有明显增长，后半程的采样趋稳。[LOAD 采样][r2-load-summary] · [STORE 采样][r2-store-summary]

### 两轮并列

| 指令／轮次 | 进程退出（秒） | 成功根／已认证正常终态 | 探索停止时在途独立根 | 逐路径超时／整场停止遗留路径 | bincode 缓存 | 整场到限后 60 秒内发布 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| LOAD，一轮 `3600s/dead` | 4727.51 | 33／6 | 0 | 6／0 | partial，21 段／6 路径 | 未到整场限时 |
| LOAD，二轮 `7200s/缺省` | 7209.44 | 33／6 | 3 | 0／3 | partial，21 段／6 路径 | 达成，约 8.32 秒 |
| STORE，一轮 `3600s/dead` | 4382.31 | 137／18 | 0 | 11／0 | partial，52 段／18 路径 | 未到整场限时 |
| STORE，二轮 `7200s/缺省` | 7211.30 | 141／23 | 0 | 0／6 | partial，65 段／23 路径 | 达成，约 9.14 秒 |

第二轮保留原版 isarch、IR、场景、Z3 和节点分配，两场仍用 `-T 64 --program-timeout 7200`，scheduler 外限 7500 秒。把 `--timeout` 改为 `7200s` 并移除 `--on-path-timeout dead`，该版本和场景的逐路径超时处置缺省为 `panic`。两场均由整场停止逻辑收尾，isarch 返回 124。监督器未发终止或强制回收信号，节点预约归零，日志无 panic、栈溢出或磁盘中断，LOAD 的 scope 无 OOM，两项各执行一次。[LOAD 实参][r2-load-argv] · [STORE 实参][r2-store-argv] · [LOAD 调度退出][r2-load-sched] · [STORE 调度退出][r2-store-sched] · [监控记录][r2-watch]

manifest 时间由采集器相对启动点以约 1 秒的间隔观测，以上延迟按观测时间减 7200 秒计算。两份 manifest 的停止原因均为 `program-timeout`，异常终态和缓存内执行错误叶均为 0。两份 bincode 均完成结构校验和 DAG 重建（`dto_equal=true`）。LOAD 的读回命令用时 81.26 秒，退出 0。STORE 在约 5.02 秒完成 23 条路径、65 段的结构读回和 DAG 重建。考虑到本轮 STORE 比第一轮多 5 条路径，给读回命令设置了 450 秒外限。后续求解器回放触及该外限，命令在 451.78 秒退出 124，完整命令回放待完成。 [LOAD 发布时刻][r2-load-pub] · [STORE 发布时刻][r2-store-pub] · [LOAD manifest][r2-load-cache] · [STORE manifest][r2-store-cache] · [LOAD 读回][r2-load-read] · [STORE 读回][r2-store-read]

### 到限时的在途根

LOAD 在两小时截点的三个独立根仍位于同一入口 `vmem_read_addr@149`（`sys/vmem_utils.sail:183:6`）。三个根的步数均超过第一轮最后登记值，整场到限时仍未交付根结果。表中的执行位置取最后一份根快照，括号附位置登记距快照的时间。[LOAD 根快照][r2-load-summary] · [LOAD 原始日志][r2-load-raw]

| 旧长入口 task | 本轮 task／attempt | 根内已运行（秒） | 最后登记的位置 | IR 步数 |
| --- | --- | ---: | --- | ---: |
| 274、277 | 274／53531 | 6467.73 | `pmpCheck@80 / fold_exit_frontiers`（0.36 秒） | 853791 |
| 275、278 | 275／42221 | 6890.23 | `sail_mem_read@57 / instruction`（274.83 秒） | 1006034 |
| 280 | 278／54947 | 6425.15 | `read_kind_of_flags@23 / instruction`（242.31 秒） | 1006034 |

STORE 到限时独立根为 0，末次内存快照记录 6 个活动路径工作，task 273 有 3 项、274 有 2 项、275 有 1 项。manifest 将六项均记为 `ProgramStopped`。LOAD 的全量推演拒绝是 `RetryOperand` 24、`ProgramStopped` 21、`UnknownDeferredMode` 4，其中 21 次是区域级停止记账。STORE 为 `StateEffect` 19、`RetryOperand` 11，含 13 个以 `StateEffect` 拒绝的独立根。[LOAD 汇总][r2-load-summary] · [STORE 汇总][r2-store-summary] · [STORE 原始日志][r2-store-raw]

### 30 分钟采样

表中 RSS 为截点当前 `VmRSS`，单位 GiB。斜线前后为成功根和已认证正常终态。第一轮在 90 分钟档前已结束。[第一轮 LOAD][load-summary] · [第一轮 STORE][store-summary] · [第二轮 LOAD][r2-load-summary] · [第二轮 STORE][r2-store-summary]

| 启动后 | LOAD 一轮进度 · RSS | LOAD 二轮进度 · RSS | STORE 一轮进度 · RSS | STORE 二轮进度 · RSS |
| --- | --- | --- | --- | --- |
| 30 分钟 | 33／6 · 8.65 | 33／6 · 8.27 | 84／16 · 10.23 | 82／16 · 9.14 |
| 60 分钟 | 33／6 · 13.16 | 33／6 · 12.82 | 134／18 · 20.94 | 119／17 · 19.21 |
| 90 分钟 | — | 33／6 · 13.37 | — | 139／20 · 20.33 |
| 120 分钟 | — | 33／6 · 16.76 | — | 141／23 · 19.45 |

[r2-load-summary]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/summary.json
[r2-store-summary]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/summary.json
[r2-load-argv]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/command.json
[r2-store-argv]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/command.json
[r2-load-sched]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/scheduler-run/results.jsonl
[r2-store-sched]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/scheduler-run/results.jsonl
[r2-watch]: ../../../../../.worktree/isla-long2h-20261126/artifacts/scheduler-watch-path7200.jsonl
[r2-load-raw]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/raw.log
[r2-store-raw]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/raw.log
[r2-load-pub]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/publication.json
[r2-store-pub]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/publication.json
[r2-load-cache]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/cache/LOAD/manifest.json
[r2-store-cache]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/cache/STORE/manifest.json
[r2-load-read]: ../../../../../.worktree/isla-long2h-20261126/artifacts/load-path7200/readback/result.json
[r2-store-read]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/readback/result.json
