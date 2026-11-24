# LOAD 关闭 SMT 对照（2026-11-24）

**全关 SMT 把已返回的真实 Z3 check 从 3,640 次降为 0，但 600 秒内翻译根成功数从 5 降到 2，访存根晚约 184 秒入场，成功数从 2 降到 0。进程累计 CPU 用时增至 5.77 倍。** 全关场的用户态 CPU 样本中，66.8% 的叶帧在 libz3，53.3% 的栈经过 `Z3_simplify`。关闭求解后依然要化简表达式，同时还要处理更多未剪去的分支。600 秒结果未触发简报的 1,800 秒复跑条件。 [默认 SMT][default] · [全关 SMT][off] · [全关采样][off-perf]

**热点随阶段变化。** 本轮默认 SMT 的第 300–360 秒还在目标根之前，90.7% 的栈经过原生 check，该窗口返回的 447 次 check 全用于错误叶认证。历史上进入 `vmem_read_addr@149` 的五个长根后，根内原生分支查询为零，另一次对应阶段采样的 libz3 叶帧占 78%–84%，以化简和代入为主。本轮覆盖的是长根前的推进和两条短根，五条历史长根的根内加速倍数仍无同路径实测。 [默认场采样][default-perf] · [历史五根](result-vmem-read-roots-analysis.md) · [历史调用栈](result-load-read-length-profile.md)

## 600 秒推进

时间自 isarch 启动起算，根入口时间由日志位置和约 0.5 秒间隔的监控记录定位。结束和成功按最外层 `merge_root_end` 行计数。无 SMT 模式的 `success` 表示完成结构汇合，路径仍未认证。

| 场次 | 根结束／成功 | `translateDataAddr@6` 首次到达、入场／成功 | `vmem_read_addr@149` 首次到达、入场／成功 | 已返回的真实 Z3 check | 进程 CPU 秒 | 峰值 RSS | 到限驻留终态及错误叶 |
| --- | ---: | --- | --- | ---: | ---: | ---: | --- |
| 默认 SMT | 46／45 | 377.6 秒，7／5 | 391.1 秒，2／2 | 3,640 | 4,201.2 | 8.67 GiB | 1 条已检查正常终态 |
| `--no-smt` | 119／119 | 233.5 秒，7／2 | 574.9 秒，2／0 | 0 | 24,225.7 | 7.15 GiB | 276 条未认证执行错误候选，正常终态 0 |
| `--no-smt --no-smt-keep-bool-proofs` | 31／31 | 未到达 | 未到达 | 3,210 | 4,173.2 | 2.20 GiB | 0 条 |
| 默认 SMT ＋ perf | 47／46 | 369.1 秒，7／6 | 415.7 秒，2／2 | 3,739 | 4,205.5 | 8.51 GiB | 1 条已检查正常终态 |

- 两场默认 SMT 均完成 task 276、279 的访存短根，单根耗时约 107–125 秒。全关 SMT 的两个访存根是 task 291、286，分别在 574.9、580.9 秒入场，到限快照仍在准入。全关场最先到达的两个翻译根各耗时约 338、341 秒，到 570.9、577.9 秒完成。全关增加了分叉任务，逐根配对缺少依据。 [逐根记录][default] · [全关逐根记录][off] · [采样复跑逐根记录][profile]
- 两场默认 SMT 各有 1 个根部分提交。全关场到限前最后一次队列快照有 2,944 项待执行，驻留的 276 条均为未认证执行错误候选。四场均未发布缓存 manifest，末尾认证成本与候选的可达率没有实测数据。 [全关原始日志][off-log] · [保留布尔证明][bool] · [默认 SMT 复跑][profile]
- check 数按 `probe_query_event` 的已返回调用计数，并与 `merge_timing_summary.all_smt.queries.sum` 核对。前三场两者一致。第四场信号快照为 3,738，快照之后另有一条已返回调用。退出时仍在执行的 check 不计入表。两场无 SMT 均有 `no_smt_summary`，它记录结构判定和假定安全等事件。真正进入 Z3 的调用另由上述 check 计数统计。保留布尔证明场的 3,210 次均为 `boolean_proof`。 [全关汇总][off] · [保留布尔证明汇总][bool] · [第四场日志][profile-log]

## 同窗 CPU 采样

三组都用 `perf record -g -e cpu-clock:u -F 99 --call-graph dwarf,8192`，只统计进程启动后 300–360 秒内成功解码的样本。libz3 一列按叶帧所属库统计，各 API 一列按栈中是否出现该函数统计，括号内是限于 libz3 叶帧后的占比。第一场保留无采样基线，第四场提供默认 SMT 的同窗数据。

