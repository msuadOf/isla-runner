# Codex 任务书 3：XiangShan R-XS-001 的上游修复与 PR（全流程）

你负责这件事的全流程：调查、修复、验证、按社区规则提交 PR。中文汇报，先结论再数字（见仓库根 `GPT_SAY.md`）。用户已明确授权你创建 fork、推送分支、开 PR；但下面的"停止条件"优先。

## 问题

我们的差分测试里，XiangShan 的一个已上报问题（内部编号 R-XS-001）：叶页表项的 PPN 高位（PTE[53:46]）非零时，XiangShan 报访问错误（access fault，LOAD cause 5 / STORE cause 7），而按 RISC-V 特权规范，页表遍历中权限、A/D 位不满足应报页错误（page fault，cause 13 / 15）。内部分析认为原因是 `TLB.scala` 里的 `!af` 掩码使遍历第 6–9 步的权限/A/D 页错误让位给叶 PPN 溢出的访问错误。

内部材料（只读）：`difftest-xiangshan/paging_fuzz.py` 的 `KNOWN_MISMATCH_RULES` 与 `reported_xs_ppn_fault`（约 24–28、400–425 行）；`isla/agents/path_merge_call_support/fuzz-step4.md`、`fuzz-step7.md` 有三方 cause 数据；`agents/findings.md` 搜 `ppn`/`af`。已有 emu：`difftest-xiangshan/xiangshan/build/emu`（源码 a13efc87，MinimalConfig）。

## 用户的提示

用户建议查看 **kunminghu v2**：那个分支这个 bug 可能少一些。请调查这个 bug 在以下上游分支是否存在：当前 checkout 所在的 `kunminghu-v3`（master 线）、`kunminghu-v2`（若存在），以及上游最新提交。**先查源码和上游 issue/PR，再决定要不要建 emu**。

## 步骤

1. **只读调查（先做）**：
   - 看上游是否已有人报告或修复（`gh issue list`/`gh search issues`/`gh pr list` 在 OpenXiangShan/XiangShan 里搜 PPN、access fault、page fault priority、`af`、TLB 等）。
   - 读 `CONTRIBUTING`、PR 模板、提交信息规范（commit message 格式、是否要 Signed-off-by、目标分支、CI 要求）。
   - 在各分支的 `TLB.scala`、页表遍历相关源码里定位 `!af` 掩码，写清楚：哪里导致优先级错了、v2 与 v3 的差别。
   - **停止条件**：如果上游已修复/已有同样的 PR，或你判断规范并不要求 page fault 优先（请给出规范原文依据，RISC-V 特权规范的页表遍历第 5–9 步及访问错误条款），**不要开 PR**，写报告说明并停下。
2. **修复**：在独立工作树里改。工作树 `/data1/baiyifan/workplace/isla-runner/.worktree/xs-r001-20261112`（已建好，HEAD 在 a13efc877，是主 XiangShan checkout 的 worktree；你可在里面建分支、fetch、提交）。目标分支按社区规则选（通常基于上游最新的目标分支，不是 a13efc87）。改动最小，只修这一个问题。
3. **验证**：
   - 用最小的验证程序复现：构造一个叶 PTE 同时带 PPN 高位非零和权限不足（或 A 位未置）的 `ld`/`sd`，在修复前 emu 报 cause 5/7，修复后报 13/15，并与 NEMU（difftest 参考）一致。内部已有的回放程序可参考 `difftest-xiangshan/paging_replay.py`（Python，仅作参考）。
   - 重新构建 emu 很耗资源：用 MinimalConfig，verilator 并行 ≤ 16；**新增占用不得超过 40GB 磁盘**（/data1 仅剩约 170GB）；构建超过 2 小时无进展就停下报告。
   - 跑上游要求的相关回归（至少 TLB/MMU 相关测试，按社区规则）；跑不动就如实写"未测"。
4. **提交 PR**（只有 1 的停止条件未触发、3 的验证通过才做）：
   - `gh repo fork OpenXiangShan/XiangShan`（若无 fork），推到用户账号下的 fork 分支，再开 PR；PR 标题、描述、提交信息**用英文**，格式遵循社区规则。
   - 描述写：现象、规范依据、根因、修复、复现与测试结果、对其他分支的影响。
   - **隐私规则（硬性）**：PR、提交信息、issue 评论里**不得出现**内部项目名（isla-runner、isarch、Isla 等）、内部编号（R-XS-001）、用户姓名、邮箱、本机路径。提交使用 GitHub 的 noreply 邮箱（用 `gh api user --jq '.id,.login'` 取得，格式 `<id>+<login>@users.noreply.github.com`），只在该 worktree 的本地 git 配置里设置，不动全局配置。复现程序只写成通用的汇编/测试，不提差分测试框架。
   - 开出 PR 后，用 `gh pr view` 核对内容、CI 状态，并汇报 PR 链接。后续的 review 回复先不做，等用户指示。

## 范围与资源

- 只写 `.worktree/xs-r001-20261112`。不碰别的 `.worktree/`（T1 正在运行）、`scheduler/`、仓库根、`isla/`。不改主 XiangShan checkout（`difftest-xiangshan/xiangshan`）的工作树，不改已有的 `build/emu`。
- 输出和日志放该工作树内（在 `/data1`），不写 `/home`。
- 停止条件：同一步 30 分钟无进展；总用时超过 5 小时。

## 汇报

先一句话结论，再列：各分支（v2、v3、最新上游）该问题是否存在及依据；上游是否已有相关 issue/PR；修复内容；验证数据（修复前后 cause、与 NEMU 对照、跑了哪些回归）；PR 链接（或不开 PR 的原因）；未测与风险。最终报告也写到该工作树的 `r001-report.md`。
