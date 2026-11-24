# 简报：合入 A、B 后跑一次 2 小时 LOAD，产出 bincode 缓存（供 fuzz loop 研究）

## 目标
在 Isla `isarch` 当前 HEAD（含阶段 1 标量解析器、阶段 1b 任意层局部化/Poison 合并、最少路径数分组，父仓提交 e78b9961）上，跑一次前态全符号 LOAD，程序限时 7200 秒，保留二进制路径缓存（bincode）。用户要拿这份缓存先给 fuzz loop 做研究。到限时若没有完整 DAG，也要尽量保留 partial 缓存并如实说明；不得为了拿到“完整”而放宽任何探索限制或加 fallback。

## 步骤
1. 建工作树：`git -C isla worktree add ../.worktree/isla-load2h-20261124 -b perf/load2h-20261124 isarch`（只用来构建，不改源码）。用 `CARGO_TARGET_DIR=/data1/baiyifan/workplace/isla-runner/.worktree/unknown-taxonomy-artifacts/target-merge`（已有 release 缓存，但里面的二进制可能不是当前 HEAD，务必重新 `cargo build --locked -j 16 --release --bin isarch` 并把产物复制到 `.worktree/isla-load2h-20261124/artifacts/load2h/isarch`；官方 Z3 在 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`）。
2. 参考命令（上一轮 1800 秒 LOAD 的实际参数，见 .worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/argv.txt）：同一份 rv64d.ir 与 scenario-B-retry.toml（路径见该 argv），`-T 64 --tastic default --path-merging --path-cache-only --path-cache-write cache/LOAD --path-cache-format bin --solver-on-unknown panic --on-path-timeout panic solve-state --clause=LOAD --timeout 3600s`。
3. 开关：本轮要把已合入但默认关闭的能力打开，使 LOAD 尽可能完成：`--symbolic-scalar-resolver=true`；阶段 1b 的 `partial_commit_prefix = true`，并同时打开各原因类别的 `partial_commit_*`（配置位于 `[execution_limits.path_merge]`，字段名见 isla/isla-lib/src/config/path_merge.rs 与 isla/specs/isarch-cli.md；可参照 .worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/verified-on 的开启组配置）。注意 `--solver-on-unknown panic` 与局部化开关的关系：若 panic 会让第一个未判定直接终止整场、使局部化无从发挥，要在报告里说明你采用的组合与理由，并保持“出现真实错误仍然 panic”的原则；不要引入静默吞错。探索限制（步数/嵌套/片段/fork/深度等）一律保持不限制。
4. 磁盘预算：/data1 余量约 255 GB。上一次 7200 秒运行曾写出 82 GB JSON。本轮只要 bincode（`--path-cache-format bin`），不要 JSON；工作目录和缓存写到 `.worktree/isla-load2h-20261124/artifacts/load2h/`。运行中每 10 分钟检查一次产物目录大小，超过 120 GB 就停下报告（不要把盘写满，写满会拖垮 scheduler 状态）。
5. 用 scheduler 提交到 `public-Super-Server`（用队列项 `nodes:["public-Super-Server"]` 钉节点，不用 preston），`-T 64`，单项 RSS 限额 96 GiB，外限 7500 秒；Codex 在回合内轮询 scheduler 状态直到出结果、写完报告再结束，不得留 nohup/setsid/& 等脱离进程。参考上一轮 sampling 做法（每 30 秒栈采样可以保留，但每 10 分钟一次足够，别影响性能）。scheduler 主 daemon 之前显示“未运行”（`run_remote 退出 125`），如果提交失败，先按 scheduler 的 skill/README 排查，不要自己写调度逻辑；仍不行就写进报告并结束回合。
6. 结束后：核对 exit.json、有无 panic、是否发布了 manifest（`cache/LOAD/manifest*`）、bincode 文件大小、收集的正常终态数与错误叶数、是否 partial；用 isarch 自带的读回/校验方式（见 specs/isarch-cli.md 的 path-cache 说明）把缓存读回一遍确认可读，并抽样 judge 若干条（`--check-samples`，按用户规矩有效性靠语义确认，不靠哈希）。把缓存的绝对路径、读回命令写进报告，方便 fuzz loop 直接使用。

## 规矩
- 中文、先结论后例子；TDD 不适用（本任务不改源码）；不要 git commit（Claude 提交）；单步 30 分钟无进展停下写报告。
- 节点偏好：只在 `public-Super-Server` 跑一次，不要重复跑同一实验。
- 报告写到 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md。
