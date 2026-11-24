# 两小时 LOAD 的五个长根停在哪里

**五个长根都走到了第二轮访存。到 7200 秒，外层 `checked_mem_read@13` 仍在推演；日志最后标出的五次 `MemoryOpResult_add_meta<b>@1` 汇合已经成功返回，每次整个区域只用了 69–102 毫秒。** 五个根最后一次更新位置后，第 6600 秒的栈仍采到三个线程在 Z3 化简、一个在释放化简前的表达式、一个在做代入。末段可以定位到这些操作，现存栈的深度还不足以将它们逐一归给第二轮 RAM 读长。 [冻结运行与配置](result-load-2h-relaxed.md) · [逐根计时、汇合差分和栈地址][evidence] · [6600 秒原栈][stack66]

**优化顺序是先用已合入的增量重写测同一段，再验证读长域保留 V。** 首轮有直接分账，五根各用 424–444 秒做化简；第二轮的页表和权限处理还采到了分支候选排除所用的代入。V 能否省掉末段数百秒，取决于第二次求读长是否真的耗在那里。单纯优化元数据汇合或增加 worker，现有数据支持的收益都很小。 [增量对照](result-incremental-rewrite.md) · [V 的两轮夹具及真实 LOAD](result-scalar-domain-persist.md)

## 五个根的时间线

原场为 4090、Isla `f3f3da2e`、LOAD、`-T 48`，程序及逐路径预算均为 7200 秒。七个 task 先后完成 `translateDataAddr@6`。随后在 `vmem_read_addr@149`，task 279、276 分别用 227.9、222.5 秒成功返回，两者的根退出事件都报 `last_completed_round=0`。其余五个各走过一次该函数的外层回边，第二轮到限仍未返回。最后留下 6 条正常终态，无逐路径超时丢弃，无完整 DAG。 [根事件][roots] · [原始统计][raw]

下表的时间单位为秒，均约自程序启动起算。根入口和回边取程序内 `execute_start`、`round` 时钟。按 `task + call_instance` 与根事件交叉匹配，两套日志的 attempt 编号空间不同。首轮 RAM 一列用夹住读长记录的相邻快照给区间。后两列位置用终止快照对齐 7200 秒，再减去位置年龄，精度约一秒。原报告的根入口取监督器约五秒一次的轮询，故会稍晚。 [逐行提取方法][inspect] · [原始根事件][roots]

| task／根 attempt／call_instance | 根入口 | 首轮 RAM 读长 | 首轮回边，进入第二轮 | 第二轮回到 @149 折叠退出前沿 | 末次登记 | 到限时该位置年龄／根龄 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 274／64396／491 | 1257 | 1700–1716 | 2052 | 5419 | 6309 | 891／5943 |
| 275／67412／477 | 1452 | 1866–1882 | 2223 | 5460 | 6350 | 850／5748 |
| 277／64403／499 | 1368 | 1791–1807 | 2131 | 5426 | 6283 | 917／5832 |
| 278／64399／465 | 1291 | 1730–1746 | 2054 | 5265 | 6121 | 1079／5909 |
| 280／67987／495 | 1494 | 1927–1943 | 2256 | 5559 | 6459 | 741／5705 |

