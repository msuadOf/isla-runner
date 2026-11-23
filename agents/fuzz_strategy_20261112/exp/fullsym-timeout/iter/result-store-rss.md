# STORE 600 秒复测与 LOAD RSS 归因

**STORE 推进更深，完成根数仍为 22。** Isla `9d19f35c` 的四个长根各留下五次 PMP 扫描的完整折叠序列，旧版各只观察到第四次扫描的部分折叠。已结束区域增加 45.5%（20,590 → 29,964），峰值 RSS 从 13.98 升到 31.01 GiB，窗口内仍有四个长根。 [旧版快照][old-store-snap] · [新版快照][store-snap]

**LOAD 的 RSS 主要来自分配器仍记为在用的堆。** 580 秒时 RSS 为 52.49 GiB，匿名页占 52.46 GiB。glibc 的在用量为 52.37 GiB，arena 空闲块只有 0.34 GiB（分配器取得空间的 0.64%）。四个样本的空闲比例均低于 1.2%。 [580 秒映射][glibc-rollup] · [580 秒分配器计数][glibc-xml]

**堆快照将至少 37.39 GiB 归到错误叶快照。** jemalloc 的 450 秒样本有 55.33 GiB 存活分配，其中 19.76 GiB 是每个错误叶单独分配的事件向量，另有 17.64 GiB 的分配栈可追到同一快照函数。两场都结束 52,429 个区域时，glibc 和带堆采样的 jemalloc 峰值分别为 54.36 和 55.09 GiB。换分配器的观测差异仅 0.73 GiB，且 jemalloc 场同时开启了采样。 [存活堆分账][profile-groups] · [同区域数的快照][glibc-final-snap] · [jemalloc 对应快照][jemalloc-match]

## STORE 复测

| 600 秒窗口 | 旧版 `ebd92a44` | 新版 `9d19f35c` |
| --- | ---: | ---: |
| 完成根，均为 `success` | 22 | 22 |
| 长根，均为 `translateAddrWithPBMT@13` | 4 | 4 |
| 已结束区域 | 20,590 | 29,964 |
| 已结束区域快照时刻 | 599.64 s | 599.94 s |
| 在途区域峰值 | 64 | 73 |
| `active`，末次快照 | 4 | 4 |
| isarch 峰值 RSS | 13.98 GiB | 31.01 GiB |

