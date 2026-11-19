# 第 4 块收尾：review 并合并逐区域计时诊断

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`、`impl-4-result.md`、`impl-merge-3-result.md`（上次合并的做法）。中文，先结论后细节，白话。

范围：`.worktree/isla-timing-20261114`（基于 isarch@4c3557c4）里**最终保留**的改动，也就是只有逐区域计时诊断（查询优化已撤回，源码与 4c3557c4 一致，不要带入 `opt-tracked.patch`）。flag 关闭时必须零开销；代码、日志、测试里不得有 RISC-V 具体名字；中文注释、格式化、unwrap/expect 规则按 isla/AGENTS.md。

步骤：review（只针对本块改动，发现问题当轮修）→ `cargo fmt --check` 与相关定向测试（计时 2、诊断 6，及 merge_diagnostics_tests）→ release 构建（单独 CARGO_TARGET_DIR，别覆盖他人二进制）→ 提交到 isla 主线 `isarch`（若主线已前进，先合并处理冲突，说明）→ 父仓库更新 gitlink，只提交与本块相关的文档增量（`isla/specs/isarch-cli.md` 计时说明、`agents/findings.md` 补"区域外求解是最大共同成本、step_budget 是区域内最大浪费、通用查询复用改法负收益已撤回"、`docs/RESULTS.md`、`specs/TODOs.md`、STATUS.md 的 T2 段），保留他人未提交内容，不提交无关文件。提交说明中文白话，写前后对比例子，用用户自己的 git 配置，末尾加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。不 push。完成后按 worktree 生命周期删除 `.worktree/isla-timing-20261114` 及其分支，但先把小于 20MB 的证据复制到 `impl-4-evidence/` 同目录下已有位置（本目录），不要删消融实验的 `.worktree/isla-ablation-20261114`。不动 T1 目录、sail-riscv、其他工作树。

交付：`impl-merge-4-result.md`，顶部白话结论（合并了没有、提交哈希、review 发现并修了什么）。
