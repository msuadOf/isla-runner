# LOAD 全符号长根瓶颈机理与算法优化设计（2026-11-24）

## 总结论（先结论后细节）

`LOAD` 在 64 线程下跑不进 2 小时，不是因为根间并行度不够或 SMT 求解器卡死，而是因为 `LH/LHU/LW/LWU/LD` 五条多字节加载指令各自有一个顶层合并长根 `vmem_read_addr@149` 串行耗时约 **5100 秒**（`LB/LBU` 因访存宽度恒为 1，仅用 **130–134 秒**即完成同一调用点）。在该长根内，原生 Z3 `check` 为 **0 次**，78%–84% 的 CPU 都花在 libz3 的纯 AST 操作 `Z3_simplify` 与 `Z3_substitute` 上。

结合当前源码（`isarch` 提交 `f3f3da2e`）与四组短探针实验，长根慢的根因是**三层叠加的“全量重做”与缓存自毁**：

1. **推进步间 96%–99.8% 的路径前缀重叠，但守卫切换每秒触发 ~670 次缓存清空，把增量机制打成 0% 命中**：
   - 实测相邻两次查询间，普通路径断言重叠率高达 **95.84%–99.83%**（每步新增仅 **0.17%–4.16%**），活动臂守卫重叠率 **95.86%–99.09%**。
   - 然而路径合并每进出一个子臂就调一次 `PrefixIndex::guards_changed`（110 秒内触发 **73,537 次**）。缺省配置下它把普通断言翻译缓存清零（重译 **179.4 万个**断言 AST）、轮换驱逐 **12.87 万条**纯改写缓存；**即便打开现有的 `incremental_choice_dag = true`**，`clear_guard_caches` 依然无条件清空 `ProjectionCache.anchors` 与 `ProjectionCache.simplified`，导致长根末段占 CPU **83.45%** 的头号热点 `PathConditions::excludes_branch_candidate` 在实测中**增量后缀命中率为 0%（0 / 1,958；开 `incremental_choice_dag` 后仍为 0 / 971）**，**89.8%** 的调用都在对已检查过的 `(anchor, value)` 从第 0 条断言重新全量代入和化简。
2. **单次 AST 调用内部 86%–95% 的子图早已规范化或与锚点无关，却每次走 Z3 C API 从叶子全图重扫**：
   - `Z3_simplify` 每次输入平均 **4,002 个** DAG 节点（110 秒内峰值 **11,586**，长根后段随三级页表 `pte1 → pte2 → pte3` 汇合链继续膨胀），其中 **87.52%** 的节点与同 Context 上一次调用完全相同，**86.04%–94.73%** 的子节点本身就是此前 `Z3_simplify` 产出的规范化结果，真正新拼上去的外层节点仅占 **5%–14%**；但 Z3 的 `th_rewriter` 每次 C API 调用都会新建局部哈希表，从底向上重扫整张万节点 DAG。
   - `Z3_substitute` 每次遍历平均 **5,562 个**节点，其中 **94.29%** 的节点根本不含被代入锚点（50–110 秒深水区甚至 **99.986%** 无关！），**99.63%** 的节点此前已在同一 Context 遍历过。尤其在 `combined_values` 中，`assertion_inputs` 已经算出了每个子节点的精确锚点依赖位掩码 `HashMap<Z3_ast, u128>`，却在函数返回时直接丢弃，转头让 `Rewrites::narrow` 调原生 `Z3_substitute` 全图重扫。
   - 此外还存在三处纯属白白浪费的重复调用：`Rewrites::simplified(after_narrow)` **100.00%（6,939 / 6,939）无操作**（占 2300–3300 秒采样总 CPU 的 **5.20%**）；`Solver::finite_domain_bool` 对分支谓词的 `substitute` **99.995% 耗时（5,214.8 / 5,215.0 ms）无操作**；`ConstBinding::ast` / `structural_bool` / `check_sat_with_for_branch` 中 **21.8%–66.4%** 是完全相同 `Z3_ast` 指针的重复化简。
3. **长根循环跨轮丢失已证标量域，导致 `vmem_read_addr` 第 2 轮耗时暴涨 13.6 倍（350s → ~4750s）**：
   - `split_misaligned`（`sail-riscv/model/sys/vmem_utils.sail:82-92`）在允许非对齐访存时，把 `bytes = 2 ^ ctz(vaddr)` 汇合成含 **65 个语法候选（36 个越界）** 的 96 层 `ITE` 符号（如 `Sym(661)`），驱动 `vmem_read_addr` 的 `repeat` 循环最多跑 **8 轮**。
   - 第 1 轮 RAM 分支在 `defer_scalar_range` 中已将 `Sym(661)` 收窄为 `{1, 2, 4, 8}`，但内层分支合并提交时 `guard_transaction_events` 把该断言包成了析取式 `¬g_ram1 ∨ (Sym(661) ∈ {1,2,4,8})`，同时局部保存点弹栈丢弃了 `OperandBound`。第 2 轮进入 `sail_mem_read@78` 时，`PathConditions::bounds` 对析取式返回 `None`，迫使同一个 `Sym(661)` 在翻倍的路径前缀与两轮 TLB/PTW 汇合表达式上**重跑 100 组合的 `combined_values` 达 ~2800 秒**，直接撞上超时。

**推荐按“预期收益/工程代价”从高到低落地 4 项核心优化（第 5 项按需演进）**：
1. **优化 1（极低代价，立竿见影）**：将普通前缀纯 AST 缓存与活动守卫生命周期彻底解耦（常开无悬崖驱逐的 `base_rewrites`、`AnchorFacts` 拆分为单调前缀与活动守卫两段、补齐 `excludes_branch_candidate` 的 `Rewrites::single` 复用、短路 `finite_domain_bool` 无关谓词代入、删掉 `narrow` 后 100% 冗余的二次 `simplified`）。
2. **优化 2（中低代价，砍掉 `narrow` 与 `excludes_branch` 60%+ 主体耗时）**：复用 `assertion_inputs` 已算出的节点级位掩码 `HashMap<Z3_ast, u128>`，用跨断言共享的**受影响锥稀疏重建器（Sparse Cone Rebuilder）**替代全图 `Z3_substitute`，仅遍历 5.7% 的受影响节点并在重建时顺带做布尔与 `B129` 位向量常量折叠。
3. **优化 3（低代价，消除 `DefineConst` 链二次方重扫与重复化简）**：在 `Context` 层维护带引用保活的**幂等规范 AST 集合与化简映射**（命中已规范 `Z3_ast` 直接 $O(1)$ 返回），并对 `DefineConst` 新拼的浅层算子先做局部代数折叠，避免每次首次读绑定都重扫万节点历史 `ITE`。
4. **优化 4（中低代价，直接砍掉 `vmem_read_addr@149` 第 2..8 轮 ~2800 秒/轮的重复标量枚举）**：把已登记范围义务或已完成枚举的符号标量候选域按**定义点/义务所属外层保存点**持久化到 `ArmFacts`（不被内层合并的 `¬g_arm ∨ ...` 包装冲掉），并在选择图中关联单比特提取与位掩码约束，从源头剪掉 `2 ^ ctz(vaddr)` 的越界幂次。

上述四项全部落在 `isla/isla-lib/src/smt/` 内部，不改 Sail 模型、不改 Jib IR 与 `Val` 表示（与正在独立推进的 `SymBits` 定长容量路线完全正交且互补），组合后预计可将单个 `vmem_read_addr@149` 长根从 ~5100 秒压入 **300–600 秒量级**，使全符号 `LOAD` 在 2 小时预算内稳妥跑完。

---

## 1. 瓶颈机理与重叠度定量回答

本节将历史 2 小时运行日志（[result-vmem-read-roots-analysis.md](../iter/result-vmem-read-roots-analysis.md)）、2300–3300 秒四窗离线栈展开（[result-z3-simplify-callers.md](../iter/result-z3-simplify-callers.md)）与本次在 `.worktree/isla-carbon-bottleneck-20261124` 上实测的四组 `CARBON_PROBE` 短探针对齐，逐条区分 **`[实测证据]`** 与 **`[源码推演/外推]`**。

### 1.1 为什么只有 5 个 `vmem_read_addr@149` 根卡在 ~5100 秒？

