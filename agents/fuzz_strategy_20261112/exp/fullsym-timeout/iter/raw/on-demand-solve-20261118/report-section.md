

## 按需求解

**2026-11-18：可切换原型与短测已完成，建议保留实验模式，不推广为默认，也不合并。** 新模式确实消除了路径同步的 native push：关闭 lazy scope 的 LOAD 30秒对照中，增量侧43,554次 push／线程累计321.8秒，按需侧均为0。但已有defer＋lazy的120秒对照收益不稳定：LOAD scope峰值4.030→3.487GiB，STORE反而3.751→5.672GiB；STORE正常终态速率23.5→19.0条／分钟。缓存命中约25%–27%，没有抵消重复求解成本。两侧所有PMP64成功提交均为0，完整DAG与真实resident两输入语义未验收。

按[简报](brief-on-demand-solve.md)仅在 `.worktree/isla-on-demand-20261118`／`exp/on-demand-solve-20261118` 实施，基线 `fe2c9e08ce961cf00b8b35090ad30772dcbf3bbd`，开始干净。源码、测试与使用说明留在该树；本节及原始资料按简报写入指定位置。没有Git写操作、合并或push，没有修改Sail模型、IR、基础配置和其它工作树。所有本路请求已终结、OOM0、无本路模型进程残留。

### 实施前设计与实际契约

[一页设计](raw/on-demand-solve-20261118/plan.md)在实现前写入；[本次增量审查](raw/on-demand-solve-20261118/review.md)、[完整补丁（含新增文件）](raw/on-demand-solve-20261118/candidate.patch)和[版本来源](raw/on-demand-solve-20261118/provenance.json)可独立查阅。

先修正生命周期前提：当前 `LocalFrame`／冻结任务携带 `Checkpoint`，其定义／约束执行记录通过 `Arc<Trace>` 共享，**冻结帧本身不持native solver**。`Solver::from_checkpoint`恢复时才重放；当前resident基线也已按批恢复，默认batch=T。旧“每条保存路径各持一个冻结solver”只描述旧resident恢复后的持有方式，不能概括所有路径快照。

当前增量模式在 `Solver::new` 创建native solver。事务保存符号表、模型、事件偏移和统计；带guard时push/assert，lazy仅在defer内改用延迟AST。内层提交包装guard→断言，最外层发布；回滚恢复符号表并截断事件。next_var不回退，全局枚举定义仍保留。新模式沿用这些发布、回滚和认证规则，只改变后端存在时间。

运行时入口：

```toml
[execution_limits]
solver_mode = "on_demand" # 或 "incremental"，默认 incremental
```

CLI为 `--solver-mode on_demand`／`--solver-mode incremental`，覆盖TOML；非法值拒绝，初始化前冻结，不用环境变量选模式。

- 新逻辑放在 `isla-lib/src/smt/on_demand.rs`。定义仍即时建立Context AST，供length／类型查询等现有接口使用；并非AST也延迟。定义和约束的路径前缀复用既有Trace／Checkpoint共享。活动Solver的已发布断言另用不可变Arc链持有AST；恢复时重建该本地链，不声称跨Context共享Z3对象。
- 新模式活动Solver没有native solver。guard全部复用延迟AST表示，不随事务push／pop。真实check才装入**全部已发布断言＋缓冲断言＋活动guard＋目标**，创建临时solver；不切片，不削弱前提。Sat模型独立增引用，查询结束释放临时solver。暂不复用native前缀，因而每次都有重新装配／内部化成本。
- 缓存键为同Context中完整约束AST集合的排序去重结果；保留AST引用，避免指针重用。每个Solver最多16项，保存Sat及模型或Unsat；Unknown／超时不缓存。回滚、改绑后重新形成完整键，不依赖会回退的事务编号。不跨Solver／Context命中，也不把不同但等价的公式保证规范化到同一键。
- 分支可行性、臂／区域出口、范围／模型必需查询、断言义务保持原调用点；defer仍按原规则返回Unknown，出口认证未放宽。义务验证器从原入口域恢复，并采用选择的模式；未把后续正常结果约束用作错误不可达的证明。
- `lazy_z3_scope`只在旧模式按原规则生效；新模式本身无native guard栈。旧witness_eval／native_snapshot／prefix_compact是增量后端的优化，新模式采用完整集合缓存＋临时求解，不沿用其优化路径。显式枚举作用域也逐次按需查询，保留模型归还及深度／事件检查。
- resident不改调度／分批策略，恢复时建定义AST而不建native solver，bind／judge真实查询时才创建临时solver。公开恢复入口和义务内部恢复有定向测试，**真实PMP=2两输入resident尚未跑过本候选**。
- 主solver文本转储在新模式中明确panic，不fallback；检查点的超时／诊断文本仍在专用native构造中生成。持久断言链迭代释放，避免长链析构递归。

