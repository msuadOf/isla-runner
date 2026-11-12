### 核心结论与子 Agent 协作说明

现有 16000 个 mutant 只撞出 `R-XS-001`，根本卡点不在判定器（每秒数百例），而在**“每例 3.5 秒冷启动 + 单指令空微架构 + 仅跑标量 `ld/sd` + 异常路径漏验 `mcause/mtval`/内存 + Z3 零值掩盖”**。破局方向是用我们独有的**序列化符号 DAG 与毫秒级快档 judge** 在生成端直接合成跨指令微架构冒险和可观测传播样本，同时挖出香山源码里已编译就绪却未启用的**私有控制 CSR、4 事件同拍硬件 `AND` 计数器与批跑/快照能力**。

**子 Agent 协作与核验**：本次并行启用 5 个 `argon`（`gemini-4-argon-high`）只读子 agent——`repo-arch` 梳理 [`fuzz-architecture.md`](file:///data1/baiyifan/workplace/isla-runner/isla/agents/path_merge_call_support/fuzz-architecture.md) 与历史漏检根因（[`report.md`](file:///data1/baiyifan/workplace/isla-runner/agents/memory_github_xref/report.md)）；`xs-rtl-probe` 深挖 `difftest-xiangshan` 源码开关、自定义 CSR、HPM 硬件电路及 T1 已跑通的 284 个 clause（[`progress.json`](file:///data1/baiyifan/workplace/isla-runner/.worktree/integration-run-20261110/progress.json)）；`papers-formal-symb`（18 篇）、`papers-mut-gen`（22 篇）、`papers-feedback-sched`（29 篇）全量通读 69 篇论文纯文本。关键引文与源码均经主 agent 用 `grep`/`sed` 二次复核（例如核实区分了 `PROFUZZ` 原文的 RTL stuck-at ATPG 与下文原创的 Sail 后态布尔差分）。

**维度覆盖索引**：突破现有限制（点子 1、2、3、5、6、9、11）；含 DUT 侧反馈并接类目录（点子 4、7）；纯靠 Sail/求解器无需任何 DUT 反馈（点子 1、3、8、10）。

---

### 按预期价值排序的 11 个可落地点子

#### 1. 跨单指令符号 DAG 的微架构冒险拼接 + 单 ELF 多槽批跑 `[突破限制][无DUT反馈]`
- **是什么与例子**：实测 `emu` 单例 2328 周期中 95% 花在冷启动与冷 ICache；直接取两份已导出的单指令 SMT-LIB DAG（[`SamplePath::export_dag`](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_dag.rs#L34-L172)），在 Z3 中追加跨步微架构冒险谓词（部分字节重叠、同 Cache 行不同页、共享 L1 PTE 换 L0 叶 PTE）毫秒级解出 2–4 指令序列，再把 32 组独立序列装进同一自检 ELF（经 `emu -i -` 内存流喂入，`mepc += 4` 陷阱续跑）。例：拼 Sv39 `sd x5, 0xffc(x1)`（跨页半写异常或写 `D=1` 页）与 `lw x6, 0xffe(x1)`（2 字节部分重叠读），预期检出 StoreQueue 部分转发与缺页交织读出脏数据或残留异常（如 `#6669`、`#6540`），同时单 mutant 耗时从 3.5 秒压至约 0.1 秒。
- **利用的独有能力**：序列化 DAG 的符号访存地址/字节数/活动条件、快档 judge 逐访问精确真值（无需多指令符号执行）。
- **灵感来源**：原创 + [`2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt) + [`2026_GoldenFuzz_Generative_Golden_Reference_Hardware_Fuzzing_Published.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_GoldenFuzz_Generative_Golden_Reference_Hardware_Fuzzing_Published.txt)。**[有论文证据：双指令转移检错与参考模型预筛；原创推断：用单指令 SMT DAG 离线拼接冒险；需先验证的前提：单 ELF 32 槽页表与 CSR 隔离干净]**。
- **最小实验**：拼 512 组 `STORE↔LOAD` 序列装入 16 个批跑 ELF（仅 **16 次** `emu` 启动，墙钟 <2 分钟）。有用标准：等效吞吐提升 `≥15×`，自动复现 `#6669`，且 100 组已知一致序列假阳性 `=0`。
- **风险与失败方式**：前序写操作若触碰后序 PTE（违反不变式 1）或槽间漏清 `fflags`/`vstart` 会产生假分歧；拼接时须加地址不相交约束并在槽头复位状态 CSR。

#### 2. 香山私有控制 CSR 蜕变自差分与软件拥塞器 `[突破限制]`
- **是什么与例子**：源码核实香山内置 7 个可写私有 CSR（[`CSRCustom.scala`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/CSRCustom.scala#L101-L132)），且 [`skip_one`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/difftest/checkers/instructions.cpp#L154-L159) 自动对 NEMU 跳过该写操作不报错；无需改 RTL，在同一 ELF 里把同一 mutant 按“极端保守态”与“极端激进拥塞态”各跑一遍做四方蜕变裁决（`Sail == NEMU == XS保守 == XS激进`）。例：对 `lui+fld` 或跨页 `sd+ld` 序列，第 1 遍设 `slvpredctl.NO_SPEC_LOAD=1`、`srnctl.FUSION_ENABLE=0`、`smblockctl.SBUFFER_THRESHOLD=7`；第 2 遍改设 `LVPRED_DISABLE=1`（强迫激进投机访存）、`FUSION_ENABLE=1`、`SBUFFER_THRESHOLD=1`（逼迫 StoreBuffer 频繁刷写）并开启 `HD_MISALIGN_LD/ST_ENABLE=1`；预期保守态与 Sail 一致，激进态暴露指令融合错写 `mtval`（`#4129`）、`MisalignBuffer` 丢字节（`#5279`）或回滚漏唤醒，且不怕 NEMU 共错。
- **利用的独有能力**：Sail 给出两侧配置（含开/关硬件非对齐）的精确真值，充当平局决胜裁判。
- **灵感来源**：[`2021_Effective_Processor_Verification_with_Logic_Fuzzer_Enhanced_Co-simulation.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2021_Effective_Processor_Verification_with_Logic_Fuzzer_Enhanced_Co-simulation.txt)（Congestor 反压）+ [`2026_SoK_ARCUS_On_the_Efficiency_and_Efficacy_of_Hardware_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SoK_ARCUS_On_the_Efficiency_and_Efficacy_of_Hardware_Fuzzing.txt)（ScamV2 观测等价）。**[有论文证据：非功能反压能逼出乱序核深层 bug；原创推断：用香山 `0x5C2–0x5C4` 私有 CSR 零重编实现软件拥塞器与蜕变自差分]**。
- **最小实验**：取 **300 例** 双指令访存/浮点样本在单 ELF 双模重放（批跑约 20 次启动，或单跑 **600 例** `emu`）。有用标准：激进态下 `stld_rollback`/`sbuffer_flush` 计数提升 `≥5×`，检出至少 1 例双模不一致或 `HD_MISALIGN` 专属分歧。
- **风险与失败方式**：误拨改变架构语义的位（如关一致性检查）会造假阳性；须锁定单核等价位并用已知好样本做零误报校验。

#### 3. Sail 后态 DAG 布尔差分“可观测传播”与子编码正交补全 `[突破限制][无DUT反馈]`
- **是什么与例子**：守卫类只保证“激活分支”，不保证“硬件算错能传到输出”——如 `#6486` 因 Z3 默认给全 0 向量掩盖了选错 `v8/v10`，`#6475` 因 [`exec.rs`](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs#L889-L902) 在 Retire 路径不枚举同守卫类的子编码而漏掉 `nf=3`。我们在导出初始 `corpus` 与形态 A 变异时，对路径 DAG 的 `state.post` 施加**布尔差分传播约束**：要求活跃源寄存器/lane/PTE 层级取值互异且非零，对 DAG 内折叠的 `ite` 条件 $c$ 显式求 `Post(c=1) ≠ Post(c=0)` 双见证，并对未受守卫约束的有限子域（`nf`、`eew`、`aq/rl`、`rm`）做正交补全。例：在 `VSSEGTYPE` Retire 类强制补 `vsseg3e32.v` 且令各段源寄存器填互异非零签名；在单精度浮点类强制求破损 NaN-boxing（`0x00000000_3f800000`）与合法 boxing 双解；预期直接命中 `#6475`、`#6486` 类选源错。
- **利用的独有能力**：唯有我们的序列化 DAG 拥有符号后态公式 `state.post`/`state.memory`，能直接让 Z3 解 `Post(A) ≠ Post(B)`。
- **灵感来源**：[`2025_PROFUZZ_Intelligent_Graybox_Fuzzing_via_ATPG-Guided_Seed_Generation_and_Submodule_Analysis.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_PROFUZZ_Intelligent_Graybox_Fuzzing_via_ATPG-Guided_Seed_Generation_and_Submodule_Analysis.txt) + [`2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt)（63% bug 为信号混用）+ [`2026_TargetFuzz_Enabling_Directed_Graybox_Fuzzing_via_SAT-Guided_Seed_Generation.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_TargetFuzz_Enabling_Directed_Graybox_Fuzzing_via_SAT-Guided_Seed_Generation.txt)。**[有论文证据：信号混用需传播约束才可观测；原创推断：在 Sail 符号后态 DAG 上直接求布尔差分]**。
- **最小实验**：在 `VMTYPE`/`AMO`/`F_BIN_RM_TYPE_S`/`Sv39 STORE` 各取 100 类，对比默认 `class_cap=1`（**400 例** `emu`）与传播增强组（**400 例** `emu`）。有用标准：非零互异写回率从 `<30%` 升至 `>95%`，折叠 `ite` 双臂覆盖达 `100%`，检出分歧数高于默认组。
- **风险与失败方式**：部分子表达式在当前路径下恒被掩码抹平导致差分 `UNSAT`；超时或 `UNSAT` 时自动回退保留普通可满足解。

#### 4. 硬件 4 事件同拍 `AND` 计数器 + 规范守卫特征上下文赌博机 `[DUT侧反馈]`
- **是什么与例子**：源码核实香山 [`HPerfCounter`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/utility/src/main/scala/utility/HardwarePerfMonitor.scala#L46-L75) 支持单寄存器将 4 个硬件事件做**同拍布尔 `AND`（`optype=1`）**，且置 `MINH=1`（bit 62）可彻底剔除 M 态引导与 trap handler 计数噪声。**与类目录接法**：绝不把 5000 个守卫类当独立臂，而是直接读取 `PathIndex` 中每个类的**规范守卫向量低维投影 $\phi(c)$**（约 30 维：PTW 层数、叶权限、`A/D=0`、`SUM/MXR`、跨页）拼上序列动作特征 $\psi(a)$，用 **LinUCB 上下文赌博机**共享权重学习哪些“语义特征 × 前缀动作”能触发稀有同拍并发竞态，触发新并发组合的 mutant 晋升为新 `corpus entry`。例：配 `mhpmevent19` 为 `MINH=1` 且 `tlbllptw_inblock & rob_flush_pipe_num`（PTW 阻塞与 ROB 冲刷同拍发生）；一旦某条异常前缀加跨页读使计数 `>0`，LinUCB 立即在全部 5000 类中拉高带“深层 PTW + 冲刷”守卫位组合的抽样概率。
- **利用的独有能力**：`PathIndex` 的规范守卫向量天然提供跨类共享的语义特征坐标，形态 A/B 可对高分目标类 100% 精确按需求解。
- **灵感来源**：[`2026_ReFuzz_Reusing_Tests_for_Processor_Fuzzing_with_Contextual_Bandits_Published.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_ReFuzz_Reusing_Tests_for_Processor_Fuzzing_with_Contextual_Bandits_Published.txt) + [`2025_RISCover_Automatic_Discovery_of_User-exploitable_Architectural_Security_Vulnerabilities_in_Closed-Source_RISC-V_CPUs.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_RISCover_Automatic_Discovery_of_User-exploitable_Architectural_Security_Vulnerabilities_in_Closed-Source_RISC-V_CPUs.txt)。**[有论文证据：Contextual Bandit 跨测试泛化与 HPM 观测；原创推断：用香山硬件同拍 `AND` + `MINH=1` 配守卫向量消除冷启动与 toggle 噪声；需先验证的前提：所选复合事件非恒零]**。
- **最小实验**：配 6 组同拍 `AND` + 单事件保底桶，等墙钟跑 LinUCB 组 **500 例** vs 均匀随机组 **500 例** `emu`。有用标准：空载荷计数必为 `0`；LinUCB 组触发的稀有并发事件种类与总次数比随机组高 `≥2×`。
- **风险与失败方式**：若 4 事件 `AND` 过严全为 0 会退化为随机探索；须同时保留两事件 `AND` 与单事件 `replay_nuke` 计数做平滑梯度。

#### 5. 异常路径全状态精确裁决 + “投机阴影 / 背靠背双故障”外壳 `[突破限制][无DUT反馈]`
- **是什么与例子**：现行回放异常路径只验 `mepc`，不验 Sail 给出的 `mcause`、`mtval`/`stval` 与“故障不得偷写内存”（[`report.md`](file:///data1/baiyifan/workplace/isla-runner/agents/memory_github_xref/report.md#L28)），而 NEMU 常与 DUT 犯同类异常错。我们补齐 [`ThreeWayOracle`](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/oracle.rs) 的异常全字段+内存零副作用裁决，并给 mutant 套上两类污染外壳：① **投机阴影槽**：在必跳转 `beq x0, x0, +8` 紧后方塞入缺页访存、非法指令或 `vstart>=vl` 向量指令；② **背靠背双故障**：缺页/错位访存紧接越界 `jalr`（`#4388`）或二次缺页 `fsd`（`#6540`）。例：必跳分支阴影槽放 `vsseg4e32.v`（`vstart>=vl`），目标处放跨页错位 `fld`；预期抓出投机占死队列（`NC-1`）、故障偷写内存（`NC-2`）及 `mtval` 错写（`SimFuzz` B16、`NC-3`）。
- **利用的独有能力**：Isla/Sail 对任意异常路径给出规范级精确 `mcause`/`mtval` 与内存不变证明。
- **灵感来源**：[`2021_Effective_Processor_Verification_with_Logic_Fuzzer_Enhanced_Co-simulation.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2021_Effective_Processor_Verification_with_Logic_Fuzzer_Enhanced_Co-simulation.txt)（误预测路径施压）+ [`2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt) + [`2026_SimFuzz_Similarity-guided_Block-level_Mutation_for_RISC-V_Processor_Fuzzing_Published.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SimFuzz_Similarity-guided_Block-level_Mutation_for_RISC-V_Processor_Fuzzing_Published.txt)。**[有论文证据：投机阴影与背靠背双故障高频击穿 ROB 重定向与异常 CSR 逻辑]**。
- **最小实验**：升级 handler 后合成 **500 例** 投机阴影与双异常样本上 `emu`。有用标准：3 个人造 `mtval`/偷写内存负对照检出率 `100%`，真实样本检出 `≥1` 例原 handler 漏放的异常/死锁分歧。
- **风险与失败方式**：个别复合异常优先级在规范中属实现自由；需只对规范明文允许的优先级分歧建窄规则，防止误报刷屏。

#### 6. 解锁 T1 现成 284 个 Clause：跨扩展（RVV/FP/AMO）+ 真 `mret` 降权 + 符号 Locked PMP `[突破限制]`
- **是什么与例子**：源码核实底层 [`PathMutator`](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_mutation.rs#L142-L184) 与 [`FastFacts`](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_fast.rs) 完全指令族无关，T1 已跑通 284 个 clause（含全部 `AMO`/`LOADRES`/`STORECON`、44 个标量 FP、66 个 RVV 含 `VMTYPE`/`VXSG`），仅被 [`paging_replay.py`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/paging_replay.py#L60-L88) 的 `ld/sd` 硬编码挡住！直接复用 [`pipeline.py`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/pipeline.py#L130-L260) 现成通用模板接通全指令族，同时改用真 `mret/sret` 降权（测 ITLB `X=1,R=0` 纯执行页）并放开 1–2 个符号化 locked PMP（NAPOT/NA4）。例：在 locked PMP 拒绝 `0x80600000` 下跑 `VMTYPE` 跨页向量存储 `0x805ffff8`（前两元素合法、后两元素撞 PMP），或 `lr.d` 后插同 Cache 行无关 `sd` 再跑 `sc.d`；预期直击 `#6605`、`#6655`、PMP `NA4` 清零及预订集误清漏洞。
- **利用的独有能力**：T1 现成 284 个已验证 clause 守卫类库 + Sail 对 RVV/FP/PMP/LR-SC 复杂耦合语义的精确判定。
- **灵感来源**：[`2025_GenHuzz_An_Efficient_Generative_Hardware_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_GenHuzz_An_Efficient_Generative_Hardware_Fuzzing.txt) + [`2026_Float_Fight_Verifying_Floating-Point_Behavior_in_RISC-V_Simulators.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_Float_Fight_Verifying_Floating-Point_Behavior_in_RISC-V_Simulators.txt) + [`2024_Single_Instruction_Isolation_for_RISC-V_Vector_Test_Failures.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2024_Single_Instruction_Isolation_for_RISC-V_Vector_Test_Failures.txt)。**[有论文证据：LR/SC 旁路打断、PMP `NA4`/`X-only`、FP 非法 `frm`/`FS=Off` 与 RVV 半向量跨页均为真实硬件漏洞高发区]**。
- **最小实验**：先打通 `LOADRES+STORECON+AMO`、`LOAD_FP+F_UN_RM_XF_TYPE_D`、`VMTYPE` 共 8 个 clause，开 1 个符号 locked PMP，跑 **600 例** `emu`。有用标准：全链路 0 框架崩溃，自动复现 `#6605`/`#6655` 同族现象或发现新分歧。
- **风险与失败方式**：`MinimalConfig` 未实现 `Zfbfmin`/`Zicbom` 等少量扩展；需按香山 `ISAExtensions` 白名单过滤 clause 以免混入配置差异。

#### 7. 按守卫类归一化的“栅栏态 vs 乱序态”周期差（$\Delta\text{Cycle}$）离群反馈 `[DUT侧反馈]`
- **是什么与例子**：无需改 RTL 或开 `EMU_COVERAGE`，在单 ELF 内用 `csrr mcycle` 测量同一目标序列在“每步插 `sfence.vma; fence rw,rw`”（周期 $C_{\text{fenced}}$）与“无栅栏紧跟冒险前缀”（周期 $C_{\text{raw}}$）下的耗时。**与类目录接法**：因为 3 级 PTW 本就比大页慢，必须按 `PathIndex` 的**守卫类 $c$ 分别统计基准中位周期 $\mu_c$**，计算类内归一化阻塞比 $R = C_{\text{raw}} / \mu_c$ 与乱序扰动度 $|C_{\text{fenced}} - C_{\text{raw}}|$；一旦某 mutant 出现 $R \ge 4$ 极端长尾停顿（说明撞上反复 replay、MSHR 满或半死锁边缘），立即接纳进 `corpus` 并在该守卫类做密集形态 A/B 变异，将局部卡顿放大为 15000 周期真死锁。例：`VMTYPE` 跨步存储类常态 $\mu_c \approx 18$ 周期，某特定 stride+Sbuffer 前缀飙到 300 周期，顺藤变异即可逼出 `#6655` 死锁。
- **利用的独有能力**：守卫类精确切分了 ISA 层面的快慢路径，用 $\mu_c$ 归一化能剥离“正常多级走表慢”与“RTL 微架构异常卡顿”。
- **灵感来源**：[`2025_FeedbackFuzz_Fuzzing_Processors_via_Intricate_Program_Generation_with_Feedback_Engine.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_FeedbackFuzz_Fuzzing_Processors_via_Intricate_Program_Generation_with_Feedback_Engine.txt)（$T_{\text{fence}} - T_{\text{normal}}$）+ [`2026_Fuzzing-Based_Verification_of_Hardware_Designs_A_Comprehensive_Survey.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_Fuzzing-Based_Verification_of_Hardware_Designs_A_Comprehensive_Survey.txt)（SIGFuzz CTD）。**[有论文证据：`fence` 周期差能筛选强乱序重排序列；原创推断：用 Sail 守卫类基线 $\mu_c$ 去噪并导向死锁猎杀]**。
- **最小实验**：在单 ELF 双态重放 **400 例** 访存/向量微序列。有用标准：Verilator 同输入重跑周期差方差 `=0`；$R$ 值前 10% 的样本触发 `LoadQueueReplay` 或超长阻塞的密度高于均值 `≥3×`。
- **风险与失败方式**：冷缓存缺失会污染首次读数；同一物理页须先预热一轮再测栅栏态与乱序态。

#### 8. Cascade 式“数据流→地址流”XOR 对合纠缠链 `[无DUT反馈][突破限制]`
- **是什么与例子**：长序列中前序算术/浮点/CSR 的微小算错极易被后续覆写掩盖。我们利用快档 judge 毫秒级算出第 $k$ 步精确期望值 $V_{\text{exp}}$，插入对合指令 `li Raux, (V_exp ^ TargetVA); xor Rbase, Rd, Raux`，把第 $k$ 步的 `rd`（或 `frcsr` 读出的 `fflags`）直接变成第 $k+1$ 步页表访存的基址 `Rbase`！例：T1 的 `F_MADD_TYPE_S` 算出 `f4` 与 `fflags` 后合并异或成下一步 Sv39 跨页 `ld` 的虚拟地址；只要香山 FMA 舍入错 1 比特，`ld` 立刻脱靶撞进未映射页触发意外异常，既消除了状态遮蔽，又强迫产生真实的 FPU/ALU→AGU 跨单元转发链。
- **利用的独有能力**：快档 judge 给出 IEEE-754 与特权 CSR 的 100% 精确中间态 $V_{\text{exp}}$，无需外挂模拟器预跑。
- **灵感来源**：[`2024_Cascade_CPU_Fuzzing_via_Intricate_Program_Generation.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2024_Cascade_CPU_Fuzzing_via_Intricate_Program_Generation.txt)。**[有论文证据：Cascade 靠对合纠缠无硬件反馈在 5 款核上检出 37 个新 bug]**。
- **最小实验**：把 T1 的 FP/位操作样本与 Sv39 访存纠缠成 8 指令链，批跑 **300 例** `emu`（约 10 个 ELF）。有用标准：人为翻转前序期望值 1 bit 时末态异常检出率 `100%`。
- **风险与失败方式**：对合指令会隔开背靠背指令对；对需紧邻触发的指令融合场景，改为每 3–4 条紧邻指令后集中做一次对合汇检。

#### 9. 基于 `LightSSS` 复位后 `fork()` + Footprint 内存补丁的亚百毫秒执行器 `[突破限制]`
- **是什么与例子**：源码核实 `--enable-snapshot` 未开宏是空操作，但 [`LightSSS`](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/common/lightsss.cpp) 的进程级 `fork()` 已编译激活！将 `fork()` 锚点移到 `emu` 完成 50 周期复位与公共引导之后，父进程常驻，每个 mutant `fork()` 子进程后仅向内存打入 `PathIndex` 记录的几十字节稀疏 Footprint 补丁（3–4 个 PTE + 指令字 + 寄存器表）并同步 NEMU，跑 150 周期即退。例：Sv48 `STORE` mutant 无需重走 2300 周期冷启动，单次隔离运行且死锁/崩溃互不连坐，耗时从 3.5 秒降至 `<0.1` 秒。
- **利用的独有能力**：`PathIndex` 精确给出每个 mutant 唯一触达的稀疏物理地址集合，补丁不足 256 字节。
- **灵感来源**：[`2022_Fuzzing_Hardware_Like_Software.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2022_Fuzzing_Hardware_Like_Software.txt)（复位后初始化 ForkServer）+ [`2024_PathFuzz_Broadening_Fuzzing_Horizons_with_Footprint_Memory_for_CPUs.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2024_PathFuzz_Broadening_Fuzzing_Horizons_with_Footprint_Memory_for_CPUs.txt)。**[有论文证据：复位后 ForkServer 大幅消除硬件仿真启动税；需先验证的前提：需在独立 `.worktree` 小改 `emu.cpp` 重编 C++ 驱动]**。
- **最小实验**：改 `emu.cpp` 约 30 行后拿 Step 8 的 **1000 例** mutant 与原冷启动对拍。有用标准：1000 例结果逐字段 **100% 一致**，8 路千例墙钟从 `~1000s` 降至 `≤100s`。
- **风险与失败方式**：漏调 `proxy->memcpy_from_dut` 同步补丁页会产生假分歧；因需重编 C++ harness，优先级排在免重编的单 ELF 批跑（点子 1）之后。

#### 10. 跨正负完成路径的“1-bit / `±1` 最近反事实刀锋对”求解 `[无DUT反馈]`
- **是什么与例子**：现有形态 B 无法跨不同完成路径跳转，而随机换桶极难撞中 64 位比较器精确阈值。利用所有路径共享 `pre.<reg>` 符号名，我们在 Z3 中任取一条正常退休路径 $P_{\text{ok}}$ 与一条异常/非法路径 $P_{\text{err}}$，直接求输入仅相差 **`±1` 或单比特翻转**的反事实样本对 `(x_ok, x_err)`！例：自动在 Sv39 规范地址刀锋两侧求出 `VA = 0x3fffff_ffff`（退休）与 `0x400000_0000`（Page Fault），或在 RVV 求出 `(vl=4, vstart=3)` 与 `(vl=4, vstart=4)`、`(nf=2)` 与 `(nf=3)` 刀锋对，专抓硬件 `<` 写成 `<=` 或高位少截 1 位的条件破损 bug。
- **利用的独有能力**：全量完成路径的正反 SMT 谓词（盲变异在 $2^{64}$ 空间撞中 `2^38-1` 刀锋的概率近乎为零）。
- **灵感来源**：原创 + [`2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt)（37% 真实 CPU bug 为条件边界破损）+ [`2026_Fine-Grained_Code_Analysis_for_Processor_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_Fine-Grained_Code_Analysis_for_Processor_Fuzzing.txt)。**[有论文证据：37% 硬件 bug 源于条件边界错；原创推断：跨 Sail 正负路径直接用 SMT 求解 `±1`/1-bit 刀锋对]**。
- **最小实验**：对 Sv39 `LOAD`/`STORE`、`AMO`、`VMTYPE` 各求 125 对（**1000 例** `emu`），对比同预算普通形态 A/B。有用标准：精确边界值（页末 `0xfff`、规范地址界、`vstart=vl`）覆盖率从 `<1%` 升至 `100%`。
- **风险与失败方式**：不可用慢速 `Z3::Optimize`，应枚举目标活跃字段直接断言 `x_err = x_ok ± 1` 做毫秒级普通 `check-sat`。

#### 11. 双虚拟页异权限自修改代码（SMC）+ 变异保留位 `FENCE.I` `[突破限制][无DUT反馈]`
- **是什么与例子**：现有代码段静态只读，测不到 ICache↔DCache/ITLB↔DTLB 一致性与预取缓冲冲刷。把同一物理页同时映射为 `VA_exec`（`X=1,R=0,W=0` 纯执行）和 `VA_write`（`R=1,W=1,X=0` 数据写）：先执行 `VA_exec` 填满 ICache/BTB，再经 `VA_write` 把槽位覆写为 Isla 认证的新 mutant 指令字，插入**非零 `imm/rs1` 保留字段的 `fence.i`**（如 `0x00f7900f`）后跳回 `VA_exec`！预期抓出 ICache 漏失效仍跑旧指令、`fence.i` 误判保留位非法或 `X-only` 页取指误报异常。
- **利用的独有能力**：T1 已跑通 `FENCEI`/`JALR` clause + 快档 judge 可对动态写入的任意机器字即席算出精确期望后态。
- **灵感来源**：[`2024_Fuzzerfly_Effect_Hardware_Fuzzing_for_Memory_Safety.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2024_Fuzzerfly_Effect_Hardware_Fuzzing_for_Memory_Safety.txt) + [`2026_MUGEN_State-aware_CPU_fuzzing_via_mutation-integrated_instruction_generation.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_MUGEN_State-aware_CPU_fuzzing_via_mutation-integrated_instruction_generation.txt) + [`2025_GenHuzz_An_Efficient_Generative_Hardware_Fuzzing.txt`](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_GenHuzz_An_Efficient_Generative_Hardware_Fuzzing.txt)。**[有论文证据：三文分别在真实 RISC-V 核抓到 SMC 一致性、非零位 `fence.i` 与 `X-only` 取指 bug]**。
- **最小实验**：构造 **200 例** 双映射 SMC + 变异 `fence.i` 样本上 `emu`。有用标准：不插 `fence.i` 的对照能观测到旧指令缓存命中（证明 ICache 真实激活），插变异 `fence.i` 后与新指令 Sail 期望值逐项比对。
- **风险与失败方式**：未插 `fence.i` 时架构规范允许执行旧或新指令，若测无栅栏变体需关闭锁步 `--diff` 改用 `{旧结果, 新结果}` 二元集合自检。

---

### 如果只能做三件事：做什么与先后顺序

1. **第一顺位：先做【点子 1 + 点子 5 的裁判升级】（单 ELF 多槽批跑 + 跨单指令 DAG 符号冒险拼接 + 异常路径全校验）**
   - **理由**：不改 RTL 也不重编 `emu`，一举解决最痛的三大根因——把 `emu` 吞吐提速 15–30 倍、打通跨指令/非空 TLB 与投机阴影微序列、补齐 `mcause/mtval`/异常零内存污染裁决。底座不修，后续任何高级策略都在每秒 0.25 例且漏放异常错的管线上空转。
2. **第二顺位：再做【点子 3 + 点子 6 + 点子 10】（解锁 T1 现成 284 个 clause/locked PMP，并用“布尔差分可观测传播 + 跨路径 `±1` 刀锋对”重铸初始 `corpus`）**
   - **理由**：纯靠我们最强的 Sail/Z3 侧能力、零硬件采样税，把受测面从 2 条标量指令扩到百余个 RVV/FP/AMO/特权指令族，彻底堵住 `#6475` 子编码遗漏、`#6486` 全零掩盖和 `#6605` PMP 全开三大盲区。
3. **第三顺位：最后做【点子 2 + 点子 4】（开启香山私有 CSR 激进拥塞蜕变自差分 + `MINH=1` 硬件同拍 `AND` 计数器驱动守卫向量 LinUCB）**
   - **理由**：在前两步高吞吐、宽输入域就绪后，用私有 CSR 主动拉满乱序拥塞与非对齐拆分状态机，再用零噪声同拍并发事件引导序列组合向最深层的跨模块竞态收敛。
 
