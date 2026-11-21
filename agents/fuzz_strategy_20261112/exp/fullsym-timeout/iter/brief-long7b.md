# long7b：续做 long7（带 SMT 的 LOAD 两小时）

读 `brief-long7.md` 和日志 /home/baiyifan/.codex-supervisor/logs/long7.log 末尾。工作树 `.worktree/isla-long7-20261121` 已建好并已准备产物目录和队列项。先检查现状：scheduler 里是否已有 long7 的队列项在跑（有则不要重复提交，直接轮询到结果）；没有再提交一次。之后按 brief-long7.md 执行、记录、写 result.md 的 long7 章节。长任务交 scheduler，本回合内轮询到结果；不留脱离进程。
