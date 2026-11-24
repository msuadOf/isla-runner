# solve-state 整场停止与 partial 缓存

**协作停止、未完成计数和缓存读回已通过；最终本机 LOAD 未通过“到限后 20 秒内发布”。** 原场景 T64、程序限时 300 秒，最终版在第 352.30 秒发布 partial，超出验收线 32.30 秒，第 366.13 秒以 124 退出。manifest 记录 73 项未完成、0 条正常终态、0 个执行错误；两份 bin 分片可读回并重算事实。另一场含正常终态的真实 LOAD 已通过样本核对。 [最终计时][publish-time] · [manifest][publish-manifest] · [读回][publish-read] · [非空样本核对][final-check]

修改未提交，根 `STATUS.md` 保持原状。候选工作树为 `.worktree/isla-graceful-stop-20261125`，基线 Isla `f0a1a6e8`。下面记录的是该工作树的未提交修改。 [简报](brief-graceful-stop.md)

## 停止时保留哪些路径

- 每个已交付的正常终态及已发布的区域错误叶沿用原收集器。在途路径退出时丢弃整条未完成路径。推演中的臂沿原有事务回滚，向组织者返回停止原因；普通执行、强制合并、错误叶认证均可识别整场停止。排队的普通任务、尚待认证的叶与 ExecuteAs 续执行各按实际未完成项计数。 [任务处理][exec] · [错误叶认证][errors]
- 分片和 manifest 仍用现有发布器写出并同步，最后重命名 manifest。收尾时跳过可选的静态事实分析，读回时可重新证明。停止期间阶段日志继续逐行追加，磁盘同步优先用于缓存本体。读回器检查 manifest 与摘要的完整性，同时按原有规则拒绝已作废或不符合认证要求的缓存。 [发布器][publish] · [执行与读回][solve]
- 第一次真实 LOAD 只在解释器安全点检查停止。一条 Z3 分支可行性查询耗时 169.8 秒，到限后仍有线程没有返回；340 秒外限终止进程，未发布。为此，最终版本在已有 Z3 检查入口登记当前探索用的 Context。信号处理器只记首次原因，独立线程中断仍在执行的检查。锁保护登记和移除，移除后才允许释放 Context。整场停止单独计数，避免触发 `--solver-on-unknown panic`。 [首次 LOAD][first] · [Z3 检查入口][z3]

第一次接入 Z3 中断后，原配置 LOAD 返回 124，7 个执行根连同尚待认证的候选等共登记 139 个未完成项。零终态也成功写出并读回，DTO 重建相同。进程起算第 327.51 秒才看到 manifest，比验收线晚 7.51 秒。单独的分片和目录同步等待相互串行。最终版本在收尾时先刷新各分片，再并发同步各文件、待发布 manifest 和目录，所有同步成功后才重命名；重命名后再次同步目录。 [第一次成功收尾][before-sync] · [空缓存读回][empty-read]

补测曾在长跑期间重新构建同名二进制。运行进程保有旧 inode，来源记录在 Linux 上打开带 `(deleted)` 的路径失败，退出时未发布缓存。最终版本直接从 `/proc/self/exe` 读取实际运行的字节。新增子进程回归在已保留正常终态后删除测试二进制，再发 SIGTERM，能发布并用稳定的同版本二进制读回。 [复现日志][replaced-red] · [回归][replaced]

## 非空 LOAD 与收尾边界

同一冻结 IR、场景和 T64 下，将整场限时放宽至 1200 秒，外限 1240 秒。第 381.12 秒记录首条已认证正常终态后即发 SIGTERM。第 438.55 秒发布 manifest，间隔 57.42 秒，第 442.61 秒退出 124。保留 1 条路径、8 个段和 1024 条合并记录，8 项未完成，执行错误叶为 0。缓存重建得到相同的 DAG。单独导出耗时 276.08 秒，随后 `--check-samples` 用时 253.03 秒。1 个样本被 1 条路径接纳，后态一致，报告标明探索未完成。[样本报告][nonempty-judge] · [计时][nonempty] · [非空缓存][fullmanifest] · [导出日志][witness]

在首条路径完成前到限时，常驻 judge 曾接到空的路径集合并触发断言，复现退出 134。候选已在探索收尾处检查停止原因，跳过尚未开始的 judge 或 fuzz，仍然发布请求的缓存。已有 campaign 在批次边界读取同一停止状态。1 毫秒回归现退出 124。[红测][resident-red] · [复测][resident-green]

这项收尾修正后的原配置 300 秒复跑在 340 秒外限被回收，未生成 manifest。另一次使用仓库默认配置的 LOAD 在外限时只写到 `manifest.pending`，未计为成功发布。前述 6.23 秒是一次满足门槛的实测；含正常终态的 SIGTERM 补测和这次复跑显示收尾用时会波动。 [原配置复跑][repeat] · [默认配置补测][stock]