- **首轮读到了 RAM。** 五个根分别在冻结 IR 文件 22 第 182 行登记一次读长检查，均为 65 个候选、36 个越界、暂留 4 个并登记范围义务。IR 的 `sail_mem_read@77` 调用 `read_mem`，返回到 `@78` 拼结果；五根之后都到达外层 `@271 → @115`，各记 45,356 步。首轮经过此读后位置可由控制流还原。原日志没有逐指令打印五条 `@78`。 [冻结 IR 的读调用][iram] · [首轮检查与义务][range1] · [首轮回边][round1]
- **第二轮的大部分时间在最后一次登记之前。** 回边后再次从 `@137` 调地址翻译。五根首次采到 `pt_walk@43` 在约 2331–2538 秒，`add_to_TLB@7` 在约 3751–4008 秒；随后还见权限及 PMP 处理。五根到 `@149 / fold_exit_frontiers` 都是 327,570 步。以 task 274 为例，从首轮回边到末次登记约 4257 秒，之后才是最后 891 秒。 [逐根位置和固定时间点][evidence] · [冻结 IR 的外层分支与循环][iloop]
- **第二轮的 RAM 读长返回仍待定位。** 到限时每根打开的区域链相同：`vmem_read_addr@149 → checked_mem_read@6 → checked_mem_read@13`。其中 `@13` 分派 MMIO 与 RAM，MMIO 调用元数据函数，RAM 经 `read_ram` 去读数据。本场每根只看到首轮那一次目标读长范围记录。该记录在域已经推导出来、进入特定越界分支时才打印，故第二轮的入口、是否完成 `@77` 或到达 `@78` 都不能靠缺行判断。旧版 `33d18fcc` 另场在相近位置更新后确实出现了第二份 65／36／4 并在 `@78` 检出超时，可据此选探针。 [本场最终在途链][finalrows] · [冻结 IR 的两个臂][ichecked] · [范围记录条件][scalar] · [旧场数据](result-vmem-read-roots-analysis.md)

## 372,540 步如何产生

`executor.rs` 在执行区域指令时调用 `region_progress::step`。`live_step` 每步递增线程本地计数，每 256 步发布一次指令位置。`finish_arrivals` 入口另行发布一次，随后才调用 `JoinPlan::prepare`、`construct` 并处理汇合结果。发布时把同一位置写给线程上所有受跟踪的祖先，每个区域的步数为当前计数减去该区域开始时的计数。周期快照只重读表，`sample_age_seconds` 从上一次发布算起。一次 Z3 调用、它内部的节点遍历和引用释放都不会推动这个 IR 步数。 [解释器入口][execstep] · [计步与发布][step] · [根内差值及位置年龄][sample] · [汇合入口][join]

这五个不同的 task 在三个里程碑上有相同的根内计数，依次为 45,356、327,570、372,540；最终在 `@6`、`@13` 两个子区域内分别是 532、461 步。它们走到了相同的已登记控制位置，耗时和表达式规模可以不同。例如首轮回边时，定义表达式节点已有 108,758–127,626 个。日志不足以恢复期间的每条指令或证明五份表达式相同。 [回边及定义规模][round1] · [在途记录][finalrows]

**可以直接排除这五次元数据汇合各耗数百秒的解释。** 按快照对 `merge_timing_site` 中该位置的 `success.inclusive` 做相邻差分。每次新出现一个根的 372,540 记录，同一快照的成功数都增加 1。最后仍打开的 15 个区域里也已经没有该函数。下表的毫秒数包含整个成功区域，覆盖其中的 `finish_arrivals`。 [差分与脚本][evidence] · [完成时移除在途项并计时][drop]

| 快照 | 新到该位置的 task | 该站点累计成功数 | 本次整个区域耗时 |
| ---: | ---: | ---: | ---: |
| 403 | 278 | 67 → 68 | 75.5 ms |
| 413 | 277 | 68 → 69 | 75.8 ms |
| 415 | 274 | 69 → 70 | 76.5 ms |
| 418 | 275 | 70 → 71 | 69.1 ms |
| 425 | 280 | 71 → 72 | 101.9 ms |

因此最后的标签留在祖先记录上，具体停在哪条后续指令要靠更深的栈或成对的入口、出口计时判定。五个根的最后登记时刻相差约 338 秒，也排除了所有 worker 同时在同一堵点停下的读法。 [各根位置年龄][evidence]

## 时间花在哪类操作上

