# 任务：让 fuzz 模式能"只给缓存就启动"：用缓存按策略生成初始 corpus，再进 fuzz loop；并产出 LOAD、STORE 的符号执行缓存

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。本任务会改 isla 的 Rust（用户已明确同意）。输出与日志放 /data1，不放 /home；求解并发 ≤ 8；同一步 30 分钟无进展停下写报告。不要过度测试：相关单测通过 + 一次 LOAD、一次 STORE 的真实验证即可。

## 用户确认的目标流程
1. **符号执行**：对 clause（LOAD、STORE）探索一次，写出二进制 DAG 缓存（同时可读 JSON）。
2. **fuzz 模式用缓存启动**（读缓存，跳过符号执行）：先**按策略生成初始 corpus**（`class_cap=1`，每个守卫类取一个代表，已有的枚举/代表导出逻辑），再开 fuzz loop。命令行要能**跳过"生成 corpus"这一阶段**（已有 `--fuzz-corpus` 就直接用它）。
3. fuzz loop 对生成的 testcase 的执行：由 Rust 通过 scheduler 派到远端，或用命令行改为纯本机原生执行（这部分已由 L2/L3 工作在 `.worktree/isla-testcase-20261112` 做好，**不在本任务里重做**，也不要合并它）。

## 现状（上一轮 `exp/cache-v2/result.md` 已查清，请先读它和 `plan.md`、`inputs/`）
- 带缓存读写的代码在 `.worktree/isla-integration-20261110`（分支 `feat/isarch-integration-20261110`，R9 已验收）等集成树；randfill/testcase 两个树没有缓存功能。
- 缺口：`fuzz` 模式强制要 `--fuzz-corpus`（`src/isarch/fuzz/options.rs::Options::parse`、`mod.rs::Session::new` 拒绝空 corpus）；缓存读取分支在 `src/isarch/exec.rs::run_symbolic_execute_with_target` 里恢复后直接调 `fuzz::run` 并提前返回，绕过终态收集器里的 `class_cap=1` 枚举；`samples.rs::SampleOptions::validate` 限制缓存读取只能配 fuzz。
- 该报告给出的最小方案：普通/ fuzz 缓存读取分支里，恢复 Target 和路径后直接用既有的守卫枚举（`isla-lib/src/executor/merge_enumeration.rs` 及并行实现，抽出可接收检查点与守卫记录的共用入口）、`SamplePath::materialize`、`isa_state`、`SampleOutputs` 生成每类一个代表；实施前须核对帧信息（如 `pure_definitions`）能否从缓存里的 trace 推导，不能假设够用。

## 要做
1. **建新工作树**：`git worktree add -b feat/cache-fuzz-20261112 .worktree/isla-cachefuzz-20261112 feat/isarch-integration-20261110`（如该分支的 R9 二进制实际由包含未提交改动的树构建，先查清、在报告里写明，必要时把那些改动对应的内容带上；不要改动原树）。只在新工作树改代码。
2. **实现**：fuzz 模式带 `--path-cache-read` 且没有 `--fuzz-corpus` 时，用缓存生成初始 corpus（class_cap=1，沿用 `--fuzz-...` 现有选项命名风格，增加"跳过生成/复用已有 corpus"的开关或沿用 `--fuzz-corpus` 存在即复用的语义，二选一并在文档写明）；生成的 corpus 必须经 judge 认证（`--check-samples` 同款）。先写失败测试再实现；保留 `cargo fmt`、不过度封装、不引入 Python。
3. **生成缓存**：LOAD、STORE 各探索一次并写缓存。命令**不得出现任何 `--prestate`、`--instruction-bits`、x1 钉死或 PPN 偏好**；`--clause=LOAD|STORE`、`--path-merging solve-state`、`--tastic qfaufbv`、`-T 8`。Sv39 先做；翻译模式如何设置请读现行文档，若只能靠 satp 前态，则停下报告，不要加 `--prestate`。缓存放 `exp/cache-fuzz/{load,store}/`，记录类数、文件大小、探索耗时、models/errors/timeout。
4. **验证**：用缓存启动 fuzz，不重新探索，得到的守卫类身份集合 `(scenario_config_id, path_signature, guard_vector)` 与现场探索一致；抽查 corpus entry 过 judge；记录读缓存启动耗时 vs 探索耗时；再跑 ~50 个 mutant 的小冒烟（本机原生，不接 emu 也可，只要确认 loop 能转）。
5. 把缓存拷到 public-4090server 并在那里用缓存启动一次（走 scheduler/ 基础设施或 `.claude/skills/remote-run/SKILL.md`，不要自己写 ssh 脚本）。

## 交付
`exp/cache-fuzz/result.md`：①一句话结论 ②改了什么（文件、命令行选项）③数据（类数、大小、耗时、验证）④风险/未测（尤其：哪些前态仍被配置固定；缓存里帧信息够不够）。最终回复 ≤ 10 行。不做 git 提交（除第 1 步建工作树）。
