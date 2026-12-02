# SD 后续段译址分账

**冻结 SD 的译址墙钟为 44.75／121.07／175.20 秒**，依次对应共享首段、`n=2` 第二段和 `n=4` 第二段。后两窗为首窗的 **2.71／3.91 倍**，均超过 1.5 倍门槛。三窗各有 5 层页表遍历、5 笔 RAM PTE 读取、5 次 CLINT 读臂和 6 次 PMP，Z3 check 都为 0。整窗原生化简次数只增 2.2%／6.6%，平均每次用时增至 2.45／4.07 倍。局部还有工作量增长，PMA 属性提取触发的出口义务前缀要纳入更多断言，PMP 回边的详细诊断也要扫描更长的事务缓冲区。 [分账原始窗口][windows] · [计时明细][ops]

**优先试两个候选。** 第一，减少出口义务在执行期逐项化简历史前缀，保留原反例和出口重放。前缀耗时增加 23.19／55.17 秒，其中 PMA 属性提取一处就增加 12.48／37.60 秒。第二，缩减详细诊断在 PMP 回边的全缓冲区遍历，回边站点增加 12.47／26.24 秒，定点计时确认超过 99% 用于诊断扫描。扣除该扫描后，三窗补测的后两段仍为共享首段的 2.20／3.97 倍。候选仅作设计和估算。 [主测计时][rank4] · [补测分账][detail-full]

## 增量前五

两列都减共享首段，按 `n=4` 增量排序。每段的 IR 站点墙钟互斥，包含解释器在该站点处理分支、求解和诊断的时间。

| 站点 | 执行次数 首／2／4 | 首段秒 | `n=2` 第二段增量秒 | `n=4` 第二段增量秒 | 实际工作 |
| --- | ---: | ---: | ---: | ---: | --- |
| `pmaCheck@9`，`sys/mem.sail:86` | 6／6／6 | 1.37 | **12.52** | **37.68** | 取 `Some(region).attributes` 时登记出口义务。原生化简 600／2,690／4,742 次，均值 2.26／5.12／8.18 ms |
| `pmpCheck@119`，`pmp/pmp_control.sail:118–131` | 384／384／384 | 3.41 | **12.47** | **26.24** | `foreach` 回边，IR 无独立源位置。定点计时确认详细进度扫描事务定义和断言 |
| `pt_walk@411`，`sys/vmem.sail:153` | 17／17／17 | 1.52 | **7.81** | **8.00** | 叶 PPN 拼接前判 `level > 0`，表达式遍历增 5.91／6.08 秒 |
| `pt_walk@294`，`sys/vmem.sail:140` | 4／4／4 | 1.39 | **3.28** | **5.05** | 超级页低位切片检查。前缀化简 451／451／447 次，总计 1.37／4.64／6.42 秒 |
| `neq_int@1`，Sail `lib/flow.sail:78`，上层 `pte_has_reserved_encoding` 在 `sys/vmem_pte.sail:102` | 5／5／5 | 0.92 | **3.65** | **4.34** | PTE NAPOT 保留编码判断 `level != 0`，表达式遍历增 2.71／2.82 秒 |

这五项覆盖 `n=2` 总增量的 52%，覆盖 `n=4` 的 62%。`n=2` 的第 4、5 名顺序互换。TLB 在两个后续段确实多出命中臂，`translate@7`（`sys/vmem.sail:356`）增加 2.50／3.74 秒，其中 2.49／3.73 秒在命中臂参数解包触发的义务前缀。 [n=2 站点排名][rank2] · [n=4 站点排名][rank4] · [PMA 源码][sail-pma] · [PMP 循环][sail-pmp] · [页表代码][sail-pt] · [PTE 保留编码][sail-pte]

## 候选修法

1. **让历史义务前缀共享未化简的合取。** 在 `deferred_assertions.rs:preceding_prefix` 和 `define_deferred_const` 给这类 `PrefixStep` 单独保留原始绑定。每步在同一上下文把上一锚点和本条既有断言接为合取，实时绑定使用未化简的布尔 DAG，避免 `ConstBinding::ast` 在后继读取时对越来越大的前缀逐步做原生化简。继续发布原始 `DefineConst`，保留每项义务记录时的事件边界、互斥片过滤、活动臂守卫、出口标记和保存点恢复。`check_deferred_assertions_from` 继续用原反例和依赖锥重放，远端义务导入继续重映射 `prefix`、`bad`。合取时机改变，公式和检查顺序相同。先验证 `pmaCheck@9` 所占的 12.48／37.60 秒增量，若整窗同类重复得到消除，增量的粗略收益上界为 23.19／55.17 秒。出口重放若承担额外化简，端到端收益会低于上界。 [前缀构造][prefix] · [首次读化简][binding] · [出口重放][obligation]
2. **按事件维护诊断计数。** `executor/stats/region_progress.rs:step` 在同一 PMP 回边上反复调用 `region_definition_footprint`，后者遍历当前事务全部定义和断言并数表达式树节点。只在详细进度启用时缓存每个事件的计数，在追加、守卫包装、截断、回滚、压缩与导入时更新，再从该计数读快照。可以先在生产计时中降低完整快照频率，保留回边次数和采样时的完整计数。统计以只读快照收集，执行继续使用原有的判死、区域准入、合并状态和断言发布顺序。主测的回边增长约 12／26 秒，定点计时确认几乎全部可从译址性能分账中扣除。 [进度记录][progress] · [遍历实现][footprint]