| 观测范围 | 得到的数据 | 可判定的范围 |
| --- | --- | --- |
| 五个根首轮，各 762–796 秒 | 每根化简 62,418–62,600 次，424–444 秒，约占 55%–56%；解释器大类 328–345 秒，状态汇合 0.67–0.73 秒，遍历 1.15–1.25 秒。每根原生查询 0 次。 | 回边给出本轮互斥计时。化简含原生调用及旧 AST 引用释放。 [首轮分项][round1] · [化简作用域][simplify] |
| 逐路径账目 | 五根最后一份 `PATH_ACCOUNT` 在 `pt_walk@290/294/516`，累计活动墙钟 3602–3722 秒、线程 CPU 3588–3708 秒，累计 `SolverSetup` 1739–1956 秒。 | 活动墙钟从路径前缀累积；进度地标止于 3600 秒，在途路径没有最终账。不能把账内 533 次 check 或这些秒数归给末段。 [逐根末账][evidence] · [地标与大类][account] |
| 第 1800、2400、…、6600 秒的 9 次 GDB 采样 | 五个工作线程共 45 份栈。24 份在化简或其清理，20 份在代入，1 份在锚点投影查询 AST 类型。4800 秒可恢复 `contains_anchor`，同窗另一栈中残留与 `excludes_branch_candidate` 单锚代入吻合的返回地址。 | 每 600 秒的瞬时栈能定位操作，不能换算 CPU 百分比。4800 秒尚早于五根最后登记。 [逐帧地址][evidence] · [4800 秒原栈][stack48] |
| 五根最后登记后的共同窗口 | 6600 秒的 5 栈均还在工作。3 栈可定位 `Z3_simplify`，1 栈由 `Ast::simplify` 的 `Z3_dec_ref` 释放旧表达式，1 栈由 `Ast::substitute_many` 做 `Z3_substitute`。6000 秒另有完整的 `th_rewriter` 析构、`act_cache::dec_refs` 链。 | 构造、遍历、替换和回收表达式都有真实调用点。6600 秒栈能还原 Rust 包装层，未保存其可靠的上层读长调用链。 [6600 秒栈][stack66] · [6000 秒栈][stack60] · [Rust 代入][subst] |
| 全程及末窗统计 | 已返回的原生 check 自快照 98 起固定为 3790 次、3969.25 线程秒，模型求值 159 次；最终累计有 282,528 条延后分支可行性计数。快照 425–474 区域计数保持开始 125,956、完成 125,941、在途 15。最终队列为 0，活跃 task 为 5；末段 7 个线程中另 2 个在系统调用。 | check 分账只计已返回调用，不含化简与代入。原生查询在早段确有采样，末段没有同类证据。空队列解释了 48 核不能靠增配线程用满。 [计数差分][evidence] · [计时口径][stats] · [监督器记录][monitor] |

## 如何取到 Rust 调用方

旧 `isarch` 是带 DWARF 的 PIE，保留 `.debug_info`、`.debug_line`、`.eh_frame` 和 `.symtab`。4090 用随包的 `ld-linux` 显式启动程序，旧采样器只执行 `gdb -p PID` 和 `thread apply all bt 8`；主映像被当作 loader，isarch 的可执行段以 scheduler 缓存对象名映射，栈在跨入该段后出现 `??`。另有找不到匹配 `libthread_db` 的警告，但 GDB 已列出 LWP 并解析 libz3。实际 ELF 足以恢复 Rust 符号。 [采样器][wrapper] · [内存映射][maps] · [原始栈][stack66]

可从旧日志直接复核。可执行段起址为 `0x77d26abf6000`，对应 ELF 的页对齐虚地址为 `0x1f6000`，加载偏移为 `0x77d26aa00000`。将返回 PC 减该偏移再减 1，冻结二进制上的 `addr2line -Cfie isarch 0x953eb2 0x953ecf 0x95076d` 分别得到 `smt.rs:1377`、`smt.rs:1379`、`finite_domain.rs:317`。4800 秒的较深残值 `0x638bfe` 对应 `prefix_index.rs:580`，前一条间接调用的 ELF 重定位也指向同栈的 `Ast::substitute`。这种核对不能补回旧文本没有保存的栈内存。 [离线解析][inspect] · [4800 秒原栈][stack48]

