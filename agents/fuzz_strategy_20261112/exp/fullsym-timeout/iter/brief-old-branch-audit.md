# 只读核对：旧分支是否已被 isarch 覆盖（可删/应保留）

## 规则
只读：不改文件、不删分支、不跑 cargo/isarch、不用 scheduler；只用 git、rg、阅读。报告写到 `$D/raw/old-branch-audit-20261119/report.md`（目录先创建，路径绝对）。中文、先结论后表格。单步 30 分钟无进展停下。

## 范围（Isla 仓库 `isla/`，对照基线 `isarch`）
exp/merge-all-candidates-20261118、exp/on-demand-solve-20261118、exp/pure-summary-20261117、feat/linearize-tri-strategy-grafted、feat/witness-randomization、fix/fullsym-defer-exit-check-20261117、fix/fullsym-eager-join-20261118、fix/fullsym-lazy-z3-scope-20261117、fix/fullsym-loop-segment-20261116、fix/fullsym-no-budget-20261117、fix/fullsym-no-smt-20261117、fix/fullsym-pma-query-20261117、fix/pmp-judge-samples-20261117、perf/ctor-unpack-20261118、perf/merge-poison-slots-probe-20261118、perf/region-filtered-exception-20261118。
**不在范围（不要碰）**：feat/atomic-*、fuzz/*、perf/arm-error-leaf-*、perf/fold-const-cond-*、perf/merge-concrete-values-*、perf/candidates-*、perf/load-dag-*、perf/translateaddr-*。

## 每个分支回答
1. `git log isarch..B` 与 `git diff --stat $(git merge-base isarch B) B` 列出它独有的非文档改动（`agents/`、`docs`、`*.md` 单列）。
2. 对每条独有的**代码/配置/测试**改动，判断 isarch 上是否已有语义等价实现（可能是重新移植，不是同一提交，所以不能只靠 `git cherry`）：给出 isarch 侧对应的文件:函数或提交号作为证据；没有等价实现的逐条列出，并说明它有没有价值（性能数据、结论为"无收益"的实验请标明，数据在哪个 result.md 章节）。
3. 是否含环境变量开关（`ISLA_*`、`std::env::var`）——列出。
4. 结论三选一：**DELETE**（独有内容全部已被覆盖，或只含无收益实验/已归档结论，且文档类独有内容已在 `agents/` 归档）；**KEEP-PORT**（有价值的独有内容尚未移植，写明要移植什么）；**KEEP-REVIEW**（拿不准，写明拿不准点）。
5. 对 DELETE 的分支，另检查：是否有 `.worktree/` 工作树绑定它（`git worktree list`）；`scheduler/runtime/` 下的队列/配置（`queue.json`、各 run 的任务 JSON）是否引用该工作树路径下的文件（用 rg 查路径字符串）——**有引用的标注"队列引用，暂不能删工作树"**。
最后给出汇总表（分支 | 独有提交数 | 结论 | 证据 | 工作树 | 队列引用）。
