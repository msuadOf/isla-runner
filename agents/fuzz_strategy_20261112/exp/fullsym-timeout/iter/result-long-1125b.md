# 2026-11-25 合入后全符号 LOAD 与 STORE 两小时长测

## 结论

**两项使用 Isla `4a98d3ce`，都探索满两小时。STORE 发布了可读的 partial 缓存并通过 3 个样本的语义核对。LOAD 重跑到 7800 秒外限仍未写出缓存。** STORE 全量静态事实重算到限，仍有一项读回验证未完成。 STORE 的 task 273 三次页表翻译重入由约 1710–1992 秒降到 179–195 秒。LOAD 正常终态和上一轮同为 6 条，五个长读根仍在途，定时采样反复命中有限域化简。 [简报](brief-long-test-1125b.md) · [上一轮](result-long-1125.md) · [调度监控][batch-watch]

| 指令 | 节点／线程 | 进程退出（秒） | 正常终态／错误叶 | 成功根／在途根 | 缓存 |
| --- | --- | ---: | ---: | ---: | --- |
| LOAD 重跑 | `public-4090server`／48 | 7816.32 | 6／0 | 47／5 | 未发布 |
| STORE | `public-Super-Server`／64 | 7230.03 | 13／0 | 65／0¹ | partial，另有 5 项未完成 |

¹ STORE 的根事件均有结束记录。manifest 的 5 项是在途或排队的路径工作，计数口径为 `ProgramStop`。两项调度进程均已回收，节点预约归零。 [调度结案][batch-final] · [STORE manifest][store-manifest] · [抽样报告][store-judge]

## 受测版本与命令

- Isla `4a98d3cecea996abc680cdb16e31c5007211cb03`。工作树为 `.worktree/isla-long-1125b-20261125`，分支为 `perf/long-1125b`。提交已包含 W 的原生增量重写、小式缓存、构造期折叠和 Jump 判定合并。启动前执行 `git merge isarch`，结果为 `Already up to date`，HEAD 仍为上述提交。用 Rust 1.93.1、`CARGO_TARGET_DIR` 指向仓库外的 `target-long-1125b`、`cargo build --locked -j 16 --release --bin isarch` 构建含调试符号的 release，合并检查后再执行同一构建命令。ELF Build ID 为 `43d5e49b92a575bf5ffec5fef29226e7fd644e51`，两项实际复制的 isarch SHA-256 均为 `f4c43a59023d219a32a2c3d61157172a03697e9526cc7a4dcd1f6415579376eb`。 [首次构建][build] · [合并后构建][build-after] · [来源记录][provenance]
- LOAD 使用 `public-4090server`／T48，STORE 使用 `public-Super-Server`／T64。两项使用完全相同的 `rv64d.ir` 和 `scenario-B-retry.toml`，SHA-256 前缀分别为 `94c807fab1ef`、`3642f7aad24e`。本机使用官方 Z3 `d6c9b4fbb`，4090 按上一轮用显式 glibc loader 加载随任务分发的同一 Z3 和 ELF 依赖。 [LOAD argv][load-argv] · [STORE argv][store-argv] · [场景配置][load-config] · [调度参数][batch]
- 两项保留逐路径 `--timeout 7200s`，加 `--program-timeout 7200s`。共享 scheduler 外限为 7800 秒。包装器让 isarch 自己发起整场停止，并监测 manifest 出现的时刻，给分片同步和发布留出 600 秒。路径缓存采用 `--path-cache-only --path-cache-write cache/<CLAUSE> --path-cache-format bin`。沿用每 600 秒目录及 GDB 采样、120 GB 产物上限、3 GiB 文件系统余量及探索期间 30 分钟无日志增长保护。STORE 在四个指定时点用 `cpu-clock:u`、49 Hz、DWARF 采样 60 秒。GDB 在同档 perf 采样后附着。 [包装器][wrapper] · [调度参数][batch]

## LOAD

4090／T48。首个进程在 worker 租约过期后被 scheduler 回收。监督器收到 SIGTERM，清理后记录 143 和 4188.26 秒，OOM 为 0。首场日志记有 6 条已检查正常终态、47 个成功根、2 个提交前缀、5 个在途读根。没有 `exit.json` 或缓存产物。scheduler 在同一节点上用原任务和输入启动第二次 attempt。两次分别保留诊断，下面使用第二次作为两小时结果。 [首场调度证据][load-first-scheduler] · [首场统计][load-first-summary]

