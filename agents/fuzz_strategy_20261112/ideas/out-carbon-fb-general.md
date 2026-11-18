## 核心结论

1. **为什么随机取点零分歧、现有反馈会失灵**：当前 [feedback.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/feedback.rs#L107-L135) 调 [value_features.py](file:///data1/baiyifan/workplace/isla-runner/isla/tools/fuzz/value_features.py#L14-L23) 只解析页表位段，切到算术/分支/CSR/浮点/向量即退化为零反馈；[campaign.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/campaign.rs#L54-L97) 按 `(counts[i]+1)/scores[i]` 独立调度上千守卫类（Sv39 `LOAD` 1359 类、Sv48 2074 类），在 2000 例预算下算力几乎全耗在“每类轮询一次”的冷启动上，且同类所有 `corpus entry` 共用同一类分数（[campaign.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/campaign.rs#L249-L259)）。同时 [sample_mutation.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_mutation.rs#L357-L505) 形态 A 把可改字段切成约 50 个 8-bit 切片后每次只盲抽 1 个放开、均匀随机具体化，极难撞上硬件比较器边界。
2. **哪些通用反馈值得做**：`[论文证据]` 粗粒度结构覆盖与未过滤全量计数器在固定生成器消融下**不提升**找 bug 速度（[2025_Encarsia.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_Encarsia.txt) 中 Rocket/BOOM 检出数完全不变；[2023_ProcessorFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2023_ProcessorFuzz.txt) 未过滤 `all-csr` 因噪声桶稀释使耗时恶化 16.5×）；真正有效的是**过滤后的微架构控制谓词、状态跳变与功能行为桶**（[2026_CPCRFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_CPCRFuzz.txt)、[2026_FCovFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_FCovFuzz.txt)、[2026_DRVFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_DRVFuzz.txt)）。`[原创推断]` 昆明湖上最具价值的通用信号依次为：**G2 Difftest 退休/异常微探针**、**G1 跨模块离散脉冲 `[PERF ]` 子集**、**G3 私有控制 CSR 双模自差分**、**G4 HPM 硬件同拍 `AND` 组合**；**G5 类内周期离群比**仅作辅助，**G6 架构后态功能桶**作必须击败的零开销语义基线。
3. **消融防自欺铁律**（`[论文证据]` [2026_SoK_You_Find_What_You_Seek.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SoK_You_Find_What_You_Seek.txt)、[2026_SoK_ARCUS.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SoK_ARCUS.txt)）：固定初始 `corpus`、RNG 初值与**等墙钟核时**；必设**等基数随机计数器对照**排除“桶多饱和慢”假象；严禁拿反馈自身桶增长自证，统一测**异源留出硬件事件** + **双版本 `emu`（如未修基线或单行历史回归）故障检出耗时（TTD）**。

---

## 一、指令无关的解空间取点引导与采样卫生

1. **破除千类冷启动（改 [campaign.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/campaign.rs#L54-L97)）**：`[原创推断]` ① 分数绑定到单个 `corpus entry` 而非整类平摊；② 跨类共享守卫位增益（某类触发稀有硬件事件时，含相同活跃守卫位的未访类同步提权）；③ 触发稀有事件当轮立即对该 `corpus entry` 连发 `k=4` 个局部 `mutant`。
2. **形态 A（类内取点）与形态 B（邻近类取点）的通用闭环**：`[原创推断]` 直接利用 [sample_mutation.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_mutation.rs#L559-L563) 已输出的 `changes(field, opened_bits)` 与守卫差 `parent_vector ^ target_vector`：
   - **形态 A**：在线统计每个 `(符号字段, 8-bit 切片)` 打开后使 `mutant` 硬件签名异于父 `corpus entry` 的经验跳变率 $p_{\text{slice}}$，按 UCB 选高灵敏切片放开，并以 50% 概率注入边界极性值（`0x00/0x01/0x7f/0x80/0xff/基线±1`）替代纯均匀随机——对算术尾数、浮点阶码、向量 `vl/vstart`、访存页内偏移完全通用。
   - **形态 B**：在线统计翻转每个 Sail 守卫位 $g$ 引发硬件签名跳变的概率 $p_g$，在同汉明距离候选类中优先翻转跨越真实 RTL 状态机的守卫位。
3. **采样卫生前提**：Rust 模板 [program.S](file:///data1/baiyifan/workplace/isla-runner/.worktree/isla-testcase-20261112/src/isarch/fuzz/testcase/program.S#L24-L35) 含变长初始化循环，且源码核实 [emu.cpp](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/emu/emu.cpp#L506-L515) 的 `-W` 虽在载荷前清零，但默认到 `GOOD TRAP`（第 714 行）才打印，会混入出口检查指令。建议在 `emu.cpp:504` 加 **6 行按 `payload_ins` PC 入窗清零、提交/异常当拍 dump 的钩子**（仅重链 `difftest` C++ 约 5 秒，零 RTL 重编），彻底消除背景指令污染。

---

## 二、6 类全 CPU 通用反馈量与消融设计

### G1：跨模块离散脉冲 `[PERF ]` 精选向量
- **信号来源**：[LogPerfEndpoint.sv](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/rtl/LogPerfEndpoint.sv#L1-L80) 共 22,593 项计数，按 [PerfCounterUtils.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/utility/src/main/scala/utility/PerfCounterUtils.scala#L176-L320) 剔除直方图（`_\d+_\d+$`、`_sum/_mean`）、极值/参考（不清零的 `robHeadPC`）及电平周期项（`cycle|stall|wait|latency|util`），保留约 **180 项跨全核离散脉冲**：前端重定向/误预测（[Ftq.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/frontend/ftq/Ftq.scala#L612-L614)）、译码融合与冲突（[FusionDecoder.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/decode/FusionDecoder.scala#L638-L643) `fused_instr`、`conflict_fusion_*`）、移动消除（[Rename.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/rename/Rename.scala#L1108-L1110)）、ROB 冲刷/重发/压缩类型与禁压原因（[Rob.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/rob/Rob.scala#L815-L819) `flush_pipe_num`、`replay_inst_num`、`compressType_*`、`NoCompress_*`）、发射取消（[Entries.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/issue/Entries.scala#L469-L475) `ldCancel_*`、`og0Cancel_*`、`fma_src3_cancel_*`）及回滚脉冲。
- **转成反馈**：每项按 `0 / 1 / >=2` 量化拼成稀疏签名 `sig_G1`；新 `(ClassId, sig_G1)` 入 `corpus`；按逆频次 $\sum 1/\sqrt{\text{freq}(e)}$ 赋权，全局频次 `<1%` 脉冲触发 `k=4` 连发。
- **指导取点**：形态 A 聚焦改变 `sig_G1` 的字节切片（如浮点舍入/尾数切片触发 `og0Cancel`、地址低位触发 `replay_inst_num`）；形态 B 优先翻转引入新子系统脉冲的守卫位。
- **消融与判据**：固定 `corpus` 与 2000 例墙钟，比 **G6** vs **G1（精选 180 项）** vs **G1-Rand（随机 180 项未过滤 `[PERF ]`）**，测留出 **G2 探针覆盖 + 双版 `emu` TTD**。`[论文证据]` [2026_CPCRFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_CPCRFuzz.txt) 将精选集换等大随机子集后增益消失；故 **G1 显著胜出 G6 与 G1-Rand 才算有用**；若与 G1-Rand 持平或同类内 >95% `mutant` 签名恒同则判无效。
- **成本**：零重编 RTL；纯 CLI 解析每例 +50ms，配 6 行 C++ 窗钩子则重链 5s、每例 <5ms；每臂 2000 例。

### G2：Difftest 退休与异常微探针签名
- **信号来源**：[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L111-L245) 每拍已由 DPI 写入内存，在 [instructions.cpp](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/difftest/checkers/instructions.cpp#L98-L164) 加 10 行打印载荷窗口微元组：**退休侧** `(uop提交数, nFused, special延迟写回, 写回堆掩码, wpdest复用消除, otherwpdest置位数, robIdx/lqIdx/sqIdx跨度)`；**异常/原子侧** `(exception, isLatter后半槽异常位, lrsc.success, criticalError)`——其中 `isLatter`（[Rob.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/rob/Rob.scala#L822)）专抓压缩/融合 ROB 项后半槽异常。
- **转成反馈**：以该微元组为桶；罕见态（`nFused>0`、`special!=0`、`isLatter=1`、多 uop 拆分）权重 ×3 并连发 `k=4`。
- **指导取点**：形态 A 奖励改变 uop 拆分、延迟写回或 `wpdest` 消除的操作数切片（如 `rs1==0`、跨界偏移、`vl` 切片）；形态 B 优先翻转改变写回堆、异常号或 `isLatter` 的守卫位。
- **消融与判据**：2000 例三臂对比 **G6** vs **G2（盲抽形态 A/B）** vs **G2（灵敏度引导形态 A/B）**，测留出 **G1 稀有脉冲数 + 双版 `emu` TTD**。有用 = G2 超 G6 ≥20% 留出事件且引导臂快于盲抽臂；**没用判据** = 单指令模板下 `nFused/isLatter/uop数` 零变化（`[需先验证的前提]` 是否需前后垫片指令配合激活融合/压缩）。
- **成本**：重链 `difftest` C++ 5 秒，零 RTL 重编；运行开销 **~0ms**；每臂 2000 例。

### G3：私有微架构控制 CSR 双模自差分（反馈 + 四方自裁决）
- **信号来源**：源码核实 [CSRCustom.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/CSRCustom.scala#L17-L134) 全连入 RTL 且写指令自动 `skip` NEMU 比对（[instructions.cpp](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/difftest/checkers/instructions.cpp#L154-L159)）：`sbpctl(0x5C0)` 7 路预测器、`srnctl(0x5C4)` 的 `FUSION_ENABLE` 与 `HIGH_DENSITY_ROB_COMPRESSION_ENABLE`（[CtrlBlock.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/CtrlBlock.scala#L125)）、`slvpredctl/smblockctl` 投机与硬件非对齐开关。
- **转成反馈**：`[原创推断]` 单 ELF 内对同一前态+载荷连跑**保守模式（全关）**与**默认激进模式**，取微状态对称差 $\Delta_{\text{mode}} = \text{sig}(\text{激进}) \oplus \text{sig}(\text{保守})$ 作桶，彻底剥离架构背景计数；同时校验 `Sail == NEMU == XS保守 == XS激进`。
- **指导取点**：形态 A 专攻放大 $|\Delta_{\text{mode}}|$ 的切片（锁定真正激活融合、ROB 压缩、投机重发或硬件非对齐的子空间）；形态 B 优先跳向 $\Delta_{\text{mode}}\neq\emptyset$ 的邻近类。
- **消融与判据**：等墙钟下 **1750 双模例（G3）** vs **2000 单模例（G1）**，测留出回滚/冲突事件与微架构优化 bug 检出。**没用判据** = >98% 用例 $\Delta_{\text{mode}}$ 恒同且零自差分异常。
- **成本**：**零重编**（只改汇编模板）；单 ELF 摊销启动，每例约 4.0s（+15%）。

### G4：HPM 硬件 4 事件同拍 `AND` 并发探针
- **信号来源**：[HardwarePerfMonitor.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/utility/src/main/scala/utility/HardwarePerfMonitor.scala#L46-L78) 的 `mhpmevent3..31` 在 `optype(0)=1` 时逐拍硬件计算 4 路事件按位 `AND`。因源码存在 10~14 拍 `RegNext` 延迟，须设 `MINH=0` 并在载荷后垫 **16 条 `nop`** 再读 `mhpmcounter*`。
- **转成反馈**：配 29 组跨单元同拍碰撞（如 `rob_flush_pipe_num & rename_stall`、`rob_replay_inst_num & TOTAL_FLUSH`、`dtlb_miss & rob_exception_num`），补齐 `[PERF ]` 窗口求和无法区分“同拍撞车”与“相隔数十拍”的盲区；任一槽 `>0` 赋 5× 权重并连发。
- **指导取点**：形态 A 锁定引发同拍竞争的边界切片；形态 B 在已分别触发单事件 A、B 的相邻守卫类间优先交叉。
- **消融与判据**：2000 例比 **G4（硬件同拍 `AND`）** vs **G1-Pair（窗口各自 `>0` 伪共现）**。**没用判据** = 单指令无背景流压力下 2000 例内 `AND` 全零（`[需先验证的前提]`）。
- **成本**：**零重编**，纯汇编 CSR 读写 + 16 `nop`，开销 **<1ms**。

### G5：同类归一化退休周期离群比
- **信号来源**：载荷前后 `fence + csrr mcycle` 差值。
- **转成反馈**：仅在**同一守卫类 $c$ 内**算 $R = \Delta\text{cycle}/\text{median}_c(\Delta\text{cycle})$，按 $\lfloor\log_2 R\rfloor$ 分桶，$R \ge 2$ 提权（抓除法/浮点非规格化慢路径、多次重发及近 `stuck_limit` 准死锁）。
- **指导取点**：形态 A 对高 $R$ 切片做极值扫描；形态 B 仅作次级加权。
- **消融与判据**：2000 例比 **G6** vs **G6+G5**。`[论文证据]` [2025_FeedbackFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_FeedbackFuzz.txt) 纯周期差在顺序核为负、乱序核仅混杂 +16.7%；若高 $R$ 仅反映初始化缓存冷热而与载荷切片无关则判没用。
- **成本**：**零重编**，开销 **~0ms**。

### G6：全 ISA 架构后态功能行为桶（零仿真税基线）
- **信号来源**：Isla 具体化或 Difftest 后态（`fflags` 位掩码、`vxsat/vstart`、异常号、`tval-pc/va` 代数关系、`rd` 零/全一/符号/NaN-box 极性）。
- **转成反馈 & 取点**：`[论文证据]` [2026_FCovFuzz.txt](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_FCovFuzz.txt) 功能行为桶在干净消融下提速 1.41~1.60×。形态 A 可在进 `emu` 前用 Isla 预筛出产新功能桶的 `mutant`，省下 3.5s/例仿真；并作为 **G1~G5 必须击败的基准线**。
- **消融与判据**：2000 例比 **均匀轮询（No-FB）** vs **G6**；若无增益说明守卫类已完全切碎架构后态。**成本**：**零重编、零 `emu` 开销**。

---

## 三、按价值排序的实验总表与首批预算

| 排序 | 实验与对照臂（固定初始 `corpus` / RNG 初值 / 等墙钟） | 评测留出指标（不进反馈） | “没用”的硬判据 | 单组预算与重编成本 | 依据等级 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **G2 退休/异常微探针**（盲抽 vs 灵敏度形态 A/B） vs **G6** | G1 稀有脉冲覆盖 + 双版 `emu` TTD | 留出脉冲增幅 <10% 或引导臂不快于盲抽 | 3×2000 例；C++ 重链 5s | 原创推断 + CPCRFuzz 证据 |
| **2** | **G1 精选 180 项离散 `[PERF ]`** vs **G1-Rand 随机 180 项** vs **G6** | G2 探针覆盖 + 双版 `emu` TTD | G1 未显著优于 G1-Rand 或类内 >95% 恒同 | 2 新增×2000 例；C++ 5s | 论文证据（CPCRFuzz/Encarsia） |
| **3** | **G3 私有 CSR 双模自差分 + 四方裁决** vs **G1 单模** | 留出回滚/冲突数 + 自差分分歧数 | >98% 用例 $\Delta_{\text{mode}}$ 恒同且零分歧 | 1750 双模例；零重编 | 原创推断（源码已核实连线） |
| **4** | **G4 HPM 4 事件同拍 `AND`** vs **G1-Pair 窗口伪共现** | `criticalError`/回滚脉冲 + TTD | 2000 例内同拍 `AND` 槽位全为 0 | 2×2000 例；零重编 | 需先验证单指令并发密度 |
| **5** | **G6 全 ISA 功能行为桶（含预筛）** vs **No-FB 均匀轮询** | G1+G2 全量稀有微状态产出率 | 与均匀轮询在留出微状态上无差异 | 2×2000 例；零重编 | 论文证据（FCovFuzz 2026） |
| **6** | **G6 + G5 类内周期离群比 $R$** vs **单纯 G6** | 多次 `replay` 触发率 + 准挂死检出 | 高 $R$ 与载荷切片无关、仅随内存数漂移 | 1 新增×2000 例；零重编 | 论文证据偏弱（FeedbackFuzz） |

### 最该先做的 3 个实验及预算（直接复用现成 `LOAD`/`STORE` 缓存 + 双版 `emu` 标尺）
1. **先做排名 #1（G2 + 形态 A/B 引导双阶消融，共 6000 例 `emu`）**：改 `difftest` C++ 约 16 行（10 行 G2 微探针 + 6 行载荷 PC 精准 `[PERF ]` 留出标尺），5 秒重链，16 路并行约 **22 分钟**。零解析噪声，一次性看清“硬件微探针”和“切片灵敏度取点”各自的真实净贡献。
2. **紧接做排名 #2（G1 精选脉冲 vs G1-Rand 等基数随机对照，新增 4000 例 `emu`）**：复用上一步的 G6 基线，16 路并行约 **15 分钟**。用硬数据回答跨模块 `[PERF ]` 过滤后究竟是真制导还是大位图幻觉。
3. **第三做排名 #3（G3 私有控制 CSR 双模自差分，1750 双模例 ≈ 2000 例墙钟）**：零重编改汇编模板，16 路并行约 **13 分钟**。不等人工注入故障，直接检验能否靠 `XS保守 vs XS激进` 撬出 ROB 压缩、指令融合与投机重发的微架构边界分歧。

> **核实说明**：本次派出 4 个 `argon` 只读子 agent 分别核查了 `LogPerfEndpoint.sv` 全量 22,593 项计数器与 `emu.cpp` 窗口、Difftest 27 个结构体与 HPM/`CSRCustom.scala` 连线、`isla/src/isarch/fuzz/` 及 `sample_mutation.rs` 变异调度实现、以及 `papers/text/` 17 篇文献的消融干净度，关键源码行号均由主 agent 二次复核。
