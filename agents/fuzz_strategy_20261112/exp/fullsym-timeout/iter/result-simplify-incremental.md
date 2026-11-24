# LOAD 的 Z3 化简与代入能否增量

**两个原生 API 都会为每次调用重新开始。** `Z3_simplify` 每次构造一个理论改写器，`Z3_substitute` 每次构造一个安全代入器。复用同一个 Z3 Context 会共享仍存活的等结构 AST，改写结果表随各次调用结束而释放。Isla 在断言前缀和部分改写上已经做了增量。剩余的大式工作集中在不同候选共享的子图，以及若干入口重复处理已见过的 AST。 [Z3 化简入口][z3-simplify] · [Z3 代入入口][z3-substitute] · [Isla 前缀][prefix] · [Isla 改写表][rewrites]

**LOAD 长根里优先复用子图。** `Rewrites::narrow` 的 52,588 次代入中，90.25% 复用了同一根 AST，完整代入键在测量窗口内重复 0 次。相邻代入输入平均 17,975 个节点，只有 2.10% 的节点在前一输入里没有出现。分支排除的 46,524 次代入中，完整键重复 12.97%，相邻输入新节点占 0.37%。这两处都还有大片稳定子图。 [长窗逐点计数][long-sites]

**化简的重复分两种。** 长根里的 `Rewrites::simplified` 有 41,326 次原生化简，78.84% 的输入曾是窗口内一次原生化简的输出，按该站点原输入统计的重复是 0 次。单锚点投影化简也没有观察到整根重复，平均仍要送入约 1.7 万节点。前者适合先检查上一步的结果能否直接复用，后者更依赖局部处理。 [长窗逐点计数][long-sites]

## Z3 5.4.0 的实际行为

