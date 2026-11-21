# 简报：清理已完成任务的 worktree（磁盘已用 97%，剩约 139 GB）

## 用户指令
"如果相关的任务完成了，那就删了。" 但文档里大量链接指向 `.worktree/<名>/artifacts/...`、`.worktree/<名>/output/...` 等**证据目录**，所以只删源码检出和构建产物（target），保留证据目录。**不要碰 T2（fuzz）相关的一切**（名字含 `fuzz` 的 worktree/分支/日志、`agents/fuzz_strategy_20261112/exp/fuzz-loop`、`pagetable-loop`、`physmap`、`ablation` 等目录与其 `target-*`），那是子代理的事。

## 范围
三个仓库：父仓 `.`、`isla/`、`sail-riscv/`（`git -C <repo> worktree list`）。父仓 `.worktree/` 目录里还有大量**不是 git worktree 的目录**（旧日志、`.log` 文件、`cache`、`target-*`、`codex-supervisor*`、`early-smoke*` 等）：这些不在本任务范围，**只报告大小，不删**（`target-isarch-check` 是当前测试共享构建目录，绝对不能删）。

## 判定规则（逐个 worktree，先 dry-run 出清单写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/worktree-cleanup-plan.md`，再执行）
可删（源码检出与 target），当且仅当全部满足：
1. 不含 `fuzz`；不是当前正在运行的任务：`python3 scripts/codex_supervisor.py status` 里状态为 `running` 的任务对应的工作树（目前预计没有 running，若有则跳过）；`pgrep -af <worktree路径>` 没有进程在用。
2. **scheduler 队列未引用**：路径名不出现在 `scheduler/runtime/daemon/queue.json`、`scheduler/runtime/daemon/history/*`、`scheduler/runtime/daemon/run/` 下的文件、`scheduler/` 队列/配置文件里（用 `grep -rl`，注意这些目录可能大，限定在文本小文件）。被引用的跳过并记录。**这条是铁律**：队列引用的目录被删会让 daemon 崩溃并连累 T2。
3. 工作树里除了证据目录（`artifacts/`、`output/`（不含其下的 `target`）、`experiments/`、`target/*evidence*`、`.log`/`.md` 记录文件）和构建产物外，**没有未提交的源码改动**（`git status --porcelain` 只含上述目录/文件）。有未提交源码改动的跳过并记录。
4. 它的分支：已并入对应主线分支（父仓 `master`、isla `isarch`、sail-riscv `isarch`）的，可以连分支一起删（`git branch -d`，必须是 -d 不是 -D）；**未并入**的分支（如 `exp/*`、`feat/atomic-*`、`perf/…` 中独有提交）只删 worktree，**保留分支**，在计划里标明"分支保留"。
5. 对"detached HEAD、无分支"的 worktree：确认其 HEAD 提交已被某个分支包含（`git branch --contains`），否则跳过并记录。

## 删除步骤（每个 worktree）
a. 把要保留的证据目录原样移到临时目录（同一磁盘的 `mv`，不拷贝）：`artifacts`、`output` 中除 `target` 外的内容、`experiments`、`target/*evidence*`、根目录下 `*.log`/`*.md`/`*.json` 记录文件；
b. `git -C <repo> worktree remove --force <路径>`；
c. 重建 `<路径>/` 为**普通目录**（不是 git worktree），把保留的证据目录移回原位（使文档里的 `.worktree/<名>/artifacts/...` 链接继续有效）；
d. 对 `output/` 下残留的 `target`、`debug`、`release` 等构建目录删除；
e. 已并入分支的 `git branch -d`；
f. 每删完一批记录一次释放空间（`df -h /data1`）。

## 其他
- 父仓还有 `float`、`memory` 分支（非本次任务产物），不要动。
- 不要 `git worktree prune` 之外的任何全局清理，不要 `git gc`，不要改写历史（用户稍后另有历史清理）。
- 不要碰 `target-isarch-check`、`isla/target`、`target-ablation`、`target-judge-cost`（T2 的）；`target-pma-query`（约 4 GB，与旧 pma-query 任务相关）：按同样规则（队列未引用、无进程使用）可删，写进计划。
- 最后输出：释放空间总量、删了哪些、跳过哪些及原因、保留的分支列表。写入 `worktree-cleanup-plan.md` 并在汇报里概述。

## 规矩
中文；git 写操作限于 `worktree remove`、`branch -d`；本机；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论。
