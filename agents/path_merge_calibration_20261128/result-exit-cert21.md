# 冻结 SD／LOAD 整组出口诊断（2026-11-29）

**建议 Claude 优先选两项：认证时把原始反例合在一起化简；候选出口先用一条正常退出片的模型验证完整前提。** 前者有冻结数据支持的重复工作，后者需要先解决真实模型的来源。两项都保留原来的证明条件。

- **义务认证慢在逐项化简和随后的一次 Z3 求解。** 旧长跑中，SD 的 2,482 条义务已合成一次析取，认证用 1,134.97 秒，切片和重放合计仅 18.15 秒。定点复测发现，每次读取一个反例都会触发绑定的首次化简：SD 累计 984.14 秒，LOAD 累计 689.07 秒。SD 的 2,482 个反例逐根计数达 3.22 亿个节点，一起计数只有 28.23 万个。若把逐根成本降到十分之一，即使原生求解耗时持平，旧档整段认证也有望从 1,135／1,026 秒降至约 601.5／483.3 秒；这是估算。 [旧 SD][sd-old] · [旧 LOAD][ld-old] · [SD 定点数据][sd-analysis] · [LOAD 定点数据][ld-analysis]
- **候选出口需要找到至少一个正常可达状态。** LOAD 复测中，4 个旧模型经 8 次尝试仍未验证成功，随后把 73 条已发布断言和 3,901 条假设交给一次原生查询，合计 222,425 个不同 DAG 节点。完整见证若能在秒级核验命中，可避开这次调用。旧长跑的 1,718／1,834 秒是 SD／LOAD 从义务返回到程序限时的窗口；直接观测到原生入口的是本次 LOAD。 [LOAD 探针][ld-probe] · [两小时原记录](result-join-2h13.md)
- **SD 的出口公式规模和原生调用次数仍缺测。** 4090 复测已取得全部 SD 义务的规模、站点及耗时；认证的原生查询连续 1,800 秒未返回，按简报停止，未进入候选可行性检查。SD 已证 `Unsat` 的依据来自旧长跑，两次耗时分别保留。 [SD 停止记录][sd-run] · [SD 调度结果][sd-job]

## 两阶段计时

下表把认证的主要操作各计一次。前五行按操作列出，数值为秒；“原生之外”是旧日志的精确差额。复测另在绑定读取和整次目标翻译的边界取时，便于确认差额的来源。切片和按需重放已分别扣除。“组卷与诊断”是整个认证扣去切片、重放、检查后的余量，含克隆候选定义、构造检查点、计数及探针开销，不能细分给某一子函数。

| 操作与基点位置（相对 `isla-lib/src/`） | 每组次数 | 旧 SD | 旧 LOAD | 复测 SD（4090） | 复测 LOAD（本机） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标翻译和检查准备，`smt.rs:4213–4281`；旧档为检查内原生之外的全部余量 | 目标 1 次，首次读取 2,482／2,523 项 | 592.75 | 603.46 | 目标翻译 984.23，其中首次读取 984.14 | 目标翻译 689.17，其中首次读取 689.07 |
| 整组 `CheckSatAssuming`，`smt.rs:4282` → `smt/z3_timeout.rs:136` | 1 | 521.06 | 401.63 | ≥1,800，停止时未返回 | 876.39 |
| 建独立 verifier 并重放，`smt/deferred_assertions.rs:569–572` → `smt.rs:4052` | 1，事件数见下表 | 15.45 | 15.60 | 缺结束汇总 | 19.32 |
| 组卷与诊断，`smt/deferred_assertions.rs:520–564、624` | 1 | 3.00 | 3.09 | 缺结束汇总 | 3.37 |
| 计算依赖锥，`smt/dependencies.rs:26` | 1 | 2.70 | 2.67 | 缺结束汇总 | 2.83 |
| **整个认证** | **1** | **1,134.97，Unsat** | **1,026.44，Unsat** | **按 30 分钟无进展条件停止** | **1,591.72，Unsat** |

