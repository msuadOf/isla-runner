# 简报：内存超过 16 GiB 的 clause（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-rss-16g-20261202`，分支 `perf/rss-16g-20261202`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 背景

screen4 中，以下几项的峰值 RSS 超过 16 GiB：FVFMTYPE、FVVTYPE、FWFTYPE、VITYPE。另有 AMO、STORECON 也超过，但这两项要等原子分支合入、IR 重新生成之后再处理，本任务不做。

此前的诊断在 [result-pmp-rss50.md](result-pmp-rss50.md)。VLXSEGTYPE 等三项已降到 9–14 GiB。

## 要做的

1. 在 `1fcdba53` 上，对这 4 项各跑 120 秒到 300 秒，采集内存分布：
   - 内存在哪些结构上增长：表达式树、守卫、Z3 对象、寄存器或内存快照、事件列表；
   - 增长随什么变量变化：轮数、合并次数、分叉数。

   可以用已有的诊断，或者轻量的分配计数；不要上重型 profiler 长跑。
2. 找出能让峰值降一个数量级、或降到 8 GiB 以内的点，同时语义不变。候选方向有：
   - 共享相同的守卫子树，改成哈希共享（hash-consing）或引用计数复用；
   - 辅助求解器批量装入后及时释放；
   - 快照按写时复制共享。

   不允许用拒绝合并来换内存。
3. 实现后，做多指标对照：同一工作量下的 RSS、耗时、完成性和原生查询数；冻结 SD/LOAD 不得变慢。
4. 报告写到 `codex-out/result-rss-16g73.md`。
