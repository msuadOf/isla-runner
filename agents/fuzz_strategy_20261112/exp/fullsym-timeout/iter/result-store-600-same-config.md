# STORE 600 秒同等配置重比

**当前版 `33d18fcc` 在同等配置下两次发生线程栈溢出，分别在 280.008 秒和 275.566 秒中止。** 基线 `42ded6f1` 两次都跑满 600 秒。四场的四个翻译长根均未汇合，因此长根完成时间的差距仍无法量出。临近 275 秒时，两种求解器策略下的区域计时差异方向不一致。可重复确认的问题是当前版在页表遍历阶段提前中止，四个根当时还未进入出口验证或提交。 [四场汇总](../../../../../.worktree/store-600-same-config-20261124/comparison.json) · [共同窗口](../../../../../.worktree/store-600-same-config-20261124/common-window.json)

## 四场结果

| 求解器返回 unknown 时 | Isla | 包装器用时（秒） | scheduler 退出码 | 翻译长根完成 | MERGE_STATS 尝试／成功 | 拒绝原因计数 | 峰值 RSS（GiB） | panic 或中止 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| `dead` | `42ded6f1` | 600.668 | 124 | 0／4 | 30,596／30,508 | `union_payload` 72 | 3.54 | 无，程序到限 |
| `dead` | `33d18fcc` | 280.008 | 134 | 0／4 | 30,503／30,485 | 0 | 2.80 | 线程栈溢出，SIGABRT |
| `panic` | `42ded6f1` | 600.723 | 124 | 0／4 | 30,596／30,508 | `union_payload` 72 | 3.55 | 无，程序到限 |
| `panic` | `33d18fcc` | 275.566 | 134 | 0／4 | 30,547／30,525 | 0 | 2.89 | 线程栈溢出，SIGABRT |

计数来自每场最后一条完整的 `MERGE_STATS_SNAPSHOT`。尝试数包含尚在执行的区域。四场日志均无求解器返回 unknown 或 Rust `panicked at` 的记录，scheduler 的 OOM 计数均为 0，也没有发布 STORE DAG。当前版两场在中止前的末条诊断都来自打印 `task_restore` 的 Rust worker；日志没有溢出线程的调用栈，触发溢出的具体函数仍未确定。 [调度结果](../../../../../.worktree/store-600-same-config-20261124/scheduler-run/results.jsonl) · [当前版 dead 末尾](../../../../../.worktree/store-600-same-config-20261124/current-dead/raw.log#L74050) · [当前版 panic 末尾](../../../../../.worktree/store-600-same-config-20261124/current-panic/raw.log#L74167)

## 翻译长根完成时间

四场都启动了以下四个 `translateAddrWithPBMT@13` 根。表中的「无」表示没有根完成时间，括号为该场最后一份区域快照记录的位置。基线取到限信号快照，当前版取退出前最后一份周期快照。

| task | 基线 `dead` | 当前版 `dead` | 基线 `panic` | 当前版 `panic` |
| ---: | --- | --- | --- | --- |
| 273 | 无（`add_to_TLB@45`） | 无（`pt_walk@276`） | 无（`add_to_TLB@45`） | 无（`pt_walk@276`） |
| 274 | 无（`zero_extend@0`） | 无（`pt_walk@276`） | 无（`add_to_TLB@62`） | 无（`pt_walk@502`） |
| 275 | 无（`add_to_TLB@61`） | 无（`pt_walk@327`） | 无（`add_to_TLB@61`） | 无（`pt_walk@516`） |
| 276 | 无（`add_to_TLB@95`） | 无（`pt_walk@167`） | 无（`tlb_hash@14`） | 无（`pt_walk@167`） |

四份日志都有各根的臂内推演开始事件，均无推演结束、出口验证或提交事件。上一轮 Super-Server 上的基线曾在 453–549 秒汇合四根。本次 4090 上两个基线都未汇合，直接的版本对照以本次四场为准。 [逐根事件和末窗位置](../../../../../.worktree/store-600-same-config-20261124/comparison.json) · [此前基线](result-within-clint.md#store-基线)

## 退出前的区域计时

四场取进程启动后 274.5–275.0 秒的周期快照。区域秒数只累计已经结束的尝试，并扣除子区域时间。线程并行，累计秒数可以超过整场墙钟时间。

| 指标 | 基线 `dead` | 当前版 `dead` | 基线 `panic` | 当前版 `panic` |
| --- | ---: | ---: | ---: | ---: |
| `pt_walk@236`（次数／秒） | 16／184.81 | 17／226.21 | 17／232.27 | 17／231.18 |
| `pt_walk@386`（次数／秒） | 24／93.72 | 25／117.27 | 25／114.57 | 25／112.30 |
| 结束的区域尝试数 | 30,520 | 30,485 | 30,485 | 30,525 |

`dead` 下，当前版在这两个页表遍历位置累计多用 41.40 秒和 23.55 秒，各多记一次已结束区域。换到 `panic` 后，两处完成次数相同，当前版分别少用 1.09 秒和 2.27 秒。两次中止都发生在臂内推演，因此本轮无法比较提交耗时。 [同期区域快照](../../../../../.worktree/store-600-same-config-20261124/common-window.json)

## 运行口径和证据

- 基线直接复用原实跑的 `42ded6f1` 二进制，当前版复用 `load2h-defchain/isarch`（`33d18fcc`）。四场从基线 `argv.txt` 复用冻结的 RV64D IR、同一份 B-retry TOML、Z3 运行库和观察器。该 TOML 没有设置部分提交开关，当前版十项开关默认关闭。四场的参数除 `--solver-on-unknown` 取值外逐项相同，逐路径限时为 3600 秒，缓存格式为 `bin`。 [基线实参](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/argv.txt) · [本次任务与参数](../../../../../.worktree/store-600-same-config-20261124/batch.json)
- scheduler 等待 4090 空出后按基线 `dead`、当前版 `dead`、基线 `panic`、当前版 `panic` 的顺序逐项派发。四场都在 `public-4090server`，预约 48 个逻辑核，Isla 使用 `-T 64`。程序限时 600 秒、调度外限 660 秒、每项 RSS 上限 64 GiB。进程栈软限沿用基线的 64 MiB。为保持计时口径一致，四场都用日志和 0.5 秒字节位置采样，均未附加 GDB。 [节点配置](../../../../../.worktree/store-600-same-config-20261124/nodes.conf) · [运行包装器](../../../../../.worktree/store-600-same-config-20261124/run-store.py)
- 四项均已确认退出，远端进程组为空，四个 scope 已释放。原始日志、退出记录、采样和调度结果已取回至 `.worktree/store-600-same-config-20261124/`，scheduler 引用的文件均保留。 [基线 dead](../../../../../.worktree/store-600-same-config-20261124/base-dead/audit.json) · [当前版 dead](../../../../../.worktree/store-600-same-config-20261124/current-dead/audit.json) · [基线 panic](../../../../../.worktree/store-600-same-config-20261124/base-panic/audit.json) · [当前版 panic](../../../../../.worktree/store-600-same-config-20261124/current-panic/audit.json)
