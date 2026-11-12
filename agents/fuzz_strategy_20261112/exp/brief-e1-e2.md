# 实验 E1 / E2：DUT 侧微架构信号能否区分同一守卫类内的解点

你是只负责执行和报告的实验者，不要自行改方案。跑不通就如实报告原因和最小调整，不要硬凑数据。中文，先结论、再数字、再例子（见仓库根 `GPT_SAY.md`）。术语：corpus / corpus entry / mutant，不写“种子”“语料库”。数字都要写清来自哪条命令、哪份输出。结果写 `result.md`（固定结构：①一句话结论 ②做了什么（命令、脚本）③数据表 ④1–3 个具体例子 ⑤失败/未测/风险 ⑥对假设的判断），原始输出放 `raw/`。

## 背景

我们用 Isla 对 Sail RISC-V 符号执行，每个 clause 得到若干守卫类；每个类求出具体输入（corpus entry），上 XiangShan emu 与 NEMU 差分。问题：**同一个守卫类里的不同解点，在硬件内部会不会表现不同**（页表遍历深度、扇区合并、load 重发……），如果会，这些运行时信号就能指导怎么取点。之前一个小实验（`exp/x3/result.md`）说“类内无区分”，但 agy carbon 复核后认为那是样本偏差：备份样本的基址寄存器 x1 固定为 0x20000000（页内偏移恒为 0），而且选的全是 1GB/2MB 大页类，没有 4KB 叶页。完整分析见 `ideas/out-carbon-feedback.md`（只读，其中结论是假设，等这两个实验验证）。

## 共同资源与规则

- **修复版 emu**（用 clang 构建，已修好 R-XS-001，不会再被它刷屏）：`/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/emu`，NEMU 动态库 `.../xiangshan/ready-to-run/riscv64-nemu-interpreter-so`，源码提交 3f20ac89e（基于 511ca530d）。运行：`emu -i program.elf --diff <so> -C 100000`。emu 会在退出时向 stderr 打印 22,593 个 `[PERF ]` 计数器（约 2.5MB 文本）；`-W <N>` 在第 N 条指令处把计数器清零，`--force-dump-result` 强制打印。**先确认这些选项的实际行为**（`emu --help`、`difftest/src/test/csrc/emu/emu.cpp`），不要照搬 carbon 的说法。
- 备份样本（只读）：`/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/`，其中 `fuzz-step7|8/` 有 corpus（`corpus-judged.jsonl`）、`mutants.jsonl`、已构建的 `difftest/input-*/program.elf`、`result.json` 和类标识（守卫类编号、叶页级别 `leaf_level`）。旧 emu 备份：`difftest-xiangshan/emu-baseline-a13efc877-20261112/`（不要用来做主要数据）。
- 你有完整权限和网络。本机是共享机器、负载很高：**emu 并发 ≤ 4（两个实验合计 ≤ 8），求解线程 ≤ 8，不杀别人的进程，不碰 `.worktree/` 里 T1 的运行目录和 `scheduler/`**。输出放你的实验目录，不写 `/home`，磁盘（/data1）紧张，新增占用 ≤ 20GB。
- 不要做 git 写操作。停止条件：同一步 30 分钟无进展，或总用时超过 3 小时，停下写报告。
- `[PERF ]` 文本很大：用脚本解析后只保存非零项（键值对），原始日志可按需压缩或只保留抽样。

## E1：4KB 叶页类的 `[PERF ]` 类内分化（约 600 个 emu 用例）

