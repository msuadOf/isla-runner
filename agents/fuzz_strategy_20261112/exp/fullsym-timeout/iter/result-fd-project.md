# 有限域投影的断言复用

**达到 400 秒机制目标。** 全符号 LOAD 的第四次 PMP 扫描首条折叠由 550.95 秒提前到 272.23 秒，提前约 279 秒。到 400 秒，候选的七个长根都进入第四次扫描，基线为零。两版仍各有七个在途长根、31 个已完成根。候选推进了更多区域，峰值 RSS 也由 17.82 增至 32.73 GiB。整条 LOAD 的 DAG 仍未完成。 [基线分账](artifacts-fd-project/baseline-details.json) · [候选分账](artifacts-fd-project/candidate-details.json)

## 探针配置

同一冻结 LOAD、B-retry、T64、逐路径 3600 秒，程序限时 400 秒，调度外限 480 秒，单项 RSS 限额 64 GiB。节点为 `public-Super-Server`。本轮用采样包装器一次收齐进度、栈和退出证据。父仓 `c9752a57` 的 Isla gitlink 是本工作树的起点 `610f50f1`，历史基线使用 `ebd92a44`。两版复用同一份冻结 IR、场景、Z3 和观察器，场景采用原有深度与候选集合。本轮直接用指定工作树编出带符号的 release，与历史采样保持相同的 5 秒 GDB 间隔。源码和报告留在独立分支工作树，提交与合并按简报交由 Claude。两份历史基线中，600 秒常规探针可定位第四次折叠的时间；400 秒带 GDB 的历史探针也仅出现前三次扫描，末次快照同为 84 个在途、31,394 个已结束区域。 [实参](artifacts-fd-project/load-400/argv.txt) · [调度条目](artifacts-fd-project/load-400/batch.json) · [资源策略](artifacts-fd-project/load-400/scheduler-resource-policy.json) · [历史采样](../isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/raw.log)

## 同线程数的 LOAD 对照

| 指标 | 历史基线 | 投影优化 |
| --- | ---: | ---: |
| 第四次扫描首条折叠，程序诊断秒 | 550.953–550.958 | 272.225–272.230 |
| 400 秒内有第四次折叠的扫描实例 | 0 | 7 |
| 最后完整快照的长根数（已在途至少 60 秒） | 7 | 7 |
| 完成根数（均成功） | 31 | 31 |
| 已结束区域数 | 31,394 | 41,488 |
| 快照中在途区域峰值 | 84 | 112 |
| 最后完整快照在途区域数 | 84 | 105 |
| 400 秒内观测到的峰值 RSS，GiB | 17.82 | 32.73 |