第三场 T64／300 秒复测保留相同 IR、探索配置和逐路径 7200 秒预算，关闭 `--verbose`、`-D s`、内存统计和逐查询诊断，以减少日志写出。记录的探索墙钟为 322.62 秒，7 项未完成。340.24 秒时被外限终止，未发布缓存。共享盘负载高时，读回同一缓存的一项数据校验只用 0.05 秒，相邻阶段日志的墙钟间隔却可达 32 秒，并观察到进程等待 Btrfs 日志同步。时间分布同时涉及探索返回和文件写出，当前证据无法把两次超外限归于同一个函数。 [减少诊断的参数][quiet-args] · [此次计时][quiet] · [读回阶段][final-read-log]

同盘独立探针向新文件写入 710,000 字节。从启动计，6.66 秒完成 flush，41.63 秒完成文件同步，单次 `fsync` 用时 34.97 秒。60 秒外限前目录同步仍未返回。仅这一次文件同步就超过 20 秒预算。当前发布器保留分片、manifest 与目录的持久化顺序；该负载下无法保证固定发布时间。若要区分执行器与存储各自的上限，可在有独立 I/O 带宽的目标盘复测；若要缩短截止后必须写出的数据量，可单独设计探索期间持续写入已认证的分片。 [探针原始计时][sync-probe]

最终版恢复冻结场景的原始诊断选项。为单独观察发布器，将进程标准输出与标准错误暂存在内存，退出后写入结果目录。isarch 自己的缓存、阶段日志和结果 JSON 全程直接写到目标盘。程序限时仍为 300 秒，按已测存储延迟把外限放到 380 秒；验收线维持第 320 秒。探索用时 313.82 秒，最终发布写出阶段用时 38.16 秒，两份 bin 分片共 86 字节。与前一轮第 306.23 秒成功发布、两次到第 340 秒仍未发布对照，最终结果表明正确收尾已实现，发布延迟仍依赖安全点和目标盘。 [参数][publish-args] · [监测命令][monitor] · [阶段记录][publish-stages] · [原合格场计时][accept]

另在两条路径都已完成后，监测到 `manifest.pending` 即发 SIGTERM。修补前退出 124，manifest 仍为 complete，缺少原因。修补后发布器在重命名前再次读取停止原因，必要时只重写并同步待发布 manifest。复测得到 partial、SIGTERM、2 条正常路径、0 项未完成。两条路径均能从分片重建，抽样被一条路径接纳且后态一致。 [修补前][late-red] · [修补后][late-green] · [抽样][late-check]

### 非空缓存的静态事实重算

这条 LOAD 路径有 1024 条合并记录。原分析器将多个后继共用的条件证明复制为表达式树。一次重算达到 19,758,992 KiB 峰值时主动终止。10 层小夹具复现了 7164 个证明节点。修正后用临时求解事务给复合条件命名，让后继共享同一定义；两项唯一性检查结束后回滚临时定义。小夹具用求解器核对共享前后的判定条件等价。 [红测][dag-red] · [读回器实现][facts] · [原重算峰值][old-peak]

读回侧修正后的命令同时指定 `--path-cache-encoding bin --path-cache-recompute-facts --check-samples`。1 条正常路径、8 个段通过重建，静态事实重算用时 75.62 秒。整条读回与抽样命令退出 0，用时 552.01 秒，观测到的进程峰值约 1.00 GiB。样本的接纳路径数和后态一致路径数均为 1，未接纳和不一致列表均为空，报告保留 `completed=false`。 [命令][final-check-args] · [计时][final-read-time] · [抽样][final-check]

## CLI 规范摘录

`solve-state --program-timeout 300s` 从命令启动计整场墙钟时间。CLI 显式值覆盖主配置的下表，零和缺省均表示不限时。收到 SIGINT／SIGTERM 时也走同一收尾。发布的 partial manifest 记录 `stop_reason` 以及 `errors.unfinished-paths`、`errors.failure-reasons`、`category_counts.ProgramStop`，进程返回 124。

```toml
[run_control]
program_timeout = "300s"
```

选择独立的 `[run_control]`，因为同一截止时间涵盖所有线程、路径与批次，控制的是运行寿命。`--timeout` 仍按单条路径活动墙钟计时。 [CLI 规范][spec]

## 小夹具与回归

夹具继承冻结 RV64D 的寄存器与编码接口，只把 `execute` 换成按 x1 分支的几条 IR 指令，使用 `riscv64_difftest.toml`。旧版在记录首条正常终态后收到 SIGTERM，退出状态为信号 15；旧版忽略 TOML 限时，22 秒后由测试回收；CLI 拒绝新参数。 [夹具][fixture] · [SIGTERM 红测][redterm] · [CLI 红测][redcli]

