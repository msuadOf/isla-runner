# 简报（Astra，只读诊断，必要时可做短实验）：放宽超时的 2 小时 LOAD，5 个长根到 7200 秒仍在途——它们在干什么、瓶颈在哪、与我们现有优化是不是同一类

## 现象（来自 [result-load-2h-relaxed.md](result-load-2h-relaxed.md)）
- 4090 `-T 48`、Isla `f3f3da2e`（不含增量重写、不含 SymBits）、逐路径超时 7200 秒（实质不限），LOAD 7200 秒无完整 DAG、无 panic、无逐路径超时丢弃。
- `translateDataAddr@6` 7 个根全成功；`vmem_read_addr@149` 7 个根中 2 个成功（task 276、279，各约 225 秒），5 个（task 274、275、277、278、280）从 1260–1495 秒开始，到 7200 秒仍在途（已 5700–5940 秒）。
- 5 个在途根最近登记的位置都是 `MemoryOpResult_add_meta<b>@1 / finish_arrivals`，步数都是 **372,540**（五个一模一样），而且位置记录已 741–1079 秒没更新。
- 栈采样（`.worktree/isla-load2h-relaxed-20261124/artifacts/load2h/stack-0600.log … stack-6600.log`）只看到 libz3 帧（`th_rewriter::~th_rewriter`、`rewriter_tpl::visit`、`act_cache::dec_refs`），Rust 帧缺失，且进程只有 7 个线程（5 个长根加辅助），48 核基本空闲。
- 其他数据：`raw.log`（`ISLA_STATS=1`、`ISLA_PATH_ACCOUNT=1` 输出）、`roots.jsonl`、`monitor.jsonl`。

## 要回答
1. **这 5 个根在 7200 秒里实际在做什么**：用 `raw.log` 的统计、路径账目、各阶段位置记录，还原每个长根的阶段（何时进入 `vmem_read_addr` 的第几轮，是否经过 `sail_mem_read@78`、`finish_arrivals` 等），步数为什么五个相同、位置为什么长时间不更新（是否位于一个单次巨大的汇合／`finish_arrivals` 处理内部？对照 `isla-lib/src/executor/` 里 `finish_arrivals` 与步数登记的代码，说明登记在哪发生）。
2. **瓶颈具体在哪**：结合栈采样（Z3 化简、析构缓存）、`ISLA_STATS` 里的各类计数，指出占时间的操作类型与调用点，并说明栈采样为何没有 Rust 帧（`gdb` 加载问题还是二进制缺符号），给出下次能采到 Rust 帧的办法（例如带符号构建与 `perf --call-graph dwarf`，或用 `-D` 诊断输出）。
3. **与现有优化的关系**：已合入 isarch（`32028a56`）：增量重写（稀疏重建、子式缓存、精确布尔化简缓存、缓存与守卫解耦；见 [result-incremental-rewrite.md](result-incremental-rewrite.md)）、SymBits、P-G（缺省关）；在途：V（读长符号标量域跨内层合并保留，见 [brief-scalar-domain-persist.md](brief-scalar-domain-persist.md)）、B 臂入口 1 ms。逐项判断：这 5 个长根的瓶颈是否被它们覆盖？哪些现象它们解释不了（尤其是“`finish_arrivals` 位置、步数 372,540 不动”）？
4. **还需要什么证据**：若现有日志不足以定论，设计最小的新观测（计数点、采样方式、短实验），写出具体做法；可用合入后的 release `isarch`（`/data1/baiyifan/target-incr-merge/release/isarch`，基于 `32028a56`）在本机 `-T 32` 做短实验，但长根要约 400–1500 秒才进入，实验时间要说明并先小后大；不要启动 2 小时以上的任务。
5. **建议的下一步优化清单**（按预期收益排序，每项写依据：源码位置或数据），标明哪些要新做、哪些已在做。

## 规矩
中文，先结论后例子；不改产品源码；临时探针放新工作树 `.worktree/isla-late-diag-20261124`（`git -C isla worktree add ../.worktree/isla-late-diag-20261124 -b perf/late-diag-20261124 isarch`）；不 git 提交、不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。报告：`result-late-roots-diagnosis.md`。
