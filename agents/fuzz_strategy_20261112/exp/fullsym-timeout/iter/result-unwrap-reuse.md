# STORE 枚举解包的标签守卫复用

**STORE 第 243 行的带假设检查从 8 次降至 0 次。** 本机 T64、600 秒对照中，两边各到达该位置 4 次。候选 4 次全部复用标签守卫，保留 4 次整条路径检查。本站累计原生查询耗时从 1140.64 降为 129.31 线程秒，降至原来的 1/8.82。原两小时场的七个分叉前缀逐段回放，7/7 命中。[基线计数][paired-base] · [候选计数][paired-candidate]

**整窗成功根从 41 增至 63，双方缓存均保留 5 条已认证正常终态，还有 4 项未完成。** 整个进程 CPU 的末次采样约为 3033／2675 秒，候选低约 11.8%。共享机负载有波动，此窗不能给出完整 STORE 的完成时间。MRET、工作树内 Sail I1–I7 和全库回归通过。外取的 I7／I8 合并路径数有 8 项与基线相同的失败。

候选提交为 Isla `a73e2dcb`，分支 `perf/unwrap-reuse-20261125`，基线为工作树建立时的 `isarch@0cf0ad42`。

## 两个重叠的 600 秒 STORE 窗口

两项由 scheduler 派到同一本机，实际启动相差约 66 秒。为让写诊断日志产生的磁盘等待尽量少影响 worker，两边都把标准输出和错误输出写入各自的内存文件，运行后将完整日志保存到实验目录。IR、配置、线程数、600 秒程序限时与其他参数相同。 [包装器][paired-run] · [基线完整日志][paired-base-log] · [候选完整日志][paired-candidate-log]

| 指标 | 基线 | 候选 |
|---|---:|---:|
| 目标解包次数／守卫复用命中 | 4／0 | 4／4 |
| 第 243 行带假设检查次数／线程秒 | 8／1140.64 | 0／0 |
| 第 243 行完整路径 CheckSat 次数／线程秒 | 0／0 | 4／129.31 |
| 合并根成功／拒绝 | 41／5 | 63／5 |
| 进程 CPU 秒，末次采样 | 3032.74 | 2674.53 |
| 已认证正常终态／执行错误终态／未完成项 | 5／0／4 | 5／0／4 |

基线 4 次正向共 7.41 秒，4 次反向共 1133.23 秒，其中在程序停止时返回的调用按实际等待计时。候选 4 次完整前缀检查中，最慢一次仍用 126.30 秒。原调查的 22.6 倍是基于 7200 秒原场的估算；本表的 8.82 倍来自另一对实际运行。

两项最终返回 124，均进入 900 秒外限的收尾。监控从保留的日志描述符读回完整查询记录，并读取两侧的 manifest、段和路径文件。包装器未保存退出时的 `getrusage`，因此表中 CPU 是 `/proc/<pid>/stat` 用户态加内核态的末次实测，仅为累计下界。基线取进程时钟 906.03 秒、候选取 862.68 秒，均处于探索结束后的缓存收尾期；相邻前一次采样分别为 3032.37 和 2673.77 CPU 秒。 [基线 CPU][base-cpu] · [候选 CPU][candidate-cpu] · [基线缓存][base-manifest] · [候选缓存][candidate-manifest]

逐路径解码得到相同的 5 个路径签名，前态、后态、返回值、访存记录、静态事实、纯定义与符号计数全部相等。五条路径的事件数逐一相同，每条只有两条枚举声明交换位置，其余事件内容及顺序完全相同。合并记录仅 `record_id`、`parent_record` 数字不同，逐条对应的编号及父子引用形成双射。两次独立基线运行的 3 条共同路径也出现了相同类别的差异。该对照支持已发布路径的语义一致性；完整 DAG 仍未生成。 [逐路径对照][cache-details] · [基线互比][cache-bb]

## 哪种解包可以免查

`vmem_utils.sail:239` 已断言地址翻译返回值的标签与 `Err` 不同。第 243 行要从 `Ok` 取出物理地址。当标签为 `ite(G, Ok, Err)` 时，两个条件都化简为 `G`，所以反向条件在当前路径上不可满足。候选比较当前 Z3 上下文中两个化简结果的 AST 身份。命中后仍走已有的 `check_sat_for_arm`，复用整条路径已知的 SAT 结论，或检查完整前缀。前缀不可满足时仍报告构造器不匹配。[解包入口][unwrap] · [守卫比较][matcher]

