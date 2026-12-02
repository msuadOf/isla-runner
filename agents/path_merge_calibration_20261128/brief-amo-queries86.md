# 简报：AMO 长查询，新基线第二轮（astra high，2026-12-02）

- **工作树**：自己在 isla 仓库新建：`git worktree add -b perf/amo-queries86-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-amo-queries86-20261202 isarch`。isarch 当前为 `7e47230e`，已含原子功能和 reservation 前态。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守，尤其是：
  - 共享 scheduler daemon；
  - 32 GiB 内存上限；
  - 构建目录放 `/var/tmp/codex-scratch/<工作树名>`。
- **总时长上限**：6 小时。到时没有结论就停，写报告。

## 背景

第一轮见 `agents/path_merge_calibration_20261128/result-amo-queries47.md`。AMO 的超时集中在两处原生查询：

- `checked_mem_read@13`（`sys/mem.sail:224`，按 MMIO 或 RAM 选择）：前缀组认证；历史上 33 次查询，累计 13,342 线程秒，单次最长 863 秒；
- `translateAddr`（`sys/vmem.sail:442`，构造子标签分支）：10 次慢查询，全部为 Sat，累计 4,249 线程秒。

第一轮试过“完整快照新求解器”，没有过关：1,200 秒后仍有 164 条未完成路径。那个候选留在 `perf/amo-queries47-20261201`，没有合入。

之后主线变化很大：

- 原子功能合入，AMO 现在走 PMA 原子权限检查和 reservation 符号前态；
- 内存优化；
- 移除了严格顺序。

旧结论需要在新基线上重新确认。

## 要做的

1. **新基线实测**：
   - 输入用 `output/frozen-v3-atomic-20261202/rv64d.ir`；
   - 全符号 TOML 以同目录的 `rmvvtype-fullsym.toml` 为模板，迁移办法见 `prepare-solve.py`，把 clause 换成 AMO；
   - 交共享 scheduler 跑，`-T 32`，从 120 秒起步，按需要放宽到 600、1,800 秒；
   - 要回答三件事：两处慢查询还在不在？现在最慢的是哪些查询？未完成路径数是多少？
2. **定位根因**：拿到慢查询的公式，分析为什么慢。例如：
   - 是不是带了与目标无关的大前缀；
   - 能否用依赖切片只保留相关断言（复用 `deferred_assertions.rs` 的依赖切片）；
   - 构造子标签的可达性能否从已有模型或结构推出，而不必走完整求解。

   优先找能把查询耗时降一个数量级的办法。
3. **实现**：
   - 方案要通用，不硬编码 Sail 位置，不加开关；
   - 先红后绿；
   - 验收：全矩阵 0 FAIL，isla-lib 单测通过；
   - 冻结 SD/LOAD 用 frozen-v3 跑 600 秒，与 isarch 同机同时对照，不得变慢；
   - AMO 在新基线上两版对照，看完成性、墙钟、CPU、RSS 和原生查询耗时。
4. **报告**：写到 `codex-out/result-amo-queries86.md`，中文，先写结论；每个功能一个提交。
