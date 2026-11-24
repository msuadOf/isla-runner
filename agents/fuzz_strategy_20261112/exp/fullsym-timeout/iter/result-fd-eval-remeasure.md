# 有限域候选直接求值的 4090 复测

**LOAD 在 4090 单任务条件下未观察到提速。** 四场都完成相同的两个翻译根。先取两根的场内中位数，再平均同一开关的两场，关闭为 571.12 秒，开启为 579.41 秒，增加 8.29 秒（+1.45%）。两组顺序配对分别为 +0.62% 和 +2.30%。关闭组复测相差 11.06 秒（1.94%），开启组相差 1.66 秒（0.29%）。分别取两次里较快的一场，关闭为 565.59 秒，开启为 578.58 秒（+2.30%）。这点差距与复测波动处于同一量级。四场都结束 33 个根，5 个翻译根到限仍在执行，本机约 +45% 的结果未重现。 [逐场数据][measurements]

**STORE 在 400 秒窗口内未能比较翻译根耗时。** 四场均启动 4 个翻译根，到限均在途，全部根的结束数均为 22。关闭组两次 CPU 时间相差 0.23 秒，开启组相差 1.51 秒。逐根耗时只有下限，无法在这个窗口内复核此前本机测得的 5.4% 降幅。 [逐场数据][measurements]

4090 在每场运行期间只承载本次预约的 scheduler 任务。全机仍有背景负载，各场背景占用的中位数为 8.52–8.78 个逻辑核。八场都按程序限时退出 124，未出现 panic、栈溢出、OOM 或完整 DAG。独立队列已正常关闭，各场远端进程组为空，内存 scope 已退出。 [调度与退出核对][verification] · [逐场数据][measurements]

## 逐场结果

翻译根指 `translateAddrWithPBMT@13`，读地址根指 `vmem_read_addr@149`。根数取各场 600 或 400 秒窗口，已结束的根均成功。表中「在途」后的数字为约数，用窗口限时减去该根启动采样窗的上界，表示已观察到的根内耗时下限。 [逐根事件与采样][measurements]

| 场次 | 外限／包装器退出码 | 窗内启动／结束根 | 翻译根成功／启动 | 读地址根结束／启动 | CPU 秒 | CPU 利用率（T64／48 核） | 峰值 RSS（GiB） | 背景核数中位数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01-load-off | 660／124 | 38／33 | 2／7 | 0／0 | 4149.83 | 10.79%／14.38% | 8.28 | 8.66 |
| 02-load-on | 660／124 | 38／33 | 2／7 | 0／0 | 4150.44 | 10.79%／14.38% | 8.23 | 8.60 |
| 03-load-off | 660／124 | 38／33 | 2／7 | 0／0 | 4145.17 | 10.77%／14.36% | 8.19 | 8.52 |
| 04-load-on | 660／124 | 38／33 | 2／7 | 0／0 | 4146.69 | 10.78%／14.37% | 8.27 | 8.61 |
| 05-store-off | 430／124 | 26／22 | 0／4 | 0／0 | 1582.05 | 6.17%／8.22% | 3.82 | 8.78 |
| 06-store-on | 430／124 | 26／22 | 0／4 | 0／0 | 1581.56 | 6.17%／8.22% | 3.84 | 8.71 |
| 07-store-off | 430／124 | 26／22 | 0／4 | 0／0 | 1581.82 | 6.17%／8.22% | 3.44 | 8.66 |
| 08-store-on | 430／124 | 26／22 | 0／4 | 0／0 | 1580.05 | 6.16%／8.22% | 3.75 | 8.77 |

### LOAD 翻译根（根内秒）

| task | 01 off | 02 on | 03 off | 04 on |
| --- | ---: | ---: | ---: | ---: |
| 274 | 在途（≥560） | 在途（≥550） | 在途（≥560） | 在途（≥560） |
| 275 | 在途（≥580） | 在途（≥570） | 在途（≥570） | 在途（≥570） |
| 276 | 567.82 | 576.30 | 560.45 | 570.26 |
| 277 | 在途（≥550） | 在途（≥560） | 在途（≥550） | 在途（≥560） |
| 278 | 在途（≥580） | 在途（≥580） | 在途（≥570） | 在途（≥570） |
| 279 | 585.49 | 584.18 | 570.73 | 586.90 |
| 280 | 在途（≥560） | 在途（≥560） | 在途（≥560） | 在途（≥560） |

### LOAD 读地址根（启动／结束／根内秒）

四场均无启动事件。

### STORE 翻译根（根内秒）

| task | 05 off | 06 on | 07 off | 08 on |
| --- | ---: | ---: | ---: | ---: |
| 273 | 在途（≥360） | 在途（≥370） | 在途（≥370） | 在途（≥370） |
| 274 | 在途（≥380） | 在途（≥380） | 在途（≥380） | 在途（≥380） |
| 275 | 在途（≥380） | 在途（≥380） | 在途（≥380） | 在途（≥380） |
| 276 | 在途（≥390） | 在途（≥390） | 在途（≥390） | 在途（≥390） |

### STORE 读地址根（启动／结束／根内秒）

四场均无启动事件。

## LOAD 耗时线索

