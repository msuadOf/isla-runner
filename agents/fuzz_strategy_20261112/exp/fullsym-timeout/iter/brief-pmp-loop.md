# 简报：`pmpCheck` 64 项循环在区域合并里不收束（嵌套区域与记录持续增长）

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-roots.md`（已完成的只读取证，事实以它为准）。要点：2 小时整场（Isla `75390184`，`-T 64`）里 STORE 的 4 个、LOAD 的 7 个长根全是同一个根站点 `translateAddrWithPBMT@13`（`sys/vmem.sail:388` 的 `if mode == Bare`）；分页一侧经 `pt_walk` 进入 `pmpCheck`（`pmp_control.sail:99`）的 64 项 `foreach i = 0 .. sys_pmp_count - 1`（:118，`pmpCheck@80` 是循环分叉）。每个根在途区域 26 或 30 个，`max_depth=32`、`max_transaction_depth=62`。`1ea3b6e1` 的滚动收敛（`loop_iteration_fold`，`logical_frontiers=2`）确已作用于 `pmpCheck@80`，但同一事件的 `returned_records`（STORE 244,323→244,767）与 `continuation_records` 仍增至数十万，嵌套层数与记录都没收束；RSS 约 0.8–1 GiB／新增在途区域，LOAD 4500 秒已 101 GiB。完成区域速率 LOAD 从 11.6/秒降到 1.7/秒，STORE 2700 秒后为 0。

## 目标
让 `pmpCheck@80` 这类"无架构写入的 foreach 循环"在区域合并里真正做到每轮收敛：已完成轮次的前缀、记录、事务层不再随迭代数增长，嵌套深度不随迭代数增加（上限应由循环体内部的嵌套决定，不是迭代数）。不加任何探索限制（用户原则）。

## 工作区
`.worktree/isla-pmp-loop-20261122`（分支 `perf/pmp-loop-20261122`，起点 isla `isarch` 当前 HEAD）。只在这里改；git 写操作由 Claude 做。允许改 `region_merge.rs`、`region_engine.rs` 及相关测试（当前没有别的任务在改它们；另有一个已合入的开关 `partial_commit_solver_unknown`，保持其行为）。

## 步骤
1. **先搞清增长机制（只读 + 小实验）**：读 `execute_loop_region`、`finish_region`、`compact_region_query_prefix`、`loop_iteration_fold` 相关代码（`isla-lib/src/executor/region_merge.rs`、`region_engine.rs`）及提交 `1ea3b6e1` 的差异与测试（`git show 1ea3b6e1 --stat`、其 `flat_region_merge_tests.rs`／循环相关测试）。回答：每一轮迭代之后，`returned_records`、`continuation_records`、事务事件、guard 前缀、`region_arrivals`／嵌套区域各自是被释放、折叠还是累积？为什么 `logical_frontiers=2` 时仍累积？写入 `result-pmp-loop.md` 的"增长机制"一节（带文件:行号）。
2. **最小复现（TDD）**：在循环相关测试里构造一个 N 轮 foreach（每轮一个符号条件分叉，循环体无架构写入、轮间有 `exit`/`continue` 的汇合），断言 N=4 与 N=16 时：嵌套区域深度、事务深度、保留 record 数、事务事件数 与 N 无关（或增长为常数）。先让测试红（证明当前随 N 增长），再改实现让它绿。如果当前测试夹具无法复现增长，用真实 IR 的最小场景（`translateAddrWithPBMT` 去掉 `pt_walk` 以外部分）替代并说明。
3. **实现**：让已完成迭代的前缀折叠／释放，保持 DAG 与 judge 语义不变（已提交的退出前沿、条件读取、读写足迹完整）。遇到无法保持的不变量，如实写明并只在可保持的情形启用；新行为若有风险先用 `execution_limits.path_merge` 下的 TOML 开关（缺省先关），通过验证后由 Claude 决定缺省开。
4. **探针**（探索性，预算从小到大，探针一律 `-T 64`，对照两侧同口径）：release 构建后，把 `.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/` 里的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md`、`rv64d.ir`（符号链接）复制到新目录，`isarch.bin` 换成新二进制（环境 `ISLA_DIAG_SELF_CONTAINED=1 ISLA_DIAG_BINARY=isarch.bin`），把 `PROGRAM_LIMIT/OUTER_LIMIT` 改为 **180／300**、`PATH_LIMIT=3600`，先在 LOAD 上基线（旧二进制 `artifacts-full2h-LOAD/isarch.bin`）与候选各跑一次 180 秒；比较 `progress.tsv` 的 `regions_in_flight`、`regions_finished`、RSS，`raw.log` 里 `merge_inflight` 的深度分布、`loop_iteration_fold` 的 `returned_records`／`continuation_records`。有效果再各放宽到 600 秒。STORE 同理（`self.clause = "STORE"`）只在 LOAD 有效后做一次 300 秒。task 可执行文件写绝对路径（`/usr/bin/env`）；task 的 cores 64；`scheduler/runtime/daemon/run/resource-limits.json` 的 `jobs` 里给每个新 id 加 `rss_limit_bytes` 68719476736（600 秒探针可加到 137438953472）；节点固定 `public-Super-Server`；队列 id 唯一；`python3 scheduler/scripts/append_queue.py --batch` 提交，本回合内轮询 `scheduler/runtime/daemon/run/results.jsonl`。
5. 若第 1 步证明增长并非来自循环迭代的前缀累积（例如来自 `pt_walk` 的层级、`pmpMatchAddr` 的内部分叉），如实写明并停下，不要硬改。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不过度测试（`cargo fmt`；只跑 `cargo test -p isla-lib region`、`loop`、`merge_diagnostics`）；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；汇报先结论后例子；结果写入 `result-pmp-loop.md`。
