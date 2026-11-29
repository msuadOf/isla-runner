# 冻结 SD／LOAD 两小时整组汇合验收（2026-11-29）

## 结论

`f41ed31b` 的两项冻结输入均**未在两小时内完成整组出口交付**。SD 的最末单片于 **4154.77 秒**到达 `vmem_write_addr@298`，LOAD 于 **4140.99 秒**到达 `vmem_read_addr@277`。随后两项都通过了整组出口义务检查，在候选出口可行性阶段到限。两份 DAG 缓存均为 `partial`，错误和 panic 均为 0，各留 1 条未完成路径。 [SD 出口记录][sd-exit] · [LOAD 出口记录][load-exit]

| 输入 | 单片出口 `n=1 / 2 / 4 / 8`（秒） | 整组出口与提交 | isarch 退出用时／码 | 错误／panic／未完成路径 | 峰值 RSS |
| --- | --- | --- | --- | --- | --- |
| SD | 61.11／233.14／579.91／4154.77 | `@298` 四片已到，整组提交未完成 | 7221.72 秒／124 | 0／0／1 | 16.76 GiB（17,572,340 KiB） |
| LOAD | 54.94／221.77／554.74／4140.99 | `@277` 四片已到，整组提交未完成 | 7231.40 秒／124 | 0／0／1 | 16.67 GiB（17,481,532 KiB） |

两项均未出现 `ls_region_delivery` 或 `ls_caller_resume`，整组汇合完成至程序结束的耗时缺测。isarch 摘要为 `partial / program-timeout`，SMT 超时、路径执行超时均为 0。二进制缓存清单的 `completeness` 均为 `partial`。调度包装器分别在约 7229.91 和 7238.25 秒退出 0，并确认进程已退出。两项均在 7260 秒调度外限内收尾。 [SD 摘要][sd-summary] · [LOAD 摘要][load-summary] · [SD 缓存清单][sd-cache] · [LOAD 缓存清单][load-cache] · [调度终态][final-queue]

### 整组出口认证与到限位置

| 输入 | 义务认证开始（秒） | 义务数 | 义务认证结果／耗时（秒） | 切片／重放／检查阶段（秒） | 其中原生 `CheckSatAssuming`（秒） |
| --- | ---: | ---: | --- | --- | ---: |
| SD | 4346.84 | 2482 | `Unsat`／1134.97 | 2.70／15.45／1113.82 | 521.06 |
| LOAD | 4339.09 | 2523 | `Unsat`／1026.44 | 2.67／15.60／1005.08 | 401.63 |

- **SD** 在 `vmem_write_addr@49`（`sys/vmem.sail:228`）的整组候选出口可行性阶段到限。出口义务认证约在 **5481.80 秒**返回，从该时刻到 7200 秒程序限时约 **1718 秒**。 [SD 出口记录][sd-exit]
- **LOAD** 在 `vmem_read_addr@94`（`sys/vmem.sail:173`）的同一阶段到限。出口义务认证约在 **5365.53 秒**返回，此后到程序限时约 **1834 秒**。 [LOAD 出口记录][load-exit]

