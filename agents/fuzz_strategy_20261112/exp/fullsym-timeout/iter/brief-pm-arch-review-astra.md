# 简报：path merge 架构独立审查（Astra，只读）

## 目的

用户要求从整体上审一遍 Isla 的 path merge（区域合并）实现：架构、性能、代码简洁与复用，以及合并能力（更快完成合并、合并更多路径）。Claude 会独立做同样的审查，再把两边结论合起来出方案。你的报告是其中一边的输入，请独立判断，不要等 Claude 的结论。

## 范围

`isla/` 主线 `isarch@e80727c4`（只读，直接读 `/data1/baiyifan/workplace/isla-runner/isla` 工作区，不要切分支）。重点：

- `isla-lib/src/executor/` 下的 `region_engine*`、`region_merge*`、`region_summary*`、`region_arm.rs`、`merge_*.rs`、`speculation.rs`、`frame.rs`、`task.rs`、`concrete_values.rs`、`arm_workers.rs`
- `isla-lib/src/config/path_merge.rs`、`region_options.rs`；`isla-lib/src/smt/finite_domain*`、`witness_shadow.rs`
- 现有测试：`isla/test/path-merge/`（Sail 场景、`.shape` 期望、`run_scenarios.py`）、`isla-lib/src/executor/tests/`

背景数据（先读）：
- [analysis-store-bottleneck-1128.md](analysis-store-bottleneck-1128.md)：STORE 被拒的 30 次推演与 SB／SD 的对比；
- [analysis-load-concrete-length-1128.md](analysis-load-concrete-length-1128.md)：具体化投影每个候选重走整条定义链；
- [analysis-defaults-on-1128.md](analysis-defaults-on-1128.md)：开关现状。

## 要回答

1. **架构图**：主要模块、数据流（区域入口 → 臂推演 → 出口汇合 → 认证／部分提交 → 发布），每块的文件与核心函数（文件:行号）。
2. **合并能力的缺口**：哪些语义上可以合并、却被拒绝或拆开的情形，按常见程度和影响排序。至少覆盖以下几类，并补充你发现的其他情形：
   - 状态效应判定（`StateEffect`）；
   - 符号宽度与 `RetryOperand`；
   - 循环与不同迭代次数；
   - 早返回与异常；
   - 带守卫的事件；
   - 嵌套区域的局部化；
   - 外层汇合的最少路径数。
3. **性能**：哪些地方有重复工作、全量扫描、可以降一个数量级的点，给出证据（代码位置，能用已有日志数据佐证的更好）。
4. **简洁与复用**：重复实现、过度分支、开关过多（列出 `path_merge` 配置里仍保留的开关，以及哪些应原生化或删除）、职责不清的模块。
5. **测试覆盖**：现有 Sail 场景覆盖了哪些合并能力，缺哪些，每项缺口给一个最小 Sail 示例的思路。

每条发现写清：现象、代码依据（文件:行号）、影响、建议方向。只做事实核查和建议，不写实现代码。

## 规则

中文；只读：不改源码、不提交、不跑 cargo、不跑 isarch、不提交 scheduler 任务；可以读 `.worktree/` 下的已有日志和报告。不要开二级子代理。单步 30 分钟无进展就停下写进报告；**总时长上限 3 小时**，到点先交报告。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-arch-review-astra.md`，先结论后例子，结论按影响排序。
