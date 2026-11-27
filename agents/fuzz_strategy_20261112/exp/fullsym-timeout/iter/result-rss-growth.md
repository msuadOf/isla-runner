# STORE／LOAD 的 RSS 涨在哪

**STORE 短探针的增量主要来自 Z3 位爆破和内部化。** 主线 `isarch` 的第 890 秒，在用堆 7.52 GiB，Z3 全进程分配估计 6.88 GiB。按存活分配栈归属，求解与内部化约 **6.67 GiB**，Rust 历史、事件和帧约 **0.38 GiB**，求解路径之外的 Z3 AST 构造、表和化简约 **0.22 GiB**。从第 30 秒到第 890 秒，求解与内部化贡献了约 **97%** 的抽样堆增量。当前 RSS 峰值采样为 6.55 GiB，进程历时峰值为 **6.64 GiB**。 [短探针采样][probe-data] · [进程退出][probe-exit]

**LT2 的 STORE 后半段也应优先查普通路径的 Z3 求解状态。** 合并根全部结束后，RSS 仍从 17.42 升到 24.84 GiB。探索结束、进入缓存转换时，当前 RSS 已降到 8.39 GiB。LT2 的 LOAD 则有五个长读根进入有限域汇合，Rust 求解器容器的逻辑估算增至约 3.13 GiB，RSS 在后段趋稳。两小时原场缺少堆调用栈，短探针的比例只适用于这次 STORE。 [LT2 采样][history-data] · [原实验](result-long-1125b.md)

## 两小时曲线

![LT2 的 RSS、原始日志和合并根](../../../../../../../isla-rss-growth-20261126/rss-lt2-timeline.png)

图中圆点和方点是 LT2 包装器每 600 秒读取的 `VmHWM`，即进程到该时刻的最高 RSS。STORE 的菱形是缓存转换开始时的当前 RSS。根事件的横轴是包装器读到日志的时间。LOAD 用成功启动的第二个 attempt。 [STORE 采样][store-monitor] · [LOAD 采样][load-monitor] · [STORE 根][store-roots] · [LOAD 根][load-roots]

| 启动后时间 | STORE 历时峰值 RSS 与当时的工作 | LOAD 历时峰值 RSS 与当时的工作 |
| --- | --- | --- |
| 0–600 秒 | 4.49 GiB。4 个首轮物理地址翻译根在第 52–68 秒结束，数据地址翻译根随后结束。写入根因 `StateEffect` 拒绝后继续普通路径。 | 7.30 GiB。7 个翻译根至第 275 秒结束，两个短读根至第 325 秒结束。第 600 秒有 4 个长读根，第 683 秒增至 5 个。 |
| 1200–4200 秒 | 4.68 → 17.42 GiB。task 273 在第 2187–3181 秒三次进入物理地址翻译，之后三次数据地址翻译最晚于第 3953 秒结束。长普通路径查询同期在途。 | 9.05 → 14.68 GiB。5 个 `vmem_read_addr@149` 根持续在途。第 3000 秒的栈看到 `finish_arrivals`，最后登记位置都是 `MemoryOpResult_drop_meta<b>@1` 的汇合。 |
| 4200–7200 秒 | 17.42 → 24.84 GiB。合并根都已结束。最迟到第 4335 秒，5 笔 `sys/vmem_utils.sail:243:9` 的解包反向查询已全部开始，一直等到整场停止。第 5400 秒的 perf 窗中，83.7% 栈经过 `Z3_solver_check_assumptions`。 | 14.68 → 14.87 GiB，接近平台。第 6600 秒，5 个执行线程中有 4 个采到有限域原生化简，第 5 个在同类子图代入。整场到限后未进入写缓存，回收前实测峰值约 14.89 GiB。 |
| 到限与发布 | 最后一个周期快照的当前 RSS 为 24.83 GiB，缓存转换开始时为 8.39 GiB，差 16.44 GiB。转换、校验和写出采样端点间只增加 5.23 MiB。第 7228 秒看到 manifest，两个分片合计 66.14 MiB。 | 7800 秒外限后回收，无缓存。 |

STORE 的日志从第 600 秒的 14.90 MiB 增到第 7200 秒的 80.76 MiB。同期缓存一直为 0。LOAD 第 7200 秒的日志为 111.70 MiB。STORE 根事件合计 65 个成功、9 个拒绝、1 个提交前缀，发布的 13 条均为正常终态。LT2 的五笔长查询是普通路径解包保护，查询用途记录为 `general`。目前只能从短探针和历史分配采样衡量错误叶认证单独占用了多少堆。 [LT2 全量报告](result-long-1125b.md) · [第 243 行追踪](result-query-243.md) · [缓存阶段][store-stages]

