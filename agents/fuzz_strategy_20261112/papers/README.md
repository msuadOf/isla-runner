# T2 文献副本（供多 agent 交叉评审）

2026-11-12 从用户 Google Drive 的 `CPU_Fuzzing_Papers_2021-2026` 提取的纯文本（经 Drive 连接器 `read_file_content` 得到，只读，未改动 Drive 文件）。文本含 PDF 抽取噪声（图表乱序、公式断行），数字以原 PDF 为准。第三方论文，**不提交 Git**：本目录 `.gitignore` 只放行 `README.md`。

## 已有文本（19 篇）

| 文件 | 类型 | 本会话阅读深度 |
| --- | --- | --- |
| 2026_SoK_YouFindWhatYouSeek | SoK，目标/oracle/guidance 分析框架 | 反馈章（5）、评测章（7）精读 |
| 2026_SoK_ARCUS | SoK，ISA/iArch/RTL 分层 | 关键词检索 |
| 2026_Survey_FuzzingBasedVerification | 综述 | 未来方向一节 |
| 2025_Encarsia | 注入 bug 评测 CPU fuzzer | 结论（Insight 1–8）精读 |
| 2026_FCovFuzz | 语义（功能行为）覆盖 FBC | 动机、评测、局限 |
| 2026_DRVFuzz | 数据敏感语义转换 | 消融与讨论 |
| 2025_DiveFuzz | 写回数据多样性 | 动机与案例 |
| 2026_MUGEN | 生成与变异合一 | 摘要、消融、局限 |
| 2024_Cascade | ISS 预仿真长程序，无覆盖反馈 | 摘要与结论 |
| 2026_GoldenFuzz | GRM 阶段做有效性、DUT 阶段用覆盖 | 设计动机与消融 |
| 2026_ReFuzz | 跨处理器复用测试，contextual bandit | 仅摘要 |
| 2025_FuSS / 2025_BMCFuzz / 2025_SymbFuzz | RTL 上的符号执行/BMC 辅助 | 仅摘要与片段 |
| 2026_ConFluxFuzz / 2026_HiFuzz / 2026_LiFU_BeyondFuzzerIslands / 2025_HScheduler / 2026_CFGuideFuzz | 调度、RL、协同、控制流反馈 | 仅摘要，未细读 |

## PDF 原文（2026-11-12）

`pdf/` 下共 69 篇原 PDF（约 102 MB），已核对文件头均为有效 PDF。来自 Drive 的同名文件；同一论文有 Published 版时取 Published 版。覆盖：2021–2023 年的 DifuzzRTL、DirectFuzz、Logic Fuzzer、RTLFuzzLab、Cross-Level 两篇、Fuzzing Hardware Like Software、TheHuzz、HyPFuzz、MorFuzz、ProcessorFuzz、Last-Mile；2024–2026 年 CPU 功能 bug 类和通用 RTL 方法类的主要论文；以及 SoC 级的 FormalFuzzer、Fuzzerfly、GEmFuzz、FUZZItizer、SynFuzz、FuzzWiz、Bridging、GI-RTL-Fuzz。**仍未下载**：侧信道 9 篇、RVISmith、VSpector、自测框架（Self-Testing Framework）等少数。

## 未落盘（读过但文本只在对话里，需要再取）

CPCRFuzz、SimFuzz、FP-RVVTS 的 PDF 已在 `pdf/`，只有它们的纯文本没落盘；其 Drive id 为 CPCRFuzz（ `1R0nQocjLIFHo7giRQ8uV9KCW0Fe4fqKB`）、SimFuzz（`1qSSclA_N4rTdlCOe620li_JHaeOux9bD`）、FP-RVVTS（`1yQ_MSKsHVTKHVt477EJTp-qx4fdyVFji`），以及方法速览 `CPU_Fuzzing_Papers_Method_Overview.md`（`1bG_lm837_qaCvn51SelhBTrFq8ZuulDe`）。它们的返回内容较短，直接进了对话而没有存成文件。其余约 60 篇（MABFuzz、TargetFuzz、RISCSmith、DifuzzRTL、ProcessorFuzz 等）本会话没有读，也没有落盘。

## 给评审 agent 的问题

1. 文献是否真的支持"ISA 语义类做臂、DUT 侧（模块级 RTL 覆盖）做奖励"？对照 CPCRFuzz、FCovFuzz、Encarsia、SimFuzz 找反例。
2. 我们的守卫类（Sail 符号执行得到的路径划分）与 FBC、SDModel、SCP 的差别和可比性在哪？
3. 评价设计（三臂对照、重复次数、ground truth 用已知 XiangShan bug）是否满足 SoK 的可比性要求？
4. 哪些结论只是作者自报、且基线对作者有利？
