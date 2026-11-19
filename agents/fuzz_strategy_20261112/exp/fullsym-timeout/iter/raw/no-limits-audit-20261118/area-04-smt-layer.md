只读审计已完成。目标目录是只读挂载，指定的新文件 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-04-smt-layer.md` 未能创建。完整报告如下。未修改工作区，未运行 Cargo 或 isarch。

# 区域 04 · SMT／求解层探索限制审计

**当前主线有 6 项会限制探索或跳过判定的机制，0 项在普通 SMT 缺省路径生效。另有 1 处分支可行性与布尔证明的预算耦合已去除，2 项有限域机制仍只在候选分支。保留 2 项时间限制和 14 组诊断限制。**

需要优先处理的是无 SMT 模式写死的 **256 次结构证明访问预算**，以及有限域候选启用后隐式采用的 **64 值上限**。`bool_proof_rlimit` 已经缺省不限。`--smt-timeout` 省略时是否不限取决于构建方式，默认 `make solve-*` 路径实际使用 **60 秒单次调用限时**。

审计基于 Isla `f983744c`。父仓库 gitlink 为 `0bc1af75`，两版本在 `isla/isla-lib/src/smt.rs` 和 `isla/isla-lib/src/smt/` 下无差异，审计范围内也无未提交变更。下表中 `smt.rs` 和 `smt/` 均相对于 `isla/isla-lib/src/`。

## 探索与判定限制

| 文件:行号 | 名称／键 | 当前值与缺省状态 | 对探索及 DAG 的影响 | 去除方案 |
| --- | --- | --- | --- | --- |
| `smt/proof_budget.rs:4`、`smt.rs:3096`、`smt.rs:3146`、`smt/query.rs:205`、`isla/src/isarch/region_options.rs:36` | `execution_limits.solver.bool_proof_rlimit`、`--region-bool-proof-rlimit` | **仍在，缺省 `0` 即不限**。显式值为 `u32`，TOML 和 CLI 拒绝负数及超出 `u32` 的值 | 正值只进入活动事务中的可选 `BooleanProof` 独立求解器。资源耗尽可回 `Unknown`，布尔结果保留原符号表达式，可能少折叠一些条件。范围、分支、终态求解没有继承此设置 | 保留可选配置和 `0` 缺省。`u32` 上界来自 Z3 参数接口，保持超范围拒绝 |
| `smt/no_smt.rs:159`、`smt/no_smt.rs:237` | `unsigned_upper` 结构证明预算 | **仍在，写死 `256` 次访问**。启用相关无 SMT 路线后生效 | 访问额度耗尽后放弃该轮无符号范围证明。若表达式化简也无法证明，安全检查记录为假设并加入条件，影响无 SMT 候选能获得的安全证明。普通 SMT 缺省路线不走这个安全检查 | 删除计数参数和耗尽分支，用迭代遍历并按 AST 缓存已算出的上界。保留位宽和回绕检查 |
| `smt/no_smt.rs:39`、`smt/no_smt.rs:73`、`smt.rs:3073`、`smt.rs:3236`、`isla/isla-lib/src/executor.rs:2999` | `no_smt`、`no_smt_keep_bool_proofs` | **仍在，两者缺省 `false`**。后者只在 `no_smt=true` 且 `skip_bool_proofs=false` 时合法 | 可选验证返回未查询状态并保留带守卫候选。遇到必须求解且结构计算无法完成的操作时，可提前结束路径，例如必须具体化的 `Monomorphize`。候选带未认证标记 | 保留显式实验开关和关闭缺省。保持未查询、`Unknown` 和 `Unsat` 的区别 |
| `smt.rs:3030`、`smt/dedup.rs:39`、`isla/isla-lib/src/executor.rs:2195` | `skip_branch_checks` | **仍在，缺省 `false`**。显式开启或启用 `no_smt` 时跳过 | 真、假两臂在未查询时都可继续成为带守卫候选，可能多保留不可行候选，同时失去提前判死的机会 | 保留显式实验开关和关闭缺省。已经验证为不可达的分支继续按原规则处理 |
| `smt.rs:3052`、`isla/isla-lib/src/primop.rs:143` | `skip_bool_proofs` | **仍在，缺省 `false`**。无 SMT 模式也会跳过，除非显式保留这类证明 | 可选布尔恒值证明返回 `Unknown`，调用方保留符号定义。DAG 可能保留更多布尔条件和分支 | 保留显式实验开关和关闭缺省 |
| `smt/no_smt.rs:53`、`smt.rs:3040`、`smt.rs:3077`、`smt/deferred_assertions.rs:150`、`isla/isla-lib/src/executor/region_merge.rs:561` | `defer_exit_check` 对活动区域内判定的影响 | **仍在，普通 SMT 缺省 `false`**。无 SMT 模式也进入延后路线 | 区域内分支可先保留完整守卫。被挡下的通用查询可返回 `Unknown`。可转为义务的断言在根出口验证，出口验证失败可拒绝区域合并，影响哪些片段能作为合并结果进入 DAG。义务向量逐项累计 | 保留显式开关和关闭缺省。保留根出口义务验证，无需修改义务容量 |
| 候选 `aac06dcc` 的 `smt/finite_domain.rs:141`、`:211`、`isla/isla-lib/src/config/path_merge.rs:70`、`isla/src/isarch_main.rs:688` | `finite_domain_max` | **主线不存在**。候选 TOML 缺省 `None`，启用枚举且省略键时实际取 `64`。配置类型为 `Option<NonZeroUsize>` | 域超过上限时放弃整个结构候选集。普通 SMT 可回到模型取值，无 SMT 在必须具体化时可能提前结束，少留下一部分正常候选和后态。条件折叠同样会失去该域证据 | 将功能开关与 `Option<NonZeroUsize>` 上限独立传入。启用后省略上限即不限，保留显式正数。超限仍放弃整个结构域，保持穷尽性 |
| 候选 `aac06dcc` 的 `smt/finite_domain.rs:211`、`:255`、`:295`、`isla/isla-lib/src/executor/symbolic_length.rs:131` | `finite_domain_enumeration`、`finite_domain_masked_slices` | **主线均不存在**。候选均缺省关闭 | 关闭枚举时跳过结构域提取。关闭掩码切片扩展时少识别一类已受约束的位向量域。普通 SMT 仍有原路径，无 SMT 对需要具体值的操作可能较早结束 | 候选维持现有启用方式，便于回退。合入前先让启用状态支持不限，避免把是否启用与是否设限绑定在一起 |

**已去除的耦合。** `1d0f0f62` 已在当前 HEAD 的历史中。它把区域分支从 `BooleanProof` 改为 `BranchFeasibility`。`smt/dedup.rs:55` 与 `smt.rs:3096` 证实当前即使显式设置正的 `bool_proof_rlimit`，区域分支也不吃这份预算。真实求解返回 `Unknown` 时，区域仍可按既有规则拒绝推演。

**有限域版本核对。** `bb0f4448` 的提交树含配置及 `map_or(64, …)` 接线，结构层文件 `smt/finite_domain.rs` 由后续整合提交 `161bc512` 补入。上表的执行细节取自 `aac06dcc` 的完整提交树。这些候选均未进入审计所用的 HEAD，不能把 `64` 记作主线缺省，也没有证据表明主线曾经启用后又删除该上限。

## 保留的时间限制

| 文件:行号 | 名称／键 | 当前值与缺省状态 | 对探索及 DAG 的影响 | 处置 |
| --- | --- | --- | --- | --- |
| `smt/z3_timeout.rs:69`、`:219`、`:259`、`:344`、`isla/src/isarch_main.rs:546`、`isla/scripts/run.mk:198`、`isla/Cargo.toml:117` | `--smt-timeout` | **仍在**。CLI 省略得到 `None`。Cargo 缺省构建使用直接调用，没有这项调用限时。启用 `smt-thread-interrupt` 后，省略参数仍回落为 **60 秒**。`make solve-*` 缺省启用该特性并显式传 `1m` | 普通 SAT、带假设 SAT 和模型求值超时后走错误路径，可能使区域或路径提前结束。中断后仍等待 Z3 调用返回 | 保留时间限制。让帮助和诊断显示构建实际使用的上限 |
| `smt/z3_timeout.rs:378`、`smt.rs:3370`、`isla/src/isarch/exec.rs:924`、`:2394` | 终态求解独立限时、`ISLA_RISCV_MODEL_TIMEOUT_MS` | **仍在**。缺省 `30_000 ms`，无可复用模型且构建开启中断特性时才生效 | 终态求解超时后记录失败并结束该路径的收集。本次中断使用独立时限，现有错误构造会填入普通操作时限，报告可能写错 | 保留独立限时。将实际使用的时限传给超时错误构造 |

程序或路径超时、scheduler 外限和 RSS 上限按简报保留。此次在 SMT 审计范围内未发现另设的 RSS 拒绝门槛，也未发现普通求解器统一设置正的 Z3 `rlimit`。公开的 Z3 参数设置接口仍支持调用者显式设置。

## 诊断限制

| 文件:行号 | 名称／键 | 当前值与缺省状态 | 影响 | 处置 |
| --- | --- | --- | --- | --- |
| `smt/z3_timeout.rs:82` | 查询探针事件 | 缺省关闭。开启后 `check` 200,000 条、`round` 8,192 条、其他 250,000 条，每类另打一条截断标记 | 少输出探针事件 | 诊断，不动 |
| `smt/query.rs:221`、`:256` | 查询结构统计 | 缺省关闭。每两次回边间采第一条真实查询，前提和目标各统计至 100,000 个 AST 节点 | 停止统计并标记截断，实际公式仍完整 | 诊断，不动 |
| `smt/query.rs:774` | 前缀固化日志 | 缺省关闭，最多 2,048 行 | 只停日志 | 诊断，不动 |
| `smt/transaction.rs:54` | 事务探针快照 | 缺省关闭，缓冲断言明细最多 4,096 项，同时记录总数和省略数 | 保存点与待提交断言仍完整 | 诊断，不动 |
| `smt/deferred_assertions.rs:40` | 延后验证摘要 | 缺省关闭，最多 128 行 | 只截摘要 | 诊断，不动 |
| `smt/deferred_assertions.rs:194`、`:201` | 待证义务导出 | 缺省关闭。只导出 SAT 且义务数至多 8 的查询，进程最多 4 份，附值选取 2 位宽符号 | 查询先验证全部义务，结果随后用于导出筛选 | 诊断，不动 |
| `smt/dump.rs:529`、`:702`、`isla/src/isarch_main.rs:622` | 慢查询导出 | 缺省关闭。有目录后阈值缺省 20 秒、最多 5 份，两值均要求正数 | 少导出文件，原求解结果照常返回 | 诊断，不动 |
| `smt/dump.rs:389`、`isla/isla-lib/src/executor/stats/region_progress.rs:408` | 指定位置查询导出 | 缺省关闭。仅选择一个调用实例及第 2、4、6、8 轮 | 筛选回放文件 | 诊断，不动 |
| `smt/dump.rs:410`、`:440`、`smt.rs:3205`、`isla/isla-lib/src/config/region_options.rs:107` | 同 Context 对照 | 缺省关闭。最多两个位置，每位置每轮一次，诊断重查原生限时 1,000 ms | 重查结果只记日志，原查询结论仍用于执行 | 诊断，不动 |
| `smt/witness_shadow.rs:72`、`:527` | 局部见证补全影子查询 | 缺省关闭。诊断求解器原生限时 10 ms | 补全结果用于对照，主查询照常执行 | 诊断，不动 |
| `smt/no_smt.rs:8` | 无 SMT 事件日志 | 路线缺省关闭。启用后按事件及位置打印前 4 次和计数为 2 的幂的记录 | 汇总仍计入所有事件 | 诊断，不动 |
| `smt/z3_timeout.rs:115`、`isla/isla-lib/src/timeout.rs:43` | 慢调用日志与路径统计 | 路径统计常开，保留一条最慢调用。详细日志仅记录至少 1 秒的调用 | 汇总包含全部调用，逐条日志只保留慢调用 | 诊断，不动 |
| `smt/z3_timeout.rs:154`、`:177`、`smt.rs:1677` | `smtperf` 排行 | 编译特性缺省关闭。输出最快、最慢各 3 条，源位置耗时最多 10 条 | 只限排行输出 | 诊断，不动 |
| `smt/dump.rs:561` | 展开 AST 树大小统计 | 随导出启用，计数饱和于 `u64::MAX` 并打标 | 只限元数据计数 | 诊断，不动 |

## 其余核对项

| 文件:行号 | 名称／键 | 当前值与缺省状态 | 对探索及 DAG 的影响 | 处置 |
| --- | --- | --- | --- | --- |
| `smt/transaction.rs:81`、`:131`、`:180`、`:277`、`smt/logical_arm.rs:61` | 事务与保存点深度 | SMT 层未发现固定最大深度。保存点和逻辑臂按需增长 | 回滚时按保存长度撤销本次事务内容。区域准入深度由本区域之外的执行器决定 | 保留保存与回滚语义 |
| `smt/query.rs:12`、`:99`、`:129`、`:709`、`smt/dedup.rs:5`、`smt.rs:1988` | 查询策略和缓存 | 默认策略下，适用的目标形状检查到 256 次节点／边访问就选快照。每个活动区域复用一个辅助求解器，证明记录各保存一项，模型具体值缓存无固定条数 | 快照和增量查询均获得完整前提。前缀失配会重建或撤回旧后缀，证明缓存未命中时走正常查询 | 保留。256 控制查询形态，改变它会影响耗时，但不会截短公式 |
| `smt/witness_shadow.rs:12`、`:132`、`:441`、`:494`、`:560`、`:638` | 见证缓存与修补候选 | 缺省关闭。保留最近 4 个模型，只试零／全一扩展及简单等式修补。缺失标量遍历遇到第 100,001 个节点时放弃，修补最多剥 4 层 `not`，抽取深度达到 16 时放弃 | 这些阈值会漏掉快速 SAT 见证，未命中仍走完整求解。成功复用要求同一见证满足全部当前前提 | 保留有界快路。禁止把快路失败用作区域拒绝或 `Unsat` |
| `smt/arithmetic.rs:15`、`:50`、`smt/smtlib.rs:375` | 等价化简识别边界 | 余数优化最多访问 32 个待识别项。常量求值有 `i128` 表示检查 | 识别失败时仍编码原表达式 | 保留 |
| `smt.rs:1890`、`:2004`、`:2196`、`smt/no_smt.rs:104`、`:139`、`:167` | 值表示、枚举构造子与终态多样化 | `B::MAX_WIDTH` 与无 SMT 的 128 位结构值表示限制仍在。`get_finite_domain_var` 只读 Bool、BV 和枚举，枚举构造子遍历无固定候选数限制 | 超出表示能力可能无法具体化。`get_finite_domain_var` 的类型筛选只影响非法终态的代表值多样化，该消费者每路径尝试一个候选，见 `isla/src/isarch/exec.rs:1090`。这与候选分支的 64 值上限是两个机制 | 保留表示检查。支持更宽的结构值需要扩展表示能力。终态采样策略的修改归其消费者 |
| `smt/z3_timeout.rs:368`、`smt/query.rs:145`、`:761`、`smt.rs:851`、`:2452`、`smt/transaction.rs:141` | FFI 长度和标识符宽度 | Z3 接口的 `c_uint`／`u32`、Rust 的符号 ID 与事务 ID 有表示边界。多处使用检查转换，枚举成员数传入 FFI 时用 `as c_uint` | 极端规模下可能失败或遇到整数表示问题。未发现基于这些宽度配置的探索配额 | 保留检查。若处理极端规模，优先对 FFI 长度做检查转换或分批保持完整公式 |

## 检索方法

- 用 `rg --files --hidden isla/isla-lib/src/smt` 枚举区域文件。用 `rg -n` 检索 `rlimit`、`timeout`、`budget`、`quota`、`max`、`depth`、`capacity`、`Unknown`、`truncate`、`take`、`try_into`、数值比较，以及 `Z3_*param*` 和 `Z3_solver_check*`。用 `nl -ba` 核对生产分支、诊断分支和测试分支。
- 追到 `config/path_merge.rs`、`config/region_options.rs`、isarch CLI 和 `scripts/run.mk` 核对缺省及接线。检索了 `isla/configs` 和 `sail-riscv/configs/isla/workarounds`，未发现显式配置上述布尔预算、跳过判定、延后检查或有限域键的 TOML。
- 用 `git status`、`git diff`、`git log -S`、`git merge-base --is-ancestor`、`git ls-tree`、`git grep` 和 `git show` 核对主线、父仓库 gitlink、已去除的耦合与候选提交。结论来自静态源码，无运行结果。

## 建议的改动清单

1. **删除无 SMT 结构证明的 256 次预算。** 修改 `smt/no_smt.rs:159` 和 `:237`，移除 `budget`。用迭代遍历及按 AST 缓存的上界计算处理深式和共享子式，保留位宽及回绕语义。复核超过 256 次访问仍可证明的表达式，以及带回绕、无法证明的表达式。
2. **有限域候选合入前去掉隐式 64。** 修改候选 `isla/src/isarch_main.rs:688`、`smt.rs:661`、`smt/finite_domain.rs:137` 和 `:211`，独立传入启用状态与可选限额。只在给出显式限额时检查 `values.len()`。复核三种情况：关闭枚举、启用后缺省覆盖超过 64 个已知候选、显式限额触发普通求解或无 SMT 的未完成状态。
3. **保留已经不限的布尔证明缺省。** `smt/proof_budget.rs:4` 保持 `0` 映射为 `None`，`smt/dedup.rs:55` 保持分支独立用途。现检出的 workaround 没有这组 SMT 键需要移除。
4. **对齐 SMT 时间限制的显示和实际值。** 在 `smt/z3_timeout.rs:69`、`:219`、`:235` 及 `smt.rs:3402` 接通实际生效的时限，并更新 `isla/src/isarch_main.rs:449` 的帮助。直接构建报告调用无时限，线程中断构建报告其有效限时，终态错误报告独立 deadline。保留当前时间缺省。
