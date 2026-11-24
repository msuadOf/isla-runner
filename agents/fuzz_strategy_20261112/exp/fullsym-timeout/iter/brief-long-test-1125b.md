# 简报：用合入后的 isarch 再跑一次 2 小时 LOAD 与 STORE（含整场限时，到限留 partial 缓存）

## 背景
上一轮长测 [result-long-1125.md](result-long-1125.md)（Isla `f0a1a6e8`）：LOAD 五个长根到 7200 秒仍在途；STORE 51 成功、1 在途（`translateDataAddr@6`，7130 秒才开始）、8 条已检查终态，五次写内存合并因 `StateEffect` 被拒后回普通路径，task 273 三次回到 `translateAddrWithPBMT@13` 各 1710–1991 秒。此后已合入 isarch：增量重写早期快照、SymBits 原生化、V（读长域保留）、EL（错误叶：根提交 54 秒→0.87 秒）、整场限时协作停止、入口可行性见证复用（入口两次检查 76.9→0.55 秒）。W（增量重写原生化与 Z3_simplify 优化）、PM（Path Merge 补完）、ES（入口分片）还在做，本轮先不等。

## 做法（沿用 [brief-long-test-1125.md](brief-long-test-1125.md)，下面是差异）
1. 工作树：`git -C isla worktree add ../.worktree/isla-long-1125b-20261125 -b perf/long-1125b isarch`（isarch 当前 HEAD，记录提交号；只构建不改源码；`CARGO_TARGET_DIR=/data1/baiyifan/target-long-1125b`，release 带 debuginfo）。
2. LOAD（`public-4090server`，`-T 48`）与 STORE（`public-Super-Server`，`-T 64`）同时跑；命令与配置沿用上一轮（`.worktree/isla-long-1125-20261125/artifacts/load/`、`.../store/` 的 argv、`scenario-B-retry.toml`、`rv64d.ir`）。
3. **新增 `--program-timeout 7200s`**（整场协作停止，到限发布 `completeness: partial` 的 manifest 与 bincode）；外限设为 7200 + 600 = 7800 秒（共享盘 `fsync` 慢，发布可能要几分钟）。`--path-cache-only --path-cache-write cache/<CLAUSE> --path-cache-format bin`。逐路径 `--timeout 7200s` 保持。
4. 采样：同上一轮（每 10 分钟 gdb 带 Rust 帧栈；本机 600／1800／3600／5400 秒各一次 60 秒 perf，并汇总 `Z3_simplify`、`Z3_substitute`、`Z3_solver_check_assumptions` 占比与 Isla 调用方前 15）。每 10 分钟记录产物目录大小。
5. 结束后：核对 exit.json、有无 panic、**manifest 是否发布且 `completeness`**、终态数、错误叶数、各根时间线（对比上一轮表格）、`translateAddrWithPBMT@13` 重入次数与用时（STORE）；发布了缓存就用 `--path-cache-read ... --path-cache-encoding bin --path-cache-recompute-facts` 读回并 `--check-samples` 抽样，把缓存路径、使用的二进制与配置写清楚（T2 会用）。
6. 数据够判断可以提前写阶段结论，但等到两项结束或到限。Codex 在回合内轮询 scheduler 直到出结果，不留脱离进程。

## 规矩
中文，先结论后例子；不改源码；不 git 提交，不改 STATUS.md；输出放 /data1；不删 scheduler 队列引用的文件；节点只用 4090 与本机。报告：`result-long-1125b.md`（LOAD 与 STORE 两部分，各根时间线、栈／perf 摘要、与上一轮对照；对照差异照实记录，约 2 倍以内不必为精度重跑）。
