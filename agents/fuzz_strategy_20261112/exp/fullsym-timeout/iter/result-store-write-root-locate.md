# STORE 写根卡点定位

**先追主线六条路径在物理地址对齐判定之后发出的六次原生 Z3 检查。** 合入后 `e80727c4` 的这六次检查同时在途，到限收尾共登记 **7,457.61 线程秒**，最长 **3,043.09 秒**。六条路径最后一次可定位的返回都是 `sys/mem.sail:42` 的物理地址对齐判定。旧主线 `f0d13cf2` 同样有六次这样的尾段检查，共 **8,691.45 线程秒**。两场都缺这最后六问的开始事件和公式，具体查询点仍需补采。 [合入后终场计数][merged-final] · [旧主线终场计数][base-final] · [物理地址对齐][alignment]

**PM 放行后耗在大写根内部。** 三根各推进到约 102 万步，最后登记在 `clint_store` 的 `MTIME_BASE` 地址与 8／4 字节宽度分派附近。每根还至少有两段共约 **1,963–2,043 秒**停留在 `translateDataAddr@6 / fold_exit_frontiers` 的同一步数登记上。三根从入根到整场停止都没有原生 check 入账，也都没进入根出口认证。原来的 `StateEffect` 则来自静态扫描把普通 STORE 跳过的 `match_reservation` 当成有状态原语。PM 已把这项拒绝降到 0，但两小时正常终态从主线 23 条降到 1 条。 [PM 在途根][pm-last] · [PM 终场计数][pm-final] · [逐根及逐叶对照](result-pm-2h-1126.md#store-逐根对照) · [拒绝指令][reservation-ir]

## 主线六条 ProgramStop 路径

三场使用同一份冻结 RV64D／VLEN128／ELEN64 IR 和 STORE 场景，本机 T64、Z3 5.4.0、逐路径与程序预算各 7,200 秒、scheduler 外限 7,500 秒。两场主线均有 141 个成功根、13 个拒绝根、3 个部分提交前缀，发布的 23 条正常终态签名相同。两份 manifest 各计 6 条 `ProgramStop`。末次探索期内存快照各有 6 个活动执行、0 个排队任务、0 个在途合并尝试。按各自运行的日志还原路径，task 273／274／275 分别对应编码入口 0／1／2。 [合入后实参][merged-cmd] · [旧主线实参][base-cmd] · [PM 实参][pm-cmd] · [合入后清单][merged-cache] · [旧主线清单][base-cache] · [合入后快照][merged-memory] · [旧主线快照][base-memory]

六条路径最近一次外层写根拒绝都是 `execute@881 → vmem_write@22 → vmem_write_addr@106`。入口是译址结果的 `Err`／`Ok` 分派（Sail `vmem_utils.sail:239:6`），拒绝发生在 `@135`。通过同线程 `attempt_end` 和前后查询事件将拒绝与路径相连。全场另有 3 次从 `@218` 的写入结果分派尝试准入，涉及 task 273／274／276。下表只认定每条路径最近一次可对应的外层回退，历史日志未保存逐路径完整祖先树。 [原始拒绝事件][merged-reject] · [冻结入口 IR][write-entry] · [写入结果分派 IR][write-result] · [路径与线程对账][evidence]

| task／段号／线程 | 合入后末次进度的签名 | 拒绝的写根尝试 | 末次 `PATH_ACCOUNT` 登记位置 | 进度登记约在第几秒／距到限多少秒 | 该段步数曲线，括号为路径累计活动秒 |
| --- | --- | ---: | --- | ---: | --- |
| 273／294／21 | `c4bf50a4ee135d14` | 86304 | `vmem_write_addr@184`，`vmem_utils.sail:262:35`，写值切片 | 3768／3432 | 324,785 (1300) → 556,874 (3195) → 601,537 (3719) |
| 273／297／24 | `c6cb4f878b0d2d2b` | 87731 | `vmem_write_addr@121`，`vmem_utils.sail:245:8`，准备检查 STORE 条件 | 3754／3446 | 556,875 (3413) → 601,434 (3688) |
| 273／299／26 | `514141b1654013d6` | 95966 | `translateDataAddr@13`，`vmem_utils.sail:127:7`，译址成功臂 | 4148／3052 | 324,959 (2487) → 556,875 (4066) |
| 274／296／23 | `eb835965baa86d1d` | 83528 | `pmpReadAddrReg@40`，`pmp/pmp_regs.sail:75:2`，读取 PMP 地址寄存器 | 3718／3482 | 324,785 (1376) → 556,875 (2714) → 601,882 (3670) |
| 274／298／25 | `d338c2950755c5ae` | 89159 | `translateDataAddr@67`，函数末尾 `end`，返回范围为 `vmem_utils.sail:125–144` | 3715／3485 | 556,875 (3551) → 601,426 (3653) |
| 275／295／22 | `3cdd01eda329ba14` | 75052 | `range_subset@12`，`core/range_util.sail:22:2`，区间包含比较 | 3706／3494 | 324,785 (1346) → 556,872 (2437) → 644,782 (3660) |

`PATH_ACCOUNT` 只在路径活动时间越过 60、120、…、3,600 秒等地标后遇到执行安全点时登记。活动时间沿分叉继承，和整场时钟有几十秒偏移。表中的整场秒数用同线程相邻带时间戳的事件估算，段 294／297 另用上一个同段地标校准；按秒取整。签名是对应地标上的值，段 298 在旧主线的共同前段也是 `d338c2950755c5ae`，旧主线在推进到同次 `@106` 的成功臂后登记为 `7c7cd1d3fc85db90`。两场六条路径的登记与根尝试号均可按行号复核。 [地标代码][account] · [合入后原始地标][merged-progress] · [旧主线原始地标][base-progress] · [对账表][tables]

`PATH_ACCOUNT` 只登记当前 Sail 函数和 PC。对 `translateDataAddr`，同线程的写侧调用链为 `execute@881 → vmem_write@22 → vmem_write_addr@94 → translateDataAddr`。对 `pmpReadAddrReg`，紧邻样本的下一次根启动把它定位在 `vmem_write_addr@213 → mem_write_value@0 → mem_write_value_meta@7 → mem_write_value_priv_meta@20 → checked_mem_write@1 → phys_access_check@1 → pmpCheck@77 → pmpReadAddrReg`。对 `range_subset`，同线程下一条根启动给出下面的 PMA 调用链。三个已在 `vmem_write_addr` 内的登记则直接接在 `execute@881 → vmem_write@22` 下。 [译址栈][translate-stack] · [PMP 栈][pmp-stack] · [PMA 栈实例][pma-stack]

**六条路径在最后一次步数登记后仍有进展。** 两场各六条线程的末段都记录了 `range_subset@13` 独立根成功，随后依次返回 `pma.sail:112` 的分支可行性检查、`range_util.sail:22` 的三个布尔检查及 `mem.sail:42` 的布尔检查。末段 `range_subset@13` 根记录的 PC 调用链为 `execute@881 → vmem_write@22 → vmem_write_addr@213 → mem_write_value@0 → mem_write_value_meta@7 → mem_write_value_priv_meta@20 → checked_mem_write@1 → phys_access_check@3 → pmaCheck@1 → matching_pma@18 → matching_pma_bits_range@23（递归）→ @21 → range_subset@13`。配合同线程查询次序和冻结 IR，最后可定位的返回是这次 `pmaCheck` 在 Sail 第 87 行调用 `is_aligned_paddr` 时判断 `unsigned(addr) % width == 0`。实际停止的下一次检查缺少逐笔位置和调用栈。 [合入后末段样例][merged-tail] · [旧主线末段样例][base-tail] · [PMA 对齐调用][pma-alignment] · [对账明细][evidence]

## 六条路径的时间分布

下表是 `e80727c4`。最后返回到限的间隔可近似表示每条路径最后一问的墙钟。终场汇总提供六问的精确总量与最大值，逐笔分配只能估计。 [末期与终场计数][merged-final] · [查询日志开关][query-log] · [对账明细][evidence]

| task／段号 | 末次地标的累计 SMT 记账（秒） | 地标之后、到限前已记录返回的原生 check，次数／线程秒 | `mem.sail:42` 最后返回时刻／该次 check 耗时（秒） | 返回之后至到限（约秒） |
| --- | ---: | ---: | ---: | ---: |
| 273／294 | 3,047.08 | 17／2,725.14 | 6,523.45／417.74 | 677 |
| 273／297 | 3,287.74 | 17／2,518.41 | 6,616.49／327.23 | 584 |
| 273／299 | 3,761.81 | 22／2,141.74 | 6,769.42／6.08 | 431 |
| 274／296 | 2,985.37 | 14／2,619.14 | 6,361.50／475.31 | 838 |
| 274／298 | 3,269.34 | 21／1,270.77 | 5,309.86／10.90 | 1,890 |
| 275／295 | 2,980.10 | 5／448.45 | 4,156.05／5.24 | 3,044 |

- **原生 Z3 check。** 落在最后地标之后且停机前有逐笔返回的 96 次共 11,723.64 线程秒。其中 `range_util.sail:22` 为 7,297.57 秒，`pma.sail:112` 为 2,133.39 秒，`mem.sail:42` 为 1,242.51 秒。第 478 次快照到终场，`outside_smt` 由 354 次增至 360 次，新增 7,457.61 秒，模型求值计数不变。六条线程从最后返回到到限的间隔加总约 7,463.22 秒，相差约 5.61 秒。最长原生调用 3,043.09 秒与 task 275 的约 3,044 秒空窗对应。旧主线相同口径为已返回 92 次／11,143.14 秒，收尾新增 6 次／8,691.45 秒，对应的空窗总和约 8,697.11 秒。到限开始后，逐笔探针会抑制输出，累计计数仍接收检查返回，且执行器不为 `ProgramStopped` 输出终态路径分账。 [合入后计数][merged-final] · [旧主线计数][base-final] · [计数源码][query-log] · [停止后的路径分账源码][end-account]
- **普通推演。** 到各自最后地标为止，六条路径的互斥分账合计 22,455.62 路径秒。其中 SMT 包装层（含模型求值）19,331.43 秒，占 86.1%。其余为解释器 212.19、汇合 112.01、帧 42.28、事件 5.17、日志 5.71、求解器准备 2,746.81 秒。每条路径都含从父路径继承的公共前缀，不能把这些合计当成整场实际 CPU 时间。地标之后普通推演的独立分账没有数据。 [分账字段定义][account] · [六条路径的数据][evidence]
- **`Z3_simplify`、`Z3_substitute`、有限域、错误叶认证。** 六条路径均没有逐项时间数据。解释器、求解器准备等桶内包含其他调用，有限域还可能调用前两项，不能用残差倒推。两场主线 manifest 均为 0 条已发布执行错误叶，日志能观察到过程中的过滤和部分前缀认证，无法从叶数换算认证耗时。两场没有配套的尾段线程栈。旧版带栈短测的样本涉及不同版本和阶段，仅供选择采样点。 [主线缓存清单][merged-cache] · [旧版 STORE 采样](result-within-clint.md#store-基线)
- **第 243 行已不是这六条路径的最终卡点。** 合入场全场该处仍有 10 次已返回 `CheckSat`，共 911.61 线程秒，最长 422.96 秒，带假设的成对解包查询为 0。旧场 25,195.03 线程秒的问题和 UW 的守卫复用收益仍按各自版本成立。 [本轮原始日志][merged-raw] · [旧查询分析](result-query-243.md) · [UW 对照](result-unwrap-reuse.md)

## PM 放行后的三个写根

三个在途根的父链均为 `execute@881 → vmem_write@22 → vmem_write_addr@106 → checked_mem_write@6 → checked_mem_write@13 → mmio_write@2 → clint_store`，中间省略普通函数调用帧。Sail 源码由 `checked_mem_write` 的物理访存检查和 MMIO 分派进入 `mmio_write`，再由 `within_clint` 选择 `clint_store`。周期快照 478 约在探针时钟第 7190 秒，其上层根位置和最内层尝试的登记如下。 [父子尝试链][pm-last] · [写入分派][checked-write] · [MMIO 分派][mmio]

| task／编码／根尝试 | 根内墙钟（秒） | 末次有步数登记的站点 | IR 步数／活动分叉 | 同链最深在途尝试 | 登记距快照／距 7200 秒（约秒） |
| --- | ---: | --- | ---: | --- | ---: |
| 273／0／33529 | 7,010.98 | `clint_store@119 / finish_arrivals`，`platform.sail:174:12`，`MTIME_BASE` 且宽度 4 的判断 | 1,017,092／19 | 126634，`@128 / admission`，第 174 行完整条件分派 | 200.23／210 |
| 274／1／48996 | 6,816.96 | `clint_store@101 / finish_arrivals`，`platform.sail:168:12`，`MTIME_BASE` 且宽度 8 的判断 | 1,016,576／18 | 126616，`@110 / admission`，第 168 行完整条件分派 | 554.50／565 |
| 275／2／36587 | 6,947.59 | `clint_store@119 / finish_arrivals`，`platform.sail:174:12`，同 task 273 | 1,017,092／19 | 126625，`@128 / admission`，同 task 273 | 237.77／248 |

这里的 `finish_arrivals` 在入口记录分支 PC，随后准备和构造状态汇合。三根都在不到 0.1 秒后登记了更深一层的 `admission`。该标签是尝试创建时的初始位置。普通 IR 进度每 256 步才采一次，也会在部分操作入口更新。日志因此把末段缩小到 CLINT 条件分派、下一层准入及其臂内执行，缺少 CPU 栈来区分准入扫描、汇合、守卫重写、有限域、原生化简或代入。第 168／174 行的真臂分别整写 `mtime` 和更新其低 32 位，再调用 `clint_dispatch`。末段停止记录涉及 `@271`（整写）和 `@239`（更新低位时的位段操作），仍无法从这些记录读出已提交的寄存器写或单个原语耗时。 [第 168 行 IR][clint8] · [第 174 行 IR][clint4] · [终场内层记录][pm-unwind] · [采样实现][pm-sampling] · [汇合入口][pm-join]

三根曾继续推进，耗时也跨多个阶段。例如 task 274 的根内步数为 **323,516**（约 453 秒）→ **646,826**（约 1,354 秒）→ **970,237**（约 4,055 秒）→ **1,016,576**（约 6,307 秒）。三个根都在 `translateDataAddr@6 / fold_exit_frontiers` 的 646,826 步登记上停留至少 624–646 秒，在 970,237 步登记上再停留至少 1,339–1,410 秒。最终这轮 `clint_store@18 / finish_arrivals`（第 144 行 MSIP 首个地址判断）的同一步数登记又保留了至少 772–798 秒，之后才到达 `@101` 或 `@119`。这些是多份快照对同一次登记的下界，可用于排序阶段，不能充当互斥的函数计时。 [根轨迹][evidence] · [MSIP 判定 IR][clint-msip]

每个长根的 `execute_start` 之后到整场停止均无逐笔原生 check，未见 `execute_end` 或出口认证。最后几个周期到终场全局 check 计数恒为 95，区域外恒为 75，末段没有同主线一样在停止时返回的大查询。三个任务的末次内存样本各有约 **971 MB 缓冲事件、185 MB 事件守卫、25 层保存点**，估算覆盖 Rust 侧数据且各项可能重叠。已有同版 600 秒短窗的 56 个区域执行器栈样本中，53 个经过原生化简，24 个正在具体化位向量长度，其中 19 个在把候选输入代入路径断言。该短窗只覆盖根内早段，无法把这些比例套给两小时 CLINT 后段。 [PM 终场计数][pm-final] · [PM 内存样本][pm-memory] · [短窗栈归类][pm-short-stack]

**22.19 秒完成的编码 3／task 276（attempt 30675）在根内只走了 46,217 步。** 记录了 63 次 PMP 循环折叠，`checked_mem_write` 只出现 `@0/@1` 两条已登记指令，没有 `pmaCheck`、`mmio_write` 或 `clint_store` 的根内步数。根执行约 17.64 秒，27 项延后义务的认证记录 4.26 秒，原生 check 1.61 秒，随后提交。其他三个编码的根会继续到 `checked_mem_write@6/@13` 的物理访存结果和 MMIO 分叉，并积累多个译址和设备分派前沿。现有日志能确定快根在哪一层提早交付。快根和慢根当时的物理地址、访存宽度值及各臂可行性没有逐根状态记录，不能由快根的一叶推出长根的 CLINT 臂可裁掉。缓存回查显示这一叶为编码 3 的正常终态，随成功写根记录交付。 [快根执行与认证][pm-fast] · [快根步数分布][pm-fast-sites] · [缓存叶对照][pm-leaves]

## @135 的 StateEffect 与 Carbon P6

`vmem_write_addr@135` 执行的是 `match_reservation(bits_of(paddr))`，Sail `vmem_utils.sail:246:21–54`。冻结场景的 `[const_primops]` 将它配置为 `"undefined : %bool"`。加载时它成为 `PrimopReset(Uninit)`，主线把这种配置值统一标成 `WritesState`，区域准入据此报 `StateEffect`。如果调用执行，它只在求解器内生成一个新鲜布尔符号。这里没有触发寄存器或内存写，也没有到两臂后态兼容性检查。 [冻结配置][config] · [IR 指令][reservation-ir] · [主线效应分类][effect] · [主线准入检查][admission]

普通 STORE 在 `base_insts.sail:323` 传入 `res=false`，`vmem_write@22` 原样转发。冻结 IR 先执行 `jump zres`，false 直接绕过 `@135`。从 `@106` 与 `@218` 起对这条循环做的既有控制流复核也都确认 `@135` 不可达。因此 **P6 的 6A（识别可回滚的新鲜声明）和 6B（按具体实参剪掉死臂）都吻合**。历史单提交对照将放行定位到 `0aab0113`，该提交同时做了两项。两小时 PM 对照说明解除准入会把时间转到更大的在途写根，P6 对旧场重做译址的约 5,500 秒为重叠根耗时之和，整体可节约墙钟尚未证实。P6 的循环差量汇合也没有本场分账支持。 [普通 STORE 调用][store-sail] · [参数转发 IR][write-wrapper] · [实参特化复核](result-merge-complete.md#store-热点复核与实参特化候选对照) · [单提交定位][pm-admit] · [Carbon P6][p6]

## 下一步最小探针

1. **先固定主线 `e80727c4` 的 task 275、编码入口 2、段签名 `3cdd01eda329ba14`，最近的回退是 `@106`。** 它独占合入场最长的约 3,043 秒末问，自身最后一次对齐检查只用 5.24 秒，便于把完成事件与下一问拆开。起点取 `pmaCheck → is_aligned_paddr` 返回附近的同一约束前缀和分支，保留原 IR、配置、断言顺序。采查询开始及结束的 task、线程、路径签名、Sail 栈、PC、用途、断言和临时假设，并保留整场停止时的记录。先捕获实际查询，再决定能否用局部守卫或约束切片缩小 Z3 输入。以 4090／T32、程序 60 秒／外限 75 秒起步，必要时放至 120／140 秒。固定前缀后开始计时，对照保持相同线程数。 [合入场 task 275 末次返回][task275-last] · [冻结输入与实参][merged-cmd]
2. **PM 若继续查，固定 `1ffb6e09` 的 task 274／编码入口 1，直接从 `clint_store@110` 尝试的前态或其前一地址判断开始。** 该处分支进入后约 565 秒无新登记，最适合分开测准入、状态汇合与符号操作。用同样的 60／75 秒起步和 120／140 秒上档，在同一线程内按 1–2 秒取活跃栈，记录 `phase`、原生 check 进出、`Z3_simplify`、`Z3_substitute`、有限域入口及错误叶认证的调用数和独占计时。同步记录活跃臂、定义／守卫数量和未认证义务数。短窗能区分大守卫重写与框架状态处理时即可收尾。 [PM 末次快照][pm-last] · [现有采样实现][pm-sampling]
3. **起点缺失时先补采，再做固定点短窗。** 三份 partial 缓存只保存已发布叶，现有产物中未找到这两个在途点可直接恢复的前态或公式。可以先查已发布兄弟路径是否保存同一 PC、调用链和分叉前缀，核对实际分支守卫后再用于恢复；不满足时需在独立诊断版对指定点留检查点及查询。若只能从整条指令开头启动，前述 1–2 分钟用于验证采集和捕获入口，无法覆盖数千秒后的现场。后续是否放宽采集窗口由入口命中情况决定。重放的 Z3 上下文也需区分新建与原场已有增量搜索状态。 [合入后清单][merged-cache] · [PM 清单][pm-cache]

本轮只读核查已结束。产物为本报告和指定工作树内的 Python 提取脚本及中间数据。三场原始日志和缓存未改动。未启动新实验或 scheduler 任务，未构建、运行 isarch、修改源码或状态文件，也未提交。 [提取脚本][extract] · [对账脚本][tabulate] · [逐条证据][evidence]

[merged-cmd]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/command.json
[base-cmd]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/command.json
[pm-cmd]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/command.json
[merged-cache]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/cache/STORE/manifest.json
[base-cache]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/cache/STORE/manifest.json
[pm-cache]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/cache/STORE/manifest.json
[merged-memory]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300638
[base-memory]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/raw.log#L300740
[pm-memory]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L340372
[merged-final]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L300830
[base-final]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/raw.log#L300932
[pm-final]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L340576
[merged-raw]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log
[merged-reject]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L77945
[merged-progress]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L244237
[base-progress]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/raw.log#L246247
[translate-stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L258019
[pmp-stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L240693
[pma-stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L291841
[merged-tail]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L295084
[base-tail]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/raw.log#L284609
[task275-last]: ../../../../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/raw.log#L259029
[pm-last]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L340341
[pm-unwind]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L340392
[pm-fast]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L73417
[pm-fast-sites]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store/raw.log#L73429
[pm-short-stack]: result-merge-complete.md#L1214
[pm-admit]: result-merge-complete.md#L451
[p6]: ../agy/carbon-repeat-rounds-1.md#L339
[pm-leaves]: ../../../../../.worktree/isla-pm2h-20261126/artifacts/store-leaf-comparison.json
[write-entry]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L58839
[write-result]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L58951
[write-wrapper]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L59093
[reservation-ir]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L58863
[clint-msip]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L51949
[clint8]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L52032
[clint4]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir#L52050
[config]: ../../../../../.worktree/isla-long2h-20261126/artifacts/store-path7200/scenario.toml#L61
[account]: ../../../../../.worktree/isla-long2h-20261126/isla-lib/src/executor/stats/path_account.rs#L216
[end-account]: ../../../../../.worktree/isla-long2h-20261126/isla-lib/src/executor.rs#L1318
[query-log]: ../../../../../.worktree/isla-long2h-20261126/isla-lib/src/smt/z3_timeout.rs#L165
[effect]: ../../../../../.worktree/isla-long2h-20261126/isla-lib/src/primop/effects.rs#L337
[admission]: ../../../../../.worktree/isla-long2h-20261126/isla-lib/src/executor/region_summary.rs#L313
[pm-sampling]: ../../../../../.worktree/isla-pm2h-20261126/isla-lib/src/executor/stats/merge_timing.rs#L300
[pm-join]: ../../../../../.worktree/isla-pm2h-20261126/isla-lib/src/executor/region_engine.rs#L397
[alignment]: ../../../../../sail-riscv/model/sys/mem.sail#L41
[pma-alignment]: ../../../../../sail-riscv/model/sys/mem.sail#L82
[checked-write]: ../../../../../sail-riscv/model/sys/mem.sail#L275
[mmio]: ../../../../../sail-riscv/model/sys/platform.sail#L350
[store-sail]: ../../../../../sail-riscv/model/extensions/I/base_insts.sail#L323
[extract]: ../../../../../.worktree/isla-load-long-20261126/artifacts/store-write-root-locate/extract.py
[tabulate]: ../../../../../.worktree/isla-load-long-20261126/artifacts/store-write-root-locate/tabulate.py
[evidence]: ../../../../../.worktree/isla-load-long-20261126/artifacts/store-write-root-locate/evidence.json
[tables]: ../../../../../.worktree/isla-load-long-20261126/artifacts/store-write-root-locate/tables.txt
