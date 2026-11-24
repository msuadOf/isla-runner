# 简报：读代码、跑短实验，为 LOAD／STORE 全符号 DAG 的剩余瓶颈出点子、给 insight

你的角色是**提出新点子和洞察**，不是核实别人的想法。请自由探索，不要预设方向；下面只给现象和已做过的事，避免重复。

## 目标
Isla `isarch` 路径合并符号执行，前态全符号的 LOAD 与 STORE 各在 2 小时内生成完整 DAG，不出错，不加探索限制。

## 现象与证据（只是事实）
- 最近一次 2 小时 LOAD（放宽逐路径超时，旧版本，不含增量重写）：`translateDataAddr@6` 的 7 个根都成功（各约 20–230 秒）；`vmem_read_addr@149` 的 7 个根里，LB／LBU 两个约 225 秒成功，其余五个（LH、LHU、LW、LWU、LD，访问宽度多于 1 字节）到 7200 秒仍在途。五个根进入时刻约 1260–1500 秒；首轮约 460 秒做完读长，约 2050–2260 秒回边进入第二轮；第二轮里页表遍历（`pt_walk@43`）、`add_to_TLB@7`、权限与 PMP 处理，栈采样全在 libz3 的化简和代入。五个根并行，其余约 43 个核空闲。见 `../iter/result-load-2h-relaxed.md`、`../iter/result-late-roots-diagnosis.md`、`../iter/result-vmem-read-roots-analysis.md`、`../iter/result-load-read-length-profile.md`、`../iter/result-z3-simplify-callers.md`。
- 增量重写（已合入）：同窗 CPU −44%，`Z3_substitute` −97%，`Z3_simplify` −32%，仍有大量化简；见 `../iter/result-incremental-rewrite.md`、`../iter/result-simplify-incremental.md`。
- 相邻两次化简或代入调用，输入平均约 1.8 万节点，新增只有 0.4–2.5%。第二轮开始时定义表达式已有 10.8–12.8 万节点。
- 路径合并产生的 `ite` 汇合、定义链、`finish_arrivals`；已合入或试过：符号标量统一入口、循环折叠（P-F）、有限域直接求值、SymBits（变长位向量）、嵌套臂并行（P-G，LOAD 上无加速，可拆的臂太小）、阶段 2 定长汇合、阶段 3 依赖锥与增量选择图（缺省关，RSS +36%）、关 SMT（更差）。
- STORE 在这些改进后没有重跑 2 小时；400 秒默认配置下 4 个 translate 根约 300 秒可合并。

## 你可以做什么
- 读 `isla/isla-lib/src/executor/`、`smt/`、`primop*`、`sail-riscv/model/`（`vmem*.sail`、`pmp*.sail`、`vmem_utils.sail`）等你觉得相关的代码，也可以读 `agents/findings.md` 和 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/` 的报告。
- 跑短实验（每次 30–120 秒，`-T 32`，外限比程序限时多 20 秒；本机有其他任务，别占满核）：在新工作树 `.worktree/isla-carbon-ideas-20261125`（`git -C isla worktree add ../.worktree/isla-carbon-ideas-20261125 -b perf/carbon-ideas-20261125 isarch`）里加临时计数、计时、dump 来观察你好奇的东西；命令参考 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`（冻结 RV64D IR、`scenario-B-retry.toml`）。离线分析可以直接读 `.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/` 的 `raw.log`、`roots.jsonl`、`stack-*.log`。
- 不改产品源码做最终实现；不 git 提交；输出放 /data1。

## 交付：`carbon-ideas-2.md`（中文，先结论后细节）
1. **你看到的 insight**：这个负载的本质是什么？时间到底花在什么结构上？哪些现象别人容易忽略？（每条标注：来自代码、来自实验数据、还是推断）
2. **点子清单（越多越好，按你认为的价值排序）**：每条写想法、为什么你觉得有用、涉及的源码位置、一个最小例子、预计收益的依据、风险。可以是算法层、数据结构层、调度层、模型层，也可以是出人意料的角度。
3. **你做过的实验**：命令、窗口、数据。
4. 觉得不值得做的方向（若有）及原因。
