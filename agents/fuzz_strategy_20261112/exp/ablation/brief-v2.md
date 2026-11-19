# 反馈引导 fuzz 消融实验：新会话接手（第二版简报）

上一个 Codex 会话因反复断流被弃用，由你全新接手。**先读，再动手**：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（fuzz 主线只在 Rust isarch、corpus 术语）、`isla/AGENTS.md`、本目录 `brief.md`（原始目标与技术路径，仍有效）、`plan.md`（含 11-14/11-15 的用户补充）、`status.md`、`result.md`、`raw/integration-sources.json`、`agents/fuzz_strategy_20261112/loop-design.md`、`exp/perturb/counter-response.csv`、`exp/fullsym-diag/impl-3d-result.md`。中文，先结论后细节，白话，术语 corpus / corpus entry / mutant。

## 现状（已做，别重做；先核对再沿用）
- 独立工作树 `.worktree/isla-ablation-20261114`（未提交，含 L1 合法宽度、字段反馈、随机填值、PERF／entry 评分等 Rust 改动，已有若干单测通过）。继续在这棵树上做，**不要重建**，不动其他工作树、T1 目录、sail-riscv、scheduler 实现；构建用单独 `CARGO_TARGET_DIR`。
- 缓存：3c 全符号 LOAD／STORE DAG（`exp/fullsym-diag/impl-3d-evidence/`，以 `impl-3d-result.md` 为准）。第一阶段保留此缓存、非对齐关闭，缓存不加前态约束。
- **完整 class_cap=1 导出不可行**：LOAD 导出 4178 秒只完成 9 条路径，却已有 23551 个守卫类，全量约数百万类。历史上提交到 scheduler 的 `ablation-full-export-*` 任务作废，不要再提交完整导出。

## 本轮要做（按顺序）
1. **有界分层抽样得到初始 corpus**：在全部路径上均匀抽样（按路径步长、或每路径只取少量类），总量几千个 corpus entry 量级，尽量覆盖多的路径和异常类别。先核对 `sample_stride / path_cap / class_cap` 的实际语义再定参数，小规模试跑量出每类成本，再定总量。报告写清抽样方法、总类数估计、抽到多少、覆盖多少路径，并说明它**不是完整 corpus**。每个入选 entry 仍用 `--check-samples` 认证。
2. **硬件可执行子集过滤（Rust 内）**：模型内部错误／assert 终态直接丢弃（只记数量，能做成 isarch 通用导出选项最好，不写 RISC-V 名字）；其余不可在硬件执行的原因逐条记录数量／占比；L1 访存宽度 1/2/4/8。
3. **四臂实现与端到端小规模验证**：B0（无反馈按次轮转）、B1（现行字段反馈，Rust 等价）、B2（等维随机 PERF 子集）、T（DUT 纯脉冲信号 0/1/≥2 量化，剔除电平/延迟/占用累计，重点 LSU/DCache/Sbuffer/跨页拆分；另留不同源的留出信号只评估）。同一缓存、corpus、随机流种子、emu、预算。
4. **正式运行**：四臂 × LOAD/STORE × ≥2 随机种子 × 每组 2000 mutant。emu 用修复版 `difftest-xiangshan/xiangshan/build/emu`，已知问题检出用未修版 `difftest-xiangshan/emu-built-a-511ca530d-clang-unpatched-20261112/`（R-XS-001）。
5. **度量与报告**：留出信号覆盖随例数增长曲线、R-XS-001 首次检出例数、独立确认分歧数（需 judge 与重放确认）、各臂 corpus 增长、种子方差；样本太少不下结论。

## 运行方式（用户 11-14 决定：连接不稳，计算在本机跑）
- 实验计算直接在本机跑，**不走 scheduler**：单个任务 `-T 32` 一次一个，批量时同时最多 4 个；每个用 `systemd-run --user --scope -p MemoryMax=24G -p MemorySwapMax=0` 做内存保护。
- 不得留脱离会话的进程（`nohup`、`setsid`、`&`、自写等待脚本）；回合内等结果；单步 30 分钟无进展就停下并如实标注。
- 区分**真实运行时间**与会话墙钟，报告里分开写；不要把断连时间算进运行时间。
- 不要为"核对"算哈希；有效性靠 judge。不要过度测试，review 无致命问题即可。

## 过程与边界
- 每块先写失败测试、修后只跑相关测试和 `cargo fmt`；中文注释；防御式编程（内部不变量违反直接 panic）；不加无用下划线变量。
- Isla 代码保持通用，不写 RISC-V 具体名字；模型侧发现单列为建议。
- **不提交**（由 Claude 之后统一 review 合并）；git 写操作由 Claude 做。
- 需要用户或 Claude 定夺的设计问题，停下并写清选项和推荐。

## 交付
`exp/ablation/result.md`：顶部白话结论（有没有用、哪个信号/哪个臂更好、置信度、已知问题检出、局限），然后数据表与曲线描述；原始数据放 `raw/`；在 `agents/fuzz_strategy_20261112/status.md` 追加一段摘要（局部编辑）。同步更新 `status.md`（本目录）。
