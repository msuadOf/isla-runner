# STORE 区域外 SAT 见证池对照

基点为 `isarch@e80727c4`，私有分支为 `perf/store-witness-20261128`。A 为只读诊断 `c8342fde`，B 为诊断加候选 `a859b641`。B 只在现有 `Bank::prove` 核验当前全部断言与假设并交付求解模型时返回 Sat。未命中时按原有完整检查策略调用 Z3。区域外优化随候选生效，区域内沿用已有配置。

## STORE 对照

调度任务已提交至 `public-Super-Server`。两场由同一调度预约启动，每场 `-T 64`，逐路径与整场限时各 1200 秒，调度器外限 1290 秒。场景和 IR 链接自 `merge2h-store`，分别核对 SHA-256。两场使用官方 Z3 5.4.0.0（`d6c9b4fbb`）与 `smt-thread-interrupt` 构建，并沿用冻结命令的路径超时处置。[冻结输入和构建散列][hashes] · [调度请求][batch] · [调度日志][scheduler]

探针覆盖 `check_sat`、`check_sat_with_strategy` 和 `check_sat_deadline` 的原生调用。操作标签沿用原生调用包装层的 `CheckSat` 和 `CheckSatAssuming`。逐查询记录使用与 `probe_query_event` 相同的诊断配置。新查询在整场停止后不再开始采集，已经开始的检查会结算，中断归入 `unknown`。B 的命中次数按普通路径与原有入口分支分别计数，每次普通命中在该次实际执行中省掉一条原生检查。A 的 `pool_claim=true` 累计原生秒数是基线实际到达查询的可节省上界。B 原生未命中保留独立只读诊断求值，用于同口径对照。[汇总脚本][script]

### 正式发布并读回的配对窗口

A、B 于 04:39:47 在同一本机预约内启动，进程环境均核对为 `TMPDIR=/data1/baiyifan/tmp-codex`。两场均超过 50 次原生检查，重点位置已有结果且各有 2 条已认证正常终态。第 340.774 秒向两个求解进程发送 SIGTERM，调度器继续等待发布和读回。B 新增 43 次普通见证命中，区域外原生累计查询秒低 5.2%，整场 CPU 秒低 3.2%。A 可由见证池覆盖的查询秒占 22.6%。调度器确认探索及两项读回全部结束，批次退出 0。[收尾记录][complete-stop] · [完整同窗汇总][complete-summary] · [调度结果][complete-scheduler]

| 指标 | A 诊断 | B 诊断加候选 |
| --- | ---: | ---: |
| 区域外原生检查 | 115 | 89 |
| 区域外原生累计查询秒 | 1,499.664 | 1,422.159 |
| 最长单次原生检查秒 | 215.811 | 183.946 |
| 原生检查中池可证明次数／累计查询秒 | 39／338.346 | 0／0.000 |
| 新增普通见证命中／实际少发原生检查 | 0／0 | 43／43 |
| 区域外见证命中总数／其中原有入口分支 | 未单独采集 | 103／60 |
| 成功根／拒绝根／部分提交前缀 | 44／3／0 | 49／4／0 |
| 已认证正常终态／未完成路径 | 2／5 | 2／6 |
| 整场用户态加内核态 CPU 秒 | 1,792.237 | 1,735.273 |
| 峰值 RSS（GiB） | 5.205 | 5.877 |
| 墙钟秒（含收尾） | 343.659 | 344.510 |
| 求解进程退出码 | 124 | 124 |
| 正式发布的叶数／段数 | 2／11 | 2／11 |
| `--path-cache-read` 的 `dto_equal`／退出码 | true／0 | true／0 |

两份正式清单均为 `partial`、`checked`，停止原因均为 SIGTERM。共同叶签名为 `73fd77cf520ccb5e`。A 独有 `0cf5fc3e4e9e3bd1`，B 独有 `5d72dafec2596a21`。每场的读回均与本场已发布的数据一致。[A 清单][complete-a-manifest] · [B 清单][complete-b-manifest] · [A 读回][complete-a-read] · [B 读回][complete-b-read]

| 原生结果 | A 次数／累计秒／最长秒 | A 池可证明次数／累计秒 | B 次数／累计秒／最长秒 |
| --- | ---: | ---: | ---: |
| Sat | 68／1,181.715／215.811 | 39／338.346 | 34／913.982／183.946 |
| Unsat | 43／31.262／3.794 | 0／0.000 | 49／84.881／23.660 |
| Unknown | 4／286.687／125.035 | 0／0.000 | 6／423.296／83.129 |

