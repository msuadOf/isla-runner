# 简报：把 B 臂入口（Z3 Context 加状态恢复）压到 1 毫秒量级

## 用户判断
Z3 Context 相关开销已到毫秒级，太离谱；这类东西应控制在 1 毫秒以内。LOAD 里 B 臂正文中位约 11 ms，入口若降到 <1 ms，细粒度并行才会划算（自适应门槛当前把认领压到约 47 次，因为入口 ≥ 正文）。

## 已有数据（result-pg-fix.md、result-pg-expected-model-review.md）
- 新建 Context 中位 1.99–2.83 ms；增量重放入口冷启动中位约 13.8 ms（事件 31 个）到 32.5 ms（3712 事件的大入口）。
- `Z3_translate` 打包搬运断言仅 0.43 ms，但“恢复 Isla 绑定与有限域索引等”占 9.83 ms，是 11 ms 的主体——也就是大头不在 Z3，在 Isla 自己的状态恢复。
- 旧线程池候选保留持久缓存，600 秒 RSS 达 41.90 GiB（需控制内存）。

## 要做
1. **先分解再动手**：对 LOAD 里真实的 B 臂入口（沿用 `.worktree/isla-pg-fix-20261124/artifacts/after-astra/` 的采集与计时方式），把入口总耗时拆成：Context 创建、Solver 创建、断言搬运、绑定恢复、有限域/前缀索引恢复、枚举登记、作用域恢复、其余；给出每段中位／P90 和占比，分入口规模（<100、100–1000、>1000 事件）。结论先写进 `result-pg-entry-1ms.md`。
2. **设计并实现降到约 1 ms 的方案**（在新分支 `perf/pg-entry-20261124`，基于当前 isarch `ee7db87e`，工作树 `.worktree/isla-pg-entry-20261124`）。候选手段，按你的分解数据挑能量化的：
   - 每个工作线程持久持有 Context 与 Solver（线程池，复用而非每个 B 新建），内存设上界（按持有数或字节，达上界即回收，写明策略）；
   - 同一工作线程相邻 B 之间只搬运/恢复**与上一入口的差量后缀**（已有 `arm_replay.rs` 的检查点／后缀机制可复用）；
   - 绑定、有限域索引等 Isla 状态用可共享的不可变前缀（`Arc`／持久化结构）而不是逐项重建；
   - 大入口用 `Z3_translate`（已有原型 `artifacts/after-astra/translate-src/.../pg_translation_probe.rs`）。
   不引入静默兜底；不改变语义（与关闭 P-G 的合并记录逐项一致，复用现有区域臂测试夹具）。
3. 验收：（a）入口中位 CPU（热入口，同线程相邻 B）≤ 1 ms，冷入口大入口给出改善倍数；（b）区域臂测试组、isla-lib 全库 release（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6 开/强制并行均通过；（c）LOAD `-T 64` 本机 600 秒对照：P-G 关闭 vs 开启（`arms_as_tasks=true`，调用点门槛缺省），同一 `-T`，记录成功根、`translateDataAddr@6` 根数、CPU、峰值 RSS、B 认领数、uptime。通过标准：成功根 ≥ 关闭，CPU ≤ 1.3 倍，RSS 不超过关闭的 2 倍；若门槛放宽（降低 `arm_cost_ratio_percent`）后认领数显著增加且根数不降，记录并给出推荐门槛。
4. 规矩：中文；TDD；`cargo fmt`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。LOAD 长跑交 scheduler 或本机前台（600 秒级）。
