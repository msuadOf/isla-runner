# 任务：查清全符号 LOAD/STORE 为什么 2 小时跑不完——是不是 path merge 没 merge 好

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。这是**诊断调查**：目标是给出有证据的根因，不是再做一轮优化。

## 背景
全符号配置（指令字、satp、特权级、mstatus、PMP、clint 都不钉，无 `--prestate`，见 `agents/fuzz_strategy_20261112/exp/ladder/inputs/fullsym.toml`）下，LOAD、STORE 的 pathmerge 符号执行（`--path-cache-only`，DAG-only）都跑满 2 小时没结束：LOAD 最后报告 3.39 万条正常返回路径、内存 21GiB 且仍在增长；E-cfg（固定一批量）同样的 LOAD 只要 62 秒/148 条路径。CPU 采样显示 88% 样本经过 `solver::check_sat`、69% 经过区域合并 `try_region`。用户要弄清：**慢到底是因为 (a) 很多分叉没被合并（合并被拒绝或根本没尝试）、(b) 合并了但每次合并的 SMT 太贵、还是 (c) 路径本来就多（不同输入确实对应不同终态）**，以及具体由哪个环节/哪段 Sail 逻辑引起。

## 边界（硬性）
- 先读 `agents/fuzz_strategy_20261112/exp/ladder/{result.md,findings.md,status.md,exception-dag-pending.md}`、`agents/pathmerge_remote_20261110/` 里的 path merging 文档和 `agents/findings.md` 相关条目，不要重复已做的实验。
- 不改 `.worktree/isla-fullsym-20261113`（另一个 Codex 在用）。需要加诊断打点时，`cp -a` 一份到新树 `.worktree/isla-fullsym-diag-20261114`（可排除 target/），只在新树里加**只读统计/日志**，不改语义。
- 写目录：`agents/fuzz_strategy_20261112/exp/fullsym-diag/`。不动 scheduler/、emu、其他 `.worktree/`；不做 git 写操作。
- 运行 isarch 一律走 scheduler（remote-run skill / `scheduler/scripts/run_remote.py`，本机、preston、4090 三台都可调度，节点空不空交给 scheduler，不自写排队/等待脚本）。**不要留 nohup/setsid/& 脱离进程**；提交后在本回合内轮询 scheduler 状态入口直到出结果再结束回合。每次诊断运行设 ≤20 分钟的外层预算（这是实验监督，不进 isarch 参数），目的是取统计，不是跑完。
- 不加 isarch 内部的执行次数/时间限制来"解决"问题；不硬编码模型函数名到 Isla 逻辑里（诊断日志里可以打印函数名/IR 位置）。

## 要回答的问题（每条给证据和数字）
1. **分叉热点**：全符号 vs E-cfg，按 IR 函数/分叉点（pc/源位置）统计：分叉次数、产生的路径数占比。前 10 个热点是哪些 Sail 函数（PMP 检查、页表 walk 各级、特权/mstatus 判断、指令译码、PMA/CLINT 地址分类……）？
2. **合并成败**：这些分叉点里哪些被尝试合并、成功、被拒绝；拒绝原因分类（内存写/IO/未知调用/符号悲观断言/live-after 局部变量/区域无合并点/arm 不可行等）及各占比。**有多大比例的路径爆炸来自"没合并好"的分叉**，这些区域的结构是什么（为什么拒绝）？已有统计字段（attempts/ok/rejected）不够就加只读计数。
3. **合并成本**：成功合并的区域，每次尝试的 SMT 查询数、查询规模（断言数/变量数）、耗时分布；是否存在少数极贵的尝试主导总时间？前缀共享/增量求解的空间（已有 v7/v13 做了什么、没做什么）。
4. **符号维度归因**：从 E-cfg 起每次只多放开一个维度（指令字、特权级+mstatus、satp ASID/根 PPN、PMP、clint），各跑 ≤20 分钟取同一组统计，看哪个维度让路径数/合并拒绝/SMT 耗时突然变大；再与"全放开"对照，判断是单一维度主导还是组合爆炸。
5. **路径本来就多吗**：估算在这个符号域里不同终态（后态/守卫类）的下界/上界——例如若 PMP/mstatus/satp 的合法性分支本身就应产生 N 类，而实际已产生 M 条路径，M 与 N 的差距说明合并还能省多少；Sail 显式异常终态（无效特权级、无效 satp 模式等）占多少路径。
6. **结论与方案排序**：根因归入 (a)(b)(c) 哪一类或组合，给出能直接动手的通用改进清单（例如把某类区域做可合并/原语化/共享守卫表示/增量查询），按预期收益与风险排序，每条说明为什么是 Isla 通用手段。

## 交付
`result.md`：先给结论（根因归类 + 数字 + 前三个具体环节），再方法、各问题的表格/证据、改进清单排序、局限。同时把可复用事实写进 `agents/findings.md`（只追加条目，注明适用版本）。单步 30 分钟无进展停下写已有结论。