- 四场 LOAD 的 CPU 秒在 4,145.17–4,150.44 之间，场间极差约 0.13%。两组各有同样的两个翻译根完成。`region_progress` 记录每个已完成翻译根均执行 235,960 步、444 次原生 Z3 检查。两根合计的原生检查耗时，按运行顺序是 78.28、82.79、82.32、83.44 秒。末次合并统计的候选尝试数四场均为 53,535。 [逐场查询与候选数据][measurements]
- 冻结日志缺少四处直接求值的命中、未命中和 Z3 回退计数。开启时，求值器遇到未知符号或不支持的运算会交回原流程，可能先遍历一段 AST，再做原来的代入与化简。现有日志可核对原生 Z3 检查的数量和耗时，仍缺少能给这条回退路径定量分账的数据。 [直接求值器](../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/ground.rs#L297) · [分支候选排除](../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs#L465)

## 运行口径与证据

- 按 LOAD off、on、off、on，再 STORE off、on、off、on 的顺序运行，每次等上一场退出后再提交。LOAD 程序／调度外限 600／660 秒，STORE 为 400／430 秒。八场均用 `-T 64`、逐路径 3600 秒、`default` tactic、bincode、`ISLA_STATS=1`。LOAD 的求解器 unknown 策略为 `panic`，STORE 为 `dead`，STORE 进程栈软限由原监督器设为 64 MiB。LOAD 冻结监督器的启动行写的是原实验的 630 秒外限，实际外限以 scheduler 实参中的 `660s` 为准。 [简报](brief-fd-eval-remeasure.md) · [原实验](result-fd-ground-eval.md) · [调度条目][sequence]
- 复用 Isla `d861e248f5ffd20179312319afe3b20efb02476d` 上未提交候选的同一个冻结 release `isarch`，沿用 Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）及冻结库。复用 Sail-RISC-V `2edce019` 的 `rv64d.ir`，VLEN128／ELEN64，沿用来源记录 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。远端仅把实参中的文件位置改成 staging 路径，使用随包加载器和依赖库。TOML 在同一表中显式设 `finite_domain_ground_eval = true` 或 `false`，两侧去掉这行后逐字节相同。 [冻结工作树][source] · [原始实参与采集器][collector] · [IR 来源](result-fd-ground-eval.md#验证与运行口径)
- 前两场走共享 daemon 的 `default` 会话并钉到 `public-4090server`，因为 `t1` 当时只允许本机。共享 daemon 重启期间，第 3 场的排队记录返回 125。控制端归档为 `WAITING`，节点和远端 attempt 均为空。后续使用独立 scheduler 队列接着提交第 3 场，沿用节点 owner 锁和 32 GiB 内存上限，等待现有批次释放。 [首次入队状态][shared-waiting] · [125 凭据][shared-125] · [独立队列][isolated-queue] · [独立调度日志][isolated-log]
- 根数用最后一条程序限时采样的日志偏移截取，以尝试编号去重。根内耗时读取 `merge_root_end.elapsed_seconds`。进程内启动、结束窗口按原采集器每 10 秒的日志偏移定位。CPU 秒为监督器收集的子进程用户态与系统态 CPU 时间之和，利用率分别以实测墙钟时间 × 64 和实测墙钟时间 × 48 为分母。背景核数取 scheduler 的约 45 秒 CPU 差分窗口，扣除当前调度器进程树的 CPU，用开始一分钟后的采样估计。峰值 RSS 来自监督器的 `ru_maxrss`。 [原监督器][supervisor] · [原日志汇总][summary-script] · [逐场汇总][measurements]
- 原始日志、退出凭据、运行实参与输入对象记录保存在 /data1 下的实验目录，按场次可查。本轮只做性能复测。 [01][r01] · [02][r02] · [03][r03] · [04][r04] · [05][r05] · [06][r06] · [07][r07] · [08][r08]

[sequence]: ../../../../../.worktree/fd-eval-remeasure-20261124/sequence.json
[source]: ../../../../../.worktree/isla-fd-eval-20261124/
[collector]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/
[shared-waiting]: ../../../../../.worktree/fd-eval-remeasure-20261124/03-load-off/shared-queue-waiting-state.json
[shared-125]: ../../../../../.worktree/fd-eval-remeasure-20261124/03-load-off/shared-queue-125.json
[isolated-queue]: ../../../../../.worktree/fd-eval-remeasure-20261124/isolated-queue.json
[isolated-log]: ../../../../../.worktree/fd-eval-remeasure-20261124/isolated-scheduler.log
[supervisor]: ../../../../../.worktree/fd-eval-remeasure-20261124/supervise.py
[summary-script]: ../../../../../.worktree/fd-eval-remeasure-20261124/summarize-arm.py
[measurements]: ../../../../../.worktree/fd-eval-remeasure-20261124/measurements.json
[r01]: ../../../../../.worktree/fd-eval-remeasure-20261124/01-load-off/
[r02]: ../../../../../.worktree/fd-eval-remeasure-20261124/02-load-on/
[r03]: ../../../../../.worktree/fd-eval-remeasure-20261124/03-load-off/
[r04]: ../../../../../.worktree/fd-eval-remeasure-20261124/04-load-on/
[r05]: ../../../../../.worktree/fd-eval-remeasure-20261124/05-store-off/
[r06]: ../../../../../.worktree/fd-eval-remeasure-20261124/06-store-on/
[r07]: ../../../../../.worktree/fd-eval-remeasure-20261124/07-store-off/
[r08]: ../../../../../.worktree/fd-eval-remeasure-20261124/08-store-on/
[verification]: ../../../../../.worktree/fd-eval-remeasure-20261124/verification.json
