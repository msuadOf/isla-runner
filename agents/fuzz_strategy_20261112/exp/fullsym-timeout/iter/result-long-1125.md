# 2026-11-25 全符号 LOAD 与 STORE 两小时长跑

## 当前结论

LOAD 仍在运行。STORE 首次运行在约 729 秒因采集包装器异常提前退出，已按相同二进制、场景、节点和预算重跑。Isla `f0a1a6e8` 的 `solve-state` 收到 SIGTERM 时会补写诊断并终止进程，CLI 没有在整场到限时自动发布 partial 缓存的入口。本轮沿用 7200 秒程序限时与逐路径时限，调度外限为 7500 秒。 [简报](brief-long-test-1125.md)

## 采集预检与 STORE 重跑

- 4090 首次 GDB 预检按逻辑路径查找映射，scheduler 以符号链接挂载输入，导致地址匹配失败。修正后用真实路径找到可执行映射，再按 ELF 程序头计算 PIE 加载偏移并加载调试符号。预检返回 0，已有 Rust 帧和源码行号。正式 LOAD 使用这版包装器。 [首次预检][probe-first] · [修正后的 Rust 栈][probe-stack]
- STORE 首次运行和 LOAD 相隔约 5 秒启动。第 600 秒的 perf 成功记录，但包装器内 `sudo -n chmod` 在 8 秒后抛出异常，触发清理，isarch 在 728.942 秒以 `-9` 退出，scheduler 返回 1。求解日志记录 4 条已检查正常终态。重跑保持同一生产二进制、IR、TOML、argv 和节点，权限处理移到整场退出后，并在 perf 采样窗口后单独触发 GDB。 [首次退出][store-first-exit] · [包装器异常][store-first-console] · [初次统计][store-first-summary]

## 到限行为与 partial 缓存

- `--timeout 7200s` 限制单条路径的活动墙钟时间。`--on-path-timeout dead` 允许单条路径到限后继续探索。正常执行收尾后，如果还有已判定未完成的路径，manifest 可以是 `completeness: partial`，并保存已完成的路径。 [CLI 路径限时][cli-timeout] · [CLI 路径缓存][cli-cache]
- 整场到限由实验包装器发送 SIGTERM。启用合并诊断时，`SnapshotReporter` 的处理器只登记信号，统计线程补写信号快照与内存统计，然后恢复原信号动作并重新投递。campaign 的取消后保存只适用于 fuzz 批次。 [合并诊断信号处理][signals] · [campaign 取消][campaign]
- `solve-state` 处理完探索队列和 ExecuteAs 续执行队列后，才把收集器中的路径交给缓存写入口。发布器写段和路径分片，最后用重命名发布 `manifest.json`。实现整场到限保存需要在执行器补协作停止，再让 `solve-state` 收尾流程把未处理工作登记为未完成并调用现有发布器。本轮保留现有源码。 [执行器入口][executor] · [探索收尾][explore] · [缓存入口][save] · [manifest 发布][publish]

## 受测版本与 T2 读回配置

- 两项使用 Isla `f0a1a6e83adaaff1229811866bccf825178eab3e`、Rust 1.93.1 的 release 构建（含调试符号，ELF Build ID `0b8bf5c8d1076792ae04bd6457736a9b859d0143`）。本机使用官方 Z3 `d6c9b4fbb`；4090 随任务传送同一 Z3 与构建主机的 glibc loader 及 ELF 依赖。 [构建日志][build] · [来源记录][provenance]
- 4090 的正式二进制预检读入了原样 TOML 并进入 LOAD 根探索。两项使用逐字节相同的冻结 IR 与 308 行场景配置，均复用前一场 LOAD。第 77 行为 `senvcfg = "symbolic"`，置于第 67 行的 `[symbolic_registers]` 下。配置解析校验该寄存器存在于冻结 IR，`"symbolic"` 写法由当前解析器支持。 [原始 TOML][config] · [完整逐行 TOML][numbered] · [配置解析器][config-parser] · [正式二进制预检][probe-r2] · [T2 旧探针](../../pagetable-loop/result-probe-load2h.md)
- T2 读回本轮 LOAD 的对应文件为同次构建的 `load/isarch`、`load/rv64d.ir`、原样 `load/scenario-B-retry.toml` 与已发布的 `cache/LOAD` 目录，使用 `--path-cache-read … --path-cache-encoding bin --path-cache-recompute-facts`。缓存目录须含 manifest 引用的全部分片。旧 `fuzz/main` 探针在场景解析阶段退出，尚无该二进制对 bincode 的兼容证据。 [读回选项][cli-cache] · [冻结 LOAD 目录][load]

[build]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/build.log
[provenance]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/input-provenance.txt
[config]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/scenario-B-retry.toml
[numbered]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/scenario-B-retry.numbered.txt
[load]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/load/
[cli-timeout]: ../../../../../.worktree/isla-long-1125-20261125/specs/isarch-cli.md#探索路径的限时与求解失败
[cli-cache]: ../../../../../.worktree/isla-long-1125-20261125/specs/isarch-cli.md#L401
[signals]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/executor/stats/merge_diagnostics.rs#L1060
[campaign]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/fuzz/campaign.rs#L195
[executor]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/executor.rs#L4049
[explore]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/exec.rs#L3046
[save]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/exec.rs#L3129
[publish]: ../../../../../.worktree/isla-long-1125-20261125/src/isarch/path_cache/publish.rs#L248
[probe-r2]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090-r2/raw.log
[config-parser]: ../../../../../.worktree/isla-long-1125-20261125/isla-lib/src/config.rs#L877
[probe-first]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090/stack-verify.log
[probe-stack]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/verify-4090-r2/stack-verify.log
[store-first-exit]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/exit.json
[store-first-console]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/scheduler-console.log
[store-first-summary]: ../../../../../.worktree/isla-long-1125-20261125/artifacts/store/run-summary.json