- **`[实测证据]` 指令级分化**：`LOAD` 共 7 个指令任务（对应 `LB, LH, LW, LD, LBU, LHU, LWU`）。在 2 小时日志中，任务 276、279（单字节 `LB`/`LBU`）的 `vmem_read_addr@149` 分别在 **129.7 秒**和 **134.3 秒**成功合并返回；其余 5 个任务（274、275、277、278、280，对应 `LH/LHU/LW/LWU/LD`）在 ~1167–1333 秒进入 `vmem_read_addr@149`，各自运行 **5089–5188 秒**后因内部路径触及 3600 秒上限而中止。在本次 `exp3-load-vmem-read-90s` 短探针中同样直接观测到：任务 276、279 完全不触发 `split_misaligned@11` 合并根，而其余 5 个任务全部触发 `split_misaligned@11`（耗时 2.18–9.79 秒）。
- **`[源码证据]` 非对齐拆分引入符号轮数与 65 候选读长**：`sail-riscv/model/sys/vmem_utils.sail:82-92` 中，`split_misaligned(vaddr, width)` 在 `width == 1` 时直接返回常量 `(n = 1, bytes = 1)`；而在 `width ∈ {2, 4, 8}` 且 `plat_enable_misaligned_access = true` 时，将对齐分支 `(1, width)` 与非对齐分支 `(width / bytes_per_access, bytes_per_access)`（其中 `bytes_per_access = 2 ^ count_trailing_zeros(vaddr_bits)`）合并。由于 `count_trailing_zeros(64位)` 语法取值 `0..64`，合并后的 `bytes` 符号（2 小时日志中的 `Sym(661/669/672)`）是一棵 96 个 `ITE` 节点的表达式，语法上含 **65 个 2 的幂候选（其中 `2^4..2^64` 共 36+ 个超出合法字节数，靠前置掩码断言排除）**，且循环总轮数 `n` 取值 `{1, 2, 4, 8}`。
- **`[实测证据 + 源码证据]` 单轮到多轮的 13.6 倍非线性爆炸**：`vmem_read_addr`（`sail-riscv/model/sys/vmem_utils.sail:178-203`）对 `i = 0 .. n-1` 执行 `repeat` 循环，每轮依次调用 `translateAddr`（含 Sv39/Sv48/Sv57 三级 `pt_walk` 与 `add_to_TLB`）和 `mem_read`（含 PMP 检查与 `checked_mem_read`）：
  - **第 1 轮（`@149` 首次迭代）`[实测证据]`**：耗时 **349.5 秒**（`Z3_simplify` 63,240 次共 203.0 秒，原生 Z3 `check` **0 次**，累积 6,756 个 `DefineConst` 与约 950 条断言），在 `sail_mem_read@78` 首次对 `Sym(661)` 做标量范围检查（65 候选、36 越界），登记范围义务后收窄到 `{1, 2, 4, 8}` 完成本轮合并。
  - **第 2 轮（`@149` 第二次迭代）`[实测证据 + 源码验证]`**：进入第 2 轮时，第 1 轮写回的 TLB、异常状态及拼接数据全部已汇合为深层 `ITE` 符号，第 2 轮页表遍历与 TLB 更新本身就耗时 **1,968 秒**（正是 2300–3238 秒四窗 perf 采到的区间）；随后在第 2 轮 `checked_mem_read@13 → sail_mem_read@78` 处，面对**完全同一个 `Sym(661)`**，因第 1 轮内层 RAM 臂合并提交时 `guard_transaction_events`（`isla/isla-lib/src/smt/transaction.rs:469,846`）将范围断言改写成了析取式 `¬g_ram1 ∨ (Sym(661) ∈ {1,2,4,8})` 且局部 `OperandBound`（`isla/isla-lib/src/smt/finite_domain.rs:464-485`）随内层保存点销毁，`PathConditions::bounds`（`isla/isla-lib/src/smt/finite_domain.rs:208`）对析取式求并集得到 `None`，导致 `compute_finite_domain`（`isla/isla-lib/src/smt/finite_domain.rs:555-565`）被迫在翻倍的前缀断言上对同一个 `Sym(661)` **从头重跑 100 组合的 `combined_values`，单点卡死约 2,800 秒**，连第 3..8 轮都未能进入。

---

### 1.2 专项定量回答：每次调用与上一步重叠多少？是“全部重做”还是“只处理差量”？

我们在 `.worktree/isla-carbon-bottleneck-20261124` 中对 Z3 调用层、路径前缀层、缓存失效层和表达式 DAG 子图做了精确插桩（默认对照 `exp2-load-120s` 取 `t = 110s` 快照；开启 `incremental_choice_dag = true` 的对照 `exp4-load-incdag-60s` 取 `t = 50s` 与 `exp2` 同刻对比）。结果如下：

#### （1）路径前缀层：相邻推进步的断言重叠率高达 95.8%–99.8%，新增部分仅占 0.17%–4.16%

`[实测证据]` 对比同一求解器 `Context` 相邻两次进入有限域查询时的普通断言序列（`assertions`）与活动臂守卫序列（`guards`）的最长公共前缀：

| 查询入口 | 110s 查询次数 | 累计普通断言数 | 与上一步完全相同的普通断言 | 每步新增普通断言占比 | 累计活动守卫数 | 与上一步相同的守卫占比 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 分支死活判定（`finite_domain_bool`） | 37,778 | 8,913,433 | 8,650,700（**97.05%**） | **2.95%**（262,733） | 269,025 | **95.86%**（257,881） |
| 单锚点投影（`project_finite_values`） | 5,689 | 1,034,265 | 1,032,502（**99.83%**） | **0.17%**（1,763） | 37,291 | **99.09%**（36,951） |
| 联合候选枚举（`combined_values`） | 164 | 18,904 | 18,118（**95.84%**） | **4.16%**（786） | 859 | **77.42%**（665） |

结论非常明确：**从语义输入看，每推进一步有 96%–99.8% 的普通路径断言原封未动**。但现行代码并没有真正复用到这部分公共前缀，原因就在下一张表。

#### （2）缓存失效层：高频 `guards_changed` 导致现有增量设计形同虚设，`excludes_branch_candidate` 增量命中率为 0%

`[实测证据]` 对照 `exp2`（默认配置，取 `t = 50s` 与 `t = 110s`）和 `exp4`（开启 `incremental_choice_dag = true`，取 `t = 50s`）：

| 失效与重做指标 | 默认配置 `t = 50s` | 开 `incremental_choice_dag` `t = 50s` | 默认配置 `t = 110s` | 源码根因定位 |
| --- | ---: | ---: | ---: | --- |
| `guards_changed` 触发次数 | 45,566 | 53,278 | **73,537** | 每次进出合并子臂/回退保存点均调用（`prefix_index.rs:346`） |
| 普通断言翻译被全清次数（`preserve = 0`） | 44,629 | **0** | **72,039** | `rewind`/`guarded_suffix` 在开关关闭时传 `preserve = 0`（`prefix_index.rs:286,314`） |
| 被连坐清掉重译的普通断言 AST 数 | 860,284 | **209** | **1,793,926** | 同上，未触碰的普通前缀也被反复重译 |
| 被清空的锚点依赖表（`cache.anchors`） | 2,115 | **2,378（未修！）** | **3,655** | `clear_guard_caches` 无条件重建 `ProjectionCache::default()`（`prefix_index.rs:359`） |
| 被清空的无关断言化简表（`cache.simplified`） | 20,547 | **22,443（未修！）** | **37,500** | 同上，普通断言与守卫混存在同一张表被一并清掉 |
| `Rewrites` 换代驱逐的纯改写条目数 | 65,855 | 8,951 | **128,722** | 缺省 `base_rewrites = None`，且开启后超 32,768 整表清空（`rewrites.rs:63,80`） |
| `excludes_branch_candidate` 总调用数 | 750 | 971 | **1,958** | 分支有限域候选排除（3238s 窗占 **83.45%** CPU） |
| └─ 其中**增量后缀命中**（`checked > 0`） | **0（0.00%）** | **0（0.00%！）** | **0（0.00%）** | `facts.candidates` 随 `cache.anchors` 在每次守卫变化时清零 |
| └─ 其中**缓存被清后全量重做旧候选** | 626（**83.5%**） | 842（**86.7%！**） | **1,758（89.8%）** | 占相关断言重算量的 **95.53%**（2,182 / 2,284） |