两个时间区间取首条折叠前后的程序诊断时钟。候选包装器按日志字节数另测得 272.818–273.319 秒，含启动偏移。冻结配置中前三次扫描的折叠深度依次为 5、11、17，第四次为 25，两版的第四次首条均为 `pmpCheck@80`。按全局日志，前三次扫描的最后一条折叠到第四次首条折叠之间，基线约 280 秒，候选约 133 秒。两端可能来自不同根。RSS 取窗口内的进程采样高水位，基线约每 5 秒采一次，候选约每 0.5 秒采一次。候选 400 秒时已经处理更多区域，RSS 差值不能单独归因于缓存。 [基线首条折叠](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L78056) · [候选首条折叠](artifacts-fd-project/load-400/raw.log#L74826) · [包装器时间及 RSS](artifacts-fd-project/load-400/sampling.jsonl)

### 七个长根各推进了多少步

同一 task 的两版路径签名相同。根号是该次进程的 `attempt`。在途步数取快照 18 到 25 的 `merge_inflight.steps` 差值，基线两端约 290.19／397.04 秒，候选约 291.32／398.32 秒。IR／控制步取第三次扫描结束后，同一 `segment` 首条 `pt_walk:73` 到 400 秒内末条 `PATH_ACCOUNT progress` 的 `totals.steps`／`control_steps` 差值。最后一列是末条分账已记录的 PMP 总回合数，三次完整扫描对应 192 回合。

| task | 根号 基线／候选 | 在途步增量 基线／候选 | 基线 IR／控制步增量 | 候选 IR／控制步增量 | 候选 PMP 回合 |
| ---: | ---: | ---: | --- | ---: | ---: |
| 274 | 7367／6080 | 0／43,436 | 仅一次打点 | 31,832／2,608 | 240 |
| 275 | 3050／3050 | 0／43,815 | 仅一次打点 | 33,785／2,767 | 243 |
| 276 | 19／29 | 0／38,020 | 2／0 | 38,340／3,138 | 250 |
| 277 | 7911／6991 | 11／39,681 | 仅一次打点 | 29,228／2,396 | 236 |
| 278 | 3063／3093 | 0／45,668 | 尚无 73 打点 | 32,483／2,661 | 241 |
| 279 | 31／26 | 0／34,040 | 仅一次打点 | 42,399／3,545 | 256 |
| 280 | 5989／6064 | 0／40,192 | 仅一次打点 | 28,577／2,343 | 235 |

例如 task 276 在基线的两次切片打点之间仅增加 2 个 IR 步、0 个控制步。候选从切片打点到末条分账增加 38,340 个 IR 步、3,138 个控制步，PMP 累计到 250 回合。基线 task 278 的末条分账还在 `pt_walk:69`。表中打点不足的格子无法给出精确差值。 [逐根基线记录](artifacts-fd-project/baseline-details.json) · [逐根候选记录](artifacts-fd-project/candidate-details.json) · [提取脚本](artifacts-fd-project/compare.py)

### 剩余开销

250–395 秒的 30 次 GDB 采样均成功，共 210 条活跃线程栈。原单锚点投影由历史 189/210 条降到本轮可明确归属的 26/210 条。第四次折叠出现后的 275–395 秒，175 条栈有 **116 条（66.3%）** 落在 `finite_domain_bool` 对分支候选逐条代入路径断言的闭包，14 条仍在 `project_finite_values`。其余包含 6 条上界搜索、2 条联合有限域、1 条内存诊断、36 条未能归属。这两个同墙钟窗口中程序所处阶段不同，比例描述采样位置。GDB 附加到退出累计 9.67 秒。 [GDB 栈](artifacts-fd-project/load-400/stack-365s.txt) · [逐帧符号化](artifacts-fd-project/load-400/symbolized.jsonl) · [分时段归属](artifacts-fd-project/load-400/projection-phases.json) · [分支断言代入](isla-lib/src/smt/finite_domain.rs#L333)

400.000 秒发 TERM，403.920 秒回收 isarch（退出状态 −15）。scheduler 在 404.213 秒确认任务结束，包装器返回 0，任务组清理完成。单场窗口内未发布完整 DAG。下一处有栈证据的热点是上述分支判定，适合单独核对其候选排除缓存。 [子进程退出](artifacts-fd-project/load-400/exit.json) · [scheduler 终态](artifacts-fd-project/load-400/scheduler-result.json) · [归属脚本](artifacts-fd-project/classify.py)

## 实现与等价性

旧投影保留在测试模块。现在从候选中选第一个与锚点不同的值，给每条路径断言做一次代入。如果返回原 AST，整组候选共享该断言的结构判定。若所有候选已等于锚点，这一轮可以直接使用原式，缓存里仍然保留该断言的依赖状态。无关恒假断言和互相矛盾的公共字面量都使值域为空。相关断言各自代入每个候选，并与公共字面量核对。字面量识别使用化简后的 AST。只有原来可认证的候选才计为精确，派生锚点继续检查绑定等式。 [投影](isla-lib/src/smt/finite_domain.rs) · [旧实现与对照夹具](isla-lib/src/smt/finite_domain/tests.rs)

原索引只保存断言在迹中的位置和分支候选。现在用已有位置索引追加翻译新断言和活动条件，按断言及锚点的 Z3 AST 指针记录依赖关系，按断言 AST 指针保存结构判定及化简后的残余式。每个求解器持有本 Context 的原生引用，回滚、改绑、条件改写或后缀重排走已有索引失效入口。普通追加只使分支候选失效。由检查点新建的求解器从空缓存开始。 [索引与引用释放](isla-lib/src/smt/finite_domain/prefix_index.rs) · [求解器构造](isla-lib/src/smt.rs) · [事务](isla-lib/src/smt/transaction.rs)

## 红绿测试与构建

| 计数夹具 | 修改前 | 修改后 |
| --- | --- | --- |
| 256 条无关断言、1 条相关断言、16 个候选 | 4,128 次代入，4,112 次结构判定 | 288 次代入，272 次结构判定 |
| 258 条断言、2 个候选，在同一锚点第二次调用 `finite_domain` | 258 次翻译，261 次代入，259 次结构判定 | 0 次翻译，4 次代入，2 次结构判定 |
| 缓存已建立，增加 1 条断言后再次取首个锚点的域 | — | 1 次翻译，5 次代入，3 次结构判定 |

两轮先运行 `cargo test -p isla-lib --lib projection_ -- --test-threads=1 --nocapture`。第一轮旧循环超出次数断言，第二轮首次和再次调用计数相同。实现后均通过。对照覆盖公共恒真、恒假、未定断言、正反字面量冲突、派生锚点、见证复用及 Known／Bounded／Unknown。另测新增断言、切换锚点、保存点位置复用、条件提交和不同 Context 重放。 [第一轮红测](artifacts-fd-project/step1-red.log) · [第一轮通过](artifacts-fd-project/step1-green.log) · [第二轮红测](artifacts-fd-project/step2-red.log) · [最终有限域验证](artifacts-fd-project/test-finite_domain.log)

在该工作树运行 `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` 和 `cargo build --release --bin isarch`，均成功。官方 Z3 使用基线的 `z3-official-d6c9b4fbb`。限定库回归均以 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1 --nocapture` 执行。各筛选词之间有交集。 [release 构建](artifacts-fd-project/release.log)

| 筛选词 | 通过 | 忽略 | 失败 |
| --- | ---: | ---: | ---: |
| [finite_domain](artifacts-fd-project/test-finite_domain.log) | 28 | 0 | 0 |
| [region](artifacts-fd-project/test-region.log) | 325 | 22 | 0 |
| [loop](artifacts-fd-project/test-loop.log) | 54 | 1 | 0 |
| [merge_diagnostics](artifacts-fd-project/test-merge_diagnostics.log) | 8 | 0 | 0 |
| [ptwalk_bound](artifacts-fd-project/test-ptwalk_bound.log) | 3 | 0 | 0 |

<a id="fd-branch"></a>

## 第二轮　分支判定与 600 秒 LOAD

**七个长根都进入第五次 PMP 扫描。** 第四次扫描首条折叠从上一版的 **272.23 秒**提前到 **240.38 秒**，第五次扫描首条在 **535.52 秒**，最后一个长根在 **596.95 秒**也留下第五次扫描的折叠。600 秒内仍有七个长根在途，完成根数为 31，全部成功。没有长根汇合或完整 LOAD DAG。 [第四次首条](artifacts-fd-branch/load-600/raw.log#L74478) · [第五次首条](artifacts-fd-branch/load-600/raw.log#L101707) · [逐根分账](artifacts-fd-branch/load-600/metrics.json)

### 同一 LOAD 的实测进度

| 指标 | 上一版，400 秒 | 本轮，400 秒 | 本轮，600 秒 |
| --- | ---: | ---: | ---: |
| 第四次扫描首条折叠，程序秒 | 272.23 | 240.38 | 240.38 |
| 第五次扫描首条折叠，程序秒 | 窗内未见 | 窗内未见 | 535.52 |
| 已进入第五次扫描的长根 | 0 | 0 | 7 |
| 在途长根／完成根 | 7／31 | 7／31 | 7／31 |
| 已结束区域，末次完整快照 | 41,488 | 41,824 | 48,268 |
| 在途区域峰值，按快照 | 112 | 112 | 124 |
| 峰值 RSS，GiB | 32.73 | 32.86 | 47.27 |

400 秒是两版共同的观察窗，上一版没有 600 秒数据。已结束区域数和至少在途 60 秒的长根数取最后完整快照。上一版 400 秒为快照 25，本轮 400／600 秒为快照 25／38，包装器分别在约 398.3／596.8 秒读到。扫描时间取首条折叠前后的程序诊断时钟。第四次为 240.382–240.387 秒，第五次为 535.523–535.529 秒。独立的外部日志采样把第五次首条夹在 535.817–536.318 秒。RSS 取 isarch 的 `VmHWM`，600 秒列含发送 TERM 前的最后一次读取。 [上一版数据](artifacts-fd-project/candidate-details.json) · [本轮数据和日志行号](artifacts-fd-branch/load-600/metrics.json) · [提取脚本](artifacts-fd-branch/metrics.py)

第四次扫描期间，从首条折叠到七个实例都完成至少 61 条折叠，上一版是 272.23→399.05 秒，约 **126.8 秒**；本轮是 240.38→293.13 秒，约 **52.7 秒**。本轮在 293.86 秒前七个实例都已留下全部 63 条折叠。 [同进度比较](artifacts-fd-branch/fourth-scan.json)

原有折叠诊断追加了 `task` 和 `root_attempt`。每根按日志中首次出现的不同 `pmpCheck.call_instance` 排序，七根前三次折叠深度均为 5、11、17，第四、第五次分别为 25、33。第五次首条依次出现在 task 276（535.52 秒）、279（546.45）、275（556.50）、274（577.50）、277（579.82）、278（588.47）、280（596.95）。全局折叠日志随后触及既有的 2,048 条上限，各根首条已有证据，后续折叠数量只能作为下界。 [折叠诊断](isla-lib/src/executor/region_merge.rs#L2103) · [按根与实例统计](artifacts-fd-branch/load-600/metrics.json)

### 活跃线程栈的热点

250–595 秒每 5 秒一次，70 次 GDB 采样均成功，七个活跃线程共 **490 条栈**。与上一版对齐的 275–395 秒窗口都是 175 条栈，明确出现 `finite_domain_bool` 或新候选排除／锚点遍历函数的栈由 **116 条降到 0 条**。同墙钟窗口内两版已处于不同的扫描阶段，部分原生栈只能定位到直接的 Rust 调用。 [上一版采样](artifacts-fd-project/load-400/projection-phases.json) · [本轮分窗聚合](artifacts-fd-branch/load-600/hotspots.json)

| 250–595 秒可定位的操作或阶段，每栈计一次 | 活跃栈数 | 占比 |
| --- | ---: | ---: |
| `Ast::simplify`，更上层调用者未定位 | 172 | 35.1% |
| `project_finite_values` 单锚点值投影 | 160 | 32.7% |
| `bound`／`resolve` 等上界搜索与定义解析 | 49 | 10.0% |
| `Ast::substitute_many`，更上层调用者未定位 | 37 | 7.6% |
| `combined_values` 联合有限域 | 28 | 5.7% |
| Rust 对象复制 | 17 | 3.5% |
| 内存诊断 | 12 | 2.4% |
| 其余及未定位 | 15 | 3.1% |

可确定上层调用者的最大热点是单锚点值投影。160 条栈全部进入 `Z3_substitute`，其中 **115 条**正在把候选代入已认定相关的断言，**45 条**在依赖缓存首次遇到断言时做探测代入。按原生操作独立计数，490 条栈中 211 条包含 `Z3_substitute`，171 条包含 `Z3_simplify`，这些数量与上表重叠。其余未解析的化简栈不足以归到值投影或联合有限域。本轮保留这两个入口及上界搜索的原算法，便于归因。 [相关断言逐候选代入](isla-lib/src/smt/finite_domain.rs#L535) · [首次探测](isla-lib/src/smt/finite_domain.rs#L503) · [逐栈内联帧](artifacts-fd-branch/load-600/symbolized.jsonl) · [热点聚合脚本](artifacts-fd-branch/hotspots.py)

### 调度与收尾

复用上一场冻结 IR、B-retry TOML、Z3 和原生观察器，使用本工作树的 release。scheduler 仅提交一场 `public-Super-Server` 的 LOAD，`-T 64`，逐路径 3600 秒，程序限时 600 秒、调度外限 720 秒、单项 RSS 64 GiB。GDB 累计附加到退出耗时 22.54 秒，单次中位数 0.316 秒。包装器在 600.001 秒发 TERM，605.973 秒回收 isarch（−15）；scheduler 在 606.367 秒确认结束，返回 0，任务组已清理。缓存目录没有发布 manifest。改动在原工作树中，Git 提交与合并按简报交由 Claude。 [实际命令](artifacts-fd-branch/load-600/argv.txt) · [队列项](artifacts-fd-branch/load-600/batch.json) · [资源限额](artifacts-fd-branch/load-600/scheduler-resource-policy.json) · [子进程退出](artifacts-fd-branch/load-600/exit.json) · [scheduler 终态](artifacts-fd-branch/load-600/scheduler-result.json)

### 实现与语义

两处分支入口都会用到有限域。普通结构判定先化简谓词，未定时调用 `finite_domain_bool`；延后分支可行性检查利用同一函数证明分支不可行。旧算法只在“代入改变了原断言，且残余式恒假”时排除候选。因而无关断言，即使单独化简为假，也不参与这一步。原有的谓词正反两侧、空域、未定返回值以及后续 SMT 认证保持原有语义。 [分支入口](isla-lib/src/smt/dedup.rs#L39) · [结构判定](isla-lib/src/smt/no_smt.rs#L63) · [测试用旧实现](isla-lib/src/smt/finite_domain/branch_tests.rs)

值投影和分支判定现在共用同一份已翻译断言和锚点依赖表。分支首次遇到断言时，按后序遍历共享的 Z3 表达式 DAG，以 AST 身份判断是否包含锚点。同一批后缀中的公共子式只检查一次。遇到未展开的绑定器等形式，沿用原生非恒等代入核实。每个锚点另外保存相关断言列表，每个候选记录已排除或已检查到列表哪一项。普通追加只查新后缀，回滚、改绑和条件改写沿用原索引失效入口。所有指针键由该求解器的 Context 保活。 [新缓存与遍历](isla-lib/src/smt/finite_domain/prefix_index.rs#L26) · [排除判定](isla-lib/src/smt/finite_domain/prefix_index.rs#L290)

### 红绿验证

同一谓词的正反两侧继续使用原有分支缓存。为检验跨调用复用，计数夹具特意换成另一个谓词，保留同一锚点。表中每格依次为断言翻译、原生代入、结构判定次数。 [旧版红测](artifacts-fd-branch/red-count.log) · [候选绿测](artifacts-fd-branch/green.log)

| 输入 | 旧实现 | 本轮 |
| --- | ---: | ---: |
| 首次，258 条断言、16 个候选 | 4,128／4,144／32 | 258／32／32 |
| 相同锚点、不同谓词 | 4,128／4,144／32 | 0／16／16 |
| 在同一前缀切换到第二个锚点、2 个候选 | 516／518／4 | 0／4／4 |

在独立求解器上逐项核对 `Some(true)`、`Some(false)` 和 `None`。夹具覆盖无关恒假断言、代入后改变的断言、空域两侧、恒等代入、派生锚点、多比较对象、追加断言、臂条件、回滚、改绑和不同 Context 的检查点重放。受测起点为 Isla `4880c857`，五组串行筛选分别通过 **30、325、54、8、3** 项，`region` 忽略 22 项，`loop` 忽略 1 项。命令为 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1 --nocapture`。`cargo fmt --all -- --check`、`git diff --check` 和 `cargo build --release --bin isarch` 均通过。 [finite_domain](artifacts-fd-branch/test-finite_domain.log) · [region](artifacts-fd-branch/test-region.log) · [loop](artifacts-fd-branch/test-loop.log) · [merge_diagnostics](artifacts-fd-branch/test-merge_diagnostics.log) · [ptwalk_bound](artifacts-fd-branch/test-ptwalk_bound.log) · [构建](artifacts-fd-branch/release.log)


<a id="fd-related"></a>

## 第三轮　单锚点相关断言的代入与化简

**第五次 PMP 扫描首条折叠由 535.52 秒提前到 170.15 秒。七个原始长根在 246.81–278.36 秒全部结束，成功汇合 0 个。** 每个根都在第五次扫描后被拒绝，未出现同根第六次折叠。其他根随后继续执行。程序在 **298.37 秒、RSS 64.25 GiB** 触发 64 GiB 内存保护，未发布完整 LOAD DAG。 [第五次首条](artifacts-fd-related/load-600/raw.log#L97063) · [首个长根结束](artifacts-fd-related/load-600/raw.log#L121483) · [逐根结果](artifacts-fd-related/load-600/metrics.json) · [退出记录](artifacts-fd-related/load-600/exit.json)

### 进度与内存

| 指标 | 第二轮，同窗 298.37 秒 | 第三轮，内存保护前 298.37 秒 | 第二轮，600 秒 |
| --- | ---: | ---: | ---: |
| 第四次扫描首条折叠，程序秒 | 240.38 | 85.365–85.369 | 240.38 |
| 第五次扫描首条折叠，程序秒 | 窗内未见 | 170.148–170.154 | 535.52 |
| 已出现第五次折叠的原始长根 | 0 | 7 | 7 |
| 原始长根仍在途／拒绝／成功汇合 | 7／0／0 | 0／7／0 | 7／0／0 |
| 已结束根尝试 | 31 | 75 | 31 |
| 其中成功／拒绝／分开交付（`separate`） | 31／0／0 | 62／9／4 | 31／0／0 |
| 已结束区域，最后完整快照 | 41,234 | 80,489 | 48,268 |
| 在途区域峰值，按快照 | 112 | 125 | 124 |
| isarch 峰值 RSS，GiB | 32.86 | 64.25 | 47.27 |

两版在 298.37 秒同窗的最后完整快照编号均为 18。候选的这份快照在程序约 291.20 秒记录，在途区域 54 个，有 10 个在途根，其中 `translateAddrWithPBMT@104` 七个、`translateDataAddr@22` 三个，均不足 60 秒。根的完成数另外按截止前的 `merge_root_end` 计数。按相同执行位置比较，第五次扫描首条折叠前后，第二轮 RSS 是 32.87–32.95 GiB，第三轮是 32.91–32.96 GiB。 [同窗基线](artifacts-fd-related/previous-at-guard.json) · [第二轮全窗](artifacts-fd-branch/load-600/metrics.json) · [候选快照](artifacts-fd-related/load-600/raw.log#L184944) · [折叠前后 RSS](artifacts-fd-related/load-600/stages.json)

原始七根的入口均为 `translateAddrWithPBMT@13`。七份 `merge_root_end.failure` 一致，均为 `pt_walk@269` 的深度 16 区域在 `arm_execution` 执行到 `zeros@0` 时报告 `solver_unknown`。最晚进入第五次扫描的是 task 280，首条在 200.52 秒。按 task 跨根继续追踪，最早的下一条 PMP 折叠在 **247.273 秒**，task 276 的根尝试已由 24 换为 52563，保存点深度由第五次扫描的 33 回到 1。诊断会在原有 2,048 条限额之外保留每次 `pmpCheck` 调用的首条实际折叠，本次共记录 2,071 条 PMP 折叠。 [逐根扫描和拒绝位置](artifacts-fd-related/load-600/metrics.json) · [后继根首条](artifacts-fd-related/load-600/raw.log#L121726) · [首条折叠诊断](isla-lib/src/executor/region_merge.rs#L2098)

### 调用计数与逐项对照

受测起点为已合入的 Isla `9d19f35c`。计数夹具的 32 条断言共用一个含锚点的 ITE，每条另有一个不同的比较式。下表每格为全量 `Z3_substitute` 次数／`structural_bool` 次数。旧实现和候选逐项核对有限域类别与候选值顺序。 [计数夹具](isla-lib/src/smt/finite_domain/tests.rs#L366) · [第一处红测](artifacts-fd-related/red.log) · [常量折叠红测](artifacts-fd-related/red-fold.log) · [最终计数](artifacts-fd-related/final-finite_domain.log)

| 16 个候选的投影 | 第二轮实现 | 第三轮实现 |
| --- | ---: | ---: |
| 首次投影 | 528／512 | 16／32 |
| 前缀相同，换成另一目标 | 528／512 | 16／0 |
| 追加否定字面量，排除一个候选 | 497／482 | 15／1 |
| 回滚后再次投影 | 528／512 | 16／32 |

前两行剩余 16 次全量代入都用于计算目标值。锚点依赖遍历同时登记断言根和通向锚点的 DAG 节点，单个候选只重建这些节点，共享子式只重建一次。对位向量常量等式、布尔非、与、或和条件已知的 ITE 做常量折叠；仍未判明的断言保留精确代入后的 AST，交给原有结构判定。复杂残余缓存“非字面量”这一结果，后续用当前见证状态重新决定 `Known` 或 `Bounded`。可匹配声明的字面量保留其 AST 身份，再与当前公共字面量检查冲突。锚点、候选和需要保留的 AST 由各自的 Context 持有。回滚、改绑或重写沿用前缀索引的失效入口。 [投影实现](isla-lib/src/smt/finite_domain/projection.rs) · [调用入口](isla-lib/src/smt/finite_domain.rs#L465) · [非字面量红测](artifacts-fd-related/red-nonliteral.log)

### 上轮 172 条化简栈的调用者

对历史 172 条未归属栈重新运行 `addr2line -aCfi`，保留所有内联帧并检查调用指令。136 条在 `Ast::simplify` 后给出同一返回地址；该地址之前是 `int3` 填充。其余 36 条在该位置缺少可用的 Isla 代码地址。原始栈无法逐条恢复上层。 [逐栈记录](artifacts-fd-related/old-simplify.jsonl) · [地址与反汇编](artifacts-fd-related/old-callers.log)

为核实归属，单独重放冻结的第二轮 release。直接启动相同机器码的 ELF，通过 `LD_LIBRARY_PATH` 加载同版 Z3。采样副本保留展开信息和符号表，完整 DWARF 在运行后按实际加载基址解码。63 个时点取得 433 条活跃线程栈，162 条经过 `Ast::simplify`，全部得到上层调用点。139 条来自值投影的候选残余判定，2 条来自值投影的公共断言，19 条来自 `combined_values`（13 条在首次检查残余，6 条在随后按真假分流），另有分支有限域和常量绑定各 1 条。前 161 条直接经过 `structural_bool`。这是补采样本的归属分布。 [基线分账](artifacts-fd-related/baseline-600/hotspots.json) · [逐栈内联帧](artifacts-fd-related/baseline-600/decoded-stacks.jsonl) · [实际映射](artifacts-fd-related/baseline-600/proc-maps.txt) · [调度终态](artifacts-fd-related/baseline-600/scheduler-result.json)

### 候选的新热点

内存保护前完成 250–295 秒共 10 次 GDB 采样，取得 **118 条**活跃线程栈，实际每次选中 7–16 个线程。下表每栈只计一次。原始长根陆续退出，280–295 秒的 60 条栈已全部处在七个原始长根结束之后，其中 **25 条**进入原生 Z3 可满足性检查。 [同窗分账](artifacts-fd-related/load-600/hotspots.json) · [阶段与根](artifacts-fd-related/load-600/stages.json) · [逐栈调用位置](artifacts-fd-related/load-600/decoded-stacks.jsonl)

| 250–295 秒的操作 | 活跃栈数 | 占比 |
| --- | ---: | ---: |
| 原生 Z3 可满足性检查 | 31 | 26.3% |
| 读取常量绑定时化简（`ConstBinding::ast`） | 18 | 15.3% |
| 上界搜索与定义解析（`bound`、`resolve` 等） | 14 | 11.9% |
| 相关断言代入与判定 | 14 | 11.9% |
| 查询诊断记录（`probe_query_event`） | 10 | 8.5% |
| Rust 对象复制 | 8 | 6.8% |
| 联合有限域（`combined_values`） | 5 | 4.2% |
| 锚点依赖遍历 | 2 | 1.7% |
| 其他单锚点值投影 | 2 | 1.7% |
| 其余操作 | 14 | 11.9% |

按底层操作另计，118 条中有 38 条经过 `Ast::simplify`，均有上层位置。常量绑定读取占 18 条，相关断言残余占 12 条，联合有限域占 4 条，无关断言占 2 条，数据等式和扩展位宽各 1 条。单独看原生 `Z3_substitute`，同窗基线补采为 28/70，候选为 1/118，这一条来自联合有限域。两版在此墙钟窗口已经执行到不同区域。 [基线同窗](artifacts-fd-related/baseline-600/hotspots.json) · [候选同窗](artifacts-fd-related/load-600/hotspots.json)

### 验证与收尾

最终源码的五组串行库测试，按 `finite_domain`、`region`、`loop`、`merge_diagnostics`、`ptwalk_bound` 顺序通过 **32、325、54、8、3** 项，`region` 忽略 22 项，`loop` 忽略 1 项。命令为 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1 --nocapture`。`cargo fmt --all -- --check`、`git diff --check` 和 `cargo build --release --bin isarch` 通过。中间一次 `region` 运行时测试程序被重链接，22 项自启动子进程报文件不存在；最终五组使用同一版本顺序复验。 [有限域](artifacts-fd-related/final-finite_domain.log) · [区域](artifacts-fd-related/final-region.log) · [循环](artifacts-fd-related/final-loop.log) · [合并诊断](artifacts-fd-related/final-merge_diagnostics.log) · [页表上界](artifacts-fd-related/final-ptwalk_bound.log) · [构建](artifacts-fd-related/final-release.log) · [中间失败](artifacts-fd-related/test-region.log#L605)

两场任务均走 scheduler 的 `public-Super-Server`，使用同一冻结 IR、B-retry 配置、Z3 和观察器。LOAD 为 `-T 64`，逐路径 3600 秒，程序／外限 600／720 秒，单项 RSS 64 GiB。基线补采在 600.04 秒收到 TERM，宽限期结束后被 KILL，618.95 秒回收；7 个预定采样时点跳过，最后一个实际时点为 565 秒。候选包装器约每 0.5 秒读取 RSS，最后一次在 298.369 秒读取 `VmRSS=VmHWM=67,371,876 KiB`，随即发 TERM。isarch 在 304.744 秒被回收（−15），scheduler 在 305.049 秒确认 `finished / error / 1`。400 秒和 600 秒均无候选观测值。两个任务组都已退出；第三轮源码留在独立工作树，Git 提交和合并由 Claude 处理。 [候选命令](artifacts-fd-related/load-600/argv.txt) · [资源策略](artifacts-fd-related/load-600/scheduler-resource-policy.json) · [采样与 RSS](artifacts-fd-related/load-600/sampling.jsonl) · [调度终态](artifacts-fd-related/load-600/scheduler-result.json) · [基线退出](artifacts-fd-related/baseline-600/exit.json)
