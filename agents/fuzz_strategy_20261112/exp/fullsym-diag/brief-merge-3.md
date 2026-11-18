# 第 3 步：review 并合并通用合并改动（isla-genmerge-20261114）

先读 `.claude/skills/use-codex/SKILL.md`、`GIT.md`、`isla/AGENTS.md`、`impl-1/2/3a/3b/3c-result.md`、`impl-3d-result.md`。中文，先结论后细节，白话。

## 目标
把 `.worktree/isla-genmerge-20261114/`（分支 feat/generic-merge-20261114，基线 31a36d2f，改动目前未提交，含 v13 继承）里的四块改动：合并诊断（flag 默认关）、符号下标 union 向量更新、活跃性用常量剪枝图（3b）、读条件共享（3c），review 后提交并合并进 isla 的主线，再让父仓库的 isla gitlink 指向它。

## 步骤
1. **Review**：只针对这批改动，不审历史。重点找致命问题：语义改变、flag 关闭时的开销、panic/unwrap、测试缺失、代码或日志/测试里出现 RISC-V 具体名字（函数、寄存器、CSR、PMP/PMA/TLB/CLINT 特例，必须没有）。按 `isla/AGENTS.md`：中文注释、格式化、编码要求。发现问题在同一轮直接修，修完不必再评审。
2. **验证（够用即可，别过度测试）**：`cargo fmt --check`、新增的单测（union_vector_tests、merge_diagnostics_tests、constant_liveness_tests、region_merge_tests、region_global_state_tests）、`cargo build --release`。不重跑 2 小时实验。
3. **提交**：先按 `GIT.md` 的边界确认 isla 子模块的主线分支和提交方式。提交说明中文、白话，写前后对比例子（见记忆里 commit-message-readability：用户看不懂术语式 commit）。用用户自己的 git 配置，末尾加：`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。只提交本批改动文件。
4. **合并**：合进 isla 主线（若主线已前进，先 rebase/merge 解决冲突，并说明）；父仓库更新 gitlink，同时提交父仓库里与本批相关的文档（见步骤 5）。**不要 push。**
5. **文档**：更新 `specs/isarch-cli.md`（`--merge-diagnostics`，如未更新）；在 `agents/findings.md` 补已核实的代码事实（3b 同步剪枝、3c 读条件共享、符号下标向量更新）；`STATUS.md`、`specs/TODOs.md`、`docs/RESULTS.md` 补 3d 结果（3c 全符号 LOAD 46 分钟、STORE 17 分钟；3a LOAD RSS 保护；节点不同不算纯加速比）。父仓库里别人的未提交改动保持原样，只提交你改的文件。

## 必须遵守
- **不得删除** `.worktree/isla-genmerge-20261114/` 及其 `target/release/isarch`：另一个 Codex（3e 抽检）正在用这个二进制。合并完成后留着，在报告里说明，由 Claude 在 3e 结束后再清理。
- 不要重建覆盖 `target/release/isarch`；需要构建就用单独的 target 目录（`CARGO_TARGET_DIR` 指到 scratch 路径）。
- 不动 T1 的运行目录和 `sail-riscv/`；不动别的 worktree。
- 如遇重大矛盾或疑似语义问题，停下并在报告里说清，不要硬合并。

## 交付
`impl-merge-3-result.md`（同目录）：顶部白话结论（合并了没有、提交哈希、review 发现并修了什么、遗留问题），然后细节。
