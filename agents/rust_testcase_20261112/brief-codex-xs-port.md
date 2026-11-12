# Codex 任务书 4：把上游修复 PR #6903 移植到最新 XiangShan，并整理成可推送的分支

中文汇报，先结论再数字（见仓库根 `GPT_SAY.md`）。用户要求：对照 PR，修复 XiangShan 里"叶页表项 PPN 超宽时访问错误抢占页错误"的问题，在用户 GitHub 账号 msuadOf 的 fork 里放一个分支，供我们后续差分实验使用（实验里这个已知问题不再触发）。**这不是向上游开 PR**，只是个人 fork 的实验分支。你**没有网络**，不能推送，我（Claude）负责推送；你负责代码、审查和本地提交。

## 材料（只读，除工作树外）

- 工作树：`/data1/baiyifan/workplace/isla-runner/.worktree/xs-r001-20261112`，分支 `local/port-pr6903-20261112`，基于上游 `kunminghu-v3` 的 511ca530d。里面已有我手工移植的**未提交**改动（`git diff`，只改 `src/main/scala/xiangshan/cache/mmu/TLB.scala`，16 行加、15 行减）。**只写这个工作树。**
- 上游原 PR 的 diff：`/data1/baiyifan/workplace/isla-runner/difftest-xiangshan/work/pr6903.patch`（针对旧版 TLB.scala，在最新版上冲突，因为上游把这段逻辑重构进了新类）；PR 引用本地的 `pr6903` 分支（提交 2fea71dca），`git show pr6903` 可看全文与描述。
- 我的移植补丁副本：`.../difftest-xiangshan/work/pr6903-port-511ca530d.patch`。
- 背景：差分测试里 XiangShan 对叶 PTE 的 PPN 高位（PTE[53:46]）非零且权限/A/D 不满足的访问，报访问错误（cause 5/7），按 RISC-V 特权规范应报页错误（13/15），NEMU 和参考模型报页错误。PR 的思路：页错误只被"页表遍历本身的访问错误"（pmp_af，perm.v 为假）压住，PPN 溢出产生的访问错误让位给页错误。

## 要做的事

1. **逐行对照 PR 与我的移植**：写一张对照表（PR 里的每一处改动 → 最新版里对应位置 → 是否一致、有无差异及原因）。最新版里这段逻辑在 `TLB.scala` 约 540–620 行的新类里（`perm.v.get` 是 Option）。
2. **全仓检查语义依赖**：搜索 `af`、`isFakePte`、`isNonLeaf`、`s1_pmp_af`、`hasPf` 等在 `src/` 下其他文件的使用（例如 PTW、L2TLB、`PtwBundles`、frontend/backend 对 `excp` 的消费），确认：① `isFakePte`/`isNonLeaf` 去掉 `!perm.af` 后，别处有没有依赖原语义；② 新增的 `!hasPf && !hasGpf_cur` 对 G 阶段与 MPT 检查（`HasMptCheck` 分支）的行为影响；③ PR 没改但本该一起改的地方（若有，列出，不要擅自扩大范围，写进报告由我决定）。每一项给出文件和行号。
3. **静态自检**：Scala 语法、括号、变量作用域（`hasGpf_cur` 在 `hasPf` 之后定义、在 `af` 输出之前使用）；不需要也不能完整编译（工作树没有子模块，真正的编译由随后的 emu 构建完成）。
4. **规范依据**：读仓库里能找到的 RISC-V 特权规范说明（`docs/` 或代码注释），在报告里引用页表遍历步骤的依据；找不到就写"未在仓库内找到，依据来自 PR 描述"。
5. **本地提交**（只有 1–3 没发现需要我决定的问题才提交）：
   - 把分支改名为 `fix-tlb-pf-over-ppn-af`（`git branch -m`）。
   - 提交信息用英文，格式遵循仓库 `CONTRIBUTING.md`（`type(scope): description`，写清改了什么与为什么）。标题例如 `fix(mmu): prioritize page fault over leaf PPN overflow access fault`；正文写：问题现象、规范依据、改动（pmp_af 与 ppn_af 的区分）、说明这是 PR #6903 对重构后 `TLB.scala` 的移植，并带上 `Refs: #6670, #6884, #6903`。末尾加 `Assisted-by: Codex:gpt-6.1-sol`（CONTRIBUTING 要求 AI 生成代码加此标签）。
   - **提交身份（硬性）**：必须用 `git -c user.name=msuadOf -c user.email=57826721+msuadOf@users.noreply.github.com commit ...`，**绝对不要使用全局 git 配置里的姓名和邮箱**；提交后用 `git log -1 --format='%an <%ae> | %cn <%ce>'` 验证作者和提交者都是 noreply 邮箱。
   - **隐私（硬性）**：提交信息、代码注释、分支名里不得出现内部项目名（isla-runner、isarch、Isla 等）、内部编号（R-XS-001）、本机路径、用户邮箱。
   - 不要 `git push`、不要访问网络。
6. 报告写到工作树根的 `port-report.md`，包括：对照表、全仓检查结果（逐项）、提交哈希与验证过的作者信息、没做到或有疑问的地方。

## 范围与资源

- 只改 `TLB.scala`（若全仓检查证明必须改别处，先停下写进报告，不要擅自改）。不碰别的 `.worktree/`、仓库根、`difftest-xiangshan/xiangshan`（主 XiangShan 目录正在构建）。输出放工作树内，不写 `/home`。
- 30 分钟无进展或总用时超过 90 分钟就停下报告。
