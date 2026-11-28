# STORE 固定写根的跨段成本

## 结论

1. **跨段增长主要来自跨段携带的 PMP 匹配和访问成功守卫。** 第二段起，页表项返回值确实依赖前段的 RAM 写入。以 SD (2,4) 第二段首个 PTE 为例，展开后的定义图有 **124,521** 节点，保留 RAM 读取符号为叶时仍有 **124,206** 节点。地址计算和成功返回条件沿用此前 PMP 区间比较与权限分支。 [区间判断](../../sail-riscv/model/pmp/pmp_control.sail#L44) · [PTE 读回](../../sail-riscv/model/sys/vmem.sail#L103) · [表达式逐次表](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/expressions.tsv)
2. **两次 `finish_arrivals` 共 1.20 秒。** 前沿先为 2 条，随后为 1 条。其后为 **230** 条出口义务重放 **53,390** 个定义及输入事实事件，仅重放就用 **119.61 秒**。旧 600 秒档的末尾停在这一步，实时面板保留了上一个汇合位置。 [前沿与分组](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L48393) · [重放与检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L49959) · [义务准备源码](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/deferred_assertions.rs#L435)
3. **1,200 秒轻量档在 525.45 秒交付 (2,4) 根。** 同一冻结输入和上一轮二进制，关闭逐次化简剖析。另一次 600 秒原条件轻量对照在 **555.35 秒**交付。 [1,200 秒根出口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/LIGHT2/raw.log#L52295) · [600 秒对照汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/CONTROL2/summary.json)
4. **添加不重叠假设后，(2,4) 在 600 秒内交付，后段 PMP 仍慢。** preston 单跑用 **275.39 秒**交付，写侧 PMP 从 **2.19** 秒升到 **11.94** 秒。同节点配对中，原条件 **433.10 秒**、不重叠 **474.83 秒**，后段与首段写侧 PMP 的耗时比由 **5.10 → 6.20**。 [同节点配对数据](#不重叠假设) [不重叠单跑汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/NOALIAS/summary.json)

## 各段的读取与地址

下表括号内依次为原生 Z3 DAG 节点、展开定义图节点、可达的此前各段数据写事件数。每个 PTE 栏给出本段各次 `read_pte` 的成功载荷范围，条件成功的载荷也计入。展开图追溯真实的 SMT 定义和 RAM 读取等式，每个可达定义体计一次。同一图的剪切计数将 RAM 读取符号保留为叶。翻译地址在 `vmem_write_addr@121` 取成功译址的 `paddr`，写侧地址取 `pmpCheck@0` 的实参。 [采样点](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/segment_growth.rs#L131) · [图遍历](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/smt/segment_growth.rs#L112)

| 形状 | 段 | PTE 返回载荷 | 翻译 `paddr` | 写侧 PMP 地址 |
| --- | ---: | --- | --- | --- |
| (2,4) | 1 | 359–637／664–1,538／0 | 1,283／2,556／0 | 1,283／2,556／0 |
| (2,4) | 2 | 19,196–19,320／124,521–125,395／1 | 19,602／126,795／1 | 19,602／126,795／1 |
| (4,2) | 1 | 359–637／664–1,538／0 | 1,283／2,556／0 | 1,283／2,556／0 |
| (4,2) | 2 | 360–638／123,759–124,633／1 | 14,411／126,033／1 | 14,411／126,033／1 |
| (4,2) | 3 | 360–638／247,212–248,086／2 | 30,152／249,513／2 | 30,152／249,513／2 |
| (4,2) | 4 | 360–638／370,753–371,627／3 | 44,952／373,083／3 | 44,952／373,083／3 |

六个分段各有五个 PTE 成功载荷。第四段的五个 PTE、译址结果和写侧 PMP 入参来自 1,000 秒补测。600 秒详档只采到第四段的前三次 PTE 返回，因此对该档保留单独的原始记录。 [600 秒详档](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4R2/raw.log#L89109) · [1,000 秒补测第四段写侧](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4LONGR2/raw.log#L93366)

- SD (2,4) 第二段首个 PTE 的**读取地址**仍只有 337 个原生节点，与第一段首个 PTE 的 336 接近。读取**成功载荷**已携带此前权限守卫，原生图跳到 19,196 个节点，随后 `PPN_of_PTE(pte)` 用于下一级 `pt_base`，第二个 PTE 的读取地址达到 19,091。成功译址以译出的 `ppn` 拼页内偏移，`mem_write_value` 再把它送进 `phys_access_check → pmpCheck`。 [第二段首个 PTE](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L27471) · [下一级 PTE](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L30807) · [PPN 与下一级](../../sail-riscv/model/sys/vmem.sail#L114) · [物理地址拼接](../../sail-riscv/model/sys/vmem.sail#L420) · [写侧权限检查](../../sail-riscv/model/sys/mem.sail#L276)
- SD (2,4) 的写侧入口守卫原生图由 **17,136 → 32,394**，展开图由 **105,560 → 230,062**。第二段首个 PTE 保留 RAM 读取符号为叶时，`pmpRangeMatch` 的两个区间比较和 `pmpReadAddrReg` 的 `match_type` 分支三处合计 **45,458** 节点。PMP 每轮的 `NoMatch`、部分命中与权限允许结果形成继续和返回条件，并进入 `read_pte` 的成功载荷与后续译址。SD (4,2) 的四段写侧守卫原生图为 **17,136 → 32,079 → 46,866 → 61,675**。第四段首个 PTE 载荷有 **360** 个原生节点，展开 RAM 读等式和此前的数组版本后达 **370,753**。上述三处 PMP 来源合计 **136,374**，略过前三段的字节 `Store` 链、保留守卫后仍有 **370,356**。 [SD (4,2) 第四段 PTE](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4R2/raw.log#L79239) · [写侧入口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L44952) · [PMP 回合](../../sail-riscv/model/pmp/pmp_control.sail#L118) · [PMP 地址寄存器](../../sail-riscv/model/pmp/pmp_regs.sail#L70) · [读取权限分派](../../sail-riscv/model/sys/mem.sail#L215)
- 实际内存依赖是按字节的 `Select(Store(...), ...)`，中间可带合并后的 RAM 版本选择。SD (2,4) 第二段的每次成功载荷、译址及写侧 PMP 地址都能追到首段写入版本 `45739`。只在图统计中略过该分段写的 `Store` 节点、保留原有守卫，第二段写侧地址由 **126,795 → 126,771**，差 24 个节点。这个图统计保留了控制条件，也保留了实际执行的约束与内存语义。 [首段 RAM 写](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L24409) · [RAM 读取等式](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/memory/sequential.rs#L229) · [字节 Store 链](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/memory/sequential.rs#L265) · [RAM 版本合并](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L832)

在 (4,2) 的 1,000 秒补测中，四次写侧 PMP 均走 **64 轮**，单次耗时依次为 **4.00、16.59、30.07、45.52 秒**。 [补测逐次 PMP](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/pmp.tsv)

## (2,4) 的根末尾

详细档在该站点两次进入 `finish_arrivals`，两次到达点均为已装载 IR 的 `vmem_write_addr@298 End`。下表只计逻辑臂可见的事务缓冲事件，共享前缀可能出现在多条前沿中。三条记录的寄存器写集均为 `mip`、`mtime`、`mtimecmp`、`tlb`。到达 `End` 时通过返回槽交付值，调用者局部值由调用栈恢复。 [两前沿记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L48393) · [汇合后一前沿](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/raw.log#L48396) · [End 槽处理](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_engine.rs#L879)

| 汇合进入／臂 | 总事件 | SMT／RAM 读／RAM 写／寄存器读 | RAM 版本 | 守卫原生节点 | 返回状态 |
| --- | ---: | --- | ---: | ---: | --- |
| 第一次／8 | 78,079 | 52,905／5／2／41 | 92,004 | 32,394 | 成功真值或访问异常 |
| 第一次／7 | 68,004 | 45,973／5／1／41 | 45,749 | 32,395 | 访问、对齐或页异常 |
| 第二次／258 | 78,139 | 52,959／5／2／41 | 92,093 | 18,917 | 已带守卫的成功值与异常载荷 |

| 该站点的两次汇合 | 次数 | 独占墙钟 |
| --- | ---: | ---: |
| 分组试探 | 2 次进入，1 次 pair 成功 | 1.667 毫秒 |
| 独立守卫构造 | 0 | 0 |
| 原生化简 | 219 | 1.154 秒 |
| 结果构造 | 2 | 11.714 毫秒 |
| 其余与前沿采样 | 2 | 30.900 毫秒 |

一次成功的 pair 试探为 **1.072 毫秒**。旧档的同站点计时也是两次，含 DAG 观察合计 **3.436 秒**。旧档最后一次 PMP 在 **487.67 秒**返回，约 **513.35 秒**已从区域执行返回并进入义务准备，截止前剩余 **86.65 秒**都在该阶段，期间已计 **55.96 秒**原生化简，未进入原生可满足性检查。 [本轮独占分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/simplify-joins.json) · [旧档独占分账](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/baseline-SD2-summary.json) · [旧档义务入口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/SD2/raw.log#L53187)

详档的义务准备共 **127.24 秒**，重放 **119.61 秒**，检查阶段 **7.52 秒**，其中原生 Z3 检查 **5.91 秒**。交付阶段另用 **89.66 秒**，其中原生化简 **80.33 秒**。1,200 秒轻量档重放 **134.48 秒**，交付阶段另有一条来自 PTE 可写蕴含可读断言的失败前沿检查，原生 Z3 用 **109.33 秒**返回 `Unsat`。 [详档阶段](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/summary.json) · [轻量档义务检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/LIGHT2/raw.log#L50051) · [轻量档失败前沿检查](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/LIGHT2/raw.log#L52287) · [Sail 断言](../../sail-riscv/model/sys/vmem_pte.sail#L143) · [失败前沿检查入口](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/region_merge/parallel_errors.rs#L102)

## 不重叠假设

只在 (2,4) 的固定任务中加入诊断断言。每次真实的 4 字节 STORE RAM 写检查该路径已登记的 8 字节 PTE 读取，每次后续 PTE 读取也检查此前 STORE 写。区间按 64 位模地址比较，先前事件的守卫随约束保留。preston 档第一、第二次写分别核对 **5、10** 个 PTE 读取，第二段的 **5** 次 PTE 读取各核对 **1** 次先前数据写。冻结配置关闭 PTE A/D 自动写回。 [断言与守卫](../../.worktree/isla-s1-effect-defer-20261128/isla-lib/src/executor/segment_growth.rs#L183) · [逐次断言记录](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/NOALIAS/raw.log#L23454) · [冻结配置](../../.worktree/isla-s1-effect-defer-20261128/artifacts/store-pair/B/scenario.toml#L56)

| 同节点配对（public-Super-Server） | 根墙钟／状态 | 首段写侧 PMP | 第二段写侧 PMP | 后段／首段 | 出口义务原生检查 |
| --- | --- | ---: | ---: | ---: | ---: |
| 原条件 | 433.10 秒／完成 | 4.06 秒 | 20.75 秒 | 5.10 | 7.18 秒 |
| 不重叠 | 474.83 秒／完成 | 3.86 秒 | 23.94 秒 | 6.20 | 53.29 秒 |

配对在同一调度任务中依次执行两次，使用同一二进制和 600 秒根预算。两档均为 **8 次 PMP，每次 64 轮**。两档第二段首次 PTE 检查分别为 **4.11、4.13 秒**，其后四次 PTE 检查分别为 **20.71–21.46、21.05–21.87 秒**。加断言后写侧第二次扫描增加 **3.19 秒**，根墙钟增加 **41.73 秒（9.6%）**，其中出口义务的原生检查就增加 **46.11 秒**。该组结果未测到正向耗时收益。非重叠断言使所触及的字节区间互斥，数组 `Select/Store` 的编码与权限守卫仍参与执行。 [原条件根出口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/PAIRED/control/raw.log#L51282) · [不重叠根出口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/PAIRED/noalias/raw.log#L51799) · [逐次 PMP](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/pmp.tsv) · [配对任务](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/PAIRED/task.json)

## 运行与原始数据

固定入口沿用 SD task 273 的 `execute@881 → vmem_write@22 → vmem_write_addr@106`，分段条件沿用已验证的返回对约束。全档 `-T 64`，scheduler 自动选节点。轻量档使用上一轮的冻结二进制，详细档只计化简时间，逐次 DAG 遍历仅发生在本轮指定的 PTE、物理地址及守卫观察点。 [原分段实验](result-split-by-segments.md) · [二进制哈希](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/binaries.sha256) · [冻结 IR 与配置哈希](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/provenance.sha256)

探针提交留在本地 `probe/segment-growth-20261128`。本机首个轻量任务补齐输入链接后成功启动。详细档首次遇到合成 IR 位置的诊断错误，修正后两项专项测试及 `cargo fmt --check` 通过。根交付和进程退出分开记录，交付后沿用上一轮最多 120 秒的缓存发布窗口。 [探针提交](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/probe-r2-commit.txt) · [详细档初始错误](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2/raw.log#L3802) · [专项测试](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/test-final.log) · [调度结果](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/scheduler/results.jsonl)

(4,2) 的 1,000 秒补测采齐四段数据，根在出口义务准备阶段耗尽预算。处理 **562** 条义务需重放 **155,061** 个定义及输入事实事件，截止前原生检查为 0。全部调度项已到终态，调度器退出 0，各进程组均完成清理。 [补测义务入口](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4LONGR2/raw.log#L97695) · [补测末次采样](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4LONGR2/raw.log#L101773) · [调度终态](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/scheduler/ended.json)

| 数据 | 原始记录 |
| --- | --- |
| 逐个表达式的依赖、剪切节点数、写版本与地址 | [表达式 TSV](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/expressions.tsv) · [两段汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL2R2/summary.json) · [四段汇总](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/DETAIL4LONGR2/summary.json) |
| PMP 逐次耗时、层次与调用栈 | [PMP TSV](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/pmp.tsv) |
| 核验及完整调度退出 | [批次与任务](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/scheduler/queue.json) · [调度结果](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/scheduler/results.jsonl) · [同节点配对退出](../../.worktree/isla-s1-effect-defer-20261128/artifacts/segment-growth/PAIRED/pair-result.json) |