SD／LOAD 的顶层析取在目标翻译结束后再化简分别只用 0.380／0.360 秒。时间已在取得各个 `Var(badᵢ)` 时花掉：`translate_exp` 读取绑定，`ConstBinding::ast` 在首次消费时化简整个绑定并缓存；`simplify_small` 对大图转入原生化简。每个不同的根会分别处理共用子图。认证时原生前提为 481 条已断言的约束加 1 条反例假设，SD／LOAD 的完整原生 DAG 分别为 298,621／320,005 个节点。 [首次取值源码](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/const_binding.rs) · [大图化简](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/rewrite.rs) · [SD 探针][sd-probe] · [LOAD 探针][ld-probe]

**LOAD 候选出口**从义务查询返回到进入候选入口相隔 6.93 秒，随后翻译缓冲断言用 0.483 秒，探针统计完整公式用约 0.155 秒。旧模型的完整核验用 1.077 秒，结果为 `no_valid_witness`；未完成解释的求值没有给出具体假值（`partial_false=0`）。高层调用 `check_sat`，底层有 3,901 项假设，所以实际调用 `Z3_solver_check_assumptions`。从候选入口到这次 C API 调用只有 1.715 秒。该调用持续超过 90 秒后包装器发出停止信号；信号后的退出标记不提供可满足性结论。两阶段原生查询的假设数依次是 1 和 3,901。 [LOAD 秒表和公式规模][ld-analysis] · [入口与停止记录][ld-run]

**SD 候选出口**的调用链由同一基点和配置确定。旧 SD 日志在末段片内 `segment_result` 留有 3,859 条缓冲断言的快照，采样时仍有活动守卫，之后还要收拢各片；它不能给出整组的最终断言数或 DAG 大小。原长跑没有该查询的进入 C API 事件，本次 4090 又在前一步停测，因此无法把 SD 的 1,718 秒都归给某次原生求解。若后续已安排本机冻结 SD 验证，可复用本探针取候选入口的 `size` 和 `ffi_begin`，同时保留切片、重放的即时结束标记，避免等待整段认证汇总。 [旧 SD 日志][sd-log] · [4090 定点记录][sd-probe]

## 两次查询分别证明什么

