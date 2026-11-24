# solve-state 整场停止与 partial 缓存

**本机 LOAD 在 300 秒到限后 6.23 秒发布了 partial 缓存，9.09 秒后进程以 124 退出。** 这一场已完成的正常终态为 0，7 个未完成项均计入 `ProgramStop`，执行错误为 0。用同一二进制读回两份 bin 分片、重建路径并重算静态事实成功。含正常终态的单线程与多线程夹具均已完成语义抽样。 [计时][accept] · [manifest][accept-manifest] · [读回日志][accept-read]

候选工作树为 `.worktree/isla-graceful-stop-20261125`，基线 Isla `f0a1a6e8`。下面记录的是该工作树的未提交修改。 [简报](brief-graceful-stop.md)

## 停止时保留哪些路径

- 每个已交付的正常终态及已发布的区域错误叶沿用原收集器。在途路径退出时丢弃整条未完成路径。推演中的臂沿原有事务回滚，向组织者返回停止原因；普通执行、强制合并、错误叶认证均可识别整场停止。排队的普通任务、尚待认证的叶与 ExecuteAs 续执行各按实际未完成项计数。 [任务处理][exec] · [错误叶认证][errors]
- 分片和 manifest 仍用现有发布器写出并同步，最后重命名 manifest。收尾时跳过可选的静态事实分析，读回时可重新证明。停止期间阶段日志继续逐行追加，磁盘同步优先用于缓存本体。读回器检查 manifest 与摘要的完整性，同时按原有规则拒绝已作废或不符合认证要求的缓存。 [发布器][publish] · [执行与读回][solve]
- 第一次真实 LOAD 只在解释器安全点检查停止。一条 Z3 分支可行性查询耗时 169.8 秒，到限后仍有线程没有返回；340 秒外限终止进程，未发布。为此，最终版本在已有 Z3 检查入口登记当前探索用的 Context。信号处理器只记首次原因，独立线程中断仍在执行的检查。锁保护登记和移除，移除后才允许释放 Context。整场停止单独计数，避免触发 `--solver-on-unknown panic`。 [首次 LOAD][first] · [Z3 检查入口][z3]

第一次接入 Z3 中断后，原配置 LOAD 返回 124，7 个执行根连同尚待认证的候选等共登记 139 个未完成项。零终态也成功写出并读回，DTO 重建相同。进程起算第 327.51 秒才看到 manifest，比验收线晚 7.51 秒。单独的分片和目录同步等待相互串行。最终版本在收尾时先刷新各分片，再并发同步各文件、待发布 manifest 和目录，所有同步成功后才重命名；重命名后再次同步目录。 [第一次成功收尾][before-sync] · [空缓存读回][empty-read]

补测曾在长跑期间重新构建同名二进制。运行进程保有旧 inode，来源记录在 Linux 上打开带 `(deleted)` 的路径失败，退出时未发布缓存。最终版本直接从 `/proc/self/exe` 读取实际运行的字节。新增子进程回归在已保留正常终态后删除测试二进制，再发 SIGTERM，能发布并用稳定的同版本二进制读回。 [复现日志][replaced-red] · [回归][replaced]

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

上述四次停止均为 partial、执行错误叶 0。每次从 bin 分片读回、重算静态事实、导出一个样本，再以原路径约束执行 `--check-samples`。 [到限样本报告][fixturecheck] · [排队计数][queue]

## 本机验收

LOAD 使用冻结的 RV64D IR（SHA-256 前缀 `94c807fab1ef`）与 `scenario-B-retry.toml`（`3642f7aad24e`）。release 启用 `smt-thread-interrupt`，逐路径限时 7200 秒，整场限时 300 秒，监测外限 340 秒。监测器每 50 毫秒检查 manifest 和进程。第 306.23 秒可见 manifest，第 309.09 秒退出。读回报告记录 `dto_equal=true`，两份空分片均通过校验。 [执行参数][accept-args] · [读回参数][read-args] · [原始计时][accept]

| 检查 | 结果 |
| --- | --- |
| `cargo test --release --features smt-thread-interrupt -p isla-lib --lib -- --skip i128_to_i64` | 1425 通过，25 项原有忽略，过滤 1 项已知失败。[日志][lib] |
| `cargo test --release --features smt-thread-interrupt -p isla --lib` | 302 通过。[日志][isla] |
| `cargo test --release --features smt-thread-interrupt -p isla --bin isarch` | 26 通过。[日志][cli-tests] |
| 区域臂组 | 29 通过，1 项原有忽略。[日志][arms] |
| Sail I1–I6，B64，off／recursive／flat | 18 个组合通过。[逐场语义结果][sail] |
| `make solve-MRET`，T32，逐路径 30 秒，外限 45 秒 | 退出 0，17.14 秒，正常收尾。[进程记录][mret] |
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
