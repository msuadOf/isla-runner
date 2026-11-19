# PMA 查询原进程与离线差距：详细证据

本轮确立了进程内 Z3 内存统计锁的放大作用。32 个独立 Context 仍共享进程级统计锁；拆成进程可隔离这把锁。旧查询没有线程 CPU 记录，不能追补原 34.054／10.838 秒的逐秒百分比。

## 已确认事实

- 原010／019是独立solver；同执行Context复制完整断言，不是跨Context隔离。源码与scopes=0／前置statistics支持fresh查询，不能把原区域solver的旧lemma归因直接搬来。新诊断额外区分主solver、区域solver及fresh solver。
- 原010的rlimit增量5592950，离线5650505；decisions20994／20513。019的对应差异约1.5倍，不能用搜索工作增长解释40—70倍墙钟差。统计计数不是时间百分比。
- 010同步32线程的10秒CPU采样：86.3%栈经过memory::get_allocation_size；32个返回check合计93.9%线程CPU在内核态。因此CPU≈墙钟不代表公式真在算，内核锁自旋也消耗CPU。
- 只读复用既有atomic getter候选，010／019的32线程五轮各160次全部SAT，墙钟中位0.803／0.535秒；不修改系统安装，不据此签PMP开启全域收益。

## 全部离线组

表内墙钟/CPU为所有已返回检查的中位；五轮完整时每轮并发N份，另存每轮中位的中位。Unknown是单次30秒资源删失；整组30秒试探后不足者放宽120秒，仍不足五轮就按预算停止。表中返回数可包含被包装外限截断的轮次，不能将部分轮冒充五轮完成。

