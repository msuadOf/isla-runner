# 简报：把长根里的代入／化简改成按子图增量（稀疏重建）

## 依据（必读）
[result-simplify-incremental.md](result-simplify-incremental.md)：Z3 的 `Z3_simplify`／`Z3_substitute` 每次调用都新建改写器、不跨调用缓存，API 层无法增量；但长根里相邻两次调用的输入平均约 1.8 万节点、只有 0.4%–2.5% 是新节点，且各缓存的完整键重复率为 0–13%。所以收益只能由 Isla 在外面做“只重建受影响的节点”。报告「可做的增量及正确性边界」列了 5 项，**本任务做第 1、2、3 项**（第 4、5 项视余力，先不做）。

## 做什么（均以 `isla-lib/src/smt/…` 当前源码为准，行号来自报告，先核对）
1. **分支候选排除的稀疏重建**（`finite_domain/prefix_index.rs:577–584` `excludes_branch_candidate`）：直接求值回退处，复用 `finite_domain/projection.rs:98–137` `AnchorProjection::project_assertion` 已有的“只重建受影响节点（`Z3_update_term`）”机制和同一候选的重建表，代替整式 `Z3_substitute` + `Z3_simplify`。保留“代入前后结构恒等判断”，只有代入后恒假才排除候选；量词保持现有原生路径。已检查／已排除进度仍须随守卫与前缀版本失效（沿用现有 `invalidate_candidates`）。
2. **联合候选 `Rewrites::narrow` 的子图复用**（`finite_domain/rewrites.rs:151–184`）：在原生回退处，把现有“按断言依赖掩码筛无关替换对”扩展为子式级：子式与选定锚点无关就直接用原 AST；相关子式按（同 Context、节点、有序替换对）缓存重建结果，缓存引用设上限（按条目数，达限整体回收，写明数值与理由）。含绑定器的子树保留原生代入。父节点命中替换就停止替换其后代、恒等替换也遮住后代、新引入的 AST 不再被同一替换向量改写——这些 `expr_safe_replace` 的语义必须保持（见报告 C 探针：同时代入 `[x→y,y→z]` 与顺序代入结果不同）。
3. **精确重复化简按原输入缓存**（`smt/no_smt.rs:148–157` `structural_bool`，以及 `Rewrites::simplified` 的上一步残余）：记录（输入 AST，有效化简参数）→（结构真值，残余 AST）；键和值保活；按 Context 与参数隔离；超时、步数限制、中断得到的未完成结果**不**入缓存。窗口里“先前的输出再被调用”只是候选，须证明对该入口等价才能跳过，不能假设已达不动点。

## 不变量与硬约束
- 结果必须与改前逐项一致：同一输入的真值、残余 AST 的结构（用独立求解器检查不等价为 UNSAT，或 AST 结构相等）、候选排除结果、DAG 输出相同。
- 不同 Context 的 AST 指针、ID 不得跨 Context 使用；缓存按 Context 持有。
- 不加探索限制，不加静默兜底；缓存开关用 TOML/CLI（`[execution_limits.…]` 现有位置，字段名遵循现有风格，缺省**开**——“能合并就合并、缺省开”；同时提供关闭开关用于对照）。不用环境变量。

## 测试（TDD，红到绿）
- 每项一个红测：构造邻近输入（新节点占比小、含菱形共享、含量词、含与锚点无关的大子式），断言新路径调用 Z3 的次数（用已有计数或加测试用计数器）显著少于旧路径，结果与旧路径一致。
- 等价性：开/关两条路径对随机构造的断言集逐个比较结果。
- 整库：isla-lib release（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6（开/关）、区域臂测试组、`cargo fmt`、MRET 冒烟（见 `result-pg-finish.md` 的命令）。

## LOAD 对照（验收）
基线与候选各一场，同一 `-T 32`、冻结 RV64D IR、`scenario-B-retry.toml`（命令见 `.worktree/isla-simplify-incr-20261124/artifacts/run-probe.py`），本机 `taskset` 限 32 核以减少互扰；长根约 400–900 秒才进入，所以程序限时 **1500 秒**、外限 1560 秒，两场顺序跑，记录 uptime。记录：长根（`vmem_read_addr@149`）进入后同一墙钟段内的推进（各根结束时刻、已结束根数）、libz3 占 CPU 比例及 `Z3_simplify`／`Z3_substitute` 调用数、总 CPU、RSS。通过标准：结果等价，CPU 不增加，RSS 增加不超过 20%，长根推进有可测提升；若提升不明显，写出调用数和耗时的变化供下一步判断。

## 规矩
工作树：`git -C isla worktree add ../.worktree/isla-incr-rewrite-20261124 -b perf/incr-rewrite-20261124 isarch`（基于 `ee7db87e`）。中文；TDD；`cargo fmt`；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。报告：`result-incremental-rewrite.md`（先结论后例子）。