| 场次 | 实际窗口（秒） | 样本 | 叶帧在 libz3 | `Z3_simplify` | `Z3_substitute` | 原生 `Z3_solver_check*` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 全关 SMT | 300.53–360.00 | 62,206 | 66.83% | 53.30%（73.00%） | 0.50%（0.37%） | 0%（0%） |
| 保留布尔证明 | 300.44–360.00 | 41,055 | 99.13% | 0.032%（0.029%） | 0%（0%） | 94.81%（95.39%） |
| 默认 SMT ＋ perf | 300.44–360.00 | 40,997 | 96.39% | 5.87%（5.40%） | 0.0024%（0%） | 90.66%（92.07%） |

全关场有约 2.9% 的样本无法确定叶帧所属库，采样周期合计约 628 CPU 秒，同窗监控中的进程 CPU 用时约 3,696 秒，包含内核态。表中的比例以捕获的用户态样本为分母，无法把差额归给具体函数，也不外推为整个进程的 CPU 比例。三组 perf 事件统计均无 `LOST` 记录。同一墙钟窗口的工作也不同，全关场已有翻译根在推进，默认 SMT 场的第一个翻译根要到第 369 秒才入场。 [全关采样][off-perf] · [全关 perf 事件][off-events] · [保留布尔证明采样][bool-perf] · [默认采样][default-perf]

## 运行与收尾

- 四场在 `public-Super-Server` 前台串行执行，均为 `-T 64`、程序限时 600 秒、外限 620 秒。全部在第 600 秒收到 SIGTERM，补写诊断后于 600.40–601.40 秒退出，子进程状态均为 `-15`。日志无进程 panic 或栈溢出。已核对四个 isarch PID、前台批次及三个采样进程均已退出。 [运行脚本][runner] · [各场退出][exit-default] · [全关][exit-off] · [保留布尔证明][exit-bool] · [采样复跑][exit-profile]
- 独立工作树基于 `isarch@f3f3da2e905d2529d7a101bb64b5a0ef76cea9b0`，使用 `cargo build --locked --release --bin isarch` 和官方 libz3 5.4.0.0（`d6c9b4fbb`）。冻结 `rv64d.ir` 的既有来源记录为 Sail `446fb477`、Sail-RISC-V `2edce019`、SHA-256 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。派生配置与 P-G 关闭组逐字节一致，沿用 `arms_as_tasks=false`、无限区域步数和深度、无分支或路径数量上限，以及参考命令中高于试验窗口的逐路径 `--timeout 3600s`。每场使用独立的新缓存路径。 [构建][build] · [冻结 IR 来源](result-load-2h-bincode.md) · [默认场 argv][argv] · [实测配置][cfg]
- 普通权限的 perf 预检被 `perf_event_paranoid=4` 拒绝，沿用仓库已有的本机 `sudo -n perf` 采样方式，三场采样成功。二进制、采样、原始日志及汇总保存在 `/data1` 上的实验工作树。Git 操作限于简报指定的分支和工作树创建，本仓交付为这份报告。 [前台采样脚本][runner] · [预检][preflight] · [汇总脚本][analysis]

| 场次 | 开始时间及 1／5／15 分钟负载 | 结束时间及 1／5／15 分钟负载 |
| --- | --- | --- |
| 默认 SMT | 21:17:34，12.74／13.19／11.99 | 21:27:36，27.48／24.13／18.12 |
| 全关 SMT | 21:27:36，27.48／24.13／18.12 | 21:37:37，85.78／67.28／40.85 |
| 保留布尔证明 | 21:37:37，85.78／67.28／40.85 | 21:47:38，31.17／37.20／36.99 |
| 默认 SMT ＋ perf | 21:47:39，31.17／37.20／36.99 | 21:57:40，30.70／25.38／29.58 |

[default]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/baseline-600/summary.json
[off]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/nosmt-600/summary.json
[off-log]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/nosmt-600/raw.log
[bool]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/bool-600/summary.json
[profile]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/profile-600/summary.json
[profile-log]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/profile-600/raw.log
[off-perf]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/nosmt-600/perf-summary.json
[off-events]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/nosmt-600/perf-event-stats.txt
[bool-perf]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/bool-600/perf-summary.json
[default-perf]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/profile-600/perf-summary.json
[runner]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/run-probe.py
[analysis]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/summarize-probe.py
[exit-default]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/baseline-600/exit.json
[exit-off]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/nosmt-600/exit.json
[exit-bool]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/bool-600/exit.json
[exit-profile]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/profile-600/exit.json
[build]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/build.log
[argv]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/baseline-600/argv.json
[cfg]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/baseline-600/scenario.toml
[preflight]: ../../../../../.worktree/isla-nosmt-probe-20261124/artifacts/perf-attach-preflight.log
