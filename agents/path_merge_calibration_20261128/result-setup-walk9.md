# 后续段译址的表达式遍历

**剩余增长主要来自有限域布尔反证反复展开原定义。** SD 和 LOAD 的每个定义遍历阶段，根次数从约 **400 万**增至 **1,108–1,169 万**，平均每根从 **3.2** 增至 **8.3–8.8** 个节点。后续段访问的定义节点中，**86%–88%** 来自该译址窗开始前已有的符号。两种增长同时存在，最大单根从 60 节点增至 1,398。联合投影还会对同一条普通断言执行多次候选代入。统计到的 0.7% 以下后段源断言节点是直接 `Select`，而 LOAD 三窗始终读初始 RAM `s0`，仍出现同等增长。 [SD 节点计数][sd-summary] · [LOAD 节点计数][load-summary]

**两个最大热点是 `pt_walk@411` 的 `level > 0` 和 `neq_int@1` 的 `level != 0`。** 按 `n=4` 增量，接下来是 `pt_walk@253`、`@24`、`@90`。优先复用源定义的依赖信息，按当前候选的实际赋值剪掉无关定义，再消除无替换时的表达式重建。两项针对同一个 Rust 调用链，候选均只做设计估算。 [SD 排名][sd-rank4] · [LOAD 排名][load-rank4] · [IR 指令][ir]

## 剩余前五

