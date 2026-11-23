# 简报 P-G：长根内部并行（嵌套臂递归 help-first）

## 背景（必读）
- result-review-capability.md（第 72 行“区域臂并行及空闲线程”、第 73 行）、result-stall-window.md / result-stall-sample.md（长根只有一个线程在推进）、STATUS.md 的 P-G 条目。
- 现状：`arms_as_tasks`（默认关）实现 help-first fork-join：`SymRemap`、`RemoteArrival`、`Solver::import_arm_suffix`、`JoinCell`（Queued→Claimed→Arrived）、isla-lib/src/executor/region_merge/parallel_arms.rs、region_arm.rs、executor.rs 约 1362 行 `entry`。准入要求：无活动事务、无回边、两臂及其可达调用均为准入的直线代码，且有空闲名额。B 臂内部的嵌套区域仍在 B 线程里顺序执行（`active` 7→14，CPU 仍约 10.6%）；B 臂有错误叶、新枚举、嵌套记录或写内存要串行重跑或拒绝。root Cargo.toml release profile 的 panic 必须保持 abort。
- 注意：不得加步数/嵌套限制；Unknown/超时 panic 策略不变；不改 Sail 模型。

## 目标
1. 递归 help-first：嵌套区域的两臂也入队；逐层 `JoinCell`，被领取的 B 在新 Context 重放前缀，A 等待时可“帮忙”执行其他排队臂（避免等待者空转），导入时 `SymRemap` 层层改写。
2. 放宽准入：允许 B 臂含嵌套记录与错误叶（把错误叶随 `RemoteArrival` 带回），仍不能破坏 ReadReg 出现次序与延后义务；放不下的形状回退串行，不丢路径、不报错。
3. 指标：长根 LOAD 探针里活跃线程数与 CPU 利用率（目前约 10%），以及结果等价（与关闭并行对比 DAG 记录数/返回/事件）。

## 做法
- 新分支 `perf/nested-parallel-20261123`，工作树 `.worktree/isla-nested-parallel-20261123`，基于 isla `isarch` 当前 HEAD。TDD：先写红测试（嵌套两层、三层 fork 的小夹具，对比串行与并行结果相等；取消/panic/超时路径；线程名额耗尽时回退）。
- 与并行的 P-F 分工：P-F 改 merge_history.rs、loop 折叠、dependencies.rs；你只改 parallel_arms.rs、region_arm.rs 及 executor 并行入口。必须碰 region_merge.rs 时保持最小改动，报告里列出行号。
- 验证：定向测试 + `cargo fmt` + release；小夹具收益明确后才跑 LOAD 600 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB；当前有 1800 秒探针占用，先不抢），报告活跃线程数、CPU%、第 N 次扫描墙钟。

## 规矩
中文；输出放数据盘；不留脱离进程；不自己 commit；回合内不要中途结束；结果写工作树内 `result-nested-parallel.md`，先结论后例子；单步 30 分钟无进展停下并写明。
