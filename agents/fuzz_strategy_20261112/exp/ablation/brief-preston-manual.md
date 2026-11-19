# 把一个消融 LOAD 任务手动拷到 preston 执行

背景：用户决定全符号化完成前，消融在本机只留一个任务，其余放 preston。scheduler 目前不能指定节点，所以这一个由你**手动拷过去、直接执行**（用户明确同意这次绕开 scheduler 与"不留脱离进程"规矩，因为任务要跑数小时；其余规矩照旧）。

先读 `.claude/skills/use-codex/SKILL.md`、`scheduler/README.md`、`agents/fuzz_strategy_20261112/exp/ablation/raw/scheduler-move-20261116.md`、`raw/scheduler-formal-inputs-20261116/load-314159-task-r3.json`（任务说明：argv、inputs 来源、timeout 24h、环境变量）、`scheduler/nodes.conf` 中 preston 条目。中文，先结论后细节，白话。

## 任务
1. 按上述 task json 的 `inputs` 映射，在 preston 的 `~/isla-runner/scheduler/runtime/` 下新建独立目录（如 `ablation-formal-load-314159-r3-manual`），把全部输入拷过去（用 scheduler 自带的 staging/传输能力或 ssh/rsync，沿用 `scheduler/scripts/common.py` 的主机密钥严格检查方式，不要放宽）。远端用任务自带 glibc 的方式启动（`lib/ld-linux-x86-64.so.2 --library-path ./lib ...`），如 task 里所示；先核对 preston 上 riscv 工具链、emu、nemu 依赖是否齐，缺什么补拷，缺不了就停下报告。
2. 启动命令保持 task 的 argv 不变（T32、`-p MemoryMax=24G -p MemorySwapMax=0` 的 systemd-run 用户 scope、外限 24h 的 timeout）；先做一次小 smoke（`--fuzz-budget` 很小或同等方式）确认能跑起来，再启动正式运行。preston 同时只能跑一个任务，先确认它当前空闲（查 CPU 与进程），不空闲就停下报告，不要抢占别人的任务。
3. 启动后写明：远端目录、进程 pid/scope 名、日志位置、结果怎么取回（给出一条可复制的取回命令），写进 `exp/ablation/raw/preston-manual-20261116.md`。**不要自己等 24 小时**；确认已正常跑起来（日志在增长、首批 mutant 完成）后结束回合。
4. 不得动本机的任何任务、scheduler 队列、daemon；不动 `.worktree/` 其他树。注意本机已标记取消的 `ablation-formal-load-314159-20261116-r1` 与它的重提交 `...-r3`：本任务接手的是 314159 的 LOAD，由 Claude 另行把队列里的 r3 取消，你不用管队列。

## 汇报
先结论：是否已在 preston 跑起来、在哪、怎么取回。如有环境缺失或不空闲，写清楚。
