# 反馈引导 fuzz 消融实验（全符号缓存 → 初始 corpus → 四臂对照）

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（尤其"fuzz 主线只在 Rust isarch 内"、corpus 术语）、`isla/AGENTS.md`、`agents/fuzz_strategy_20261112/loop-design.md`、`ideas/out-carbon-fb-general.md`、`ideas/out-carbon-fb-mem.md`、`exp/perturb/result.md` 与 `counter-response.csv`、`exp/cache-fuzz/result.md`、`exp/fullsym-diag/impl-3d-result.md`、`exp/feat-rust/brief.md`、`exp/mutator-simplify/brief.md`、`exp/pathid-free-x1/brief.md`（它们的 codex.log 看是否做完）、`agents/rust_testcase_20261112/status.md`。中文，先结论后细节，白话；不要晦涩名词。术语遵循 corpus / corpus entry / mutant。

## 目标
长期目标：回答"用微架构/RTL 反馈信号引导 fuzz 到底有没有用、哪些信号有用"。本任务做第一轮完整消融：在固定的 LOAD、STORE 子句上，用**全符号 DAG 缓存**（不钉 x1、satp 等）导出初始 corpus，跑四臂对照，给出数据和判断。

## 技术路径（已定，不要自行换方案）
- **只用 Rust isarch**（`isla/src/isarch/fuzz/`）。Python 脚本不开发、不扩展；若需解码或调度，迁到 Rust。工作在新工作树 `.worktree/isla-ablation-20261114`（从当前 master 起，isla 子模块在 `isarch@4c3557c4`，已含通用合并改动）。不动主工作区已有未提交内容，不动 `.worktree/isla-genmerge-20261114/`、`.worktree/isla-timing-20261114`、T1 运行目录、`sail-riscv/`。构建用单独 `CARGO_TARGET_DIR`。
- **缓存**：全符号 LOAD／STORE 的 3c DAG（3d 产物，在 `exp/fullsym-diag/impl-3d-evidence/` 下的 fetched 目录，含双格式缓存，以 `impl-3d-result.md` 与 provenance 为准找）。用 isarch 的读缓存导出入口生成初始 corpus（class_cap=1，每个守卫类一个 corpus entry）。3d 里导出按 10 分钟外限退出只得到 60／66 份：**本轮要给足时间、必要时分段或并行，导出完整 corpus**，并记录耗时（这是已知痛点，顺手摸清瓶颈、提出缩短办法，但不为此扩大改动面）。judge 用 `--check-samples` 认证，不靠哈希。
- **四臂**（统一同一缓存、同一初始 corpus、同一随机流种子、同一 emu 与预算）：
  - B0：无反馈（按次数轮转）。
  - B1：现行反馈（Sail 侧 PTE 字段取值桶 + mismatch 签名；其中依赖 `tools/fuzz/value_features.py` 的解码迁到 Rust，行为保持等价）。
  - B2：等维度随机 `[PERF ]` 计数器子集（与 T 同样多的信号个数，随机选，防"桶多"假象）。
  - T：实验臂，用 DUT 侧纯事件脉冲信号做签名（按 0/1/≥2 量化），**剔除电平／延迟／占用累计**。信号怎么选：以 `exp/perturb/counter-response.csv` 里确认响应过 mutant 的脉冲计数器为候选，MMU 计数器响应很弱，**重点找 LSU／DCache／Sbuffer／跨页拆分层面的信号**；选 T 臂信号后，另留一组**不同源的留出信号**只用于评估，不进反馈。
  - 反馈采用方式：新签名出现 → 该 corpus entry 加分并连发 k 个 mutant（A／B 形态各半）；新增 corpus entry 的条件仍是带来新覆盖。按现有 `feedback.rs`／`campaign.rs` 的结构实现，Rust 里加 DUT 信号读取（emu 的 `[PERF ]` 输出）。
- **规模**：每臂每子句（LOAD、STORE）2000 mutant。emu 用修复版（`difftest-xiangshan/xiangshan/build/emu`，本机四并行约 76 cases/分钟）。已知问题检出度量用未修版 emu（`difftest-xiangshan/emu-built-a-511ca530d-clang-unpatched-20261112/`，R-XS-001）。
- **度量**：留出信号覆盖数随例数的增长曲线；R-XS-001 首次检出例数；独立新分歧数（正式分歧需 judge 与重放确认）；各臂 corpus 增长。每臂至少 2 个随机种子，能多则多，报告方差；样本太少不下结论。
- **运行**：长跑一律走 scheduler（`scheduler/scripts/append_queue.py`，全局唯一 id，30m/2h 等外限），不另起 controller、不停 daemon、不占用 T1 的节点；实验只在一台机器跑一次；回合内等结果，不留脱离进程。T1 重跑正在占用节点，若排队很久就如实记录，不要抢。
- **平台前置**：Sail 平台是否开非对齐，按"能配置就对齐 XiangShan"，先核对配置项与 NEMU 一致性；若改动超出本任务范围，记录并单列，不擅自改标准行为。MMIO／Flash 落点作为第二阶段，不做。

## 过程要求
- 先写 `exp/ablation/plan.md`（目标、范围、热点文件、步骤、验证、未决问题）和摘要型 `status.md`；实现分块，每块写简短结果；不要过度测试（review 无致命问题即可，小问题后续再修）。
- 发现与本任务无关的问题只列出，不修。
- 不提交（由 Claude 之后统一 review 合并）。不要为"核对"算哈希。
- 如遇需要用户或 Claude 定夺的设计问题，停下来在报告里写清楚选项和推荐，不要硬选。

## 交付
`exp/ablation/result.md`：顶部白话结论（有没有用、哪个信号／哪个臂更好、置信度、已知问题检出情况、局限），然后数据表与曲线描述；原始数据放 `exp/ablation/raw/`。同时在 `agents/fuzz_strategy_20261112/status.md` 追加一段摘要（局部编辑，不覆盖他人内容）。
