# 简报：阶段 3——`IncrementalChoiceDag` 与根出口相关约束切片（COI）

工作树：从 Isla `isarch` 新建 `.worktree/isla-stage3-20261124`，分支 `perf/stage3-choicedag-20261124`。

设计依据（先读）：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md` 第 2 节（统一有限域机制：数据结构、核心步骤、不变量、与区域合并及并行臂的交互，第 37–297 行）与第 3 节优先级 P2（根出口无关约束锥切片，第 319 行起）和第 4 节路线图（第 341 行起）。相关证据：STORE 合入前基线 450–570 秒 GDB 取样 21 条活跃栈有 17 条在原生分支检查（`result-within-clint.md#store-基线`）；LOAD 采样见 `result-z3-simplify-callers.md`（有限域候选循环里的 Z3 代入与化简）。注意：现有“有限域直接求值”（`.worktree/isla-fd-eval-20261124`，尚未合入，别依赖它也别改它）在做候选检查的 Isla 侧求值；你的任务是更上层的结构：

1. `IncrementalChoiceDag`：按设计文档把“每臂候选值集合”改成随臂增量维护的图，避免每个分支查询都重新枚举；数据结构、增量更新点、回滚点严格按文档第 2 节；与 Region 合并、回滚、并行臂（`SymRemap`／`RemoteArrival`）的交互按 2.4。
2. 根出口相关约束切片（COI）：根出口只关心与出口状态相关的约束，做切片，把无关断言从分支可行性查询与终态认证里剔除；先做到“不改变任何结果”的安全形态（切掉的断言与出口状态变量不共享任何变量，也不通过定义链相连）。
3. 缺省开关关闭，配置放 `[execution_limits.path_merge]`；不用环境变量。

先写测试：每个新结构的单元测试（增量更新后与“每次重新枚举”的结果逐项相同，包括回滚后）；COI 切片的差分测试（随机断言集合，切片前后对同一分支查询结果一致，用 Z3 做对照）；Sail 场景至少一个让切片真正删掉断言的夹具。实测：STORE 400 秒与 LOAD 600 秒（4090 钉点，开／关交替各一次）：逐根耗时、原生 Z3 分支检查次数与耗时、拒绝计数。
报告：`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md`。

## 公共规则
中文；遵循 `isla/AGENTS.md`；TDD（先红后绿）；`cargo fmt`；不 git 提交；不编辑 `STATUS.md`；不派子代理；输出放 /data1；不删 scheduler 队列引用的文件；单步 30 分钟无进展停下并报告。同时还有其他 Codex 任务在本机编译、测试，所以**计时类实测不要在本机做**：功能验证（整库测试、Sail I1–I5）在本机，需要 LOAD／STORE 对照的实测通过 scheduler 钉 `public-4090server` 顺序提交（节点忙就让它排队，本回合内等到结果），对照两边必须同一节点、交替顺序。整库验收：isla-lib 与 isla 全绿（已知失败 `primop i128_to_i64` 除外），Sail I1–I5 常规配置全过。缺省值：新增能力的开关先缺省关，完成实测、由 Claude 复核后再改缺省。报告先结论后例子，给出前后数字。