长根指在途至少 60 秒的根。`active` 是运行时报告的活动执行任务数。已结束区域和长根取末次完整快照，RSS 峰值取进程收尾高水位。两版没有发布完整 DAG。 [旧版报告](result-ptwalk-probe.md#与基线对照) · [旧版取数][old-store-metrics] · [新版取数][store-metrics]

| task | 旧版可见扫描次数 | 新版可见扫描次数 | 新版第四次首条折叠 | 新版第五次首条折叠 | 新版第五次折叠条数 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 276 | 4（推断） | 5 | 228.52 s | 482.00 s | 63 |
| 275 | 4（推断） | 5 | 230.88 s | 492.43 s | 63 |
| 274 | 4（推断） | 5 | 234.03 s | 495.00 s | 63 |
| 273 | 4（推断） | 5 | 245.47 s | 509.89 s | 63 |

新版用 `task`／`root_attempt` 归属，每个不同的 `pmpCheck.call_instance` 算一次扫描。前三次的首次折叠深度均为 5、11、17，第四、第五次为 25、33。旧版折叠行缺少根标识，按四条长根和各深度各四个调用实例推断每根进入第四次。`PATH_ACCOUNT` 也在四根上各记录前三次累计 192 轮。旧版第四次最早在 536.31 秒出现，四个实例分别只留下 45、33、30、7 条折叠。 [旧版根计数][old-store-account] · [旧版第四次首条][old-store-fourth] · [新版第四次首条][store-fourth] · [新版第五次首条][store-fifth] · [新版逐实例取数][store-metrics]

新版 STORE 到 600 秒收到 TERM，603.97 秒回收 isarch（`-15`）。scheduler 在 604.83 秒确认退出，包装器退出 0。日志中的执行错误、panic、OOM、solver 路径丢弃均为 0。 [实参][store-argv] · [进程摘要][store-summary] · [调度终态][store-scheduler]

## LOAD 的 glibc 分账

| 取样时刻 | RSS / 匿名 RSS，GiB | glibc 取得 / 在用 / 空闲，GiB | 空闲占比 | Arena 数 | 已结束 / 在途区域 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 150.20 s | 17.82 / 17.79 | 17.81 / 17.65 / 0.16 | 0.89% | 9 | 31,394 / 84 |
| 300.08 s | 32.86 / 32.83 | 32.97 / 32.60 / 0.38 | 1.15% | 9 | 41,824 / 112 |
| 450.00 s | 32.86 / 32.83 | 32.97 / 32.61 / 0.36 | 1.09% | 9 | 41,824 / 112 |
| 580.48 s | 52.49 / 52.46 | 52.71 / 52.37 / 0.34 | 0.64% | 9 | 48,853 / 127 |

RSS 取 `smaps_rollup`。`status` 中的 `RssFile` 在四次都约 0.03 GiB，共享内存页为 0。580 秒最大单个映射约 257 MiB，为匿名私有读写映射，主 `[heap]` 约 157 MiB，其余大映射也以无名私有读写映射为主。匿名 RSS 分散在许多映射中。 [四点汇总和每个 arena 的字节数][glibc-metrics] · [580 秒进程状态][glibc-status] · [最大 20 个映射][glibc-maps]

用 `malloc_info` 的每个 arena 的当前 `system` 减去空闲块，再加单独 `mmap` 分配（580 秒为 0.35 GiB），估算在用字节。空闲是分配器容量，其中只有驻留页才贡献 RSS。在用量也包含分块和对齐开销。过程表明，150 到 580 秒间 RSS 增加了 34.67 GiB，glibc 在用量增加 34.71 GiB。减少 arena 数的对照主要检验空闲空间，所以本轮跳过 `MALLOC_ARENA_MAX=4`，用 jemalloc 的堆采样定位在用对象。 [150 秒 XML][glibc-xml-150] · [300 秒 XML][glibc-xml-300] · [450 秒 XML][glibc-xml-450] · [580 秒 XML][glibc-xml]

首次 LOAD 的 `malloc_stats()` 在 150 秒把总容量打印为约 1.82 GiB，而仅逐 arena 的已报容量之和就约 17.49 GiB。glibc 的这条输出发生了 32 位计数回绕。发现后取消该场，scheduler 在 224.47 秒确认退出；保留原始数据。同样的配置改用 `malloc_info()` 重跑，四次 GDB 调用都成功 detach，且附加结束后 `TracerPid=0`。四次 GDB 的合计耗时约 1.91 秒。 [回绕样本][wrapped] · [取消确认][wrapped-exit] · [重跑采样器][sampler]

## Isla 的容量分账

单位为 GiB。事件缓冲和事件守卫已计入 Solver 容器。四个样本各有七个活动任务，队列和已驻留路径均为 0。

| 取样时刻 | 活动帧 | checkpoint | Solver 容器 | 其中事件缓冲 / 守卫 | Z3 全进程分配估计 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 150 s | 0.135 | 0.004 | 0.276 | 0.185 / 0.064 | 1.014 |
| 300 s | 0.161 | 0.004 | 0.424 | 0.302 / 0.090 | 1.016 |
| 450 s | 0.180 | 0.004 | 0.447 | 0.322 / 0.092 | 1.017 |
| 580 s | 0.180 | 0.004 | 0.491 | 0.346 / 0.102 | 1.020 |

580 秒时三个 Rust 分类的逻辑容量合计约 0.68 GiB，Z3 估计约 1.02 GiB。距 glibc 在用的 52.37 GiB 仍有约 50.7 GiB 的数量级缺口。活动帧样本最长已隔 15.2 秒，逻辑容量可能跨帧重复计入共享对象，且现有入口只看当前帧和求解器、队列及驻留路径。区域工作栈里的帧及其保活的记录分段在排除项中。 [580 秒区域数][glibc-region] · [580 秒容器日志][glibc-memory] · [估算范围](../../../../../isla/isla-lib/src/executor/stats/memory_stats.rs#L170)

## 存活堆的分配位置

系统的 jemalloc 5.3.0 支持堆采样，经任务环境预载，采样平均间隔为 1 MiB。GDB 调用 `mallctl("prof.dump", …)`，离线运行 `jeprof --text --lines --inuse_space --show_bytes`。逐栈分账使用与 `jeprof` 相同的采样校正，一条分配栈只计一次。450 秒的 55.33 GiB 估计量与 jemalloc 的 56.36 GiB 在用量相差约 1.03 GiB。 [任务环境][jemalloc-argv] · [jeprof 输出][jeprof-total] · [逐栈分账脚本][profile-script]

| jemalloc 采样 | 存活分配估计，GiB | 错误叶事件向量，GiB | 同一快照函数的其他分配，GiB | 表达式克隆且调用者未归到快照，GiB | Z3，GiB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 150.22 s | 18.39 | 7.11 | 6.00 | 3.10 | 1.16 |
| 300.48 s | 33.54 | 12.65 | 10.95 | 7.33 | 1.17 |
| 450.04 s | 55.33 | 19.76 | 17.64 | 14.87 | 1.17 |

450 秒的 37.39 GiB 占存活估计的 67.6%，是能直接归属到快照函数的下界，表中各列互斥，另有约 1.90 GiB 的其他分配。最大两项是 `arm_error_snapshot` 的逐叶事件向量，以及 `project_logical_arm` 复制的事件及表达式。向量的存活分配数估计约 2,233 个。部分递归表达式克隆栈未保留上层快照调用，14.87 GiB 单独列出。 [分组与调用栈][profile-groups] · [快照构造][snapshot-source] · [向量分配][jeprof-error-vector] · [事件投影](../../../../../isla/isla-lib/src/smt/transaction.rs#L533)

生成失败前缀后，`advance_arm` 把它交给 `ArmErrorSink`。嵌套区域的缓冲可以向父层转交，根提交后才进入错误叶认证与调度。当前共享的是根事务入口之前的前缀，各错误叶依然持有自己的事件向量和投影后的事件载荷。这解释了为何已驻留路径和运行队列均为 0，失败前缀仍可占数十 GiB。堆快照标识了分配位置，当前持有者及各根待认证错误叶数仍缺逐根计数。 [提交失败前缀](../../../../../isla/isla-lib/src/executor/region_engine.rs#L73) · [缓冲与清空](../../../../../isla/isla-lib/src/executor/region_merge.rs#L19) · [根出口认证](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1000)

最小埋点可沿用 `--memory-stats`。在构造错误叶 checkpoint 时记录事件向量容量、事件堆载荷估计及共享前缀身份。在 `ArmErrorSink` 的入队、转交、丢弃与根出口取出时，按 `root_attempt` 记在途数和容量变化。周期日志同时给出共享前缀去重容量和逐叶容量。这样可核对增长来自单叶变大、待认证叶积累，还是根认证完成后的继续保留。 [现有统计入口](../../../../../isla/isla-lib/src/executor/stats/memory_stats.rs#L90) · [错误叶 checkpoint][snapshot-source]

## 按已结束区域对照 RSS

| 已结束区域数 | 默认 glibc RSS，GiB | jemalloc 加堆采样 RSS，GiB | 差值，GiB |
| ---: | ---: | ---: | ---: |
| 31,394，两场各取 150 秒样本 | 17.82 | 18.11 | +0.28 |
| 41,824，两场各取 300 秒样本 | 32.86 | 33.24 | +0.38 |
| 52,429，两场截至收尾的峰值 | 54.36 | 55.09 | +0.73 |

首次完整快照达到 52,429 个已结束区域分别在 599.53 和 460.68 秒，累计完成速率分别为 87.45 和 113.81 个／秒。两场峰值除以已结束区域数分别为 **1.037 和 1.051 GiB／千区域**。同一计数下，在途区域数和持有的对象仍可能不同。速率及 RSS 差异属于这两场实测，预载 jemalloc 的同时启用了堆采样，无法从这组数据单独估计更换分配器的效果。 [默认场窗口][glibc-metrics] · [采样场窗口][jemalloc-metrics] · [达到 52,429 的快照][jemalloc-match]

450 秒的堆快照覆盖了已结束区域数的 99.6%，且已能定位主要开销。核对调用栈后按简报提前取消，scheduler 在 514.41 秒确认退出（143）。三份堆快照的 GDB 均已 detach，`TracerPid` 均为 0。 [末次采样][jemalloc-sample] · [提前收尾记录][jemalloc-stop] · [调度确认][jemalloc-exit]

## 运行条件与收尾

在共享 scheduler 上固定 `public-Super-Server`，每项确认退出后才提交下一项。受测程序来自主 Isla 构建的 `9d19f35c`，以硬链接固定该次构建。实验期间主 Isla 推进到 `8f8a4371`，四项均使用已固定的构建。冻结 IR、B-retry TOML、官方 Z3 和观察库沿用上界修复后的探针。所有项目均为 `-T 64`、逐路径 3,600 秒、程序 600 秒、调度外限 720 秒。STORE 限额 64 GiB，LOAD 限额 96 GiB，每项以队列 ID 单独登记。 [构建记录][build] · [STORE 实参][store-argv] · [LOAD 实参][glibc-argv]

默认 glibc LOAD 完成根 31，末次快照已结束区域 52,429，在途长根七个，峰值 RSS 54.36 GiB。程序到限后 606.56 秒回收 isarch（`-15`），scheduler 在 607.05 秒确认退出。完整 DAG 仍未生成。580 秒是最后一次内存构成采样，旧版两小时运行的 100 GiB 时刻没有同类账目。 [末次快照][glibc-final-snap] · [退出摘要][glibc-summary] · [调度终态][glibc-exit]

四项调度请求均已确认退出，包括更换计数接口前的取消和堆归因后的提前收尾。已逐项核对 isarch、timeout 和监督进程退出。调度外的改动限于实验包装器和结果文档。 [退出核对][exit-audit]

[old-store-snap]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L52874
[old-store-account]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L45671
[old-store-fourth]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46352
[old-store-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/metrics-old-store-600.json
[store-snap]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/B-retry/raw.log#L74213
[store-fourth]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/B-retry/raw.log#L43399
[store-fifth]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/B-retry/raw.log#L59316
[store-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/metrics-store-600.json
[store-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/B-retry/argv.txt
[store-summary]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/B-retry/summary.json
[store-scheduler]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/store-600/scheduler-result.json
[build]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/build.json
[glibc-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/argv.txt
[glibc-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/metrics-load-glibc-600.json
[glibc-rollup]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-580/smaps_rollup#L2
[glibc-status]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-580/status#L23
[glibc-maps]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-580/top-maps.tsv#L2
[glibc-xml-150]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-150/allocator.xml#L770
[glibc-xml-300]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-300/allocator.xml
[glibc-xml-450]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-450/allocator.xml
[glibc-xml]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/memory-580/allocator.xml#L778
[wrapped]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-600/B-retry/memory-150/allocator.txt#L28
[wrapped-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-600/scheduler-result.json
[sampler]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/sample-memory.py#L72
[glibc-region]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/raw.log#L117623
[glibc-memory]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/raw.log#L117630
[glibc-final-snap]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/raw.log#L126118
[glibc-summary]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/B-retry/summary.json
[glibc-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-glibc-600/scheduler-result.json
[jemalloc-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/argv.txt
[jemalloc-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/metrics-load-jemalloc-profile-600.json
[jemalloc-match]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/raw.log#L124104
[jemalloc-sample]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/memory-450/sample.json
[jemalloc-stop]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/early-stop.json
[jemalloc-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/scheduler-result.json
[jeprof-total]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/heap.2958760.2.m2.jeprof.txt#L1
[jeprof-error-vector]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/load-jemalloc-profile-600/B-retry/heap.2958760.2.m2.jeprof.txt#L683
[profile-groups]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/profile-measurements.json#L5593
[profile-script]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/profile-attribution.py
[snapshot-source]: ../../../../../isla/isla-lib/src/smt/transaction.rs#L679
[exit-audit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-store-rss-20261123/exit-audit.json