A 按累计查询秒排序的前六组如下。两场原生记录中，见证池声称可满足而 Z3 返回 Unsat 的情况均为 0。[A 完整分组][complete-a-groups] · [B 完整分组][complete-b-groups] · [A 逐条检查][complete-a-rows] · [B 逐条检查][complete-b-rows] · [B 逐条命中][complete-b-hits]

| 源位置 | 用途 | 原生结果 | 次数 | 累计秒 | 最长秒 | 池可证明次数 | 池可证明累计秒 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `sys/vmem_utils.sail:243:9-243:14` | `arm_close_or_general` | Sat | 3 | 331.237 | 215.811 | 3 | 331.237 |
| `sys/vmem_utils.sail:239:10-239:11` | `arm_close_or_general` | Sat | 2 | 328.580 | 215.535 | 0 | 0.000 |
| `sys/vmem_utils.sail:126:4-126:19` | `branch_feasibility` | Sat | 2 | 231.819 | 140.207 | 0 | 0.000 |
| `sys/vmem_utils.sail:239:6-239:15` | `branch_feasibility` | Sat | 1 | 188.708 | 188.708 | 0 | 0.000 |
| `sys/vmem_utils.sail:239:6-239:15` | `branch_feasibility` | Unknown | 1 | 125.035 | 125.035 | 0 | 0.000 |
| `core/range_util.sail:22:2-22:20` | `boolean_proof` | Sat | 1 | 80.122 | 80.122 | 0 | 0.000 |

### 达到 1200 秒的配对测量

A 的见证池可证明 53 次原生检查，覆盖该场 790.958 查询秒，占区域外原生累计查询秒的 16.9%。B 新增 48 次普通见证命中，少发出 48 次原生检查。B 区域外原生检查累计秒低 15.1%，整场 CPU 秒低 12.4%。A 的 Sat 累计查询秒占 89.1%，最耗时的三组 Sat 查询均未被池覆盖。两场均超过 50 条样本，未触发 2400 秒窗口。[配对汇总][retry-summary]

| 指标 | A 诊断 | B 诊断加候选 |
| --- | ---: | ---: |
| 区域外原生检查 | 168 | 114 |
| 区域外原生累计查询秒 | 4,675.896 | 3,967.538 |
| 最长单次原生检查秒 | 282.739 | 348.452 |
| 原生检查中池可证明次数 | 53 | 0 |
| 原生检查中池可证明的累计查询秒 | 790.958 | 0 |
| 新增普通见证命中／实际少发原生检查 | 0／0 | 48／48 |
| 区域外见证命中总数／其中原有入口分支 | 未单独采集 | 133／85 |
| 成功根／拒绝根／部分提交前缀 | 69／5／3 | 69／5／3 |
| 已认证正常终态／未完成路径 | 9／6 | 9／5 |
| 整场用户态加内核态 CPU 秒 | 4,941.971 | 4,330.636 |
| 峰值 RSS（GiB） | 7.175 | 6.116 |
| 墙钟秒（含收尾） | 1,214.981 | 1,213.879 |
| 进程退出码（shell 口径） | 134（SIGABRT） | 134（SIGABRT） |
| 正式发布的缓存叶／读回 | 缺清单 | 缺清单 |

累计查询秒为原生调用的逐次墙钟时间之和。并发检查的时间可重叠。求解探索在整场限时停止，随后缓存发布受磁盘配额影响。CPU 和峰值 RSS 由两条独立进程记录获得，包含已运行的收尾阶段。[A 进程用量][retry-a-exit] · [B 进程用量][retry-b-exit] · [配额错误][retry-scheduler]

| 原生结果 | A 次数／累计秒／最长秒 | A 池可证明次数／累计秒 | B 次数／累计秒／最长秒 |
| --- | ---: | ---: | ---: |
| Sat | 102／4,167.882／282.739 | 51／690.502 | 55／3,569.452／348.452 |
| Unsat | 60／160.302／96.342 | 0／0 | 56／204.135／95.859 |
| Unknown | 6／347.712／97.224 | 2／100.456 | 3／193.951／97.438 |

A 按累计查询秒排序的前八组如下。两场完整分组表保留精确源位置、用途、原生结果和操作分布，两场逐条 JSON 保留池大小及求值毫秒数。[A 完整分组][retry-a-groups] · [B 完整分组][retry-b-groups] · [A 逐条检查][retry-a-rows] · [B 逐条检查][retry-b-rows] · [B 逐条命中][retry-b-hits]