墙钟为各站点独占时间，增量均减去同次运行的共享首窗。每格的两数为 `n=2`／`n=4` 第二段增量，单位秒。按本轮 `n=4` 排序，SD 与 LOAD 的次序相同。前版 translate-growth7 仅测 SD，此栏用它的主测数据。 [本轮 SD][sd-rank4] · [本轮 LOAD][load-rank4] · [前版 SD](result-translate-growth7.md#增量前五)

| 站点及 Sail 表达式 | IR 步数，三窗相同 | 本轮 SD | 本轮 LOAD | prefix-share8 SD | translate-growth7 SD |
| --- | ---: | ---: | ---: | ---: | ---: |
| `pt_walk@411`，`vmem.sail:153`，拼接叶 PPN 前 `level > 0` | 17 | **12.58／16.76** | **13.28／15.83** | 8.76／9.63 | 7.81／8.00 |
| `neq_int@1`，`flow.sail:78`，PTE NAPOT 保留编码的 `level != 0`，调用点为 `vmem_pte.sail:102` | 5 | **6.21／7.77** | **6.45／8.52** | 4.46／4.60 | 3.65／4.34 |
| `pt_walk@253`，`vmem.sail:136`，选叶 PPN 索引宽度的 `sv_width == 32` | 5 | 4.38／5.95 | 4.74／6.89 | 3.25／3.38 | 2.66／2.92 |
| `pt_walk@24`，`vmem.sail:87`，选 VPN 索引宽度的 `sv_width == 32` | 5 | 3.80／4.65 | 4.35／5.42 | 3.23／3.64 | 2.48／2.83 |
| `pt_walk@90`，`vmem.sail:89`，选 PTE 字节数的 `sv_width == 32` | 5 | 3.52／4.57 | 4.10／5.28 | 3.17／3.30 | 2.44／2.73 |

`n=2` 的前三名同表。SD 第四、五为非叶 `level > 0` 的 `pt_walk@534`（+3.96 秒）、`pt_walk@24`，LOAD 第四、五为 `pt_walk@24`、`pt_walk@534`（+4.34 秒）。前版第一、二名 `pmaCheck@9`、`pmpCheck@119` 已按简报排除。前版第四名 `pt_walk@294` 的超级页低位切片仍执行四次，本轮 SD 后段增量约 4／3 毫秒，原来由该处触发的义务前缀工作也受益于共享合取。 [SD 的 n=2 排名][sd-rank2] · [LOAD 的 n=2 排名][load-rank2] · [前版前缀分账](result-translate-growth7.md#定点归因)

## 遍历了多少

以下三数顺序均为共享首段／`n=2` 第二段／`n=4` 第二段。「每根」为被遍历的一条原定义、源断言或活动守卫，节点数含实际重访。定义查输入和重建各遍历一次，所以前两行的定义数、节点数均**每遍单独计**。 [SD 逐站点数据][sd-walk] · [LOAD 逐站点数据][load-walk]

| 遍历入口与对象 | 用例 | 根次数 | 平均节点／根 | 最大节点／根 |
| --- | --- | ---: | ---: | ---: |
| `map_var` 查定义输入或重建定义，每遍 | SD | 4,006,527／11,107,751／11,691,000 | 3.20／8.34／8.80 | 60／1,398／1,398 |
| 同上 | LOAD | 4,007,397／11,078,817／11,677,982 | 3.20／8.33／8.79 | 60／1,398／1,398 |
| `map_var` 尝试代入普通断言 | SD | 11,536／43,111／43,681 | 16.85／31.72／31.03 | 108／111／111 |
| 同上 | LOAD | 11,536／41,431／43,471 | 16.85／32.08／31.04 | 108／111／111 |
| `map_var` 尝试代入活动臂守卫 | 两者 | 1,262／1,462／1,462 | 1.41／3.80／4.37 | 2／35／43 |
| `collect_variables` 查原定义依赖 | SD | 94,223／36,155／36,401 | 4.39／4.18／4.16 | 8／56／56 |
| 同上 | LOAD | 94,223／36,250／36,401 | 4.39／4.17／4.16 | 8／56／56 |
| `collect_variables` 查普通断言直接变量 | SD | 7,740／7,836／8,169 | 12.09／11.81／11.45 | 231／231／231 |
| 同上 | LOAD | 7,740／8,026／8,264 | 12.09／11.61／11.36 | 231／231／231 |

SD 两处定点数据如下。LOAD 的相应值与 SD 接近，完整记录按站点导出。计到的联合反证调用固定为 `pt_walk@411` 10 次、`neq_int@1` 7 次。所有生成了前提集合的证明中，SD 纳入普通断言共 16,013／47,186／48,041 条，计入跨查询重复。LOAD 为 16,013／45,856／47,946 条。 [SD 联合投影前提][sd-prefix] · [LOAD 联合投影前提][load-prefix]

| SD 站点 | 每遍定义根次数 | 每遍定义节点／根 | 普通断言代入次数 | 其中同一证明内重访 |
| --- | ---: | ---: | ---: | ---: |
| `pt_walk@411` | 1,204,885／3,240,598／3,407,218 | 3.20／8.23／8.69 | 3,413／12,362／12,542 | 2,772／9,632／9,770 |
| `neq_int@1` | 692,360／1,725,065／1,802,374 | 3.20／7.61／8.04 | 1,763／5,936／6,020 | 1,261／3,645／3,693 |

- **重复与增长。** 以 SD 的 `pt_walk@411` 为例，10 次证明扫描普通断言累计 2,584／6,134／9,644 条，按活动守卫去掉已知为真的式子后仍纳入 1,825／5,115／5,205 条。同一条纳入的断言可为多个候选反复进入代入。SD 全窗每遍实际访问定义节点 1,283／9,259／10,290 万个，其中历史定义占 2.0%／86.4%／87.8%。LOAD 为 1,283／9,226／10,265 万个，历史占比 2.0%／86.4%／87.8%。SD 每遍按站点重访同一符号号约 343／916／955 万次。全窗两组的定义重建真正替换变量均为 1,105／849／849 次，普通断言的源式代入均为 0 次。原生 AST 上的候选代入仍单独执行。 [SD 节点计数][sd-summary] · [LOAD 节点计数][load-summary] · [候选代入][substitute]
- **守卫和 RAM。** 两组的后段活动守卫遍历均在 6,400 节点以内。定义遍历中直接 `Select` 为 0，SD 每遍的 `Store` 访问为 0／816／408，LOAD 均为 0。普通断言代入包含了逐字节 RAM 读等式，SD 共访问 `Select` 3,704／7,904／7,904 次，LOAD 为 3,704／8,324／8,114 次。SD 每窗五笔 PTE 都读该窗同一版本，依次为 `s0`／`s62175`／`s127523`。LOAD 三窗五笔均为 `s0`。写后 RAM 能添入少量遍历，LOAD 的对照表明它解释不了主要增长。 [顺序 RAM 读等式][ram] · [SD 版本与节点][sd-summary] · [LOAD 版本与节点][load-summary]
- **计时交叉核对。** 细探针整窗 SD 为 38.18／98.50／114.07 秒，LOAD 为 38.47／100.84／123.64 秒，`setup_traverse` 加回细分类后的独占时间为 SD 8.83／45.17／54.73 秒、LOAD 8.30／47.10／56.76 秒。逐根计数与定点计时给后续段增加了工作，共享机负载也会波动。轻探针在相同基点测得的对应遍历时间为 SD 3.86／27.67／28.94 秒、LOAD 4.06／27.34／30.54 秒，两轮各窗原生化简次数逐一相同。 [SD 本轮][sd-summary] · [LOAD 本轮][load-summary] · [轻探针](result-prefix-share8.md#原生化简)

## 候选修法

1. **对两个热点共用的联合投影，缓存定义的直接依赖，按当前候选剪枝。** 在 `smt/finite_domain/arithmetic.rs:989` 用当组实际赋值的符号集合初始化依赖查找，含已赋值的固定守卫。复用 `finite_domain.rs:83` 的原定义依赖判定和 `:724` 已支持的依赖参数。将定义的有序直接变量列表随前缀索引维护。若某个符号的定义闭包和当组赋值集合无交集，现有投影经过该闭包也得不到替换，可以直接记到该组 `projected` 的 `None`。共有的依赖缓存按定义版本作废，并沿用回滚、重绑和守卫包装的边界。保留普通断言和守卫的原生投影、绑定约束、残余合取及出口认证。按轻探针，前两站点后续段合计的遍历增量为 SD **9.94／10.70 秒**，LOAD **9.93／11.95 秒**。若剪掉其中 50%–75%，两站点估计各窗合计省约 **5–9 秒**。共享入口推广到同窗其它同类站点时，对应的整窗估算约 **12–20 秒**。这是按可移除增量设的目标范围。 [候选代入][substitute] · [依赖查找][depends] · [定义投影][project] · [索引回退][cache]
2. **去掉仅为了读取变量的重建，确认有替换才构造新树。** 在 `smt/finite_domain.rs:758` 用现成的 `Exp::subexpressions` 或上述有序变量列表收集输入，沿用同一变量访问顺序。在 `:772` 及 `arithmetic.rs:989` 先按原顺序求出直接变量的当组投影值，已算过的从 `projected` 取。无替换时继续现有未改变的返回与残余逻辑，有替换时沿用原 `map_var` 和后续翻译。这能保留候选、证明公式与退出条件。两处最热站点的细探针显示，两遍定义树走访约占代入链计时的 40%–47%，逐根探针会改变绝对值。若只去掉轻探针两站点新增遍历的约三至四成，估计每个后段合计省 **3–5 秒**。与候选 1 会消除相同的遍历，两个估算不可相加。 [读取变量的遍历][inputs] · [表达式迭代器][map] · [SD 定点][sd-walk] · [LOAD 定点][load-walk]

按轻探针账面，即使六窗都扣除全部表达式遍历，后续段／首段仍为 SD **1.59／1.79**、LOAD **1.72／1.91**。这个差额包含同一联合投影内的其它工作，以及其余站点的开销。 [轻探针](result-prefix-share8.md#原生化简)

**与并行议题的关系。** `seg-width7` 恢复拆片段宽，并让 CLINT 的定下标取位复用已有长度事实。本轮前两站点做的是页表级数的符号整数比较和路径前提的联合投影，直接机制不同。段宽具体化会改变后段虚址的输入形状，可能间接改变本热点的工作量，`a491b13c` 上的影响待测。L7 也累积了顺序 RAM 读等式，但其已核实的瓶颈是确定地址上的确定写回值仍以新符号交付，进而把 `check` 展开带到下一轮。L7 补的是具体地址读的值传播。本轮在始终读取初始 RAM 的 LOAD 上仍看到定义重复增长，主因不同。 [seg-width7](result-seg-width7.md) · [L7](result-l7-exact.md) · [LOAD 数据][load-summary]

## 调用链与计数口径

- 冻结 IR 的 `pt_walk@411` 在 `sys/vmem.sail:153` 执行 `zgt_int`，供叶 PPN 拼接前的 `level > 0` 使用。`pte_has_reserved_encoding@111` 在 `sys/vmem_pte.sail:102` 执行 `zneq_int(level, 0)`，`neq_int@1` 调 `zeq_int` 再取反。符号整数比较进入 `try_concretize_bool_exp`。事务中，`finite_domain_bool` 给不出结果时，`check_sat_with_strategy` 调 `finite_domain_predicate_impossible`，枚举有限域组合进行反证。整个链路在六个窗口内共发出 0 次原生 Z3 check。 [IR 指令][ir] · [整数比较和布尔证明][primop] · [事务内查询][strategy] · [联合投影][joint]
- `visit_combined_values` 从 `PathConditions::assertions` 读取有效路径上的普通 `Assert` 和活动臂守卫。普通断言先按臂守卫缩减，随后检查原生 AST 和原始符号定义上的依赖。候选仍未定时，对源断言或守卫做 `map_var`，沿 `project_finite_definition` 查询符号的原定义。后者可读普通 `DefineConst` 和寄存器值缩写的等式右侧。每组候选独用 `projected`，缓存当组已试过的定义。每个首次访问的定义先用一次 `map_var` 找变量，再用一次 `map_var` 重建。跨组定义结果缓存要到重建后才可查。 [有效路径与定义索引][path-conditions] · [前提缩减][guarded] · [候选代入][substitute] · [定义遍历][project]
- `setup_traverse` 覆盖 `Exp::map_var`、`collect_variables` 和 `subst_once_in_place`。六窗均未调用 `subst_once_in_place`。`collect_variables` 的细探针独占时间各窗小于 0.04 秒。节点单位是 Rust `Exp` 的实际访问次数，含树中重复出现的节点。根次数按被扫描的断言、守卫或定义计，定义内两遍各自计数。普通断言的重复按同一次联合投影中的同一个条目统计。定义重访按同一窗口、站点、递归深度与调用上下文中的符号号统计。回滚可重用编号，定义重访用于量级参考。历史定义按编号小于窗口入口的下一符号号计。细探针的逐根计时和计数有开销，候选收益以 prefix-share8 的轻探针分账估算。 [遍历实现][map] · [节点探针][walk-probe] · [前版分账](result-prefix-share8.md)
- 回边缩写在原生翻译中保留独立常量，有限域在需要时读回值缩写的等式右侧。结果是原生化简图可以缩小，按候选读取的原定义仍在。出口义务前缀本轮已用共享合取，PMP 回边也已读增量计数。这两处各自照常计时，在站点排序中删去。 [回边缩写][backedge] · [缩写的绑定][write-abbrev] · [两项修复](result-prefix-share8.md#实现)

## 版本和运行

受测基点 `465f3313`，在 `.worktree/isla-setup-walk9-20261129` 复用 prefix-share8 最终探针并加节点计数。收到 `a491b13c` 补充时两组均已取得首窗，因此继续收齐原基点的三窗。Rust 1.93.1，Sail 0.20.1 `446fb477`，链接 Z3 5.4.0 `d6c9b4fbb`。构建命令为 `CARGO_PROFILE_RELEASE_DEBUG=0 cargo build --offline --locked --release --bin isarch -j 12`，目标和 scratch 在独立 `/var/tmp` 目录。构建完成并检查了实际 Z3 链接。 [探针补丁][patch] · [构建记录][build]

复用 prefix-share8 的冻结 SD `0x0020b023`、LOAD `0x0000b103`、RV64D IR 和各自 TOML。每组独立在本机 `public-Super-Server` 运行，`-T 32`、`default`、程序限时 600 秒、调度外限 630 秒。SD 窗口为 `vmem_write_addr@94 → @95`，LOAD 为 `vmem_read_addr@137 → @138`。调度器首次拒绝了任务的 `/var/tmp` 工作目录。使用同一队列的允许目录只改了本批两项的工作目录，构建仍在 `/var/tmp`。两组都在同一 worker 和调用帧内记录每窗 5 笔 RAM PTE 读取并收齐三窗，包装器随后发 TERM。 SD／LOAD 分别在 298.53／311.71 秒退出，isarch 均返回 124，包装器均返回 0，scheduler 已确认终态。末次采样 RSS 约 1.54／1.48 GiB。此处仅验证译址窗口分账。临时构建、原始全程日志及生成缓存已清理，保留三窗提取结果和分账表。 [SD 实参][sd-args] · [LOAD 实参][load-args] · [调度修正][reload] · [调度终态][scheduler]

[primop]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/primop.rs#L145
[strategy]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt.rs#L4168
[joint]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L764
[path-conditions]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain/prefix_index.rs#L676
[guarded]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain/scalar.rs#L194
[substitute]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L989
[project]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain.rs#L724
[inputs]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain.rs#L758
[cache]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain/prefix_index.rs#L389
[depends]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/finite_domain.rs#L83
[map]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt/smtlib.rs#L767
[backedge]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L388
[write-abbrev]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/smt.rs#L3746
[ram]: ../../.worktree/isla-prefix-share8-20261129/isla-lib/src/memory/sequential.rs#L239
[ir]: ../../.worktree/isla-setup-walk9-20261129/artifacts/ir-hotspots.tsv
[walk-probe]: ../../.worktree/isla-setup-walk9-20261129/isla-lib/src/executor/translate_probe/walk.rs#L97
[patch]: ../../.worktree/isla-setup-walk9-20261129/artifacts/probe.patch
[build]: ../../.worktree/isla-setup-walk9-20261129/artifacts/build-walk.log
[sd-args]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/argv.json
[load-args]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/argv.json
[sd-summary]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/summary.json
[load-summary]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/summary.json
[sd-walk]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/walk-by-site.tsv
[load-walk]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/walk-by-site.tsv
[sd-prefix]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/joint-prefix-by-site.tsv
[load-prefix]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/joint-prefix-by-site.tsv
[sd-rank2]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/sites-n2.tsv
[sd-rank4]: ../../.worktree/isla-setup-walk9-20261129/artifacts/sd/sites-n4.tsv
[load-rank2]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/sites-n2.tsv
[load-rank4]: ../../.worktree/isla-setup-walk9-20261129/artifacts/load/sites-n4.tsv
[reload]: ../../.worktree/isla-setup-walk9-20261129/artifacts/scheduler-reload.json
[scheduler]: ../../.worktree/isla-setup-walk9-20261129/artifacts/scheduler-final.json
