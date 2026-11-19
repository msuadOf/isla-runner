# 块 3：初始硬件观察复用（让各臂不再各自重放 64 个初始 corpus entry）

先读 `.claude/skills/use-codex/SKILL.md`、`AGENTS.md`（corpus/mutant 术语；"fuzz 主线只在 Rust isarch 内"；实验规矩）、`isla/AGENTS.md`、`exp/pagetable-loop/design.md`（尤其第四节"64 个初始重放如何处理"和第五节块 3）、`exp/fuzz-loop/status.md`、`exp/fuzz-loop/raw/observer.patch`。中文，先结论后细节，白话；术语遵循 corpus / corpus entry / mutant。

## 背景
fuzz loop 16 个单臂任务（10 分钟）中，8 个（LOAD 全部、STORE/42 等）把 600 秒全部耗在初始阶段：每个单臂进程都要对 64 个初始 corpus entry 重新认证、构造、在香山上重放（修复版、未修版、必要确认重放）。目标：**一次准备、各臂只读复用**，并支持中断恢复，这样单臂的时间都花在 mutant 上。

## 工作位置
从分支 `fuzz/feat/ablation-base-20261119`（commit 7cc31eb8）新建 isla 子模块工作树 `.worktree/fuzz-feat-initobs-20261119`，分支 **`fuzz/feat/initial-observation-reuse-20261119`**；先应用观察器修订 `raw/observer.patch`（修了 `agree=false` 仍显示 `bucket=agree` 的口径）。独立 `CARGO_TARGET_DIR`。不提交（Claude 之后审后统一提交）；不动其他工作树、T1 目录、sail-riscv。

## 做什么
1. 在 `src/isarch/fuzz/ablation.rs::run` 的初始循环、`ablation/baseline.rs` 的 `Observation/State::new` 及现有 I/O 中增加：**读取、完整性校验与断点恢复**。一个"准备"进程写，单臂进程只读；沿用 `all_selected` 的信号并集和原 entry 顺序；把"初始观察条数"与"完整且可复用条数"分开记录。
2. 每条完整观察用临时文件加原子重命名落盘；重启时核对具体前态、指令、期望、观察条件，只重跑缺失/不完整/不适用的条目。`sample_id` 不能单独标识输入。平台、模拟器行为、骨架、观察器、信号需求变化时，对受影响的硬件观察重新取证；模型输入由 judge 确认，二进制哈希只作来源记录，不当门槛（不要为核对到处算哈希）。
3. 新增可选 CLI/runtime 选项（名字自定）：`prepare-only`（只做初始观察并落盘）与 `reuse-initial <目录>`。未指定时行为与现在一致。
4. 并行度：现有 `execute_batches` 按 `runtime.workers` 并发，每批等最慢者。先计时区分 judge、编译、修复版、未修版、确认重放、批尾等待；在同一节点固定 `-T 32` 比较 workers=2/4 两档，数据显示批尾闲置明显才试有界工作队列（按输入序归集）。
5. TDD：测试覆盖冷启动、热启动、故意留一条未完成三种情况；热启动应启动零个初始 emu，缺一条只补一条；三次的第 0 例覆盖、已知例、分歧集合、首请求一致。`cargo fmt`；`cargo test --release --lib fuzz::ablation`；`cargo build --release --bin isarch -j 12`。不要过度测试。
6. Isla 通用性：不得在 Isla 代码、日志、测试里出现 RISC-V 具体名字；落盘格式只含通用字段（输入引用、观察结果、条件摘要）。

## 实验（走 scheduler；只放 public-4090server 与 preston，绝不放本机；回合内等结果）
- 复用 `exp/fuzz-loop/raw/scheduler/` 里单臂任务的模板（loader、工具链、冻结模型、缓存、runtime）。每任务写明程序限时与外限，T32，对照同 `-T`。
- 阶梯：先 8 个共同 entry 验证冷/热启动（120 秒/150 秒）；再对 LOAD、STORE 各跑一次完整 64 条的 `prepare-only`（给足时间，记录耗时，这是已知痛点）；再让 B0/B1/B2/T 单臂读取共同观察，各 10 分钟（程序限时 600 秒/外限 660 秒），LOAD、STORE 各四臂、种子 314159。记录单臂有效 mutant 数，与"各自重放"的 56/64 对比。
- 总时限 3 小时，到点收尾，未完成如实标注。数据够判断就提前取消。

## 交付
`exp/fuzz-loop/result-initobs.md`：顶部白话结论（准备一次多久、单臂能进入变异的时间提前了多少、有效 mutant 数对比、局限），然后数据与改动清单；原始数据放 `exp/fuzz-loop/raw/initobs/`。在 `exp/fuzz-loop/status.md` 末尾追加一段摘要（局部编辑）。

## 硬规矩
不留脱离会话的进程（`nohup`/`setsid`/`&`/自写等待脚本）；长任务交 scheduler；不另起 controller、不停 daemon；被网络安全误报打断时不要停手，换措辞继续。