| 源位置 | 用途 | 原生结果 | 次数 | 累计秒 | 最长秒 | 池可证明次数 | 池可证明累计秒 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `core/range_util.sail:22:2-22:20` | `boolean_proof` | Sat | 4 | 830.609 | 242.169 | 0 | 0 |
| `sys/vmem_utils.sail:239:10-239:11` | `arm_close_or_general` | Sat | 4 | 564.713 | 206.248 | 0 | 0 |
| `sys/mem.sail:289:6-294:7` | `branch_feasibility` | Sat | 6 | 492.750 | 217.822 | 0 | 0 |
| `sys/platform.sail:144:5-144:22` | `boolean_proof` | Sat | 3 | 367.459 | 161.748 | 2 | 257.323 |
| `sys/mem.sail:287:4-287:11` | `branch_feasibility` | Sat | 2 | 342.007 | 282.739 | 0 | 0 |
| `sys/vmem_utils.sail:243:9-243:14` | `arm_close_or_general` | Sat | 4 | 321.208 | 215.667 | 4 | 321.208 |
| `sys/vmem_utils.sail:239:6-239:15` | `branch_feasibility` | Sat | 2 | 311.088 | 193.580 | 0 | 0 |
| `sys/vmem_utils.sail:126:4-126:19` | `branch_feasibility` | Sat | 2 | 228.834 | 143.517 | 0 | 0 |

### 首场提前取消

两场于 02:40:00 同时启动。运行到约 850 秒时，重点位置均已返回样本，两场各到达 5 条已认证正常终态，且 A、B 原生样本已超过 50 条，因此发出调度取消。取消时 A 已记录 136 次区域外原生检查、累计 4,045.716 秒，其中 46 次可由见证证明，累计 685.906 秒。B 记录 100 次原生检查、累计 4,015.925 秒，见证池命中 114 次，其中新增普通命中 46 次。[提前取消逐组汇总][early-summary]

`isarch` 收到 SIGTERM 后进入发布，两场都写出了二进制分片和 `manifest.pending`。监督器的 10 秒清理宽限先于发布结束，强制终止了进程组。调度退出码为 143，首场没有正式缓存清单或逐场 CPU、峰值 RSS 退出记录，两个读回任务均因缺少正式清单退出 134。保留该场原始数据，重新提交同一 1200 秒对照，由程序自身限时触发收尾，继续使用 1290 秒外限。[首场调度证据][scheduler] · [A 首次读回][early-read-a] · [B 首次读回][early-read-b]

### 1200 秒重跑

上表取自首次 1200 秒重跑，调度器在探索结束后的缓存发布阶段遇到配额错误，退出 125。

当时通过 `cargo clean` 清理本工作树生成的 12.5 GiB 构建缓存，保留实验二进制与测试日志。此后收到 `/tmp` 的 16 GiB 内存盘耗尽的说明，后续命令统一导出新 `TMPDIR`。再次提交后，连接在约 1136 秒中断，调度器生成取消标记。恢复时调度状态仍显示运行中，进程已退出，两场没有正式缓存清单或进程退出记录。可解析的日志记录了 A 172 次、B 121 次原生检查，以及 B 57 次新增普通见证命中。[中断场汇总][interrupted-summary] · [中断场调度日志][final-scheduler]

### 补齐发布与读回

恢复连接后提交的补跑在约 353 秒遇到磁盘配额错误，两场都在写诊断日志时触发 panic，调度器也未写成正式退出结果。A、B 分别留下 113、79 条区域外原生记录，B 有 36 次新增普通见证命中。补跑的 512 MiB 临时预留已释放。[补跑汇总][resume-summary] · [补跑调度错误][resume-error]

为取回首次提前取消的两套缓存，在独立副本同步分片和 `manifest.pending`，再按发布顺序重命名为 `manifest.json` 并同步目录。原目录保留。两套副本各 5 个叶，4 个签名相同。A 独有 `75a94dfb8ddc692c`，B 独有 `bb9c252b00c764a8`。其中止原因均为 SIGTERM，未完成路径分别为 4、5。首次读回提交在派发前遇到配额错误。收到 `/tmp` 内存盘已满的说明后，将 `TMPDIR` 指向 `/data1/baiyifan/tmp-codex` 并重提交这两项未执行的读回。A、B 均退出 0，各读回 5 条路径、24 个段，均为 `dto_equal=true`。[恢复副本汇总][recovered] · [成功读回调度][recovered-scheduler] · [A 读回][recovered-a] · [B 读回][recovered-b]

同一新临时目录下补跑的配对探索已正式发布并完成读回，结果见本节首张表。

## 功能回归