两项历史缩写覆盖回边继续帧携带的寄存器读取条件和写过的寄存器值。这里另有从事务普通 `Assert` 逐条生成的布尔前缀定义，以及读取时把新 PTE 值绑定到按字节 `Select` 的 RAM 等式。它们仍参与后续段安全义务和有限域证明。后段读的是首段写后 RAM 版本，实际 RAM 读原语总计只有 4 ms 左右，三窗都没有为别名发出 Z3 check。这个观测能排除额外原生别名查询，读等式在下游求解中占多少仍由定点计时界定。 [回边缩写][backedge] · [RAM 读取绑定][ram] · [前版报告](result-seg-defs5.md)

## Sail 调用墙钟

每格为 **调用次数／秒**。本表给出含子调用的墙钟，层级与函数之间有重叠。页表层按从初始调用到最深递归的深度计。冻结输入同时覆盖多种页表模式，入口原值有守卫或符号，深度可以直接比较。

| 函数或观察点 | 共享首段 | `n=2` 第二段 | `n=4` 第二段 |
| --- | ---: | ---: | ---: |
| 完整译址 `vmem_write_addr@94 → @95` | 1／44.75 | 1／121.07 | 1／175.20 |
| `pt_walk` 深度 1 | 1／34.38 | 1／93.97 | 1／136.46 |
| 深度 2 | 1／30.40 | 1／82.15 | 1／116.37 |
| 深度 3 | 1／25.12 | 1／66.33 | 1／93.85 |
| 深度 4 | 1／17.55 | 1／45.92 | 1／63.97 |
| 深度 5 | 1／9.07 | 1／21.79 | 1／31.53 |
| `read_pte` | 5／23.15 | 5／50.45 | 5／87.22 |
| `checked_mem_read` | 5／22.80 | 5／49.77 | 5／86.30 |
| `pmaCheck`，全部 | 6／2.06 | 6／15.04 | 6／40.70 |
| `pmaCheck`，页表内 | 5／1.23 | 5／11.14 | 5／32.35 |
| `matching_pma_bits_range`，全部 | 70／0.54 | 70／0.62 | 70／0.66 |
| 同上，页表内 | 50／0.35 | 50／0.37 | 50／0.39 |
| `range_subset`，全部 | 63／0.31 | 63／0.36 | 63／0.42 |
| 同上，页表内 | 45／0.21 | 45／0.23 | 45／0.26 |
| `lookup_TLB` | 1／0.002 | 1／0.047 | 1／0.084 |
| `match_TLB_Entry` | 0／0 | 1／0.007 | 1／0.012 |
| `add_to_TLB` | 1／0.13 | 1／0.35 | 1／0.36 |
| `translate_TLB_hit` | 0／0 | 1／0.65 | 1／0.94 |
| `translate_TLB_miss` | 1／35.26 | 1／96.83 | 1／140.36 |
| `within_clint`，均在页表内 | 10／0.027 | 10／0.039 | 10／0.045 |
| `clint_load`，均在页表内 | 5／0.197 | 5／0.259 | 5／0.306 |
| `pmpCheck`，页表内 | 5／19.76 | 5／34.87 | 5／48.82 |
| `pmpCheck`，页表返回后 `translateDataAddr@35` | 1／6.35 | 1／9.48 | 1／11.99 |
| `pmpCheck`，全部 | 6／26.11 | 6／44.34 | 6／60.81 |

`lookup_TLB` 首段只返回 `None`，后两窗各返回包含 `None` 与 `Some` 的一个符号构造值，两种臂各推进一次。TLB 仍各填充一次，`write_TLB` 没有执行。CLINT 读臂和 RAM 读臂都在符号遍历中有可达情形。5 笔 RAM PTE 读取各 8 字节，三窗的版本分别为 `s0`、`s62171`、`s127521`，后两者和对应片首段写后的 RAM 相同。 [Sail 时钟][functions] · [RAM 选边记录][stats] · [原站点交叉核对][stations]

