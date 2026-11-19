# PMA 迁入 riscv target：实施第 1、2 步（原样迁移 + 清理接口与新配置写法）

> 2026-11-15 用户后续决定：PMA 只用 `[[pma_regions]]`，`atomic`／`backing` 直接作为同表可选字段；本文的命名空间及双写提案已撤回。后续禁区复用现有内存数组约束和配套配置，不再增加调用前置条件接口；本轮不实施。本文其余内容保留其原调查／简报范围，当前交付见 [impl-1-result.md](impl-1-result.md)。

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`（中文、TDD、先写测试再写代码、cargo fmt、不加无用下划线、内部不变量直接 panic、不过度封装、先复用已有抽象）、本目录 `design.md`（尤其第 2、4、5、8 节），中文，先结论后细节，白话。

## 目标
按 design.md 第 5、8 节，把 RISC-V 专属的 PMA 配置类型、别名、解析、校验、IR 编码、符号 size 注入从 `isla-lib/src/config.rs` 与混合多架构的 `isla/src/isarch/target.rs` 迁到 `isla/src/isarch/target/riscv/`（pma.rs、mod.rs 等，目录结构按设计，必要时微调并说明），通用库只保留 TOML 装载、includes 合并、整数解析/区间校验等无 ISA 含义的工具。**步骤 1 是行为不变的迁移**；步骤 2 清理 Target 接口（不再暴露 `PmaRegionConfig`）并加新写法 `[[targets.riscv.pma_regions]]`（含 `atomic`、`backing` 元数据，atomic 只记录不编码；旧 `[[pma_regions]]` 原样兼容，两者同时出现报冲突）。

## 已拍板（用户与 Claude，2026-11-15）
- 旧别名语义原样保留（ram/rom/mmio/hole 的属性组合、解析顺序“别名底座→明细覆盖”），不要顺手改 rom 的可执行性或 mmio 的 coherent。
- 配置入口：保留旧 root 名作永久别名，新文档用 namespace。
- 低端非对齐：保持现有 no_fault，不换 alignment_fault。
- atomic：只记录硬件能力与 testcase 支持范围，不编码成不存在的 Sail 字段；Sail 无法表达的属性列“模型侧建议”，不改 Sail。
- 保留旧输出键 `pma_regions.<name>.size` 与 cache 的 `pma_sizes` 兼容，不改缓存数据格式（path cache schema 不变）。
- 本任务不实现禁区/调用前置条件（那是后续第 3–6 步），不动基础配置取值，不改 Sail、IR。

## 做法
1. 独立工作树：`.worktree/isla-pma-target-20261115`，从当前 isla 主线（`git -C isla` 的 `isarch` 分支最新提交）起，独立 `CARGO_TARGET_DIR`（如 `.tmp/pma-target/target`）。不动主工作区的未提交内容、T1 目录、其他工作树、`.tmp/` 里他人的二进制。
2. TDD：先把旧 `pma_regions_*` 的 parser／编码／符号注入测试移植或复制到新位置，确认它们先于实现失败（找不到新模块）再迁移变绿；补旧配置编码值逐项一致、旧/新写法等价、双写冲突、includes 整表替换、错误架构（ARM）拒绝 RISC-V 配置、符号 size 在 checkpoint 前注入且输出名/缓存恢复不变。迁移后在 isla 包里跑，不要把“isla-lib 里已无匹配测试”当成通过。
3. 用真实配置核对：`isla/configs/riscv64_xiangshan_fullsym.toml`（九段 PMA）旧路径与新路径解析出的 `zpma_regions` 编码值完全一致（对比解析后的值，不靠哈希）；`isarch` 基础命令能启动并读到该配置（小 smoke，不跑长实验）。
4. `cargo fmt --all`；只跑相关模块的定向测试和一次 release 构建；不跑全库、不跑 347 项、不做长时间性能实验。
5. 评审只限本次改动；发现致命问题当轮修，小问题记录即可。

## 边界与交付
不提交（由 Claude review 后合并）；不 push。交付 `exp/pma-target/impl-1-result.md`：顶部白话结论（迁了什么、旧配置编码是否一致、新写法怎么用、测试结果、遗留问题），并在 `agents/fuzz_strategy_20261112/status.md` 局部追加一句摘要。
