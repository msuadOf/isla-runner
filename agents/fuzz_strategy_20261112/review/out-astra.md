结论：建议把拟议方案作为待验证候选，暂不确定为主路线。
文献支持语义引导输入构造，也支持选择性观察 DUT；尚未证明“守卫类做臂＋模块级 line/toggle 奖励”这一组合有效。
最弱环节是类与 RTL 状态的对应关系，以及大量臂在有限预算下能否得到有意义的奖励。
优先补齐时序场景和评测对照，再决定覆盖反馈的投入。

**Q1：文献是否支持拟议设计？**

只有分项支持。MABFuzz 支持按 corpus entry 调度，ModFuzz 支持模块覆盖与跨模块依赖，CPCRFuzz 支持经过语义筛选的 RTL 路径；三者均未验证 Sail 守卫类这一划分。[E2、E11、E12]

最强反例是 Encarsia：反馈开关未改变检出的注入 bug 集合，而且作者明确指出，低层结构覆盖尚无证据能覆盖关键微架构角落。[E1]

最弱环节是“只奖励相关模块”：一次访存会牵涉翻译、缓存、异常、提交等多个部分，预设关联可能漏掉交互。模块归并应保留覆盖点身份，单个覆盖总数无法区分不同状态。**[已核实：文献结果；推断：设计风险]**

**Q2：C1–C5 核查**

- **C1：部分成立。** Encarsia 的反馈开关实验确实得到相同 bug 集合；但包括 RTL 控制寄存器覆盖和 CSR 覆盖，不能统称 RTL 结构覆盖。“更慢”主要来自与 Cascade 的比较，不能完全归因于同一生成器开启反馈。corpus／生成方式改变检出集合成立，但也不是只换 corpus 的完全隔离实验。[E1]
- **C2：基本成立，外推过度。** 等大小随机路径子集丢掉大部分优势是原文结论。不过其方法还有谓词相关变异、CR 覆盖和动态权重；移除谓词时也关闭对应变异器，不能单独证明路径选择的贡献，更不能证明模块 line/toggle 等效。[E2]
- **C3：方向成立，四篇不能合并成一种反馈。** FCovFuzz 把 FBC 换进原框架、保留其他设置，证据较强；DRVFuzz 比较的是 RTL branch/toggle，不是控制寄存器覆盖。DiveFuzz、MUGEN 同时改变输入构造和分布。各文报告的收益不能全归因于反馈；在作者发现的 bug 集合上比较也有选择偏差。[E3–E6]
- **C4：成立，但“不用覆盖”不等于无引导。** SimFuzz 利用历史失败输入及相似性，Cascade 利用 ISS 状态构造程序。它们证明覆盖反馈并非必要条件，不证明反馈普遍无用。[E7、E8]
- **C5：必须改写。** ISA 反馈难以区分替换策略、队列占用等内部状态；但这些状态造成架构结果错误时，差分仍可能检出。架构上无表现的问题属于判定机制盲区，增加 RTL 覆盖也不会自动解决。FCovFuzz 还承认数值抽象可能漏掉特定序列。[E1、E3、E4]

**[已核实：上述原文内容；推断：因果与迁移边界]**

**Q3：守卫类与 FBC、SDModel、SCP 的区别**

| 对象 | 实际划分的东西 |
|---|---|
| 守卫类 | Sail 模型分支条件组合；依赖模型、配置及分支保留方式 |
| FBC | 人工定义的指令行为特征组合，例如对齐、地址类型、异常 |
| SDModel | 操作数与架构环境满足的敏感谓词；反馈还保留相邻指令的有序转换 |
| SCP | 具体 DUT 的 FIRRTL 路径，经语义信号字典和谓词筛选后动态观测 |

能迁移的是“用语义组织输入、提高边界情况出现率”。不能迁移的是覆盖分母、检错加速比，以及“一个类代表一种 DUT 状态”。同一守卫类可以对应不同 TLB 历史；不同守卫类也可能经过相同硬件逻辑。[E2–E4] **[已核实：论文定义；推断：守卫类对应关系]**

**Q4：三臂评价是否足够？**

足够做初步消融，不满足完整可比性要求。[E9、E10]

首先，若初始 corpus 已覆盖全部守卫类，“语义类新增量”会立即饱和。必须明确反馈究竟是类、取值桶还是类间转换，并统一各组可用的变异器。

还需：相同 DUT 版本、配置、判定机制、资源和墙钟预算；计入生成、启动及覆盖处理成本；用独立覆盖指标评价；报告重复实验分布、成功率及未检出情况。建议先做 10 次独立重复，再依据不确定性调整，这是建议而非 SoK 规定。

已知 bug 必须有故障／修复版本验证，并按根因去重；历史 bug 不一定存在于当前提交。增加留出的真实 bug 和可复现注入 bug。若声称优于现有验证方法，还需成熟受约束随机验证基线。**[已核实：SoK 要求；推断：实验建议]**

