# 合入后的全符号 LOAD／STORE 分级探针

## 结论

**LOAD 停在 600 秒档。** 七个原始翻译长根全部进入第五次 PMP 扫描，首条折叠出现在 106.60 秒，峰值 RSS 为 3.88 GiB。七根到限仍在途，完成根为 31（均成功），缓存未发布。约第 399 秒到第 599 秒只新增 7 个已结束区域，完成量不足以支持 30 分钟档。 [LOAD 窗口数据][load-metrics]

**STORE 同样停在 600 秒档。** 四个原始翻译长根均进入第五次 PMP 扫描，首条折叠从上一轮的 482.00 秒提前到 101.98 秒，峰值 RSS 从 31.01 降到 2.17 GiB。到限时四根仍在途，完成根仍为 22，整窗已结束区域只多 0.95%，缓存未发布。 [STORE 窗口数据][store-metrics]

## 与前几轮对照

根结果依次列出成功、拒绝和分开交付（`separate`）。长根在在途或结束时已执行至少 60 秒。表中的在途长根与已结束区域取限时前最后一个完整诊断快照，完成根取限时前所有 `merge_root_end`，RSS 取 isarch 进程高水位。原始长根指各 task 首次进入 `translateAddrWithPBMT@13` 的根尝试。

| Clause／窗口 | 版本或候选 | 完成根总数（成功／拒绝／分开） | 原始长根在途／拒绝／成功 | 已结束区域 | 峰值 RSS（GiB） |
| --- | --- | ---: | ---: | ---: | ---: |
| LOAD 600 秒 | 上界修复 `ebd92a44` | 31（31／0／0） | 7／0／0 | 33,739 | 21.16 |
| LOAD 600 秒 | 有限域投影第二轮 | 31（31／0／0） | 7／0／0 | 48,268 | 47.27 |
| LOAD 298 秒，触发 64 GiB 保护 | 有限域投影第三轮 | 75（62／9／4） | 0／7／0 | 80,489 | 64.25 |
| LOAD 600 秒 | 错误叶共享候选 | 241（208／28／5） | 0／7／0 | 164,010 | 10.59 |
| LOAD 400 秒 | 零长度修复独立 release | 31（31／0／0） | 7／0／0 | 52,919 | 55.43 |
| LOAD 400 秒截面 | 合入 `ec45fa52` | 31（31／0／0） | 7／0／0 | 52,919 | 3.85 |
| LOAD 600 秒 | 合入 `ec45fa52` | 31（31／0／0） | 7／0／0 | 52,926 | 3.88 |
| STORE 600 秒 | 上界修复 `ebd92a44` | 22（22／0／0） | 4／0／0 | 20,590 | 13.98 |
| STORE 600 秒 | 分支有限域 `9d19f35c` | 22（22／0／0） | 4／0／0 | 29,964 | 31.01 |
| STORE 600 秒 | 合入 `ec45fa52` | 22（22／0／0） | 4／0／0 | 30,248 | 2.17 |