这组对照数据同时解开了两个核心谜团：
1. **为什么 `excludes_branch_candidate` 在长根末段占到 83.45% CPU？** 代码表面上写了 `BranchCheck::Checked(count)` 水位（`isla/isla-lib/src/smt/finite_domain/prefix_index.rs:54-57,577-605`）想做“只查新增后缀”，但 `AnchorFacts` 把普通断言和活动守卫混在同一个 `related: Vec<Z3_ast>` 里，导致 `clear_guard_caches` 不得不在每次守卫变动时清空整张 `anchors` 表。结果**增量分支一次都没走过（0.00%），近 90% 的调用都在从第 0 条普通断言重头做整树 `Z3_substitute` + `Z3_simplify`**！
2. **为什么此前阶段 3 打开 `incremental_choice_dag = true` 在 LOAD 上几乎没加速（[result-stage3-choicedag-coi.md](../iter/result-stage3-choicedag-coi.md)）？** `exp4` 直接证明：该开关只保住了 `cache.assertions` 翻译数组和 `base_rewrites`，**完全没保住 `cache.anchors` 和 `cache.simplified`**，`excludes_branch_candidate` 的增量命中率依然是 **0%**；并且 `base_rewrites` 在保留 AST 数超过 `32,768` 时会触发悬崖式整表重置（`isla/isla-lib/src/smt/finite_domain/rewrites.rs:80-82`），长根一进深水区就周期性失忆。

#### （3）表达式 DAG 子图层：单次 `Z3_simplify` 86%–95% 的节点已是规范态，单次 `Z3_substitute` 94.3% 的节点与锚点无关

`[实测证据]` 按 1/32 均匀抽样遍历 `Z3_simplify`（38,056 次抽样，累计 **1.523 亿**个节点）与 `Z3_substitute`（3,813 次抽样，累计 **2,120.8 万**个节点）的输入 AST 子图：

| 指标 | `t = 10s` | `t = 20s` | `t = 50s` | `t = 110s`（累计） | `50s → 110s` 深水区增量 | 物理含义 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `Z3_simplify` 平均输入节点数（峰值） | 1,635（6,187） | 2,186（8,757） | 2,886（8,848） | **4,002（11,586）** | **5,342**（峰值 11,586） | 随合并推进单调变大 |
| `Z3_simplify` 与上一次调用共享节点占比 | 80.03% | 82.43% | 84.67% | **87.52%** | **89.37%** | 相邻调用几乎在扫同一张子图 |
| `Z3_simplify` **已是历史化简输出的规范子节点占比** | 89.94% | **94.36%** | 92.01% | **86.04%** | 82.16% | **每次真正未化简的新增壳层仅 6%–18%** |
| `Z3_substitute` 平均输入节点数（峰值） | 3,552（4,922） | 3,882（6,735） | 4,285（7,219） | **5,562（9,300）** | **7,197**（峰值 9,300） | 大断言与大谓词为主 |
| `Z3_substitute` 与同 Context 历史已扫节点重叠率 | 98.98% | 99.09% | 99.41% | **99.63%** | **99.89%** | 几乎 100% 在重复遍历旧子图 |
| `Z3_substitute` **真正依赖被代入锚点的节点占比** | 20.98% | 14.47% | 13.19% | **5.71%** | **0.014%（1,637 / 1,204万）** | **94.29%（深水区 >99.9%）的节点遍历完全白做！** |

#### （4）按调用点逐一定量：重复率、无操作率与“能否增量化”判定表

`[实测证据]` 汇总 `exp2-load-120s`（`t = 110s`）各调用点的精确计数与耗时，并结合 2300–3300 秒四窗栈占比（[result-z3-simplify-callers.md](../iter/result-z3-simplify-callers.md)）给出增量化结论：

| 调用点（`isla/isla-lib/src/` 干净行号） | 2300–3300s 四窗 CPU 占比 | 110s 内调用次数（化简 / 代入） | 完全相同输入重复率（占调用数 / 占耗时） | 无操作率 `out == in`（占耗时） | 现行做法是重做还是差量？能否改为增量更新？ |
| --- | ---: | ---: | ---: | ---: | --- |
| `Rewrites::narrow`<br>`smt/finite_domain/rewrites.rs:171,174` | **34.10%**<br>（代入 19.98% + 化简 14.12%） | 3,026 / 3,026<br>（1,237ms / 1,233ms） | 同根换候选占代入耗时的 **77.0%**（949.8ms） | 0% | **全图重做**。虽按 `(replacements, ast)` 缓存，但换一组候选就调原生 `substitute_many` 重扫整棵 5000+ 节点断言（94.3% 节点无关）。**可增量化**：复用 `assertion_inputs` 的节点依赖掩码做**受影响锥稀疏重建 + 跨断言子图共享**。 |
| `PathConditions::excludes_branch_candidate`<br>`smt/finite_domain/prefix_index.rs:597-598` | **26.42%**<br>（代入 14.91% + 化简 11.51%，末窗 **83.45%**） | 634 / 635<br>（1,093ms / 1,306ms） | 化简 **29.0%** 耗时重复；代入 **22.1%** 耗时完全重复 | 0% | **缓存被清导致全量重做**（实测增量率 **0.00%**）。**可完全增量化**：拆分普通前缀与活动守卫水位 + 接入 `AnchorProjection::rebuild` 与 `Rewrites::single`。 |
| `Rewrites::simplified`（两处来源）<br>`smt/finite_domain/rewrites.rs:205` | **16.16%**<br>（无关断言 ~10.96% + `after_narrow` **5.20%**） | ① `project_indep`: 2,633（1,677ms）<br>② `after_narrow`: 6,939（994ms） | ① 重复率 18.5%<br>② **100.0%** 已是规范输出（56.5% 同指针重复） | ① 4.2%<br>② **100.00%（993.6 / 993.6ms）** | ① 无关断言因 `clear_guard_caches` 清掉 `cache.simplified` 被迫重查；**可增量化**。<br>② `arithmetic.rs:811,865` 对 `narrow` 刚化简完的残余再调一次 `simplified`，**100% 纯冗余，直接删除即可**（省掉四窗 5.20% 总 CPU！）。 |
| `AnchorProjection::project_assertion`<br>`smt/finite_domain/projection.rs:91` | **11.07%** | 7,113 / 0<br>（8,857ms / 0ms） | 0.08% | 0.001% | 代入已是稀疏锥重建（`rebuild`），但 `fold_bool` 只折顶层布尔算子，**不懂位向量算术折叠**（如 `Extract`/`ZeroExtend`/`Bvadd`/`Bult`），一旦布尔未决就把数千节点的混合残余整棵扔给 `Z3_simplify`。**可局部增量化**：在重建锥内补 `B129` 位向量常量折叠 + 残余规范缓存。 |
| `ConstBinding::ast`<br>`smt/const_binding.rs:39` | 前段 **#1**（110s 占 54% 化简时间），末窗 **4.16%** | 145,796 / 0<br>（31,135ms / 0ms） | **21.8%**（31,833 次，2,428ms）完全同指针重复 | **44.7% 耗时**<br>（60,398 次，13,907ms） | **按绑定首次读取全图重扫**。每次 `DefineConst` 在已规范的旧绑定外包一层算子（甚至 `Exp::Var` 别名），首次读就重扫整棵万节点历史 DAG。**可半增量化**：Context 级规范位 $O(1)$ 短路 + 浅层代数折叠；但跨深层算术重结合（如 `bv_sort_ac`）的首次化简**不能**仅靠浅层规则完全替代 Z3（见下方边界说明）。 |
| `Solver::finite_domain_bool`（谓词）<br>`smt/finite_domain.rs:426` | 0.73%（前段 110s 达 **9,330ms**，排名第 2） | 2,713 / 2,714<br>（4,115ms / 5,215ms） | 化简 **57.6%** 耗时重复；代入 **24.0%** 完全重复 | 代入 **99.995% 耗时无操作！**<br>（2,609 / 2,714 次，5,214.8ms） | **盲目全图重做**。`translate_exp` 早已通过绑定消掉了表面符号，谓词 AST 里根本不含 `anchor`，却对每个候选调一次全图 `substitute` 再调 `structural_bool`（而外层 `no_smt.rs:70` 刚化简过同一谓词！）。**可 $O(1)$ 短路并缓存**。 |
| `Solver::check_sat_with_for_branch` & `Solver::structural_bool`<br>`smt/dedup.rs:49`, `smt/no_smt.rs:70` | 0.78%（前段 110s 合占 **7,205ms**） | 105,797 / 0<br>（7,205ms / 0ms） | **57.0%–66.4%** 调用完全同指针重复 | **44.0%–85.0% 耗时无操作** | 分支两侧对 `exp` 与 `Not(exp)` 反复翻译化简，无 Context 级规范缓存。**可 $O(1)$ 查表消除重复**。 |