目的：不重编、不求解，直接复用备份里已有的 ELF，验证信号。
做法：
1. 从备份 Sv39 LOAD 场景（合并 `corpus-judged.jsonl` 与 `step7|8` 的 `mutants.jsonl`）找出叶页级别为 4KB（`leaf_level=0` 或等价字段，先弄清字段含义）的守卫类，每类取 ≥ 3 个不同输入（有 8–9 个的类优先），共约 120 类 × 5 个输入 ≈ 600 例；要有对应的已构建 `program.elf`（没有就说明，不要自己重新构建，除非只需要把 `input-*/program.elf` 找出来）。
2. 用 `-W <N>`（N 取该 ELF 初始化阶段结束、被测指令之前的指令数，请用反汇编确认如何得到 N；各样本的 N 可能不同）清零后采集 `[PERF ]`，并抽 20 个样本各重复 3 次验证确定性（一致率）。
3. 解析并统计：
   a. 页表遍历相关计数器（LLPTW/PTW/PageCache 命中等）非零率；
   b. 类内分化：同一守卫类内不同输入的非零 `[PERF ]` 向量不完全相同的类占比，以及是哪些计数器造成了分化（是物理页号/PMA 区造成的，还是别的）；
   c. 跨类区分：正常、各级缺页、访问错误等不同类之间，`[PERF ]` 向量能否区分（基线）；
   d. 异常类（进 M 态）的计数器是否被截断（与正常类对比 `rob_exception_num` 一类计数器），如实记录；
4. 判断标准（先写下来再看数据）：① 页表相关计数器在 4KB 类中非零率 > 80%；② ≥ 15% 的守卫类出现类内 `[PERF ]` 分化；③ 同输入重复一致率 100%。给出“信号有用/没用/证据不足”的结论。若跨类能区分但类内全同，要明确指出这可能是样本里 x1 固定（页内偏移恒为 0）造成的（这时 E2 才是判断依据）。
输出目录：`exp/e1/`。

## E2：放开 x1，软偏好取点是否让类内 `[PERF ]` 分化更多（约 900 个 emu 用例）

目的：验证“类内取点不同会带来不同的硬件行为”。
做法：
1. 找到备份 Sv39 LOAD 场景里把 x1 固定为 0x20000000 的位置（场景配置、`--prestate` 选项或 isarch 的场景 JSON 等）。用与随机填值实验相同的 IR、场景配置和可用的 isarch 二进制（见 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-randfill-20261112/agents/rust_testcase_20261112/report-codex-randfill.md`：release 版 `isarch` 在该工作树的 `target/release/`，Z3 5.3.4 的 `LD_LIBRARY_PATH`/rpath 设置见报告；带 `--samples-random-seed` 选项做随机取值）。放开 x1，使基址寄存器成为符号字段，重新导出 30 个 4KB 叶页 Sv39 LOAD 守卫类的 corpus entry。**如果放开 x1 需要改 Rust 源码，先停下写报告说明需要改什么，不要自己改。**
2. 对每类取两组解点各 15 个（共 900 例）：
   - 组 N：无偏随机（`--samples-random-seed` 不同种子，让 Z3 `sat.phase=random` 随机取值）。
   - 组 B：贴近硬件边界的偏好取点：对 x1 低 12 位等增加约束或偏好，使页内偏移落在 `0xFF8..0xFFF`（跨 4KB 页）、`0x38..0x3F`（跨 64B 缓存行）、`0xF..` 等几个档位之一。优先用场景/CLI 已有的约束方式（如 `--prestate x1=...` 对位的约束）实现；若 CLI 不支持低位约束，用最简单的办法：对每个偏好档位指定若干具体页内偏移值，求解其余部分，并说明做法。
3. 构建 ELF（沿用 `difftest-xiangshan` 的现有回放脚本或 `.worktree/isla-testcase-20261112` 的 Rust L1 模块，哪个能用就用哪个，说明选了谁），上修复版 emu，用与 E1 同样的方法采集 `[PERF ]`。
4. 统计：每组独立的 `(守卫类, 非零 [PERF] 向量)` 桶数、组 B / 组 N 的比值（成功标准 ≥ 2.5×），能观察到的硬件现象（如 load 双发射/拆分、跨页双查表）；失败时判断是“求解掩码或汇编生成接错了”（先核对生成汇编里 x1 的页内偏移确实变了）还是“硬件信号无响应”。
输出目录：`exp/e2/`。

## 汇报

写好 `result.md`。最终回复先一句话结论，再给关键数字，不要超过 10 行；其余放在文件里。
