# LOAD 600 秒 P-F／P-G 对照

**P-F 压缩了 PMP 循环的记录，600 秒内完成的翻译根从同节点基线的 2 个降到 1 个。P-G 单开和双开都完成 0 个。** 七场均跑满 600 秒，未见 panic 或栈溢出，均未发布完整 DAG。 [scheduler 结果][scheduler]

- **P-F 在 4090。** 两次基线均完成 task 276、279，仅 P-F 完成 task 276，耗时 590.5 秒，与基线的 581.3、590.3 秒接近。task 279 在 P-F 的末次快照仍在汇合，根已运行 585.9 秒，两次基线为 578.1、581.8 秒。三场合并尝试均为 53,535 次。日志中的 `pmpCheck@80` 返回／继续记录峰值从两次基线的约 202,230／164,180 降到 648／648，进程峰值 RSS 从 8.58–8.59 降到 8.26 GiB。 [P-F][pf] · [4090 基线][base-4090] · [4090 补跑][repeat-4090]
- **P-G 在 Super-Server。** 两次基线均完成 7 个翻译根、2 个 `vmem_read_addr@149` 根。仅 P-G 的 7 个翻译根在限时前均在途，访存根尚未启动。双开在 4090 上也从同节点仅 P-F 的 1 个翻译根降到 0 个。仅 P-G 和双开分别记录 13,947 和 9,727 次 B 臂启动，两场的末窗合并次数及峰值 RSS 都较同节点基线低。两场停在更早的进度，RSS 反映各自 600 秒窗口。 [仅 P-G][pg] · [双开][both] · [主基线][base] · [Super 补跑][repeat-super]
- **节点基线差异复现。** 首轮 Super-Server／4090 分别完成 7／2 个翻译根，触发两台各补跑一次。补跑仍为 7／2。开关效果采用同节点对照。 [Super 补跑][repeat-super] · [4090 补跑][repeat-4090]

## 四臂与节点基线

| 运行 | 节点 | 根成功／部分提交／在途 | 翻译根成功／启动 | 访存根成功／启动 | 合并尝试／成功／失败 | 合并拒绝原因 | 峰值 RSS（GiB） | panic／栈溢出／完整 DAG |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 基线 | public-Super-Server | 45／1／3 | 7／7 | 2／2 | 62,847／62,837／3 | `SpeculativeRejectReason::UnknownDeferredMode` 4 | 8.53 | 无／无／无 |
| 仅 P-F | public-4090server | 32／0／6 | 1／7 | 未启动 | 53,535／53,528／0 | 0 | 8.26 | 无／无／无 |
| 仅 P-G | public-Super-Server | 31／0／7 | 0／7 | 未启动 | 13,879／13,801／0 | 0 | 4.25 | 无／无／无 |
| P-F + P-G | public-4090server | 31／0／7 | 0／7 | 未启动 | 9,838／9,786／0 | 0 | 3.18 | 无／无／无 |
| 跨节点基线 | public-4090server | 33／0／5 | 2／7 | 未启动 | 53,535／53,530／0 | 0 | 8.58 | 无／无／无 |
| 基线补跑（Super） | public-Super-Server | 44／0／4 | 7／7 | 2／2 | 61,293／61,283／0 | 0 | 8.54 | 无／无／无 |
| 基线补跑（4090） | public-4090server | 33／0／5 | 2／7 | 未启动 | 53,535／53,529／0 | 0 | 8.59 | 无／无／无 |

## `translateAddrWithPBMT@13` 逐根耗时（秒）

| task | Super 基线 | 4090 P-F | Super P-G | 4090 P-F + P-G | 4090 基线 | Super 补跑 | 4090 补跑 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 274 | 337.2 | ≥551.5 | ≥571.8 | ≥546.2 | ≥556.2 | 412.2 | ≥554.4 |
| 275 | 358.7 | ≥572.2 | ≥581.6 | ≥568.5 | ≥573.5 | 318.4 | ≥572.3 |
| 276 | 301.9 | 590.5 | ≥588.0 | ≥583.0 | 581.3 | 306.3 | 590.3 |
| 277 | 348.4 | ≥551.9 | ≥572.6 | ≥549.6 | ≥552.6 | 330.2 | ≥554.0 |
| 278 | 329.6 | ≥572.8 | ≥582.1 | ≥567.2 | ≥574.1 | 356.2 | ≥574.5 |
| 279 | 301.0 | ≥585.9 | ≥588.0 | ≥583.0 | 578.1 | 300.8 | 581.8 |
| 280 | 339.8 | ≥557.7 | ≥572.6 | ≥546.5 | ≥554.1 | 337.1 | ≥559.0 |

## `vmem_read_addr@149` 逐根耗时（秒）

| task | Super 基线 | 4090 P-F | Super P-G | 4090 P-F + P-G | 4090 基线 | Super 补跑 | 4090 补跑 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 276 | 125.7 | — | — | — | — | 144.5 | — |
| 279 | 128.2 | — | — | — | — | 134.3 | — |

逐根实测和退出证据见各臂的汇总。 [主基线][base] · [仅 P-F][pf] · [仅 P-G][pg] · [双开][both] · [跨节点基线][base-4090] · [Super 补跑][repeat-super] · [4090 补跑][repeat-4090]

## 设置和取证