**已在本机验证下次的采样办法。** 用简报指定的 `32028a56` release、同一 IR 和 TOML，显式启动同一套 loader，改为 `-T 32`。程序上限 30 秒、外限 45 秒。第 9 秒附加 GDB，从该次 `/proc/PID/maps` 读本次 isarch 的偏移，先执行 `add-symbol-file <实际二进制> -o <本次加载偏移>`，再执行 `thread apply all bt 64`。已取得从 `Z3_solver_check_assumptions` 经 `Solver::check_sat_with_strategy` 到 `region_merge::parallel_errors::check` 的带行号栈。GDB 返回 0，13.60 秒时监督脚本已回收 isarch。这次只检验展开方式，未到长根。 [实跑脚本][smokescript] · [调用栈][smokestack] · [退出记录][smokestatus]

## 下一轮观测与优化顺序

1. **先量已合入的增量重写。** `32028a56` 六项缺省开。分支投影只重建受替换影响的子式，联合候选复用子式和残余，精确布尔化简复用相同输入，普通前缀的缓存与当前臂守卫分别失效，并可略过无关断言。覆盖本场实际采到的分支候选代入和一部分化简。历史 T32 对照的共同窗口里原生代入少 97.4%、化简少 32.4%、CPU 少 44.2%、峰值 RSS 增 8.3%，两侧目标根均只完成 2/7。先看合入版第二轮各阶段的墙钟和五个慢根的完成数。 [六项实现与数据](result-incremental-rewrite.md) · [早期四窗的语义调用方](result-z3-simplify-callers.md)
2. **若第二次读长耗时，优先完成在途的 V 对照。** V 从读长定义前的普通前缀证明可复用的值域上界。两轮夹具把第二轮联合枚举从 1 次降至 0 次，同时保留兄弟臂可取的 16 字节。首轮 RAM 臂暂留四值本身不足以约束兄弟臂。真实 LOAD 关闭组到 2402 秒仍在第二轮页表遍历；现有实跑未签收末段收益。候选在 `perf/scalar-persist-20261124`，可复用其按读长源码位置过滤的探针。 [V 的证明与边界](result-scalar-domain-persist.md) · [读长入口和出口探针][vprobe]
3. **若 V 命中后仍长，按新栈选择剩余的重写调用点。** 优先区分 `excludes_branch_candidate`、`Rewrites::narrow`、`structural_bool` 的缓存未命中、不同替换向量和原生回退。仅对主耗时点统计输入节点、替换个数、缓存命中、原生调用及引用释放的耗时；据此决定是否扩大有界子式复用或减少临时 AST。此项是新诊断后的候选。旧四窗 87.75% 的有效样本落在四处有限域调用，当时尚未覆盖第二轮目标 RAM 读长。 [调用方分布](result-z3-simplify-callers.md) · [本场符号化][evidence]
4. **SymBits 用作位宽分叉的独立候选。** `32028a56` 已含缺省关闭的原型，用固定容量配合符号有效位长，减少按长度拆分。历史 T64／600 秒实验使首次到 `translateDataAddr@6` 提前约 164 秒，成功根 45 → 46，CPU 增 3.6%、RSS 增 7.8%。它能减少到达长根前的工作，未解决 RAM 怎样取得具体读字节数，也无五个慢根结束的对照。原生化另支在处理抽象事件及缓存契约。 [原型](result-symbits.md) · [契约审查](result-symbits-native.md)
5. **P-G 与 B 臂入口排在最后。** 已合入的 P-G 缺省关，本场未开启。它把可派发的分支臂交给空闲 worker；带回边的整个 `vmem_read_addr` 区域不符合派发条件，仍可考察符合条件的内层臂。B 是独立候选中远端 B 臂恢复求解上下文的热入口，1 ms 是恢复目标。热中位 5.647 → 0.352 ms，大冷入口仍需 15.548 ms；另一场 T64／600 秒的成功根 44 → 47，RSS 为关闭组的 1.321 倍。旧场未走该恢复路径。只有确认末段有耗时可重叠的两个臂，才值得用同窗测并行收益。 [派发条件][pg] · [B 臂入口数据](result-pg-entry-1ms.md)