| 检查 | 结果 |
| --- | --- |
| 定向红绿测试 | A 的功能基线中，第二个可满足分支的原生调用累计数为 2，期望为 1，因此红测失败。不可满足回归通过。B 的两项均通过，覆盖普通分支、取走缓存求解模型后的 `check_sat`、独立时限查询和保留原生 Unsat。 |
| `cargo fmt --check`、`git diff --check` | 通过。 |
| `isla-lib` | 库单测 1,475 通过、27 忽略，按简报过滤已知 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。集成测试及文档测试通过。 |
| `isla` | 包测试通过，含入口库 306 项、`isarch` 二进制 26 项。中断构建另通过 3 项 SMT 接口测试。测试根目录的 `rv64d.ir` 链接到冻结输入。 |
| Sail I1–I8 | B64、B129 分别测试关闭合并、递归合并、平铺合并。A、B 各 44 格通过。I8 两种位宽的递归和平铺各预期 2 叶、实得 4 叶，两场复现相同基线失败。48 份路径 JSON 仅按路径重排后逐字段相同。 |
| `make solve-MRET` | A、B 均退出 0、状态 `finished`、未完成路径 0。`Retire_Success` 与 `Illegal_Instruction` 各一条，两条签名一致。 |

全库首轮的原生调用统计夹具使用可由池中见证证明的 Sat，候选命中后少了一次原生调用。最终夹具改用两条互斥的不等式，仍验证两次原生调用、一次模型求值和源位置。I8 直接使用上轮冻结的源码和形状夹具。[红测][red] · [绿测][green] · [整库][rust] · [中断构建测试][interrupt] · [Sail A][sail-a] · [Sail B][sail-b] · [Sail 对照][sail-cmp] · [MRET A][mret-a] · [MRET B][mret-b]

另用 MRET 验证打开逐查询诊断后的采集链路。A 记录 17 次原生检查，其中 2 次 `pool_claim=true`。B 记录 15 次原生检查，新增区域外普通命中 2 次，原有入口分支命中 5 次。A 同时记录到 `CheckSat` 和 `CheckSatAssuming`。[MRET 探针汇总][probe]

[red]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/tdd-red.log
[green]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/tdd-green.log
[rust]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/rust-final.log
[interrupt]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/rust-interrupt.log
[sail-a]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/sail-A.md
[sail-b]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/sail-B.md
[sail-cmp]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/sail-comparison.json
[mret-a]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/mret-A/output/rv64_zMRET.json
[mret-b]: ../../../../../.worktree/isla-store-witness-20261128/output/rv64_zMRET.json
[probe]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/regression/probe-MRET/summary.json
[hashes]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/input.sha256
[batch]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200/batch.json
[scheduler]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200/scheduler.log
[script]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/summarize.py
[early-summary]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200/summary.json
[early-read-a]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200/A/readback/readback.log
[early-read-b]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200/B/readback/readback.log
[retry-scheduler]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/scheduler.log
[retry-summary]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/summary.json
[final-scheduler]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-final/scheduler.log
[interrupted-summary]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-final/summary.json
[retry-a-exit]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/A/exit.json
[retry-b-exit]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/B/exit.json
[retry-a-groups]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/A/depth0-groups.tsv
[retry-b-groups]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/B/depth0-groups.tsv
[retry-a-rows]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/A/depth0-checks.jsonl
[retry-b-rows]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/B/depth0-checks.jsonl
[retry-b-hits]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-retry/B/depth0-hits.jsonl
[resume-summary]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-complete/summary.json
[resume-error]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-complete/scheduler/infrastructure-events.jsonl
[recovered]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-recovered/summary.json
[recovered-scheduler]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-recovered/scheduler-tmpdir.log
[recovered-a]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-recovered/A/readback/readback.log
[recovered-b]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-recovered/B/readback/readback.log
[complete-stop]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/early-stop.json
[complete-summary]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/summary.json
[complete-scheduler]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/scheduler/queue-status.json
[complete-a-manifest]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/A/cache/STORE/manifest.json
[complete-b-manifest]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/B/cache/STORE/manifest.json
[complete-a-read]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/A/readback/readback.log
[complete-b-read]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/B/readback/readback.log
[complete-a-groups]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/A/depth0-groups.tsv
[complete-b-groups]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/B/depth0-groups.tsv
[complete-a-rows]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/A/depth0-checks.jsonl
[complete-b-rows]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/B/depth0-checks.jsonl
[complete-b-hits]: ../../../../../.worktree/isla-store-witness-20261128/artifacts/store-1200-tmpdir/B/depth0-hits.jsonl
