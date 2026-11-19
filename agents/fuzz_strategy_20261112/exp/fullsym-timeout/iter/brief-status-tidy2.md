# 简报：整理 STATUS.md，并把今天的可复用发现写进 agents/findings.md

## 背景
今天（2026-11-19）派出约 30 个任务，合入了大量改动，STATUS.md 严重过期，`agents/findings.md` 几乎没记。按 AGENTS.md：STATUS.md 只留"现在要做什么、做到哪、谁在做"，完成的立即删除；可复用的已核实代码发现写进 `agents/findings.md`。

## 约束（必须遵守）
- **只改两个文件**：`STATUS.md` 和 `agents/findings.md`（追加）。这两个文件、`AGENTS.md`、`TRANSLATOR.md`、`docs/RESULTS.md`、`specs/TODOs.md` 目前带有用户未提交的改动：**先 `git diff` 读清楚，原样保留用户的内容，只在其上编辑/追加**；绝不 `git checkout/restore/stash/commit -a`，不 commit 任何文件（git 写操作留给 Claude）。
- 不要把本机绝对路径写进可提交文档；Markdown 链接按文件相对位置。中文。术语遵循 TRANSLATOR.md，"corpus"等遵循 AGENTS.md 名词表。
- 不跑 cargo/isarch；不留后台进程。

## 信息来源（以实际为准，别凭记忆）
- `python3 scripts/codex_supervisor.py status`（今天所有任务的结果摘要）、`git log --oneline -60`（父仓）、`git -C isla log --oneline -80`、`git -C sail-riscv log --oneline -10`、`git -C isla branch --no-merged isarch`、`git branch --no-merged master`、`git -C sail-riscv branch --no-merged isarch`、`git worktree list`（父仓与 isla）。
- `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（今天各章节，从"区域分组按兼容性"到最新）、`groupmerge-review.md`、`total-merge-design.md`、`merge-principle-audit.md`、`translate-stats.md`、`pmpcheck-cost.md`、`agents/path_merge_scenarios_20261119/review.md` 与 `review-satp.md`、`.worktree/isla-nosmt-long3-20261119/artifacts/comparison.md`。

## 任务
1. STATUS.md：按话题分段重写"全符号 LOAD/STORE 2 小时目标"一节，只保留最新：
   - 现状：LOAD（新头 2 小时：终态 518、队列 765、RSS 11 GiB、`smt_error` 占根拒绝 77%）；STORE（新头 105 秒探索完，332 条无 SMT 枚举错误，非完整 DAG）；共同阻塞 `vmem.sail:88` 的切片端点枚举（`slice-endpoints` 进行中）。
   - 删除已完成项：平铺/递归统一、分组合并、Z3 超时、有限域上限、最终不限核查、三个候选（现缺省开）、translateAddr 剪枝、状态效应、bv_rewrite、读事件、具体值缺省开、第二批缺省值、消费者指令内汇合、union 位宽、PMP 两轮优化、场景架子/填充/收紧/SATP/运行器、按需求解重测（结论：继续 incremental）、Sail 写法还原（已合入）。
   - 进行中：`slice-endpoints`；`nosmt-long3` 收尾。
   - 待办（含优先级与来源）：全函数合并设计阶段 4–6（确定性分组/JoinPlan）；审计 Top 8–10（可回滚内存写 C6/C7/C11、被调函数写寄存器 B8、循环不同次数 B10、捕获异常 B12、`arm_error_leaf` 缺省）；场景 XFAIL/TODO 清单；用还原版 IR 在最新代码上重跑长跑；Z3 链接问题（测试二进制链到系统 4.13，目前靠 LD_PRELOAD 绕过）与既有失败测试（PMA 3 项、模型缓存旧断言 1 项）；scheduler 会话分配的 daemon 重启；清理今天遗留的 `.worktree`/target（先确认 scheduler 队列未引用）。
   - 等用户拍板：清 `.ir` 历史、`feat/atomic-20261115`（三仓）、Sail `fix/sail-reserved-classify-20261117`、父仓文档补丁分支（`fix/no-limits-final-20261119`、`feat/scheduler-sessions-20261119`、`fix/runner-workaround-refs-no-limits-20261118`）、T2 的 `fuzz/*` 分支与块 1/2/4、旧审计分支（pure-summary、defer-exit-check、pmp-judge-samples、linearize、witness、region-filtered-exception）的移植/删除。
   - "未合入分支"表按上面三条 `branch --no-merged` 的实际输出重列，已并入内容的旧分支标明"被取代/已并入"。
2. agents/findings.md：追加今天已核实的可复用代码发现，每条含"事实、依据（文件/函数或日志位置）、适用版本/提交"。至少：区域合并两种策略共用 `region_engine.rs`（organizer 只差栈/FIFO）；`finish_arrivals` 的整批快路与桶内首次适配的行为和非传递反例（3、x、7）；"能合并"无独立判定函数，`fold_exit_frontiers` 执行即判定；寄存器读事件去重漏读缺陷及修复（`24ab6001`）；`Val::Guarded` 与指令内候选汇合（`45bd4732`）的工作方式；无 SMT 下 `symbolic_value_enumeration` 终止与 `vmem.sail:88` 切片端点的关系；pmpCheck 开销分账（`Ast::simplify` 占 29–36%、折叠历史增长）；`translateAddr@13` 的 `state_effect` 来源（`htif_store` 的 `print`）；LOAD 日志诊断字段含义（`merge_timing_site`、`region_progress` 等）；测试环境陷阱（系统 libz3 4.13 与 `LD_PRELOAD`；shared CARGO_TARGET_DIR 下 `touch lib.rs` 无效）；`merge_concrete_values` 现缺省开的影响面（读事件回归夹具需显式关闭）。已有条目与今天结论矛盾的，不静默删改：在原处注明适用版本和修订依据。
3. 完成后列出你对这两个文件的改动摘要（新增/删除条目数），不要 commit。

## 规矩
单步 30 分钟无进展就停下写报告。汇报先结论。
