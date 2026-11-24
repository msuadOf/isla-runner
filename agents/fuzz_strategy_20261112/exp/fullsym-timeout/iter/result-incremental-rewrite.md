# LOAD 的增量代入与化简

候选位于 Isla 工作树 `perf/incr-rewrite-20261124`，基于 `ee7db87e`。六项改动均有独立 TOML 开关，缺省开启。B 保留复杂残余需要的二次处理，实测原生化简输出可能还会改变结构。候选未提交。

## 源码核对与实现

| 改动 | 处理方法及边界 |
| --- | --- |
| 1. 分支候选排除 | 原有直接求值未判定时，借用 `AnchorProjection::project_assertion`，同一候选、同一锚点的相关断言共享子式重建表。纯投影进入已有 `Rewrites::single`。代入产生结构变化且结果恒假才排除，绑定器子树仍由 Z3 代入。 |
| 2. 联合候选 | 将已有断言依赖掩码扩展到子式。无关子式沿用原 AST。相关子式按节点与有序局部替换对缓存。命中父节点就截断遍历，包括恒等替换。替换值直接返回，重复键保持原生优先级。绑定器使用完整有序向量走原生代入。每张子图表在一次重建完成时达到 65,536 条便整表释放，可容纳约三个本轮观察到的 1.8 万节点长式。键和值在其 Context 内保活。 |
| 3. 精确布尔化简缓存 | 在持有 AST 的 Context 内用原输入及默认／三项 BV 化简参数模式作键，缓存真值和残余。16,384 条后整表释放。有限 timeout、rlimit 或自定义全局参数走原生入口，原生失败、中断、步数耗尽的结果无法入表。 |
| A. 普通前缀缓存 | 普通和活动守卫分别维护依赖和候选水位。回退先使被删断言对应的 `ExcludedAt` 失效并截断检查水位，再释放相关断言的保活引用。下一次查询重建失去引用的依赖索引。守卫切换通常只清守卫层，发生全量改绑或缓存触及保活水位时可淘汰普通层。普通纯改写到软水位后沿用两代回收。 |
| B. 复用窄化结果 | 已判定真值和稳定的布尔字面量直接使用。派生定义路径如果改用已判定的另一个残余，就同步更新其真值。带未知真值的复杂残余仍经原入口处理，并从精确输入缓存获得已知结果。 |
| C. 无关谓词 | 第一个未被排除的候选触发一次依赖检查。如果谓词 AST 不含锚点，只算一次其原始结构真值。全部候选已被排除时仍返回假，正反两支均可判死。绑定器保守地计为相关。 |

开关在 `[execution_limits.path_merge]` 下。按表中顺序分别是 `branch_candidate_sparse_rewrite`、`joint_candidate_sparse_rewrite`、`structural_bool_cache`、`retain_ordinary_prefix_cache`、`reuse_narrow_truth`、`skip_independent_predicate_substitution`。运行 `isarch` 时也可通过 `--execution-limits-config` 加载独立 TOML。 [配置和代码][readme] · [简报](brief-incremental-rewrite.md) · [Carbon 分析](../agy/carbon-bottleneck-1.md)

**二次化简的反例。** 用 LOAD 同一套 Z3 `d6c9b4fbb` 生成的第 94 个 8 位表达式中，第一次化简得到子式 `(= #xff (bvshl #xfe k!3))`，第二次化简把等式两边交换。两次结果真值等价， AST 结构不同。B 的保护条件因此保留，避免给后续字面量识别和 DAG 构造传入不同结构。 [探针源码][idempotence-src] · [完整输出][idempotence-log]

## 正确性验证

- 六项红测均命中。整式分支／联合候选代入分别为 32／24 次，重复原输入触发 9 次化简，换守卫重做 32 次普通断言判定，窄化后再次处理 8 次，无关谓词仍做 1 次代入。实现后六项通过。量词、菱形共享、父节点恒等替换覆盖后代、撤回后缀再使用同一位置等边界分别在回归中检查。 [红测][red] · [绿测][green]
- 768 组确定性随机联合断言，开／关两套独立 Context 的结构真值、代入前后恒等性、残余 AST 输出逐项一致。 `isla-lib --release --lib` 通过 1,410 项，25 项忽略，按简报过滤旧失败 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。区域臂组通过 29 项，1 项忽略。 [整库][lib] · [区域臂][arms]
- Sail I1–I6 在 B64、T2 下分别跑关闭、递归、平铺合并。六个改写开关全关与全开各通过 18 项。18 份生成路径 JSON 仅排序路径条目后逐项相同。 [关闭][sail-off] · [开启][sail-on] · [逐文件对照][sail-compare]
- MRET 冒烟使用冻结 RV64D IR，`make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` 退出 0，产出 2 条用例，错误和未完成路径均为 0。 `cargo fmt --check` 与 `git diff --check` 通过。 [MRET][mret]

## LOAD 对照


### A／B／C 独立短探针

同一计数二进制，依次全关、仅 A、仅 B、仅 C、A+B+C。原简报 1–3 项在这五场均关闭。每场 `-T 32`、固定物理 CPU 32–63、程序 120 秒、外限 145 秒。表取各场最后可读计数，前缀重做的分子是在缓存清理后重查同一普通断言、锚点、候选的次数，含正常回退后重新引入的断言。主机 I/O 压力使各场完成工作量不同，因此这些数用于验证调用路径。 [配置与探针源码][short-src] · [全关][short-off] · [A][short-a] · [B][short-b] · [C][short-c] · [A+B+C][short-abc]

| 设置 | 普通断言检查 | 清理后重做 | 普通翻译 | 二次处理／窄化次数 | 二次处理进入 Z3 化简 | 无操作谓词代入／总谓词代入 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 全关 | 5,883 | 5,389（91.6%） | 962,499 | 248,458／248,458 | 23,544 | 6,730／6,842 |
| A | 342 | 88（25.7%） | 2,783 | 153,145／153,145 | 3,794 | 2,495／2,600 |
| B | 5,849 | 5,359（91.6%） | 934,217 | 151,299／167,984 | 12,582 | 6,678／6,790 |
| C | 3,758 | 3,413（90.8%） | 595,788 | 153,145／153,145 | 6,939 | 0／105 |
| A+B+C | 250 | 60（24.0%） | 2,378 | 142,516／153,145 | 3,791 | 0／105 |

C 单开直接跳过 4,298 次无关谓词代入，合并组跳过 1,721 次。A 的重做率低于基线，仍包含实际回退和断言重新出现。B 单开直接跳过 16,685 次二次处理，复杂残余仍按等价性边界处理。

[readme]: ../../../../../.worktree/isla-incr-rewrite-20261124/README.md
[idempotence-src]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/check-idempotence.c
[idempotence-log]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/check-idempotence.log
[red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/red-all.log
[green]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/green.log
[lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/isla-lib-release.log
[arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/region-arms.log
[sail-off]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-false.log
[sail-on]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-true.log
[sail-compare]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-path-compare.json
[mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/mret/output/log/MRET.log
[short-src]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/prepare-short-probes.py
[short-off]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-off/raw.log
[short-a]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-a/raw.log
[short-b]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-b/raw.log
[short-c]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-c/raw.log
[short-abc]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-abc/raw.log