为控制未命中的成本，新比较只取 `path_guards()` 返回的最近一个活动臂守卫或已发布断言。旧的标签等式判定仍可遍历其他守卫。事务已失效、缺少可信前缀索引、索引记录过符号改绑或两个 AST 不同时，继续原有处理。无 SMT 和延迟查询模式沿用已有的义务处理。比较只在解包入口调用，适用于任意构造器。 [守卫来源][guards]

## 原场七次解包逐一复核

原场为 `4a98d3ce`、7200 秒 STORE。按 `vmem_utils.sail:243:9–14` 筛出七对带假设检查。原场缓存中的七个独立父段都以第 239 行的标签测试定义结尾。两个父段同时保留成功与失败子段，其余五个通过失败兄弟路径保留父段。独立父段数与原日志的七次分叉相符；叶之间共享的父段只计一次。 [原查询调查](result-query-243.md) · [缓存事件][fork-log]

用候选的 `TraceReader::from_linked` 和 `Solver::from_checkpoint` 恢复各父段。先核对 IR、缓存名字表和实际子段的断言极性，再追加成功臂的 `tag ≠ Err`，以 `tag = Ok` 调用旧规则和新增比较函数。回放程序仅在独立构建副本中公开这两个函数，以调用同一份实现。每个父段单独建立 Z3 上下文。毫秒列只计新增比较，排除恢复前缀的时间。 [回放源码][replay] · [前两段][hits-first] · [其余五段及退出码][hits-rest]

| 父段 | 守卫符号 | 标签符号 | 旧规则 | 化简后相同 | 比较耗时（毫秒） |
|---:|---:|---:|:---:|:---:|---:|
| 5 | 41428 | 41425 | 否 | 是 | 10.747 |
| 13 | 34471 | 34469 | 否 | 是 | 8.867 |
| 20 | 41428 | 41425 | 否 | 是 | 10.921 |
| 26 | 91950 | 91948 | 否 | 是 | 19.608 |
| 32 | 91950 | 91948 | 否 | 是 | 19.535 |
| 34 | 91950 | 91948 | 否 | 是 | 19.739 |
| 40 | 41418 | 41415 | 否 | 是 | 10.882 |

**7/7 命中，未命中 0 次。** 相同符号编号出现在不同路径的私有前缀中，表格以父段号区分。原场没有保存五个中断查询的 SMT2 或增量搜索历史；从兄弟臂恢复的实验只回答相同分叉条件是否足以复用。120 秒串行回放完成前两段，余下五段各限 300 秒并行恢复，全部退出 0。

## 语义回归

- 红测在基线复现。路径已证 SAT、标签只有 Left 和 Right，断言非 Right 后取 Left，基线仍做 1 次原生查询，候选为 0。加入 Third 后，取 Left 仍调用 Z3 并返回 `RetryCondition`。另将路径前缀置为矛盾，再追加同一个标签守卫，候选仍返回原有错误。定向测试、`cargo fmt --all -- --check` 和 `git diff --check` 通过。 [用例][fixture] · [红测][red] · [绿测][green]
- 完整 `isla-lib` 单元测试通过 1456 项，0 失败，26 项原有忽略。按简报只过滤 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，本轮未检验该已知问题的复现性。`region_arm_adaptive_gate_samples_then_claims_only_the_large_site` 本轮通过。最初的 release 全库命令在编译依赖时触及 600 秒预算；正式计数来自先前由 `cargo test --locked -p isla-lib --lib` 构建的候选测试二进制，在 crate 目录完整运行，8 个测试线程，退出 0，用时 177.12 秒。 [执行参数][lib-args] · [全库日志][lib]
- 本工作树包含 Sail I1–I7。B64、B129 各跑普通、递归和平铺三种模式，共 42 项通过。I7 是符号下标向量，两种位宽均得到 2／1／1 条路径。 [场景结果][sail]
- I8 取自合并实验分支的 `I8-sequential-top-level-product`，并用该分支的 `I7-top-level-dead-string-split` 一同对照。基线和候选输出逐字相同，两种位宽的普通模式都通过。递归和平铺各保留 I7 的 2 条路径（预期 1）、I8 的 4 条路径（预期 2），两种位宽合计 8 项失败。这两项用例检验跨区域的终态合并，本次保留其原有期望。 [补充夹具基线][base-sail] · [候选][extra-sail]
- `make -f scripts/run.mk solve-MRET` 使用候选 release、同一冻结 IR、`configs/riscv64_difftest.toml`、本机 T64、`TASTIC=default Z3_TIMEOUT_IMPL=direct SOLVE_TIMEOUT=30s OUTER_TIMEOUT=60s`。退出 0，两条终态分别为 `Illegal_Instruction` 和 `Retire_Success`。 [MRET 日志][mret]

