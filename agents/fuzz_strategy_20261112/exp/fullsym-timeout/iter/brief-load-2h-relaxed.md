# 简报：放宽单路径超时后，在当前 isarch 上重跑 2 小时 LOAD

## 目标
去掉“长根被每路径 3600 秒超时丢掉”这一因素，看当前 `isarch`（含 P-F 缺省开、阶段 2/3/4 与有限域直接求值的代码，开关按下表）上 LOAD 能否在 2 小时内生成完整 DAG。LOAD 的长根（`vmem_read_addr@149`）历史上约 5100 秒，进入时刻约 1000–1333 秒，所以每路径超时需放宽。

## 做法
1. 工作树：`git -C isla worktree add ../.worktree/isla-load2h-relaxed-20261124 -b perf/load2h-relaxed-20261124 isarch`（只构建，不改源码）。release 构建 `cargo build --locked -j 16 --release --bin isarch`，产物复制到该工作树 `artifacts/load2h/isarch`；官方 Z3 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`。
2. 命令与配置沿用上一次 2 小时 LOAD：`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/`（argv、scenario-B-retry.toml、rv64d.ir 同一份）。差别只有：`solve-state --clause=LOAD` 的 `--timeout`（每路径超时）由 3600s 改为 **7200s**（等于程序限时，实质不限）；程序总限时 7200 秒，外限 7500 秒。`--path-cache-only --path-cache-write cache/LOAD --path-cache-format bin`，不要 JSON。
3. 开关：沿用上一次 2 小时的开关（符号标量入口、P-F 缺省开已在代码里，`partial_commit_prefix` 与各 `partial_commit_*` 开启）；阶段 2/3/4 与 P-G 保持缺省（关）。探索限制一律不限。
4. 节点：scheduler 提交，队列项 `nodes:["public-4090server"]`（不用 preston）；`-T` 取该节点逻辑核数与 64 的较小值，在报告写明；单项 RSS 限额 96 GiB。先确认该节点 `/data1` 或可写盘余量；产物目录每 10 分钟查大小，超过 120 GB 停下报告。若该节点不可用，写进报告并结束回合，不要改派 preston。
5. Codex 在回合内轮询 scheduler 状态直到出结果、写完报告再结束；不得留 nohup/setsid/& 等脱离进程。每 10 分钟一次栈采样足够。
6. 结束后核对：exit.json、有无 panic、manifest（`cache/LOAD/manifest*`）、是否 partial、正常终态数与错误叶数、各根结束时刻（尤其 `vmem_read_addr@149`、`translateDataAddr@6` 是否完成及用时）、被路径超时丢弃的路径数（应为 0）。读回验证用 `--path-cache-read ... --path-cache-encoding bin --path-cache-recompute-facts`（不与 write 同时），抽样 `--check-samples`。

## 规矩
中文、先结论后例子；不改源码；不 git commit，不改 STATUS.md；单步 30 分钟无进展停下写报告；到限没有完整 DAG 也如实写 partial 与缺口。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-relaxed.md`。