令 `E` 为拆片根的冻结入口，`F` 为重新纳入的输入类型域事实。第 `i` 个安全条件记作 `Cᵢ`，当时的事务守卫记作 `Gᵢ`，在它之前已成立且适用于这条路径的断言记作 `Pᵢ`。构造子义务检查标签匹配后才能取载荷，范围义务检查位宽、下标或切片符合范围。例如 `sys/mem.sail:184` 的 `(Some(e0), Some(e1))` 同时取 PMP 和 PMA 的异常载荷，SD 的构造子义务中有 957 条落在这一行。登记时先冻结 `badᵢ = Pᵢ ∧ Gᵢ ∧ ¬Cᵢ`，再把 `Cᵢ` 加入正常执行。后来的断言、正常出口的守卫不能反过来排除较早的错误。源码行号均按 Isla `f41ed31b`；探针工作树的插桩会移动显示行号。 [生成与前缀](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/deferred_assertions.rs) · [构造子解包](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor.rs) · [Sail 匹配](../../sail-riscv/model/sys/mem.sail#L184)

1. **安全性**。`deferred_assertions.rs:510–585` 在独立求解器上检查 `E ∧ F ∧ (bad₁ ∨ … ∨ badₙ)`。切片保留入口断言，补齐定义及相关输入事实。弱化后得到 `Unsat` 即可认证；若切片返回 `Sat` 且省略过输入事实，才需要全量确认。本批两项都是一次析取、一次原生查询，省略输入事实 0。反例析取表面有 `2n+1` 个 Rust 节点，包含左折叠起点 `false`。每个 `Var(badᵢ)` 只占一个节点，其背后还引用前缀、守卫和条件的完整定义。 [依赖闭包](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/dependencies.rs) · [原始认证记录][sd-old] · [LOAD 原始认证记录][ld-old]
2. **可达性**。`region_merge.rs:2753–2794` 中，整组正常结果先完成义务认证，离开延后查询作用域后，外层事务仍然活动。冻结 TOML 启用了 `defer_exit_check` 和 `witness_eval`，`coi_query_slicing` 取缺省值 `false`，实际走 `check_candidate_sat(info) → check_sat(info)`。设 `A` 为 Z3 中已发布断言，`B` 为臂入口假设、事务缓冲里的断言及活动守卫，则目标是 `∃输入、内存及辅助量. A ∧ B`。正常出口域已编码在适用的断言中；此次调用没有额外的 “Ok” 或某个特定段数目标。只需整个候选至少有一个正常可达状态，无需为四片各交一个模型。例如所有 `badᵢ` 均假、但正常出口守卫为假时，第一步仍可返回 `Unsat`，第二步也会返回 `Unsat` 并拒绝候选。只有 `Sat` 才放行这个开启认证的候选，未判定和错误沿原路径处理。 [候选入口](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor/region_merge.rs) · [缓冲前提](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/transaction.rs) · [认证开关](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/config/path_merge.rs) · [冻结配置][cfg]

冻结 IR 的 `files` 表将文件号 74 映射为 **`sys/vmem_utils.sail`**。SD `@49` 和 LOAD `@94` 的位置分别是第 228、173 行，两行都调用 `misaligned_order(n)`。这两个位置标识发起检查的区域入口；最后一片已抵达 SD `@298`、LOAD `@277`。旧报告将文件号 74 写成了 `sys/vmem.sail`，该文件在本 IR 中编号为 72。 [冻结 IR][ir] · [SD 调用](../../sail-riscv/model/sys/vmem_utils.sail#L228) · [LOAD 调用](../../sail-riscv/model/sys/vmem_utils.sail#L173)

## 已有优化在这次出口省了什么

| 冻结长跑 | 认证前候选定义事件（含输入事实） | 重放区域／入口事件 | 按区域事件计省去 | 切片／重放（秒） | 注册前缀总用时（秒）／追加步数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SD | 876,227 | 692,129／426 | 184,098（21.0%） | 2.70／15.45 | 9.682／186,286 |
| LOAD | 875,556 | 693,294／423 | 182,262（20.8%） | 2.67／15.60 | 9.639／186,841 |

`6926a0e0` 合入的切片从所有 `bad` 同时回溯，区域事件仍保留约 79%。这里的 2,208 万个节点是候选定义右侧 Rust 表达式树节点的**总和**，会重复计数；不能当作 Z3 本次求解的互异节点数。同版全量重放耗时没有对照。历史同节点 SD (2,4) 的 230 条义务，从基线重放 211.75 秒降到切片加按臂入口重放约 6.13 秒；这项历史收益包含重放方式变化。在这次整组出口，即使省去整个切片和重放阶段，SD 也只省 18.15 秒。 [切片历史对照](result-obligation-replay.md) · [SD 原始事件][sd-old] · [LOAD 原始事件][ld-old]

`465f3313` 包含 `132bf439` 的前缀原生合取共享。每一步沿用上一前缀的绑定，义务保存自己登记时的前缀；遇到保存点回滚、片切换或出口标记变化，按规则撤销或重扫。表中注册时间来自原始 `ls_walk_prefix.seconds` 求和，发生于出口认证**之前**。旧的同节点配对中，SD 三个译址窗注册耗时从 4.55／28.47／61.93 秒降到 0.40／0.095／0.174 秒。本批没有关闭共享的整组长跑，不能把两组数据相减来估计它给这次认证省下的秒数。 [前缀共享对照](result-prefix-share8.md) · [SD 日志][sd-log] · [LOAD 日志][ld-log]

## 认证热点按 Sail 产生站点排名

下表实测每个 `bad` 在独立 verifier 中第一次读取原生绑定的时间，再按登记该义务的文件和行号求和。它包含 `ConstBinding::ast` 的首次化简。整组的 Z3 原生查询只有一个目标，无法把该次原生求解的时间分摊到这些 Sail 行。SD／LOAD 的前五名相同，次数取本次完整义务集合。 [SD 逐条时间][sd-csv] · [LOAD 逐条时间][ld-csv]

| 排名 | 义务产生位置 | SD 次数 | SD 秒 | LOAD 次数 | LOAD 秒 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | `sys/mem.sail:184` | 957 | 377.24 | 957 | 259.94 |
| 2 | `sys/sys_control.sail:448` | 120 | 49.89 | 150 | 39.53 |
| 3 | `sys/vmem.sail:157` | 96 | 39.99 | 96 | 27.56 |
| 4 | `sys/vmem.sail:140` | 96 | 39.32 | 96 | 27.35 |
| 5 | `prelude/prelude.sail:90` | 96 | 38.72 | 96 | 25.98 |
| 全部站点 | | 2,482 | 984.14 | 2,523 | 689.07 |

## 每条义务的规模与等价关系

| 同一 `badᵢ` 的两种计数 | SD（2,482 条） | LOAD（2,523 条） |
| --- | ---: | ---: |
| 直接定义的 Rust 树，最小／中位／P90／最大 | 26／113／144／176 | 26／112／143／176 |
| 重放后、首次取值前的 Z3 DAG，最小／中位／P90／最大 | 532／128,062.5／228,520／253,608 | 532／130,379／228,421／253,545 |
| 对每个根分别去重后再求和 | 321,503,860 | 329,008,957 |
| 所有根一起去重 | 282,316 | 282,326 |
| 首次取值后为常量 `false` | 1,630 | 1,662 |
| 其余项数／其中不同的原生根 | 852／816 | 861／831 |

Rust 树把前缀当作一个符号，节点数为 `4 + |Gᵢ| + |Cᵢ|`。这里 `Cᵢ` 本身只有 3、4 或 11 个节点。原生 DAG 沿定义展开，每条单独计算该根可达的不同节点；跨根共用部分在第三行会被多次计入。SD、LOAD 的逐根总量分别为并集的 **1,139 倍、1,165 倍**。这是结构重叠量；实际加速比仍取决于化简与后续求解。逐条 CSV 保留序号、段号、Sail 位置、条件和守卫大小、DAG 大小、化简结果和首次取值纳秒。 [SD 逐条数据][sd-csv] · [LOAD 逐条数据][ld-csv] · [DAG 计数程序][reach]

两项的原始根分别有 2,482、2,523 个不同 AST。首次取值后，`false` 可从析取删去；剩余项仅靠同一 Context 内的相同 AST 可再分别合并 36、30 项。以 SD 为例，`sys/mem.sail:184` 的 957 条中 783 条化为 `false`，同一行仍留下 174 个非常量项。按站点直接合并会丢失当时的守卫和前缀。一般的蕴含消去要求在共同入口下证明 `badᵢ ⇒ badⱼ`，才能在析取中删去 `badᵢ`。本次没有对不同的非常量根另做成对蕴含查询。整组最终 `Unsat` 已说明在该入口下每个反例都不可达；要节省认证耗时，需要在认证前以更便宜的依据得到相应结论。 [SD 汇总][sd-analysis] · [LOAD 汇总][ld-analysis]

## 按产生站点与段号分布

段号写作 `n/段次`。首段公共译址只登记一次，其余首段列只计各片恢复执行后新增的义务。SD 有 1,893 条标签义务和 589 条范围义务。4/1 与 8/1 的每个站点计数相同；4/2–4/4 与 8/2–8/8 这十段也逐站点相同，表中的“各”均为**每段**的数。LOAD 为 1,959 条标签和 564 条范围，公共首段 178 条，1/1、2/1 各 23 条，2/2 有 207 条，4/1、8/1 各 21 条，后续十段各 205 条。两份 CSV 均逐段列出完整交叉表。 [SD 交叉表][sd-sites] · [LOAD 交叉表][ld-sites]

| SD 产生站点 | 义务 | 公共首段 | 1/1 | 2/1 | 2/2 | 4/1、8/1 各 | 其余十段各 | 合计 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `IR:10793` | 范围 | 0 | 3 | 5 | 5 | 0 | 0 | 13 |
| `IR:10809` | 范围 | 0 | 3 | 5 | 5 | 0 | 0 | 13 |
| `IR:10828` | 范围 | 0 | 1 | 1 | 1 | 0 | 0 | 3 |
| `IR:11028` | 范围 | 1 | 0 | 0 | 2 | 0 | 2 | 23 |
| `IR:11057` | 范围 | 1 | 0 | 0 | 2 | 0 | 2 | 23 |
| `lib/vector.sail:396` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `prelude/prelude.sail:90` | 范围 | 8 | 0 | 0 | 8 | 0 | 8 | 96 |
| `prelude/prelude.sail:93` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/mem.sail:86` | 标签 | 6 | 1 | 1 | 7 | 1 | 7 | 87 |
| `sys/mem.sail:184` | 标签 | 66 | 11 | 11 | 77 | 11 | 77 | 957 |
| `sys/mem.sail:197` | 标签 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/mem.sail:251` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/mem.sail:252` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/mem.sail:311` | 标签 | 0 | 1 | 1 | 1 | 1 | 1 | 15 |
| `sys/platform.sail:147` | 范围 | 0 | 1 | 1 | 1 | 0 | 0 | 3 |
| `sys/platform.sail:159` | 范围 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |
| `sys/platform.sail:165` | 范围 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |
| `sys/platform.sail:177` | 范围 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |
| `sys/platform.sail:183` | 范围 | 0 | 0 | 1 | 1 | 0 | 0 | 2 |
| `sys/sys_control.sail:442` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/sys_control.sail:443` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/sys_control.sail:448` | 标签 | 10 | 0 | 0 | 10 | 0 | 10 | 120 |
| `sys/sys_control.sail:449` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/vmem.sail:88` | 范围 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/vmem.sail:108` | 标签 | 5 | 0 | 0 | 5 | 0 | 5 | 60 |
| `sys/vmem.sail:140` | 范围 | 8 | 0 | 0 | 8 | 0 | 8 | 96 |
| `sys/vmem.sail:152` | 标签 | 7 | 0 | 0 | 7 | 0 | 7 | 84 |
| `sys/vmem.sail:157` | 范围 | 8 | 0 | 0 | 8 | 0 | 8 | 96 |
| `sys/vmem.sail:161` | 范围 | 3 | 0 | 0 | 3 | 0 | 3 | 36 |
| `sys/vmem.sail:260` | 标签 | 0 | 0 | 0 | 1 | 0 | 1 | 11 |
| `sys/vmem.sail:263` | 标签 | 0 | 0 | 0 | 1 | 0 | 1 | 11 |
| `sys/vmem.sail:302` | 标签 | 6 | 0 | 0 | 6 | 0 | 6 | 72 |
| `sys/vmem.sail:312` | 标签 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem.sail:356` | 标签 | 0 | 0 | 0 | 2 | 0 | 2 | 22 |
| `sys/vmem.sail:402` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem.sail:416` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem.sail:421` | 标签 | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| `sys/vmem.sail:433` | 标签 | 2 | 0 | 0 | 2 | 0 | 2 | 24 |
| `sys/vmem_pte.sail:247` | 范围 | 1 | 0 | 0 | 2 | 0 | 2 | 23 |
| `sys/vmem_tlb.sail:122` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem_tlb.sail:124` | 标签 | 0 | 0 | 0 | 1 | 0 | 1 | 11 |
| `sys/vmem_tlb.sail:144` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem_tlb.sail:145` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem_tlb.sail:160` | 范围 | 1 | 0 | 0 | 1 | 0 | 1 | 12 |
| `sys/vmem_utils.sail:126` | 标签 | 2 | 0 | 0 | 2 | 0 | 2 | 24 |
| `sys/vmem_utils.sail:127` | 标签 | 2 | 0 | 0 | 2 | 0 | 2 | 24 |
| `sys/vmem_utils.sail:243` | 标签 | 0 | 1 | 1 | 1 | 1 | 1 | 15 |
| `sys/vmem_utils.sail:264` | 标签 | 0 | 1 | 1 | 1 | 1 | 1 | 15 |
| `sys/vmem_utils.sail:265` | 标签 | 0 | 1 | 1 | 1 | 1 | 1 | 15 |
| **合计** | | **178** | **24** | **32** | **216** | **16** | **200** | **2,482** |

文件号为 `-1` 的五项保留冻结 IR 的生成位置。前三项是 `clint_dispatch`／`clint_store` 更新 `mip` 的切片，邻接的源码赋值分别为 `sys/platform.sail:130、132、147`。后两项来自生成的 `_update_PTE_Flags_A/D`，对应 `sys/vmem_pte.sail:59、58` 声明的字段，更新用途见第 245–246 行。生成位置 10793、10809、10828、11028、11057 在此次文本 IR 的物理行依次为 51833、51883、52399、54957、54998。直接带有 Sail 位置的范围义务仍单独计数。 [冻结 IR][ir] · [中断位更新](../../sail-riscv/model/sys/platform.sail#L130) · [PTE 字段更新](../../sail-riscv/model/sys/vmem_pte.sail#L245)

## 候选修法与收益估算

**认证优先尝试整批化简。** `deferred_assertions.rs:521、571–575` 只在独立 verifier 内取得此次重放的原始 `bad` 布尔绑定，按原次序组成一次原生析取，直接对共享 DAG 做一次顶层化简，再用原来的入口断言和输入事实查询。这样可以绕过 `smt.rs:3243、4214` 在逐项翻译时调用 `const_binding.rs:86` 的首次取值化简。绑定来自同一切片与同一 Context，每一项同原项等价；省略事实后的 `Sat` 仍须完整复核。按一次处理目标代替 2,482／2,523 次取值，若该部分墙钟下降 10 倍，按复测可省 **886／620 秒**。按旧长跑的非原生检查余量 592.75／603.46 秒近似，并假定原生求解时间不变，对应认证总耗时约 **601.5／483.3 秒**。这两个估算都需要看新公式给 Z3 的实际求解代价。 [绑定与化简](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/const_binding.rs) · [聚合查询](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/deferred_assertions.rs)

**另一种认证修法是在拼长前缀前先证局部矛盾。** 在 `deferred_assertions.rs:373–391` 对当前绑定下的短式 `Gᵢ ∧ ¬Cᵢ` 先做有界的结构证明；例如活动守卫已保证标签匹配、与否定后的解包要求直接矛盾时，即可证明完整 `badᵢ` 恒假。复用 `executor.rs:838–861` 的标签守卫信息；涉及符号重绑时校验绑定身份。无法证明就保留原义务，成功时仍向正常执行登记原 `Cᵢ`。SD、LOAD 在完整前缀上化为 `false` 的项分别占首次取值 **641／456 秒**，单 `mem.sail:184` 的 783 项占 **309／212 秒**。这是可针对的成本上界，单靠短式能证明其中多少条尚未测定，两种认证修法的收益有重叠。 [解包入口](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor.rs) · [逐项计时][sd-csv]

**可行性优先尝试复用一条正常退出片的完整见证。** `loop_control.rs:16、93–151、390` 现有拆片只携带具体值、守卫及选择映射。`n=1/2/4/8` 只给出循环控制量，寄存器、RAM 和辅助符号的赋值仍需另取。若某片已有真实模型，可连同输入绑定和所选出口保存；在 `region_merge.rs:2772–2786` 将其作为候选，复用 `witness_shadow.rs:574–635`，对合并后的全部 `A ∧ B` 求值。新的缩写和选择符按其定义补全，涉及 RAM 时须验证相同数组及读写关系。只接受同一模型将完整前提算为真；旧模型不合、缺解释或超出预算均回原检查。一个有效模型即可让这一步的整组原生调用从 1 次降至 0 次。若命中且核验保持秒级，旧档中约 1,718／1,834 秒的未完成窗口都有机会收回；本次 LOAD 池未命中，SD 池在候选出口的情况缺测。新增见证的命中率未经验证。先前 `result-branch6` 的修补面向访存返回后匹配 `Ok` 的分支，本处调用 `check_sat` 时没有新增的构造子目标。 [片内记录](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor/region_merge/loop_control.rs) · [见证核验](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/witness_shadow.rs) · [已有分支修补](result-result-branch6.md)

**若各片都没有现成模型，先给一个便宜的片构造证据。** 在同一出口入口先选 `n=1` 和一条真实退出守卫，对 `A ∧ B ∧ (n=1) ∧ 退出守卫` 做有预算的求解。可先代入该片的选择，化简互斥片的有条件断言，同时保留公共前提、选中片的全部约束和辅助量的定义。所得模型只作候选，仍用完整公式验真；单片 `Unsat`、`Unknown` 或核验失败均不能拒绝整组。首片只经历一次译址和一次实际访存，SD 的公共及首片义务为 178+24，提示优先试这一片；义务数不能换算成可行性耗时。以 **30 秒**为首次候选预算、**约 2 秒**为完整核验预算举例，若命中，按旧窗口估算可省约 **1,686／1,802 秒**；未命中时额外支出受该预算限制。保持原错误／停止语义，并限制重试次数。 [拆片入口](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor/region_merge/loop_control.rs) · [可行性入口](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/executor/region_merge.rs)

## 小场景对照

在基点的 B64 release property 上用长跑 recursive 配置、`-T 32`、单项外限 30 秒运行归档的 L2、H5、L15 IR。L2 认证 4 条义务，用 0.0083 秒；H5 认证 3 条，用 0.0485 秒；L15 没有非空义务查询。三项性质均返回 `ok`。为单独放大义务数，将 L2 循环体中的纯 `zsubrange_bits` 指令原位重复，校正本函数的跳转目标，保留原段数、数据与实际写入。8 份产生 32 条义务，认证 0.0131 秒；620 份产生 2,480 条，认证 1.089 秒，性质仍为 `ok`。后者 2,480 个原始根合起来只有 5,034 个不同 DAG 节点，首次读取后只有 8 个不同的根；出口的 2,480 条前提合起来只有 70 个 DAG 节点，池里第一个模型便通过完整求值（0.29 毫秒）。它复现了两次检查及大量重复义务，真实页表／PMP 和寄存器依赖的规模需要冻结用例测量。 [缩放脚本][scale] · [L2 放大日志][small-log] · [小场景证据][small]

## 取数和复核

- 旧长跑使用同一基点、本机、冻结 SD `0x0020b023`／LOAD `0x0000b103`、`-T 32` 和 7,200 秒程序预算。从各自的原始日志取最后一份 `region_deferred_query_summary`，仅计 `ctor_obligation` 和 `range_obligation`。按同一执行线程的 `ls_fragment_start`、循环头 `ls_loop` 及 `ls_walk_obligation.prior` 确定段号和序号；公共译址只计一次。核对了两份按段计时 JSON 及原始 IR 的文件表。 [原始验收](result-join-2h13.md) · [SD 按段计时](../../output/join-2h13-20261129/f41ed31b/sd-timings.json) · [LOAD 按段计时](../../output/join-2h13-20261129/f41ed31b/load-timings.json)
- 本次探针在 `.worktree/isla-exit-cert21-20261129`、分支 `perf/exit-cert21-20261129`，基点 `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03`。首次带调试信息的构建遇到磁盘配额，清理本任务构建缓存后，用 `CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_INCREMENTAL=0 cargo build --offline --locked --release --bin isarch -j 8` 完成，target 位于工作树。Rust 1.93.1、官方 Z3 5.4.0 `d6c9b4fbb`，两项均使用 join-2h13 的 IR、TOML 与运行时库。4090 的 SSH、内存及 scheduler owner 预检通过，跑 SD；LOAD 同时使用本机。本机 scheduler 首次预检遇到其他任务的待回收记录，随后自行恢复并接单。两项 `-T 32`、程序 7,200 秒、外限 7,260 秒。 [构建日志](../../.worktree/isla-exit-cert21-20261129/artifacts/build3.log) · [SD 命令和停止记录][sd-run] · [LOAD 命令和停止记录][ld-run]
- 原运行没有逐条首次读取计时。本次以相同的义务序号联结产生站点、段号、原始根和取值后的根。两次运行按站点合计完全一致。复测与原日志中间的 183／182 个周期计数也逐一对照：177／174 个完全相符，其余快照在一个登记事件以内。每个原始根的节点数由记录的 DAG 边离线计算，计数程序检查拓扑排序覆盖全部节点。原生查询另记进入 C API 的时刻、实参个数和返回时刻，逐根时间以运行所在节点的单调时钟计。共享节点、探针和构建配置会影响绝对秒数；同一栏中的阶段才来自同一次运行。 [分析脚本](../../.worktree/isla-exit-cert21-20261129/artifacts/analyze.py) · [诊断源码](../../.worktree/isla-exit-cert21-20261129/isla-lib/src/smt/exit_cert21.rs) · [包装器](../../.worktree/isla-exit-cert21-20261129/artifacts/run.py)
- 两项 scheduler 都已确认进程结束。LOAD 在原生出口调用持续 90 秒后主动收尾，包装器退出 0；SD 在认证原生调用连续 1,800 秒没有返回后停测，包装器退出 247，scheduler 记为 error。两个 isarch 子进程均在 TERM 宽限期后被包装器结束（返回 -9），SD 的远端内存记录无 OOM。SD 的四份原始探针产物从本任务的远端 attempt 取回。 [SD 调度结果][sd-job] · [LOAD 调度结果][ld-job]
- 探针、缩放夹具和运行产物只保存在私有工作树。上述修法均为供 Claude 取舍的候选，收益为条件估算。本报告是主工作区的唯一任务交付。

[sd-old]: ../../output/join-2h13-20261129/f41ed31b/sd-exit-evidence.jsonl
[ld-old]: ../../output/join-2h13-20261129/f41ed31b/load-exit-evidence.jsonl
[sd-log]: ../../output/join-2h13-20261129/f41ed31b/sd-run/candidate/raw.log
[ld-log]: ../../output/join-2h13-20261129/f41ed31b/load-run/candidate/raw.log
[cfg]: ../../output/join-2h13-20261129/f41ed31b/sd-run/scenario.toml
[ir]: ../../output/join-2h13-20261129/f41ed31b/sd-run/rv64d.ir
[small]: ../../.worktree/isla-exit-cert21-20261129/artifacts/small
[scale]: ../../.worktree/isla-exit-cert21-20261129/artifacts/small/scale.py
[small-log]: ../../.worktree/isla-exit-cert21-20261129/artifacts/small/L2x620/raw.log
[sd-analysis]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/analysis.json
[sd-sites]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/sites.csv
[sd-csv]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/obligations.csv
[sd-probe]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/probe.log
[sd-run]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd/evidence/run.json
[ld-analysis]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load/evidence/analysis.json
[ld-sites]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load/evidence/sites.csv
[ld-csv]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load/evidence/obligations.csv
[ld-probe]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load/evidence/probe.log
[ld-run]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load/evidence/run.json
[reach]: ../../.worktree/isla-exit-cert21-20261129/artifacts/reach.cc
[sd-job]: ../../.worktree/isla-exit-cert21-20261129/artifacts/sd-sched/queue-status.json
[ld-job]: ../../.worktree/isla-exit-cert21-20261129/artifacts/load-sched/queue-status.json
