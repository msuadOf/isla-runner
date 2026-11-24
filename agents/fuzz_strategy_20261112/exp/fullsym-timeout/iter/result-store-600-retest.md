# 合入 A、B 后的 STORE 600 秒复测

**Isla `0d6431cc` 在 4090 上跑满 600 秒，未生成完整 STORE DAG。** scheduler 确认退出码 **124**。四个 `translateAddrWithPBMT@13` 长根均通过出口可行性检查，其中一个在约 521 秒完成汇合，另外三个到限时还在提交。合并拒绝计数为 **0**，日志未见 panic 或线程栈溢出。 [调度结果](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/scheduler-retest/results.jsonl) · [日志汇总](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/log-summary.json)

## 运行与退出

- 复用两小时 LOAD 的 release `isarch`（Isla `0d6431ccef9619a82d1f43c5bfaa73853c962d55`）、RV64D IR 和 B-retry 配置。求解参数改为 `--clause=STORE` 和 `cache/STORE`，保留 `-T 64`、`--symbolic-scalar-resolver=true`、`--solver-on-unknown panic`、`--on-path-timeout dead`、逐路径限时 3600 秒及 bincode 格式。整进程限时 600 秒，scheduler 外限 660 秒，产物磁盘上限为 40 GB，每 10 秒检查一次。4090 节点使用 32 GiB 内存上限及零 swap 的 scope。 [实际求解参数](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/argv.json) · [任务清单](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/task-remote.json) · [批次](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/batch-remote.json)
- 共享 controller 已退出，采用单项前台批次。节点实际有 48 个逻辑 CPU，scheduler 按 48 核预约，Isla 仍以 `-T 64` 执行。首个请求因默认 `t1` 只允许本机而被拒绝（125）。第二个请求因远端 Python 误加载随任务传入的 glibc 而退出（127）。两次求解均未启动。正式请求用本次独立的会话配置钉住 `public-4090server`，通过 ELF loader 的 `--library-path` 仅向 Isla 提供随任务传输的运行库。 [会话配置](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/sessions-store600.toml) · [第一次派发记录](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/scheduler-run/results.jsonl) · [第二次派发记录](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/scheduler-4090/results.jsonl)
- 到达程序限时后，包装器发送 SIGTERM，Isla 退出状态为 `-15`，包装器经过 600.921 秒返回 124。峰值 RSS 为 4.94 GiB，scope 的 OOM 事件为 0，已采到的产物峰值为 97.02 MB。终态日志记录为 0，`cache/STORE`、manifest、bincode 和缓存发布阶段日志均未产生。调度控制器正常收尾，远端监督器、timeout、Isla 和进程组均已退出，scope 已释放。 [包装器退出](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/exit.json) · [产物监控](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/monitor.jsonl) · [产物清单](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/remote-files.json) · [退出核对](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/remote-exit-audit.json)

## 拒绝原因与汇合进度

到限时的合并计时快照显示 30,604 次尝试、30,601 次成功、3 次在途。最后一条拒绝快照的 `reason_counts` 为 `{}`，总数为 0，记录中也没有部分提交事件。日志共记 23 次最外层区域成功，其中 1 次为目标翻译长根。另有 88 个模型异常臂和 4 个模式匹配失败臂被配置过滤。 [完整诊断日志](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/raw.log) · [计数和在途明细](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/log-summary.json)

| task | 出口可行性检查 | 开始提交（秒） | 到限时的结果 |
| --- | --- | ---: | --- |
| 273 | Sat | 447.466 | 提交中 |
| 274 | Sat | 439.250 | 提交中 |
| 275 | Sat | 440.640 | 提交中 |
| 276 | Sat | 396.301 | 521.277 秒完成提交，耗时 124.976 秒，随后记录根汇合成功 |

## 耗时大头

到限快照中，已结束区域按独占墙钟时间累计，最耗时的三个位置为 `translate_TLB_miss@129`（627.75 秒，4 次）、`pt_walk@236`（324.00 秒，20 次）和 `translateAddrWithPBMT@13`（144.93 秒，1 次）。线程间可以并行，因此累计时间可以高于整场墙钟时间。已返回的原生 Z3 检查共 1,690 次、195.19 秒。按调用点累计，前三项为 `sys/vmem_pte.sail:143:2`（70.68 秒，单次最长 59.03 秒）、`sys/vmem_tlb.sail:144:12`（38.25 秒）和 `prelude/prelude.sail:90:29`（17.26 秒）。 [区域与原生检查计时](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/log-summary.json)

| CPU 采样窗口（秒） | 样本数 | 主要调用链 |
| --- | ---: | --- |
| 125–160 | 2,634 | 2,551 条经过有限域推导，其中 1,826 条经过 `subrange_internal` |
| 301–341 | 2,713 | 2,708 条经过 `scalar_domain_within_i64`，其中有限域改写 `Rewrites::narrow` 出现在 2,672 条 |
| 498–558 | 4,064 | 3,344 条经过错误叶认证 `ArmErrorQueries::check`，其中 1,796 条正在原生求解、1,410 条正在回放并化简。普通分支原生求解另占 622 条 |

末窗的 2,418 条原生检查栈都经过 `Z3_solver_check_assumptions`。采样统计包含区间结束时仍在运行的调用，表内同一条栈可以命中多个入口。 [CPU 采样汇总](../../../../../.worktree/isla-load2h-20261124/artifacts/store600/perf-summary.json)

## 与合入前 STORE 基线对比

| 指标 | 合入前 `42ded6f1` | 合入后 `0d6431cc` |
| --- | ---: | ---: |
| 600 秒内完成的翻译长根 | 4／4，约 453–549 秒 | 1／4，约 521 秒 |
| 结束的区域尝试 | 30,606 | 30,601 |
| 区域计时记录中的拒绝结果 | `union_payload` 72、`state_effect` 1 | 0 |
| 已认证终态／完整 DAG | 0／未发布 | 0／未发布 |
| 进程峰值 RSS | 5.66 GiB | 4.94 GiB |

两轮用相同 IR、T64 和 600 秒程序限时。基线在 `public-Super-Server` 使用 64 GiB RSS 上限和 `--solver-on-unknown dead`，复测在 4090 上启用了 B-retry 的十项部分提交开关并采用 `panic` 策略。基线 450–570 秒的 GDB 取样中，21 条活跃栈有 17 条处于原生检查。本轮 CPU 末窗也看到原生检查占多数，但最大调用链是错误叶认证。上述数据描述各自运行的进度和热点，采样比例及速度受节点、配置和采样方法影响。 [合入前 STORE 基线](result-within-clint.md#store-基线) · [基线计时原始数据](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/evidence.json)

求解证据已取回 `.worktree/isla-load2h-20261124/artifacts/store600/`。本次未修改源码或 `STATUS.md`，未做 Git 提交，调度引用的文件均已保留。