| 最终夹具 | 退出码 | 正常终态 | 未完成 | 读回结果 |
| --- | ---: | ---: | ---: | --- |
| TOML 限时 6 秒 | 124 | 1 | 1 | 1 个样本被 1 条路径接纳，后态一致 |
| SIGTERM，关闭合并诊断 | 124 | 1 | 1 | 同上 |
| SIGINT，开启合并诊断 | 124 | 1 | 1 | 同上 |
| 单线程，1 条在途、1 条排队 | 124 | 1 | 2 | 同上 |
| 普通完成，默认与 CLI 0 覆盖 TOML 1ms | 0 | 2 | 0 | 完整性、所有计数与路径签名逐项相同 |

表中四次停止均为 partial、执行错误叶 0。每次从 bin 分片读回、重算静态事实、导出一个样本，再以原路径约束执行 `--check-samples`。 [到限样本报告][fixturecheck] · [排队计数][queue]

## 本机验收

回归表对应读回修正版。此后仅调整 manifest 的最后一次停止检查，使用上述发布中 SIGTERM、分片读回抽样和最终 300 秒 LOAD 单独复验。

首个满足时间门槛的 LOAD 使用冻结的 RV64D IR（SHA-256 前缀 `94c807fab1ef`）与 `scenario-B-retry.toml`（`3642f7aad24e`）。release 启用 `smt-thread-interrupt`，逐路径限时 7200 秒，整场限时 300 秒，监测外限 340 秒。监测器每 50 毫秒检查 manifest 和进程。第 306.23 秒可见 manifest，第 309.09 秒退出。读回报告记录 `dto_equal=true`，两份空分片均通过校验。 [执行参数][accept-args] · [读回参数][read-args] · [原始计时][accept]

| 检查 | 结果 |
| --- | --- |
| `cargo test --release --features smt-thread-interrupt -p isla-lib --lib -- --skip i128_to_i64` | 最终版主命令 1424 通过、25 项原有忽略、按子串过滤 3 项。两项同名正常用例单独通过，合计 1426 通过，仅余 1 项已知失败。[全库][final-lib] · [补跑][lib-extra] |
| `cargo test --release --features smt-thread-interrupt -p isla --lib` | 302 通过。[日志][suite-release] |
| `cargo test --release --features smt-thread-interrupt -p isla --bin isarch` | 26 通过。[日志][suite-release] |
| 区域臂组 | 原定向组 29 通过、1 项原有忽略；最终版按 `region_arm` 匹配的 34 项通过、1 项忽略。[定向组][arms] · [最终版][final-arms] |
| Sail I1–I6，B64，off／recursive／flat | 18 个组合通过。最终版 I4 递归在 30 秒外限超时，单独以 120 秒外限复测三种模式全部通过。[18 项][sail] · [最终首测][final-sail] · [I4 复测][i4] |
| `make solve-MRET`，T32 | 初版按 30／45 秒预算在 17.14 秒正常退出。最终版短预算触发逐路径超时，第二次触及 150 秒外限；逐路径 120 秒、外限 240 秒复验用时 119.10 秒，退出 0，生成 2 条用例。[初版][mret] · [短预算][mret-short] · [最终版][mret-release] |
| `cargo fmt --all -- --check`、`git diff --check` | 通过。 |

[exec]: ../../../../../.worktree/isla-graceful-stop-20261125/isla-lib/src/executor.rs
[errors]: ../../../../../.worktree/isla-graceful-stop-20261125/isla-lib/src/executor/region_merge/parallel_errors.rs
[publish]: ../../../../../.worktree/isla-graceful-stop-20261125/src/isarch/path_cache/publish.rs
[solve]: ../../../../../.worktree/isla-graceful-stop-20261125/src/isarch/exec.rs
[z3]: ../../../../../.worktree/isla-graceful-stop-20261125/isla-lib/src/smt/z3_timeout.rs
[spec]: ../../../../../.worktree/isla-graceful-stop-20261125/specs/isarch-cli.md#solve-state-整场限时与信号
[fixture]: ../../../../../.worktree/isla-graceful-stop-20261125/test/isarch/cli/solve-state/graceful_stop.py
[first]: ../../../../../../../graceful-stop-20261125/load/result.json
[redterm]: ../../../../../../../graceful-stop-20261125/red-term/partial.log
[redcli]: ../../../../../../../graceful-stop-20261125/red-zero-cli.log
[fixturecheck]: ../../../../../../../graceful-stop-20261125/accept-timeout/check.json
[queue]: ../../../../../../../graceful-stop-20261125/accept-queued/partial/manifest.json

