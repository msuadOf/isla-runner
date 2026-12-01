# 简报：写权限沙箱试点第三轮——scheduler 派发（sol medium，2026-12-01）

工作树：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-sandbox-pilot-20261201`。本轮在工作树之外，额外放开了 `scheduler/runtime/`（调度共享状态）的写权限。其余位置仍然只读，不要想办法绕过。

按 `.claude/skills/remote-run/SKILL.md` 的 `--command-task` 写法，分别派两个单核短命令（`/bin/true` 即可，外限 10 秒）：

- 一个用 `--node public-Super-Server`（本机）；
- 一个用 `--node public-4090server`。

两个任务的 `--cwd` 和 `--run-dir` 都放在 `codex-out/` 下的新目录。在同一条命令里先执行 `export TMPDIR=$PWD/codex-out/tmp`。

记录以下几点：是否派发成功、两个节点的 return_code、结果文件的路径；如果失败，写下失败的路径和错误原文。

报告写到 `codex-out/result-sandbox-pilot3.md`，中文，用表格列出。
