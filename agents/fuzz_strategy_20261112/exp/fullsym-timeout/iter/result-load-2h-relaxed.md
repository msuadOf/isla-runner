# 放宽逐路径超时后的两小时 LOAD

## 结论

实验正在 4090 节点执行。此处将在进程结束并核对产物后更新。

## 受测版本与配置

- 从 `isarch` 建立独立工作树，冻结 Isla `f3f3da2e905d2529d7a101bb64b5a0ef76cea9b0`。使用 `cargo build --locked -j 16 --release --bin isarch` 构建，Rust 1.93.1。二进制复制到工作树的 `artifacts/load2h/isarch`。源码未改。 [构建日志][build]
- 复用第三次两小时 LOAD 的 `rv64d.ir` 和 `scenario-B-retry.toml`，逐字节一致。IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，TOML SHA-256 为 `3642f7aad24e66887a652c9f2be1263a4d69e5ae1cd26e3903e10dd0841f43f7`。 [上轮结果](result-load-2h-bincode.md#第三次栈修复后2026-11-24)
- 使用 `solve-state --clause=LOAD --timeout 7200s` 和 `--path-cache-only --path-cache-write cache/LOAD --path-cache-format bin`。符号标量入口、P-F 和有限域直接求值开启，`partial_commit_prefix` 和各 `partial_commit_*` 开启，阶段 2／3／4 和 P-G 沿用缺省关闭。探索限制沿用原不限设置。环境保留 `ISLA_STATS=1`、`ISLA_PATH_ACCOUNT=1` 和 `RUST_BACKTRACE=1`。 [实参][argv] · [场景配置][config]
- 队列只允许 `public-4090server`。节点实际有 48 个逻辑核，故 `-T 48`。程序限时 7200 秒，调度外限 7500 秒。scheduler 单项 RSS 限额和 scope 的 `MemoryMax` 均为 96 GiB。节点物理内存约 62.5 GiB，开跑时可用约 50 GiB。节点无 `/data1`，任务所在可写文件系统开跑前剩余 4,516,536,520,704 字节。每 600 秒检查产物大小，阈值 120,000,000,000 字节。 [调度任务][task] · [重试队列][batch]
- 4090 缺少本机的官方 Z3 安装路径，且两机 glibc 分别为 2.35 和 2.43。用 scheduler 的 ELF 依赖打包逻辑将本机官方 Z3 `d6c9b4fbb`、glibc loader 和所需动态库随任务传送，isarch 在 attempt 内从该目录加载。首次派发的脚本误从调度器缓存读取 `argv.json`，在 isarch 启动前退出。随后把工作目录来源改为 scheduler 提供的 cwd，在同一节点重新提交。 [启动失败记录][first] · [采集脚本][wrapper]

[build]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/build.log
[argv]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/argv.json
[config]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scenario-B-retry.toml
[task]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/task.json
[batch]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/batch-retry.json
[first]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/scheduler-run/results.jsonl
[wrapper]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/run-load.py
