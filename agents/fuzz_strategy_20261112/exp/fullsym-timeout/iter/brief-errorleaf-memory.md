# 实现 E：降低错误叶认证的内存（共享前缀、共用求解器分批、及时释放）

## 背景（查因 B 已证实，见 result.md "smt-long3 查因 B" §1）
smt-long3 两小时 RSS 52 GiB（smt-long2 为 28–29）。证实的两大块：(1) `region_engine.rs:65` 的 `arm_error_snapshot` 克隆 `Trace.head` 并追加前缀事件与事务守卫（`smt/transaction.rs:609`），每个错误叶独立持有一份，约 2.5 MiB/叶（含同入口其它分配约 3.7 MiB），长跑时约 2,000 份活着，约 4.7 GiB；待认证任务经 `ArmErrorSink`（`region_merge.rs:17`）、队列到 `ResidentPath`（`isarch/resident.rs:20`、`exec.rs:2029/2062`）仍持有。(2) 同根错误叶共用的原生求解器（`smt/query.rs:85–158`）把完整公式与搜索状态保留到整批结束，新版 10 分钟峰值多 2.8–4.3 GiB（认证分组 2.44→2.95 GiB，其中共用 solver 的 check 栈约 2.2–2.6 GiB）。

## 目标与技术路径
1. **共享不可变前缀**：同一根区域的错误叶，其 `Trace.head` 的共同前缀（同一根事务内更早的事件）用 `Arc` 链共享，叶只存自己的差量（守卫、该臂事件、投影信息）。先 `rg` 现有共享 checkpoint 链/Arc 机制（`shared-merge-history` 相关提交、`Trace` 结构），复用；保持 `trace_events`/witness/缓存序列化语义**逐字节等价**（golden 单测，见 memory 约定：小而全的预期文件）。
2. **共用求解器分批换代**：每批最多 K 个错误叶（K 取由数据定的缺省，如 8–16；可配置在 `[execution_limits.path_merge.solver]` TOML 下，不用环境变量；缺省值需有数据支撑），批满即结算并销毁 solver；先量化批大小对 NA4 认证总 Z3 秒的影响（原已降 78–83%）与内存，选取不显著回退耗时的 K。结算语义必须与逐叶独立查询等价（选择器字面量只假设自身）。
3. **及时释放**：认证通过并写入缓存暂存/驻留结构后，释放 Rust 侧不再需要的 head 缓冲（`ResidentPath` 只保留重放所需的最小集合；若 judge/`--check-samples` 重放需要完整 head，则按共享前缀重建，不丢信息）。核实已认证终态与缓存文件内容不变。
4. 每步先写红测/golden，再实现；测量用 jemalloc 堆采样（复用 `raw/longcause-b-20261121/allocator.c` 与 commands.md 的采集方法）对比 LOAD/STORE 300 秒窗口：错误叶 head 的堆量、认证分组堆量、RSS、正常终态数、NA4 累计 Z3 秒。

## 验收
`cargo fmt`；库测试全过；`test/path-merge/run_scenarios.py --bitvector both` 无新增 FAIL；PMP=2 judge 签收与错误叶认证优化时一致（`result.md` "错误叶认证开销"）；缓存 schema 若变化需兼容旧版或升级 schema 并写迁移测试。300 秒 LOAD/STORE（`-T 32`，smt-long3 同配方，还原版 IR）对比 RSS 与 head 堆量；若无明显收益（<10%）如实报告，不硬合。

## 工作方式
独立 worktree `.worktree/isla-errorleaf-memory-20261121`，分支 `perf/errorleaf-memory-20261121`（基于当前 isla `isarch`）。**不要碰** `.worktree/isla-range-narrow-20261121`（另一个任务在改 smt.rs/primop.rs 窄化处，避免冲突；你主要改 transaction.rs、query.rs、region_engine.rs 错误叶部分、isarch/exec.rs、resident.rs）。git 在分支内提交；不 push、不合入。报告写 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节"错误叶内存"，先结论后例子。
## 规矩
中文；实验走 scheduler 或本机 -T 32、预算由小到大；不留脱离会话进程；别碰其他任务；单步 30 分钟无进展停下；不为通过而放宽语义。
