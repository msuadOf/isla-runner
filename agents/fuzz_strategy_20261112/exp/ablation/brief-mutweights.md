# 变异字段权重配置 + 更均匀的变异分布（Rust isarch，新增选项，默认行为不变）

先读 `.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（corpus 术语、"fuzz 主线只在 Rust isarch 内"、实验规矩）、`isla/AGENTS.md`、`result-b0-r5-observations.md`、`agents/fuzz_strategy_20261112/loop-design.md`。中文，先结论后细节，白话。

## 背景（r5 的发现）
A 形态变异几乎每个 mutant 都同时改动二十多类字段（x/f/v 寄存器、satp、mstatus、mseccfg、…），只有 `pre.cur_privilege` 很少被改（LOAD 13/832、STORE 39/836），而改了特权级的 mutant 带来新留出签名的比例约 27%（基线约 4%，样本小、未受控）。用户的设计要求：**不把"偏向特权级"写死在代码里**；用一份配置文件控制"哪些字段更常被变异"，换配置文件就换偏好；同时希望把默认的变异分布调得更均匀。Isla 通用性：代码里不得出现 RISC-V 具体名字（寄存器、CSR、PMP/PTE 等），只认字段名模式。

## 工作位置
在 `.worktree/isla-ablation-judge`（分支上有尚未提交的消融流水线与预筛改动；你是此树的唯一写入者）里改 `isla/src/isarch/fuzz/mutator.rs` 及相关文件（先读 mutator.rs、options.rs、campaign.rs，确认 A 形态现在如何选字段）。单独 `CARGO_TARGET_DIR=target-judge-cost`。不提交，由 Claude 之后统一 review 合并。不动其他工作树、T1、sail-riscv。

## 步骤
1. **摸清现状并写出来**：A 形态现在每个 mutant 选多少个字段、按什么概率、各字段族（如 `pre.xN`、`pre.fN`、`pre.cur_privilege`、`read.N`、`$instruction.*`）的被改概率分别是多少。数据可以用 `raw/v3-r5/x-*/.../certified.jsonl` 的 `record.changes` 统计，也可以读代码推。结论写成简短表格。
2. **配置文件机制**：新增选项（如 `--fuzz-mutation-config <toml>`），配置项为"字段名模式（glob/前缀）→ 权重"，可选"每个 mutant 改动字段数的分布（或期望个数）"。未指定时行为与现在**完全一致**（回归测试保证：同种子同输入产生同样的 mutant）。模式匹配只用字段名，不出现模型专有名字（配置文件里写的特权级字段名是配置内容，不是 Isla 代码）。
3. **更均匀的默认分布**：设计并实现一个可选模式（如 `uniform-subset`：每个 mutant 从可变字段族里均匀随机取 k 个字段族，k 按配置的分布）。说明与现状相比的差别和理由，不替换现有默认。
4. **示例配置**放 `agents/fuzz_strategy_20261112/exp/ablation/mut-configs/`：`default.toml`（等同现状）、`uniform.toml`、`privilege-heavy.toml`（特权级权重大）、`guard-fields.toml`（只给 PTE 位、地址、特权、访问宽度相关字段高权重，字段名按样本里的实际命名写）。
5. **测试**：TDD。单测覆盖：配置解析、权重选择的统计分布（固定种子下大样本比例在容差内）、默认回归一致。`cargo fmt`；`cargo test --release --lib mutator -j 12`（或对应模块）、`cargo build --release --bin isarch -j 12`。不要过度测试。
6. **短测（走 scheduler，必须显式 `nodes`，只能 `public-4090server` 和 `preston`，绝不放 public-Super-Server）**：用 `raw/v3/` 里 r5 的任务模板（`v3-formal-*-r5-c64-b200-task.json`）派生，换上新二进制，B0 臂，同一父 corpus、同一种子，对比 default / uniform / privilege-heavy 三个配置。时间预算从 5 分钟起步（硬件重放约 28 个 mutant/分钟 preston、更慢的节点可能更少，1–2 分钟样本太少），数据不够再 10、20 分钟；每次提交前在日志写明程序限时与外限；探针一律 `-T 32`；对照用同一 `-T`；回合内等结果、不留脱离进程；数据够判断就提前取消。比较：每个 mutant 带来新留出签名的比例、留出签名数曲线、agree/分歧比例。
7. 评审只限本次改动；问题当轮直接修。

## 硬性规则
- 输出放数据盘；不提交；不算无谓哈希；不过度测试；单步 30 分钟无进展就停下写报告。
- 不得让 Codex 留下脱离会话的进程；长任务交 scheduler。
- 若发现需要用户或 Claude 定夺的设计问题，写进报告选项与推荐后继续做不依赖它的部分。

## 交付
`exp/ablation/result-mutweights.md`：顶部白话结论（现状分布、做了什么、短测数据说明了什么、局限），然后细节；原始数据放 `exp/ablation/raw/mut-weights/`。
