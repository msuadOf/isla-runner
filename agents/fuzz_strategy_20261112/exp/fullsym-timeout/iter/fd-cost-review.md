# 有限域枚举与指令内候选汇合的带 SMT 开销审查

**带 SMT 时有变慢风险。有限域识别本身发起 0 次 SAT 查询。** 风险主要在三处：多个独立输入的组合要逐组求值；需要具体整数的指令可能在每一臂重试、检查可行性并执行；汇合后保留的守卫和条件读写会进入后续查询。收益也在同一个位置：若两个读宽都能在指令出口汇合，后面的页表遍历可以只执行一次。

**已有数据没有证明这五项修复拖慢了整条 LOAD 或 STORE。** 旧版带 SMT 的 LOAD 600 秒窗口，枚举函数内记到 5 次 check，占全部 1,586 次的 **0.32%**；STORE 120 秒为 8/819，**0.98%**。两窗都只走了取模型候选的分支。它们没有测到新版结构候选在 SMT 下汇合的边际成本，也没有给出这 13 次 check 的独立耗时。据此保留现有修复和完整候选域。优先测每个消费者产生多少臂、交付多少帧、这些臂分别花多少线程 CPU 和原生 Z3 秒，再决定优化哪一段。 [配对配置与旧版结果](result.md#最新-isarch-的按需求解重测)

本次源码取 Isla `isarch@92945c96`，含 `fd-prefix`、`consumer-no-split`、`union-width`、`slice-endpoints`、`read-size`。以下为源码审查与已有日志复算。没有启动模型或构建，未作新版运行验收。旧 SMT 配对和原 IR 的无 SMT 探针各自按受测版本列出。

## 1. 哪一步会问 Z3

| 入口与触发条件 | 带 SMT 的实际动作 |
| --- | --- |
| `finite_domain(sym)`、`finite_domain_bool`、`finite_domain_predicate` | 从定义、断言、活动臂条件取上界。先尝试单个锚点投影，再按需建算术定义图。代入后调用 AST 翻译、`Z3_substitute`、结构比较和化简。矛盾的赋值被剔除；能用常量、相容的布尔字面量或满足复用条件的已有见证证明的结果记 `Known`，只保证覆盖的集合记 `Bounded`，没有可用的结构依据记 `Unknown`。只查看是否已有有效模型，不为识别域建立模型或逐项 check。共享端点夹具在两种 SMT 模式均检查了真实查询增量为 0。 [识别与投影](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L279) · [组合求值](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs) · [夹具](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic_tests.rs#L29) |
| 原语先取具体值，尚未进入枚举计数 | `proven_symbolic_i128` 遇 `Known` 单值直接返回，多值保留符号。`Bounded` 单值在可查询、非延后时先检查前缀；多值上界或 `Unknown` 在 SMT 模式可检查前缀、读一次模型、再问“能否不同于此值”。无 SMT 走结构整数。切片联合边界先尝试有限域证明；未证明时可问越界侧、再问合法侧。内存地址重试还可按排除范围、各区域和地址定义中的 ITE 分别询问两侧。这些调用可以发生在 `fork_symbolic_value` 之前。 [整数唯一性](../../../../../isla/isla-lib/src/primop.rs#L1315) · [切片](../../../../../isla/isla-lib/src/primop.rs#L1734) · [地址与下标边界](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L352) |
| `Known` 或可用的 `Bounded` 到达 `fork_symbolic_value` | 空集为死路。单值通常返回唯一；若已证明的切片边界把上界缩到单值，显式断言等式再试。对多值，取首值，构造等式与补集，余域上的重试继续取值。读宽等要求上界**全部**落在允许区间（普通整数扫描，读字节数为 1 到 `u32::MAX/8`）；已建立联合边界的切片可以先过滤上界。区域外的可用多值 `Bounded` 先对首值和余量各调用一次 `feasible`，再决定保留哪侧。区域内由臂入口判定。若 `Known` 在区域里不能走消费者汇合，可以拒绝该区域并交回普通执行。 [拆分与边界](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L637) · [读字节数](../../../../../isla/isla-lib/src/primop.rs#L4729) |
| `Unknown`、缺少安全区间或上界不能使用 | 在启用有限域的普通 SMT 路径上，先检查前缀，取一个完整求解模型的位向量值，再查等值和余量，确认唯一时还可能恢复前缀模型。有限域关闭的传统路径可在进入枚举函数前先查前缀。按一个模型值和补集分叉，余量用普通任务调度；区域内两侧都可行可能触发拒绝重放。缓存、见证、恒假和延后都会改变实际原生 check 数。延后区中必需查询可能返回未决并拒绝推演；无 SMT 又缺结构域时会产生无法继续的记录。 [模型与余量](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L724) · [查询与见证入口](../../../../../isla/isla-lib/src/smt.rs#L3260) |
| 带守卫值或结构候选进入当前指令 | `resolve_value` 先用当前帧已选的守卫，再用 `structural_bool`（先 AST，后有限域），仍未定则报 `ConcreteChoice`。可汇合时 `concrete_consumer` 保存原操作数，两臂从同一 PC 执行。**即便值域是 Known，消费者仍在各臂入口调用 feasible**。分支入口可用恒假、有限域排除、已知字面量跳过原生 check，延后时可保留未认证臂。即时模式其余情况进入普通或分支专用查询。臂正常暂停时还会经过 `check_sat_for_arm`，已有可行性知识或延后可免查。区域外 Bounded 双侧预检后，入区还有这层入口判定。 [选择值](../../../../../isla/isla-lib/src/executor/concrete_values.rs#L44) · [消费者](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1968) · [两臂入口](../../../../../isla/isla-lib/src/executor/region_merge.rs#L1210) · [判定捷径](../../../../../isla/isla-lib/src/smt/dedup.rs#L39) · [臂关闭](../../../../../isla/isla-lib/src/executor/region_engine.rs#L144) |
| 路径结束后导出或计数 | 简报所指的终态枚举在此版本是 `executor/merge_enumeration.rs`，并使用 `merge_parallel.rs` 等模块。只在启用对应模式时执行。它按活动守卫类及被测位的前缀询问可行性、从模型读打包的守卫与投影。计数、预测和导出有不同路径；导出代表可另建 solver 并重放事件，规范代表还会求值和复查。设有 H 个独立守卫、B 个独立被测位，穷尽两级二叉树最多面对量级为 2^(H+B) 的叶，实际由父守卫、相关性、模式和剪枝决定。每个重放代表另付前缀成本。这一阶段需要自己的计数，不能记作执行一条读指令的成本。 [启用条件与 DFS](../../../../../isla/isla-lib/src/executor/merge_enumeration.rs#L294) · [代表的重放](../../../../../isla/isla-lib/src/executor/merge_enumeration.rs#L722) |

## 2. 成本怎样随输入增长

记 P 为当前前缀事件数，A 为断言和活动守卫数，D 为该次访问的定义图节点及边数，L 为别名链长，N 为不同输出候选数。第 i 个独立输入有 kᵢ 个取值，M 为本次实际访问的完整赋值数，最多可到 ∏kᵢ。下表的遍历次数与一次 Z3 化简或求解所用的时间分开计算；同样一次 check 在不同前缀上可以相差几个数量级。

| 环节 | 工作量与保留的数据 |
| --- | --- |
| 维护前缀 | 常驻索引在事件追加时做一次分类，符号表期望 O(1) 更新，断言与布尔声明追加位置；变更时废弃单谓词的候选缓存，释放大缓存另计。回滚/搬移按后缀 Δ 处理，截断有序位置表还要二分。定义查找通常期望 O(1)，追别名为 O(L)；每个查询视图第一次访问已发布的旧段可能要建立全部段的引用表。每个活动 solver 多持有 O(不同绑定数 + 断言数 + 布尔声明数 + 缓存候选载荷) 内存。符号重绑使本次视图不可用。恢复检查点仍要 O(P) 重放并重建索引。缺省有限域和具体值合并均开；若只关常驻有限域，指令级合并还可由 `with_finite_domain` 临时扫描全部 P 项。 [前缀索引](../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs) · [临时安装](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L181) · [恢复](../../../../../isla/isla-lib/src/smt.rs#L3178) |
| 识别和投影 | 索引省去每次重建定义表，`bounds` 仍可对每个待试锚点遍历 A 个条件并追定义。若访问 D 个锚点、每个条件只含一次长别名，光解析就可有 O(D·A·L) 次查找；布尔表达式的实际大小另计。对一个有 k 个候选的锚点，投影可做 O(k·A) 次代入及化简，并按需投影原定义。集合交并及单锚点输出用向量查重，两个大集合合并或 k 个互异输出可有平方级比较。缓存可复用同一分叉正、负两侧同一前缀的排除结果。 [上界与集合操作](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L18) · [分叉缓存](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L201) |
| 组合图 | 同一符号和布尔锚点共享。建图要访问 ITE 两个值臂，给定赋值后求值只走选中的值臂。每次部分赋值求值有节点缓存，回溯到下一赋值时重新建立。记 T 为访问的部分赋值及完整赋值总数，图求值工作可达 O(T·D)，另有每个完整赋值处理 A 个条件、活动输入绑定、残余公式的代入和原定义投影。输出按化简后的 AST 去重，存 N 个值；DFS 主要持有图、输入选择、断言、当前赋值和输出，无须预存 M 个完整元组。即使 N 很小，判定所有赋值仍可能花 M 份工作。 [图和赋值循环](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs) |
| 消费者、事务与复制 | 单一精确域、每次有效剥离首值且无额外分叉时，N 个叶对应 N−1 次二分和 2(N−1) 次臂入口机会。结构识别可在原语、首次重试、后续余量上重复；只按余域线性扫描也可累计到 Θ(N²) 个候选访问，若要再次建组合图还要重付组合成本。设一份被修改状态的复制量为 F、单臂执行步数为 W，N 个相似臂可付 O(N·(F+W))，另加状态汇合和求解。帧和历史多用共享引用，写时复制、操作数快照、局部槽及读写记录仍占 CPU 和内存。局部两臂共用一个 solver；转普通任务时冻结共享检查点，恢复 N 个任务可能累计 O(N·P) 次事件重放。 [建臂](../../../../../isla/isla-lib/src/executor/region_engine.rs#L22) · [普通分叉](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L850) |
| 汇合与后继 | `finish_arrivals` 尝试合并相容状态，不能一起继续时可交付多个组。在不相容的分组中，逐组试合并最坏对 N 个片段做 O(N²) 次配对。异宽值展平后，对每片叶线性查同值，N 个不同值可有 O(N²) 次值比较。相同值组合守卫，不同叶保留原位宽；余下 U 种不同值最多形成 U−1 个选择层。若后续工作每帧耗 C，出口从 N 帧变成 G 帧，才可能省去约 (N−G)·C；已经试过的臂、拒绝和重放都花了时间。 [到达汇合](../../../../../isla/isla-lib/src/executor/region_engine.rs#L334) · [分组](../../../../../isla/isla-lib/src/executor/region_engine/join_groups.rs#L30) · [异宽值汇合](../../../../../isla/isla-lib/src/primop_util/guarded_bits.rs#L14) |

**最坏情况下会有多少次查询。** 单一结构域、无额外控制流时，按首值与余量拆分所需的入口和臂关闭判定机会随 N 线性增长；若有多个都必需具体化的操作数，N 要按实际联合输入计算。一次普通模型候选可能有前缀、等值、余量三次查询请求，末个唯一值还可能多一次恢复请求，原语先做的唯一性检查另计。自由的 w 位输入无法结构识别时，若消费者真要逐值、余量一直可行，普通模型枚举最多可面对 2^w 个不同值；若已能按区域、范围或符号运算处理，则不必逐值。每次求解自身的耗时取决于完整前提，不能用 O(N) 个请求推出 O(N) 秒。

**实际候选规模。** 页表遍历的高端点为 `(level+1)*size−1`，低端点为 `level*size`。夹具中 4 个层号和 2 个字段宽度 9/10 给出 8 对相关端点。固定一端，另一端只有对应的一个值；只需具体宽度时，`high−low+1` 又只有 9/10。若输入真独立，例如测试的 `16*x+y` 中 x、y 各取 0 至 8，则有 81 个不同结果。没有共享或去重能消掉这 81 个实际不同的值；能延迟到确实要求具体值的消费者再展开。G2 夹具无合并时走 8 条，递归、平铺均在出口合成 1 条。 [算术测试](../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic_tests.rs#L81) · [切片场景与运行记录](result.md#切片端点的有限域组合枚举)

真实 LOAD 的 VPN 高端点在冻结模型第 404 行观察到 31/38/47/56，联合边界能再排除不适用项。补零处有 2/3 位，CLINT 处理 4/8 字节。页表项 RAM 读在 `read_write_v1.sail:182` 捕到 `Bounded([4,8])`，STORE 修复后 120 秒有 8 次该站重试。非对齐 STORE 切片第 224 行的旧探针有 12 次 `Unknown`，修复窗未再到达该重试，左移组合由夹具验证。TLB 有 64 个槽、PMP 会扫最多 64 项，这两个 64 都不能算作每个消费者实测有 64 个有限域候选。 [读写站点与抓点](result.md#访存请求长度的有限域枚举) · [模式、页表层和 TLB](translate-stats.md#1-调用树和静态上界)

## 3. 已有 SMT 数据能量出多少

同一冻结二进制 `9971520e`（基于 `adfd96bc`），原 IR、全符号前态、PMP 64/可写 32、本机 T32、官方 Z3 5.4，取 `incremental` 一侧。有限域、延后出口、延后作用域、见证求值均开，调用传递效应延后检查关。每行取该次运行末次信号快照；四行是独立窗口。累计秒为已返回原生 check 的跨线程墙钟之和。枚举列按 `calls/completed/structural_candidates/model_candidates` 排列。 [逐窗总表](raw/on-demand-retest-20261119/comparison.json) · [配置](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/performance.toml)

| 窗口 | 全部 check / 累计秒 | PMA 中位秒（样本） | PMP 中位毫秒（样本） | 枚举四项 | 函数内 check / 占比 | @13 结束 | 日志 |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| LOAD 120 s | 791 / 439.97 | —（0） | 29.97（192） | 0/0/0/0 | 0 / 0% | 0 | [原始日志](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/load-120-incremental/raw.log) |
| LOAD 300 s | 795 / 509.55 | —（0） | 29.72（192） | 0/0/0/0 | 0 / 0% | 0 | [原始日志](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/load-300-incremental/raw.log) |
| LOAD 600 s | 1,586 / 11,538.79 | 39.67（44） | 21.64（206） | 5/5/0/5 | 5 / 0.32% | 0 | [原始日志](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/load-600-incremental/raw.log) |
| STORE 120 s | 819 / 255.71 | —（0） | 28.19（192） | 8/8/0/8 | 8 / 0.98% | 3 次 state_effect | [原始日志](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/store-120-incremental/raw.log) |

这两组非零读数折合 **每个模型候选 1.0 次函数内原生 check**。结构候选的分母为 0。全指令的因果放大倍数需要“同一入口、同一可达域，有／无候选汇合的全部查询”两侧数据，此处缺少对照。也不能把 PMA 的 39.67 秒中位数乘以 5 来估枚举耗时。按原脚本的 `probe_query_event` 逐项核对，四窗的原生 check 记录均无可用的 `query` 归属字段，表中只有数量可对应；PMA/PMP 是源位置或函数分类。[提取口径](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/analyse.py)

**读计数的边界。** `calls` 是进入 `fork_symbolic_value` 的次数，`completed` 在离开时累加，`structural_candidates` 仅在准备实际拆分首值时加一，空域、单值和部分单侧返回不会增加它。它量不到域长 N 或组合数 M。当前 `solver_checks` 在函数退出时读取线程路径计数差；局部重试可嵌套，路径统计又可随回滚恢复。新头上相邻与嵌套调用要区分，用独立原生事件算独占值。函数外的唯一性、后续 PMA/PMP、出口认证与导出也有各自的成本。[计数位置](../../../../../isla/isla-lib/src/executor/symbolic_length.rs#L20) · [路径计数](../../../../../isla/isla-lib/src/smt/z3_timeout.rs#L123)

**真正的早期带 SMT 开／关对照。** 11 月 18 日旧实现，T32、120 秒，原默认 IR 的末次快照 7 中，`translateAddr@13` 关闭侧 5 次、开启侧 4 次结束，全是 `state_effect`，成功均为 0。还原 IR 同号快照两侧均无该站结束行。两种 IR 的四窗枚举调用全为 0，总 check 分别为 1,210→1,237（1.022 倍）、1,265→1,243（0.983 倍）。这是运行窗口的总数比；既没有测到一次指令候选的放大，也不能跨 IR 对齐 PC 推断含义。新版五项修复共同启用时，仍缺命中同一消费者、到达同一出口的带 SMT 配对。 [开关与版本](result.md#原简报-load-对照) · [默认关](raw/finite-domain-20261118/finite_domain_20261118_default_smt_120_off/raw.log) · [默认开](raw/finite-domain-20261118/finite_domain_20261118_default_smt_120_on/raw.log) · [还原关](raw/finite-domain-20261118/finite_domain_20261118_restored_smt_120_off/raw.log) · [还原开](raw/finite-domain-20261118/finite_domain_20261118_restored_smt_120_on/raw.log)

### 哪些成本已在无 SMT 时出现

| 无 SMT 版本与窗口 | calls / completed | structural / model | 枚举 check | 日志 |
| --- | ---: | ---: | ---: | --- |
| 长跑第三轮 `4e0ad168` LOAD 最后信号 | 7,348 / 7,321 | 4,478 / 0 | 0 | [LOAD](../../../../../.worktree/isla-nosmt-long3-20261119/artifacts/load/raw.log) |
| 同轮 STORE 最终 | 1,192 / 1,192 | 648 / 0 | 0 | [STORE](../../../../../.worktree/isla-nosmt-long3-20261119/artifacts/store/raw.log) |
| 读宽修复基线 LOAD / STORE 各 120 s | 1,591 / 1,581；1,622 / 1,613 | 798 / 0；906 / 0 | 各 0 | [LOAD](../../../../../.worktree/isla-read-size-20261119/artifacts/baseline/probe-120/raw.log) · [STORE](../../../../../.worktree/isla-read-size-20261119/artifacts/baseline/store-120/raw.log) |
| 读宽修复后 LOAD 120 / 300 s | 374 / 372；444 / 444 | 180 / 0；216 / 0 | 各 0 | [120 秒](../../../../../.worktree/isla-read-size-20261119/artifacts/final/probe-120/raw.log) · [300 秒](../../../../../.worktree/isla-read-size-20261119/artifacts/final/probe-300/raw.log) |
| 读宽修复后 STORE 120 s | 96 / 96 | 60 / 0 | 0 | [STORE](../../../../../.worktree/isla-read-size-20261119/artifacts/final/store-120/raw.log) |

- **越过旧错误会增加本窗执行深度。** 无 SMT 修复切片前后，原 IR LOAD 120 秒的 `@13` 根成功均为 6，部分随后以 `smt_error` 收尾的根从 699 步推进至 44,156 步。读宽修复前后，LOAD 120 秒 `@13` 的“结束/成功/在途”为 27/6/9→6/6/18，STORE 为 16/0/0→0/0/4。LOAD 峰值 RSS 由 2.86 增至 5.20 GiB，后续在途位置转向页表片段汇合。修复前早退的一方工作量较小。 [端点前后](result.md#切片端点的有限域组合枚举) · [读宽前后](result.md#访存请求长度的有限域枚举)
- **少一个后继帧可能省掉一整次页表检查。** `translate-stats` 的无 SMT 300 秒窗中，`@13` 有 12 次成功、各交付 1 帧，另有 46 次操作数重试。16 个 `@102` 仍在途；50 个已结束 `pmpCheck@76` 各交付 1 帧，一种完整形状仍有 41,104 步、1,452 次双侧可继续分支。旧无 SMT 审计快照 366 的根拒绝中，`retry_operand` 223 次、27,398 线程秒，`union_payload` 166 次、22,611 秒，`smt_error` 30 次、9,703 秒，`state_effect` 400 次仅 3.71 秒，其中 201 次在 `@13`。首项全在 CLINT。根计时含子工作，不能把这些秒数相加当作新版节省的求解时间。 [翻译逐实例](translate-stats.md#实例分叉和前沿) · [拒绝分布](merge-principle-audit.md#按根尝试实际耗时排序)
- **表达式和状态有可量到的 CPU 成本。** 同为 42,705 步的 PMP 无 SMT 相邻细分复测，有限域判定平均每调用 0.59→0.27 线程 CPU 秒（7.42%→3.33%），Z3 表达式化简 2.09→1.98 秒（26.30%→24.58%），位向量改写 0.72→0.63 秒，最终每次仍约 12,600 次化简、区域 SMT 查询 0。状态汇合和写时复制在候选侧各约 16%。这是整次 PMP 的优化前后分账，不能作为 SMT 候选专属占比。前缀索引专项夹具把两侧重建索引所计的事件访问从 518 降为 0、候选搜索从 2 降为 1；真实 600 秒候选仍有 15 个 `@13` 在途，未完成，RSS 基线/候选 5.40/4.55 GiB。既验证了省掉哪次扫描，也保留了并发负载、推进深度造成的不确定性。 [PMP 分账](pmpcheck-cost.md#细分独占-cpu) · [前缀复用](result.md#全符号-load-的有限域前缀复用)

## 4. 开 SMT 后新增的风险

1. **原生作用域会把时间花在 check 之外。** 每个通过入口的臂先绑定守卫 AST，普通事务做一次原生 push 并断言守卫，提交或撤销时 pop。事务中的断言缓冲；嵌套提交时给新增效果加守卫，最外层提交发布。保存点和共享检查点避免每臂复制一个 Z3 Context。增量 solver 可复用相同前缀的内部化和部分学习结果，变化的后缀和弹出的作用域会限制复用，具体保留的学习子句数未测。历史 STORE 循环栈中约 73.2% 的样本经过 push 到内部化/位爆破，约 9.2% 经过 pop；这是循环诊断，不能移作有限域臂百分比。只有**当前确实延后区域查询**且启用 `lazy_z3_scope` 才以保存的 AST 代替该臂的原生栈操作；单独开启开关或进入顶层具体消费者并不保证满足条件。 [事务](../../../../../isla/isla-lib/src/smt/transaction.rs#L105) · [循环采样](raw/per-round-cost-20261117/roundcost-20261117-store-on-30s-r1-loop-hotspots.txt)
2. **实际查询仍需完整前提。** 小查询通常走主 solver，将缓冲条件作为假设；默认 tactic、事务内、满足快照选择条件且不在显式增量查询范围时，可复用同 Context 的辅助 `region_query`。它组装已发布、缓冲、活动臂及目标，比较共同前缀；设完整前提有 K 项，比较、收集量级 O(K)，变化的后缀按项 push/assert，多余层 pop。固化基础失配要重建，最外层事务结束释放辅助 solver。独立快照路径还可能全量装配。前缀长且相邻查询差异大时，N 次可重复 O(N·K) 项装配，以及各自的求解；见证命中则可跳过原生调用。这解释了同样候选数可能有很不同的延迟。 [查询资源选择](../../../../../isla/isla-lib/src/smt/query.rs#L99) · [完整前缀](../../../../../isla/isla-lib/src/smt/query.rs#L709)
3. **出口帧少，公式仍可能变大。** 同值叶的到达条件会成为多个守卫的析取；同 sort 的不同值进入 ITE，异宽值保留守卫选择链，读事件也可能合并守卫。同一个值可以由 N 个互异条件到达，单是覆盖条件即可含 O(N) 个项。反复克隆路径条件、折叠已很深的选择链、逐字段合并，Rust 表式遍历或复制可超线性；Z3 的共享 DAG 可减少重复节点。增加 AST 节点、深度或位宽有机会拉高后续 check 的内部化、位爆破和搜索成本，日志没有测到“每多一项增加多少秒”。`DefineConst` 在登记或重放时翻译并冻结当时的绑定；待化简绑定在第一次取 AST 时化简、缓存，仅读 sort/位宽可跳过。每个新守卫、重放到新 solver 的定义仍付翻译成本。 [异宽值](../../../../../isla/isla-lib/src/primop_util/guarded_bits.rs) · [读取守卫](../../../../../isla/isla-lib/src/executor/region_engine.rs#L1017) · [按需化简](../../../../../isla/isla-lib/src/smt/const_binding.rs)
4. **位向量改写可增可减。** 缺省的 `data-ite-eq`、`mask-and`、`sign-bound` 在翻译时做等价变换，不发 SAT 查询。它们可缩短等式或暴露恒假守卫，也可能为数据 ITE 相等生成新的条件结构。原定义里的有限输入锚点可能从化简后的 AST 消失，识别器会沿原定义重新投影。重复候选和重放都可能再触发翻译，已缓存的绑定则可复用。要以相同消费者和前提对照命中数、唯一节点、化简时间和 check 耗时。 [改写](../../../../../isla/isla-lib/src/smt/rewrite.rs#L108) · [原定义投影](../../../../../isla/isla-lib/src/smt/finite_domain.rs#L333)
5. **带 SMT 的超时会改变产物的完整性。** 无 SMT 可以带着守卫和未认证前提推进，可用的有限上界还能让原来早停的点继续。SMT 可以更早剪掉不可行候选，也可能在余量检查、模型求值或后来认证同一守卫时遇到昂贵查询。探索采用丢弃策略时，真实求解超时或相应 Unknown 错误丢弃当前候选/路径并记位置和用途，其他臂可继续；有丢弃时正常收尾码 0/1 转 66。延后返回未决、区域拒绝后重放、外限 124/信号退出、`smt_error` 汇总标签各有自己的含义。无 SMT 的未认证终态和两输入 judge 有限签收都不能排除 SMT 长跑变慢或丢路径。 [丢弃记录](../../../../../isla/isla-lib/src/executor/stats/solver_failures.rs#L64) · [退出码](../../../../../isla/src/isarch/solve_summary.rs#L106)

## 5. 给 smt-long 的测量与优化顺序

**先用长跑现成字段找发生在哪一侧。** 按 LOAD/STORE 分开取相邻 15 分钟快照差，记录 `enum_calls/completed/z3_checks/structural_candidates/model_candidates`、全部 `z3_checks/z3_seconds`、p50/p95/max、超时和丢弃位置、活动任务/上下文、RSS、`@13` 的结束原因与在途阶段、已认证终态、退出码、完整 DAG 状态。记录采样年龄、未退出枚举调用、逐查询日志是否截断。现有长跑采集器对非零 `enum_z3_checks` 的 `enum_z3_seconds` 留空；应按未知报告，不能填全局均值。还原 IR 的长跑与原 IR 的短窗分别报告；语义对照固定相同 IR、前态和读写守卫。 [长跑配方](brief-smt-long.md) · [采集字段与缺值处理](../../../../../.worktree/isla-smt-long-20261119/artifacts/run-long.py)

**可在仓库根目录直接复算旧日志的枚举列。** 同一文件内各行是累计快照，只取最后一行。分母取同窗口 `comparison.json` 的 `z3_check.count`。

```sh
for run in load-120 load-300 load-600 store-120; do
    echo "$run"
    rg '"kind":"symbolic_value_enumeration_summary"' \
        ".worktree/isla-on-demand-retest-20261119/artifacts/${run}-incremental/raw.log" | tail -1
done
```

**若长跑命中消费者，以下短探针能把缺失的因果数据补齐。** 使用独立诊断构建，保留长跑原配置，按其已记录 argv 重放同一 LOAD 或 STORE，将程序/外限先设 30/40 秒，再用 120/135 秒，同为 T32、相同官方 Z3、机器与进程负载可比。若这两个窗口均未命中，先选已知会走 4/8 字节 RAM 读、共享切片端点的夹具或相同到达前缀做 SMT 重放，再扩大真实模型窗口。每项按相同消费者的函数、PC、调用及进入时的符号域配对。 [短窗实际参数示例](../../../../../.worktree/isla-read-size-20261119/artifacts/final/probe-120/argv.txt) · [SMT 参数示例](../../../../../.worktree/isla-on-demand-retest-20261119/artifacts/load-120-incremental/argv.txt)

| 计数位置 | 建议增加的字段与判读 |
| --- | --- |
| `finite_domain`、`project_finite_values`、`combined_values`、前缀索引 | 按站点记 Known/Bounded/Unknown、索引构建与命中、P/A/D、独立输入数与每项域长、访问的部分赋值/完整赋值数、去重前后 N、耗用线程 CPU、索引字节。识别未触发、单锚点命中和组合遍历分别计数。 |
| `proven_symbolic_i128`、`fork_symbolic_value`、`feasible`、`close_arm` 与原生 check/model-eval 包装 | 给每次消费和候选臂分配父子 ID，查询带阶段（唯一性、范围、选值、余量、臂入口/关闭、后续执行、出口认证、导出）、task、PC、结果、见证命中/延后/原生、耗时与超时。原生入口/返回各记一次，用进程单调计数与独占最内层 ID 防止嵌套重复、回滚减计及在途漏记。分别汇总模型求值和 SAT 时间。 |
| `start_transaction_with_guard`、提交/回滚、`query_solver`、`from_checkpoint` | 记录 native/lazy 作用域数与 CPU、重放事件/断言/定义数、辅助 solver 新建/复用次数、共同前缀与变更后缀长度、建查询与原生 check 各自耗时。固定采样点记录目标及完整公式的唯一 AST 节点、OR/ITE 深度和位宽；避免每个臂递归打印整棵公式。 |
| `concrete_consumer`、`finish_arrivals`、终态和导出入口 | 统计尝试/被剪/实际执行的臂、指令执行步数、到达片段和交付组数、普通任务重放、错误叶、同一翻译调用重复的 PTE/PMP 次数。按消费者后继至同一公共出口的全部原生查询计工作量；独立记录终态枚举与认证。 |

配对先保持 `finite_domain_enumeration=true`，仅切换 `[execution_limits.path_merge].merge_concrete_values`，测局部汇合和普通调度的差别。再在具体值合并关闭的同一配方切换常驻有限域，测结构识别与模型枚举；两开关均开侧作为当前行为。只关有限域、仍开具体值合并的一侧另标“局部临时索引”。若要只隔离 `fd-prefix` 或端点算术，用对应父提交与修复提交、显式固定相同配置，或者对同一前缀重放相同算法输入。分别报告每个实际候选的直接 check/秒、每次到达的全部 check/秒、后继到同一出口的查询比、公式大小分布、逐输入守卫/读事件/返回值一致性。有一侧提前拒绝、丢弃或没有到达时，报告差异位置，倍率留空。

**缓解顺序（均保留全部可行取值）。**

1. 若 M、A 或余量重试主导，先复用已建的算术图、有限上界和对同一父前缀的投影；按共享输入与消费者真正需要的量（例如切片宽度）惰性展开。可将剩余候选作为共享序列或集合视图附在重试上，保留原等式/补集和活动前提。缓存键须涵盖绑定、前缀与活动守卫的变化；保存点回滚、重绑、重放须恢复或失效。不可将父前缀的可行性证明直接用于收窄后的子前缀。
2. 若入口查询主导，先复用同一完整前缀上已有的判定或见证，避免 Bounded 外层预检与臂入口重复。需要批量判定时，可先查询一组候选的析取；若整组 Unsat 则全部排除，有见证时只认证该见证覆盖的候选，余项继续拆分或验证。全部可行时仍可能逐叶求证。若作用域装配主导，优先复用共同查询前缀、延迟未使用的原生作用域，保持断言和失败叶完整。
3. 若后继公式或状态汇合主导，先共享相同守卫子式，对同值条件去重、平衡析取/选择树，复用已化简的绑定；直接支持守卫选择的操作继续延后具体化。用 N→G 的实测帧数和后继 check 的长尾核对收益。位向量改写、前缀固化只在同前缀窗口逐项对照。常数级的索引追加、已有选择查表和单个共享引用复制可保留；已有无 SMT 分账表明，优先测的是重复化简、状态复制与真实查询。

验收时，两条指令各自给出完整性、求解器丢弃数、前述阶段的查询归属及 CPU/RSS。只有在同一语义出口比较过工作量，才能把“增加了探索覆盖”和“每个相同候选变贵”各自量出来。