| 任务 | 完整轮／返回 | SAT／UNSAT／Unknown | 墙钟中位(s) | 线程CPU中位(s) | 大缺页 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `pmagap-load-query-001-process1-default-mem0-120s` | 5／5 | 5／0／0 | 10.243 | 10.239 | 0 |
| `pmagap-load-query-001-process1-default-mem0-30s` | 2／2 | 2／0／0 | 9.834 | 9.833 | 0 |
| `pmagap-load-query-001-process16-default-mem0-120s` | 5／80 | 80／0／0 | 17.810 | 17.800 | 4 |
| `pmagap-load-query-001-process32-default-mem0-120s` | 3／97 | 37／0／60 | 30.135 | 29.968 | 3 |
| `pmagap-load-query-001-process8-default-mem0-120s` | 5／40 | 40／0／0 | 13.110 | 13.109 | 5 |
| `pmagap-load-query-001-push1-default-mem0-120s` | 5／5 | 5／0／0 | 12.700 | 12.698 | 0 |
| `pmagap-load-query-001-thread32-arena1-mem0-120s` | 3／96 | 0／0／96 | 36.466 | 33.484 | 0 |
| `pmagap-load-query-001-thread32-default-mem0-120s` | 3／96 | 27／0／69 | 30.192 | 29.274 | 0 |
| `pmagap-load-query-001-thread32-default-mem0-120s-atomic` | 3／96 | 7／0／89 | 30.268 | 29.953 | 14 |
| `pmagap-load-query-001-thread32-default-mem0-120s-gate1` | 0／11 | 11／0／0 | 57.118 | 9.737 | 0 |
| `pmagap-load-query-001-thread32-default-mem32-120s-pressure-v5` | 2／64 | 0／0／64 | 30.425 | 29.570 | 2 |
| `pmagap-load-query-001-thread32-jemalloc-mem0-120s` | 3／96 | 77／0／19 | 29.409 | 29.325 | 0 |
| `pmagap-load-query-001-thread32-tcmalloc-mem0-120s` | 3／96 | 31／0／65 | 30.215 | 30.011 | 0 |
| `pmagap-n0-store-query-010-process1-default-mem0-30s` | 5／5 | 5／0／0 | 0.484 | 0.484 | 0 |
| `pmagap-n0-store-query-010-process16-default-mem0-30s` | 5／80 | 80／0／0 | 0.604 | 0.604 | 17 |
| `pmagap-n0-store-query-010-process32-default-mem0-30s` | 5／160 | 160／0／0 | 0.886 | 0.886 | 4 |
| `pmagap-n0-store-query-010-process8-default-mem0-30s` | 5／40 | 40／0／0 | 0.553 | 0.553 | 1 |
| `pmagap-n0-store-query-010-push1-default-mem0-30s` | 5／5 | 5／0／0 | 0.110 | 0.110 | 0 |
| `pmagap-n0-store-query-010-shared32-serial-120s` | 5／160 | 160／0／0 | 0.519 | 0.519 | 0 |
| `pmagap-n0-store-query-010-thread32-arena1-mem0-120s` | 3／96 | 0／0／96 | 30.001 | 28.835 | 0 |
| `pmagap-n0-store-query-010-thread32-default-mem0-120s` | 3／96 | 0／0／96 | 30.001 | 28.901 | 0 |
| `pmagap-n0-store-query-010-thread32-default-mem0-120s-atomic` | 5／160 | 160／0／0 | 0.803 | 0.777 | 542 |
| `pmagap-n0-store-query-010-thread32-default-mem0-120s-gate1` | 5／160 | 160／0／0 | 8.701 | 0.527 | 0 |
| `pmagap-n0-store-query-010-thread32-default-mem32-120s-pressure-v5` | 2／64 | 23／0／41 | 30.000 | 28.758 | 0 |
| `pmagap-n0-store-query-010-thread32-jemalloc-mem0-120s` | 3／96 | 0／0／96 | 30.001 | 28.855 | 0 |
| `pmagap-n0-store-query-010-thread32-tcmalloc-mem0-120s` | 3／96 | 0／0／96 | 30.023 | 28.845 | 0 |
| `pmagap-n0-store-query-019-process1-default-mem0-30s` | 5／5 | 5／0／0 | 0.264 | 0.264 | 0 |
| `pmagap-n0-store-query-019-process16-default-mem0-30s` | 5／80 | 80／0／0 | 0.364 | 0.364 | 7 |
| `pmagap-n0-store-query-019-process32-default-mem0-30s` | 5／160 | 160／0／0 | 0.545 | 0.545 | 46 |
| `pmagap-n0-store-query-019-process8-default-mem0-30s` | 5／40 | 40／0／0 | 0.309 | 0.309 | 2 |
| `pmagap-n0-store-query-019-push1-default-mem0-120s` | 5／5 | 5／0／0 | 0.094 | 0.094 | 0 |
| `pmagap-n0-store-query-019-shared32-serial-120s` | 5／160 | 160／0／0 | 0.301 | 0.301 | 0 |
| `pmagap-n0-store-query-019-thread32-arena1-mem0-120s` | 5／160 | 160／0／0 | 8.653 | 7.951 | 0 |
| `pmagap-n0-store-query-019-thread32-default-mem0-120s` | 5／160 | 160／0／0 | 6.721 | 6.453 | 0 |
| `pmagap-n0-store-query-019-thread32-default-mem0-120s-atomic` | 5／160 | 160／0／0 | 0.535 | 0.527 | 0 |
| `pmagap-n0-store-query-019-thread32-default-mem0-120s-gate1` | 5／160 | 160／0／0 | 4.580 | 0.277 | 0 |
| `pmagap-n0-store-query-019-thread32-default-mem32-120s-pressure-v5` | 5／160 | 160／0／0 | 6.687 | 6.417 | 0 |
| `pmagap-n0-store-query-019-thread32-jemalloc-mem0-120s` | 5／160 | 160／0／0 | 7.316 | 7.029 | 0 |
| `pmagap-n0-store-query-019-thread32-tcmalloc-mem0-120s` | 5／160 | 160／0／0 | 6.791 | 6.444 | 0 |
| `pmagap-thread32-cpu-profile-v4` | 1／32 | 1／0／31 | 30.007 | 28.727 | 0 |

RSS字段属于每次检查所在的进程，不将独立进程的RSS相加当作实际物理内存。`processN`为N独立进程同时各解同一公式；`thread32`为单进程32独立RC Context；`gate1`只串行check，排队计入wall；`shared32-serial`共享Context但整个API区间加锁，真实串行，其check计时不含外层Context锁等待，不能比较为并行吞吐。共享组只解析一次并持有完整断言AST，避免重复声明枚举类型。

`push1`先按导出顺序逐条push/assert，再check；setup另记，不能把check变快等同总成本归零。旧转储没有历史check序列，未重建以前的lemma。

