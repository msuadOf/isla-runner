# 简报：用当前 isarch 同时跑一次 2 小时 LOAD 和 2 小时 STORE，看卡点在哪

## 目的
增量重写、SymBits 原生化、有限域直接求值等已合入 isarch。上一次 2 小时 LOAD（旧版 `f3f3da2e`，4090，逐路径 7200 秒）有 5 个 `vmem_read_addr@149` 长根未完成；STORE 在这些改进后从未跑过 2 小时。现在各跑一次 2 小时，**拿完整的数据与可用的栈**，判断剩下的卡点。其余在途任务（V、W 的原生化与 `Z3_simplify` 追查）之后再合入重测，本次不等它们。

## 做法
1. 工作树：`git -C isla worktree add ../.worktree/isla-long-1125-20261125 -b perf/long-1125 isarch`（记录 HEAD 提交），只构建不改源码。`CARGO_TARGET_DIR=/data1/baiyifan/target-long-1125`，`cargo build --locked -j 16 --release --bin isarch`（release 带 debuginfo，保证后面 gdb 能解出 Rust 帧）。官方 Z3 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`。
2. **LOAD**：命令与配置沿用 `.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/`（`argv.json`、`scenario-B-retry.toml`、`rv64d.ir`，同一份）；`--timeout 7200s`；程序限时 7200 秒，外限 7500 秒；`--path-cache-only --path-cache-write cache/LOAD --path-cache-format bin`。scheduler 钉 `public-4090server`（`-T` 取其逻辑核数 48，不用 preston），沿用上次打包 Z3／glibc 随任务传送的方式（见 `result-load-2h-relaxed.md`「受测版本与配置」）。
3. **STORE**：配置沿用最近的 STORE 同配置对照（`result-store-600-same-config.md` 与 `.worktree/isla-load2h-20261124/artifacts/store-trace/` 的命令；`--clause=STORE`，同一份 IR 与 `scenario-B-retry.toml`，`--solver-on-unknown panic`，开启的开关与 LOAD 相同），`--timeout 7200s`，程序限时 7200 秒、外限 7500 秒，`--path-cache-only --path-cache-write cache/STORE --path-cache-format bin`；钉 `public-Super-Server`（本机，`-T 64`）。两项同时跑（不同节点，互不干扰）。
4. **监控与采样**（让栈有 Rust 帧）：每 10 分钟记录产物目录大小，超过 120 GB 就停下报告；每 10 分钟对 isarch 进程做一次栈采样，必须加载到带符号的 `isarch`（如 `gdb -p <pid> -batch -ex "thread apply all bt 25"`，确保 `isarch` 本体符号可用，上次只有 libz3 帧），本机另在 600 秒、1800 秒、3600 秒、5400 秒各做一次 60 秒 `sudo -n perf record -g --call-graph dwarf -F 49`，并汇总叶帧所属库、`Z3_simplify`／`Z3_substitute` 占比、Isla 调用方前 15（本机可以；4090 若不允许 perf 则只做 gdb）。统计开关 `ISLA_STATS=1`、`ISLA_PATH_ACCOUNT=1` 沿用。
5. Codex 在回合内轮询 scheduler 状态直到两项都出结果，写完报告再结束；不得留 nohup／setsid／& 之类脱离进程。数据够判断时（例如某长根显然已完成或显然卡死）可以先写阶段报告，但仍等到两项结束或到限。
6. 结束后核对：exit.json、有无 panic、manifest、是否 partial、正常终态数、错误叶数、各根开始与结束时刻（LOAD 的 `translateDataAddr@6`、`vmem_read_addr@149` 逐根；STORE 的各翻译根与最后的 `vmem_write_addr` 类根）、逐路径超时丢弃数。若发布了缓存，用 `--path-cache-read ... --path-cache-encoding bin --path-cache-recompute-facts` 读回并 `--check-samples` 抽样。

## 规矩
中文，先结论后例子；不改源码；不 git 提交，不改 STATUS.md；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下写报告；节点只用 4090 和本机，不用 preston。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125.md`（含 LOAD 与 STORE 两部分，各根时间线表、栈／perf 摘要、与上次 2 小时的对照）。
