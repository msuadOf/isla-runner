# 简报：后续 segment 增长第二轮（R10）（sol high，2026-12-02）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-seg-growth-r2-20261202`，分支 `perf/seg-growth-r2-20261202`。
- **公共规则**：见 `agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。

## 背景

R10 要求：真实 STORE SD 写根中，每个后续 segment 的写侧 PMP 单次耗时不超过首段的 1.5 倍。目前第八段是首段的 2.13 倍和 2.25 倍。

第一轮的做法和逐段 TSV 见 [result-seg-growth54.md](result-seg-growth54.md)，用断言水位的做法已合入 `281b06ac`。剩余的差额分散在化简、构图、定义投影和寄存器读回几处。

## 要做的

1. 在 `1fcdba53` 上，复用 seg-growth54 的只读窗口探针（`output/seg-growth54-20261201/meter.patch`，只计数，不改执行），逐段计时以下四项：
   - 化简（native simplify 的次数和耗时）；
   - 构图；
   - 定义投影；
   - 寄存器读回。

   同时记录每段访问的前提数和表达式节点数。
2. 挑出能把某一项计数或耗时降一个数量级的点，例如：
   - 后续段反复访问已在前段固化的前提；
   - 重复化简同一子图。

   实现时保持语义不变，不加开关。
3. 验收：
   - 冻结 SD 后续段与首段之比降到 1.5 以内；做不到的，给出剩余的分账；
   - LOAD 同时检查；
   - 全矩阵和库单测按公共规则跑。
4. 报告写到 `codex-out/result-seg-growth-r2-75.md`。
