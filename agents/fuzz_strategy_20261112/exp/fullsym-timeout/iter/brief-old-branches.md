# 简报：旧审计分支逐个处理——能移植的移植并合入、已实现的删除

## 用户指令
"你看看有哪些可以移植、可以 merge 回来的，那就 merge 啊。如果哪些需要再改一改才能 merge，那就改一改再 merge。如果有的已经实现了相关功能，用不到了，那就把它给删了。"

## 范围（isla 仓库，`git -C isla branch --no-merged isarch`；**不含** `feat/atomic-20261115`（按用户要求独立保留）和 `fuzz/*`（T2 的））
- `exp/pure-summary-20261117`（纯函数摘要原型）
- `fix/fullsym-defer-exit-check-20261117`（延后出口检查；一个 worktree 曾有未提交改动，历史上有 9 个队列引用，先确认现状）
- `fix/pmp-judge-samples-20261117`（PMP judge 样本；"public zero-budget semantics" 待复核）
- `feat/linearize-tri-strategy-grafted`（linearize 三策略）
- `feat/witness-randomization`（见证随机化）
- `perf/region-filtered-exception-20261118`、`perf/merge-poison-slots-probe-20261118`、`fix/fullsym-pma-query-20261117`、`exp/merge-all-candidates-20261118`、`exp/on-demand-solve-20261118`
- 记录性分支：`exp/on-demand-retest-20261119`、`exp/sail-revert-recheck-20261119`、`exp/translate-stats-20261119`（只有实验记录/脚本，结论已写入 result.md；判断是否把脚本和记录并入 `isarch` 的 `agents/` 或 `scripts/` 合适位置，还是仅保留引用）
- 另参考此前的旧分支审计：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/brief-old-branch-audit.md` 及其结果章节（result.md 搜"旧分支审计"），其"KEEP-PORT"清单：逐根诊断（`8e32b849`/`65d228c0`）、masked-slice 推导（`aac06dcc`）、逐查询资源计量（`ef1fc4e1`/`960d0d14`）、linearize 三策略（`b5e69141`）、见证随机化（`ed97b885`）、`defer_call_effect_checks`（`f38c7843`，现已作为通用实现缺省开启，视为已实现）。

## 任务
1. 工作树 `.worktree/isla-old-branches-20261119`（基于 isla 当前 `isarch` 头，分支 `chore/old-branches-20261119`）。
2. 对每个分支：读它独有的提交（`git log isarch..<branch>`、`git cherry isarch <branch>`、`git diff isarch...<branch>`），对照当前 `isarch` 判断：
   - **(A) 仍有价值且尚未实现** → 在工作树分支里把它移植/修改到当前架构（按"能合并就合并"原则、通用、不加探索限额、不用环境变量、配置走 TOML/CLI），每个分支一组独立提交（红绿测试先行），区域串行测试/有限域测试/`nested_merge_` property/`path-merge` 场景全量不退化；PMP=2 judge 签收（语义相关的）。
   - **(B) 已被新实现取代或功能已存在** → 写明对应的现有实现（提交/文件），标记"可删"。
   - **(C) 仍想保留作研究记录** → 写明理由，标记"保留"。
   对 `fix/pmp-judge-samples-20261117` 要核对"零预算公开语义"与当前 judge 路径的关系；对 `fix/fullsym-defer-exit-check-20261117` 核对它与现有 `defer_exit_check`/延后出口检查实现的关系；对 `perf/region-filtered-exception-20261118` 核对与 `filter_model_exceptions`/`model_exception.rs` 已合入实现的关系；`linearize` 与 `witness` 评估是否仍是 KEEP-PORT 并判断改动面。
3. 产出 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/old-branches-decisions.md`：每个分支一行表（分支 | 独有提交数 | 判定 A/B/C | 依据 | 若 A：移植提交与验证 | 若 B：对应现有实现 | 若 C：理由），先结论。
4. 把所有 (A) 的移植提交整合在 `chore/old-branches-20261119`，保证整体可构建、测试通过，交给我合入。**不要自己删除任何分支，不要合并到 isarch**（git 合并与删分支由 Claude 做）；(B)(C) 的处置写在决定表里。

## 规矩
中文；遵循 `isla/CLAUDE.md`；本机；Z3 用官方 5.4（构建后 `ldd` 核对；链到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设）；先记失败基线只报新增失败；git 写操作只在该工作树分支；不留后台进程；不用 scheduler、不用 flock；本机同时有其他任务，不要碰其工作树与进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