- 冻结 release `isarch` 的 Isla 版本为 `33d18fcc1fbfa11951dc697dab73f1f9fc1b82d3`，含定义链代入的栈修复和 P-F、P-G。直接复制上一轮的 RV64D IR、B-retry 配置、实参、采集器和调度清单。IR 沿用 Sail `446fb477`、Sail-RISC-V `2edce019` 的 VLEN128／ELEN64 输入，来源记录中的 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [两小时 LOAD 的来源](result-load-2h-bincode.md#第三次栈修复后2026-11-24) · [IR 来源记录][ir]
- 各场均为 `--clause=LOAD`、`-T 64`、`cache/LOAD`、bincode、`--symbolic-scalar-resolver=true`、`--solver-on-unknown panic`、`--on-path-timeout dead`，逐路径限时仍为 3600 秒。采集器在 600 秒向 isarch 发 TERM，scheduler 外限 660 秒。每 10 秒检查一次运行目录，磁盘上限 40 GB，30 分钟无进展即停。 [基线实参][base-argv] · [采集器][wrapper]
- P-F 同时开启 `--region-loop-fold-shapes=true` 和 `--region-prefix-compact=true`。按 P-G 报告的 MRET 配置，在候选臂 `[execution_limits.path_merge]` 下加 `arms_as_tasks = true`。该版本通过 TOML 接收 P-G；两个功能均可在冻结版中启用。 [P-F 实参][pf-argv] · [P-G 配置][pg-config] · [双开实参][both-argv] · [双开配置][both-config]
- scheduler 用独立会话和 `max_jobs = 1`，每项固定节点。主基线、P-G 在 Super-Server（128 逻辑核，预约 64 核，RSS 限额 96 GiB）。同配置的跨节点基线、P-F 及双开在 4090（48 逻辑核，预约 48 核，RSS 限额 32 GiB 且禁用 swap）。两台都保留 isarch 的 T64。4090 沿用 STORE 复测的 ELF loader 和 Z3 运行库布置，远端 scratch 由 scheduler 管理，证据取回本机 `/data1`。 [配置][nodes] · [会话][session] · [初始批次][initial] · [补跑批次][repeat] · [调度证据][scheduler] · [STORE 复测的运行库布置](result-store-600-retest.md#运行与退出)

独立前台批次用 `run_remote.py` 配合 `--continue-on-timeout --continue-on-error`。两台首轮基线退出后，用 `scheduler/scripts/append_queue.py` 将各一次补跑追加到同一独立队列。 [实际入口参数][invocation]

### 计数口径

- 根数来自限时前的最外层 `merge_root_end`，并列出成功、部分提交、在途。根耗时是从该根开始计时。带 `≥` 的值是末次在途快照已运行时间的下限。未启动的根记作 `—`。
- 表中的合并计数来自每场 590–600 秒写出的最后一条 `MERGE_STATS_SNAPSHOT`。按原字段报告 attempts、successes、failures 和 failure_reasons。拒绝原因在拒绝事件发生时入账，failures 在一次合并结束时入账，两者可出现不同数值。分母包括嵌套区域。 [汇总程序][summarizer]
- RSS 为采集器通过 `RUSAGE_CHILDREN.ru_maxrss` 记录的进程峰值，以 GiB 给出。根据完整日志定位 panic 或栈溢出，根据 `cache/LOAD/manifest.json` 的完整性标记确认 DAG 发布。 [证据取回与退出核对程序][collector]

## 退出和产物

七场均由采集器在程序限时后发送 SIGTERM，isarch 返回 `-15`，采集器用时 600.521–601.472 秒，scheduler 逐项确认退出 124。两个节点内的任务时间线均无重叠，七项各一次启动，预约已归零。进程组均已清空，4090 的 scope 已释放且 OOM 计数为 0。采样到的最大单目录用量为 232.42 MB，低于 40 GB 上限。 [调度退出][ended] · [批次核对][audit]

仅首轮 Super-Server 基线记录了 1 条已检查正常终态。七场均无 cache manifest，完整 LOAD DAG 验收仍未达到。全部日志、实参和远端归档已保存在 `.worktree/isla-load2h-20261124/artifacts/pfpg600/`。本轮未修改源码或 `STATUS.md`，未做 Git 提交。scheduler 队列引用的文件已保留。 [日志汇总][base] · [产物目录][artifacts]

[artifacts]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/
[base]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline/log-summary.json
[base-4090]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline-4090/log-summary.json
[pf]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-f/log-summary.json
[pg]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-g/log-summary.json
[both]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-f-p-g/log-summary.json
[repeat-super]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline-repeat-super/log-summary.json
[repeat-4090]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline-repeat-4090/log-summary.json
[base-argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline/argv.json
[pf-argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-f/argv.json
[pg-config]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-g/scenario-B-retry.toml
[both-argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-f-p-g/argv.json
[both-config]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/p-f-p-g/scenario-B-retry.toml
[wrapper]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/baseline/run-load.py
[nodes]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/nodes-pfpg600.conf
[session]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/sessions-pfpg600.toml
[initial]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/batch-initial.json
[repeat]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/batch-baseline-repeat.json
[scheduler]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/scheduler-initial/results.jsonl
[invocation]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/scheduler-initial/driver-invocation.json
[ended]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/scheduler-initial/ended.json
[audit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/batch-audit.json
[summarizer]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/summarize-arm.py
[collector]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/collect-arm.py
[ir]: ../../../../../.worktree/isla-load2h-20261124/artifacts/pfpg600/../load2h/ir-source.sha256