## 普通日志的 600 秒窗口

| 同配置运行 | 第 243 行实际解包 | 带假设检查次数／线程秒 | 完整前缀 CheckSat 次数／线程秒 | 整体 CPU 秒 | 成功根 | 缓存发布 |
|---|---:|---:|---:|---:|---:|---|
| 基线 | 4 | 8／866.91 | 0／0 | 3028.36 | 41 | partial，3 条正常终态 |
| 候选首窗 | 3 | 0／0 | 3／64.96 | 缺退出记账 | 35 | 750 秒外限清理时尚未发布 |
| 候选补测 | 0 | 0／0 | 0／0 | 791.90 | 29 | partial，0 条正常终态 |

首窗基线在本站对 4 条路径各问两次，两个反向调用在程序停止时返回。候选实际走到这里的 3 次均记录 `ctor_guard_reuse`，普通 `CheckSat` 仍花费 1.90、1.24、61.83 秒。候选补测沿用同一可执行文件、参数和 600 秒预算，外限由 750 放宽至 900 秒，701.72 秒含收尾退出。该次窗口在首次目标解包前截止，不能用 791.90 秒与首窗的 3 次命中拼成一场。 [基线汇总][base-summary] · [候选首窗原始日志][candidate-raw] · [外限记录][candidate-stop] · [候选补测][retry-summary]

## 复核入口

STORE 基线从 `0cf0ad42` 的独立源码快照构建，候选从本工作树构建，均使用 `cargo build --release --locked --bin isarch` 的默认 feature，并链接官方 Z3 5.4.0。两组沿用原场的 `rv64d.ir`、`scenario-B-retry.toml`、默认求解策略、路径合并和探针配置。通过 scheduler 的 t1 队列在本机各运行同一长度的 600 秒窗口，线程数 64、路径限时 7200 秒、普通日志首轮外限 750 秒，补测及内存日志对照外限 900 秒。CPU 统计覆盖整个进程的用户态和内核态，包括收尾；表中注明退出记账或末次采样。查询时间按线程累加，成功根按唯一的 `merge_root_end` 且 `outcome=success` 计。共享机负载和截止时的路径进度可波动。 [基线参数][base-argv] · [候选参数][candidate-argv] · [输入来源][prov] · [计数脚本][summarize]

[unwrap]: ../../../../../.worktree/isla-unwrap-reuse-20261125/isla-lib/src/executor.rs#L832
[matcher]: ../../../../../.worktree/isla-unwrap-reuse-20261125/isla-lib/src/smt/finite_domain.rs#L379
[guards]: ../../../../../.worktree/isla-unwrap-reuse-20261125/isla-lib/src/smt/finite_domain/prefix_index.rs#L795
[fixture]: ../../../../../.worktree/isla-unwrap-reuse-20261125/isla-lib/src/executor/tests/region_merge_tests.rs#L4172
[red]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/red.log
[green]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/final-green.log
[sail]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/sail.log
[base-sail]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/base-sail.log
[extra-sail]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/extra-sail.log
[mret]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output/log/MRET.log
[base-argv]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/base/argv.json
[candidate-argv]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/candidate/argv.json
[prov]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt
[summarize]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/summarize.py

[fork-log]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/original/forks.log
[replay]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/original/src/isla-lib/examples/unwrap_replay.rs
[hits-first]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/original/hits.log
[hits-rest]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/original/rest/
[lib-args]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/regression/prebuilt/argv.json
[lib]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/regression/prebuilt/lib.log

[base-summary]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/base/summary.json
[candidate-raw]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/candidate/raw.log
[candidate-stop]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/candidate/output/process/UNWRAP_CANDIDATE-138841.json
[retry-summary]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/candidate-retry/summary.json

[paired-base]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/base/summary.json
[paired-candidate]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/candidate/summary.json
[paired-base-log]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/base/retained.log
[paired-candidate-log]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/candidate/retained.log
[base-cpu]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/base/observed-cpu.jsonl
[candidate-cpu]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/candidate/observed-cpu.jsonl
[base-manifest]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/base/cache/STORE/manifest.json
[candidate-manifest]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/candidate/cache/STORE/manifest.json
[cache-details]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/cache-tree.log
[cache-bb]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/cache-base-base.log
[paired-run]: ../../../../../.worktree/isla-unwrap-reuse-20261125/output-unwrap/paired/run.py
