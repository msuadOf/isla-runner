# 简报 v2：首个上界逐值认证后提前返回（sol high）

接 [第一版结果](result-anchor-first-bound.md)：直接返回首个 `Bounded` 会让 `resolve_scalar_choice` 的 `RequireWithin` 因越界不可行值整组拒绝，方案作废。改为下面这个**结果不变弱**的方案。工作树、分支、基点同第一版（`.worktree/isla-anchor-first-bound-20261128`，`perf/anchor-first-bound-20261128`，`e9cec8de`）；第一版简报 [brief-anchor-first-bound.md](brief-anchor-first-bound.md) 的测试、测量、硬性规则、汇报要求照旧，以下只写改动的部分。

## 方案（Claude 已定）

`compute_finite_domain` 拿到第一个 `Bounded(values)` 时（实测通常是第 1 个锚点、即目标本身，1–3 个值）：

1. 对每个值 `v` 在当前前缀下判定 `sym = v` 是否可满足：先用见证池（`witness_shadow` 现有的 SAT 见证判定，区域外普通检查已在 `e9cec8de` 接入）；不能由见证证明时，走现有统一求解入口做一次检查。不要另写求解调用路径，复用 `project_finite_values` 里 `Known` 补充认证已有的检查方式（读源码找到它的判定点，测量报告中“补充认证”一节）。
2. 结果处理：
   - 全部值 Sat：返回 `Known(values)`。理由：每个锚点结果都是可行值的超集，已证可行的值任何锚点都排除不掉，原扫描最终结果只能 ⊇ 这个集合，而它本身是精确值域，比原结果更精确。
   - 有值 Unsat：从集合里删掉；剩余的若全部 Sat，返回 `Known(剩余)`；若剩余为空，说明前缀不可满足，按现有对不可满足前缀的处理（读源码确认，不要自创）。
   - 任一值 Unknown、超时、或当前模式不允许发起查询（延后区域查询模式、无 SMT 模式等）：放弃提前返回，继续原来的完整扫描，结果与改前完全相同。
3. 不加任何开关、不加次数上限。

## 必须覆盖的测试

- 第一版的反例（`artifacts/caller-dependency-test.patch`：`x∈{0,1}`，目标 `ite(x=0,4,ite(x=1,5,12))`，`RequireWithin(1..=8)`）：新方案下 12 被判 Unsat 删掉，返回 `Known({4,5})`，标量选择接受两个候选。
- 全部 Sat 的情形只投影 1 个锚点并返回 `Known`。
- 某值 Unknown（或延后模式／无 SMT 模式）时行为与改前逐字段相同。
- 现有有限域相关单测全部通过。

## 测量

同第一版：LOAD 600 秒同窗对照，报最慢 5 次入口前后墙钟、新增的认证检查次数与累计耗时（见证命中多少、原生检查多少）、成功根数、未完成路径、CPU、RSS、共同收尾根逐根一致性、发布签名。最慢入口降到 1 秒以内再跑 LOAD 7200 秒和逐叶 `--check-samples`；STORE 300 秒短测确认无回退。
