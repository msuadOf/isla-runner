# 简报：合入 A、B 后 STORE 600 秒复测

目标：用已合入 A、B 的 Isla（`.worktree/isla-load2h-20261124/artifacts/load2h/isarch`，源码 `0d6431cc`）在 STORE 上跑一次 600 秒探针，记录是否完整 DAG、拒绝原因分布、耗时大头。只读结果，不改源码。

做法：
1. 以 `.worktree/isla-load2h-20261124/artifacts/load2h/` 的 `argv.json`、`run-load.py`、`task.json`、`batch.json`、`scenario-B-retry.toml`、`rv64d.ir` 为模板，复制到新目录 `.worktree/isla-load2h-20261124/artifacts/store600/`，把 `--clause=LOAD` 改为 `--clause=STORE`，缓存路径改 `cache/STORE`，程序限时 600 秒、外限 660 秒，`-T 64`，磁盘上限 40 GB。其余开关与 LOAD 那次相同（含 `--symbolic-scalar-resolver=true`、`--solver-on-unknown panic`、`--on-path-timeout dead`）。
2. 用 scheduler（`sched_ctl` / remote-run 技能）提交，节点钉 `public-4090server`，不用 preston。Codex 在本回合内等到结果再结束，不留脱离进程。
3. 结果写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-retest.md`，先结论后例子：是否出完整 DAG、退出码、拒绝原因计数、最耗时的几个调用点、与合入前 STORE 基线（见 `result-within-clint.md#store-基线`）的对比；若出现线程栈相关退出要写明位置。

规则：中文；不 git 提交；不编辑 STATUS.md；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展就停下并报告。
