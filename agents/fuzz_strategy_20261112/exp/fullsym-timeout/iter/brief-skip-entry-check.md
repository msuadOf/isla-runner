# 简报（Astra）：免除顶层可合并区域入口前的双侧原生 `CheckSatAssuming`（Carbon 点子 1）

## 依据（先核实，再做）
[agy/carbon-ideas-2.md](../agy/carbon-ideas-2.md) 的 Insight 3 与「点子 1」：顶层符号 `Instr::Jump` 在进入 `region_merge::try_region` 之前，先对分支正反两侧各做一次完整原生 Z3 `CheckSatAssuming`（`isla-lib/src/executor.rs` 约 2623–2695 行，`region_merge::feasible`）。这些查询计在 `outside_smt` 里，不进任何区域计时：2400 秒基线 `outside_smt=1,949.45s/all_smt=2,262.18s（86.2%）`，7200 秒日志 `3,263.78s/3,969.38s（82.2%）`，单次最高 257–280 秒；短探针里 `translateDataAddr@6` 的 `jump zz40 is zErr` 两侧合计约 106 秒，比前面整套页表遍历还慢。它解释了 `translateDataAddr@6` 结束到 `vmem_read_addr@149` 开始之间上千秒的空窗（五个长根 1260–1500 秒才入场）。
证据文件：`.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log`（`merge_timing_summary`）、Carbon 的探针目录见 carbon-ideas-2.md 第 3 节「你做过的实验」。**先自己核实**：从日志的 `merge_timing_summary`、`probe_query_event`／`purpose=branch_feasibility` 记录里复算 `outside_smt` 占比，并对照 `executor.rs` 确认这些查询的调用点；若与 Carbon 的描述不符，写明差异并以实际为准。

## 要做
1. 弄清每次入口查询到底在查什么、为什么这么慢（输入表达式大小、是否有可复用的增量结果、能否由有限域／结构布尔提前判定）。
2. 设计并实现：在静态判定允许路径合并（`mode != Off`，`FunctionRegions` 认定该 `pc` 是合法区域）时，**跳过入口前的两次原生可行性查询**，保留零成本的结构布尔／有限域常数剪枝；直接进入 `try_region` 推演两臂。两臂中某一臂实际不可达时，沿用现有内层区域的处理：臂内义务以 `arm_guard => obligation` 登记（死臂恒真）、死臂的错误叶在根提交时经 `ArmErrorQueries` 判 UNSAT 丢弃。`try_region` 拒绝并回退成真正分叉（Fork）时，**必须在交付分叉任务前补做两侧可行性检查**，不得放出 UNSAT 路径。若此改动改变外部契约（缓存、迹、样本、错误行为），停下写进报告。
3. 不加开关（内部实现，不改外部契约则原生合入）；旧写法不保留兼容。
4. 红测先行：构造小夹具（Sail 夹具或 `executor/tests/` 里的区域测试），断言新行为下入口原生查询次数为 0（或显著减少）、结果 DAG 与旧行为逐输入等价、不可达臂不产生多余叶、回退分叉补查生效。再实现。
5. 验收（数量级目标）：本机 `-T 64`，LOAD 600 秒与 STORE 400 秒，对比改前改后 `outside_smt` 秒数与占比（目标降到 1/10 以下）、`translateDataAddr@6` 结束到 `vmem_read_addr@149` 入场的间隔（目标从数百到上千秒降到数十秒）、各根时间线；同时 isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6 及路径合并夹具、区域臂组、MRET 冒烟，`cargo fmt`。路径条数若因此变化要说明。1 倍级的差异也如实记录，不为精度重跑。

## 规矩
工作树 `.worktree/isla-skip-entry-check-20261125`（分支 `perf/skip-entry-check-20261125`，基于 isarch `e900dacf`）。W 在改 `smt/` 的化简站点、另一个 Astra 在改 `executor/region_*`（Path Merge 补完），你的改动集中在 `executor.rs` 的入口分支与 `region_merge::feasible` 附近，尽量小。中文；TDD；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。被内容过滤误报打断时原样续跑，用尽就新开会话，不降级。报告 `result-skip-entry-check.md`（先结论后例子）。