| 接口或机制 | 源码结论 |
| --- | --- |
| `Z3_simplify`、`Z3_simplify_ex` | 走同一个 `simplify`，参数分别为空和显式传入。在同一个 AST manager 上每次新建栈上 `th_rewriter`，并登记超时及中断。返回时 Context 暂时保存结果 AST，改写器析构释放中间缓存。再次传入仍存活的等结构 AST 即使指针和结果都相同，仍会做一次化简。 [API][z3-simplify] · [构造与析构][z3-th] · [缓存析构][z3-cache] |
| 内部 `th_rewriter` | 普通完成后的下一次调用可以沿用同一对象的顶层子式缓存。`operator()` 在前一次留下未收尾的帧或子作用域时清理。`reset()`、`cleanup()`、`set_substitution()` 都会丢弃改写缓存。默认只缓存引用数大于 1 的非根复合表达式，`cache_all=true` 扩到非共享复合子式，仍排除根。`max_steps` 等限制改变单次工作预算。公共 AST 化简 API 没有跨调用缓存开关或可重用改写器句柄。 [访问顺序][z3-visit] · [缓存条件][z3-cache-policy] · [调用与清理][z3-rw-loop] · [参数][z3-params] · [切换代入][z3-set-subst] |
| `Z3_substitute` | 先逐对验 sort，把数组插到本次的 `expr_safe_replace`。其 `m_cache` 预装替换对，按输入节点存结果，命中替换就停在该节点，未改的应用节点直接返回原节点。当前实现在遍历其余各子树时仍需访问它们。内部对象可在映射固定时改写多份表达式，`insert`、变动映射的 `pop_scope`、`reset` 都清表，累计引用超过 (2^{20}) 也清表。C API 每次创建并销毁该对象。只要调用方提供多个替换对，一次调用就能同时代入。 [API][z3-substitute] · [代入器][z3-safe] · [内部清表条件][z3-safe-reset] |
| `expr_substitution`／`expr_replacer` | 当前提交的 `Z3_substitute` 直接走 `expr_safe_replace`。另一路内部实现中，`expr_substitution` 持有替换映射及可选证明、依赖的引用，生命周期随所有者；遍历缓存属于 replacer 的 rewriter。替换映射更换时 `default_expr_replacer` 调 `cleanup()`，有依赖要归账时再 `reset()`。`th_rewriter` 适配器也在设置代入映射时清缓存。 [映射与引用][z3-substitution-map] · [replacer][z3-replacer] · [理论改写器适配][z3-set-subst] |
| `Z3_substitute_vars` | 每次构造 `var_subst(m, false)`，针对 de Bruijn 索引，不能直接替换 Isla 使用的具名常量或任意 AST 锚点。对闭合式或空向量可直接返回，对简单应用只改直接参数；含量词走安全代入器，其他情况清空 reducer 后装入新绑定。 [API][z3-sub-vars] · [快路径][z3-var-subst] |
| `Z3_substitute_funs` | 键是函数声明，替换体可引用应用实参。每次建立局部 `rep`、`cache`、`trail` 和 `var_subst`，以改写后的实参实例化替换体。同一声明的所有应用都会被命中，表达式锚点的匹配范围可能小得多。 [API][z3-sub-funs] |
| Solver 级增量 | `Z3_mk_simplifier("simplify")` 加到尚无断言的 solver，`push` 或 `check` 通过 `flush` 推进待处理断言游标 `qhead`，`pop` 恢复作用域。`rewriter_simplifier` 持有一个内部 rewriter。这个接口面向断言、假设和模型转换，AST 投影调用方需要直接拿到残余表达式及结构判定，solver 接口无法按该契约替换。 [API][z3-solver-add] · [断言游标][z3-solver-flush] · [作用域][z3-solver-scope] · [simplifier][z3-solver-rw] |
| AST 共享与构造 | `ast_manager::register_node_core` 会复用同一 manager 内仍存活的等结构节点。最后一个引用释放后指针可以重用，表达式 ID 也会回收。`Z3_mk_bvadd`、`Z3_mk_eq` 和 `Z3_mk_ite` 都走普通节点构造，常规二元 BV 运算的折叠在理论改写器里。C 探针确认 `bvadd(1,2)`、`(= 1 1)`、`ite(true,1,2)` 构造后仍为表达式，显式化简才得到 3、true、1。 [共用节点][z3-intern] · [ID 回收][z3-delete] · [BV 构造][z3-bvapi] · [布尔构造][z3-mk] · [BV 化简][z3-bvrw] · [C 结果][c-log] |
| 常量快路径 | 已是布尔或 BV 常量时可先读 `Z3_get_bool_value` 或 `Z3_is_numeral_ast`／`Z3_get_numeral_uint64`。这些 getter 只读已存在的常量。`Z3_get_numeral_uint64` 不能读超过 64 位可表示范围的值，宽 BV 可一次读取 numeral 的二进制串或十进制串，再按原位宽补零和恢复低位在前的顺序。C 探针核实了 128 位的 `2^64`。 [布尔 getter][z3-simplify] · [数值 getter][z3-numeral] · [64 位 getter][z3-u64] · [C 结果][c-log] |

C 探针还核实了同时代入与顺序代入的差别。对 `bvadd(x,y)` 一次应用 `[x→y, y→z]` 得 `bvadd(y,z)`，顺序应用则得 `bvadd(z,z)`。同一源重复出现时第一个替换生效。重建或调整缓存键须保留这些语义。 [源码][z3-safe] · [C 探针源码][c-src] · [C 结果][c-log]

## Isla 已经复用什么

下列生产源码行号以 Isla `f3f3da2e905d2529d7a101bb64b5a0ef76cea9b0` 为准。计数产物中的行号包含临时探针增量。

