# 全符号 LOAD／STORE：源码与已有日志诊断

2026-11-14。只读源码树为 `.worktree/isla-fullsym-diag-20261114`，复制起点为 ladder v13；IR 始终为 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`。没有运行 isarch、修改源码、操作 Git 或修改 scheduler。文中的源码路径以该源码树为基准，IR 行号对应这份指定 IR。历史 v7／v11／v13 结果分别标明，不能混为同一版本的对照。

**已有证据同时支持 (a) 合并障碍和 (b) 合并过程的 SMT 成本；没有证据支持“3.39 万条都是不可合并的独立语义类别”。** v7 的 380,833 次合并尝试已经成功 323,715 次，失败 57,115 次；其中 47,559 次失败来自 `state_effect`。这些失败大多指向被关闭的 PMA／CLINT 打印，而非实际 IO。区域里的真实写入、模型异常、联合值载荷与局部槽位又构成另外几种障碍。

**v13 已减少一部分死分支污染，但没有做完整的常量传播。** 特别是指定 IR 的 `plat_enable_dirty_update` 是 `let=false`；页表 A/D 写回分支实际不可达，但静态摘要仍沿 `write_pte → … → clint_store` 传播写／打印效应。不能把日志中的 `clint_store` 拒绝解释为 LOAD 实际执行了设备写入。

## 1. 已有数据与计数含义

逐日志解析的最后一份原始统计见 [source-historical-stats.json](inputs/source-historical-stats.json)，记录日志相对路径、行号与统计。v7 的完整日志已结束；20261114 v11 日志解析时没有收尾结果，只作为已有日志截面，不把它改署为 2 小时结果或新实验。

| 已有运行 | 合并尝试 | 成功 | 拒绝 | 实际 fork | 说明 |
| --- | ---: | ---: | ---: | ---: | --- |
| E-cfg LOAD v7 | 1,755 | 1,603 | 152 | 215 | 148 正常终态，68 原错误 |
| 全符号 LOAD v7 | 380,833 | 323,715 | 57,115 | 53,731 | 最后 33,906 正常终态，2 小时未结束 |
| E-cfg LOAD v13 | 1,922 | 1,834 | 88 | 145 | 146 正常终态，原错误 0 |
| 全符号 LOAD v11，20261114 截面 | 154,385 | 131,269 | 23,110 | 21,734 | 非完整运行结果 |
| 全符号 STORE v11，同批截面 | 161,381 | 136,661 | 24,719 | 23,186 | 非完整运行结果 |

v7 LOAD 成功／尝试为 **85.00%**，失败／尝试为 **15.00%**；3 次尝试在异步快照时尚未完成。失败中 `state_effect=83.27%`、`region_escaped=13.37%`、`union_payload=3.22%`、`incompatible_state=0.14%`。

这些比例不是终态路径贡献，也不是墙钟贡献。`executor/stats.rs:277` 的实际 fork 计数只记录派生任务提交，包含 Jump 和重试，不包含成功合并、初始任务或被限制拒绝的 fork；热点按 `(function, SourceLoc)` 汇总，没有 pc。拒绝表另含区域入口 pc 和实际拒绝 pc。内层拒绝可以传播给外层，成功的内层尝试也可能随后被外层回滚。因此不能由“83% 拒绝因打印”推出“83% 终态或耗时可消除”。

## 2. 历史前 10 个 fork 热点

全符号 LOAD 为 v7 最后截面；E-cfg 为同 v7 最后完整快照。百分比的分母是各自实际 fork 总数 53,731／215，不是终态条数。

| 全符号 LOAD 热点 | 次数 | 占实际 fork | E-cfg 同位置 |
| --- | ---: | ---: | ---: |
| `pt_walk`，vmem.sail:116，PTE 无效／保留编码 | 10,931 | 20.34% | 3 |
| `pmaCheck`，mem.sail:83，None／Some region | 6,280 | 11.69% | 68 |
| `pmaCheck`，mem.sail:91，AlignmentFault 策略 | 6,279 | 11.69% | 68 |
| `pt_walk`，vmem.sail:124，非叶／叶 PTE | 5,774 | 10.75% | 3 |
| `checked_mem_read`，mem.sail:202，MMIO／RAM | 4,097 | 7.62% | 0 |
| `clint_load`，platform.sail:76，MSIP／其余地址 | 3,265 | 6.08% | 0 |
| `translate_TLB_miss`，vmem.sail:293，PTW 成功／失败 | 3,180 | 5.92% | 3 |
| `translate_TLB_miss`，vmem.sail:299，A/D 是否需更新 | 3,180 | 5.92% | 3 |
| `pt_walk`，vmem.sail:140，superpage PPN 对齐 | 2,527 | 4.70% | 2 |
| `clint_load`，platform.sail:89，MTIMECMP 64 位读 | 2,188 | 4.07% | 0 |

上述 10 项合计 47,701／53,731＝88.78%。它们是分支事件热点，不能算成其后终态的因果比例。E-cfg 自身前 10 项是 PMA:83=68、PMA:91=68、add_to_TLB:160=63、PTW:116=3、PTW:124=3、TLB miss:293=3、TLB miss:299=3、PTW:140=2、translateAddr:391=1、vmem_read_addr:131=1，总和正好 215。

v7 前 10 拒绝入口与实际拒绝位置如下；完整前 30 项在 JSON。

| 区域入口（pc） | 实际拒绝位置 | 原因 | 次数 |
| --- | --- | --- | ---: |
| `pt_walk` 210 | `clint_load` 161，platform:123 | state_effect | 10,931 |
| `pmaCheck` 3 | `pmaCheck` 159，mem:145 | state_effect | 6,280 |
| `pmaCheck` 31 | 同上 | state_effect | 6,279 |
| `pt_walk` 226 | `clint_load` 161 | state_effect | 5,774 |
| `checked_mem_read` 13 | `clint_load` 161 | state_effect | 4,097 |
| `clint_load` 38 | `clint_load` 161 | state_effect | 3,265 |
| `translate_TLB_miss` 79 | `clint_store` 167，platform:188 | state_effect | 3,180 |
| `translate_TLB_miss` 103 | 同上 | state_effect | 3,180 |
| `check_PTE_permission` 48 | 同函数 58，vmem_pte:153 | region_escaped | 2,972 |
| `check_PTE_permission` 25 | 同上 | region_escaped | 2,211 |

STORE v11 已有截面的前 10 项为：PTW:116=4,530，PMA:83=2,598，PMA:91=2,598，PTW:124=2,387，TLB miss:293=1,285，TLB miss:299=1,285，checked_mem_read:202=1,102，clint_load:76=1,102，checked_mem_write:265=1,077，PTW:140=1,054。**STORE 也先大量读取页表，所以读侧热点并非 LOAD 专有；STORE 另有实际内存写的合并边界。** checked_mem_write 的 1,077 次拒绝指向 `sail_mem_write`／read_write_v1.sail:241 的真实 write_mem 调用，不能像死打印一样消除效应检查。

## 3. 区域为什么不能合并

源码框架：`executor/region_merge.rs:323` 是入口；`:389` 附近静态检查候选 nodes，`:248` 是每步动态 preflight；`executor/region_summary.rs:272` 根据原语效应和 callee 摘要给出拒绝。结构失败、静态效应失败、动态推演失败和最终值无法合并是不同阶段。

| 阶段／类型 | 准确位置 | 规则及本次相关性 |
| --- | --- | --- |
| 无 join／异常检查／区域越界／回边 | `ir/regions.rs:63`、`:680` | 必须有后支配汇合点；异常边单独处理。当前开循环分析时可接纳有预算的回边，不是一律禁止循环。v7 末次没有 no_join／has_back_edge 计数。 |
| 静态副作用 | `region_merge.rs:389`；`region_summary.rs:272` | 逐候选指令检查；callee 的静态拒绝证据可向调用者传播。以入口 `(function,pc)` 负缓存，重复遇到会直接拒绝。 |
| 内存读／IO | `region_merge.rs:248` | 普通 ReadsMemory 可推演；Custom／Constrained 区域可能有外部效应，动态拒绝。不能笼统写成“所有内存访问不能合并”。 |
| 真实写／外部原语 | `primop/effects.rs:281` | write_mem 分类 WritesState；拒绝保护不可回滚的效应。STORE 的真实写入属于这一类。Unknown 不在静态阶段一律拒绝，实际到达 unknown extern 时再拒绝。 |
| 非返回模型异常调用 | `region_merge.rs:250` | preflight 对 non_returning callee 返回 RegionEscaped，防止执行异常副作用。`check_PTE_permission` 的 Hypervisor 不支持正属此类。 |
| 符号悲观断言 | `region_merge.rs:638` 附近 | 无法把未证明的断言失败当死臂；optimistic/pessimistic、显式 AssertionFailure 和普通符号断言分类不同。v7 末次未见该拒绝。 |
| 臂不可行 | `region_merge.rs:622`、`:710` 附近 | Unsat 臂可作为 dead 处理，只保留可行臂；两臂都 dead 则整个区域 dead。它不自动等于 merge failure。 |
| 死亡局部槽位／严格载荷 | `ir/regions.rs:713`；`region_merge.rs:871`；`primop_util.rs:678` | 只删除在区域内声明、出口后不读取且未取地址的局部槽；base 已有槽仍保留。位宽、机器整数、列表／字符串和重叠联合载荷严格合并，失败产生 incompatible_state／union_payload。 |
| 步数／深度上限 | `region_merge.rs:9`、`:218`、`:428` | 每次区域推演共享 8,192 步、最大嵌套 16；拒绝后回普通执行，不截断输入。v7 当前快照未见此类计数。 |

### PMA、PMP、CLINT 与 pagewalk 的具体结构

- **PMA 死打印**：IR `pmaCheck` 起始 54,779；pc3＝54,783（None/Some），pc31＝54,811（对齐策略），pc159＝54,939（print_log）。打印受 `get_config_print_pma()` 控制，而 IR 7,664 的该函数直接返回 false。旧摘要把打印效应传播到两个更早的区域入口。v13 局部常量分析已经能剪掉这条边。
- **CLINT 死打印**：IR `clint_load` 52,080；pc38／74／128 是地址和宽度链，pc161＝52,242 是未映射地址日志。IR 7,644 的 `get_config_print_clint()` 直接返回 false。`clint_store` pc167＝52,818 也是关闭日志。它们污染的不只是设备内部区域，还通过 `checked_mem_read → read_pte` 影响 pagewalk 外层候选。v13 能清除此类直接 bool 返回控制的死打印。
- **页表死写链仍在**：IR 11,031 的 `plat_enable_dirty_update` let 在 11,033 赋 false；`translate_TLB_miss` 的实际 write_pte 在 58,154 附近，受 vmem.sail:305 的该 let 控制。写 PTE 最终调用普通物理写／设备分派。v13 `region_summary.rs:80` 只摘要“两条指令直接返回 bool 的函数”，`ir/regions/constants.rs` 的输入也是函数常量返回映射，没有把 let 初值带入分析。因此当前日志出现 clint_store／htif_store 只能证明静态调用链污染，不能证明 A/D 写臂实际可达。这是下一步通用常量／效应分析的明确缺口。
- **PTE 权限模型异常**：IR `check_PTE_permission` 起始 56,109；pc22／25／48 分别区分 User／Supervisor／VirtualUser，pc58＝56,168 调用 `internal_error("Hypervisor extension not supported")`。全域包含 VirtualUser／VirtualSupervisor，异常臂有真实意义，不能剪掉；当前执行器不能把这类异常与正常值在区域里统一合并，动态预检产生 region_escaped。不是 PMP 权限 fault，也不是区域无 join。
- **pagewalk 联合载荷**：IR `pt_walk` pc345＝57,572，检查 superpage PPN 对齐；错误臂直接返回 PTW_Misaligned，成功臂继续构造含动态位向量的 PTW_Output。v7 有 1,838 次 union_payload 指向这里。源码允许重叠联合构造子的载荷递归严格合并；未初始化动态载荷、不同宽度或不同结构会失败。**历史日志没有记录具体哪个槽、哪一对载荷值，所以本报告只确认结构与错误类别，不把死槽或某个载荷冒署为 1,838 次逐次确证。**
- **PMP 有 16 项但不是 16 个独立路径维度**：IR `pmpCheck` 29,346，pmp.sail:118 的循环按 first-match，NoMatch 继续，PartialMatch 立即 access fault，完整匹配按权限返回。原语不是通用不可合并副作用；当前统计中 PMP 未进 top10，也无 PMP 拒绝位置。可以影响大量 SMT 表达式，却没有数据证明它主导显式 fork。16 项配置不能推成实际 `2^16` 路径。

### v13 消除了什么，还卡在哪里

E-cfg v7 → v13：state_effect 150→8，但 incompatible_state 0→78，union_payload 仍 2。v13 的 78 次里，72 次入口是 pmaCheck pc3，6 次从 pagewalk 外层传播而来；残余 8 次 state_effect 均指向 htif_store。None／Some PMA 合流区域包含两个提前 return，且多个槽在入口前声明、各臂只初始化其中一部分；当前局部槽删除规则保留这些入口前槽，是明确需要观测对象的候选机制。没有运行时槽位数据，不能确定全部 78 次都是同一个具体槽引起。

路径从 148→146、fork 从215→145并不表示语义少了；12 个历史输入曾在 v12 完整检查中后态一致。那是 v12 的有限接纳证据，不等于 v13 全集等价，也不能由快照合并成功数计算全域节省。

## 4. v7 与 v13 已经共享哪些 SMT 工作

| 已做 | 实际机制／位置 | 边界 |
| --- | --- | --- |
| v7 有效模型复用 | `smt.rs:2959`、`:3032` | 完整当前约束下已有 Sat 见证时复用；新增目标在同模型为 true 才可直接 Sat。模型为 false 不能判 Unsat。 |
| v7 目标化简 | `smt.rs:2963` | 无上下文等价化简；恒假不求完整路径，恒真仍检查完整上下文。 |
| 普通 BV 原生增量学习 | `smt/query.rs:147` 附近 | 普通小查询继续使用主 solver，不是每次都建新 solver。qfaufbv 也沿用原入口。 |
| v11，v13 继承：完整断言前缀复用 | `smt/query.rs:92`、`:107`、`:123` | 只用于 default、事务内、原本需快照的复杂 bool／范围／FP 查询。同 Context 同种子，主 solver 全部断言＋全部事务缓冲＋本次目标，AST 最长公共前缀保留，pop/push 变化后缀。 |
| v11，v13 继承：布尔单侧模型见证 | `primop.rs:136` | 已知一侧 Sat 只查另一侧；反面 Unsat 才能具体化，保留全部输入。 |
| 原有区域 CFG 缓存／负缓存 | `region_merge.rs:282`、`:378` | 不是 v13 新增，重复静态拒绝可以不重新扫描。 |

**尚未做或不能宣称做过**：跨不同 Solver／worker／重建路径的永久学习共享；不依赖顺序的约束集合共享；跨臂不可满足核缓存；局部函数关系摘要；最终状态和守卫记录的全局去重；最小充分证明切片。`RegionQuery` 是每个 Solver 的 `Option`（`smt.rs:1743`），新建 Solver 置 None（`:2370`），并非跨线程数据库。共同前缀每次仍要读取并扫描完整断言列表；它保存匹配前缀，不能保证 Z3 保留所有已 pop 后缀的学习。

复杂 bool 是否需要快照按 AST 节点／边访问达到 256 的启发式选择（`smt/query.rs:15`）。共享并不保证更快：v9 把所有小查询都转第二上下文，E-cfg 19.022→25.028 秒回退；v11 default 20.019 秒，未证明优于 v8 19.022 秒。历史真实 F64 单查询曾显示首次普通 check 6.064 秒、check_assumptions 57.296 秒，但它是另一个公式和版本，不能直接作本次 LOAD 收益承诺。来源见 `agents/pathmerge_remote_20261110/query-call-proposal.md`。

每次候选会顺序运行两臂；每臂抵达 join 后做终端 SAT（`region_merge.rs:622`），臂内原语恒值证明、嵌套候选还会发起查询。故“一次合并=两次 SMT”也不成立。已有 CPU 修正版确认 47,398 样本中 check_sat 栈占88.4%、try_region占68.8%、execute_region占61.0%；重叠，不能相加。它没有按成功／失败分离耗时，**不能证明少数极慢成功合并主导，也不能给单次尝试查询数、公式规模、p50/p99**。需要新观测的数据必须单列未测。

## 5. 输入、后态值、类别和执行路径的保守界

**不同具体后态可以多达 2^64，仍由一条符号路径表示。守卫类是当前实现对合并条件的划分，不是模型天然给出的独立类别数 N。** 因而既不能由 2^64 后态证明 33,906 路径必要，也不能由少量异常类型证明完整探索只需几十条。

| 对象／明确投影 | 能证明的保守界 | 依据与不能推出的结论 |
| --- | --- | --- |
| 一个不受约束的 64 位输入 | 2^64 个位模式 | satp/mtime 等原始字段的表示宽度；语义可接纳性仍由模型约束决定。多个字段是否独立要另证明，不能随意连乘。 |
| 固定 ld 读 CLINT mtime 的 x2 后态投影 | 静态构造可达2^64个值，表示上界也为2^64 | 固定M态、MPRV=0、PMP项OFF、ld x2,0(x1)、x1=CLINT MTIME对齐地址；mtime独立保持全符号。IR 52,311直接读mtime，52,313返回Ok，289,120将64位数据写rd。这条数据流对mtime没有条件筛选；这是源码构造证明，没有新增SMT／judge验证。仍可只保持一个符号BV，无需枚举2^64路径。 |
| 完整后态 | 上述构造给出至少2^64种；整体精确基数／有限数值上界未计算 | x2投影不同蕴含完整后态不同；完整后态还包含其他寄存器、内存与设备状态。不能用某一个字段的2^64充当完整后态上界，更不能作为符号路径条数下界。 |
| terminal 标签投影 | 恰好 2 种表示：Normal／SailException | schema3；v11 功能探针实际观察664正常＋90异常。这里不是正常后态细分类。 |
| ExecutionResult 的构造子标签投影 | 1..11 种，11 是保守表示上界 | IR 3,589 的 union 有11个构造子；不代表 LOAD／STORE 实际可达11种，更不含载荷细分。 |
| 内存异常 ExceptionType 标签投影 | 0..25 种，25 是保守表示上界 | IR 3,478 有25个构造子；一条固定 LOAD／STORE 只可能触发子集。地址载荷和异常终态另计。 |
| PTW 最终成功／错误原因投影 | 1..8 种 | IR 3,236 的7种 PTW_Error，加1种成功。不是逐级独立相乘的8^L条路径。 |
| 固定访问类型 PMP 最终结果投影 | 1..2 种 | None／该访问类型的accessFault。命中项索引的结构分区至多17（16项＋无匹配），不同分区可映射同一结果。 |
| PMA 固定访问类型最终结果投影 | 1..3 种 | 通过／access fault／alignment fault；PMA region、地址与输入条件仍可不同。 |
| 当前实现守卫类数 | 全域未知 | 完整 DAG 未生成、全类未枚举。E-cfg 有已枚举子集538类只是该配置旧版本的子集事实，不能当全符号类数。 |
| 当前实现正常终态路径数 | v7 全符号 LOAD 至少33,906；总数上界未知 | 是已探索的表示条数，可包含多种具体输入／后态和合并守卫。不同表示可具有相同粗异常标签。不能用上述投影上界相除估算“本可省下多少”。 |

若一个具体有限 DAG 含 G 个不同布尔守卫，2^G 只能作为其布尔赋值数的组合上界；互相关联、不可行组合、重复求值、循环实例和路径上下文会使实际类别数不同。本次全域 G 本身未知，故不报一个貌似精确的全类上界。也不把 PMP 项数、mstatus 位数或页表层数作为 G。

模型异常的历史证据至少包括 core/types.sail:61 的 architecture(0b00)、:78 的无效 privilege/virtual mode、vmem.sail:209 的 RV128、:214 的非法 satp 模式，以及本次静态／拒绝日志明确的 vmem_pte.sail:153 Hypervisor 不支持。它们是抛异常位置分类，不是全部异常原因全集。v11 77.113 秒功能探针的90／754＝11.94%仅是该不完整探针的终态比例；旧 v7 没有保存 typed 异常终态，不能倒推出其最终异常占比。

## 6. 通用改进排序建议

排序依据现有证据强度、可定位性和修改风险；本报告不实施优化。

1. **先解决已证明不可达分支的静态效应污染，随后观测合流槽位。** v13 已处理直接 bool 函数，下一缺口是加载后的确定 let／配置闭包及调用上下文常量，尤其 dirty_update=false 的页表死写链。沿 CFG 只剪有证明的边；函数假设和未知写入必须清除知识。它依赖 IR 常量与效应，适用于所有 ISA。收益有(a)明确计数依据，墙钟收益仍未知；不能直接放开全部副作用，v5 已78秒触及32GiB。
2. **在成功／失败候选及完整查询上下文上观测、减少重复证明和重复表示。** 先确认 v13 已有前缀缓存的命中、保留长度和逐候选查询数，再选择永久守卫 DAG、共同上下文或受约束的 Unsat 证明复用。保留全部语义前提和最终完整 SAT。依据是(b)已有 CPU 强证据；不能重复实施一个已存在的“公共前缀缓存”。风险是公式／状态表示增长或错误复用上下文。
3. **完善正常／模型异常两种终态的区域合流，以及出口死亡槽位识别。** 内部槽要按真实活跃性丢弃，异常作为带标签结果保留；不得放宽真实动态位宽、RETURN 或活跃联合载荷的类型检查。对应 7,637 次 region_escaped 与1,838次 union_payload 的(a)候选，其中并非每次同根因。风险高于剪死分支；必须先记录具体槽／载荷，不能因日志类别相同就直接套其他议题补丁。
4. **最后考虑事务化的守卫内存写与 IO 契约。** STORE 确有真实 write_mem拒绝；只可在可回滚的内存状态表示上保留写地址／值／顺序与守卫。Custom／外部设备仍需明确契约，不能绕过。它是通用内存表示改造，收益可能大、语义风险最高。

(c)“不可避免的独立语义路径规模”目前未量出。先有完整 DAG／可比较投影与守卫依赖分析，再决定是否需要按类分解；不通过硬编码 Sail 函数 summary、固定 PMP／satp／特权级或只增加预算掩盖原问题。

## 可供主 agent 追加的可复用事实

- 适用于 ladder v13 与指定 cache IR：`plat_enable_dirty_update` 是 let=false，而 v13 静态常量摘要只识别直接返回 bool 的函数；旧 pagewalk→clint_store／htif_store 拒绝可以来自不可达 A/D 写链，不能据其证明真实页表写执行。
- v7 LOAD 的 top10 fork 覆盖实际 fork 88.78%，主要集中在 pagewalk、PMA 与 CLINT；PMP未进入top10。计数为实际派生任务，不是语义终态贡献。
- v13 E-cfg 移除多数打印拒绝后，主要拒绝转成 pmaCheck 入口的 incompatible_state；日志还不足以定位具体合流槽，不能预先断言全部同因。
- v13 已继承完整事务前缀复用和单侧模型见证；没有跨 Solver／线程全局学习共享。普通小 BV 查询原本就增量执行。
- 具体后态值基数、粗异常标签、当前守卫类和执行路径是四个不同对象；类型投影可以有很小上界，同时一个符号值承载2^64种数值。完整全符号 DAG 缺失时无法给出真实全类数或因果可省路径比例。

## 2026-11-14 本机T32接续：不进入区域合并的TLB索引分叉

本节是本机十项任务运行期间对同一诊断树和原IR的只读核实，前文历史数据不改署本轮。

- `add_to_TLB@141` 对应指定IR第57131行的 `plain_vector_update<option<TLB_Entry>>`，来源 `sys/vmem_tlb.sail:160`。别名在IR第4174行映射到通用 `vector_update`；它不是布尔Jump。
- `isla-lib/src/primop.rs:2778`起对符号索引逐元素构造条件值。`primop_util.rs:263`的 `build_vector_ite` 拒绝不同具体联合构造子，也拒绝已有SymbolicCtor；TLB元素为option类型，因此不能套用普通BV向量的可合并判断。具体索引若不能证明唯一，`primop.rs:2814`退到SymbolicLength。日志未打印每次触发的具体元素，不能把所有事件直接归到某一对None/Some载荷。
- `executor/symbolic_length.rs:485`之后沿同pc提交索引候选／剩余候选的普通任务，未调用 `try_region`。`executor.rs:2145`之后的区域合并入口位于两臂可行的Jump处理内。这解释为何TLB该位置有普通fork、区域调用却为0；它不属于region拒绝统计。
- 本轮完整E-cfg LOAD中该位置63次fork，占145次普通fork的43.45%；指令字段单维为567次。它们是表示和具体化机制的分叉事件，不等于同样数量的不可避免语义终态。全符号最后快照的完整统计见 [本机表格](local-evidence.md)，不据部分探索中较少的TLB事件判断全域贡献下降。
