# review 并合并非对齐改动（feat/misalign-20261115）进主线

先读 `.claude/skills/use-codex/SKILL.md`、`GIT.md`、`isla/AGENTS.md`、`exp/pma-target/impl-misalign-result.md`。中文，先结论后细节，白话。

## 目标
`.worktree/misalign-20261115`（分支 feat/misalign-20261115；父 775031d4，sail-riscv 1c44b505，isla 83b66fd8）review 后合并进各仓主线：sail-riscv 主线、isla 主线 isarch、父仓库 master（更新 gitlink）。用户决定：非对齐属全符号主线，直接合，不单独分支。**原子分支 feat/atomic-20261115 不得混入、不得合并。**

## 步骤
1. review 只针对这批改动：重点找语义变更（Sail 已实现的标准行为被改？LR/AMO/SC 路径被碰？取指/CBO 对 translateAddr 的兼容）、旧平台/默认配置回归、Isla 通用性（isla 侧不得出现 RISC-V 特例）、编码与注释规范。发现问题当轮修，不必再评审。
2. 按 `GIT.md` 的边界确认各子模块主线与提交方式；主线若已前进（如 sail-riscv 有他人提交），先 merge/rebase 并说明。提交说明中文白话、带前后对比例子，末尾 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`，用用户自己的 git 配置。只提交本批改动文件。
3. 合并后父仓库更新 gitlink；文档（STATUS.md 对应条目、agents/findings.md 的已核实代码事实、specs/TODOs.md/docs/RESULTS.md 的验收）补一笔，别人未提交的改动保持原样。
4. 注意：合并后主线上的严格 IR 来源需与新 Sail 一致；在报告里写明谁需要重新生成 IR（如 T1 运行、超时攻坚、消融用的 IR）及影响，不要擅自覆盖他们的 IR 或运行目录。
5. 全符号 `list-instructions` 报 `No SMT model found` 是既有问题，只在报告里列出，不修。
6. 合并完成后删除 `.worktree/misalign-20261115` 及其分支（先确认 scheduler queue.json 没引用其中文件）。**不要 push。** 不动其他工作树、T1 目录、`.worktree/isla-timeout-20261115`。

## 硬性规则
不得留下脱离会话的进程；需要长任务走 scheduler 并回合内等结果；单步 30 分钟无进展停下汇报；不要过度测试。

## 交付
`exp/pma-target/impl-misalign-merge-result.md`：顶部白话结论（合了没有、各仓提交哈希、review 发现并修了什么、谁要重生成 IR、遗留）。
