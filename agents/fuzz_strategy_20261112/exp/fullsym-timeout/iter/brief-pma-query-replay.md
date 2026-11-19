# PMA 范围查询（range_subset）为什么要 47–117 秒：导出查询、离线重放、拆开"内部化"与"搜索"

## 目标（围绕它）
前态全符号下 LOAD/STORE 各 ≤2h 无 error/panic/未完成路径产出完整 DAG。整条 clause 运行（result.md「整条 clause 运行」）显示：PMP 64 轮已能提交（32 次），**下一个主瓶颈是 PMP 提交之后的 PMA 范围匹配真实查询**：`range_subset`（`sail-riscv/model/core/range_util.sail:22`）与 `matching_pma_bits_range`（`sail-riscv/model/sys/pma.sail:112`）。STORE 31 次 `range_subset` 累计 2046 线程秒、最大 117 秒，中位 65.6 秒；LOAD 27 次、中位 47.5 秒。仅这些已返回查询的墙钟区间并集占整个窗口约 49–55%。同时 STORE 在 226 秒触 32 GiB OOM（RSS 约 13 GiB/2 分钟线性涨）。要回答：**这些查询慢，是 Z3 内部化/位爆破慢，还是搜索慢，还是前缀里 PMP 的 63 条断言拖的？能不能不靠改模型、不靠具体化前态就压下来？**

已知（three-blockers.md A 节）：PMP=0、defer 关闭的旧基线同一位置也有 25–38 秒慢查询，所以不能全归咎于延迟作用域或 PMP 前缀。当前日志只记录耗时和位置，没有公式/结果/solver 身份/内部统计，分不开成本。

## 工作树与分支（按分支关系：由延迟作用域候选派生）
`.worktree/isla-pma-query-20261117`，分支 `fix/fullsym-pma-query-20261117`，基于 `fix/fullsym-lazy-z3-scope-20261117@96549e16`（已建好）。Isla 现有 SMT 转储设施在 `isla-lib/src/smt/dump.rs`、`smt.rs` 的 `SmtDumpRequest`/`timeout_dump_from_checkpoint`，先复用；不够再最小扩展。

## 步骤
1. **只读**：确认现有转储设施能否在"某次真实 check 返回慢（≥N 秒）时"导出该次查询的完整 SMT-LIB（含全部断言、声明、定义），以及这次 check 的 solver 身份（主/独立）。找不到就描述最小扩展点（文件:行号）。
2. **导出（实现）**：加默认关闭的诊断，按"返回耗时 ≥ 阈值（flag 或 TOML，**不用环境变量**）且源位置为……"不要写源位置特判；按耗时阈值通用导出最多 N 份到指定目录，并记录 solver 身份、断言数、展开后 AST 大小、检查前后 Z3 statistics。TDD：先写失败测试；`cargo fmt`；区域 116 项与查询去重/义务 14 项回归不变；默认行为不变。
3. **取样**：用已冻结的 LOAD/STORE 整条 clause 命令（见 `raw/whole-clause-20261117/*-task.json`，换用新二进制，其余配置不变，T32、4090、不加 --smt-timeout，**开关用 flag**），LOAD 先 3 分钟、够 3–5 份慢查询就停；STORE 同。程序限时与外限提交前写明，只在一台机器跑一次。
4. **离线重放（用 Z3 命令行或 Python z3，只重放导出的 SMT-LIB，不重跑 isarch）**，对每份导出做对照，记录墙钟与 Z3 statistics（preprocess/internalize 时间、bit-blast 子句数、SAT 冲突数等）：
   a. 原样（全部断言）；
   b. 只保留与被检查条件在**变量连通分量**内的断言（只做同分量切片，保持可满足性等价；不得删依赖）；
   c. 去掉 PMP 64 轮产生的断言子集后（仅诊断，用来量 PMP 前缀的贡献，不是修复）；
   d. 同公式在 fresh solver 里首次 check 与同 solver 再次 check（区分内部化与搜索）；
   e. 换 Z3 位向量策略/参数的一两个候选（如 `bv.solver`/`sat.*`/`smt.bv.*`，只试 2–3 个，写明参数），只做诊断。
5. **结论**：慢的主因归类（内部化/位爆破、搜索、PMP 前缀大小、公式冗余）及占比；哪些离线对照能把时间压到 ≤ 几秒；对应的**通用**在线实现方向（不得含 RISC-V/模型名/函数名/位置特判）与风险。不实施在线改动。

## 规则
- 只改 `.worktree/isla-pma-query-20261117`；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、默认行为、其它工作树。
- 不用 workaround（不具体化前态、不关 PMP/非对齐、不减条目）；防御性编程不写 fallback；新开关用 flag 或 TOML，**不用环境变量**（遵循用户 2026-11-17 要求）。
- 实验走 scheduler，在本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限；节点交给 scheduler（4090 优先，不指定 preston）。
- 定位类实验预算由小到大：30 秒/1–2 分钟起，不够 5、10 分钟；数据够判断就提前取消。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「PMA 范围查询重放」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/pma-query-20261117/；中文，先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展、RSS 撑爆、导出设施需要大改（先报告）。
- 术语：fuzzing 语境写 corpus / corpus entry。
