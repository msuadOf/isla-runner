# 简报：区域两臂作为任务（固定 A 存活者的 help-first）第一步实现

先完整读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-as-tasks.md`（设计以它为准，尤其"推荐的运行模型""求解器、trace 和帧的移交""必须先解决的符号冲突""最小可验证第一步"四节），再读 `result-long-roots.md` 了解动机：长根 `translateAddrWithPBMT@13` 是 Bare 与分页两臂，内存/时间都卡在单线程里串行展开；4/7 线程在干活，其余空闲。

## 工作区
`.worktree/isla-arms-tasks-20261123`（分支 `perf/arms-as-tasks-20261123`，起点 isarch `76e97af1`）。只在这里改；git 写操作由 Claude 做。

## 目标（第一步，只证明机制，默认关闭）
配置项 `[execution_limits.path_merge].arms_as_tasks`（布尔，缺省 false，放配置结构里，不用 env）。开启后，满足第一步范围的最外层二臂区域：入口把 B 臂放进可领取队列，当前线程继续 A；空闲 worker 领取 B 时在自己的 Solver/Context 中回放前缀并执行 B 到汇合点，交付 `RemoteArrival` 后退出；A 到汇合点后等待或取回未被领取的 B（取回则按现有单线程顺序执行，无额外前缀回放），A 是唯一汇合者，复用现有 `finish_arrivals`/`JoinPlan`。
第一步范围（超出则拒绝任务化、走原路径）：最外层、两臂、臂内无嵌套区域、无循环、无 consumer、无错误叶、无 `region_arrivals`、无延后义务、只一个 B 到达帧。

## 实现要点（按设计报告）
1. 先做确定性符号重命名（alpha 重命名）：A、B 从同一 checkpoint 恢复会从相同 `next_var` 分配 `Sym`；B 后缀导入 A 的 Solver 前必须把 B 新建符号映射到 A 侧新编号，映射表按 RegionId/ArmPath 固定顺序生成，保证结果与调度无关。没有它不允许异线程 B。
2. 新增 `import_arm_suffix`：把 B 后缀事件导入 A 的根事务和 B 的逻辑臂；稳定 RegionId/ArmPath，A 固定先导入，所有列表显式排序，保证规范化 DAG 与线程数无关。
3. JoinCell 表 + `WorkItem::RegionArmJob`（或现有任务队列的等价扩展）：B 永不等待 A；A 在汇合点先取回未被领取的 B，否则 `help_one_except` 帮忙执行其它任务直到 B 交付；B 超时/panic/取消时唤醒 A 并走现有拒绝路径，运行时账目归零。
4. 工作量门槛：仅当 B 臂前缀回放成本相对静态工作量值得时才允许领取；统计并日志输出 `P`（前缀长度）、`S_B`、取回/领取次数、峰值并发 Solver 数（用现有 diagnostics 输出方式）。
5. 不得引入限制或 workaround；不改默认行为；不新增 env 变量。

## 测试（TDD，先写，逐项红→绿；放 `isla-lib/src/executor/tests/` 新文件）
设计报告"最小可验证第一步"的 8 项：双臂正常到达等价；强制 B 留队时 A 取回（无第二个 Context、无导入）；强制空闲 worker 领取（B 在线程外、A 唯一汇合者）；B 先到/A 先到各一次且规范化 DAG/ITE 顺序相同；两臂各建新符号后重命名无重复定义且等同串行基线；多次运行及 T1/T2/T4 规范化 DAG、事件、终态集合相同；B 超时/panic/取消；冻结帧含 `region_arrivals` 时拒绝任务化走原路径。

## 验证
`cargo fmt`；只跑新增测试与 `cargo test -p isla-lib region -- --test-threads=1`、`loop`、`merge_diagnostics`，不要跑全量。`cargo build --release --bin isarch`。不跑 LOAD 整场探针；如第一步全绿，可做 180 秒 `-T 64` LOAD 探针（基线 `.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122` 的 180 秒同口径做法，复用其脚本，开关设 true），记录在途臂数、领取/取回次数、线程利用率（progress.tsv `active`）、RSS，仅作机制证据。

## 硬性规则
中文；输出放数据盘；不删除文件；不要过度测试、不算哈希；Codex 不留脱离进程，探针走 scheduler 并在本回合内等结果（scheduler 当前 daemon 状态异常（sqlite locked/exit 125）时先用 `python3 scheduler/scripts/sched_ctl.py status` 查看，探针失败如实记录，不要自建调度）；单步 30 分钟无进展停下并写明卡点；发现设计与源码不符时如实写明并停止，不硬改。

## 汇报
结果写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-tasks-impl.md`：先结论（改了哪些文件、测试结果、是否可扩展到嵌套），再证据与例子。
