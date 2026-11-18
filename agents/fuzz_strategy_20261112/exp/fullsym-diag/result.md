# 全符号 LOAD／STORE 慢因诊断：本机T32实测

**结论：本批明确支持 (a) 合并和表示能力的障碍，加上 (b) 大量反复求解的共同作用；没有证据证明 (c) 真实语义类别本来就必须有这么多路径。** 全符号LOAD完成38,786次合并，仍有8,836次拒绝；其中80.79%是状态不兼容，已不再是v7的副作用拒绝主导。它在约357秒诊断窗口完成240,090次真实SMT查询，累计8,317.845线程秒；不是只卡住少数极慢查询。

前三个具体环节是：**CLINT/PMA状态合流失败向外层页表walk传播；TLB向量的符号索引具体化；PMA范围和PTE检查中的重复求解。** 例如E-cfg里63/145次普通fork来自不进入区域合并的 `add_to_TLB@141`；全符号LOAD的CLINT两个位置累计贡献4,616次实际拒绝记录。它们都是事件统计，不是可节省终态或时间的因果百分比。

**十项均已实际执行并等待结束：6项完整、3项360秒外限、1项启动失败。** 这完成本批短诊断，不表示全符号2小时探索已通过。问题1–5的实测见下；完整路径总数、全类数、精确因果贡献仍不能由本次短预算得到。

## 方法、受测版本与执行收尾

按 [brief-local.md](brief-local.md) 的一次性例外，本机直接前台执行，T32、最多两项并发、每项外层 `timeout --signal=TERM --kill-after=10s 360s`。复用现有 `inputs/batch.json`，仅把各项bench复制到 `runs/<项名>/bench.json` 后将 `-T 4` 改为 `-T 32`；原声明不改署，实际命令在各自 `command.json`。没有内部执行次数／时间限制，没有重新构建、改模型、改scheduler或动T1目录／进程，也无Git写操作。T4中止轮 `runs-T4-aborted/` 不计结果。

二进制复用 `bin/isarch-diag`：独立诊断树复制自v13 dirty，Isla HEAD `31a36d2f10ca6a52d2e380640075f35ecadc91d5`，仅已有只读打点。IR为 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，default、DAG-only，官方Z3由原任务的独立loader/lib加载。来源见 [本批参数记录](inputs/local-provenance.json)、[原构建和只读统计说明](inputs/instrument-notes.md)。本回合没有重复构建或跑全库测试。

运行时间为2026-11-14本地10:28:58–10:44:36。uptime前负载为86.64/84.54/81.30，后为125.23/126.56/112.42；这是共享机观测，不能把墙钟差异全归给单维变化。执行前后原文、十项退出和并发参数见 [批次结果](inputs/local-batch-results.json)。入口已退出0；三个超时payload退出124，额外收尾分别仅0.012–0.022秒。十个受测payload PID在收尾核对时均不存在，见 [进程核对](inputs/local-process-audit.json)。

数据规则：统计取每项最后一组完整SITE/QUERY/SNAPSHOT，三个超时项的快照时间约为356.7–357.0秒，终态列另取全部已写 `PATH_CACHE_TERMINAL` 行，因此超时项会比快照多几条。区域成本包含嵌套；线程查询计时不重复计算真实查询，但不是CPU时间或进程墙钟。未完成区域／查询不补0。完整快照只保证统计行齐全，不代表探索完成。全量处理后数据及每项前十表格见 [结构化汇总](inputs/local-runtime-summary.json)、[本机证据表](local-evidence.md)。

## 1. 分叉热点

全符号LOAD最后完整快照普通fork共3,879次，前十占76.95%。下表按IR函数＋pc统计，E-cfg同点作对照；E-cfg自身9个非零位置、STORE的前十及每个位置的区域调用／成功／拒绝见 [证据表](local-evidence.md)。