**Q5：更好的第三条路，如何排序？**

1. **语义约束下生成多指令场景，记录有序语义转换。** 优先补足单指令类别不能表达的状态历史；DRVFuzz 的转换消融提供支持。[E4]
2. **历史 bug 邻域作为补充 corpus。** SimFuzz 支持其价值，但用于开发的 bug 与最终评价集必须分开。[E7]
3. **HPM 计数器作为廉价辅助反馈。** ARCuS 提出这一方向；计数不能唯一确定内部状态，当前材料未提供其优于上述方法的直接对照。[E10]

注入 bug 应作为评价工具单独推进，不属于另一种运行时反馈；同时保留真实 bug，避免只擅长检出注入方式产生的错误。[E9] **[已核实：方法来源；推断：排序；未读到：HPM 优势实证]**

**Q6：XiangShan 访存/MMU 最可能卡在哪里？**

按 brief 的 3–4 秒／例，单执行槽每小时约 900–1200 例；1359 类各试一次就需约 68–91 分钟，尚未计其他成本。细分更多取值桶会进一步稀释反馈。

更大的失败模式是输入到不了目标状态：若每例只有孤立访存，即使遍历页表条件，也难覆盖 TLB 历史、失效与访存交错、并发 PTW、重放和队列压力。Encarsia 的队列角落案例支持这种担忧。[E1]

此外，启动代码可能主导覆盖；共享覆盖点让各臂奖励相互影响；已知失败导致提前退出也可能遮住后续问题。应先确认目标指令实际执行范围及计量窗口。当前覆盖构建和额外开销仍未核实。**[推断；未读到：当前 emu 覆盖实测]**

以下为原文证据表。文件均位于 `agents/fuzz_strategy_20261112/papers/text/`；已用 grep 定位并阅读相关上下文。

| 编号 | 文件名 | 原文短句 |
|---|---|---|
| E1 | `2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt` | “detecting exactly the same set of bugs”；“None of the three fuzzers under study detected these bugs.” |
| E2 | `2026_CPCRFuzz_Adaptive_Security-Critical_Path_and_Control-Register_Guided_Fuzzing_for_Processor_Vulnerability_Detection.txt` | “on which paths are prioritized, not just on adding feedback”；“disable only the mutation operators uniquely tied to that predicate” |
| E3 | `2026_FCovFuzz_Enhancing_Processor_Fuzzing_via_Functional-Behavioral_Coverage_Guidance.txt` | “the remaining framework settings are kept unchanged”；“bugs triggered only by highly specific numerical sequences may be less directly captured” |
| E4 | `2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt` | “preserving the ordering relation between consecutive data-sensitive modes”；“predictor update, replacement heuristics” |
| E5 | `2025_DiveFuzz_Enhancing_CPU_Fuzzing_via_Diverse_Instruction_Construction.txt` | “leverages feedback from the diversity of write-back data”；“using coverage to assess final test effectiveness” |
| E6 | `2026_MUGEN_State-aware_CPU_fuzzing_via_mutation-integrated_instruction_generation.txt` | “cross-seed correction from retired traces”；“Sail RISC-V formal specification” |
| E7 | `2026_SimFuzz_Similarity-guided_Block-level_Mutation_for_RISC-V_Processor_Fuzzing_Published.txt` | “historical bug-triggering inputs”；“without relying on coverage feedback” |
| E8 | `2024_Cascade_CPU_Fuzzing_via_Intricate_Program_Generation.txt` | “uses ISS feedback to entangle data and control flow” |
| E9 | `2026_SoK_You_Find_What_You_Seek_Rethinking_Oracles_Guidance_and_Input_Generation_in_Hardware_Fuzzing.txt` | “change one choice at a time”；“distributions from repeated trials”；“combine documented real bugs with reproducible injected bugs” |
| E10 | `2026_SoK_ARCUS_On_the_Efficiency_and_Efficacy_of_Hardware_Fuzzing.txt` | “hardware performance counters, cache miss patterns”；“bug-detection latency, number of tests generated, and resource utilization” |
| E11 | `2026_ModFuzz_Adaptive_Module-Level_Fuzzing_of_Processors.txt` | “state coverage of processor control registers”；“Inter-Module Dependency Matrix” |
| E12 | `2024_MABFuzz_Multi-Armed_Bandit_Algorithms_for_Fuzzing_Processors.txt` | “Each individual arm”；“corresponds to a different seed”；“the reward … changes with time” |

**还漏掉的关键问题**

1. 所需的微架构状态，现有输入载体能否实际构造？
2. 形态 B 跨类后，奖励归原类还是目标类？
3. 没有新增覆盖但包含新时序组合的变异体，是否会被过早淘汰？
4. 已知 bug 的过滤是否会一起排除未知 bug？
5. 新颖性边界需纳入 MUGEN 的 Sail 分类，以及 MABFuzz、ModFuzz；目前不能把“Sail＋调度”本身当作空白。