## Rust 与 Z3 分账

每格为 **次数／累计秒**。原生化简、有限域调用和前缀处理是不同层的计时，含子调用的行有重叠。`solver_setup` 净时为定义、翻译、表达式遍历、断言重放及原生作用域五类独占时间相加，单列原生化简和 check 的时间。

| 操作 | 共享首段 | `n=2` 第二段 | `n=4` 第二段 |
| --- | ---: | ---: | ---: |
| 原生化简 | 42,962／17.83 | 43,911／44.71 | 45,819／77.40 |
| 原生化简 ms／次 | 0.415 | 1.018 | 1.689 |
| 实际 Z3 check | 0／0 | 0／0 | 0／0 |
| 有限域布尔检查 `finite_domain_bool` | 41,606／4.31 | 41,759／8.61 | 41,759／10.00 |
| 标量有限域计算 | 4／0.125 | 0／0 | 0／0 |
| 标量值投影 `project_finite_values` | 256／0.110 | 0／0 | 0／0 |
| `solver_setup` 净秒 | 4.11 | 24.20 | 25.97 |
| 其中表达式遍历 | 131,148／3.54 | 98,467／23.17 | 99,616／24.82 |
| 区域汇合 | 9,545／7.53 | 9,589／7.84 | 9,589／7.80 |
| 区域候选查找 | 9,203／0.027 | 9,235／0.009 | 9,235／0.008 |
| 出口义务前缀 | 178／4.78 | 184／27.97 | 184／59.95 |
| 前缀纳入的断言（含重复纳入） | 1,845 | 4,206 | 6,253 |
| 前缀扫描经过的事务事件（含重复扫描） | 445,545 | 1,040,919 | 1,603,431 |
| 出口义务整组认证在窗内 | 0／0 | 0／0 | 0／0 |

按首窗的平均单次代价计算，原生化简额外次数只对应 0.39／1.19 秒，单次变贵对应 26.48／58.38 秒。前缀是一处例外的局部放大，六次 PMA 属性提取的化简次数和每次代价一起增加。PTE 返回到 `translate_TLB_miss` 时，已有原生前提图从 15,938 节点增到 36,662／56,598，读取等式可达子图从 13,063 增到 23,802／38,694。原生图大小用于确认依赖增长，耗时取调用计时。 [实现计时][ops] · [站点级操作][op-sites] · [快照与前缀扫描][stations]

## 定点归因

先到 `n=2` 做定点验证，再用同一探针补齐三窗。下表使用后一轮数据，包含更细的计时和前缀分类。两轮各自只比较同一次运行的窗口。PMP 回边上的诊断来自冻结 TOML 已开启的 `progress`，每轮重新遍历已有定义和断言的原始表达式树。扣除该处扫描后仍为 50.68／111.37／201.05 秒。 [两窗补测][detail2] · [三窗补测][detail-full] · [诊断实现][progress] · [扫描实现][footprint]

| 定点计时 | 共享首段 | `n=2` 第二段 | `n=4` 第二段 |
| --- | ---: | ---: | ---: |
| 补测完整墙钟（秒） | 55.47 | 133.08 | 248.11 |
| `pmpCheck@119` 墙钟（秒） | 4.80 | 21.74 | 47.09 |
| 其中诊断扫描（秒） | 4.79 | 21.72 | 47.06 |
| 有限域联合布尔投影（次数／秒） | 13,291／7.65 | 13,309／44.63 | 13,309／60.39 |
| 联合布尔投影独占时间（秒） | 2.62 | 12.24 | 19.57 |
| 有限域分支候选排除（次数／秒） | 462／2.81 | 471／5.84 | 471／9.50 |

联合布尔投影的累计时间包含其内部的表达式遍历、定义翻译和原生化简。独占时间扣除了这些已定点计时的子调用。分支候选排除通过有限域前缀判断取值能否成立，与主测中查找可合并区域的候选计时是两个入口。 [补测操作总表][detail-ops] · [分支候选排除][exclude]

在 `pmaCheck@9` 的六次义务登记中，后两窗共纳入 1,896／3,798 条直接引用早于本窗的普通断言，累计 6.50／29.43 秒。早期缩写等式另有 180／330 条，累计 1.14／3.61 秒。共享首段的同一站点这两项均为零。普通断言中，30／60 条表达式直接包含 `Select`，累计 0.072／0.403 秒。这个分类只看断言直接引用的符号编号和表达式形状。经 `DefineConst` 传入的旧依赖，以及每一步合取使用的旧前缀，都可以让本窗断言的加入也更贵。因此最先处理的历史定义是义务的布尔合取链和它携带的路径普通断言，当前两项寄存器缩写没有覆盖这条合取链。 [前缀分类定点计时][detail-full] · [探针分类代码][detail-patch]

