# 区域合并利用率第二轮：并入新基线，用无 SMT＋内存修复基线重测 nesting_limit 与 incompatible_state

## 背景（用户 2026-11-18 要求"去做"）
第一轮（result.md「区域合并利用率」）：有 SMT 短测里最大区域深度只有 6、nesting_limit=0，没复现无 SMT 长测里的嵌套回退（LOAD 3982/STORE 3687）和 incompatible_state（LOAD 4543/STORE 4876）。这两类回退只在无 SMT 模式长跑时出现，所以放宽深度的收益没数据。isarch 现已合入：配置统一迁移（旧字段不兼容）、无 SMT 开关（`[execution_limits.solver]`）、终态保存共享历史（无 SMT LOAD 5 分钟 RSS 峰 3.6 GiB，可长跑）。

## 工作树
`.worktree/isla-region-util-20261118`，分支 `perf/region-utilization-20261118`（已提交 0c985a9f，基于旧 fe2c9e08）。你可以在本树内 `git merge isarch` 并提交合并（不 push、不动别的分支）。

## 步骤
1. **并入新 isarch 并迁字段**：`git merge isarch`；本分支新增字段迁到新结构：`max_merge_depth`、`defer_range_proofs`、`defer_ctor_checks` → `[execution_limits.path_merge]`（原 region_options 位置删除、不兼容）；`region_step_budget` 现为 `path_merge.step_budget`：**本分支把默认改为关闭（-1）**，请确保合并后这个默认变化仍在（新 isarch 默认是 8192）；诊断仍在 `path_merge.diagnostics`；CLI 名不变。
2. **无 SMT 基线下的 A/B（先小后大）**：LOAD 与 STORE，`solver.no_smt=true`（沿用 raw/nosmt-2h-20261118 与 raw/nosmt-mem-20261118 的任务写法与七项配置，换本树二进制），同 T32、本机；对照 `max_merge_depth`=16（旧）/ 不限（新）、步数预算 8192 / 关：先 2 分钟、再 5、10 分钟（数据够判断就停）。回答：nesting_limit 是否出现、实际最大区域/事务深度分布、放宽后成功率/终态每分钟/RSS 变化、是否出现栈溢出或内存问题；`incompatible_state` 的细分（沿用已有诊断，区分构造子解包类）。产物是未认证候选，如实标注，不当验收。
3. 不处理构造子解包回退的修复（另有任务在查原因），只报告占比与位置。
4. 报告：数据、深度放宽是否有益、风险；不合入 isarch（我来决定）。

## 规则
- 只改本工作树；Isla 模型通用；防御性编程不写 fallback；中文；不用环境变量。
- 实验走 scheduler，本机（80 GiB scope、RSS≥70 GiB 取消），不指定 preston；本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务也在跑，由 scheduler 调度，不自行改 -T；定位类实验预算由小到大；不过度测试。
- 报告追加到 iter/result.md 新章节「区域合并利用率第二轮」，原始数据 raw/region-newbase-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。
