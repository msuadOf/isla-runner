# 实现并试验：不开 SMT 求解（不做 check）生成 DAG，看效果

## 目标与原因（用户 2026-11-17 决定）
用户想法：Sail-RISC-V 是硬件模型，循环有界，符号执行可以不用 Z3 求解：遇到分支就 fork，汇合就 merge，只构造 DAG。要加一个全局开关（TOML 配置或 CLI flag，**不用环境变量**），开启后**不做任何 SMT 求解（不调用 check）**，生成 DAG，然后看效果（速度、内存、DAG 大小、能走多远）。这是围绕"前态全符号下 LOAD/STORE 各 ≤2h 产出完整 DAG"的实验，不是最终方案：不做可行性检查会留下不可行路径，必需的安全性判断（get_X 索引范围、split_misaligned 窄化）也无法由求解器回答，所以本实验的产物是**"未认证"的候选 DAG**，要明确标记，不得当作验收结果。

依据（必读）：[angr-solverfree-eval.md](angr-solverfree-eval.md)（A–E；尤其 C 节逐类用途、D 节最小实验设计）、[three-blockers.md](three-blockers.md)、result.md「整条 clause 运行」「STORE 64GiB 整条运行（本机）」「PMA 范围查询重放」（若已写）。

## 分两阶段（严格按序，每阶段先出数据）
### 阶段 1：两个独立的通用开关（单变量对照）
a. **关闭分支可行性检查**：符号分支两臂都视为可行（`isla-lib/src/executor.rs:2162–2179`、`executor/region_merge.rs:133–148`、`smt/dedup.rs:39–64` 等），完整守卫照常保留，不登记成"已证 SAT"。
b. **关闭可选布尔恒值证明**：`primop.rs:143–178`、`smt.rs:3007–3023,3032–3035` 一类可选证明直接返回"未证明"，保留原符号表达式；**必需的 General/RangeProof 不在此开关范围**（保持现行契约：defer 下被拒则回退）。
每个开关默认关闭、默认行为不变。TDD：先写失败测试（合成 IR），`cargo fmt`，区域套件（116 项）与查询去重/义务套件（14 项）不退化。
小实验（走 scheduler）：用冻结整条 clause 运行配置（`raw/whole-clause-20261117/` 任务 JSON 作模板，程序换成本工作树新构建二进制并说明构建方式；T32、defer、见证快路、lazy scope、诊断全开、`--memory-stats`），LOAD 与 STORE 各：基线 / 仅 a / 仅 b / a+b，同二进制同 `-T 32`，**30 秒起步**（外限只比程序限时多收尾），数据不够 1–2 分钟，再不够 5 分钟；记录 `range_subset` 等已返回查询数与耗时、PMP 64 轮提交次数、终态数、RSS 曲线、已结束根区域结果分布。节点：本机 `public-Super-Server`（物理内存 247 GiB，内存上限 64 GiB 的 scope 写法见 `raw/store-64g-20261117/local-launch-7200-64g-v2.sh`；4090 只有 62 GiB），一台机器只跑一次，不指定 preston。

### 阶段 2：全局"无 SMT"模式（flag/TOML 一个开关）
开启后：不调用任何 check（分支可行性、可选证明、区域臂/出口检查、乐观断言的可满足性查询、见证复用外的真实查询）。
- 乐观断言：只把成功条件加入路径条件（语义上"输入前提"），常量 false 仍走已有死臂/AssertionFailure 路径；符号断言的失败臂不做可行性判断，按现行 defer 的"义务"登记但**不验证**，计数。
- 必需的 General/RangeProof 查询（get_X 的 `<32`、split_misaligned 的窄化等）：先尝试廉价的结构化推理（常量折叠、已知位/范围传播，通用实现，**不得按函数名/源码位置特判**）；仍无法证明的，**按"假定安全"继续，但计数并标记该路径为未认证**（`assumed_safe_checks`），不得悄悄当作已证明；对宿主必须取具体值的操作（例如动态长度具体化 `executor.rs:2996–3118` 的 Monomorphize）无法继续时，该路径作为"无法在无 SMT 下继续"终止并计数，原因分类输出。
- 终态与 DAG：不可行路径会进入候选 DAG；在报告里给出已有的粗估办法（例如事后用 Z3 对随机抽样的 N 条终态路径做可满足性检查，估不可行比例；这是离线抽查，用已有缓存读回，不在主流程里开 SMT）。
- 产物明确标记 `uncertified`，路径缓存 manifest 里不得写成 complete；不要为它改动完整性判据。

实验：同阶段 1 的配置与预算阶梯，LOAD 与 STORE 各跑：基线 vs 全局无 SMT，30 秒起步→1–2 分钟→5 分钟→10 分钟（数据够判断就停，不预先拉长）；若在 10 分钟内达到"有终态产出"，再用一次 30–60 分钟档看收敛与内存；只有出现可信的完整收敛趋势才升到 2 小时。每档报告：终态数/分钟、已结束根区域分布、`assumed_safe_checks` 与"无法继续"计数及原因（带 Sail 源码行号）、RSS 曲线与斜率、path cache 大小/DAG 节点数估计、与基线对照。内存保护沿用 64 GiB scope（本机）。

## 工作树与规则
- 工作树 `.worktree/isla-no-smt-20261117`，分支 `fix/fullsym-no-smt-20261117`，基于 `fix/fullsym-lazy-z3-scope-20261117@96549e16`（已建好；与 `fix/fullsym-no-budget-20261117`（步数预算 -1）是兄弟分支，后者完成后可合并进来，本任务不依赖它；若实验遇到 pt_walk 步数预算问题，在报告里记录，不要自己改预算逻辑）。
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 通用：Isla 代码不得含 RISC-V/模型名/函数名/位置特判；防御性编程，不写 fallback（"假定安全"是显式计数标记的实验选项，不是静默回退）；新开关用 flag/TOML，**不用环境变量**；不加无用下划线变量。
- 长任务走 scheduler，在本回合内轮询到出结果并写完报告才结束回合；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限；实验只在一台机器跑一次。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「无 SMT 生成 DAG」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/no-smt-20261117/；中文，先结论后证据，写清未验证项。
- 停止判据：阶段 1 无任何改善且阶段 2 明显依赖 check 无法继续（写原因）；RSS 撑爆；单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
