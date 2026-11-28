# 路径合并校准状态

循环拆片修复在私有分支 `perf/loop-split-20261128`，提交 `76e4bc96` 和 `130832f3`。L15 的 12 格通过，原有 1248 格逐格一致。真实 LOAD 在 `@94` 拆片，SD 在首段译址到限，后续段 PMP、跨段 RAM 版本和 `@298` 汇合待验。 [修复与验证](result-loop-split-pending.md) · [议题计划](plan.md)
