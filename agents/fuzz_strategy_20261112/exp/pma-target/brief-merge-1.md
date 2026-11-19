# PMA 迁入 riscv target：review 并合并（第 1、2 步）

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`、`impl-1-result.md`、`impl-1-review.md`、`exp/fullsym-diag/impl-merge-4-result.md`（上次合并的做法）。中文，先结论后细节，白话。

范围：`.worktree/isla-pma-target-20261115`（detached HEAD，基线 isarch@a9c1181a，改动未提交）里的 PMA 迁移：只保留 `[[pma_regions]]` 一种写法，解析/编码/符号 size 在 `src/isarch/target/riscv/`，通用库不认识 PMA；`atomic`、`backing` 为同表可选字段；缓存/输出键兼容。

步骤：
1. review（只针对本次改动，不审历史）：重点找致命问题——行为改变（旧配置编码必须逐字段一致）、panic/unwrap 规则（内部不变量直接 panic，符合 isla/AGENTS.md）、测试缺失、isla-lib 里是否仍残留 RISC-V 专属 PMA 内容、代码/日志/测试里的模型专用名字是否只在 riscv target 内、中文注释、cargo fmt。发现问题当轮直接修，修完不必再评审。
2. 验证（够用即可）：`cargo fmt --all --check`、PMA/相关定向测试、release 构建（独立 CARGO_TARGET_DIR，别覆盖他人二进制，如 `.tmp/pma-target/target`）、用 `isla/configs/riscv64_xiangshan_fullsym.toml` 做一次真实配置启动检查。不跑全库、不跑长实验。
3. 提交到 isla 主线 `isarch`：先确认主线现在的提交（可能已被 T1 推进，如已前进先合并/rebase 并说明冲突处理，不重写他人历史）；提交说明中文白话，写前后对比例子；用用户自己的 git 配置；末尾加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`；只提交本批改动文件。**不 push。**
4. 父仓库更新 gitlink 并提交与本批相关的文档增量（`isla/README.md` 里的 PMA 说明如已改动随 isla 提交；`agents/findings.md` 补"PMA 配置与编码已归入 riscv target、旧 [[pma_regions]] 永久兼容、模型侧缺口（AMO 无 atomic_support、SC 写回丢 StoreConditional、非对齐先拆分再查 PMA）"，`specs/TODOs.md`、`STATUS.md` T2 段同步，保留他人未提交内容，不提交无关文件）。
5. 合并完成后删除 `.worktree/isla-pma-target-20261115`（小证据先复制到 `exp/pma-target/impl-1-evidence/` 已有位置），不要动其他 worktree、T1 目录、sail-riscv。

交付 `exp/pma-target/impl-merge-1-result.md`，顶部白话结论（合并了没有、提交哈希、review 发现并修了什么）。
