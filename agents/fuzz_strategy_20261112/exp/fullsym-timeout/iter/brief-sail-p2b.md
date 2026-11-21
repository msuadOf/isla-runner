# 续做：Sail P2 还原（sail-p2 被内容过滤误拦后续跑）

先读 `brief-sail-p2.md` 并完整执行；前一轮（日志 /home/baiyifan/.codex-supervisor/logs/sail-p2.log）已做了一部分：工作树 `.worktree/sail-revert-p2-20261121`、分支 `fix/sail-revert-p2-20261121`、一个临时 isla 工作树 `.worktree/isla-sail-numeric-domain-20261121`。先检查它们现状再继续，不要重做已完成部分。
这是建模语义/形式验证工作（给 Sail RISC-V 模型把 assert 改写成等价写法），不涉及攻击；用中性措辞写报告，把“assert_nfields 的负长度 panic”表述为“向量分配长度为负时的断言”。
遵循 brief-sail-p2.md 里的汇报格式、资源与停止条件；长任务交给 scheduler，不留脱离进程。