`MEMORY_STATS` 可看 Rust 容器的规模和计数。STORE 终盘记录的 13 条保留路径占 **0.52 GiB** 逻辑容量。五个活动执行实例的检查点为 **0.59 GiB**，求解器侧 Rust 容器为 **0.23 GiB**，活动样本已有 **54–119 分钟**历史。LOAD 在第 1200 秒附近已保留 6 条路径，之后容量稳定在 **0.14 GiB**。同一时期活动求解器的 Rust 容器从 **1.19** 增至 **3.13 GiB**，主要增长出现在第 2400–4800 秒。LOAD 的最终活动样本已有约 50–68 分钟历史。容器容量含重叠与重复计量，且排除了 Z3 内部存储、区域工作栈和多种 Rust 结构。 [源统计定义][memory-stats] · [按日志偏移分窗的汇总][history-data]

![有限域 LOAD 对照的当前 RSS](../../../../../../../isla-rss-growth-20261126/rss-finite-domain.png)

有限域对照的两个 LOAD 在第 420–1420 秒都没有新增成功根，联合收窄与定义投影合计少 54.5% 调用，窗口峰值 RSS 从 **8.89 升到 10.45 GiB**，相差 **1.56 GiB**。这说明调用次数不能代替存活对象字节数。该对照没有 Z3 和 Rust 的堆分账。 [有限域报告](result-finite-domain-calls.md) · [基线采样][fd-base] · [候选采样][fd-cert]

## 本机短探针

**真实 STORE 跑满 900 秒。** 调度任务 `isla-rss-growth-store-20261126` 在 `public-Super-Server`、T64、不限核。复用 PM 对照基线的二进制，提交 `c06bd9a4a0abac5f5ac03bf8f86213d9e48c9e5b` 与 Isla 源码的 `isarch` 分支 HEAD 相同，ELF Build ID `bebe3feaa50ee6fe3ca72824c2f5b793808c5042`。IR、场景和其余实参沿用 LT2，逐路径仍为 7200 秒，Z3 为官方 `d6c9b4fbb`。取简报允许的 900 秒是为了覆盖首轮地址翻译后的普通路径。scheduler 外限 1000 秒，给程序收尾和原始数据复制留 100 秒。程序主动返回 124，总耗时 902.15 秒。包装器记录超时语义并返回 0，scheduler 在 902.68 秒确认退出，未触发外限。生成 partial 缓存，含 8 条路径、29 个段、7 项未完成工作。 [实参及来源][probe-command] · [PM 基线来源][pm] · [scheduler 结果][sched] · [短探针 manifest][probe-manifest]

使用 jemalloc 是为了按分配栈测量存活字节，平均每 512 KiB 抽样。程序已有的 `--memory-stats` 只统计 Rust 容器。外部采样器每 10 秒读取 jemalloc 分配量和 `Z3_get_estimated_alloc_size` 的进程级估计，另取 `/proc/<pid>/smaps_rollup`，在指定时点保存完整 `smaps` 和可读线程栈指针。Z3 接口只给总量，内部子类由 jemalloc 分配栈估算。没有跨线程读取活动 solver 的统计，也没有重编 Isla。运行期间把日志和缓存写到内存盘，收尾复制到数据盘，降低共享盘卡顿对采样的影响。切换分配器、写盘位置及版本都可能改变实际推进，绝对 RSS 只用于本次分账。首次队列提交因任务名包含连字符、随后因工作目录不在工作区而被拒。修正同一队列项后正常派发，运行证据只含一个 attempt。 [采集器][observer] · [采集命令][probe-command] · [汇总脚本][probe-measure]

![STORE 短探针的内核 RSS、分配器和堆分账](../../../../../../../isla-rss-growth-20261126/rss-store-probe.png)

| 启动后秒数 | 当前 RSS | jemalloc 在用堆 | Z3 全进程分配 | 该时点的工作 |
| ---: | ---: | ---: | ---: | --- |
| 30 | 1.03 GiB | 1.04 GiB | 0.52 GiB | 首轮 4 个 `translateAddrWithPBMT@13` 在途 |
| 210 | 3.68 GiB | 4.19 GiB | 3.51 GiB | 首轮翻译根已结束，普通路径在跑 |
| 420 | 4.88 GiB | 5.57 GiB | 4.87 GiB | task 274 的 `phys_access_check@5` 在途，已保留 3 条终态 |
| 600 | 3.63 GiB | 4.15 GiB | 3.58 GiB | 无合并根在途，已保留 8 条终态 |
| 890 | 6.53 GiB | 7.52 GiB | 6.88 GiB | 无合并根在途，终态仍为 8 条，普通路径继续求解 |