| 全符号LOAD函数/pc | Sail位置 | fork | 占全部fork | E-cfg同位置 |
| --- | --- | --- | --- | --- |
| pmaCheck@3 | sys/mem.sail 83:4 - 83:10 | 533 | 13.74% | 68 |
| pt_walk@210 | sys/vmem.sail 116:6 - 169:7 | 487 | 12.55% | 2 |
| clint_load@38 | sys/platform.sail 76:2 - 125:3 | 405 | 10.44% | 0 |
| checked_mem_read@13 | sys/mem.sail 202:6 - 207:7 | 405 | 10.44% | 0 |
| pt_walk@226 | sys/vmem.sail 124:8 - 168:9 | 283 | 7.30% | 2 |
| clint_load@74 | sys/platform.sail 89:7 - 125:3 | 220 | 5.67% | 0 |
| translate_TLB_miss@79 | sys/vmem.sail 293:4 - 293:19 | 191 | 4.92% | 3 |
| translate_TLB_miss@103 | sys/vmem.sail 299:8 - 299:14 | 191 | 4.92% | 3 |
| pt_walk@345 | sys/vmem.sail 140:12 - 144:13 | 142 | 3.66% | 2 |
| clint_load@128 | sys/platform.sail 109:7 - 125:3 | 128 | 3.30% | 0 |


普通fork表示额外提交一个子任务；推演内两臂可行另计。全符号LOAD普通双臂可行事件13,055次、推演内34,651次；E-cfg分别391／1,531次。全符号STORE普通fork5,929次。PMP本轮仍没有进入这些普通fork前十；不能把PMP项数当作实际指数分叉证据。

“某位置最终产生多少条终态”的占比仍不可识别：当前打点没有记录后代路径归属，多次fork可落在同一终态前，也可进入不可行臂。表中的百分比明确是fork事件份额，不能冒充路径贡献。

## 2. 哪些合并了，哪些失败或根本没尝试

全符号LOAD区域调用47,696次，38,786成功、8,836拒绝、74在途；已完成调用成功率81.45%。STORE为71,564调用、59,667成功、11,832拒绝、65在途，已完成成功率83.45%。E-cfg LOAD为1,922调用、1,834成功、88拒绝，无在途。调用含嵌套和负缓存，不能与普通fork一一相除。

| 拒绝原因 | E-cfg LOAD | 全符号LOAD／占拒绝 | 全符号STORE／占拒绝 |
| --- | --- | --- | --- |
| incompatible_state | 78 | 7139／80.79% | 8488／71.74% |
| region_escaped | 0 | 913／10.33% | 1634／13.81% |
| state_effect | 8 | 678／7.67% | 1525／12.89% |
| union_payload | 2 | 106／1.20% | 185／1.56% |


**本轮(a)的主要实测障碍是状态合流。** LOAD不兼容实际位置中，`pmaCheck@3` 为2,400次，`clint_load@128` 为2,395次、`@146` 为2,221次；后两者位于CLINT MTIME／MTIME高半部与未映射地址分派区域。内层状态无法合并会使 `checked_mem_read` 和 `pt_walk` 的外层推演回滚，随后走普通分叉。日志记录到了失败位置，尚未记录失败的具体变量和值；不能把所有事件一概叫作同一个死亡槽问题。

`region_escaped` 主要来自明确不返回的模型异常调用，例如LOAD的 `check_PTE_permission@58` 598次、architecture转换198次、privilege转换90次；这些是推演拒绝记录，不是接纳异常终态数。`union_payload` 指向pagewalk的superpage对齐错误／成功载荷合流。`state_effect` LOAD全部678次指向htif_store；当前IR的 `plat_enable_dirty_update=let false` 静态传播缺口仍成立，不能据此认定实际执行了页表／设备写。STORE另有655次真实 `sail_mem_write` 拒绝，以及870次htif_store记录，不能放松真实写保护。

