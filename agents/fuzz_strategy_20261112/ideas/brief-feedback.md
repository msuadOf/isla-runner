# T2：反馈信号研究任务书（给 agy carbon，用 argon 做子 agent）

你是**点子与研究者**，不是评审者。只读：不要修改任何文件、不要运行 cargo/isarch/emu/make、不要做 git 写操作；结论直接打印到标准输出。用中文，先说结论再给例子，少堆术语（见仓库根 `GPT_SAY.md`）。术语：变异所用的父样本集合叫 corpus，其中每个条目叫 corpus entry；变异产物叫 mutant；不写“种子”“语料库”。你必须用 argon（`gemini-4-argon-high`）作为子 agent 做辅助（并行通读论文、通读 XiangShan 源码里的信号），主判断自己做，子 agent 的结论要核实后再用，最后用一小段说明你派了几个子 agent、各做了什么。

## 一、我们的框架（事实，用户纠正过的版本，请以此为准）

1. 用 Isla 的 `isarch` 对 Sail RISC-V 做符号执行。每个 clause 得到若干**守卫类**（模型内部分支条件的取值组合；Sv39 LOAD 单场景 1359 类，四个访存场景约 5000 类）。前态（GPR、特权级、SUM/MXR、页表、内存、CSR）全符号，符号执行告诉我们“走这条语义路径需要什么上下文”，后态由前态定下后算出。
2. **变异的本质是在符号执行得到的解空间里取点**：形态 A 是同一个类内取另一个解，形态 B 是取邻近类的解（改动一个守卫条件的取值）。这和“改哪个字段”无关，字段如何被选只是取点算法的实现细节，不要把它当成设计问题。求解时已让 Z3 对没约束的值取随机（`sat.phase=random`），起点不再是 0。
3. 具体输入通过一套固定骨架的汇编（Rust 生成）：开头设置 CSR、满足前态的页表和内存、寄存器初值，然后执行**单条被测指令**，再检查 cause/tval/rd/内存。特权级 U/S/M 是符号字段，ISA 没有直接指定特权级的指令，所以骨架用 MPRV+MPP（数据访问）或 MRET（真入口）把当前特权级设为求出的值——这是实现符号特权级的手段，**不是需要放宽的限制**，请不要把它当成问题。
4. 判定：Isla/Sail 是裁决，XiangShan emu（Verilator，MinimalConfig，源码 kunminghu-v3 最新）和 NEMU 做三方差分。emu 每例约 3–4 秒，8 路并行，判定每秒数百例（不是瓶颈）。
5. 已知：约 16000 个 mutant 只撞出一个已知问题族（叶 PTE 的 PPN 超宽时访问错误抢占页错误，上游已有修复 PR）。现在正在把修复打到本地 emu 上。

## 二、你要回答的问题（这是 T2 的核心研究问题，请认真）

**用户的想法**：变异依据是语义层的解空间（ISA 状态），反馈量希望来自 CPU 运行时才能采到的 RTL/微架构状态。担心如果反馈也停留在语义层，就和真实 CPU 状态脱节。已有结论（读过的论文和小实验，见下面素材）：结构型 RTL 覆盖（line/toggle）没有证据提高检错；HPM 计数器在一个小样本（每类最多 3 个输入）里类内没有区分度，但样本不足；评审认为“类做 bandit 臂加 RTL 覆盖奖励”无直接文献证据。这些都只是起点，**请不要被它们框住**。

请回答：
1. **在 XiangShan emu 上，运行时能采到哪些信号，它们分别反映什么**？请逐类列出并读源码确认（例如 Verilator 的覆盖选项、HPM 计数器与私有 CSR、TLB/PTW/L2TLB/PMP 的内部事件或 difftest 探针、提交轨迹 commit trace、周期数、`constantin`/chiseldb 一类的调试设施、波形信号等）。每个信号写：怎么采（命令、选项、需不需要重编 emu）、每例成本、噪声（同一输入重复结果是否一致）、是否可能和“解空间里的位置”有关。
2. **这些信号怎么指导解空间取点**？给出具体机制，不要泛泛而谈。例如：把信号当作“这个类/这块解空间区域值得多取点”的权重；把信号当作“这个解点附近有新行为，邻近取点（形态 B）或类内再取”的触发；把信号当作去重键（解点虽然不同，但硬件行为相同，没必要都上 emu）；把信号当作选择哪些守卫类做序列组合的依据。每个机制写清楚：如何和类目录及求解器接口衔接、需要多少 emu 例数验证、可量化的“有用/没用”判据。
3. **不依赖 RTL 覆盖的 DUT 侧信号**有哪些？（例如 emu 返回的 cause/tval 的新组合、写内存的足迹、提交轨迹的签名、周期数异常、HPM 事件向量等。）哪些最有可能带来新发现？
4. **最小实验方案**：给 3 个按价值排序的小实验，每个都能在本机用几百到几千个 emu 例子做完，写清楚输入从哪里来（现成的 corpus 在备份里：`/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/fuzz-step7|8/`，真实 Sv39/Sv48 的 LOAD/STORE，含正常与页异常）、测什么、成功标准、失败时如何判断“信号本身没用”还是“实验设计不对”。
5. **文献**：从 `papers/text/` 的 69 篇里找出最相关的 5–8 篇，说明各自对“反馈信号怎么指导生成”的做法和证据强度；区分 [论文证据 / 原创推断 / 需先验证的前提]。

## 三、素材（只读）

- 本目录 `papers/text/`（69 篇 pdftotext 文本，索引 `papers/README.md`）；`review/`、`ideas/out-carbon-ideas.md`、`ideas/out-astra-ideas.md` 是前两轮的意见（可读，不要被框住）；`exp/x3/result.md` 是 HPM 探针的小实验（样本不足，结论是“证据不足”）；`exp/x4/result.md`。
- XiangShan 源码（只读）：`/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan`，difftest 在其 `difftest/` 子目录；emu 命令行选项见 `difftest/src/test/csrc/`（如 `emu.cpp`、`difftest/`）和 `Makefile` 的 `EMU_COVERAGE`、`EMU_TRACE` 等。
- 框架设计：`/data1/baiyifan/workplace/isla-runner/isla/agents/path_merge_call_support/fuzz-architecture.md`、`fuzz-step7.md`、`fuzz-step8.md`；`agents/findings.md`。

## 四、要求

- 每个点子都要能被检验：写清楚“做了之后看到什么现象说明有用/没用”。
- 不要罗列泛泛的做法（“多跑一会儿”“加 LLM”），除非说清在我们框架里怎么落地。
- 篇幅 4000 字以内。
