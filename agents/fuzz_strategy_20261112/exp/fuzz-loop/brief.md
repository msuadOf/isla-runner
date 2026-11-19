# 用 fuzz loop 跑起来：比较不同反馈量的效果（含找新分歧）

先读 `.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（corpus/mutant 术语、"fuzz 主线只在 Rust isarch 内"、实验规矩）、`isla/AGENTS.md`、`agents/fuzz_strategy_20261112/loop-design.md`、`exp/ablation/status.md`、`exp/ablation/result-b0-r5-observations.md`、`exp/ablation/result-mutweights.md`、`exp/ablation/raw/mut-explore/mismatch-report.md`、`exp/ablation/brief.md`（四臂定义）。中文，先结论后细节，白话；术语遵循 corpus / corpus entry / mutant。

## 目标
在现有消融流水线（`isla/src/isarch/fuzz/`，四臂 B0 无反馈 / B1 现行反馈 / B2 随机等维度计数器 / T 实验臂）上，真正把带反馈的 fuzz loop 跑起来，看不同反馈量对 corpus 增长、留出信号覆盖、新分歧数的效果，并找出变异方向的数据。上一轮只跑了 B0。

## 范围决定（用户，本任务照做）
- **忽略 IR 与 XiangShan 的 mismatch**：不等新 IR，不追旧平台地图造成的 `missing_trap`（Sail 期望访存 access fault、硬件 cause=0、地址落在旧 PMA 外的 DRAM 或设备区那类，见 mismatch-report.md）。统计"新分歧"时把这一类按 `isla_cause∈{5,7} 且 xs_cause=0` 标成平台差异并排除，单列计数，不当作收获；同时修正观察器里"bucket=agree 但 agree=false"（STORE 238 个）的口径，统计一律以 `agree` 字段为准。
- 变异沿用 legacy 默认（上一轮短测里它新签名率最高）；权重配置可用于补充对照，但不作主线。

## 工作位置与分支
- isla 子模块工作树：从 `fuzz/feat/ablation-base-20261119`（commit 7cc31eb8，在 `.worktree/isla-ablation-judge`，含消融流水线、预筛、变异权重配置）新建工作树 `.worktree/fuzz-exp-loop-20261119`，分支名 **`fuzz/exp/loop-feedback-20261119`**。实现性改动（若需要）另开 `fuzz/feat/<名字>` 分支。独立 `CARGO_TARGET_DIR`。不提交（由 Claude 之后审后统一提交合并）；不动其他工作树、T1 目录、sail-riscv。
- 记录放 `agents/fuzz_strategy_20261112/exp/fuzz-loop/`：`plan.md`（先写，含目标、步骤、验证、未决）、`status.md`（摘要型，随进度更新）、`result.md`（交付）、原始数据 `raw/`。

## 做事方式（必须）
- **用多个 subagent 并行**：例如一个负责审四臂在当前代码里是否端到端可跑（B1/B2/T 的签名、选择、k 连发是否已实现并有测试）、一个负责准备并提交实验、一个负责统计与分析脚本。给每个 subagent 明确目标、可写文件和交付格式，不要两个同时改同一文件。
- **遇到困难的代码实现（比如 T 臂的信号读取与量化、反馈计分与连发逻辑出现难点）时，可以用 `gpt-6.2-astra` 子代理帮忙实现**；astra 不许再产生二级子代理。
- 不要过度测试；review 无致命问题即可；不为"核对"算哈希。

## 步骤
1. **摸清现状（≤20 分钟）**：四臂哪些已实现、哪些缺；T 臂的信号选择（候选来自 `exp/perturb/counter-response.csv`：LSU/DCache/Sbuffer/跨页拆分层面的脉冲信号，量化 0/1/≥2，剔除电平/延迟/占用累计）和留出信号是否已落地。缺什么补什么，写进 plan.md。
2. **补齐实现**（若有缺）：TDD；只加通用能力，Isla 代码里不出现 RISC-V 具体名字（信号名、字段名放配置/数据里）。
3. **阶梯式跑实验**：每臂 × LOAD/STORE × 种子 314159（再加 42 作为复核），先 5–10 分钟短测拿数据、看到趋势再放宽到 20、30、60 分钟；只有已证明有效的才放长。**整个任务总时限 3 小时**（从开始计时），含实现、实验和汇报；到点就收尾，未做完的如实标"未完成"。数据够判断就提前取消。每次提交前在日志里写明程序限时与外限，探针一律 `-T 32`，对照同一 `-T`。
4. **度量**：留出信号覆盖数随 mutant 数的增长曲线；corpus 增长（新增 corpus entry 的条件是带来新覆盖）；各反馈量下每个 mutant 的新覆盖比例；排除平台差异后的独立新分歧数（正式分歧需 judge 与重放确认）；各臂 B0 vs B1 vs B2 vs T 的差别及置信度（样本少就明说"线索"）。再分析：哪些变异（改了哪些字段族）更容易带来新覆盖，给出变异方向线索。

## 机器与调度（硬规矩）
- 实验**一律走 scheduler**（`scheduler/scripts/append_queue.py`，全局唯一 id，queue 项必须写 `nodes`）；**只能用 `public-4090server` 和 `preston`，绝不放本机 public-Super-Server**，也不在本机直接跑 isarch/emu 实验（编译 cargo 可以在本机）。4090 一次只跑一个 T32 任务，两台节点可并行，合理分配。
- Codex 不留脱离会话的进程（`nohup`/`setsid`/`&`/自写排队脚本）；长任务交 scheduler，回合内轮询 scheduler 状态到出结果、写入报告后才结束回合。不另起 controller、不停 daemon。远端用已冻结的 emu 包和任务模板（参考 `exp/ablation/raw/v3/` 与 `raw/mut-weights/` 里的 task.json 模板）。
- 取数用 `scheduler/scripts/manage_data.py fetch --destination <新目录>`（目标必须不存在，结果是 tar.gz，需要自己解开到新目录）。

## 交付
`exp/fuzz-loop/result.md`：顶部白话结论（哪个反馈量更好或无差别、置信度、变异方向线索、有没有新收获、局限、总用时），然后数据表与曲线描述（给图）；同步在 `agents/fuzz_strategy_20261112/status.md` 追加一段摘要（局部编辑）。任务总时限 3 小时。