第 600 到 890 秒，终态逻辑容量稳定在约 0.31 GiB，Z3 分配估计增加 3.31 GiB。第 890 秒匿名页占 RSS **99.47%**，文件映射约 **36 MiB**，共享内存和 swap 为 0。按栈指针定位了 11 个线程中的 4 个，合计 **184 KiB RSS**，另有未定位的活动线程及可能的扩展栈。日志相关存活堆约 **0.5 MiB**，无分片正在写出，缓存转换开始时进程已降到约 **0.58 GiB**。jemalloc 的在用容量、Z3 分配估计和内核驻留页是重叠口径。末点 jemalloc 采样堆 7.47 GiB，与全量在用 7.52 GiB 相差约 0.6%，分组精度仍受采样和栈归属影响。第 890 秒 `active − allocated` 约 50 MiB，分配器元数据约 88 MiB。 `stats.retained` 约 2.69 GiB，表示保留映射的虚拟地址容量。 [逐点分账][probe-data] · [内核采样][probe-smaps] · [根与查询][probe-roots]

## 最大的三个已识别来源

| 来源 | STORE 实测规模 | 随什么增长，何时释放 |
| --- | --- | --- |
| **1. Z3 求解与内部化** | 第 30 → 890 秒 **0.42 → 6.67 GiB**。最大栈包括 `theory_bv::internalize_le`、位爆破的减法和除法、AST 驻留表扩容、布尔变量表扩容。错误叶认证可识别的存活堆末点约 2 MiB。 | 随活动 solver 各自内部化的位级节点、变量和子句增长。一个复杂公式可以在同一路径上持续放大。认证 solver 在一批内保留带各自选择器的完整公式，到批次边界释放。普通任务有自己的 Context，退出时 `Z3_del_context` 接管余下原生存储。末点 6.67 GiB 已包括求解期间创建的 AST，无法再按对象类型精确拆出其中的学习子句和 AST。 |
| **2. Rust 历史、事件与执行帧** | 短窗约 **0.31–0.55 GiB**，末点 **0.38 GiB**。一个 `Solver::add_event → RawVec::grow` 栈约 **0.16 GiB**。LT2 STORE 保留终态约 0.52 GiB 逻辑容量，活动检查点的末次逻辑样本约 0.59 GiB。 | 随唯一事件数、每条路径的差量及仍可达的历史增长。检查点只追加指向旧段的 `Arc`，合并帧被替换后其独有引用可回收。合并结果、其他在途臂、待认证叶和保留终态会继续持有共享记录。`MergeHistory::Range` 还会持有整个来源段，`Deref` 可在 `OnceLock` 留下展开副本。 |
| **3. 独立的 Z3 AST 构造与化简** | 第 30 → 890 秒 **0.07 → 0.22 GiB**。同一窗口，Rust 符号表与有限域识别栈从约 0.03 到 0.06 GiB。LOAD 的有限域后段有 GiB 级 Rust 容器迹象，尚无同版对象级分账。 | 随不同符号、约束根和作用域内的子图增长。Rust 的 `Ast` 通过 `Z3_inc_ref`／`Z3_dec_ref` 管理；求解器、绑定、投影和重写表都可能继续保有 AST 引用。小重写表上限 8192，结构布尔表上限 16384，有限域普通投影在守卫缓存清理时检查 32768 软水位。声明、轨迹和索引等语义状态仍随活跃前缀增长。 |