`pt_walk@411` 与 `neq_int@1` 的大部分增量发生在 `finite_domain_predicate_impossible`。前者固定 10 次调用，墙钟为 1.67／11.47／13.92 秒，后者固定 7 次，墙钟为 1.08／5.85／6.65 秒。其中 `map_var` 分别为 1.23／8.65／10.50 秒和 0.72／4.24／4.72 秒。联合投影会按候选赋值遍历原始断言，再沿符号定义做代入，原生化简之外已有明显的独立成本。 [定点计时][detail-full] · [联合投影入口][joint] · [候选代入][subst]

## 运行与证据

- Isla 私有工作树 `.worktree/isla-translate-growth7-20261129`，分支 `perf/translate-growth7-20261129`，基点 `734a5699`。使用 `aeaaa9c5` 的站点探针，其历史定义探针来自 `08a8bf2d`。主测关闭全量原生 DAG 导出，只记站点和操作计时。Rust 1.93.1，Z3 5.4.0 `d6c9b4fbb`。本轮仅写独立探针和本报告。构建使用 release 模式，在 `/tmp` 独立目录关闭调试信息以控制空间。 [主测补丁][patch] · [补测补丁][detail-patch] · [构建日志][build]
- 本机 `public-Super-Server`，程序限时 600 秒、包装器外限 630 秒，`-T 32`，冻结 `sd x2, 0(x1)`（`0x0020b023`）。复用 Sail-RISC-V `2edce019` 生成的 RV64D、VLEN128、ELEN64 IR，既有来源 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。三窗同一 worker 与调用帧，收齐后发 TERM，程序约 416 秒退出 124。 [冻结参数](result-seg-defs5.md#rebase-后冻结-sd) · [本轮实参][argv] · [退出记录][exit]
- 上一轮译址数字截在 `pt_walk` 返回给 `translate_TLB_miss`。同一中间点下本轮为 34.51／96.16／138.79 秒。本轮采用指定的完整 `@94 → @95` 窗口，包含 TLB 填充、返回结果汇合和页表返回后的访问检查。补测分别在 246／526 秒提前结束，均退出 124。三轮的对应窗口有相同的 PTE 与 TLB 路径计数、原生化简调用数，墙钟受两级探针开销和共享机负载影响。 [行迹核对][verified] · [本轮边界][stations] · [上轮口径与数据](result-seg-defs5.md#rebase-后冻结-sd)

[windows]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/windows.jsonl
[ops]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/operations.tsv
[rank2]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/sites-n2.tsv
[rank4]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/sites-n4.tsv
[functions]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/functions.tsv
[stats]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/window-stats.json
[stations]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/station-checks.json
[op-sites]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/ops-by-site-n4.tsv
[argv]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/argv.json
[exit]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-600/exit.json
[patch]: ../../.worktree/isla-translate-growth7-20261129/artifacts/probe-main.patch
[detail-patch]: ../../.worktree/isla-translate-growth7-20261129/artifacts/probe-detail.patch
[detail-full]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-detail-full/focused.tsv
[detail-ops]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-detail-full/operations.tsv
[verified]: ../../.worktree/isla-translate-growth7-20261129/artifacts/verified.json
[exclude]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/finite_domain/prefix_index.rs#L844
[detail2]: ../../.worktree/isla-translate-growth7-20261129/artifacts/sd-detail/focused.tsv
[joint]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L764
[subst]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L993
[build]: ../../.worktree/isla-translate-growth7-20261129/artifacts/build.log
[prefix]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/deferred_assertions.rs#L405
[binding]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/const_binding.rs#L84
[obligation]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/deferred_assertions.rs#L538
[progress]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/executor/stats/region_progress.rs#L253
[footprint]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/smt/deferred_assertions.rs#L491
[backedge]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L409
[ram]: ../../.worktree/isla-translate-growth7-20261129/isla-lib/src/memory/sequential.rs#L241
[sail-pma]: ../../sail-riscv/model/sys/mem.sail#L86
[sail-pmp]: ../../sail-riscv/model/pmp/pmp_control.sail#L118
[sail-pt]: ../../sail-riscv/model/sys/vmem.sail#L153
[sail-pte]: ../../sail-riscv/model/sys/vmem_pte.sail#L102