> **哪些地方不能做成增量更新，原因是什么？**
> 1. **真正包含自由符号与新增约束算子的首次理论重写（如 `bv_sort_ac`、`push_ite_bv`、`bv_le_extra`）不能靠纯局部增量替代 Z3**：当新构造的表达式与内层符号子式发生跨层代数抵消（例如 `(x + c1) + c2`、跨 `ITE` 的位段提取推入 `Extract(hi, lo, Ite(c, a, b))`、无符号上下界不等式收紧）且此前从未化简过该组合 AST 时，Z3 `th_rewriter` 的全局重写规则不可省略。优化的目标不是重写一个山寨 Z3，而是**保证每个语义子式在单个 `Context` 生命周期内最多被 Z3 化简一次，且与被代入锚点无关的 94.3% 子树绝不进入代入与重化简**。
> 2. **全具体直接求值（`AstEvaluator`，`smt/finite_domain/ground.rs`）与三值 Kleene 求值不能替代稀疏 DAG 重建**：`[实测证据]` 110 秒内 `AstEvaluator` 共调用 23,613 次，仅命中 **2,202 次（9.33%）**，其余 **21,264 次（90.05%）** 全部撞上路径断言中的真实自由符号（`vaddr`、`satp`、`mstatus`、`pmpaddr` 等）立即退出；探针同时实测了完整的**惰性三值 Kleene 短路求值**，在 1,341 次抽样未命中里仅多解开 **55 次（4.10%）**（其中能判假剪枝的仅 3 次）。原因是未决分支的残余子式确实含有自由位向量比较，必须在保留原自由子式指针的前提下做**稀疏受影响锥更新**。

---

## 2. 候选优化清单（按“预期收益 / 工程代价”从高到低排序）

以下源码行号全部对齐干净的 `isla`（`f3f3da2e`）代码树，路径以仓库根目录起算。

---

### 优化 1：解耦普通前缀纯缓存与活动守卫生命周期 + 消除三处无操作重算（最高性价比，第一优先级）

- **核心想法**：
  普通路径断言一旦进入前缀（除非 `rewind` 回退到其位置之前），其翻译后的 `Z3_ast`、单锚点依赖关系 `(anchor, root) -> bool`、受影响节点集合 `affected`、纯改写结果 `(anchor, value, root) -> ProjectedFact` 以及布尔化简结果 `root -> (Option<bool>, Z3_ast)` **全部只取决于 Z3 AST 自身，与当前处在哪个合并子臂（`guards`）毫无关系**。现行代码把它们和活动守卫混装，导致每秒 ~670 次 `guards_changed` 把它们反复清零。将“普通前缀层”与“活动守卫层”彻底拆开，并顺手切掉实测 99.995%–100% 无操作的冗余调用。
