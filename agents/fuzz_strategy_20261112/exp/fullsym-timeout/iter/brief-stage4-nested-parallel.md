# 简报：阶段 4——放宽嵌套并行，并行提交期认证

工作树：从 Isla `isarch`（当前含栈修复、category()）新建 `.worktree/isla-stage4-20261124`，分支 `perf/stage4-nested-parallel-20261124`。现有 P-G（嵌套臂递归并行，开关默认关）的实现与报告：`.worktree/isla-nested-parallel-20261123/result-nested-parallel.md`，代码在 `isla-lib/src/executor/region_arm.rs`、`isla-lib/src/executor/region_merge/parallel_arms.rs`（后缀准入约第 249 行附近、入口重放约第 62 行、错误叶重建）。

## 为什么做
2 小时 LOAD 里 `vmem_read_addr@149` 的五个根各耗约 5100 秒，64 个线程里每个根基本只有一个线程在跑（见 `result-vmem-read-roots-analysis.md`）：根内的时间都在 `checked_mem_read@13` 的臂内推演和读长有限域处理上，原生分支查询为 0。长根内部必须并行起来才可能进 2 小时。

## 要做的三件事
1. **放宽准入：嵌套臂可以携带 `Def::Assert`（含新的一般 SMT 断言）。** 现状（P-G 报告“正确性和回退”一节）：含新一般断言的嵌套存活臂，本层 A 会顺序重跑 B 以保留延后义务的前序，所以这类臂没有并行。要让这类臂也能交给其他线程，同时保持延后义务的顺序与串行完全一致（`Def::Assert` 的位置、读序号、祖先条件按原顺序导入）。
2. **并行粒度门槛。** P-G 在两层、三层小夹具上比串行慢 26%–27%（9 对测量中位数）。加门槛：只有预计工作量足够大才开子臂（例如按已经走过的指令数/已用时间/待走臂的深度估计，阈值做成配置项，缺省值由你用夹具测出，放进 `[execution_limits.path_merge]` 的并行小节，不用环境变量）。验收：小夹具开启并行不比关闭慢超过 5%。
3. **提交期并行认证。** 根提交时，每个根要认证数百个错误叶（STORE/LOAD 单根约 427 个，见 `result-errleaf-replay.md`）。把这些认证按错误叶拆成独立工作单元，交给空闲线程批量并行；结果的汇总顺序必须与串行一致（DAG 记录、认证结果、日志顺序确定）。线程不足或工作单元太小时退回当前路径执行。

## 先写测试（TDD，红到绿）
- 带 `Def::Assert` 的两层／三层嵌套夹具：并行开关开启时至少导入 N 次（用现有强制认领写法），DAG 记录、事件序列、可达返回值与关闭并行逐项一致。
- 门槛夹具：小夹具不开子臂（导入次数 0），大夹具开。
- 批量认证夹具：构造 ≥64 个错误叶的根，对比并行与串行的认证结果与顺序一致；并行下 `panic`、取消、超时仍按原路径传播。
- 现有 `region_arm_runtime_tests` 等并行相关测试全部保持绿。

## 验收
1. `cargo fmt`；isla-lib 全库测试全绿（已知失败 `primop i128_to_i64` 除外）；isla 套件与 Sail I1–I5 不退步。
2. 本机 `-T 64`，LOAD 600 秒探针各一次：基线（并行关）与候选（并行开，含新放宽），记录活跃线程数峰值与均值、CPU 利用率、600 秒内完成的根数、`vmem_read_addr@149` 一带各根进度、有无 panic。二进制与配置用 `.worktree/isla-load2h-20261124/artifacts/load2h-defchain/` 里的 `rv64d.ir`、`scenario-B-retry.toml`，参数照该目录 `argv.json`，程序限时 600 秒、外限 660 秒。要比的是并行利用率是否比 P-G 原版提高、完成根数不退步。有明显收益再跑 1800 秒各一次。
3. 开关沿用 P-G 的开关；新增的门槛参数放配置；缺省值先保持关（由 Claude 之后统一定缺省）。

## 规则
中文；遵循 `isla/AGENTS.md`；TDD；不 git 提交；不编辑 `STATUS.md`；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告；长任务走 scheduler 或本机前台，在回合内等到结果。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage4-nested-parallel.md`，先结论后例子，含并行利用率对比表。