### TDD、限定回归与审查

先写4项核心红测，初次因新API不存在而编译失败；实现后通过，再补公开恢复／义务验证器覆盖。最终5项覆盖分支两极与模型、嵌套回滚、完整键命中及符号改绑、guard提交／检查点、公开恢复和入口域义务。结果与命令见[验证清单](raw/on-demand-solve-20261118/validation.json)、[初始红测](raw/on-demand-solve-20261118/tdd-red.log)、[最终核心测试](raw/on-demand-solve-20261118/tdd-core-final.log)。

| 验证 | 实际结果 |
| --- | --- |
| 新核心测试 | 5通过 |
| 指定基线区域套件 | 118通过、5忽略 |
| 去重／义务套件 | 14通过；义务另有区域套件覆盖 |
| 共享历史 | 4通过 |
| 配置（含新模式解析） | 49通过 |
| isarch二进制单测 | 27通过 |
| release／cargo fmt --all --check／git diff --check | 通过 |

**数量按实际源码记录，未把brief的120／18照抄成通过数。** 原区域／去重／共享历史测试内容未改。默认回归采用incremental；新模式有5项定向测试及下述真实探索，不称旧套件已全量跨模式复验。最初未加 `--lib` 的测试还编译到既有 `path_cache_golden`，遇到未适配共享历史Arc类型的夹具错误，保留在[日志](raw/on-demand-solve-20261118/tdd-green.log)，未扩修；后改为库单测。`obligations-tests.log`的过滤器匹配0项，不算验证通过，真正义务覆盖位于dedup／region套件。

构建使用Rust1.93.1、官方Z3 d6c9b4fbb／5.4.0，`cargo build --release --locked --bin isarch -j 8`，独立target、RUST_MIN_STACK=67108864。没有启动额外agent；本轮审查只针对本次增量，未发现致命问题。实现通过和完整语义签收分开。

### 实验输入、预算与调度

全部成对对照使用**同一候选二进制、同一输入、同一本机、T32**。IR为 `exp/cache/inputs/rv64d.ir`，配置为 `raw/merge-iterate-20261116/inputs/current.toml`：PMP count=64／usable_count=32；不改前态或模型。CLI开启path-merging、defer、lazy scope、witness-eval、原查询／成本／内存诊断；只切solver-mode。完整argv／inputs见各task JSON。

提交前预算分三档记录在[设计及调度选择](raw/on-demand-solve-20261118/plan.md)：

1. LOAD／STORE各一对：程序墙钟30s，scheduler外限45s，逐路径30s，T32／scope32GiB。
2. 数据不足看PMP64，再各一对：程序120s，外限135s，逐路径30s，T32／32GiB。
3. 隔离push的一对LOAD：仅双方CLI改lazy_z3_scope=false；程序30s，外限45s，其余不变。

全部走现有 `scheduler/scripts/run_remote.py`，带 `--continue-on-timeout --continue-on-error`，不指定preston、不降T、不自行排队。首次独立4090 controller被已有controller占用，取消4个未派发请求；随后向该常驻队列追加4项，仍未派发时取消本路等待项。保留其它任务与其controller。本机上一批退出后转本机，但另一会话又占用本机，仍由scheduler自然等待释放。首次本机4项因未建立inputs链接返回127，Isla未启动；补齐链接后以新ID重试。这些不计入性能样本。

实际有效批次为[30秒](raw/on-demand-solve-20261118/local-s30r1-batch.json)、[120秒](raw/on-demand-solve-20261118/local-s120-batch.json)、[push探针](raw/on-demand-solve-20261118/local-push30-batch.json)，统一使用本轮 `scheduler-local.conf`，分别对应 `scheduler-local-s30r1`／`scheduler-local-s120`／`scheduler-local-push30` 日志。各run均本回合轮询到终结。

### 120秒主对照

| 指标 | LOAD增量 | LOAD按需 | STORE增量 | STORE按需 |
| --- | ---: | ---: | ---: | ---: |
| 已返回真实check数，末次快照 | 3656 | 3669 | 3951 | 3344 |
| check耗时，线程墙钟累计秒 | 159.660 | 322.970 | 178.236 | 252.588 |
| 按需构建次数／装配累计秒 | — | 3670／11.733 | — | 3355／8.324 |
| 完整集合缓存命中／查找 | — | 1228／4898 | — | 1220／4575 |
| 命中率 | — | 25.07% | — | 26.67% |
| push次数／耗时 | 0／0 | 0／0 | 0／0 | 0／0 |
| scope峰值GiB | 4.030 | 3.487 | 3.751 | 5.672 |
| 末次采样RSS GiB | 3.939 | 3.428 | 3.678 | 5.607 |
| 末30秒RSS斜率GiB／分钟 | 0.731 | 0.341 | 0.987 | 2.388 |
| 末次保留路径数 | 92 | 88 | 83 | 63 |
| 总RSS／保留路径，MiB代理 | 43.84 | 39.89 | 45.38 | 91.13 |
| 正常／模型异常终态 | 53／39 | 52／36 | 47／36 | 38／25 |
| 正常终态／分钟 | 26.5 | 26.0 | 23.5 | 19.0 |
| 全部终态／分钟 | 46.0 | 44.0 | 41.5 | 31.5 |
| 最大PMP轮数 | 64 | 61 | 63 | 64 |
| PMP64成功提交 | 0 | 0 | 0 | 0 |
| 子返回码 | 124 | 124 | 124 | 124 |

