# 设计调查（只读）：端到端 fuzz loop 跑通，以及"由求解结果构造页表"

先读 `.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（corpus/mutant 术语；"fuzz 主线只在 Rust isarch 内"）、`isla/AGENTS.md`、`agents/fuzz_strategy_20261112/loop-design.md`、`exp/ablation/brief.md`、`exp/ablation/status.md`、`exp/fuzz-loop/plan.md`、`agents/rust_testcase_20261112/status.md`，再读代码：分支 `fuzz/feat/ablation-base-20261119`（工作树 `.worktree/isla-ablation-judge`，只读）的 `src/isarch/fuzz/`（尤其 `testcase.rs`、`testcase/`、`generation.rs`、`mutator.rs`、`sampling.rs`、`campaign.rs`、`ablation/`、`ablation_case.rs`、`isla-lib/src/executor/sample_random.rs`）。中文，先结论后细节，白话，多举具体例子。**只读：不改文件（除报告）、不跑 cargo/isarch、不提交 scheduler 任务、不为核对算哈希。** 你是 gpt-6.2-astra：不得再产生二级子代理；你可以把"只是读代码找事实"的部分自己直接做。

## 背景与用户的要求
用户希望：**带香山（XiangShan emu 硬件重放）把整个 fuzz loop 跑通**，并且 loop 要能**根据求解（SMT）得到的页表结果，把真实可执行的页表构造出来**。用户判断这件事比较难，请你想清楚。当前主线：Isla 对全符号前态（页表内容、satp、特权、PTE、地址等都是符号）做符号执行，导出 corpus entry（每个守卫类一个代表，含页表前态、指令、期望结果）；变异器在目标守卫类内重新求解整份输入，得到 mutant；汇编测试用例由 Rust 拼出（含 `initial_memory`、`initial_registers`、`satp` 设置等），在 XiangShan emu 上重放，和 NEMU/模型对比并取 `[PERF ]` 反馈。已知：上一轮 r5 里 B0 臂能跑完 mutant 的硬件重放，但初始 corpus 的重放占掉很多时间；旧平台地图造成的 `missing_trap` 分歧可忽略（用户决定先忽略 IR 与 XiangShan 的 mismatch）。

## 你要回答
1. **现状**：当前从"求解结果"到"可执行页表"这条链是怎样的？逐步写出（符号 PTE/页表地址 → 具体值 → `initial_memory` 写入 → satp/特权设置 → 访存指令的虚拟地址如何落到这些页表上），标出哪些环节已经能把求解出的页表原样构造、哪些环节有缺口或靠假设（例如页表页放置、重叠/别名、多层页表中间项、巨页/超级页、A/D/权限/PBMT/NAPOT 位、页表地址与程序/数据/初始内存区域冲突、地址超出 DRAM 或旧平台范围、符号地址取具体值时是否保证落在真实 RAM 内、satp ASID/模式）。给出具体代码位置（文件:行号）和 3 个具体例子（用 r5 里真实样本，路径在 `exp/ablation/raw/v3-r5/x-*/…/run/B0-seed-*/certified.jsonl` 与 `case-*/program.S`）。
2. **难点**：为什么"由求解结果构造页表"难？哪些约束必须由求解阶段保证（例如各级页表项物理地址互不冲突且不落进测试程序/trap handler/数据区、页表项指向的下一级表要在已写入的内存里、翻译后的物理地址要落在硬件真实 DRAM 内以免平台差异噪声……），哪些可以由构造阶段后处理（例如重新分配页表页的位置并改写上级 PTE）？比较两条路线：(A) 求解时就加上"可构造性"约束；(B) 求解后由构造器重定位/修补页表，并用 judge 重新认证语义；说明各自对守卫类覆盖、认证成本和正确性的影响，给推荐。
3. **跑通整条 loop 还缺什么**：从 corpus 导出 → 变异 → 求解 → 认证 → 构造用例 → 香山重放 → 反馈 → 回写 corpus，哪一段没有跑通或没有测试覆盖？分别给出证据（读代码、日志、已有结果）。初始阶段重放 64 个 corpus entry 占满 10 分钟这个问题怎么处理（并行度、缓存重放结果、分批）？
4. **方案与分块**：给出一份可交给 gpt-6.2-sol 实现的方案：分块（每块可独立实现与验证）、每块的文件范围、验收命令/测试、风险、以及"短测"设计（节点只用 public-4090server 与 preston，不放本机；时间阶梯从短到长）。Isla 通用性：不得在 Isla 代码里写 RISC-V 具体名字；页表格式相关的东西放配置/模型数据，指出现有代码里哪些已违反通用性或不得不放配置。
5. **要用户或 Claude 定夺的点**：列出选项与推荐，不要自行硬选。

## 交付
`agents/fuzz_strategy_20261112/exp/pagetable-loop/design.md`（若无写权限，就把正文完整放在最终回复里）：顶部白话结论（现状、难在哪、推荐路线、还缺什么、需要定夺的点），然后细节与例子。
