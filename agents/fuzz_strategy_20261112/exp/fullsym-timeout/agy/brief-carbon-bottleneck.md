# 简报：LOAD 长根瓶颈的现象梳理，请设计可做的算法优化

你的任务：读下面的现象和证据，对照源码，找出值得做的算法层优化，写成设计文档。**不要先入为主地采信任何“解法”**，以源码和你自己跑的小实验为准。

## 被卡住的负载
目标：前态全符号的 RISC-V LOAD 指令（RV64D，Sail 模型编译成 IR）用 Isla `isarch` 的路径合并符号执行，生成完整的 DAG，在 2 小时内完成，不出错，不加探索限制（步数、嵌套、片段、fork、深度都不限）。LOAD 有几十个“根”（顶层待合并的调用点），根之间独立，已用 64 线程并行。**卡住的是少数长根内部**：例如 `vmem_read_addr@149`，约 5100 秒一个，进入时刻约第 1000–1333 秒。

## 已测到的现象
1. 长根里原生 Z3 `check`（真正求解）为 0 次；CPU 时间中 libz3 占 78–84%，其中 `Z3_simplify`、`Z3_substitute` 为主。（见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-z3-simplify-callers.md`）
2. `Z3_simplify`/`Z3_substitute` 的调用方：`Rewrites::narrow`、`excludes_branch_candidate`、`Rewrites::simplified`、`AnchorProjection::project_assertion`、`structural_bool`（同一报告里有调用栈占比）。
3. 路径合并的汇合结果是 `ite` 表达式；页表遍历里后一层的地址依赖前一层读出的值（`pte1 → pte2 → pte3`），形成长依赖链，表达式随推进变大，同一子表达式被反复化简、代入。
4. 长度类符号（`zeros(n)`、`ones(n)`、`zero_extend`、移位）在多个候选长度下，现行做法是在每个消费者原语处求有限域并逐候选分叉，后经过汇合重新合并。用户已另开 SymBits 路线（定长容量加符号长度）在试，见 `agy/carbon-fixedwidth-1.md`。
5. 已合入的优化（缺省开）：符号标量统一入口、循环折叠（P-F）；已合入缺省关：阶段 2（定长汇合）、阶段 3（增量选择 DAG、按依赖切片查询）、阶段 4（嵌套并行）。有限域直接求值已开（LOAD 上 +1.45%）。这些在 600 秒窗口里没有明显加速，对 2300–3300 秒后段的影响没有数据。
6. P-G（嵌套臂并行）：B 臂正文中位仅约 11 ms，无多少可并行的工作；长根是单臂内部串行推演。
7. 现有的无 SMT 模式仍用 Z3 AST 构造与化简，不省这类开销；用户另有一场对照实验在跑，你不需要研究关 SMT。

## 需要专门回答的一个问题
`Z3_simplify`／`Z3_substitute` 的每次调用，输入与上一次推进时的输入有多少重叠？对同一份定义或断言，推进一步后是“全部重做”还是“只处理新增部分”？请用实验量化（相同输入重复次数、新增部分占比、结果能否复用），并判断哪些调用点可以做成增量更新（保存上一轮结果，只处理差量），哪些不能及原因。

## 你可以做的
- 读代码定位：上述调用方在每次推进时重复做什么、哪些结果可以缓存、哪些重复可以增量化、哪些化简可由数据结构（如哈希化、结构共享、定义的版本化、改写规则的短路）省掉。重点文件：`isla/isla-lib/src/smt/rewrite.rs`、`smt/finite_domain/*`、`smt/no_smt.rs`（`structural_bool`）、`smt/dependencies.rs`、`smt/coi.rs`、`executor/region_merge/*`、`smt.rs`。
- 阅读既有记录：`agents/findings.md`、`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/` 里的 `result-*.md`。注意旧结论要对照当前源码再用。
- 可以做**短实验**（每次 ≤ 2 分钟，定位问题时先 30 秒）：在 `.worktree/isla-carbon-bottleneck-20261124`（分支 `perf/carbon-bottleneck-20261124`，基于 isarch，可编辑可构建）里加临时计数/计时，用冻结 RV64D IR 与 `scenario-B-retry.toml`（命令见 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py`）、`-T 32` 跑 LOAD 看某类化简的次数、重复率、表达式大小随推进的变化。只改该工作树，不动其他任何目录；构建用 `CARGO_TARGET_DIR` 放 `/data1`；官方 Z3 在 `LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`。本机有其他任务在跑，不要同时占满核，探针 `-T 32`，每场都写明外限。

## 交付
`agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-bottleneck-1.md`（中文，先结论后细节）：
1. 瓶颈机理：你用源码和实验验证后的解释（与上面现象对照，指出哪些是证据、哪些是你的推断）。
2. 候选优化清单（3–6 项），每项写：想法、对应源码位置（文件:行号）、预计省多少（来自实验数据或估算依据）、风险与正确性不变量、实现范围、验证方法。按“预期收益/代价”排序。
3. 你做过的实验：命令、窗口长度、数据。
4. 不推荐的方向及原因。
不要改产品源码做最终实现；实现由 Codex 完成。不要 git 提交。