分配器仅诊断launcher使用MALLOC_ARENA_MAX=1或loader --preload；没有向Isla增加环境开关。jemalloc/tcmalloc取本机已安装库，作为显式输入带入4090，不修改远端系统安装。

压力组选32GiB实际匿名页（每4KiB写入），保留并额外持续分配触碰64MiB；pressure.json记录实际RSS。节点只有62GiB物理内存，保守使用56GiB scope并预留20GiB可用。它不等同原64GiB触线上限的回收/OOM环境，不据此全排除极端内存压力。

分配器对照没有通用消除n0锁放大：010三者均96/96 Unknown；019默认/arena1/jemalloc/tcmalloc为6.721/8.653/7.316/6.791秒。PMP代表jemalloc的77/96 SAT优于默认27/96，但均仅三轮，属于待复验线索。40个有返回离线组共3604次检查（2686 SAT/918 Unknown），其中25组完成五轮；另一个30秒试探没有返回，不能填零。

## 原生补采与LOAD对照

### pmagap-isarch-n0-store-190s-v2-includes

已返回range_subset:22共600次，墙钟中位0.024457秒（包含小于1秒的查询）；其中资源诊断60份，CPU累计253.802933秒、内核197.776134秒。观测RSS峰5.782GiB；64轮提交0次；终态日志{'sail_exception': 19, 'normal': 789}。未返回查询不记为零耗时，未完成整条DAG不记PASS。

### pmagap-isarch-off-190s-v2

已返回range_subset:22共26次，墙钟中位69.963789秒（包含小于1秒的查询）；其中资源诊断26份，CPU累计1674.376261秒、内核4.394689秒。观测RSS峰20.215GiB；64轮提交32次；终态日志{'sail_exception': 10, 'normal': 1}。未返回查询不记为零耗时，未完成整条DAG不记PASS。

### pmagap-isarch-on-190s-v2

已返回range_subset:22共3次，墙钟中位49.276428秒（包含小于1秒的查询）；其中资源诊断2份，CPU累计57.028228秒、内核0.522049秒。观测RSS峰9.351GiB；64轮提交32次；终态日志{'sail_exception': 5}。未返回查询不记为零耗时，未完成整条DAG不记PASS。

LOAD同最终isarch-gap-v2、同官方库、同完整配置及环境，T32／4090；程序逐路径180秒，包装190秒，scheduler240秒。开启侧只多--smt-check-concurrency 1。不同查询样本与推进量不能拿位置中位数直接计算纯加速比。降低RSS也可能来自推进更少。

## 实施与验证

指定工作树ef1fc4e1加未提交五文件修改：复用已有慢查询CLI，增加线程CPU（含用户/内核）、上下文切换、大小缺页、前后全进程RSS；默认关闭。通用--smt-check-concurrency N缺省不限，RAII许可覆盖三种check，不改变约束、结果或模型读取；model_eval不占许可，无模型/位置特判、无fallback。

资源测试及许可测试先红后绿；最终8项dump、2项许可、116区域（另5忽略）、14去重/义务、fmt及release通过。初始区域测试缺少既有64MiB线程栈而溢出，原失败保留，正确栈配置补验通过。最后诊断字段变更后116/14又以closure日志补验最终源版本。不运行全仓长测或重复已通过检查。详见[局部自审](review.md)与各log。

## 准备失败与边界

一次任务JSON写读竞争使matrix-scheduler在未启动计算时125退出；后续冻结文件并采用现有append_queue。仅4090的本路scheduler配置避免预检占用其它节点，不改基础配置或他路锁。n0首次漏列base-frozen.toml相对include，在读配置时退出；补输入清单后才有一次真实STORE运行。两项LOAD不重跑。实际受测输入版本以各state冻结manifest为准。

## 退出审计

{"actual_attempts": 45, "all_actual_exited": true, "oom_count": 0, "runs_still_active": [], "unknown_cleanup": [], "unresolved": []}

全部任务、外限、精确argv与输入见各task.json／batch.json，逐check statistics和时间见results.jsonl／partial.jsonl。对应汇总offline-summary.json、native-summary.json、source-audit.json、original-vs-offline-work.json、online-config-audit.json、exit-audit.json。

本轮不提交、不push、不合并，不修改模型、基础配置、其它工作树或共享Z3安装。完整LOAD／STORE各≤2h、极端内存压力精确占比、PMP开启整条加速及全域语义均未验收。
