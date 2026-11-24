# 简报：清理磁盘（/data1 约 95%）与排查 scheduler 主守护

两件独立的事，一个会话顺序做，先做 A。

## A. 清理已合入工作树的构建目录
目标：让 /data1 可用空间从约 216 GiB 回到 ≥400 GiB；只删可再生的东西（`target*` 构建目录、已并入分支且没有证据的工作树检出）。方法与判定依据照 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/worktree-cleanup-plan.md`（11 月 19 日那次清理），重新做一遍同样的核对：祖先关系是否已并入父仓 `master` 或 Isla `isarch`；scheduler 队列（`scheduler/runtime/daemon/queue.json`、`scheduler/runtime/*/queue.json`、各 run 目录里的 `batch.json`/`task.json`/`argv.json`）是否引用；本机有无进程占用；未提交或被忽略的非证据文件。发现引用即保留。
- 优先清的体量大头：先 `du -sh` 各 `.worktree/*/target*`、`.worktree/*/*/target*` 列表排序，对已并入工作树的 `target*` 删除；证据目录（`artifacts/`、`output*`、`agents/` 下报告、`.worktree/*/result-*.md`）一律保留。
- 绝对保留（正在用或受保护）：`.worktree/isla-load2h-20261124/`（全部，含 `artifacts/`）、`.worktree/unknown-taxonomy-artifacts/target-merge`（共享构建目录，其他任务正在使用）、本回合新建的 `.worktree/isla-stage4-20261124`、`.worktree/isla-category-20261124`、`.worktree/isla-stage1b-pe-poison-20261123/artifacts`（栈诊断证据）、T2 相关工作树与产物（fuzz*、ablation、pagetable、judge-cost、target-ablation 等）、`target-isarch-check`、`isla/target`、父仓 float、memory。
- 删除前后各记录 `df -h /data1`，在报告里写每项删除的路径、大小、判定依据；保留的大体量项也列出原因。删分支只用 `git branch -d`（已并入的）。不要全局 pkill，不碰他人未提交的内容。

## B. scheduler 主守护“未运行”排查
现象：`python3 scheduler/scripts/sched_ctl.py status` 显示 `daemon 未运行；PID=1828845；身份=absent`，最近错误 `run_remote 退出 125，详见 daemon.log 和 run/controller.log`（实际文件在 `scheduler/runtime/daemon/` 下）；队列计数 cancelled 8、finished 56、running 1（疑似遗留）。11 月 24 日我手动用 `run_remote.py --batch` 提交时，遇到过同样的 125，原因是 `未知会话，请核对 sessions.toml：t1`（缺 `--sessions-config`）。
- 查清：125 来自哪次提交、哪个会话名；那个“running 1”是哪一项、是否遗留；守护进程为何退出；`scheduler/` 下是否有他人未提交的改动（`git status` 看，别动它们）。
- 如果能用 `sched_ctl.py` 的正规启动命令安全地拉起守护（不改他人未提交文件、不清队列），就启动并确认 `status` 显示运行；拉不起或有风险就只写诊断，不动。
- 不要取消正在跑的前台批次（`.worktree/isla-load2h-20261124/artifacts/*` 下的 scheduler-run）。

## 规则
中文；不编辑 `STATUS.md`；不 git 提交（`git branch -d` 例外）；输出放 /data1；单步 30 分钟无进展停下并报告；本回合内完成。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-infra-cleanup-sched.md`，先结论（释放多少、守护是否恢复），再逐项清单。
