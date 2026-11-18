# 只读评估：两个较大结构方案的可行性（读代码，不跑实验）

只读咨询：不改任何文件（除新建本报告）、不跑 cargo/isarch、不提交 scheduler 任务。预计 1 小时内。

## 背景
目标：全符号 LOAD/STORE 经 Isla isarch path-merge 在 ≤2h 内完成，无 error/panic/未完成路径。pmpCheck 是 foreach 64 轮循环，每轮读 pmpaddr(i)、pmpaddr(i-1)、pmpcfg_n[i]，调用 pmpMatchAddr（NoMatch 继续，PartialMatch/Match 提前返回）。一个 clause 调用 pmpCheck 1–18 次。离线核实：循环内查询随轮数变慢来自累积的路径条件/前提（共享 addr 耦合），不是目标表达式变长。已有微优化（见证求值、前缀固化、局部补全、rlimit）都没压平增长。defer 区域内零查询已能展开到 64 轮，出口检查另有处理（正在做常量假断言死臂修正，不在本任务内）。
必读：/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/fable-advice-3.md（尤其 C1/C3）、/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-advice-3.txt（尤其 C 节 C1/C2/C3）、iter/result.md 与 iter/status.md 最近章节。

## 要评估的两个方案
**方案 F（Fable C1：迭代独立执行）**：若循环体无寄存器写、无内存写、跨轮活跃变量只有具体归纳下标，则第 j 轮在"仅入口路径条件"下执行，得到（本轮出口条件，本轮出口值），最后按优先级用二叉树/ite 链组合。每轮查询大小恒定。
**方案 C（Carbon C1：纯函数摘要跨调用复用）**：IR 层通用静态纯度检查（不写内存、不写全局寄存器，只读固定寄存器与实参）；首次调用用新鲜形参在干净子 Solver 求出摘要，同一 clause 内后续调用（读寄存器 SSA 版本未变）把实参代换进摘要，不重跑。

## 对每个方案回答（给文件:行号依据，区分"代码依据"和"推断"）
1. **现有代码里相关基础设施**：区域合并（isla-lib/src/executor/region_merge.rs）、事务/保存点（isla-lib/src/smt/transaction.rs）、读集/写集与合并记录（merge_record）、函数缓存、defer/滚动前沿等，哪些可复用，哪些缺失。
2. **通用判据能否做到**：循环携带依赖/纯度判定需要哪些 IR 信息？能否在 IR 层不含任何 RISC-V/模型名、位置特判地实现？pmpCheck 在真实 IR 里是否满足（读 sail-riscv 生成的 IR 或 Sail 源码，注意 pmpReadAddrReg、pmpcfg_n 读取、断言、提前 return、sys_* 常量）。
3. **语义保持风险**：少带路径条件/换新鲜符号后，多保留的死臂会触发哪些断言/异常/读集记录差异；与普通模式逐路径等价的条件是什么；断言义务如何处理（注意：常量假断言按死臂+完整守卫 ¬g，不能写成无条件约束）。
4. **对下游的影响**：生成的 64 层条件返回值/二叉树对下游每次非延迟查询的成本；跨调用代换对 18 次调用的收益是否被前提差异（pte_pa 是复杂表达式、solver 累积状态）抵消。
5. **工作量与风险**：改哪些文件、大致改动量（行数量级）、最大的 2–3 个技术风险、最小可验证原型是什么（例如离线构造一个只含 pmpCheck 的合成 IR、或对已有 dump 做离线回放）。
6. **与现有 defer 候选的关系**：能叠加、互斥、还是取代。
7. **结论**：每个方案给"可行/有条件可行/不可行"和理由，并按"期望收益/成本"排序；明确哪个值得做最小原型，及原型的停止判据。不要只写"可行"，要指出已经读到的代码阻碍。

## 规则
中文；先结论后证据；未核实的标"未验证"；不使用 workaround 的前提保持（不具体化前态、不关 PMP/非对齐、不减条目、不改 Sail 模型、Isla 保持模型无关）；不要过度分析，抓主要阻碍。报告写到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/structural-feasibility.md（新文件）；不留脱离进程。
