# 简报：翻译调用点 v2 探针 + 样本缺前态回放验证（验证类，不合并代码）
工作区：`.worktree/isla-translate-cache-20261122`（调用点归因 v2 已实现、探针未提交）。
任务 A：读 `result-translate-cache.md`，按其中 v2 说明跑 180 秒 `-T 64` LOAD 探针（节点钉 `public-Super-Server`，外限程序限时+60 秒），取互斥口径的调用点耗时排名，把结果追加进 `result-translate-cache.md`（先结论后例子），说明排名第一的调用点是什么、占多少、能否去重。
任务 B：验证已合入的 `fix/sample-missing-pre`：用 long11 的缓存/judge 输入（`.worktree/isla-long11-20261121/artifacts/` 下 B-retry 的缓存与 `rv64d.ir`，找不到可用缓存就用最近一次有样本的 artifacts）做 `--check-samples` 回放，核对缺前态寄存器（mip）的样本不再被拒；记录命令、版本、通过/失败数，写入 `result-mip-fix.md` 末尾。
提交均走 scheduler（`python3 scheduler/scripts/append_queue.py --batch`，task argv 可执行文件用绝对路径），本回合内等结果；daemon 状态异常如实记录，不自建调度，不留脱离进程。中文，不删文件，不算哈希，30 分钟无进展停下。汇报先结论后例子。