旧 LOAD 错误叶共享候选有 jemalloc 堆采样，七个原始长根均在 `zeros@0` 被拒，随后又完成了后继根。零长度修复消除了这批拒绝，其独立 release 只测到 400 秒。按相同守卫行为的 400 秒截面对照，合入版在同样完成 52,919 个区域时，RSS 从 55.43 降至 3.85 GiB，约为原来的 7%。 [上界修复](result-ptwalk-probe.md) · [有限域投影](result-fd-project.md#fd-related) · [错误叶共享](result-errleaf-mem2.md) · [零长度修复](result-zeros-unknown.md#最终-release-的-400-秒对照)

STORE 在 300 秒截面完成了 30,244 个区域，比上一轮同窗的 23,904 多 26.5%。随后到 600 秒只多完成 4 个区域，上一轮同段完成了 6,060 个。升档按 600 秒整窗的完成根数和区域完成量判断，同时检查后段进度。两项均未达到升档条件，30 分钟和 60 分钟档均未提交。 [STORE 上一轮](result-store-rss.md#store-复测) · [STORE 窗口数据][store-metrics]

## 长根、PMP 与未判定位置

| 本轮窗口 | 在途长根／最长根墙钟 | 已结束长根（成功／拒绝／分开） | 在途区域（末次／峰值） | `active`（末次） | `PATH_ACCOUNT timeout_final` |
| --- | ---: | ---: | ---: | ---: | ---: |
| LOAD 600 秒 | 7／594.31 秒 | 0／0／0 | 98／133 | 7 | 0 |
| STORE 600 秒 | 4／593.46 秒 | 0／0／0 | 56／76 | 4 | 0 |

| Clause | 第五次扫描首条折叠，程序秒 | 第六次扫描首条折叠 |
| --- | --- | --- |
| LOAD | 七根均出现，106.60–130.05 秒，首条 `raw.log:96052` | 无记录 |
| STORE | 四根均出现，101.98–119.14 秒，首条 `raw.log:55518` | 无记录 |

扫描次序按同一根首次出现的不同 `pmpCheck.call_instance` 计算，用首条折叠前后的程序诊断时钟估计时刻。有限域投影第三轮的 LOAD 第五次首条为 170.15 秒。Isla 保留每个 PMP 调用的首条折叠，后续折叠条数受诊断总量上限影响。 [LOAD 首条][load-pmp5] · [STORE 首条][store-pmp5] · [折叠诊断](../../../../../isla/isla-lib/src/executor/region_merge.rs#L2098)

例如在两场的第 38 个快照中，LOAD 七根和 STORE 四根最近上报的最深位置均为 `pt_walk@412` 的 `finish_arrivals`。该 PC 对应 `sys/vmem.sail:153` 的页表层号分支，位置记录距快照已有约 75–133 秒。 [LOAD 前沿][load-frontier] · [STORE 前沿][store-frontier] · [对应 IR][load-ir-412]

两场最后一个窗内 `region_first_unknown_summary` 均为 `roots: []`，此前 LOAD 观察轮记录的 `sys/vmem.sail:402`（7 根）和 `core/regs.sail:294`（2 根）本轮计数均为 0。该分布登记以 `solver_unknown` 拒绝且记录了首处未判定的根。原始位置为 LOAD `raw.log:129031`、STORE `raw.log:76189`。 [旧分布](result-zeros-unknown.md#400-秒-load-实测) · [LOAD 分布][load-unknown] · [STORE 分布][store-unknown] · [统计入口](../../../../../isla/isla-lib/src/executor/stats/merge_diagnostics.rs#L656)

## 执行口径与证据

本轮从主 Isla 的 `isarch` 分支构建 `ec45fa52`。HEAD 与根仓 gitlink 一致，构建命令为 `CARGO_BUILD_JOBS=16 cargo build --release --bin isarch`，退出 0，耗时 53.33 秒。两场使用同一份构建产物，均在 `public-Super-Server` 串行运行。冻结 IR、B-retry TOML、Z3、观察库和 `run-diag.py` 沿用上一轮，参数为 `-T 64`、`--path-cache-format bin`、逐路径 3,600 秒。程序／调度外限为 600／720 秒，每项提交前在共享 scheduler 资源策略中按队列 id 原子合并 64 GiB RSS 限额。 [构建记录][build] · [LOAD 实参][load-argv] · [STORE 实参][store-argv] · [LOAD 队列项][load-batch] · [STORE 队列项][store-batch] · [LOAD 生效限额][load-policy] · [STORE 生效限额][store-policy]

两场都在程序到限后收到 TERM，isarch 分别于 601.36／601.42 秒回收，scheduler 分别于 601.84／601.87 秒确认退出。两场包装器退出码均为 0，缓存目录都未发布 manifest。原始日志未见 panic 或 OOM，RSS 保护未触发。按 PID 和进程组核对了退出，源码与 Git 状态也已核对。 [LOAD 程序摘要][load-summary] · [STORE 程序摘要][store-summary] · [LOAD 调度终态][load-scheduler] · [STORE 调度终态][store-scheduler] · [LOAD 退出检查][load-exit] · [STORE 退出检查][store-exit]

[build]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/release.txt
[load-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/metrics.json
[load-pmp5]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L96052
[load-frontier]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L129228
[load-ir-412]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L57021
[load-unknown]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L129031
[load-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/argv.txt
[load-batch]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/batch.json
[load-policy]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/scheduler-control-policy.json
[load-summary]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/summary.json
[load-scheduler]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/scheduler-result.json
[load-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/exit-audit.json
[store-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/metrics.json
[store-pmp5]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L55518
[store-frontier]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L76350
[store-unknown]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L76189
[store-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/argv.txt
[store-batch]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/batch.json
[store-policy]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/scheduler-control-policy.json
[store-summary]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/summary.json
[store-scheduler]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/scheduler-result.json
[store-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/exit-audit.json