[结构化汇总](raw/on-demand-solve-20261118/comparison.json)、[分析入口](raw/on-demand-solve-20261118/analyse.py)及各项 `*-memory.csv`保留曲线。check／构建计数是末次已输出累计快照；TERM可能截断在途查询及最后日志，构建数大于返回check数属在途／截断边界。线程墙钟可大于程序120秒，不是CPU时间，也不是单查询延迟。按需装配包括创建和加入断言，**内部化仍可发生于check，不能把11.733／8.324秒当作全部重复内部化代价**。本轮未精确拆分check中的内部化与搜索。

RSS斜率按MEMORY_STATS及相邻probe时间拟合，非严格同步；使用末30秒观察增长，不外推到长跑。总RSS含活动路径、IR、AST和全局数据；除以保留路径只给进程口径代理，**不是单路径对象大小或线性内存保证**。scope峰值取内核memory.peak，未用空白的time.txt伪造RSS峰。

两侧已有defer＋lazy，push均0，故本表不能重现旧push65%成本。LOAD按需check累计约2.02倍、正常速率约相同；STORE累计约1.42倍、正常速率低约19.1%，峰值内存高约51.2%。窗口内调度／路径前缀不同、无重复试验，因此这些是候选评估数据，不是严格加速因果估计。

30秒起步同样全部124、正常终态0、PMP提交0；LOAD scope峰3.428→3.549GiB、STORE3.482→2.951GiB，按需命中率26.87%／27.03%。短窗口方向随输入和推进阶段变化，不能只挑STORE30秒较低的峰值作结论。

### lazy关闭的push对照

| LOAD，30秒 | 增量 | 按需 |
| --- | ---: | ---: |
| 已返回真实check数 | 1097 | 814 |
| check累计秒 | 62.085 | 87.927 |
| native push次数 | 43,554 | 0 |
| push线程累计秒 | 321.822 | 0 |
| 采样轮次native_scope占比 | 73.82% | 0 |
| 按需构建／累计装配秒 | — | 815／2.037 |
| 缓存命中 | — | 315／1130＝27.88% |
| scope峰GiB | 3.406 | 3.378 |
| 最大PMP轮数／64轮成功提交 | 33／0 | 60／0 |
| 正常／异常终态 | 1／9 | 0／0 |
| 子返回码 | 124 | 124 |

这里native_scope占比来自已完成轮次成本采样，含原scope边界开销；push321.822秒为全线程全窗口计时，二者分母不同。按需确实避免了push内部化路径，并推进更多轮次；仍无成功PMP64提交，且没有正常终态产出，不称完整性能或覆盖通过。

### 风险、收尾与下一步

本轮10次实际模型执行均限时124，无完整clause或DAG；PMP64“达到第64轮”与“出口认证后提交”分开，后者为0。没有新manifest可据此签完整探索，也没有以部分终态替代真实两输入judge。完整DAG、全域等价、STORE长期收敛、真实resident两输入、任意规模内存上限、跨Context／跨路径缓存与重复内部化的精确分摊均未验证。

16项缓存只限制项数，单项完整公式及模型可以增长；定义AST、事务符号表、共享执行记录仍驻留。STORE的内存回升尚未逐对象归因，不能直接说全是缓存或Z3。新模式没有复用增量学习，25%–27%命中仍留下数千次完整求解；这正是当前负收益风险。主模式语义未要求修改，停止条件未触发OOM；数据已足以否定“去掉push即可普遍改善”，不升级长跑。

建议保留默认incremental与本候选，不合并。下一步优先在同一有限场景内区分按需缓存／模型保留、反复装配与check内部化成本，再评估同Context的有界查询复用或共享缓存；这些属于后续改动，本轮未擅自加入。若要进入合入评估，先补本候选真实PMP=2两输入resident语义签收，再谈更大规模或完整DAG。

[退出审计](raw/on-demand-solve-20261118/exit-audit.json)共22个请求：8项启动前取消、4项准备失败127、10项模型执行124；全部execution_confirmed、无遗留进程组，14个实际scope均inactive且ControlGroup为空，OOM0。本轮5个独立controller均已退出；共享4090 controller可能继续服务他路，未停止或取消其它任务。未Git提交、合并、push。