| 位置 | 每次推进的实际工作 |
| --- | --- |
| `smt.rs:1369`、`smt/finite_domain.rs:308` | `Ast::simplify`、`substitute_many` 直接把 AST 引用交给本 Context 内的 Z3，没有本地结果表或字符串转换。default tactic 走 `Z3_simplify`。另一支每次分配参数对象，值固定为三个 BV 开关 true。复用该对象可省参数设置，无法保留 rewriter。主推演线程按任务创建 Context、按检查点重放。任务内这几个热点复用原 Context。入口重放可以在新 Context 再做定义及首次取值，这与 API 自身的缓存生命周期是两个独立开销。 [包装][smt-simplify] · [代入][fd-substitute] · [任务入口][tasks] · [检查点][checkpoint] |
| `smt/finite_domain/rewrites.rs:151–188` `Rewrites::narrow` | 按原断言 AST 和有序的实际替换对查两代缓存。未命中先用 `ground::AstEvaluator`，仍无法直接判定才一次原生代入全部相关锚点，再做结构布尔判定。联合组合先按依赖掩码筛掉与断言无关的替换对，原生回退路径仍遍历整个相关式。`changed/unchanged` 在化简前判断，影响见证复用。 [联合改写][rewrites] · [联合枚举][combined] · [直接求值][ground] |
| `smt/finite_domain/prefix_index.rs:530–587` `excludes_branch_candidate` | 断言与臂条件按新增后缀翻译。每个锚点只给新断言补依赖；每个值保存已排除或已检查相关断言数。每对剩余相关断言和值先试直接求值，未判定才走原生单对代入和化简。切换守卫、撤回后缀会刷新相应候选事实。各候选间缺纯代入的子图重建表。 [增量索引][prefix] · [排除][exclude] · [失效][invalidate] |
| `smt/finite_domain/rewrites.rs:194–210` `Rewrites::simplified` | 两代缓存按输入 AST 保存真值和残余，单锚点投影还保存独立断言的结果。`combined_values` 先取得 `narrow` 的残余，必要时以原始定义投影得到另外一个 AST，再送进这张化简表。上一步产出的残余如果作为新键缺席，仍会到原生化简。 [化简表][rewrites-simplified] · [联合后续][combined] · [独立断言][fd-project] |
| `smt/finite_domain/projection.rs:72–137` `AnchorProjection::project_assertion` | 已按锚点依赖只重建受影响节点。同一个候选在多个断言间共享重建表，`Rewrites::single` 保存锚点、值、根对应的结果。失败的结构布尔判定会对残余调用通用化简，缺跨候选的化简子图复用。能复用的是给定候选的纯改写和未受影响的子图。 [投影与重建][projection] · [投影结果表][rewrites] |
| `smt/no_smt.rs:148–157` `Ast::structural_bool` | 先试结构比较，随后原地替换当前包装对象为化简结果，再读布尔常量或重新做结构比较。包装对象自身无结果表，其他持有同一输入的 AST 引用不会被更新。外侧的 `Solver::structural_bool` 还可能进入有限域，它使用当前路径约束。 [布尔求值][structural] · [外层入口][solver-bool] |
| `smt.rs:3028,3347`，`smt/const_binding.rs:19`，`smt/finite_domain.rs:576–650` | 定义创建时冻结已翻译操作数。第一次取值才化简，随后复用该绑定的已化简 AST。有限域投影另从需求符号出发走原始定义 DAG，`projected` 给一个候选保存成功和失败结果；不同候选重建该表。联合枚举的依赖掩码和原始定义依赖遍历按查询重建。选择图开关打开可跨查询保留部分图和输出，仍未给 Z3 改写器带来跨调用缓存。 [定义绑定][binding] · [定义投影][fd-definitions] · [选择图][choice-graph] · [联合依赖][assertion-inputs] |
| `smt/rewrite.rs:140–219`，`smt/dependencies.rs:4–39` | 局部 BV 改写只分析新构造节点。对数据 ITE 相等式的展开沿用一次调用内的 AST 对缓存。检查点的依赖切片逆扫迹段，保留所有断言及需要的定义，供辅助求解器重放。两者都与有限域里的原生代入缓存独立。 [局部改写][rust-rewrite] · [辅助依赖切片][rust-dependencies] |

任务内常规翻译复用已取值的定义，前缀追加只翻译新增断言。给新候选投影时会重新沿需求定义遍历。新任务重放则构造新绑定和新 Context。调查期间以 `ee7db87e` 为代表的新 P-G 代码已能在其臂线程增量重放公共前缀，两个原生改写入口及本轮的热点结果表仍使用同样的方式。 [绑定][binding] · [前缀][prefix] · [候选投影][fd-definitions] · [任务入口][tasks] · [P-G 合并记录](result-pg-merge.md)

## LOAD 原生调用计数

短窗记录 474,387 次原生调用。长窗记录 4,699,414 次，其中第一条目标根开始前已输出 3,107,176 次，七个 `vmem_read_addr@149` 根内 602,872 次。根内包含 501,669 次 `Z3_simplify` 和 101,203 次 `Z3_substitute`。两场 `Z3_simplify_ex` 都是 0 次。全量表按原生 API 及文件、行号列出短窗 27 个、长窗 35 个调用位置。 [短窗计数][short-sites] · [长窗计数][long-sites] · [逐根汇总][long-summary]