`Trace::tail`、`MergeHistory::Concat/Range` 和错误叶快照在所查构造路径都指向已经存在的旧段。源码支持引用共享和退出释放，目前没有看到这几种结构形成 `Arc` 环，也没有看到独立的全局合并历史所有者。全局内存统计保存数值和去重地址。真正需要查的是仍存活的帧、检查点和已保留路径各自还有哪些边。旧版 LOAD 曾观测到每个错误叶复制的 head 共 4.71 GiB，后来已改成共享发布前缀，不能把旧数写成当前 STORE 的占比。路径缓存去重表由一次捕获持有，依分段身份增长，缓存发布前不存在这批写出表。 [Trace 与引用释放][trace] · [合并历史][history-code] · [错误叶冻结][arm-snapshot] · [认证释放][query-code] · [保留路径][resident] · [路径缓存去重][capture] · [历史分账](result.md#smt-long3-longcause-b)

## 可争取 5–10 倍的候选

1. **优先减少每笔普通路径查询要内部化的位级状态。** 从保存的完整约束出发，用目标及有效路径守卫缩小查询的依赖范围。传播已有的位宽、已知位和守卫事实，并记录省略约束的可满足性证据。涉及共同内存数组、未解释函数、无法确认独立性或缺少可行性证明时，走完整公式。用独立 solver 承担临时证明，在证明完成并交付结果后释放其原生状态。验证指标是同一查询的位爆破节点、布尔变量和存活分配，连同路径与证明结果。`Z3_reset_memory` 会使整个进程中此前返回的 Z3 指针失效，无法在活跃 Context 上周期调用。需要归还高水位时，只能在所有借用结束的安全边界销毁所属 Context，并用原检查点重放。 [普通查询生命周期][ordinary-query] · [Z3 头文件说明](https://github.com/Z3Prover/z3/blob/d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f/src/api/z3_api.h#L6489-L6498)
2. **让已汇合路径和错误叶共享实际可达的不可变事件块。** 沿用现有检查点和增量后缀，把 `Range` 的所有权缩到覆盖的块，消费端直接遍历共享块，避免为了查一段而长期持有完整平铺副本。等价性约束包括事件顺序、守卫、模型取值和缓存读回语义。只有物理堆分账显示至少 80–90% 的字节是重复副本或被未覆盖的切片拖住时，这一项才有 5–10 倍的空间。当前 STORE 短窗该项总计约 0.38 GiB。 [合并历史切片][history-code] · [分段缓存][capture]
3. **把有限域子图复用限定到仍有效的符号和守卫作用域。** 共享同一上下文中具有相同绑定和证明前提的子图，直接丢弃已经失效且可重算的投影和依赖索引，保留恢复路径所需的完整事件。跨 Context 共享的是可重放的表示。需按守卫版本跟踪保活的原生 AST 和 Rust 表字节，再判断是否有 80–90% 的重复或过期载荷可去掉。只降化简次数已有反例。 [有限域索引及清理][fd-code] · [有限域实测](result-finite-domain-calls.md)

第一项是本轮 STORE 唯一有整进程数量级潜力的候选。以 890 秒分账计算，把 6.67 GiB 的求解与内部化缩到十分之一、其余存活堆约 0.81 GiB，抽样在用堆约从 7.47 GiB 降到 1.47 GiB，约 **5.1 倍**。这是说明方向所需收益的估算，尚无候选实现或实测 RSS 收益。LT2 全程、LOAD 对象组成及端到端语义仍缺少本次这种对象级分账。三个方向均保留全部探索工作和模型语义。

[store-monitor]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/monitor.jsonl
[load-monitor]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/monitor.jsonl
[store-roots]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/root-timeline.tsv
[load-roots]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/load/root-timeline.tsv
[store-stages]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/store/output/path-cache-stages.jsonl
[fd-base]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-base/monitor.jsonl
[fd-cert]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-cert/monitor.jsonl
[pm]: ../../../../../.worktree/isla-merge-complete-20261125/artifacts/store-long-20261126-001457/baseline-STORE/command.json
[history-data]: ../../../../../../../isla-rss-growth-20261126/historical-summary.json
[probe-data]: ../../../../../../../isla-rss-growth-20261126/probe-summary.json
[probe-exit]: ../../../../../../../isla-rss-growth-20261126/exit.json
[probe-command]: ../../../../../../../isla-rss-growth-20261126/command.json
[probe-manifest]: ../../../../../../../isla-rss-growth-20261126/cache/STORE/manifest.json
[probe-roots]: ../../../../../../../isla-rss-growth-20261126/probe-stages.json
[probe-smaps]: ../../../../../../../isla-rss-growth-20261126/os-samples.jsonl
[observer]: ../../../../../../../isla-rss-growth-20261126/observe.c
[probe-measure]: ../../../../../../../isla-rss-growth-20261126/measure.py
[sched]: ../../../../../../../isla-rss-growth-20261126/scheduler-result.json
[memory-stats]: ../../../../../isla/isla-lib/src/executor/stats/memory_stats.rs#L148
[trace]: ../../../../../isla/isla-lib/src/smt.rs#L828
[history-code]: ../../../../../isla/isla-lib/src/executor/merge_history.rs#L175
[arm-snapshot]: ../../../../../isla/isla-lib/src/smt/transaction.rs#L707
[query-code]: ../../../../../isla/isla-lib/src/smt/query.rs#L128
[ordinary-query]: ../../../../../isla/isla-lib/src/smt/query.rs#L240
[resident]: ../../../../../isla/src/isarch/exec.rs#L2120
[capture]: ../../../../../isla/isla-lib/src/executor/path_cache/trace.rs#L63
[fd-code]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L437