**最小判别实验。** 在诊断副本中为 `checked_mem_read@13` 两臂和目标 `read_mem_byte_count → resolve_scalar` 加成对入口、出口，复用 V 的 `scalar_persist_probe`。每条记录带 task、根 attempt、轮次、臂、符号、单调时钟与线程号；把入口立即刷出，出口记联合枚举次数和耗时。同步保留 `merge_timing_site` 的成功差分即可核实元数据汇合。若位置已陈旧而第二次读长入口出现，按该线程连续取三份带符号栈；若连读长入口都未到，就在同一线程上查两个已知位置之间的调用。旧场已开 `-D s`、详细合并诊断和轮次分账，单纯重复这些开关仍缺这对边界。 [旧场实参][argv] · [原语与具体读长][readcount] · [现有 V 探针][vprobe]

预算按阶段放宽。先用 30／45 秒验证栈（本次已完成），用两轮夹具或定向前缀在 60–120／90–150 秒验证每个入口都有可匹配的时间戳。整条 LOAD 只在 T32、同一节点与相同配置下作开关对照；可先用 300／330、600／630 秒确认首轮推进，再按实测里程碑决定是否给 900／930、1800／1830 秒。每组数字依次为程序限时和外限。旧场第 6121 秒才首次到目标末段，应按第二次读长或父区域位置触发采样。短窗够不到时，优先复放同一完整前缀；只有已证明有效的候选才值得另排长验证。以第二次读长秒数、根完成数、回边和正常终态／DAG 共同判定收益。 [旧场里程碑][evidence] · [夹具和前缀证明](result-scalar-domain-persist.md)

本次诊断与短探针在指定独立工作树完成，原场原样保留。报告中的五根耗时均取自旧场。 [本次复核数据][evidence] · [短探针退出记录][smokestatus]

[stack66]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/stack-6600.log
[stack60]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/stack-6000.log
[stack48]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/stack-4800.log
[roots]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/roots.jsonl
[raw]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log
[iram]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/rv64d.ir#L9646
[range1]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log#L192140
[round1]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log#L195956
[iloop]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/rv64d.ir#L58586
[finalrows]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/raw.log#L342572
[ichecked]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/rv64d.ir#L54430
[monitor]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/monitor.jsonl
[wrapper]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/run-load.py#L46
[maps]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/runtime-maps.txt
[argv]: ../../../../../.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/argv.json
[evidence]: ../../../../../.worktree/isla-late-diag-20261124/artifacts/late-diag/evidence.txt
[inspect]: ../../../../../.worktree/isla-late-diag-20261124/artifacts/late-diag/inspect.py
[smokescript]: ../../../../../.worktree/isla-late-diag-20261124/artifacts/late-diag/stack-smoke.py
[smokestack]: ../../../../../.worktree/isla-late-diag-20261124/artifacts/late-diag/smoke-stack.log#L114
[smokestatus]: ../../../../../.worktree/isla-late-diag-20261124/artifacts/late-diag/smoke-status.txt
[scalar]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/smt/finite_domain/scalar.rs#L383
[execstep]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor.rs#L2350
[step]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/stats/merge_timing.rs#L306
[sample]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/stats/merge_timing.rs#L133
[join]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/region_engine.rs#L372
[drop]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/stats/merge_timing.rs#L265
[simplify]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/smt.rs#L1369
[account]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/stats/path_account.rs#L16
[subst]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/smt/finite_domain.rs#L317
[stats]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/executor/stats/merge_timing.rs#L337
[readcount]: ../../../../../.worktree/isla-load2h-relaxed-20261124/isla-lib/src/primop.rs#L4837
[pg]: ../../../../../.worktree/isla-late-diag-20261124/isla-lib/src/executor/region_merge/parallel_arms.rs#L62
[vprobe]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/install-load-observer.py