[before-sync]: ../../../../../../../graceful-stop-20261125/load-final/result.json
[empty-read]: ../../../../../../../graceful-stop-20261125/load-final/read-empty.log
[replaced-red]: ../../../../../../../graceful-stop-20261125/load-split/load.log
[replaced]: ../../../../../../../graceful-stop-20261125/accept-replace/check.json

[accept]: ../../../../../../../graceful-stop-20261125/accept-load/result.json
[accept-manifest]: ../../../../../../../graceful-stop-20261125/accept-load/cache/LOAD/manifest.json
[accept-read]: ../../../../../../../graceful-stop-20261125/accept-load/read.log
[accept-args]: ../../../../../../../graceful-stop-20261125/accept-load/argv.json
[read-args]: ../../../../../../../graceful-stop-20261125/accept-load/read-argv.json
[lib]: ../../../../../../../graceful-stop-20261125/lib-accept.log
[isla]: ../../../../../../../graceful-stop-20261125/isla-accept.log
[arms]: ../../../../../../../graceful-stop-20261125/arms-accept.log
[sail]: ../../../../../../../graceful-stop-20261125/sail-accept.md
[mret]: ../../../../../../../graceful-stop-20261125/mret/output/process/MRET-424798.json
[cli-tests]: ../../../../../../../graceful-stop-20261125/isarch-cli-accept.log
[nonempty]: ../../../../../../../graceful-stop-20261125/sample-load/result.json
[fullmanifest]: ../../../../../../../graceful-stop-20261125/sample-load/cache/LOAD/manifest.json
[witness]: ../../../../../../../graceful-stop-20261125/sample-load/export-long-result.json
[repeat]: ../../../../../../../graceful-stop-20261125/verify-load/result.json
[stock]: ../../../../../../../graceful-stop-20261125/stock-load/result.json
[resident-red]: ../../../../../../../graceful-stop-20261125/red-resident.log
[resident-green]: ../../../../../../../graceful-stop-20261125/resident-verify/early-resident.log
[nonempty-judge]: ../../../../../../../graceful-stop-20261125/sample-load/check.json

[quiet]: ../../../../../../../graceful-stop-20261125/final-load/result.json
[quiet-args]: ../../../../../../../graceful-stop-20261125/final-load/argv.json
[final-check]: ../../../../../../../graceful-stop-20261125/sample-load/check-facts.json
[final-check-args]: ../../../../../../../graceful-stop-20261125/sample-load/check-facts-argv.json
[final-read-log]: ../../../../../../../graceful-stop-20261125/sample-load/check-facts.log
[final-read-time]: ../../../../../../../graceful-stop-20261125/sample-load/check-facts-result.json
[dag-red]: ../../../../../../../graceful-stop-20261125/facts-sharing-red.log
[facts]: ../../../../../.worktree/isla-graceful-stop-20261125/isla-lib/src/executor/sample_fast.rs
[old-peak]: ../../../../../../../graceful-stop-20261125/sample-load/facts-peak.txt
[final-lib]: ../../../../../../../graceful-stop-20261125/lib-sharing.log
[lib-extra]: ../../../../../../../graceful-stop-20261125/lib-extra.log
[final-arms]: ../../../../../../../graceful-stop-20261125/arms-release.log
[final-sail]: ../../../../../../../graceful-stop-20261125/sail-release.log
[i4]: ../../../../../../../graceful-stop-20261125/sail-i4-release.log
[mret-short]: ../../../../../../../graceful-stop-20261125/mret-30s-timeout.log
[mret-release]: ../../../../../../../graceful-stop-20261125/mret/output/process/MRET-1395199.json
[sync-probe]: ../../../../../../../graceful-stop-20261125/sync-probe/time.jsonl

[publish-time]: ../../../../../../../graceful-stop-20261125/publish-load/result.json
[publish-manifest]: ../../../../../../../graceful-stop-20261125/publish-load/cache/LOAD/manifest.json
[publish-read]: ../../../../../../../graceful-stop-20261125/publish-load/read.log
[publish-args]: ../../../../../../../graceful-stop-20261125/publish-load/argv.json
[publish-stages]: ../../../../../../../graceful-stop-20261125/publish-load/output/path-cache-stages.jsonl
[monitor]: ../../../../../../../graceful-stop-20261125/acceptance-publish.py
[late-red]: ../../../../../../../graceful-stop-20261125/late-red/result.json
[late-green]: ../../../../../../../graceful-stop-20261125/late-green/result.json
[late-check]: ../../../../../../../graceful-stop-20261125/late-green/check.json
[suite-release]: ../../../../../../../graceful-stop-20261125/isla-sharing.log