表中的“根／键重复”分别按根 AST 和完整调用键计。化简的完整键与根在本次运行中等价。代入的完整键还含有序的源／目标 AST 对。“节点／新”是抽样的平均唯一节点数及相对同一调用点前一次输入的新节点比例。短窗和未入根阶段的完整规模见各自表。 [计数定义](#测量口径与复算)

| 调用位置与 API | 45 秒调用数 | 长窗入根前调用数 | 长根调用数 | 长根根／键重复 | 长根节点／新（样本对数） |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Rewrites::narrow` 代入，`rewrites.rs:171` | 3,026 | 102,370 | 52,588 | 90.25%／0% | 17,975／2.10%（413） |
| `Rewrites::narrow` 化简，`rewrites.rs:174` | 3,026 | 102,370 | 52,588 | 0%／0% | 17,956／2.15%（413） |
| `excludes_branch_candidate` 代入，`prefix_index.rs:580` | 696 | 4,487 | 46,524 | 19.07%／12.97% | 10,117／0.37%（363） |
| `excludes_branch_candidate` 化简，`prefix_index.rs:581` | 696 | 4,487 | 46,524 | 13.00%／13.00% | 10,016／0.40%（363） |
| `Rewrites::simplified` 化简，`rewrites.rs:205` | 10,834 | 135,991 | 41,326 | 0%／0% | 15,153／2.55%（323） |
| `AnchorProjection::project_assertion` 化简，`projection.rs:91` | 8,110 | 58,838 | 4,429 | 0%／0% | 17,056／0.27%（32） |
| `Solver::structural_bool` 入口化简，`no_smt.rs:70` | 38,978 | 97,419 | 10,539 | 15.40%／15.40% | 1,213／6.83%（81） |
| 定义投影后的化简，`finite_domain.rs:637` | 83,484 | 304,436 | 13,561 | 65.46%／65.46% | 1,870／6.87%（103） |
| 首次取值的化简，`const_binding.rs:25` | 156,040 | 1,598,095 | 230,121 | 24.96%／24.96% | 1,728／20.65%（1,809） |

- **同一联合候选站点，代入内容在变。** 45 秒窗同根 73.07%、完整键 1.62%。长窗入根前同根 61.88%、完整键 0.07%。长根内平均每次代入 7.26 对，47,460 次命中已见过的根。按整根与映射缓存已能挡掉部分重复请求，当前进入原生 API 的主要复用机会在子图。 [短窗][short-sites] · [长窗][long-sites] · [现有缓存][rewrites]
- **分支候选排除在早期也有整键复用机会。** 长窗入根前 4,487 次代入中，同根 83.15%、完整键 78.47%。进入目标根后，完整键比例跌至 12.97%，仍对应 6,035 次。入口已有的候选进度缓存受守卫及前缀失效约束。这些计数只观察真实穿透缓存的 Z3 调用，无法把重复逐次归因给守卫切换、表换代或不同实例。 [长窗][long-sites] · [候选失效][invalidate]
- **“先前是一个输出”与“相同原调用键”分别计量。** 长根 `Rewrites::simplified` 有 32,580 个输入此前作为某次化简输出出现。入口 `Solver::structural_bool` 对应 10,109／10,539 次。该计数包含其他调用点的输出和未改变的输出，足以定位可核实的二次工作，尚无归因给特定上游或证明该 AST 已到不动点。 `AnchorProjection::project_assertion` 的 32 对样本从 14,836 到 19,897 个节点，同根重复为零，仍几乎总与前一输入共享绝大部分节点。 [长窗][long-sites] · [联合后续][combined]
- **输入随区域推进变大。** 以各目标根首条计数所在五秒桶为起点，分支排除在 0–60 秒的 312 对样本平均 8,961 个代入输入节点，到 120–240 秒的 48 对升为 17,125。联合代入在 60–120、120–240、240–600 秒分段为 17,130、17,811、18,742 个节点，新节点比例为 0.69%、4.08%、0.22%。后窗只包含仍有活动的根，两个早结束的根对后窗无贡献。 [逐窗逐点计数][long-sites] · [逐根汇总][long-summary]

## 可做的增量及正确性边界

1. **先在分支候选排除复用已有稀疏重建。** 在 `prefix_index.rs:577–584` 的直接求值回退处，复用 `projection.rs:98–137` 的受影响节点与同一候选的重建表。表按 Context、锚点 AST、候选值持有原节点和结果引用。稳定前缀上的纯改写可在有界缓存里保留，路径上的“已检查”和“已排除”仍须跟守卫及前缀版本失效。保留原式与代入结果的结构恒等判断，只有代入后恒假才排除候选。量词按现有 Z3 路径处理。依据为源码与长根实验。 [排除][exclude] · [稀疏重建][projection] · [失效][invalidate]
2. **联合候选按子图与局部赋值复用。** 在 `rewrites.rs:151–184` 的原生回退处，从现有断言掩码扩到子式的锚点依赖。能证明子式与选定锚点无关时直接用原 AST。相关子式按同 Context、节点、有效且有序的替换对缓存重建结果，设引用上限。含绑定器的子树保留原生代入。匹配父节点就停止替换其后代，恒等替换也会遮住后代，新引入的 AST 不再被同一替换向量改写。派生锚点的原等式、替换前后结构恒等及后续认证仍必须保留。依据为源码与短窗实验，长根覆盖见计数表。 [联合改写][rewrites] · [原生同时代入][z3-safe] · [联合候选约束][combined]
3. **精确重复的化简先按原输入缓存。** 在 `no_smt.rs:148–157` 记录 `(输入 AST, 有效化简参数)` 对应的结构真值和残余 AST，也可从 `Rewrites::narrow` 直接传递已知真值给下一步。保活键和值，按 Context、参数或证明配置变化隔离。有限超时、步数、中断等未完成结果不能当成规范结果长期缓存。窗口中“先前的输出再被调用”只表示可检查的候选，需证实对该入口等价才能跳过，因为 Z3 也会在父节点汇总、重排、生成并继续改写新子式。依据为源码与原生调用计数。 [布尔判定][structural] · [二次化简][combined] · [父节点改写][z3-visit]
4. **给候选的原始定义 DAG 保留依赖和投影结果。** 在 `finite_domain.rs:576–650` 记录稳定定义标识、依赖的候选值和已投影结果。只在定义标识、符号绑定及相关输入仍相同时复用，已判定为无关的定义也可复用。定义撤回、符号重映射或 Context 变化后，重新确认对应条目。关闭的阶段 3 选择图已经为部分查询做了受版本保护的增量，复用它的失效边界比另建全表更合适。依据为源码，现有探针只计量进入 Z3 的定义投影。 [定义投影][fd-definitions] · [选择图][choice-graph]
5. **把 Z3 已有的快路径用在相应入口。** `finite_bits` 在化简前认出已有 numeral 可省一次原生化简，宽值可借用已有一次读取再解析的方法，替代逐段 extract 后化简。布尔字面量也可先取值。联合代入已使用多对 API，单锚点投影已使用 `Z3_update_term`。Solver 级增量仅适用于断言预处理。依据为源码与 C 探针。 [当前常量入口][fd-substitute] · [现有宽值读取][structural] · [多对代入][rewrites] · [重建][projection] · [C 结果][c-log]

可复用的边界由语义决定。不同 Context 的裸指针、AST ID 和符号绑定不能拿来命中同一个表。作用域新增、撤销或改换守卫后，候选排除、有限域完备性和见证复用都依赖当前前缀。量词的替换还要处理 de Bruijn 深度和量词模式。新映射确实触及以前未求值的节点时，仍需重算对应依赖链和父节点。以上边界允许保留与路径无关的纯改写，不支持把上一查询的结论整块搬过去。 [AST 共享][z3-intern] · [绑定器代入][z3-safe] · [候选失效][invalidate] · [候选认证][combined]

## 测量口径与复算

- 在简报指定的 Isla 工作树 `.worktree/isla-simplify-incr-20261124`，分支 `perf/simplify-incr-20261124` 从当时的 `isarch@f3f3da2e` 检出。2026-11-24 用 release 构建，`CARGO_TARGET_DIR` 置于 `/data1`。两场使用冻结 `load2h-defchain/rv64d.ir` 和原样 `scenario-B-retry.toml`。IR 沿用 Sail `446fb477`、Sail-RISC-V `2edce019` 的来源记录。保留 `default` tactic、逐路径 3600 秒、`panic`／`dead` 的求解和到限策略。线程统一改为 `-T 32`。受测版的候选直接求值默认开，阶段 2、阶段 3 和 P-G 默认关。与历史 T64 CPU 采样的版本及选项有差异，两组数据只用于各自的调用分析。 [冻结来源](result-load-read-length-profile.md#运行与退出) · [构建记录][build] · [实际 argv][long-argv]
- 从官方仓库取 `d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f`，直接检出，只读源码。运行时用 `LD_LIBRARY_PATH` 指向对应的已有共享库，`/proc/<pid>/maps` 确认为该库，C 探针调用 `Z3_get_full_version` 返回 `5.4.0.0 d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f Nightly-2-gd6c9b4f`。 [构建记录][build] · [运行设置][long-settings] · [运行采样][long-monitor] · [C 结果][c-log]
- 短窗程序上限 45 秒、外限 65 秒，45.80 秒正常由探针发送 SIGTERM，子进程退出码 −15。历史缓存保存终态，`--path-cache-read` 跳过探索，无法恢复目标根进入时的执行帧，故接着从 IR 跑长窗。4090 的调度 worker 报被另一控制器占用。本机长窗把探针限制在逻辑 CPU 0–31，`nice -n 5`，和其他任务共享主机，未达到整机独占。程序上限 1200 秒、外限 1220 秒，首根在 404.4 秒前后观测到，七个根的入场落在 404.4–900.9 秒。前两根各约 134 秒后汇合，其余五根在途。三个热点文件均有至少 30 对样本后于 950.13 秒提前停止，子进程退出 −15。长窗峰值 RSS 8.80 GiB，累计 CPU 6,382 秒。起止 uptime 的一分钟 load average 为 27.25 和 32.98，过程中采样最高 91.68。两个探针子进程均已回收。 [缓存读回源码][cache-read] · [短窗退出][short-exit] · [长窗退出][long-exit] · [运行采样][long-monitor] · [起止 uptime][uptime-before] [结束][uptime-after]
- 计数放在对 Z3 的真实调用之前。用 `#[track_caller]` 把布尔与单对代入包装的调用追到上游源码行。原生调用数覆盖已输出的批次，Rust 直接求值、已命中的 Isla 缓存和本地结构判断走完的调用不计。统计窗口以 Context 和诊断根为界，保活输入、替换项和化简输出，引用集合到 2,048 个节点后换窗。根和完整键重复率是窗口内的下界，避免已释放指针或 Z3 回收的 ID 被误识别。按五秒桶或 8,192 次调用输出一批，进程收到 SIGTERM 时各活跃 Context 最后一批可能缺失。长窗 1,314 批、短窗 175 批均可解析。 [计数实现][probe] · [聚合程序][summarize] · [逐根汇总][long-summary]
- 每个站点在同一 Context、诊断根内每 127 次选一对相邻输入，去重遍历应用 AST 的子图。新节点占比为 `sum(|DAG(本次) − DAG(上次)|) / sum(|DAG(本次)|)`，其中 `DAG` 由仍存活的节点指针组成。量词或超过 32,768 节点的样本跳过，本次两场跳过数均为零。该比例表示输入结构的变化，不能直接当成原生访问数、待重建祖先数或可节省 CPU 比例。加引用可能影响 Z3 根据引用数选择的单次化简缓存，以及内存和推进节奏。本轮只用于诊断，高峰负载时序和未采到的后段 RAM 读长仍需结合对应版本的独立证据。 [抽样实现][probe] · [Z3 缓存条件][z3-cache-policy] · [历史后段定位](result-load-read-length-profile.md)

在探针工作树中可按记录复算。构建时使用该环境中可写的 `/data1` Cargo target 目录，复跑可用新的目录名。

```sh
export CARGO_TARGET_DIR="$PWD/target"
cargo build --locked --release --bin isarch -j 12
export ISLA_PROBE_BIN="$CARGO_TARGET_DIR/release/isarch"
timeout --kill-after=2s 65s nice -n 5 python3 artifacts/run-probe.py repeat-short 45
timeout --kill-after=2s 1220s taskset -c 0-31 nice -n 5 python3 artifacts/run-probe.py repeat-long 1200
python3 artifacts/summarize.py artifacts/short-45 artifacts/long-1200
```

C 探针也可用指定安装前缀里的头文件和库重跑。

```sh
z3_prefix="$HOME/.local/opt/z3-official-d6c9b4fbb"
/usr/bin/gcc -std=c11 -Wall -Wextra -Werror -I"$z3_prefix/include" -L"$z3_prefix/lib" \
  -Wl,-rpath,"$z3_prefix/lib" artifacts/z3-api-probe.c -lz3 -lm -o artifacts/z3-api-probe
artifacts/z3-api-probe
```

临时源码、记录和构建参数保留在独立工作树。本轮未执行 Git 提交。并行的主仓提交 `31d6f20a` 已带入报告草稿，完整报告及其索引更新保留在工作区。

[z3-simplify]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_ast.cpp#L810-L862
[z3-th]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/th_rewriter.cpp#L1072-L1123
[z3-cache]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/rewriter.cpp#L25-L45
[z3-cache-policy]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/rewriter.h#L75-L79
[z3-visit]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/rewriter_def.h#L143-L205
[z3-rw-loop]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/rewriter_def.h#L851-L873
[z3-params]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/params/rewriter_params.hpp#L18-L31
[z3-set-subst]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/th_rewriter.cpp#L1167-L1179
[z3-substitute]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_ast.cpp#L924-L959
[z3-safe]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/expr_safe_replace.cpp#L26-L190
[z3-safe-reset]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/expr_safe_replace.cpp#L190-L225
[z3-substitution-map]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/expr_substitution.cpp#L36-L145
[z3-replacer]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/expr_replacer.cpp#L38-L121
[z3-sub-vars]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_ast.cpp#L1046-L1064
[z3-var-subst]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/var_subst.cpp#L23-L87
[z3-sub-funs]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_ast.cpp#L961-L1044
[z3-solver-add]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_solver.cpp#L281-L315
[z3-solver-flush]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/solver/simplifier_solver.cpp#L163-L194
[z3-solver-scope]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/solver/simplifier_solver.cpp#L271-L290
[z3-solver-rw]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/simplifiers/rewriter_simplifier.h#L26-L57
[z3-intern]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/ast.cpp#L1666-L1698
[z3-delete]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/ast.cpp#L1779-L1801
[z3-bvapi]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_bv.cpp#L38-L66
[z3-mk]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_ast.cpp#L303-L329
[z3-bvrw]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/ast/rewriter/bv_rewriter.cpp#L2487-L2540
[z3-numeral]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_numeral.cpp#L161-L217
[z3-u64]: https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/api_numeral.cpp#L387-L405
[smt-simplify]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt.rs#L1376
[fd-substitute]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain.rs#L301
[tasks]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/executor.rs#L3880
[checkpoint]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt.rs#L3725
[rewrites]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/rewrites.rs#L132
[rewrites-simplified]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/rewrites.rs#L194
[combined]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs#L810
[ground]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/ground.rs#L286
[prefix]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs#L530
[exclude]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs#L551
[invalidate]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs#L274
[fd-project]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain.rs#L741
[projection]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/projection.rs#L72
[structural]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/no_smt.rs#L149
[solver-bool]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/no_smt.rs#L69
[binding]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/const_binding.rs#L19
[fd-definitions]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain.rs#L582
[choice-graph]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs#L611
[assertion-inputs]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs#L480
[rust-rewrite]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/rewrite.rs#L140
[rust-dependencies]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/dependencies.rs#L4
[c-src]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/z3-api-probe.c
[c-log]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/z3-api-probe.log

[short-sites]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/short-45/sites.tsv
[long-sites]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/sites.tsv
[long-summary]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/summary.json
[short-exit]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/short-45/exit.json
[long-exit]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/exit.json
[long-argv]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/argv.json
[long-settings]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/settings.json
[long-monitor]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/monitor.jsonl
[uptime-before]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/uptime-before
[uptime-after]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/long-1200/uptime-after
[build]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/build.log
[probe]: ../../../../../.worktree/isla-simplify-incr-20261124/isla-lib/src/smt/rewrite_probe.rs
[summarize]: ../../../../../.worktree/isla-simplify-incr-20261124/artifacts/summarize.py
[cache-read]: ../../../../../.worktree/isla-simplify-incr-20261124/src/isarch/exec.rs#L1749
