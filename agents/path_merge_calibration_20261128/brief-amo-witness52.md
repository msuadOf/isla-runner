# 简报：AMO 两处长查询，第二轮（sol high，2026-12-01）

## 背景

[amo-queries47](result-amo-queries47.md) 的"完整快照新建求解器"没有效果：AMO 跑满 1,200 秒仍有 164 条未完成路径，两个热点的单次查询仍要 850 秒和 714 秒。两个热点是：

- `checked_mem_read@13`（`sys/mem.sail:224`）：按 `within_mmio_readable` 分支做前缀组认证；
- `translateAddr`（`sys/vmem.sail:442`）：对 `Ok`／`Err` 标签分支做可达性查询。慢查询全部返回 `Sat`。

此后主线合入了 [arm-error-fix48](result-arm-error-fix48.md)，isla `d77c384c`。它的做法：

- 失败臂先沿 ITE 链做局部反证，判死前不调用 Z3；
- 剩下的按片用选择符析取，批量证明。

## 要做的

1. **复测**：在 isarch 最新头上，AMO 跑 1,200 秒（`-T 32`，IR 和 TOML 照 [retest42](result-retest42.md)）。看两处热点还剩多少次查询、耗时多少，并按查询结果分成 `Sat` 和 `Unsat` 两类。
2. **`Unsat` 一类**（前缀组认证中被删掉的组）：
   - 评估能否复用 `arm_error_proof.rs` 的局部反证，或者用"同片析取"一次证完；
   - 能就接入。语义上要说明：被删掉的组的到达守卫，确实与前缀矛盾。
3. **`Sat` 一类**（`translateAddr` 标签分支）：
   - 见证池里的模型为什么验不过完整前提；
   - 能否从出口片模型，或者另一侧标签的见证，修补出这一侧的见证。[ok-branch34](result-ok-branch34.md) 的思路是用标签析取项修补等式；
   - 能否把这条分支查询推迟到区域认证时一并完成（参考已合入的"仅分支的比较推迟到区域认证"）。
4. **实施**：选能降一个数量级的通用修法实施，先写红绿测试。

## 约束

- **分支**：原子相关的改动走独立分支 `perf/amo-witness52-atomic-20261201`。修法若是通用的（对 LOAD、STORE 同样生效），放在 `perf/amo-witness52-20261201`，并在报告里说明理由。
- **验收**：
  - AMO 跑 1,200 秒，两处热点的查询耗时显著下降，能完成或推进明显更远；
  - 冻结 SD／LOAD 跑 600 秒不变慢；
  - 全矩阵和库测试通过。
- **工作树**：`.worktree/isla-amo-witness52-20261201`，基于 isarch 最新头，用 git worktree，不复制源码。
- **提交**：一个功能一个提交，说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。
- **禁止事项**：不改 isarch、STATUS.md、子模块指针；不 push、不 merge；不加开关、环境变量；不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- **长任务**：交给 scheduler，优先 4090，不指定 preston；不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- **并行**：另有 6 个任务同时在改执行器文件。交付前 rebase 到 isarch 最新头。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-amo-witness52.md`，中文。先写结论，再写实现（文件:行号）、证据和提交号。
