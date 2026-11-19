# 块 3 实验：初始观察一次准备、各臂复用，并比较单臂有效 mutant 数

代码已完成：`raw/initobs/code-done.md`（工作树 `.worktree/fuzz-feat-initobs-20261119`，二进制在其独立 target 目录 `../target-fuzz-initobs-20261119/release/isarch`，依赖官方 Z3 5.4.0，运行时路径已带）。先读 `code-done.md`、`exp/fuzz-loop/status.md`、`exp/fuzz-loop/raw/scheduler/budget-plan.json`，再看任一已完成单臂任务的 `task.json` 当模板（`raw/scheduler/fuzz-loop-*-600s-*/task.json`）。中文，先结论后细节。

## 步骤（通过 scheduler 提交，nodes 只写 public-4090server 与 preston，不放本机；T32；每个任务写明程序限时与外限；总时限 3 小时，从 2026-11-19 的现在起算）
1. 小验证（程序限时 120 秒、外限 150 秒）：每个子句取共同 8 个 corpus entry，先 `prepare_only`，再让单臂 `reuse_initial` 读取。确认热启动没有再做初始重放、有效 mutant 立刻开始。
2. 完整准备：LOAD、STORE 各一个任务做完整 64 条 `prepare_only`（给足时间，建议程序限时 40 分钟、外限 45 分钟；记录耗时）。两个子句分别放在 4090 和 preston。
3. 单臂对照：B0、B1、B2、T 四臂各读取同子句的缓存，种子 314159，程序限时 600 秒、外限 660 秒，LOAD 与 STORE 各四个。与之前"各自重放"的 56/64 初始观察、0 个有效 mutant（LOAD）对比。
4. 回合内用 `scripts/sched_probes.py` 查看状态，每 5 分钟左右一次；取回数据用 `scheduler/scripts/manage_data.py fetch --destination <不存在的新目录>`（参考 `raw/scheduler/fetch_finished.py`）。
5. 数据整理放 `raw/initobs/`；写 `exp/fuzz-loop/result-initobs.md`：顶部先写结论（准备一次多久、单臂提前多久进入变异、有效 mutant 数对比），再给表格；在 `status.md` 末尾追加一段摘要。

## 规则
不提交 Git；不另起 controller，不停 daemon；长任务交给 scheduler，在本回合里查询到结果为止；数据够判断可提前取消。遇到问题能小改就小改（只限该工作树），改动大就写进 `status.md` 的建议。