**未尝试区域合并的另一个机制是TLB索引具体化。** 完整E-cfg LOAD里 `add_to_TLB@141` 为63次fork、区域调用0，占全部fork43.45%；指令字段单维567次，combined5部分689次，全符号LOAD部分36次。指定IR第57131行是 `vector_update<option<TLB_Entry>>`；通用 `build_vector_ite` 拒绝不同联合构造子／SymbolicCtor，不能直接承载时回退为索引候选重试。重试直接提交普通任务，根本不经过Jump的 `try_region`。本轮没打印逐次元素，具体是哪对载荷触发仍未知。[源码核对](source-analysis.md#2026-11-14-本机t32接续不进入区域合并的tlb索引分叉)。

本轮没有观测到无join、未知调用、符号悲观断言、arm全不可行等结果类别；这不证明这些规则永不触发。无效臂可作为dead处理，不自动算拒绝。真实内存／IO、live-after局部槽和结构限制的逐规则源码证据沿用 [源码调查第3节](source-analysis.md#3-区域为什么不能合并)。

**能确认有多少事件遇到障碍，不能给“多少比例的路径爆炸可消除”。** 一次内层失败可在外层重复报告；移除某个障碍还可能遇到下一个障碍。需语义保持的消融或后代归属才能计算因果贡献，本批没有做优化和额外实验。

## 3. 合并成本与SMT共享

下表是成功区域的已完成成本。断言平均数包含真实查询中的assumptions；查询数和成本含嵌套，不能跨行相加。分位数只给实测直方图的桶，不在桶内插值。

| 成功区域 | 次数 | 每次查询均值／最大 | 查询平均断言 | wall p50毫秒桶 | wall p99毫秒桶 | 最长wall秒 |
| --- | --- | --- | --- | --- | --- | --- |
| ecfg_load | 1834 | 16.64／92 | 62.77 | [10, 100) | [100, 1000) | 1.050 |
| instruction_load | 17109 | 16.13／92 | 66.67 | [100, 1000) | [1000, 10000) | 5.881 |
| combined5_load | 32178 | 14.90／92 | 37.23 | [100, 1000) | [1000, 10000) | 17.661 |
| fullsym_load | 38786 | 7.24／82 | 29.10 | [100, 1000) | [1000, 10000) | 7.741 |
| fullsym_store | 59667 | 6.92／82 | 34.48 | [10, 100) | [1000, 10000) | 7.245 |


全符号LOAD失败区域也已平均花19.82次查询；STORE为21.59次，成功区域分别为7.24／6.92次。因此(a)和(b)会叠加：先花成本推演，再因为状态合流失败回滚。不能只把静态拒绝计数当全部浪费。

真实SMT查询对照：LOAD 240,090次、平均34.645毫秒、最长1.234秒；STORE 367,688次、平均22.166毫秒、最长1.045秒。两项p50均在10–100毫秒，p99在100–1000毫秒；已完成查询中≥1秒分别只有4次／1次，≥10秒均0。任意20次已完成查询的计时占比上界分别为0.297%／0.256%（20×最大单次计时／总查询计时）。

**少数已完成的极贵成功合并也不足以主导已完成SMT计时。** LOAD成功区域的最大包含SMT计时为5.914秒，因此任意20个已完成成功区域包含的查询计时并集≤118.274秒，即总8,317.845线程秒的1.42%；STORE对应上界1.31%。该上界允许区域重叠，不把重叠总和当实际占比。它不约束终止时尚在途的74／65个区域，也不能变成墙钟占比。现有数据更支持“很多中等成本证明反复累积”。

PMA和通用范围运算是明确热点：LOAD `sys/pma.sail:112` 的15,063次直接查询累计608.645线程秒，占完成SMT计时7.32%；两个 `range_util.sail:22` 主要位置另占5.58%／5.19%。成功区域 `matching_pma_bits_range@22` 完成3,753次、包含2,335.861线程秒SMT，已包括其内部范围查询；不能再次相加。STORE同一区域完成5,098次、包含1,888.709线程秒。更细的位置和最贵区域见证据表。

规模方面，LOAD真实启动查询平均27.79个断言＋assumptions，STORE33.64；最大已发布断言53／58，最大assumptions均5，两项最大值不一定来自同次查询。平均断言少不等于AST简单；变量数、AST节点数未遍历，仍未知。

v7已有目标无上下文化简、满足完整约束的有效模型复用，以及普通小BV查询的原生增量求解。v13还继承v11的选择性完整断言前缀复用和布尔单侧模型见证；并非每次都新建solver。前缀缓存仍按Solver所有、不跨worker，每次扫描完整前提并同步变化后缀；跨路径共同守卫、跨Solver学习／证明复用尚未做。本轮fast-path计数可见原汇总，但没有专门统计前缀保留长度、重建／命中率，不能承诺新增前缀缓存有多少收益。历史v9全量第二上下文方案曾回退。[已有机制](source-analysis.md#4-v7-与-v13-已经共享哪些-smt-工作)。

## 4. 五维矩阵：实际结果和可解释范围

| 项目 | 监督秒 | 退出 | 结果 | 终态日志正常/模型异常 | fork | 成功合并 | 拒绝 | 完成SMT查询／线程秒 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ecfg_load | 32.999 | 0 | 完整／complete | 146/0 | 145 | 1834 | 88 | 10,562／59.935 |
| instruction_load | 221.740 | 0 | 完整／complete | 1312/0 | 1313 | 17109 | 790 | 99,653／2976.226 |
| priv_load | 2.682 | 1 | 启动失败 | 0/0 | 4 | 0 | 0 | 12／0.037 |
| satp_load | 44.589 | 0 | 完整／complete | 147/0 | 146 | 1858 | 89 | 10,682／115.652 |
| pmp_load | 46.153 | 0 | 完整／complete | 146/0 | 145 | 1834 | 88 | 10,562／75.995 |
| clint_load | 57.200 | 0 | 完整／complete | 146/0 | 145 | 1834 | 88 | 10,561／46.643 |
| combined5_load | 360.012 | 124 | 外限／无完整DAG | 2318/153 | 2638 | 32178 | 2686 | 190,111／8470.579 |
| fullsym_load | 360.019 | 124 | 外限／无完整DAG | 2332/132 | 3879 | 38786 | 8836 | 240,090／8317.845 |
| ecfg_store | 34.132 | 0 | 完整／complete | 146/0 | 145 | 1840 | 88 | 10,520／105.244 |
| fullsym_store | 360.022 | 124 | 外限／无完整DAG | 3736/173 | 5929 | 59667 | 11832 | 367,688／8150.049 |


矩阵中的fork／合并／查询取最后完整快照，终态取最终日志；三个超时项没有manifest，未生成完整DAG、未枚举类。六项complete的manifest均为schema3、完整退出0，错误／SMT超时／未完成／遗漏均0；这仅确认各自限定配置的DAG探索结果，没有新增完整judge或全域性能验收。

- **指令字段是本批能独立观察到的最大结构增量。** 相对完整E-cfg，终态146→1,312（8.99倍），fork145→1,313（9.06倍），真实查询10,562→99,653（9.43倍）。监督耗时32.999→221.740秒仅是本机观测，受负载和探索顺序影响。
- **satp ASID／根PPN、PMP、CLINT单独放开未造成同等级路径增长。** 终态分别147／146／146，拒绝89／88／88；satp保留MODE=Sv39，仍不能据此评价MODE也自由的影响。PMP“没多fork”不等于其公式免费，CLINT“单维不多”也不等于其他域放开后不触达设备分派。
- **priv单维得到的是启动失败，不是性能退化样本。** 固定ld的独立译码经过 `ext_decode → get_xLPE`，在 `zicfilp_regs.sail:32` 抛Hypervisor不支持，退出1；只留下4次初始化fork、12次查询、0个接纳终态。不能把它的终态0解释为该域没有路径，也不能用它算特权级速度比。本批按原命令保留失败，没有固定合法特权级或修改配置补跑。
- **组合与全符号都未收敛，交互作用确实不能忽略。** combined5最终正常2,318＋异常153，全符号LOAD正常2,332＋异常132，STORE正常3,736＋异常173。完整instruction单维无模型异常，而组合／全域已有两类终态；合并拒绝及fork结构也改变。但priv单维失败，故无法给出“特权级单独贡献”或严格的超加性比例。

fullsym还有satp MODE、PMA地图、内容区、misa/envcfg、always_aligned等额外差异，绝不是恰好五维组合。CLINT单维只开放原low_rw排除区的CLINT子段；combined5仍保留其他排除区。具体字段差异沿用 [配置审计](inputs/config-audit.json)。本轮只能判定：已测成功的单维中指令字段增量最大，组合／额外配置进一步改变行为；不能指定单一维度独占全符号慢因。

## 5. 路径是否本来就多，异常占多少

最终终态日志的模型异常比例：combined5为153/2,471＝6.19%，全符号LOAD为132/2,464＝5.36%，STORE为173/3,909＝4.43%；其余六个complete配置均为0。它们都是该预算内已接纳终态的占比，不能外推完整输入域概率或最终比例。

异常标签只记录共同throw位置 `prelude/errors.sail:21`，本轮日志没有逐终态异常消息。因而无法再把这132／173条拆成无效privilege、satp MODE、RV128等原因份额。原有源码和历史探针确认这些原因存在；合并拒绝中的实际调用位置也可定位候选，但拒绝次数不能代替异常终态分类。priv单维则明确在译码期报Hypervisor异常，未进入这个接纳计数。

| 明确对象或投影 | 本轮能给的保守界／观测 | 不能推出 |
| --- | --- | --- |
| 全符号terminal标签 | 已实测Normal和SailException，两种标签 | 只有两种具体后态或两条必需路径 |
| ExecutionResult构造子 | 至多11种标签（源码表示上界） | LOAD实际11类、或守卫类总数 |
| PTW结果 | 至多7种错误＋成功 | 按层数独立连乘 |
| 固定访问类型PMP结果 | 通过／access fault至多2种；first-match索引分区至多17 | 16项独立2^16路径 |
| ld读自由mtime后的x2 | 源码构造给2^64个不同具体后态投影，一个符号BV即可承载 | 至少2^64条符号路径 |
| 完整全符号路径／守卫类 | 未知；本轮只观测到LOAD至少2,464、STORE至少3,909条当前表示终态 | 这些表示条数都是不可合并的语义下界 |

具体后态、粗结果标签、守卫类和解释器路径是不同对象。新矩阵没有完整全符号DAG，也没有做类枚举，不能构造一个虚假的N，再拿终态条数/N估算“还可省多少”。历史v7的33,906正常路径、v11两小时LOAD／STORE的37,788/1,434及41,555/1,723只作各自版本的部分探索证据；本轮T32、360秒、v13不能与之拼成同一全域计数。[保守界依据](source-analysis.md#5-输入后态值类别和执行路径的保守界)。

## 6. (a)/(b)/(c)归因与改进顺序

**(a)已定位，(b)已量到规模和分布，(c)仍不足以解释这些路径数。** 本批没有因果消融，不能把(a)/(b)拆成互斥的墙钟百分比；失败推演里也会求解，二者本来重叠。真实异常／访问故障必须保留，但“模型存在这些行为”并不要求按当前表示枚举所有组合。

| 顺序 | 通用改进及最小下一步 | 实测依据与预期收益范围 | 风险／约束 |
| --- | --- | --- | --- |
| 1 | 先记录不兼容的具体槽／类型，按出口活跃性和联合载荷契约改进状态合流 | LOAD/STORE不兼容占拒绝80.79%/71.74%，集中PMA与CLINT；直接针对目前主要障碍，收益上限不能从拒绝率推出 | 禁止盲删活跃变量、RETURN或放宽位宽；须保留真实寄存器／设备副作用 |
| 2 | 为复合向量元素设计受守卫的更新表示，减少索引具体化 | E-cfg的63/145普通fork绕过区域合并，指令单维567次；可减少当前机制引入的索引枚举 | 当前build_vector_ite拒绝不同联合构造子是明确契约；不能只去掉拒绝，须保持标签／载荷和索引边界 |
| 3 | 减少重复范围证明及共同守卫重建，沿已有完整上下文复用扩展 | 全符号LOAD/STORE已完成24.0万/36.8万次查询；PMA／range热点明确，少数慢查询不主导 | v13已有前缀缓存；先补前缀命中／保留长度，缓存必须绑定完整语义上下文，不能把一个见证用于判Unsat |
| 4 | 沿IR let／配置闭包传播已证明常量，并改善带标签异常的区域退出 | LOAD仍有678次htif_store静态效应拒绝、913次region_escaped；dirty_update=false缺口有源码依据 | 本批效应拒绝只占7.67%，不再据v7占比排首位；异常要保留标签和结果，不得当死臂 |
| 5 | 最后设计可回滚的守卫内存写，再单独审IO契约 | STORE有655次真实write_mem拒绝；可能减少写侧区域回滚 | 涉及写顺序、alias、设备外部效应，风险最大；不能用忽略副作用替代事务表示 |

这些方向都作用于通用IR、值表示、状态／内存事务或SMT查询契约，不按Sail函数名特殊处理。本轮只给诊断和后续排序，未实施优化、没有加速倍数承诺。历史全动态效应v5在78秒触及32GiB的回退仍有效，不能以“允许更多merge”替代具体收益和正确性检查。

## 复查、复现与局限

六项完整任务的退出、manifest、统计与线程数已作一次集中核对；三个超时保留末快照和终态日志，一个失败保留启动错误。本轮没有额外性能补跑或过度测试。处理脚本只读日志，可用以下命令重新生成汇总和证据表，不会再次启动模型：

```sh
python3 agents/fuzz_strategy_20261112/exp/fullsym-diag/inputs/analyze-local.py
python3 agents/fuzz_strategy_20261112/exp/fullsym-diag/inputs/render-local.py
```

局限包括：共享机竞争、只读打点本身的同步／输出开销没有独立消融；完整全域探索未完成；priv单维被固定译码阻塞；无逐后代路径归属、逐不兼容槽值、异常消息细分、变量／AST数或前缀缓存命中测量。上述缺口均不能由历史快照补数。本批运行阶段最长单项360秒，没有发生单步30分钟无进展；全部进程在本回合收尾。

此前报告完整原文保存在 [本机执行前报告](result-before-local.md)，其中“实际启动0／待实测”只适用于此前scheduler轮次。下面继续保留原生调度失败和接续历史，避免改写其适用版本；现行结论以上述T32实测为准。

## 原生调度收尾与待续工作

本轮入口实际执行后，主控经过自身恢复／宽限流程，写出 `problem.infrastructure_error=所有节点不可用且已超过宽限期`；入口及controller均退出125。

| 节点 | 原生preflight证据 | 本轮实际启动／最终预约 |
| --- | --- | --- |
| 本机 public-Super-Server | worker: `[Errno 11] Resource temporarily unavailable`，本地worker无法取得排他资源 | 未启动／0 |
| public-4090server | worker: 节点被其他controller占用 | 未启动／0 |
| preston | worker: 节点被其他controller占用 | 未启动／0 |

最终 `CANCELLED=10`，每项130／interrupted、cancelled=true、timed_out=false；**不是模型超时，也不是已跑5分钟**。`execution_confirmed=true`在这里确认的是取消，不能解释为启动或完成求解。十个payload目录只有预备输入链接，没有raw.log、command.json、payload-process.json、execution.json或cache；本轮没有残留isarch进程或预约。没有修改节点锁、scheduler保护或他人队列，没有留下nohup／setsid／后台等待器，也没有无证据重复提交。

证据：[最终处理后摘要](inputs/scheduler-final-summary.json)、[原生status](runs/scheduler-20261114/status.json)、[preflight](runs/scheduler-20261114/preflight.json)、[problem](runs/scheduler-20261114/problem.json)、[ended](runs/scheduler-20261114/ended.json)、[逐项结果](runs/scheduler-20261114/results.jsonl)。

下一步仍是用已冻结诊断程序和现成十项声明取得实测。节点准入条件改变后，在仓库根通过原入口提交到**新**主控目录；不覆盖本轮证据：

```bash
python3 scheduler/scripts/run_remote.py \
  --config scheduler/nodes.conf --workspace "$PWD" \
  --run-dir "$PWD/agents/fuzz_strategy_20261112/exp/fullsym-diag/runs/scheduler-resume-01" \
  --timeout 300s --threads 4 --continue-on-timeout \
  --batch "$PWD/agents/fuzz_strategy_20261112/exp/fullsym-diag/inputs/batch.json"
```

需在同一回合持续查看原生status／progress／results直到结束；实际运行后用 `inputs/summarize_diag.py` 提取最后完整快照，区分普通fork、重叠区域成本、实际SMT总成本和异常终态。只有得到这些数据后，才能回答单一维度或组合主导、是否少数极贵成功合并主导，以及各类终态比例；当前没有证据把这些问题关闭。

## 2026-11-14 接续01：已提交，明确阻塞于三个T1 controller

收到ladder已结束的通知后，按现成十项声明通过原 `scheduler/scripts/run_remote.py` 提交到新目录 `runs/scheduler-resume-01`，外层预算仍为300秒。**本回合只提交1次**，未覆盖上轮证据、未改任务声明、节点锁或他人队列。原scheduler持续恢复后报告“所有节点不可用且已超过宽限期”，入口与controller最终均125。

不再用“其他controller”笼统归因：根据活动进程的启动身份、各主控 `ready.json` 的PID、`status.json` 的online／reserved节点、`preflight.json` 和 `progress.json`，本轮阻塞时的占用者如下。这是当时的占用记录，非永久节点归属；未向这些controller发任何控制指令。

| 节点 | 实际占用controller及PID | 阻塞时原生预约 |
| --- | --- | ---: |
| public-Super-Server | `.worktree/t1-shared-20261114/items/fflags-regression-VCPOP_V/scheduler`，PID **1545010** | 32 |
| public-4090server | `.worktree/seg-fix-20261112/seg-evidence/remote-r15-load-available-1`，PID **2140930** | 16 |
| preston | `.worktree/seg-fix-20261112/seg-evidence/remote-r15-store-available-1`，PID **846483** | 16 |

本机本批preflight为worker `[Errno 11] Resource temporarily unavailable`，两远端明确为“节点被其他controller占用”；占用者身份由上述原生主控状态交叉确认，不能把本机报错误读为CPU或内存不足。ladder的controller不在活动占用者列表中，本轮阻塞来源已变成T1。

| 接续01结果 | 数量／状态 |
| --- | --- |
| 提交／实际启动 | 10／0 |
| 最终任务结果 | 10项均130、interrupted、cancelled=true、timed_out=false |
| 主控退出 | 125，真实基础设施阻塞 |
| 本批三节点最终预约 | 全部0 |
| 原始日志／诊断快照／payload记录／cache | 均未生成，只有预备输入链接 |

`execution_confirmed=true`只确认取消，不表示运行过模型。没有本批残留payload、脱离进程或等待脚本；没有进行无证据第二次提交。

### 对1–5题与方案排序的影响

| 问题 | 本回合新增证据 | 当前结论／未完成内容 |
| --- | --- | --- |
| 1 分叉热点 | 无模型执行，故无新pc级计数 | 原第1节为v7历史证据；本轮全符号vs E-cfg对照仍未测 |
| 2 合并成败 | 无新attempt／拒绝数据 | 原第2节静态障碍成立；因果可省路径比例仍未知 |
| 3 合并成本 | 无成功或失败区域的实际耗时 | 原第3节CPU采样仅说明历史热点；逐次查询数／规模／耗时分布仍未测 |
| 4 五维归因 | 10项都在启动前取消 | 不能判断单一维度还是组合主导；矩阵数值保持null／未测 |
| 5 真实终态及异常比例 | 无新接纳终态 | 原第5节的表示界／源码论证保留，不能补出全类数或全域异常比例 |

根因分类仍为：**(a)有源码和历史拒绝证据，(b)有历史CPU采样证据，(c)独立语义类别所要求的路径规模未量出**。缺少本轮实测，不新增贡献百分比，也不把节点阻塞归为模型慢因。第6节排序继续是“先IR常量／效应传播，再按成本确认重复证明与共享表示，再异常／死亡槽合流，最后守卫内存写”，依据仍是证据强度和风险，尚非实测收益排序；后续取得成本矩阵后再重排。

处理后证据：[接续01最终摘要](inputs/scheduler-resume-01-summary.json)、[占用者身份与状态快照](inputs/resume-01-live-controllers.json)、[status](runs/scheduler-resume-01/status.json)、[preflight](runs/scheduler-resume-01/preflight.json)、[problem](runs/scheduler-resume-01/problem.json)、[ended](runs/scheduler-resume-01/ended.json)、[十项结果](runs/scheduler-resume-01/results.jsonl)。

上文接续命令中的 `scheduler-resume-01` 现已实际执行，保留作本次命令记录；节点准入条件改变后若再运行，主控目录必须改为新的 `scheduler-resume-02` 或其他未使用目录，仍须在本回合持续轮询原scheduler至结束。没有新状态变化依据前不再重复提交。

## 2026-11-14 接续02–11：60分钟准入观察与收尾

**现成十项声明已按原scheduler间隔提交10次，实际isarch启动0项，没有新模型统计。** 前9次主控均因“所有节点不可用且已超过宽限期”返回125；最后一次在观察窗口到达后通过原生stop入口取消，入口／主控返回130。所有100个任务attempt都在启动前取消，不代表运行了100次模型；唯一诊断任务仍是原来的10项。二进制、IR、配置、batch.json和300秒外层预算均未改。

原定准入观察窗口为UTC **2026-11-13 22:51:19–23:51:19**（北京时间11月14日06:51:19–07:51:19）。最后一次状态轮询在23:51:49仍显示10 WAITING，23:52:01.190通过stop取消；本次轮询／取消收尾比名义截止晚42秒。实际时间如实记录，没有把它写成精确60分钟内完成。未写等待／排队脚本，未留脱离进程，未绕过或释放他人owner。

| 主控目录 | 入口退出码 | 十项结果 | 实际启动 |
| --- | ---: | --- | ---: |
| `runs/scheduler-resume-02` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-03` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-04` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-05` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-06` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-07` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-08` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-09` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-10` | 125 | 全部启动前取消 | 0 |
| `runs/scheduler-resume-11` | 130 | 全部启动前取消 | 0 |

### 最终占用者与切换过程

seg确实已退出，但并没有释放出能被本批主控取得的节点owner。窗口开始时，T1共享队列的 `fflags-target-FWVVTYPE`（PID4170516）持有三台节点，只在本机预约32核；4090／preston均预约0。它结束后，下一项 `fflags-target-VFUNARY0`（PID2903058）取得同样的三节点owner。最终核对时仍为：

| 节点 | 当前占用controller | 原生状态 |
| --- | --- | --- |
| public-Super-Server | `.worktree/t1-shared-20261114/items/fflags-target-VFUNARY0/scheduler`，PID2903058 | online=true，reserved=32 |
| public-4090server | 同上 | online=true，reserved=0 |
| preston | 同上 | online=true，reserved=0 |

**预约核数为0不表示节点owner已释放。** 原scheduler默认预检并持有所有纳入配置的节点owner，整个controller结束前仍可能排斥其他controller；这是本轮未准入的基础设施原因，不是LOAD／STORE的模型性能结论。另一个round10浮点controller也处于WAITING，不是当前持有节点者。未更改T1任务、节点锁、scheduler配置或保护规则。

本批所有主控已结束，三节点最终预约均0；各payload目录没有raw.log、diag.jsonl、command.json、payload-process.json、execution.json或cache，活动进程核对也没有本批controller。原始结果与上轮证据全部保留。

### 问题1–5与归因、排序的现行状态

| 问题 | 本轮实际新增模型数据 | 当前可给出的结论 |
| --- | --- | --- |
| 1 分叉热点 | 未测，不能填0 | 第1节仍是注明版本的历史热点；没有新pc级全量比较 |
| 2 合并成败 | 未测 | 第2节确认的合并障碍保留，无法由本轮量出可避免路径占比 |
| 3 合并成本 | 未测 | 没有逐次查询数、规模、成功／失败耗时分布或昂贵区域占比 |
| 4 符号维度 | 十项均未运行 | 无法判断单一维度或组合主导，矩阵数值保持未知 |
| 5 终态规模与异常占比 | 无新接纳终态 | 第5节的源码界／历史探针保留，全符号类数及异常比例仍未知 |

(a)仍有源码／历史拒绝证据，(b)仍有历史CPU采样证据；(c)所要求的不可避免路径规模仍未测。**本轮不能给三者追加新的贡献比例，也不能宣称完成了1–5题的实测诊断。** 第6节改进清单保持先常量／效应传播、再按成本减少重复证明、再异常／死亡槽合流、最后守卫内存写的证据与风险排序；没有实测依据重排为收益榜。统计汇总脚本 `inputs/analyze-runtime.py` 已准备，但没有把空日志分析成模型结果。

处理后证据：[完整观察窗口与逐次结果](inputs/resume-window.json)、[窗口初始占用者](inputs/resume-02-live-controllers.json)、[切换后占用者](inputs/resume-09-live-controllers.json)、[最终活动主控核对](inputs/resume-final-live-controllers.json)。逐次原生status／preflight／problem／ended／results均保存在表中对应主控目录。

本回合按用户的等待上限收尾，不继续重复提交。后续如节点owner准入条件改变，仍可使用原batch.json，但主控目录必须使用未存在的新名称，例如 `scheduler-resume-12`，不得覆盖02–11。
