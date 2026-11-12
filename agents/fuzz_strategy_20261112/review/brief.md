# T2 fuzzing 方案：评审任务书（供多个 agent 独立评审）

你是独立评审者。**只读**：不要修改任何文件、不要运行 cargo/isarch/emu、不要做 git 写操作；结论直接打印到标准输出。不要迎合下面已有的倾向，找反例和漏洞。回答用中文，先说结论，再给例子和证据，少用术语（见仓库 `GPT_SAY.md`）。术语：变异所用的父样本集合叫 corpus / corpus entry，不写“种子”“语料库”。

## 1. 项目背景（事实，已核实）

- 仓库 `/data1/baiyifan/workplace/isla-runner`：用 Isla（符号执行器）的 `isarch` 子命令对 Sail RISC-V 模型做符号执行，每个 RISC-V clause 得到若干“守卫类”（guard class：模型内部分支条件的取值组合；Sv39 LOAD 一个场景就有 1359 类）。每个类能求解出一个具体输入（页表前态、特权级、CSR、指令编码等）和模型给出的期望结果。`class_cap=1` 导出的每类一个代表就是初始 corpus。
- 已有闭环（设计文档 `isla/agents/path_merge_call_support/fuzz-architecture.md`）：Explorer → 求解器变异（形态 A：类内换取值；形态 B：邻近类）→ 快档/认证档判定（每秒数百例）→ 在 XiangShan emu（源码提交 a13efc87）与 NEMU 上差分。emu 每例约 3–4 秒，是瓶颈。
- 已有实测：约 16000 个真实 mutant 只撞出同一个已知问题族 R-XS-001，没有第二个问题。
- 用户的想法：**变异依据是 Sail 求解得到的语义 DAG（ISA 状态）；反馈量来自 RTL/微架构状态**（只有 CPU 运行时才能采到）。用户担心：变异来自 ISA 语义，反馈若也是 ISA/语义层，就和真实 CPU 状态脱节。
- XiangShan 的 difftest 上游支持 `EMU_COVERAGE=1`（Verilator 的 line + toggle 覆盖，`.dat` 可按模块归并）。当前 emu 是否已带覆盖构建、开覆盖后慢多少：**未核实**。

## 2. 论文材料

- 69 篇论文，纯文本在 `agents/fuzz_strategy_20261112/papers/text/`（`pdftotext -layout`，有版面噪声），PDF 在同目录 `pdf/`；另有 19 篇 Drive 抽取的文本在 `papers/*.txt`。索引见 `papers/README.md`。
- 需要时自己 grep 文本，引用要给文件名和原文短句；不要凭记忆引用数字。

## 3. 当前倾向（请当作待检验的断言，不是事实）

- C1 Encarsia（2025）：DifuzzRTL/ProcessorFuzz 的结构型 RTL 覆盖反馈开关对检出的 bug 集合无影响，反馈反而更慢；种子程序不同则检出不同。
- C2 CPCRFuzz（2026）：先按 6 条架构语义谓词筛出“安全关键 RTL 路径”再收集覆盖，比同样大小的随机路径子集有优势，说明“选了哪些路径”比“多了个反馈”重要。
- C3 FCovFuzz / DRVFuzz / DiveFuzz / MUGEN：ISA 语义层反馈（功能行为覆盖、数据敏感状态转换、写回数据多样性）在作者报告里检错更快，且 RTL 控制寄存器覆盖也涨得更快。
- C4 SimFuzz / Cascade：不用覆盖反馈也能找到大量 bug（历史 bug 样本加相似性变异；ISS 预仿真构造程序）。
- C5 语义反馈看不见只在微架构里出现的 bug（Encarsia 的 Insight 7/8；DRVFuzz、FCovFuzz 的局限段）。
- **拟采用的设计**：以 Sail 守卫类作为“臂”（搜索空间），奖励只看与该类相关的 DUT 侧 RTL 覆盖（按模块归并，如 MMU/PTW/TLB/LSU），类内再加取值桶；评价用三个对照臂（随机变异 / 只用语义类反馈 / 语义类加模块级 RTL 反馈），同一 corpus、重复多次，以已知 XiangShan bug 为 ground truth。
- 已知空白：我读过的论文里没有用形式化 ISA 模型（Sail）的符号执行路径条件当变异依据和类划分的；这只是读过范围内的观察，**不能当“首创”**。

## 4. 请回答（每条都要有论文证据或明说是推断）

1. 文献是否真的支持“语义类做臂、DUT 侧模块级 RTL 覆盖做奖励”？给出最强的反例和最弱的环节。
2. C1–C5 哪些在原文里站得住，哪些被我读歪了或作者自报且基线对作者有利？逐条给原文证据。
3. 我们的守卫类与 FBC、SDModel、SCP 的本质差别是什么？哪些结论可以迁移到我们的类上，哪些不能？
4. 评价设计（三臂、重复次数、已知 bug 当 ground truth）是否满足两篇 SoK 提出的可比性要求？还缺什么？
5. 有没有更好的第三条路（比如不用 RTL 覆盖，改用 HPM 性能计数器、注入 bug、历史 bug 邻域等）？给出你的排序和理由。
6. 在 XiangShan 的访存/MMU 上，最可能的瓶颈和失败模式是什么（emu 3–4 秒一例的预算下）？

## 5. 输出格式

- 第一部分：5 行以内的总判断。
- 第二部分：对 Q1–Q6 逐条回答；每条后标注 **[已核实 / 推断 / 未读到]**。
- 第三部分：你认为我还漏掉的关键问题（最多 5 条）。
- 篇幅：控制在 2500 字以内，除非证据表需要更长。