义务认证返回 `Unsat`，表示这组出口义务的反例不可满足。到限阶段按 `concrete_consumer` 的调用顺序定位，义务检查返回后进入候选出口可行性检查，成功返回后才交付区域。两段到限等待按义务认证返回至程序限时估算，原生调用的独占用时缺测。 [区域认证和交付源码](../../isla/isla-lib/src/executor/region_merge.rs#L2756)

## 逐片逐段计时

时刻沿用 join-check10 的首条探针事件零点，单位为秒。括号内为该阶段耗时。译址返回取段入口到 `pt_walk` 返回 `translate_TLB_miss`。译址侧 PMP 取 `translateDataAddr@35` 下的调用，实际访存 PMP 取 `checked_mem_write`／`checked_mem_read` 下的调用。「共用」指共享首段译址。RAM 栏记录实际数据访问。 [SD 计时][sd-times] · [LOAD 计时][load-times]

### SD（RAM 写入）

| 片 `n` | 段 | 段入口 | 译址返回 | 译址侧 PMP 返回 | 实际访存 PMP 返回 | RAM 读写 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 7.54 | 38.61（31.07） | 48.47（9.20） | 59.52（9.49） | 60.66 |
| 2 | 1 | 61.11 | 共用 | 共用 | 72.68（10.37） | 73.79 |
| 2 | 2 | 74.14 | 210.45（136.30） | 218.93（6.27） | 230.81（9.76） | 232.22 |
| 4 | 1 | 233.14 | 共用 | 共用 | 241.58（8.00） | 242.40 |
| 4 | 2 | 242.66 | 315.60（72.94） | 330.36（9.82） | 341.78（8.55） | 342.90 |
| 4 | 3 | 343.16 | 417.30（74.13） | 431.27（10.54） | 443.06（8.83） | 444.27 |
| 4 | 4 | 444.60 | 546.98（102.38） | 564.08（10.92） | 576.63（8.99） | 577.95 |
| 8 | 1 | 579.91 | 共用 | 共用 | 590.73（9.77） | 592.26 |
| 8 | 2 | 592.83 | 675.44（82.61） | 689.04（9.85） | 702.98（9.91） | 704.39 |
| 8 | 3 | 704.80 | 848.45（143.65） | 935.93（41.77） | 949.84（10.26） | 951.47 |
| 8 | 4 | 951.93 | 1088.74（136.81） | 1106.46（10.45） | 1137.65（26.31） | 1139.35 |
| 8 | 5 | 1139.89 | 1294.11（154.22） | 1311.65（10.82） | 1327.36（10.65） | 1329.06 |
| 8 | 6 | 1329.60 | 1458.31（128.72） | 1815.13（349.78） | 2132.75（169.38） | 2149.02 |
| 8 | 7 | 2151.38 | 2516.81（365.44） | 2633.63（20.95） | 3198.50（114.37） | 3201.08 |
| 8 | 8 | 3211.48 | 3942.40（730.92） | 4016.33（29.06） | 4093.50（34.83） | 4095.99 |

### LOAD（RAM 读取）

| 片 `n` | 段 | 段入口 | 译址返回 | 译址侧 PMP 返回 | 实际访存 PMP 返回 | RAM 读写 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 7.96 | 34.56（26.60） | 43.41（8.17） | 53.33（8.52） | 54.56 |
| 2 | 1 | 54.94 | 共用 | 共用 | 62.76（6.87） | 63.57 |
| 2 | 2 | 63.85 | 197.54（133.69） | 207.91（7.36） | 219.74（10.03） | 220.79 |
| 4 | 1 | 221.77 | 共用 | 共用 | 229.26（6.99） | 230.01 |
| 4 | 2 | 230.32 | 302.47（72.15） | 316.51（10.18） | 328.98（9.54） | 329.93 |
| 4 | 3 | 330.31 | 399.13（68.83） | 412.63（10.47） | 427.07（11.79） | 428.28 |
| 4 | 4 | 428.64 | 523.78（95.14） | 537.37（9.34） | 552.03（9.42） | 553.07 |
| 8 | 1 | 554.74 | 共用 | 共用 | 564.37（8.65） | 565.52 |
| 8 | 2 | 566.04 | 646.15（80.10） | 658.00（8.13） | 669.38（8.75） | 670.46 |
| 8 | 3 | 670.94 | 813.26（142.32） | 827.79（10.32） | 914.56（83.40） | 915.74 |
| 8 | 4 | 916.29 | 1059.40（143.11） | 1075.10（10.14） | 1092.10（12.76） | 1093.42 |
| 8 | 5 | 1094.01 | 1258.95（164.94） | 1276.08（10.77） | 1294.34（11.62） | 1296.13 |
| 8 | 6 | 1296.90 | 1458.68（161.78） | 2031.74（374.71） | 2149.35（31.28） | 2183.53 |
| 8 | 7 | 2184.36 | 2625.14（440.78） | 2708.44（50.56） | 3232.85（84.77） | 3234.54 |
| 8 | 8 | 3235.25 | 3972.87（737.62） | 4030.51（35.36） | 4113.37（38.27） | 4115.14 |

两项的分段循环都给出具体段数 `1/2/4/8`，段宽分别为 8／4／2／1 字节。第六段的新增长窗口在译址侧 PMP，SD 用时 349.78 秒，LOAD 用时 374.71 秒。第八段译址用时分别为 730.92 秒和 737.62 秒。共享节点负载会影响墙钟。 [SD 原始日志][sd-raw] · [LOAD 原始日志][load-raw]

## 四处历史 PMP 长窗口

| 指令与分段 | PMP 调用 | join-check10（秒） | 本轮（秒） | 复现情况 |
| --- | --- | ---: | ---: | --- |
| SD `n=4` 第 4 段 | 实际访存 | 63.73 | 8.99 | 回到常见量级 |
| SD `n=8` 第 1 段 | 实际访存 | 57.13 | 9.77 | 回到常见量级 |
| LOAD `n=4` 第 4 段 | 译址侧 | 129.74 | 9.34 | 回到常见量级 |
| LOAD `n=8` 第 3 段 | 实际访存 | 111.39 | 83.40 | 再次偏长 |

LOAD 第三段的实际访存 PMP 从 831.16 秒到 914.56 秒。同一线程的快照将停留定位到区域准入阶段，依次采到 `pmpRangeMatch@16`（`pmp/pmp_control.sail:52`）、`pmpRangeMatch@6`（`pmp/pmp_control.sail:50`）及 `pmpCheck@109`（`pmp/pmp_control.sail:126`），采样时各处已停留 5.73、13.26 和 10.47 秒。两个最长无探针事件的间隔为 29.87 和 30.13 秒。期间原生 SMT 查询为 0。覆盖该调用的相邻 88.37 秒快照内，原生化简共用 4.13 秒、调用 5277 次，表达式翻译共记录 624,430 次。区域准入内部的定义展开、表达式翻译及其它工作缺少独立计时，剩余墙钟无法分配到具体操作。 [LOAD 窗口证据][load-windows] · [SD 窗口证据][sd-windows]

## 换版与调度中断

- 改用 `f41ed31b` 是为了纳入联合投影的候选依赖剪枝（`41a8e46a`）和无替换时省去重建（`f41ed31b`）。coi-prune11 的短窗中，四个后续段译址约省 31～71 秒，本轮用合入版验证两小时出口和交付。 [coi-prune11 实测](result-coi-prune11.md)
- 原 `a491b13c` 两项按指示写入 `cancel:true`。共享队列重载因旧终态条目引用已迁移的目录而拒绝，随后通过同一调度器的逐项取消生效。状态均为 `cancelled`，退出码 143，调度器确认执行结束，两个 isarch PID 均已消失。为使后续提交能通过全队列校验，仅为 11 个已结束条目补回空目录。 [取消请求][old-request] · [退出证据][old-cancel] · [失效目录清单][stale-cwds]
- 旧版 SD 探索 924.69 秒。它在 881.82 秒写完 `n=8` 第 2 段，第 3 段进入译址并在 921.09 秒读出第 3 笔页表项。LOAD 探索 912.32 秒，在 743.95 秒读完 `n=8` 第 1 段，第 2 段的译址侧 PMP 于 910.61 秒返回，本段实际 RAM 读取缺测。两项最后均记录 `SIGTERM` 和 1 条未完成路径。 [旧 SD 计时][old-sd] · [旧 LOAD 计时][old-load]
- `f41ed31b` 首次提交到本机共享队列。共享调度器在约第 11 分钟停止，两项都随队列退出 143，末次日志均在 `n=8` 第 2 段，SD 停在页表访问的 `pmaCheck@3`，LOAD 停在页表访问的 `pmpMatchAddr@25`。按相同二进制和输入另起独立批次，等本机锁释放后派发。本报告的验收和窗口诊断取独立批次。 [共享队列终态][interrupted] · [停止记录][stop-file] · [独立批次][batch]

## 配置和证据

- SD 使用 `STORE / 0x0020b023`，LOAD 使用 `LOAD / 0x0000b103`。IR 和各自 TOML 与 join-check10 逐字节一致。RV64D IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。延用 `-T 32 --path-merging --merge-diagnostics detail --path-cache-only`，写二进制路径缓存。两项均为程序限时 7200 秒、调度外限 7260 秒。 [输入来源](result-join-check10.md#配置与原始数据) · [SD 命令][sd-exec] · [LOAD 命令][load-exec]
- 4090 预检显示调度锁仍由另一控制器持有，独立批次在 `public-Super-Server` 运行。SD 与 LOAD 两个 isarch 进程间隔约 14 秒启动。 [4090 预检][preflight] · [批次清单][batch]
- 探针二进制以 `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03` 为基点，用 Rust 1.93.1、Z3 5.4.0 `d6c9b4fbb` 和 `cargo build --offline --release --locked --bin isarch -j 4` 构建。复用 `probe-465.patch` 和 `probe-log-cap.patch`。两处冲突仅调整顺序 RAM 和断言观测的插入位置。二进制 SHA-256 为 `7dd3e0bff6668c3e4672668fba2bca5f535ea2e5e2ef62bfcded0108f45bb634`。两项均核对了运行时的可执行映射。 [构建日志][build-log] · [适配差异][probe-patch] · [历史探针文件][history-patch]
- 构建在独立的 `/tmp/join-2h13-f41ed31b.wYx6d9/src` Git worktree 上完成，使用 detached HEAD，Cargo 产物位于同一临时目录的 `target`。复制并核对运行二进制后，确认队列未引用该目录并用 `git worktree remove` 清理。随后按目录规则在 `.worktree/isla-join-2h13-20261129` 的 `perf/join-2h13-20261129` 上恢复探针差异，核对留档补丁后移除工作树。该分支仍指向 `f41ed31b`。清理时 Git 同时修剪了一条指向缺失目录的 `isla-pin-bc16-20261129` 旧注册记录。 [构建目录清理][build-cleanup] · [探针对照工作树][worktree] · [工作树清理][worktree-cleanup]
- 输出和证据归入 `output/join-2h13-20261129/`。调度器仍记录原运行路径，因而保留原路径，并在 `output/` 下建立文件硬链接。 [正式批次证据][formal] · [SD 原始日志][sd-raw] · [LOAD 原始日志][load-raw] · [两项终态][final-queue]

[sd-times]: ../../output/join-2h13-20261129/f41ed31b/sd-timings.json
[load-times]: ../../output/join-2h13-20261129/f41ed31b/load-timings.json
[sd-raw]: ../../output/join-2h13-20261129/f41ed31b/sd-run/candidate/raw.log
[load-raw]: ../../output/join-2h13-20261129/f41ed31b/load-run/candidate/raw.log
[sd-windows]: ../../output/join-2h13-20261129/window-analysis/sd-windows.json
[load-windows]: ../../output/join-2h13-20261129/window-analysis/load-windows.json
[old-request]: ../../output/join-2h13-20261129/a491b13c-cancelled/cancel-request.json
[old-cancel]: ../../output/join-2h13-20261129/a491b13c-cancelled/scheduler-cancelled.json
[old-sd]: ../../output/join-2h13-20261129/a491b13c-cancelled/sd-timings.json
[old-load]: ../../output/join-2h13-20261129/a491b13c-cancelled/load-timings.json
[stale-cwds]: ../../output/join-2h13-20261129/f41ed31b-interrupted/scheduler-stale-cwds.json
[interrupted]: ../../output/join-2h13-20261129/f41ed31b-interrupted/scheduler-interrupted.json
[stop-file]: ../../output/join-2h13-20261129/f41ed31b-interrupted/scheduler-stop.txt
[batch]: ../../output/join-2h13-20261129/f41ed31b/batch-local.json
[preflight]: ../../output/join-2h13-20261129/f41ed31b/4090-preflight.txt
[sd-exec]: ../../output/join-2h13-20261129/f41ed31b/sd-run/candidate/execution.json
[load-exec]: ../../output/join-2h13-20261129/f41ed31b/load-run/candidate/execution.json
[build-log]: ../../output/join-2h13-20261129/build/build.log
[probe-patch]: ../../output/join-2h13-20261129/build/probe-f41ed31b-tracked.patch
[history-patch]: ../../output/join-2h13-20261129/build/history-probe.patch
[build-cleanup]: ../../output/join-2h13-20261129/build/build-cleanup.txt
[worktree]: ../../output/join-2h13-20261129/build/worktree-status.txt
[worktree-cleanup]: ../../output/join-2h13-20261129/build/worktree-cleanup.txt
[formal]: ../../output/join-2h13-20261129/f41ed31b/
[final-queue]: ../../output/join-2h13-20261129/f41ed31b/scheduler-final.json
[sd-exit]: ../../output/join-2h13-20261129/f41ed31b/sd-exit-evidence.jsonl
[load-exit]: ../../output/join-2h13-20261129/f41ed31b/load-exit-evidence.jsonl
[sd-summary]: ../../output/join-2h13-20261129/f41ed31b/sd-run/candidate/output/rv64_zSTORE.json
[load-summary]: ../../output/join-2h13-20261129/f41ed31b/load-run/candidate/output/rv64_zLOAD.json
[sd-cache]: ../../output/join-2h13-20261129/f41ed31b/sd-run/candidate/cache/STORE/manifest.json
[load-cache]: ../../output/join-2h13-20261129/f41ed31b/load-run/candidate/cache/LOAD/manifest.json
