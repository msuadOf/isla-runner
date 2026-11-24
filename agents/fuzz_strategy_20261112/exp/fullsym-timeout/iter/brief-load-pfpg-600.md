# 简报：LOAD 上 P-F、P-G 开关 600 秒对照（待办 2 的 LOAD 部分）

目标：在已含栈修复的 isarch 上，对 LOAD 各跑 600 秒，对比 4 个臂：基线、仅 P-F、仅 P-G、P-F+P-G。只测不改源码。

素材：
- 二进制与配置：复制 `.worktree/isla-load2h-20261124/artifacts/load2h-defchain/` 里的 `isarch`（Isla `33d18fcc`）、`rv64d.ir`、`scenario-B-retry.toml`、`argv.json`、`run-load.py`、`task.json`、`batch.json` 到新目录 `.worktree/isla-load2h-20261124/artifacts/pfpg600/<arm>/`。基线臂 `--clause=LOAD`，`cache/LOAD`，`-T 64`，程序限时 600 秒、外限 660 秒，磁盘上限 40 GB，其余参数同 2 小时那次。
- 开关：P-F 为 `--region-loop-fold-shapes=true` 与 `--region-prefix-compact=true`（见 `.worktree/isla-loop-shapes-20261123/result-loop-shapes.md` 第 59 行）；P-G 的开关名与取值见 `.worktree/isla-nested-parallel-20261123/result-nested-parallel.md`，先读它再定；若 `isarch` 当前版本不识别某开关，在报告里写明并跳过该臂，不改源码。
- 调度：scheduler 提交（会话与提交命令参考 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-retest.md` 里“运行与退出”一节；当时用独立会话配置钉节点）。同一臂只在一台机器跑一次。四臂分到 `public-4090server` 与 `public-Super-Server` 两台，每台同一时刻只放一个任务（顺序执行，不同时占用同一台），不用 preston。本回合内等到全部结果再结束。

记录并对比（先结论后表）：各臂 600 秒内完成的根数、`vmem_read_addr@149` 与 `translateAddrWithPBMT@13` 一带的根耗时、`MERGE_STATS` 的尝试／成功／拒绝原因计数、峰值 RSS、是否 panic 或线程栈溢出、是否有完整 DAG。节点不同会影响速度，表里标出每臂所在节点；若两台节点对同一基线臂有差异，再各补跑基线一次。

规则：中文；不编辑 STATUS.md；不 git 提交；不删 scheduler 队列引用的文件；输出放 /data1；单步 30 分钟无进展停下并报告。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-pfpg-600.md`。