- **对应源码位置与具体改法**：
  1. **删除 `narrow` 后 100% 无操作的二次化简**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/arithmetic.rs:810-812` 与 `841-866`。
     - 改法：`rewrites.narrow(&free_replacements, binding)`（`isla/isla-lib/src/smt/finite_domain/rewrites.rs:151-192`）返回元组第 2 项已经是 `fact.truth`（由第 174 行 `residual.structural_bool()` 化简得出），第 3 项 `fact` 已是化简后的残余 AST。第 811 行直接用 `let (_, truth, _) = rewrites.narrow(...); truth == Some(false)`；第 841–865 行仅在 `changed` 分支赋了新 `other` 时使用 `other` 的 `truth`（第 858 行 `other.structural_bool()` 同样已算好），**彻底删掉第 811 行与第 865 行的 `rewrites.simplified(fact)`**。
  2. **短路 `Solver::finite_domain_bool` 中 99.995% 无操作的谓词代入与重化简**：
     - 位置：`isla/isla-lib/src/smt/finite_domain.rs:418-433`、`isla/isla-lib/src/smt/no_smt.rs:69-71`、`isla/isla-lib/src/smt/dedup.rs:49-55`。
     - 改法：
       - `Solver::structural_bool`（`no_smt.rs:70`）和 `check_sat_with_for_branch`（`dedup.rs:49-52`）先翻译并化简得到已规范化的 `predicate: Ast`，直接将该 `&Ast` 传入 `finite_domain_bool_with_ast(exp, &predicate)`，不在 `finite_domain_bool` 入口（原 387 行）二次 `translate_exp(exp)`。
       - 在 `finite_domain.rs:418` 拿到 `anchor` 后，进入 `for candidate in candidates` 循环**之前**，先用 `AnchorProjection::contains_anchor(predicate.z3_ast, &anchor, &probe, &mut independent)` 检查 `predicate.z3_ast` 是否真的含有 `anchor.z3_ast`：
         - **若不含 `anchor`（实测占 96.1% 调用、99.995% 代入耗时！）**：代入对 `predicate` 恒无影响。由于外层 `predicate.structural_bool()` 已知为 `None`，唯一能判定分支的情况是“所有候选都被路径前缀排除”（此时 `result` 保持 `None`，最终走 `result.or(Some(false))` 判死分支）；而**只要找到第一个未被 `excludes_branch_candidate` 排除的可行候选**，即可立即判定 `undecided = true; break`（无需对任何候选做 `predicate.substitute` 与 `structural_bool`）！
         - **若确实含 `anchor`**：复用 `Rewrites::single` + `AnchorProjection::project_assertion` 稀疏重建并缓存 `(anchor, value, predicate.z3_ast)`，正反分支或重复查询直接 $O(1)$ 命中。
  3. **`AnchorFacts` 与 `ProjectionCache` 拆分为单调普通前缀层与活动守卫层**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/prefix_index.rs:36-58, 286-288, 306-364, 568-606` 及 `isla/isla-lib/src/smt/finite_domain.rs:730-768`。
     - 改法：
       - 无条件启用 `cache.assertions` 与 `cache.guards` 的稳定保留（不再受 `incremental_choice_dag` 门控）：`rewind`（第 286 行）和 `guarded_suffix`（第 314 行）始终传 `preserve = retained / self.assertions.len()`。
       - `ProjectionCache.simplified` 拆成 `ordinary_simplified`（仅在 `rewind`/`guarded_suffix` 截断断言或 `invalidate_candidates` 改绑时按被删断言清理，**`guards_changed` 绝不清**）和 `guard_simplified`（随 `guards_changed` 清）。
       - `AnchorFacts` 中纯语法的 `projection: AnchorProjection`（`dependencies` 与 `affected` 只依赖 `Z3_ast` 结构，由 `stable` 断言引用或 `Rewrites` 保活）以及普通前缀部分的 `indexed_assertions`、`ordinary_related: Vec<Z3_ast>`、`ordinary_candidates: HashMap<Z3_ast, BranchCheck>` **在 `guards_changed` 时全部保留**！只将跟活动守卫相关的 `guard_related` / `guard_candidates` 随 `truncate_guards(depth)` 截断。仅当 `rewind` / `guarded_suffix` 缩短了普通断言前缀（`new_len < indexed_assertions`）时，才回退超过水位的普通断言条目。
       - 同时将 `excludes_branch_candidate` 第 597–598 行的裸 `asts.get(key).substitute(anchor, value)` + `residual.structural_bool()` 改为走 `rewrites.for_assertion(is_guard).single(anchor.z3_ast, value.z3_ast, key, || facts.projection.project_assertion(...))`，与 `project_finite_values` 共享同一套稀疏投影与单锚点缓存！
  4. **常开 `base_rewrites` 并把“超 32,768 全表清空”改为两代平滑轮换**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/rewrites.rs:61-84`。
     - 改法：`ScopedRewriteCache::new` 始终初始化 `base_rewrites: Some(Rewrites::new(ctx))`（不挂钩 `incremental_choice_dag`）。当 `base.retained_ast_count() > 65_536` 时，调用 `base.advance()`（利用已有的 `current -> previous` 两代结构平滑淘汰冷代，保留热代），而不是 `*base = Rewrites::new(...)` 瞬间清空整张表。
- **预计收益（基于实测数据核算）**：
  - 直接砍掉 `Rewrites::simplified(after_narrow)` **100% 耗时**（占 2300–3300s 四窗总 CPU 的 **5.20%**）；
  - 直接砍掉 `Solver::finite_domain_bool` 谓词代入与化简 **>95% 耗时**（110s 内省去 ~8.9 秒纯无操作开销）；
  - 将 `excludes_branch_candidate`（四窗总计 **26.42%**、3238s 末窗 **83.45%** CPU）中 **89.8%** 的被清重做变为 $O(1)$ 水位跳过，且剩余 10.2% 首次检查走稀疏 `project_assertion` + `Rewrites::single`；加上 `Rewrites::simplified(project_indep)`（四窗 **10.96%**）免于被 `guards_changed` 清空，**仅优化 1 一项即可削减长根后段约 35%–45% 的总 CPU 时间**。
- **风险与正确性不变量**：
  1. **引用计数保活不变量**：`AnchorProjection` 的 `dependencies` 和 `affected` 中存放的 `Z3_ast` 节点必须只来自仍被 `ProjectionAsts::stable`（在役普通断言/守卫）保活的 AST 子图；当 `rewind`、`guarded_suffix` 或 `invalidate_candidates` 释放某条普通断言的 `stable` 引用时，同步清理（或在引用归零批次懒重建）`AnchorProjection` 的节点集合，绝不让已 `Z3_dec_ref` 释放的 `Z3_ast` 残留在哈希表键中（本次探针未加 `inc_ref` 的纯旁路观察表在 43.2 万次调用中观测到 716 次槽位复用，印证了保活是硬性前提）。
  2. **改绑安全不变量**：`rebindings != 0` 时 `PathConditions::new`（`prefix_index.rs:455`）仍返回 `None` 且 `invalidate_candidates` 全量清空，已发布断言不会用改绑后的符号表解释。
  3. **回退单调性不变量**：`ordinary_candidates` 记录的 `BranchCheck::Checked(k)` 仅代表前 `k` 条普通相关断言未排除该候选；若 `rewind` 或 `guarded_suffix` 使 `ordinary_related` 缩短到 `< k`，被截断的断言原先如果把某候选标为了 `BranchCheck::Excluded`，回退后该断言已失效，因此 **`ordinary_assertions` 缩短时必须将依赖被删后缀的 `Excluded` 重置（或将 `Checked(k)` 截断到新长度并清掉后缀产生的 `Excluded`）**，保证绝不误杀回退后恢复可行的分支！实现上只需存 `ExcludedAt(ordinary_assertion_idx)`：当 `ordinary_assertions.len() <= idx` 时自动失效，既精确又 $O(1)$！
- **实现范围**：仅改 4 个文件（`prefix_index.rs`、`rewrites.rs`、`finite_domain.rs`、`arithmetic.rs`，外加 `no_smt.rs`/`dedup.rs` 传参，约 160–220 行）。
- **验证方法**：
  - 单测：新增“反复进出 `guard` 子臂不触发普通断言重译与 `excludes_branch_candidate` 重扫”断言计数单测，以及“内层子臂 `ExcludedAt(idx)` 在 `rewind` 回退后恢复可行、不误判 `Unsat`”的回归单测；跑通 `cargo test -p isla-lib finite_domain`。
  - 短探针复测：同命令 `-T 32` 跑 60s/120s LOAD，核验 `excludes_branch` 被清重做率降至 `< 2%`、`after_narrow` 化简次数降为 `0`、`finite_domain_bool` 无操作代入降为 `0`。

---

### 优化 2：跨断言共享的受影响锥稀疏重建器（Sparse Cone Rebuilder）替代全图 `Z3_substitute`（攻克 `narrow` 34% 核心耗时）

- **核心想法**：
  在 2300–2940 秒页表遍历与切片检查窗口中，`Rewrites::narrow` 单点占了 **25.6%–66.2% 的总 CPU**（四窗合计 **34.10%**）。实测证明每次 `Z3_substitute` 遍历的 5,562–9,300 个节点里，**94.29%（深水区 >99.9%）的节点根本不含被代入锚点**，而且同一候选组合下的多条断言共享 **97.5%–99.6%** 的子图节点。更关键的是，`isla/isla-lib/src/smt/finite_domain/arithmetic.rs:480-520` 的 `assertion_inputs` **已经在遍历前算出了每个子节点的精确输入依赖位掩码 `dependencies: HashMap<Z3_ast, u128>`，却在算完根节点掩码后直接丢弃了这张表**！保留这张表，把单锚点的 `AnchorProjection::rebuild` 推广为**多锚点受影响锥稀疏重建 + 局部 `B129` 位向量与布尔常量折叠**，就能彻底绕开全图 `Z3_substitute` 并在绝大多数情况下连 `Z3_simplify` 一并省掉。
- **对应源码位置与具体改法**：
  1. **保留 `assertion_inputs` 的节点级依赖掩码**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/arithmetic.rs:480-520, 715-749, 821-866`。
     - 改法：让 `assertion_inputs` 返回 `(Vec<u128>, ConeIndex)`，其中 `ConeIndex` 持有 `node_masks: ahash::AHashMap<Z3_ast, u128>`（记录 `relevant_facts` 所有子节点的输入位掩码；输入数 `> 128` 碰撞或遇到量词绑定器时回退标记保守位，不影响正确性）。
  2. **实现多锚点跨断言共享稀疏重建器 `ConeIndex::rebuild_many`**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/projection.rs:99-200`（提取通用模块供单锚点 `project_assertion` 与多锚点 `narrow` 共用）及 `isla/isla-lib/src/smt/finite_domain/rewrites.rs:151-192`。
     - 核心算法：
       - 在 `combined_values` 的单组候选闭包（`arithmetic.rs:760`）内，创建一张本组赋值共享的记忆表 `rebuilt: AHashMap<Z3_ast, (Ast<'ctx>, FoldedVal)>`（其中 `FoldedVal` 为 `Unknown | Bool(bool) | Bits(B129)`，复用 `isla/isla-lib/src/smt/finite_domain/ground.rs:18-45` 已有的零分配 `B129` 位向量求值原语！）。
       - 对每条断言 `original`（其活跃输入掩码为 `active_mask`）：若 `Rewrites::narrow` 缓存未命中，不再调 `original.substitute_many(&from, &to)`，而是从 `original.z3_ast` 出发**仅向下展开 `(node_masks[&child] & active_mask) != 0` 的受影响子节点**（其余 **94.3%** 的无关子树直接原指针复用 `k`，零递归、零 FFI 调用！）。
       - 自底向上回溯受影响锥时：
         - 若子节点经局部折叠后参数与原节点完全一致，直接返回原节点；
         - 若算子为布尔算子（`AND`/`OR`/`NOT`/`ITE`/`EQ`/`DISTINCT`）或常见 `BV` 算子（`BADD`/`BSUB`/`BMUL`/`BAND`/`BOR`/`BXOR`/`BNOT`/`BSHL`/`BLSHR`/`BASHR`/`EXTRACT`/`CONCAT`/`ZERO_EXT`/`SIGN_EXT`/`ULT`/`ULE`/`SLT`/`SLE`，当宽度 $\le 128$ 且操作数已折叠为常量，或 `AND(false, sym)` / `OR(true, sym)` / `ITE(true, a, b)` / `EQ(x, x)` 短路成立时），**直接在宿主 Rust 内算出 `FoldedVal::Bool(b)` 或 `FoldedVal::Bits(bv)` 构造对应常量 Z3 AST**，不再向上构造死分支子树！
         - 仅当根节点回溯完仍为 `FoldedVal::Unknown` 时，才用 `Z3_update_term` 更新路径上的少数内部节点，并对最终变小的残余根调用一次带缓存的 `structural_bool()`。
- **预计收益（基于实测数据核算）**：
  - 将 `Rewrites::narrow` 的 `Z3_substitute` 节点访问量压缩 **94.29%**（深水区压缩 **>99%**），且同一候选下多条断言的公共受影响子表达式（如同一个 `pte` 提取式）只重建一次；
  - 同时把 `AnchorProjection::project_assertion`（四窗占 **11.07%** CPU）升级为支持 `B129` 位向量局部折叠，避免简单位段比较每次都进 `Z3_simplify`；
  - 预计可削减 `Rewrites::narrow` + `project_assertion`（合计占四窗 **45.17%** CPU）中 **65%–80%** 的耗时，折合长根总耗时再降 **25%–35%**。
- **风险与正确性不变量**：
  1. **保守回退不变量**：遇到宽度 `> 128` 的位向量、数组 `Select`/`Store`、未建模算子或带量词节点时，局部折叠只返回 `FoldedVal::Unknown` 并通过 `Z3_update_term`（或对非 `App` 节点调原生 `substitute_many`）精确构造代入后的 Z3 AST，再交由 `structural_bool()` 判定，**绝不改变任何真值或残余语义**。
  2. **掩码混叠安全不变量**：`input_bit(index)` 在输入数 `> 128` 时存在模 128 混叠（`arithmetic.rs:474`）；混叠只会让 `(node_masks[&child] & active_mask) != 0` 多展开一个实际不含锚点的子节点，回溯时其子参数未变，`Z3_update_term` 恒等返回原节点，只多一次栈访问而绝无正确性风险。
  3. **`unchanged` 见证复用不变量**：保持现有语义——仅当稀疏重建在语法上未改变断言（或仅将恒真/无关部分原样保留且 `residual.z3_ast == original.z3_ast`）时 `unchanged = true`，确保 `reuse_witness`（`arithmetic.rs:819,842`）不放宽认证条件。
- **实现范围**：集中在 `projection.rs`、`ground.rs`（导出 `B129` 单步算子求值函数）、`rewrites.rs`、`arithmetic.rs` 4 个文件（约 200–260 行）。
- **验证方法**：
  - 单测：构造含自由符号 `vaddr` 与可枚举锚点 `level ∈ {0,1,2}` 混合的 128 位内位段比较断言，使用 `debug_assert_eq!` 对照“稀疏重建 + 局部折叠”与“原生 `substitute_many` + `structural_bool`”在全部现有 `arithmetic_tests` / `branch_tests` 上的 `truth` 一致性（100% 等价）。
  - 短探针复测：核验 `Rewrites::narrow` 的原生 `Z3_substitute` 调用次数降至接近 `0`（仅非 `App` 节点回退），`project_assertion` 与 `narrow` 的 `Z3_simplify` 总耗时下降 `> 60%`。

---

### 优化 3：Context 级幂等规范 AST 缓存（Canonical AST Set）+ `DefineConst` 浅层代数折叠（消除 $O(L \cdot |DAG|)$ 二次方重扫）

- **核心想法**：
  实测发现两个惊人事实：① 前 110 秒里 `ConstBinding::ast`、`Solver::structural_bool`、`Solver::check_sat_with_for_branch` 合计调用了 **25.16 万次 `Z3_simplify`**（耗时 **38.34 秒**），其中 **41%–96% 是 `out == in` 无操作**，**21.8%–66.4% 是完全相同 `Z3_ast` 指针的重复调用**（例如 `primop_util.rs:939,965` 对已有变量做 `define_const(Exp::Var(cond))` 仍把 `pending` 设为 `true`）；② 每次 `Z3_simplify` 遍历的节点里 **86.04%–94.73% 已经是此前 `Z3_simplify` 的规范输出**，只是外层新包了 1–3 个算子，Z3 却重扫整棵万节点 DAG，沿 `DefineConst` 链形成 $O(L \cdot |DAG|)$ 的二次方放大。
- **对应源码位置与具体改法**：
  1. **在 `Context` 中维护带引用计数的规范 AST 表**：
     - 位置：`isla/isla-lib/src/smt.rs:195-235`（`Context` 结构体）与 `isla/isla-lib/src/smt.rs:1371-1404`（`Ast::simplify`）。
     - 数据结构：在 `Context` 内加 `simplify_cache: RefCell<SimplifyMemo>`，包含：
       - `canonical: ahash::AHashSet<Z3_ast>`：已确认在当前 `Tactic` 下处于 `Ast::simplify` 不动点的 AST 集合（所有 `Z3_simplify` / `Z3_simplify_ex` 的输出、`DeclareConst` 零元常量、布尔/位向量字面量自动入集）；
       - `mapped: ahash::AHashMap<Z3_ast, Z3_ast>`：非规范输入 `in_ast -> out_ast` 的映射缓存。
       - 两者入表时统一调 `Z3_inc_ref` 保活，设软容量上限（如 65,536 条，双代轮换释放 `Z3_dec_ref`），并在 `Context::drop` 中释放（或利用 `Context` 自身 `Z3_del_context` 统一销毁）。
     - 短路逻辑：进入 `Ast::simplify(&mut self)` 时，先查 `canonical.contains(&self.z3_ast)`——**命中则 0 次 Z3 调用直接返回**！再查 `mapped.get(&self.z3_ast)`——**命中则直接替换为已缓存的 `out_ast` 返回**！否则调一次原生 `Z3_simplify(_ex)`，将 `out_ast` 插入 `canonical`，若 `in != out` 则将 `(in, out)` 插入 `mapped`。
  2. **在 `translate_exp` / `DefineConst` 层做零成本浅层规范折叠，避免给大树无谓置 `pending = true`**：
     - 位置：`isla/isla-lib/src/smt.rs:3028-3267`、`isla/isla-lib/src/smt.rs:3354-3374`、`isla/isla-lib/src/smt/const_binding.rs:13-45`、`isla/isla-lib/src/smt/rewrite.rs`。
     - 改法：
       - 当 `Def::DefineConst(v, exp)` 的 `exp` 是 `Exp::Var(_)`、`Exp::Bits64(_)`、`Exp::Bits(_)`、`Exp::Bool(_)`、`Exp::Enum(_)` 时，翻译出的 `ast` 已经是规范态（`Var` 读取的 `ConstBinding::ast()` 本身已化简），直接传 `ConstBinding::new(ast, false)`（`pending = false`）！
       - 在构造浅层包装（如 `Not(Not(x))`、`Ite(true/false, a, b)`、`Ite(c, x, x)`、`ZeroExtend(0, x)`、`Extract(w-1, 0, x)` 满宽提取、常量操作数的 `Concat`/`Extract`/`Bvand`/`Bvor`/`Bvadd`）时，在 Rust 侧直接完成 $O(1)$ 化简；若结果直接落回某个已处于 `canonical` 集合的子节点，无需再触发全图 `Z3_simplify`。
- **预计收益（基于实测数据核算）**：
  - 100% 消除全程序所有调用点对同一 `Z3_ast` 的重复 `Z3_simplify` 以及对历史化简输出的二次化简：在 `exp2-load-120s` 窗口内直接省去 **`ConstBinding::ast` 至少 ~4.13 秒、`Solver::structural_bool` ~1.72 秒、`check_sat_with_for_branch` ~1.84 秒、`project_finite_definition` ~0.49 秒** 的纯重复开销，并在长根后段消除 `ConstBinding::ast`（末窗占 **4.16%** CPU）上的别名与浅层包装重扫。
- **风险与正确性不变量**：
  1. **Tactic 一致性不变量**：`Ast::simplify`（`smt.rs:1378`）仅根据全局 `OnceLock` 的 `SMT_CONFIG` 选择 `Z3_simplify` 或固定三参数（`push_ite_bv`、`bv_le_extra`、`bv_sort_ac`）的 `Z3_simplify_ex`，同一进程内策略恒定不变；且经实测 Z3 对自身化简输出满足幂等性（在 `Z3_inc_ref` 保活前提下再次化简恒为不动点）。
  2. **回放原始表达式不变量**：`ConstBinding::keep_replay_ast`（`const_binding.rs:21-27`）在需要回放时保存未化简或入口时的 `Ast`；浅层折叠若仅作用于恒真等价变换（如双重否定、零位扩展、`Exp::Var` 透传），完全保持 SMT 等价性与模型取值一致。
  3. **内存上限不变量**：双代容量封顶在 65,536 个 `Z3_ast` 引用（哈希表本身仅约 2–3 MiB，且大部分节点本来就被 `decls` / `trace` 持有），不会抬高 64 线程的峰值 RSS（当前 32 线程峰值 RSS 仅 2.43 GiB）。
- **实现范围**：仅改 `smt.rs` 与 `const_binding.rs`（约 80–120 行），风险极低、收益覆盖全局。
- **验证方法**：
  - 单测：开启 `debug_assert!` 随机抽样命中 `canonical` 的节点再调一次原生 `Z3_simplify`，断言返回同一 `Z3_ast`；跑全套 `cargo test -p isla-lib`。
  - 短探针复测：所有调用点的 `simplify_exact_repeat_calls` 与 `simplify_prior_output_calls` 降为 **0**。

---

### 优化 4：跨内层合并持久化符号标量收窄域 + 单比特掩码选择剪枝（精准击穿 `vmem_read_addr@149` 第 2..8 轮 ~2800 秒停顿）

- **核心想法**：
  优化 1–3 把每次有限域推导与化简提速数倍，而优化 4 直接**消灭整个 `vmem_read_addr@149` 第 2..8 轮对读长符号 `Sym(661)` 的重复百组合枚举**！如 1.1 节所证，`Sym(661)` 定义在 `vmem_read_addr` 循环之前，第 1 轮在 `sail_mem_read@78` 已经证明/登记义务将其收窄到 `{1, 2, 4, 8}`；仅仅因为内层 RAM 分支合并提交把断言包成了 `¬g_ram1 ∨ ...`，第 2 轮就彻底忘了这件事，在膨胀十倍的前缀上重算 ~2800 秒。
- **对应源码位置与具体改法**：
  1. **将标量已证/已登记候选上界绑定到“符号定义点与活动守卫栈交集”而非瞬时消费者保存点**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/scalar.rs:26-95, 360-437, 529-580` 及 `isla/isla-lib/src/smt/finite_domain.rs:464-485`。
     - 机理与改法：
       - 当 `resolve_scalar` / `resolve_scalar_choice` 对某符号 `sym` 算出有限域上界 `FiniteDomain::Known(vals)` 或 `FiniteDomain::Bounded(vals)` 时，**候选超集本身如果仅依赖循环外已发布的定义与循环外已发布的普通断言**（即推导用到的锚点与断言位置均早于内层分支保存点），那么该上界 `Bounded(vals)` 在 `sym` 的定义作用域内**对后续所有循环轮次恒成立**！即使内层 RAM 分支登记的范围义务 `Sym(661) ∈ {1,2,4,8}` 只受 `g_ram1` 守卫保护，至少 `Sym(661)` 的基础有限域 `{1, 2, 4, 8, 16, ..., 2^64}`（或经循环前 `split_misaligned` 条件已收窄的 `{1, 2, 4, 8}`）在循环外就已完全确定，绝不需要在第 2..8 轮去扫第 1..7 轮新产生的数千条 PTW/TLB 断言！
       - 具体实现：在 `PrefixIndex` 中增加一张按符号定义位置索引的 `symbol_upper_bounds: HashMap<Sym, (Position, Vec<Exp<Sym>>)>`：
         1. 首次算出 `sym` 的 `Known(v)` / `Bounded(v)` 时，将 `(current_ordinary_assertion_pos, v)` 存入 `symbol_upper_bounds`（只要普通断言未被 `rewind` 到该位置之前，`v` 就是合法的候选超集，`guards_changed` **绝不清空**它！）；
         2. 后续轮次再查 `resolve_scalar(sym)` 时，直接取出已缓存的超集 `v`（例如最多 4–65 个常数），仅需用优化 1 的增量 `excludes_branch_candidate` 对本轮新增的相关断言过滤一遍 `sym == c` 是否矛盾，**彻底跳过 100 组合的 `combined_values` 联合枚举**！
  2. **在 `ArmFacts` / 选择边界中打通 `count_trailing_zeros` 的“位提取 ↔ 位掩码”推导**：
     - 位置：`isla/isla-lib/src/smt/finite_domain/scalar.rs:140-260` 与 `isla/isla-lib/src/smt/finite_domain.rs:200-310`。
     - 改法：`split_misaligned`（`sail-riscv/model/sys/vmem_utils.sail:84-90`）在进入非对齐分支时已经有活动路径条件 `¬is_aligned(vaddr, width)`，即 `(vaddr & (width - 1)) != 0`（例如 `LD` 为 `Extract(2, 0, vaddr) != 0b000`）。而 `count_trailing_zeros(vaddr)` 的 `ITE` 链正是依次测试 `Extract(0, 0, vaddr) == 1`、`Extract(1, 1, vaddr) == 1`、`Extract(2, 2, vaddr) == 1`！只要 `Extract(2, 0, vaddr) != 0` 成立，前三层测试至少有一个为真，后面的 `2^3 .. 2^64` 共 **62 个分支在结构上全部不可达**！在 `ChoiceGraph` / `ArmFacts` 中识别 `Extract(hi, 0, x) != 0`（或 `(x & mask) != 0`，其中 `mask = (1 << k) - 1`），当 `0..k-1` 的单比特提取全部取 `0` 时直接判死该赋值组合。这样 `Sym(661)` 在 `split_misaligned` 出口处就能直接精确收束为 **`Known({1, 2, 4, 8})`（仅 4 个合法候选，0 个越界候选！）**，连第 1 轮的 65 候选范围义务和回放检查都一并省掉！
- **预计收益（基于 2 小时日志实测核算）**：
  - 在 2 小时基准日志中，`vmem_read_addr@149` 第 2 轮仅 `checked_mem_read@13 → sail_mem_read@78` 重算 `Sym(661)` 一处就卡了 **~2,800 秒**（占整个 5100 秒长根的 **55%**！），且 `LD` 原本还要跑第 3..8 轮。持久上界 + 低位掩码剪枝将第 2..8 轮 `Sym(661)` 的求域开销从 **数千秒/轮直接降到 < 5 毫秒/轮**，单此一项即可为每个非单字节 `LOAD` 长根省去 **> 2,800 秒**。
- **风险与正确性不变量**：
  1. **超集完备性不变量（Soundness of Upper Bound）**：存入 `symbol_upper_bounds` 的只允许是在无额外活动守卫（`guards.is_empty()`）或仅依赖已发布前缀时得出的候选超集 `V`；若首次求域时 `guards` 非空（即利用了当前子臂守卫排除了某些候选），要么只存未受活动守卫剪枝的基础语法/普通前缀超集，要么将该条目绑定到当前 `guard_depth`（退出该层守卫时失效），**绝不把仅在子臂 A 成立的收窄集泄漏到兄弟子臂 B**！
  2. **位掩码剪枝精确性**：仅当断言经规范化确认为 `Extract(k-1, 0, x) != 0`（或等价掩码等式）且同一底符号 `x` 的全部 `0..k-1` 位在当前栈赋值中均已取 `0b0` 时才剪枝，是严格的布尔重言式蕴含，零过近似、零欠近似。
- **实现范围**：集中在 `scalar.rs`、`prefix_index.rs`、`arithmetic.rs` 3 个文件（约 120–170 行）。
- **验证方法**：
  - 单测：构造模拟 `split_misaligned` 的 `Extract(2, 0, vaddr) != 0` + `2 ^ ctz(vaddr)` IR/SMT 片段，验证 `resolve_scalar` 直接得出 `{1, 2, 4}`（无 `8..2^64` 越界项），且连续两轮子臂合并后第 2 轮调用 `combined_values` 次数为 `0`。
  - 集成探针：在 `exp3` 快进配置或完整 `LOAD` 上观测 `scalar_range_check` 日志，`Sym(661)` 的 `outside` 候选数从 `36` 降为 `0`，第 2 轮不再停留在 `sail_mem_read@78`。

---

### 优化 5（备选演进，视前四项落地后余量决定）：`vmem_read_addr` 同页连续字节拆分访问的快路径归并

- **核心想法**：
  `[源码推演]` 当优化 1–4 落地后，若 `LD`（最多 8 轮 `repeat` 循环，每轮各做一次 `translateAddr` + `mem_read`）在极端路径下仍有余量压力，可观察 `sail-riscv/model/sys/vmem_utils.sail:178-203` 的领域结构：非对齐 `LD` 拆成 8 次 1 字节读时，只有跨越 4KiB 页边界的那一次迭代（至多 1 次页号切换！）需要走不同的虚拟页号翻译，其余同页字节的 `VPN` 完全相同且第 1 轮已写入 TLB。现行路径合并因 `vaddr + i * bytes` 含符号偏移，每轮仍在符号 TLB 上展开完整的命中/未命中与三级 PTW 汇合。
- **位置**：`isla/isla-lib/src/executor/region_merge/loop_fold.rs` 与 `isla/isla-lib/src/smt/finite_domain/`（增强 `lookup_TLB` 命中条件在同 `VPN` 下的结构恒真判定）。
- **为何排在第 5 位**：工程耦合高于前四项，且前四项修好缓存自毁、稀疏重建、规范位短路与 `Sym(661)` 跨轮域保留后，单轮 `translateAddr` 本身也会从数百秒大幅回落，**建议先落地优化 1–4 实测完整 2 小时窗口，再决定是否需要触碰循环层**。

---

### 候选优化汇总对比表

| 排名 | 优化项 | 主要修改文件 | 工程工作量 | 针对的实测瓶颈份额 | 预期收益 / 代价评级 |
| :---: | --- | --- | :---: | --- | :---: |
| **1** | 解耦普通前缀缓存与活动守卫 + 删 `after_narrow` 二次化简 + 短路无关谓词代入 | `prefix_index.rs`, `rewrites.rs`, `finite_domain.rs`, `arithmetic.rs` | 小（~180 行） | `excludes_branch`（末窗 83.5%）、`after_narrow`（5.2%）、`project_indep`（11.0%）、`fd_bool` | **极高** |
| **2** | 复用节点依赖掩码的跨断言受影响锥稀疏重建 + 局部 `B129`/布尔常量折叠 | `projection.rs`, `ground.rs`, `rewrites.rs`, `arithmetic.rs` | 中小（~230 行） | `Rewrites::narrow`（四窗 34.1%，峰值窗 66.2%）、`project_assertion`（11.1%） | **极高** |
| **3** | Context 级带保活幂等规范 AST 集合与映射 + `DefineConst` 浅层代数折叠 | `smt.rs`, `const_binding.rs` | 小（~100 行） | 前段 #1 `ConstBinding::ast`（110s 内 31.1s）、末窗 4.2% 及全仓 22%–66% 重复化简 | **高** |
| **4** | 跨内层合并持久化标量超集 + `ctz` 低位掩码剪枝 | `scalar.rs`, `prefix_index.rs`, `arithmetic.rs` | 中小（~150 行） | `vmem_read_addr@149` 第 2..8 轮 `Sym(661)` 重算（第 2 轮单点 ~2800s，占 55%） | **极高** |
| **5** | 同页拆分访存 TLB 命中结构恒真 / 循环跨轮归并（按需备选） | `loop_fold.rs` / `no_smt.rs` | 中（~300+ 行） | 第 3..8 轮重复 PTW 展开 | **中（视前 4 项结果定）** |

---

## 3. 实验记录（命令、窗口长度与实测数据）

所有探针实验均在独立工作树 `.worktree/isla-carbon-bottleneck-20261124`（分支 `perf/carbon-bottleneck-20261124`，基线提交 `f3f3da2e`）中完成；实验结束后已将临时探针补丁归档于该工作树的 `artifacts/carbon-probe.patch` 与 `artifacts/carbon_probe.rs`，产品源码 `isla-lib/` 已完整恢复至干净 `HEAD`。

### 3.1 构建与运行环境

- **构建命令**（`CARGO_TARGET_DIR` 置于工作树内，关闭 debuginfo 加速链接）：
  ```bash
  cd .worktree/isla-carbon-bottleneck-20261124 && \
  CARGO_TARGET_DIR=$PWD/target CARGO_PROFILE_RELEASE_DEBUG=false \
  LD_LIBRARY_PATH=$Z3_LIB_DIR cargo build --release --bin isarch
  ```
- **运行入口与硬性约束**：统一通过 `artifacts/run-probe.py` 复刻 `load2h-defchain` 的冻结 `rv64d.ir` 与 `scenario-B-retry.toml`，固定线程数 **`-T 32`**，加载官方 Z3 动态库（`d6c9b4fbb`），开启 `CARBON_PROBE=1`（每 10 秒输出一次 JSON 汇总快照），外限统一设为 **`程序限时 + 20s`**（外层再套 `timeout --signal=KILL` 兜底）。

### 3.2 四场短探针实验配置与汇总结果

| 实验编号 | 精确运行命令 | 程序限时 / 外限 | 实测墙钟 / CPU 秒 / 峰值 RSS | 核心验证目的与实测结论 |
| --- | --- | :---: | :---: | --- |
| **`exp1-load-30s`** | `timeout --signal=KILL 55s python3 artifacts/run-probe.py exp1-load-30s 30` | **30s / 50s** | 30.35s / 184.40s / 2.25 GiB | 30 秒快速起跑验证探针零开销与指标完备性：`t=20s` 即捕获 `after_narrow` 3,519 次 **100% 无操作**、`excludes_branch` 229 次 **0% 增量命中**、`Z3_simplify` 子节点 **94.73% 已规范**。 |
| **`exp2-load-120s`** | `timeout --signal=KILL 145s python3 artifacts/run-probe.py exp2-load-120s 120` | **120s / 140s** | 120.63s / 806.65s / 2.43 GiB | 标准配置 120 秒主基线（11 个 10s 快照）：完整量化 `t=10s..110s` 表达式膨胀趋势（`Z3_simplify` 均值 `1,635 → 4,002`，峰值 `11,586`；`Z3_substitute` **94.29% 节点无关**；`guards_changed` **73,537 次**）。 |
| **`exp3-load-vmem-read-90s`** | `timeout --signal=KILL 115s python3 artifacts/run-probe.py exp3-load-vmem-read-90s 90 'sys_pmp_usable_count = "32 : %i64"=>sys_pmp_usable_count = "2 : %i64"'` | **90s / 110s** | 90.37s / 596.47s / 2.32 GiB | 缩小前置 PMP 条目加速越过指令前序阶段，复核进入 `split_misaligned` 与 `vmem_read_addr` 入口的行为：确认任务 276/279（`LB/LBU`）跳过非对齐拆分，其余 5 个任务全部生成多候选拆分根，且缓存失效与重叠比例与主基线完全一致（`excludes_branch` 0 / 1,186 增量命中）。 |
| **`exp4-load-incdag-60s`** | `timeout --signal=KILL 80s python3 artifacts/run-probe.py exp4-load-incdag-60s 60 "incremental_choice_dag = true"` | **60s / 80s** | 60.42s / 392.90s / 2.32 GiB | 对照验证现有 `incremental_choice_dag = true` 为何未能解决长根瓶颈：在 `t=50s` 同刻对比 `exp2`，虽将 `wiped_assertion_asts` 从 `860,284` 降到 `209`，但 `wiped_anchor_tables`（`2,378` vs `2,115`）与 `wiped_proj_simplified`（`22,443` vs `20,547`）丝毫未减，**`excludes_branch` 增量命中率依然是 0 / 971（0.00%）**，直接坐实优化 1 的必要性。 |

---

## 4. 不推荐的方向及原因

1. **不推荐继续单纯扩写全具体求值器（`finite_domain_ground_eval`）或三值 Kleene 逻辑来充当主力优化**：
   - **原因（实测证伪）**：在 `exp2-load-120s` 中，`AstEvaluator` 23,613 次调用有 **90.05%（21,264 次）** 因遇到路径断言里的真实自由符号（`vaddr`、`satp`、`mstatus` 等）立即失败；即便改为惰性三值 Kleene 短路求值，探针实测在 1,341 次抽样失败中也仅能多解开 **4.10%（55 次）**。原因很简单：当候选代入没有直接触发外层布尔吸收律时，残余表达式本身就是一个含自由变量的符号公式，必须产出残余 `Z3_ast` 供后续字面量冲突与结构比较判定——只有**受影响锥稀疏重建（优化 2）**才能在不要求全具体的前提下跳过 94.3% 的无关子图。
2. **不推荐指望根出口按依赖切片查询（`coi_query_slicing`）加速长根内部**：
   - **原因**：长根 `vmem_read_addr@149` 运行 5100 秒期间，原生 `Z3_solver_check*` 调用次数为 **0**，连根出口检查的大门都还没走到；查询切片只作用于真正发往 SMT 求解器的查询，对长根内部 100% 由 `Z3_simplify` / `Z3_substitute` 构成的纯 AST 瓶颈零作用。
3. **不推荐用嵌套臂任务并行（P-G `arms_as_tasks`）去拆 `vmem_read_addr@149`**：
   - **原因**：已有实测表明嵌套子臂正文中位耗时仅约 **11 ms**，而跨线程克隆/重放 `Solver` 声明与数千条 `ConstBinding` 反而制造额外的 Z3 AST 重建与 `Z3_simplify` 开销；`vmem_read_addr@149` 的慢来自循环回边单主干上的串行状态累积（第 1 轮汇合结果喂给第 2 轮），本质是单步 AST 复杂度与缓存失效问题，不是并行度不足。
4. **不推荐为规避大 AST 而在每次 `DefineConst` 时引入新的自由 Z3 常量加等式断言（Tseitin 式拆定义）**：
   - **原因**：虽然用新自由常量替代内联展开能把单条表达式变短，但它会**全面打断 Isla 现有的非求解器推导链**：`no_smt::bitvector_range` 和 `structural_comparison` 看不穿自由常量背后的 `ZeroExtend`/`ITE` 结构、`AnchorProjection::contains_anchor` 找不到底层的有限域锚点、模型见证直接求值也无法透传，最终会把原本零求解器的结构判定逼回昂贵的原生 `Z3_solver_check` 位爆破。相比之下，保留 Z3 原生 DAG 指针共享，配合**规范位缓存（优化 3）+ 受影响锥稀疏重建（优化 2）**，既完全保留结构可见性，又把每次操作复杂度压回与“新增受影响层”成正比的 $O(|\Delta|)$。
