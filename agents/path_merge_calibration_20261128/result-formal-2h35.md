# T1 冻结 SD、LOAD 两小时正式验收（2026-12-01）

**LOAD 通过，SD 未通过。** isarch `7c61e199` 的冻结 LOAD 在 5,558.86 秒正常退出，写出 `completeness=complete` 的 DAG，错误、panic、未完成路径均为 0。SD 达到 7,200 秒程序限时，收尾时写出 `completeness=partial` 的清单，错误和 panic 为 0，未完成路径 3 条。T1 的两条指令联合验收尚未达标。[LOAD 清单](../../output/formal-2h35-20261201/load/evidence/cache/LOAD/manifest.json) · [SD 清单](../../output/formal-2h35-20261201/sd/evidence/cache/STORE/manifest.json)

## 阶段和终态

时间为各自 isarch 子进程启动后的墙钟秒数。义务条数、检查结果和发布时刻取本次日志。写出时刻采用清单发布后程序打印的 `[PATH_CACHE_WRITE]`。[SD 日志](../../output/formal-2h35-20261201/sd/evidence/probe.log) · [LOAD 日志](../../output/formal-2h35-20261201/load/evidence/probe.log)

| 项目 | SD（4090） | LOAD（本机） |
| --- | --- | --- |
| `n=1、2、4、8` 各片开始 | 45.41、53.67、127.39、379.59 | 31.25、36.56、98.54、287.00 |
| 四片到齐 | 2,199.14，`vmem_write_addr@298` | 2,023.80，`vmem_read_addr@277` |
| 出口义务认证开始 → 返回 | 2,526.33 → 3,219.80，1,480 项，`Unsat` | 2,261.83 → 3,391.01，1,449 项，`Unsat` |
| 首片 `n=1` 开始 → 返回 | 3,228.70 → 3,429.67，`Sat` | 3,393.83 → 3,652.32，`Sat` |
| 交付前已返回的错误路径原生检查 | 9 次，累计 3,619.56 秒 | 11 次，累计 1,290.82 秒 |
| 整组出口交付 | 7,202.06，到限收尾中 | 4,986.29 |
| 交付后原生检查及验真 | 无记录 | `execute LOAD` 的 `Ok(data)` 分支，5,015.14 开始，5,252.55 原生查询返回（237.40 秒），5,261.96 记录 `Sat` 且模型验真通过 |
| 终态收集 | 0 条完成路径 | 5,261.96 收集 1 条正常终态 |
| DAG 清单写出 | 7,217.67，`partial`，0 条路径、0 个 DAG 段 | 5,554.87，`complete`，1 条正常路径、3 个 DAG 段 |
| 子进程结束 | 7,219.12，退出码 124，`program-timeout` | 5,558.86，退出码 0 |
| 错误／panic／未完成路径 | 0／0／3，三条均为 `ProgramStopped` | 0／0／0 |
| isarch 峰值 RSS | 15,197,912 KiB（14.49 GiB） | 15,646,308 KiB（14.92 GiB） |

LOAD 的交付后分支检查用已保存的出口片约束和 69 项相容取值构造一次片内原生查询。化简后的查询有 33,150 个节点。程序在完整前提上验真该查询返回的模型，收集正常终态，随后写出 `segments.bin`、`paths.bin` 和清单。[续接检查](../../output/formal-2h35-20261201/load/evidence/probe.log#L1179) · [最终汇总](../../output/formal-2h35-20261201/load/evidence/output/rv64_zLOAD.json) · [进程终态](../../output/formal-2h35-20261201/load/evidence/run.json)

## SD 到限位置

SD 到限时仍处于 `vmem_write_addr` 整组出口的交付前错误路径认证。最后一次已记录的原生查询来自 Sail 函数 `check_PTE_permission`，位置为 `sys/vmem_pte.sail:143` 的 `assert(pte_W ==> pte_R)`。该查询用时 1,082.27 秒，在 7,078.57 秒返回。从这次返回到 7,200 秒限时有 121.43 秒未见新进展，到 7,202.06 秒才出现交付事件。现有诊断缺少这段空窗内调用的开始时间和准确源码位置，单次在途查询的已运行时间无法确认。程序随后汇总了 3 条 `ProgramStopped`，两层监督器均无外部停止记录。[最后一次原生查询与交付](../../output/formal-2h35-20261201/sd/evidence/probe.log#L1023) · [Sail 断言](../../sail-riscv/model/sys/vmem_pte.sail#L143) · [最终汇总](../../output/formal-2h35-20261201/sd/evidence/output/rv64_zSTORE.json) · [进程终态](../../output/formal-2h35-20261201/sd/evidence/run.json)

两项已返回的交付前错误路径检查均来自第 143 行。SD 9 次原生耗时按返回顺序为 3.39、2.56、475.26、135.44、5.62、634.75、316.46、963.80、1,082.27 秒。LOAD 11 次依次为 4.00、2.74、38.21、204.83、5.50、60.72、51.17、153.03、97.99、182.52、490.11 秒。两项跑在不同的共享节点，耗时用于说明各自的时间分布。[SD 检查序列](../../output/formal-2h35-20261201/sd/evidence/probe.log#L1015) · [LOAD 检查序列](../../output/formal-2h35-20261201/load/evidence/probe.log#L1168)

## 版本、配置和证据

- 在独立 Git 工作树检出 `7c61e1995a475306e86c06df0d7fa990b5abc3fa`，用 Rust 1.93.1 和 `cargo build --release --locked --offline --config profile.release.debug=false -j16 --bin isarch` 构建。两项使用同一 release 构建和 Z3 5.4.0，沿用上一轮的诊断配置，未在源码中插桩。[构建日志](../../output/formal-2h35-20261201/build/job.log)
- 冻结输入直接沿用 `ok-branch34` 的 `rv64d.ir` 和两份 `scenario.toml`。SD 为 `STORE / 0x0020b023`，LOAD 为 `LOAD / 0x0000b103`。两项均用 `-T 32 --path-merging --merge-diagnostics detail --path-cache-only`，以二进制格式写路径缓存，程序限时 7,200 秒，调度外限 7,260 秒。4090 有可用配额，派 SD 过去，与本机 LOAD 并行。[冻结输入来源](result-ok-branch34.md#冻结指令正式验收) · [SD 任务配置](../../output/formal-2h35-20261201/sd/task.json) · [LOAD 任务配置](../../output/formal-2h35-20261201/load/task.json) · [调度配置](../../output/formal-2h35-20261201/formal-batch.json)
- 复用上一轮修正的监督器，移除旧任务的固定日期截止，保留 1,800 秒无进展条件，记录在途快照和内核返回的子进程峰值 RSS。两项均记录到程序退出，SD 的退出由内部程序限时触发。共享调度队列仍有其他议题的任务，保留其运行。[本轮监督器](../../output/formal-2h35-20261201/run-formal.py) · [调度结果](../../output/formal-2h35-20261201/scheduler/queue-status.json)