重跑于北京时间 06:28:35.161 开始。探索日志记录 6 条已检查正常终态、0 个错误叶、47 个成功根、2 个提交前缀及 5 个在途读根。两小时结束后 600 秒内未进入路径缓存写出。7800 秒外限到达后包装器收到 SIGTERM，等 15 秒后用 SIGKILL 回收子进程，`exit.json` 记录子进程为 `-9`，总用时 7816.32 秒。scheduler 返回 124，确认进程组回收，scope OOM 为 0。日志无 panic，未记录逐路径到限丢弃。无 manifest、待发布 manifest 和 bincode 分片，读回及样本核对无输入。 [退出记录][load-exit] · [调度结果][load-scheduler] · [产物取回记录][load-fetch-cache] · [诊断汇总][load-summary]

### 根时间线

7 个 `translateDataAddr@6` 根最晚在第 274.6 秒完成，上轮约第 695.1 秒。两个短读根用时 48.7 和 50.9 秒，上轮是 99.6 和 111.5 秒。同一批另外 5 个 `vmem_read_addr@149` 根本轮仍在途，最后登记位置均为 `MemoryOpResult_drop_meta<b>@1 / finish_arrivals`，约 68.6 万步。最后一次登记已滞后约 2986–4077 秒。表中在途用时来自结束前最后一份快照，覆盖了 7200 秒以后的等待。 [全量根时间线][load-roots] · [上一轮](result-long-1125.md#load)

| 根 | task | 开始（秒） | 结束（秒） | 本轮用时（秒） | 结果 | 上一轮用时（秒） |
| --- | --- | --- | --- | --- | --- | --- |
| `translateDataAddr@6` | 278 | 88.4 | 128.5 | 40.7 | 成功 | 80.6 |
| `translateDataAddr@6` | 275 | 88.4 | 132.5 | 42.9 | 成功 | 96.5 |
| `translateDataAddr@6` | 277 | 98.4 | 142.5 | 44.8 | 成功 | 99.5 |
| `translateDataAddr@6` | 274 | 110.4 | 156.5 | 45.8 | 成功 | 91.9 |
| `translateDataAddr@6` | 280 | 120.4 | 162.5 | 42.3 | 成功 | 93.9 |
| `vmem_read_addr@149` | 275 | 132.5 | — | 7682.5 | 仍在途，`MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | 6290.8（在途） |
| `vmem_read_addr@149` | 277 | 142.5 | — | 7671.7 | 仍在途，`MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | 6271.8（在途） |
| `translateDataAddr@6` | 279 | 208.6 | 224.6 | 17.6 | 成功 | 23.4 |
| `vmem_read_addr@149` | 279 | 226.6 | 274.6 | 48.7 | 成功 | 99.6 |
| `translateDataAddr@6` | 276 | 256.6 | 274.6 | 18.7 | 成功 | 18.1 |
| `vmem_read_addr@149` | 276 | 274.6 | 324.7 | 50.9 | 成功 | 111.5 |
| `vmem_read_addr@149` | 280 | 440.8 | — | 7373.0 | 仍在途，`MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | 6359.6（在途） |
| `vmem_read_addr@149` | 274 | 591.0 | — | 7224.5 | 仍在途，`MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | 6318.8（在途） |
| `vmem_read_addr@149` | 278 | 683.2 | — | 7131.5 | 仍在途，`MemoryOpResult_drop_meta<b>@1 / finish_arrivals` | 6513.3（在途） |

### 栈与目录大小

重跑的 11 次 GDB 均返回 0，93 条线程栈均有 Isla Rust 帧。50 条经过 `Z3_simplify`，2 条经过 `Z3_solver_check_assumptions`，2 条经过 `Z3_solver_check`，1 条经过 `Z3_substitute`。6600 秒档的五个执行线程中，四个在 `Rewrites::narrow` 调用的 `Ast::simplify_native → Z3_simplify`，另一个仍在 `Rewrites::narrow` 的子图代入逻辑。上一轮同样反复采到化简，80 条 Rust 线程栈中有 43 条命中。本轮的峰值 RSS 为 14.89 GiB，上一轮为 26.25 GiB。最后一档栈早于限时 600 秒，收尾期间的实际阻塞点未采样。 [6600 秒栈][load-stack] · [全部栈和统计][load-summary] · [上一轮采样](result-long-1125.md#栈与上次两小时对照)

已返回查询中，`sys/vmem_utils.sail:183:6` 的 3 次分支可行性检查累计 1266 秒，最长 555 秒。定时栈中重复出现的化简调用不计入这些查询耗时。 [查询统计][load-summary]

当前整场停止的 Z3 中断线程只遍历 `solver_check` 登记的活动上下文。`Ast::simplify_native` 直接调用 `Z3_simplify`，没有经由该登记。采样表明五个长读根的化简和子图代入仍需关注。 [检查登记][z3-check-entry] · [化简入口][z3-simplify-entry]

| 计划时刻（秒） | 观察时刻（秒） | 目录 MB | 峰值 RSS GiB | 缓存 MB |
| --- | --- | --- | --- | --- |
| 0 | 0.00 | 0.04 | 0.00 | 0.000 |
| 600 | 600.00 | 31.40 | 7.30 | 0.000 |
| 1200 | 1200.00 | 45.38 | 9.05 | 0.000 |
| 1800 | 1800.00 | 52.54 | 9.10 | 0.000 |
| 2400 | 2400.00 | 59.69 | 9.32 | 0.000 |
| 3000 | 3000.00 | 67.12 | 11.50 | 0.000 |
| 3600 | 3600.00 | 74.58 | 13.99 | 0.000 |
| 4200 | 4200.00 | 81.97 | 14.68 | 0.000 |
| 4800 | 4800.00 | 89.20 | 14.78 | 0.000 |
| 5400 | 5400.00 | 96.36 | 14.82 | 0.000 |
| 6000 | 6000.00 | 103.51 | 14.86 | 0.000 |
| 6600 | 6600.00 | 110.67 | 14.87 | 0.000 |
| 7200 | 7200.00 | 117.82 | 14.87 | 0.000 |

## STORE

本机 T64。进程运行 7230.03 秒，主动返回 124。第 7228.02 秒首次观测到 manifest，距整场限时 28.02 秒。调度监督器未给进程组发送停止信号，确认进程组正常收尾。无 panic，逐路径到限和求解器超时丢弃均为 0。 [退出记录][store-exit] · [调度器结果][store-scheduler] · [诊断汇总][store-summary]

`completeness=partial`，停止原因 `program-timeout`。缓存保存 13 条正常终态、0 条模型异常终态和 0 个错误叶，含 42 个段、13 条路径。5 项未完成工作计入 `ProgramStop`。两个 bin 分片共 69,350,249 字节。路径缓存写出阶段用时 10.23 秒。 [manifest][store-manifest] · [缓存阶段][store-stages]

65 个根成功、9 个拒绝、1 个提交前缀。上一轮为 51 个成功、5 个拒绝、1 个提交前缀和 1 个在途。四个首轮 `translateAddrWithPBMT@13` 根的内部计时由 112.4–211.0 秒降到 39.5–43.4 秒。同为 task 273 的三次重入，上一轮分别用 1991.5、1801.2、1709.7 秒，本轮用 190.0、195.1、178.6 秒，分别缩短到约 1/10.5、1/9.2、1/9.6。上一轮尾部还在跑 `translateDataAddr@6`，本轮三次重入后的 `translateDataAddr@6` 均已成功，依次用 103.0、106.0、110.6 秒。9 个写内存根均因 `StateEffect` 拒绝，位置仍为 `vmem_write_addr@135`，每次用 0.57–2.84 毫秒，之后由普通路径执行。 [全量根时间线][store-roots] · [上一轮](result-long-1125.md#store)

### 根时间线

开始与结束按包装器看见日志的时间记录，根用时取 isarch 内部计时。上一轮用时按根位置、task 和出现顺序对照。 [事件原文][store-events]

| 根 | task | 开始（秒） | 结束（秒） | 本轮用时（秒） | 结果 | 上一轮用时（秒） |
| --- | --- | --- | --- | --- | --- | --- |
| `translationMode@2` | 276 | 12.0 | 12.0 | 0.0 | 成功 | 0.0 |
| `translateAddrWithPBMT@13` | 276 | 12.0 | 52.1 | 39.5 | 成功 | 112.4 |
| `translationMode@2` | 275 | 16.0 | 16.0 | 0.0 | 成功 | 0.0 |
| `translateAddrWithPBMT@13` | 275 | 16.0 | 56.1 | 41.0 | 成功 | 121.1 |
| `translationMode@2` | 274 | 16.0 | 16.0 | 0.0 | 成功 | 0.0 |
| `translateAddrWithPBMT@13` | 274 | 16.0 | 56.1 | 39.7 | 成功 | 127.3 |
| `translationMode@2` | 273 | 24.0 | 24.0 | 0.0 | 成功 | 0.0 |
| `translateAddrWithPBMT@13` | 273 | 24.0 | 68.1 | 43.4 | 成功 | 211.0 |
| `translateDataAddr@6` | 274 | 56.1 | 80.1 | 24.3 | 成功 | 171.6 |
| `translateDataAddr@6` | 275 | 58.1 | 82.1 | 24.1 | 成功 | 90.7 |
| `vmem_write_addr@106` | 275 | 82.1 | 82.1 | 0.0 | 拒绝，StateEffect | 0.0 |
| `translateDataAddr@6` | 276 | 120.1 | 134.1 | 13.4 | 成功 | 16.4 |
| `vmem_write_addr@106` | 276 | 134.1 | 134.1 | 0.0 | 拒绝，StateEffect | 0.0 |
| `translateDataAddr@6` | 273 | 190.1 | 222.2 | 31.7 | 成功 | 91.0 |
| `vmem_write_addr@106` | 273 | 222.2 | 222.2 | 0.0 | 拒绝，StateEffect | 0.0 |
| `vmem_write_addr@106` | 274 | 314.2 | 314.2 | 0.0 | 拒绝，StateEffect | 0.0 |
| `vmem_write_addr@218` | 276 | 803.2 | 803.2 | 0.0 | 拒绝，StateEffect | — |
| `vmem_write_addr@218` | 273 | 1615.7 | 1615.7 | 0.0 | 拒绝，StateEffect | 0.0 |
| `translationMode@2` | 273 | 2185.4 | 2187.4 | 0.1 | 成功 | 0.1 |
| `translateAddrWithPBMT@13` | 273 | 2187.4 | 2377.4 | 190.0 | 成功 | 1991.5 |
| `translationMode@2` | 273 | 2703.3 | 2703.3 | 0.1 | 成功 | 0.2 |
| `translateAddrWithPBMT@13` | 273 | 2703.3 | 2899.4 | 195.1 | 成功 | 1801.2 |
| `translationMode@2` | 273 | 3002.0 | 3002.0 | 0.1 | 成功 | 0.2 |
| `translateAddrWithPBMT@13` | 273 | 3002.0 | 3180.8 | 178.6 | 成功 | 1709.7 |
| `translateDataAddr@6` | 273 | 3206.9 | 3308.9 | 103.0 | 成功 | 71.3（在途） |
| `vmem_write_addr@106` | 273 | 3308.9 | 3308.9 | 0.0 | 拒绝，StateEffect | — |
| `translateDataAddr@6` | 273 | 3722.8 | 3828.9 | 106.0 | 成功 | — |
| `vmem_write_addr@106` | 273 | 3828.9 | 3828.9 | 0.0 | 拒绝，StateEffect | — |
| `translateDataAddr@6` | 273 | 3842.9 | 3952.9 | 110.6 | 成功 | — |
| `vmem_write_addr@106` | 273 | 3952.9 | 3952.9 | 0.0 | 拒绝，StateEffect | — |

### 栈与 perf

11 个时点采集 GDB，其中 10 个取得带 Isla Rust 帧的栈，共 76 条 Rust 线程栈。4800 秒档及其补采都超出 GDB 的 50 秒等待，未取得可用栈。6000 秒档补采成功。四个 perf 窗均返回 0。以下 API 按每条栈是否出现该帧计数，libz3 按叶帧计数。取样跨度来自有效样本的首末时间戳。 [GDB 及采集文件][store-dir] · [perf 计数][store-perf]

| 计划时刻（秒） | 有效样本 | 跨度（秒） | libz3 叶帧 | `Z3_solver_check_assumptions` | `Z3_simplify` | `Z3_substitute` |
| --- | --- | --- | --- | --- | --- | --- |
| 0600 | 7,315 | 60.0 | 7,139（97.59%） | 5,470（74.78%） | 856（11.70%） | 0（0.00%） |
| 1800 | 5,556 | 72.6 | 5,542（99.75%） | 3,462（62.31%） | 0（0.00%） | 0（0.00%） |
| 3600 | 17,161 | 59.6 | 16,925（98.62%） | 8,530（49.71%） | 0（0.00%） | 0（0.00%） |
| 5400 | 8,224 | 60.0 | 7,906（96.13%） | 6,887（83.74%） | 0（0.00%） | 0（0.00%） |
| 合计 | 38,256 | — | 37,512（98.06%） | 24,349（63.65%） | 856（2.24%） | 0（0.00%） |

普通 `Z3_solver_check` 另占 5,097 条（13.32%）。所有样本中有 7,885 条（20.61%）未恢复到 Isla 帧。最近的可识别 Isla 调用方前 15 如下，百分比分母为全部 38,256 条样本。 [完整排名][store-ranks]

| 排名 | Isla 调用方 | 样本 |
| --- | --- | --- |
| 1 | `isla_lib::smt::z3_timeout::solver_check` | 29,446（76.97%） |
| 2 | `isla_lib::smt::Ast::simplify_native` | 858（2.24%） |
| 3 | `isla_lib::executor::stats::merge_timing::write_snapshot` | 16（0.04%） |
| 4 | `isla_lib::executor::stats::memory_stats::exp_stats` | 7（0.02%） |
| 5 | `isla_lib::executor::stats::merge_diagnostics::print_with_trigger` | 4（0.01%） |
| 6 | `isla_lib::smt::Solver<B>::translate_exp` | 4（0.01%） |
| 7 | `isla_lib::smt::dump::<impl isla_lib::smt::Solver<B>>::checkpoint_snapshot` | 3（0.01%） |
| 8 | `isla_lib::smt::Solver<B>::bind_constant` | 3（0.01%） |
| 9 | `isla_lib::smt::rewrite::small_rewrite_input` | 2（0.01%） |
| 10 | `isla_lib::smt::Ast::mk_bv_u64` | 2（0.01%） |
| 11 | `isla_lib::smt::const_binding::ConstBinding::ast` | 2（0.01%） |
| 12 | `isla_lib::executor::stats::merge_timing::Costs::json` | 2（0.01%） |
| 13 | `isla_lib::smt::Solver<B>::check_sat_with_strategy` | 1（0.00%） |
| 14 | `isla_lib::smt::transaction::<impl isla_lib::smt::Solver<B>>::start_transaction_with_guard` | 1（0.00%） |
| 15 | `isla_lib::smt::deferred_assertions::<impl isla_lib::smt::Solver<B>>::with_deferred_region_queries` | 1（0.00%） |

带假设检查占比从上一轮 89.61% 降到 63.65%，化简从 5.74% 降到 2.24%，两轮均未采到代入 API。新版 856 条化简样本均出现在 600 秒窗。查询日志的最大耗时位置为 `sys/vmem_utils.sail:243:9`，14 次带假设检查累计 25,195 秒，最长一笔 6926 秒。累计时间按线程相加，含整场停止时才返回的查询。多项优化同时合入，且共享节点负载会波动，实测倍数对应本轮整套版本。 [查询汇总][store-summary] · [上一轮 perf](result-long-1125.md#perf-与调用方)

### 目录大小与峰值 RSS

| 计划时刻（秒） | 观察时刻（秒） | 目录 MB | 峰值 RSS GiB | 缓存 MB |
| --- | --- | --- | --- | --- |
| 0 | 0.00 | 216.78 | 0.00 | 0.000 |
| 600 | 600.00 | 232.44 | 4.49 | 0.000 |
| 1200 | 1200.00 | 301.47 | 4.68 | 0.000 |
| 1800 | 1800.00 | 309.08 | 6.52 | 0.000 |
| 2400 | 2400.00 | 367.00 | 8.64 | 0.000 |
| 3000 | 3000.00 | 376.94 | 11.06 | 0.000 |
| 3600 | 3600.00 | 387.08 | 13.77 | 0.000 |
| 4200 | 4200.00 | 542.66 | 17.42 | 0.000 |
| 4800 | 4800.00 | 543.83 | 18.96 | 0.000 |
| 5400 | 5400.00 | 545.56 | 19.37 | 0.000 |
| 6000 | 6000.00 | 619.24 | 20.60 | 0.000 |
| 6600 | 6600.00 | 623.33 | 22.12 | 0.000 |
| 7200 | 7200.00 | 631.24 | 24.84 | 0.000 |



### 缓存读回与抽样

- 用本轮 `store/isarch`、原 `store/rv64d.ir`、原 `store/scenario-B-retry.toml` 和官方 Z3，在本机执行 `--path-cache-read cache/STORE --path-cache-encoding bin --path-cache-recompute-facts`。两次均读到 13 条路径和 42 个段，结构校验成功，重建得到相同的 DAG（`dto_equal=true`）。首次把重算和导出放在同一命令中，1800 秒加 15 秒回收后退出 137，未完成重算。随后仅重算静态事实，5400 秒加 15 秒回收后仍退出 137，阶段日志未出现 `fast_facts`。追加 5400 秒是因为首次重算已返回多次检查，但尚无全量完成记录。 [首次重算命令][store-recompute-argv] · [首次退出][store-recompute-exit] · [单独重算阶段][store-facts-stages] · [单独重算退出][store-facts-exit]
- 为验证已保留终态，另行从同一缓存导出样本。3600 秒限时内留下 9 份完整 JSONL 样本，导出进程到限后退出 137。从中按首次出现的路径签名选 3 份，另行执行 `--check-samples`。用时 696.01 秒，退出 0。每份均被 1 条路径接纳且后态一致，`completed=false` 与 partial 一致。抽样覆盖这三份输入，整份缓存的静态事实重算仍未完成。 [导出参数][store-export-argv] · [导出退出][store-export-exit] · [抽样命令][store-judge-argv] · [抽样报告][store-judge]
- T2 可在本轮产物的 `store/` 下读取 `cache/STORE`，其中包含 `manifest.json`、`segments.bin` 和 `paths.bin`。回放用该目录的 `isarch`、`rv64d.ir`、`scenario-B-retry.toml`，加 `--path-cache-read cache/STORE --path-cache-encoding bin solve-state --clause=STORE`。三份已核对样本位于 `readback-samples/sample-3.jsonl`。本轮没有可交付的 LOAD 缓存。 [STORE 产物目录][store-dir] · [manifest][store-manifest] · [三份样本][store-sample]


[build]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/build.log
[build-after]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/build-after-merge.log
[provenance]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt
[batch]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/batch.json
[batch-watch]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/batch-watch.jsonl
[wrapper]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/run-long.py
[load-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/argv.json
[store-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/argv.json
[load-config]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/scenario-B-retry.toml
[store-dir]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/
[store-exit]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/exit.json
[store-scheduler]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/post-scheduler-result.json
[store-summary]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/run-summary.json
[store-manifest]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/cache/STORE/manifest.json
[store-stages]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/output/path-cache-stages.jsonl
[store-roots]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/root-timeline.tsv
[store-events]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/roots.jsonl
[store-perf]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/perf-summary.json
[store-ranks]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/perf-ranks.tsv
[load-exit]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/exit.json
[load-scheduler]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/scheduler-result.json
[load-summary]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/run-summary.json
[load-first-scheduler]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load-interrupted/scheduler-result.json
[load-first-summary]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load-interrupted/run-summary.json
[load-roots]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/root-timeline.tsv
[load-stack]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/stack-6600.log
[load-fetch-cache]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/fetch-cache.log
[batch-final]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/batch-scheduler-final.json
[store-judge]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/judge-report.json
[z3-check-entry]: ../../../../../.worktree/isla-long-1125b-20261125/isla-lib/src/smt/z3_timeout.rs#L68
[z3-simplify-entry]: ../../../../../.worktree/isla-long-1125b-20261125/isla-lib/src/smt.rs#L1392
[store-recompute-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback/recompute-argv.json
[store-recompute-exit]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback/recompute-exit.json
[store-facts-stages]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-facts/output/path-cache-stages.jsonl
[store-facts-exit]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-facts/recompute-exit.json
[store-export-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/export-argv.json
[store-export-exit]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/export-exit.json
[store-judge-argv]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/judge-argv.json
[store-sample]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/readback-samples/sample-3.jsonl
