# LOAD 的增量代入与化简

**LOAD 同墙钟窗口的 CPU 时间下降 44.2%，原生代入下降 97.4%，峰值 RSS 增加 8.3%。两个完成的长根各快约 25 秒，其余五个长根中四个在共同进度窗口里执行步数较少。两侧完成根数相同，均未写出完整 LOAD DAG，整项 LOAD 验收未通过。**

候选位于 Isla 工作树 `perf/incr-rewrite-20261124`，基于 `ee7db87e`。第一轮用六个独立 TOML 开关做消融，后续已移除。B 保留复杂残余需要的二次处理，实测原生化简输出可能还会改变结构。候选未提交。 [原生化](#原生化2026-11-25)

## 源码核对与实现

| 改动 | 处理方法及边界 |
| --- | --- |
| 1. 分支候选排除 | 原有直接求值未判定时，借用 `AnchorProjection::project_assertion`，同一候选、同一锚点的相关断言共享子式重建表。纯投影进入已有 `Rewrites::single`。代入产生结构变化且结果恒假才排除，绑定器子树仍由 Z3 代入。 |
| 2. 联合候选 | 将已有断言依赖掩码扩展到子式。无关子式沿用原 AST。相关子式按节点与有序局部替换对缓存。命中父节点就截断遍历，包括恒等替换。替换值直接返回，重复键保持原生优先级。绑定器使用完整有序向量走原生代入。每张子图表在一次重建完成时达到 65,536 条便整表释放，可容纳约三个本轮观察到的 1.8 万节点长式。键和值在其 Context 内保活。 |
| 3. 精确布尔化简缓存 | 在持有 AST 的 Context 内用原输入及默认／三项 BV 化简参数模式作键，缓存真值和残余。16,384 条后整表释放。有限 timeout、rlimit 或自定义全局参数走原生入口，原生失败、中断、步数耗尽的结果无法入表。 |
| A. 普通前缀缓存 | 普通和活动守卫分别维护依赖和候选水位。回退先使被删断言对应的 `ExcludedAt` 失效并截断检查水位，再释放相关断言的保活引用。下一次查询重建失去引用的依赖索引。守卫切换通常只清守卫层，发生全量改绑或缓存触及保活水位时可淘汰普通层。普通纯改写到软水位后沿用两代回收。 |
| B. 复用窄化结果 | 已判定真值和稳定的布尔字面量直接使用。派生定义路径如果改用已判定的另一个残余，就同步更新其真值。带未知真值的复杂残余仍经原入口处理，并从精确输入缓存获得已知结果。 |
| C. 无关谓词 | 第一个未被排除的候选触发一次依赖检查。如果谓词 AST 不含锚点，只算一次其原始结构真值。全部候选已被排除时仍返回假，正反两支均可判死。绑定器保守地计为相关。 |

开关在 `[execution_limits.path_merge]` 下。按表中顺序分别是 `branch_candidate_sparse_rewrite`、`joint_candidate_sparse_rewrite`、`structural_bool_cache`、`retain_ordinary_prefix_cache`、`reuse_narrow_truth`、`skip_independent_predicate_substitution`。运行 `isarch` 时也可通过 `--execution-limits-config` 加载独立 TOML。 [配置和代码][readme] · [简报](brief-incremental-rewrite.md) · [Carbon 分析](../agy/carbon-bottleneck-1.md)

**二次化简的反例。** 用 LOAD 同一套 Z3 `d6c9b4fbb` 生成的第 94 个 8 位表达式中，第一次化简得到子式 `(= #xff (bvshl #xfe k!3))`，第二次化简把等式两边交换。两次结果真值等价， AST 结构不同。B 的保护条件因此保留，避免给后续字面量识别和 DAG 构造传入不同结构。 [探针源码][idempotence-src] · [完整输出][idempotence-log]

## 正确性验证

- 六项红测均命中。整式分支／联合候选代入分别为 32／24 次，重复原输入触发 9 次化简，换守卫重做 32 次普通断言判定，窄化后再次处理 8 次，无关谓词仍做 1 次代入。实现后六项通过。量词、菱形共享、父节点恒等替换覆盖后代、撤回后缀再使用同一位置等边界分别在回归中检查。 [红测][red] · [绿测][green]
- 768 组确定性随机联合断言，开／关两套独立 Context 的结构真值、代入前后恒等性、残余 AST 输出逐项一致。 `isla-lib --release --lib` 通过 1,410 项，25 项忽略，按简报过滤旧失败 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。区域臂组通过 29 项，1 项忽略。 [整库][lib] · [区域臂][arms]
- `isla --release --lib` 首轮通过 295 项，另 7 项缺少独立工作树根目录的 `rv64d.ir`。为测试临时链接同一冻结 IR 后，这 7 项全部通过。`isarch` 二进制测试另通过 26 项。 [整库首轮][isla] · [编码组补测][encdec] · [CLI][isarch-cli]
- Sail I1–I6 在 B64、T2 下分别跑关闭、递归、平铺合并。六个改写开关全关与全开各通过 18 项。18 份生成路径 JSON 仅排序路径条目后逐项相同。 [关闭][sail-off] · [开启][sail-on] · [逐文件对照][sail-compare]
- MRET 冒烟使用冻结 RV64D IR，`make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` 退出 0，产出 2 条用例，错误和未完成路径均为 0。缓存专用模式补测开关两侧均写出完整、已认证的 MRET DAG。5 个片段和 2 条路径的内容逐项相同。最初两档外限未完成发布，240 秒外限复测分别在约 119 秒和 61 秒发布。`cargo fmt --check` 与 `git diff --check` 通过。 [MRET][mret] · [DAG 比较][mret-dag]

## LOAD 对照

两场在本机 `public-Super-Server` 顺序运行，绑定物理 CPU 0–31，`-T 32`，程序／外限 1500／1560 秒。逐路径仍用原命令的 `--timeout 3600s`。基线是未修改的 Isla `ee7db87e` release，候选为同一提交加本工作树改动，六项均用缺省开启。两场共用冻结 RV64D IR（Sail 0.20.1／`446fb477`、Sail-RISC-V `2edce019`）、`scenario-B-retry.toml`、Z3 5.4.0 `d6c9b4fbb`。原生 API 用相同的线程局部计数器测量，libz3 比例按 37 Hz 用户态 CPU 采样的叶帧统计。 [执行器][load-run] · [基线 argv][baseline-argv] · [候选 argv][candidate-argv] · [IR 来源](result-load-2h-bincode.md) · [聚合数据][load-summary]

| 量 | 基线 | 候选 |
| --- | ---: | ---: |
| 约 420–1420 秒 CPU 时间 | 5,581.0 CPU 秒 | 3,112.1 CPU 秒 |
| 同窗 libz3 叶帧占比 | 80.55% | 85.69% |
| 同窗 `Z3_simplify` | 2,172,133 | 1,467,721 |
| 同窗 `Z3_substitute` | 240,299 | 6,310 |
| 全场 `Z3_simplify` | 5,208,297 | 4,355,981 |
| 全场 `Z3_substitute` | 389,449 | 24,017 |
| 全场 CPU 时间 | 至少 8,723.9 CPU 秒 | 6,380.9 CPU 秒 |
| 全场采样峰值 RSS | 9.26 GiB | 10.03 GiB |
| 结束的全部根 | 49（47 成功、2 部分提交） | 49（47 成功、2 部分提交） |
| 结束的 `vmem_read_addr@149` | 2／7 | 2／7 |
| 已认证正常终态 | 6 | 6 |

两场默认 tactic 下 `Z3_simplify_ex` 计数均为 0。候选在共同墙钟窗的原生化简下降 32.4%，代入下降 97.4%。libz3 叶帧比例上升，样本数从 164,031 减至 96,500。基线监督器在程序限时后收尾 perf 时超时，退出码和精确峰值未写出。表中以 1473.1 秒的最后一个 `/proc` 采样为基线 CPU 下界，两侧 RSS 均取同口径的采样峰值。基线 perf 数据可正常解码。候选退出 -15，采样器退出 0。两场开始时 1 分钟 load average 分别为 25.41、39.70，运行期间共享主机负载和 I/O 等待不同。 [基线恢复记录][baseline-exit] · [候选退出][candidate-exit] · [基线 uptime][baseline-uptime] · [候选 uptime][candidate-uptime] · [候选结束 uptime][candidate-uptime-after]

下表时间为从进程启动计测的观察时刻，约有 2 秒读日志间隔。步数取各场首个目标根进入后 1000 秒内的末次记录，基线截至 1396.3 秒，候选截至 1370.3 秒。两个完成根的精确用时分别为 107.99 → 82.50 秒和 108.07 → 82.60 秒。 [逐根数据][load-summary]

| 任务 | 进入秒 基线 → 候选 | 结束秒 基线 → 候选 | 根内步数 基线 → 候选 |
| ---: | --- | --- | ---: |
| 274 | 612.5 → 616.8 | 在途 | 277,488 → 161,264 |
| 275 | 560.4 → 521.0 | 在途 | 278,863 → 183,990 |
| 276 | 396.3 → 378.3 | 504.3 → 460.4 | 45,326 → 45,326 |
| 277 | 612.5 → 680.8 | 在途 | 277,488 → 121,413 |
| 278 | 812.6 → 498.6 | 在途 | 183,907 → 263,611 |
| 279 | 396.3 → 370.3 | 504.3 → 452.4 | 45,326 → 45,326 |
| 280 | 648.6 → 859.7 | 在途 | 277,232 → 63,945 |

CPU 与采样 RSS 达到预算门槛。现有窗口内确认两个目标根提前收尾，整体根数持平，五个在途根的步数有升有降。完整 LOAD DAG 未产出，完整结构等价和整体推进收益仍无法签收。所有本轮 LOAD、短探针、MRET DAG 和采样进程均已收尾。


### A／B／C 独立短探针

同一计数二进制，依次全关、仅 A、仅 B、仅 C、A+B+C。原简报 1–3 项在这五场均关闭。每场 `-T 32`、固定物理 CPU 32–63、程序 120 秒、外限 145 秒。表取各场最后可读计数，前缀重做的分子是在缓存清理后重查同一普通断言、锚点、候选的次数，含正常回退后重新引入的断言。主机 I/O 压力使各场完成工作量不同，因此这些数用于验证调用路径。 [配置与探针源码][short-src] · [全关][short-off] · [A][short-a] · [B][short-b] · [C][short-c] · [A+B+C][short-abc]

| 设置 | 普通断言检查 | 清理后重做 | 普通翻译 | 二次处理／窄化次数 | 二次处理进入 Z3 化简 | 无操作谓词代入／总谓词代入 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 全关 | 5,883 | 5,389（91.6%） | 962,499 | 248,458／248,458 | 23,544 | 6,730／6,842 |
| A | 342 | 88（25.7%） | 2,783 | 153,145／153,145 | 3,794 | 2,495／2,600 |
| B | 5,849 | 5,359（91.6%） | 934,217 | 151,299／167,984 | 12,582 | 6,678／6,790 |
| C | 3,758 | 3,413（90.8%） | 595,788 | 153,145／153,145 | 6,939 | 0／105 |
| A+B+C | 250 | 60（24.0%） | 2,378 | 142,516／153,145 | 3,791 | 0／105 |

C 单开直接跳过 4,298 次无关谓词代入，合并组跳过 1,721 次。A 的重做率低于基线，仍包含实际回退和断言重新出现。B 单开直接跳过 16,685 次二次处理，复杂残余仍按等价性边界处理。

[readme]: ../../../../../.worktree/isla-incr-rewrite-20261124/README.md
[idempotence-src]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/check-idempotence.c
[idempotence-log]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/check-idempotence.log
[red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/red-all.log
[green]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/green.log
[lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/isla-lib-release.log
[arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/region-arms.log
[sail-off]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-false.log
[sail-on]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-true.log
[sail-compare]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/sail-path-compare.json
[mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/mret/output/log/MRET.log
[short-src]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/prepare-short-probes.py
[short-off]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-off/raw.log
[short-a]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-a/raw.log
[short-b]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-b/raw.log
[short-c]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-c/raw.log
[short-abc]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/probe-abc/raw.log
[isla]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/isla-lib-package-release.log
[encdec]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/isla-encdec-rerun.log
[isarch-cli]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/isla-release.log
[mret-dag]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/mret-dag-compare.json
[load-run]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/run-load.py
[baseline-argv]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/baseline-long/argv.json
[candidate-argv]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/candidate-long/argv.json
[baseline-exit]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/baseline-long/exit.json
[candidate-exit]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/candidate-long/exit.json
[baseline-uptime]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/baseline-long/uptime-before
[candidate-uptime]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/candidate-long/uptime-before
[candidate-uptime-after]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/candidate-long/uptime-after
[load-summary]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/load-summary.json

## 原生化（2026-11-25）

六项优化成为 Isla 原生行为。配置结构、求解选项传递及使用说明已移除六个字段。旧 TOML 的每个字段无论设为 `true` 或 `false` 都由现有未知字段检查拒绝。上文的开关表和探针对照记录的是上一轮候选。保留原工作树 `perf/incr-rewrite-20261124` 与 `ee7db87e` 基线，未提交。 [原生化简报](brief-incr-native.md) · [配置红测][native-red] · [配置绿测][native-lib]

测试通过原生整式代入和未缓存的结构判定建立参照。768 组随机断言逐项校验结构真值及代入前后恒等性。独立 Context 中 Z3 有时会交换析取项的顺序，遇到结构差异时另建求解器，验证残余不等价为 UNSAT。其余回归保留原生调用次数的断言，普通前缀回退仍检查候选复活。子图表 65,536 条、结构布尔判定表 16,384 条、普通缓存 32,768 引用软水位沿用原值。 [Rust 整库][native-lib]

`isla-lib --release --lib` 通过 1,411 项，25 项忽略，过滤已知 `i128_to_i64` 失败用例一项。区域臂组通过 29 项、忽略 1 项。`isla` 库与 `isarch` 二进制套件分别通过 302 和 26 项。Sail 0.20.1 I1–I6 的关闭、递归和平铺合并共通过 18 项。MRET 使用冻结 RV64D IR，`make solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` 退出 0，生成 2 条用例。`cargo fmt --check` 与 `git diff --check` 通过。 [区域臂][native-arms] · [Isla 套件][native-isla] · [Sail][native-sail] · [MRET][native-mret]

本机 LOAD 以 `-T 64` 固定物理 CPU 0–63，沿用冻结 IR、`scenario-B-retry.toml`、默认 tactic 及逐路径 3600 秒，程序／外限 600／635 秒。38 个根进入、37 个成功结束，数量与历史同机 T64／600 秒的 45–46 个成功根同量级。本场未进入 `vmem_read_addr@149`，到限收尾，未观察到 panic、栈溢出或 Z3 化简错误。共用主机负载在测量期间一度超过 140，本场无严格同机对照。 [运行摘要][native-t64] · [退出记录][native-t64-exit] · [同机历史](result-symbits.md#load-探针)

[native-red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/config-red.log
[native-lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/isla-lib-release-retry.log
[native-arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/region-arms.log
[native-isla]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/isla-release.log
[native-sail]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sail.log
[native-mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/mret/output/log/MRET.log
[native-t64]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/load-t64-600/summary.json
[native-t64-exit]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/load-t64-600/exit.json

## Z3_simplify 剩余调用点

**未达到总调用数降至基线 10% 的目标。** 同窗基线 2,039,386 次，门槛 203,938 次。第二轮降到 1,138,594 次（−44.2%），基线与第二轮均结束 49 个根。加入第三轮后实测 1,246,174 次（−38.9%），该场共享主机负载明显更高，只结束 40 个根。首次读绑定仍有 1,064,969 次进入 Z3，单这一处即超过整个调用预算。 [逐点合表][sites-table] · [运行对照][sites-runs]

本轮沿用 `#[track_caller]` 计数口径重跑 `ee7db87e` 基线、原生化候选和三轮优化候选。每场用 `-T 32`、本机物理 CPU 0–31、冻结 RV64D IR 与 B-retry 配置。程序／外限为 1500／1560 秒，计数严格截在进程启动后 420–1420 秒。探针在真实 Z3 调用前按源码位置计数，另用线程局部 API 计数交叉核对。探针按 2,048 个 AST 的软水位保活近期输入和输出，因此重复数是有限历史内的观测值。保活本身也可能影响 Z3 的引用计数启发式，结构恒等和二次化简比例适用于带探针的运行。`vmem_read_addr@149` 根内另有单独的逐点表。代码只在临时探针分支中插桩。 [执行器][sites-run] · [探针源码][sites-probe] · [基线逐点][sites-base] · [原生化逐点][sites-native]

### 实施和正确性

1. 数据相等展开的叶端，两个零元枚举构造子直接比较身份。`ConstBinding::ast`、数据相等及隐式扩展检查共用 Context 内的精确小式缓存。表键为原 AST 和参数模式，8,192 对输入及结果保活。只接纳可检查完的 16 节点以内的布尔／BV 式和原子数据项，含 ITE、绑定器或其他不受支持结构的输入继续调用原生化简。第一轮红测原生调用数分别为 2、16、64。初版的 Rust 绑定枚举把现用 Z3 的未解释常量判错，缓存没有接纳含这类变量的小式。第二轮从运行库读取实际声明编号，三个回归均通过。 [红测][sites-red] · [第一轮逐点][sites-first]
2. 首次读值时可直接计算由已知布尔值或位向量组成的浅层运算。有限域读取已是位向量常量的值时，宽值一次读取整数再恢复低位在前的位序。布尔字面量、反身等号及显式的布尔吸收项直接产生原生同形字面量。宽位向量、字面量和吸收项红测记录 6、2、1 次化简，新路径为 0。有限预算、未识别表达式和未知真值的复杂残余仍走原生入口。二次化简回归将残余与原生第二遍逐项核对，上一轮记录的非不动点反例依然适用。 [字面量红测][sites-lit-red] · [吸收项红测][sites-bool-red] · [第二轮整库][sites-step2-lib]

3. 已知浅层运算移到 `DefineConst` 创建绑定时计算。重放仍持有折叠前 AST，复杂绑定仍在首次消费时走原语改写。`Jump` 的结构判定和两侧可行性判定使用同一个入口。若正反谓词是可独立取真假的布尔原子或简单 BV／布尔等式，可跳过局部化简。两侧仍各自按活动前缀做有限域判定。Context 只在小式缓存中登记经过一次真实原生复验、输出仍等结构的结果，登记和保活随有界缓存同时释放。首次碰到以前的输出，原生复验继续发生。 [Carbon 依据](../agy/carbon-ideas-2.md) · [第三轮红测][sites-carbon-red] · [第三轮绿测][sites-lib]

第二轮 `isla-lib` release 通过 1,418 项，25 项忽略，过滤已知 `i128_to_i64` 一项。`isla` 与 `isarch` 分别通过 302、26 项，区域臂通过 29 项、忽略 1 项。Sail I1–I6 共 18 项通过。与原生化起点逐文件比对，16 份导出完全相同，I2 的递归和平铺各有一处析取顺序改变，分别用独立 Z3 检查守卫不等价均为 UNSAT。MRET 冒烟退出 0，产出 2 条用例。补充的最终 MRET DAG 检查中，5 个片段、2 条路径内容与原基线逐项相同。共享盘等待使该补充运行在 manifest 发布前达到 240 秒外限，完整的待发布 manifest 保存在产物目录。 [Isla][sites-isla] · [区域臂][sites-arms] · [Sail][sites-sail] · [守卫差分][sites-sail-compare] · [MRET][sites-mret] · [DAG 补充][sites-dag]

### 复验不动点及 Jump

在第二轮候选上先取 0–90 秒的抽样。每调用点、每个根约每 127 次取一个原生输出，在同一 Context 和参数下立即再次化简。首次读绑定实际化简 186,991 次，其中 57,218 次输入即输出（30.6%）。其输出再化简时有 6／1,498 次（0.40%）改变。布尔结构入口实际 30,613 次，其中 28,205 次输入即输出（92.1%），再次化简改变为 0／269。分支可行性入口实际 28,837 次，其中 20,494 次输入即输出（71.1%），再次化简改变为 0／254。这组抽样的首次读绑定约占采样化简 CPU 的 45%，版本和调用量与 Carbon 的 `f0a1a6e8` 90 秒实验不同。 [独立逐点抽样][sites-second-pass] · [Carbon 统计](../agy/carbon-ideas-2.md)

`before == after` 也可能随 AST 共享状态改变。同一 Z3 5.4.0 Context 中，对外层 ITE 含两个内层 ITE 的 `extract` 化简，在两个内层 ITE 有额外引用时确实返回原 AST。释放它们的额外引用后，同一输入和参数会把 `extract` 内推到四个叶端。Z3 的 BV `extract` 改写直接检查这两个子项的引用数。全量位图即使避免了 AST ID 重用，也不能覆盖这个条件。Context 中保留的小式复验缓存排除了这类结构。 [反例源码][sites-ref-src] · [反例结果][sites-ref-log]

源码确认 Jump 会在翻译变量时首先读绑定，再通过结构判断检查正侧，进入延后分支时还会检查未命中精确缓存的否定式。正侧的有限域判定不能替代否定式的可行性，空域时两侧均可判死。局部结构判断也不能把任意复杂的未知条件取反后仍假定未知。第三轮只跳过能证明两极都可取的原子形状，或已在 Context 中完成原生复验的同一 AST。

第三轮在全窗抽样了 11,077 个定义绑定，窗口内首次读取 10,901 个（98.4%）。其中 10,615 个在同一个执行线程的 IR 计数刻度内读取，56 个在下一刻度读取。同刻度含一条指令中产生的多个 SMT 定义及回放，Carbon 用创建数和首次读取数的比值也只能说明已读取比例。第三轮短路了 634 次构造期化简，另有 318,262 次首次取值命中精确小式缓存。 [原始寿命计数][sites-carbon-raw] · [第三轮逐点][sites-carbon]

第三轮的正侧结构判定调用从第二轮的 30,599 次降到 7,371 次，其中 2,165 次直接命中已复验的不动点。延后或关闭查询时的分支可行性入口从 28,524 次降到 8,968 次。原子正反侧短路在定向测试生效，本次 LOAD 该分支命中 0 次，负侧仍由原路径判定。绝对调用下降还受该场较少根推进的影响。原生复验总命中 4,176 次。第三轮首次读绑定占采样化简 CPU 的 77.7%，占实际调用数的 85.5%。 [调用点前后][sites-table] · [第三轮逐点][sites-carbon]

### 各轮同窗实际调用

| 版本 | 原生 `Z3_simplify` | 相对基线 | 结束根 | 目标根进入／结束 | 共同窗 CPU 秒 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ee7db87e` 基线 | 2,039,386 | 100.0% | 49 | 7／2 | 5,483.9 |
| 原生化 | 1,409,190 | 69.1% | 49 | 7／2 | 3,231.2 |
| 第一轮（枚举折叠、小式缓存初版） | 1,591,001 | 78.0% | 49 | 7／2 | 4,667.7 |
| 第二轮（修正小式识别、字面量读取） | 1,138,594 | 55.8% | 49 | 7／2 | 4,101.1 |
| 第三轮（构造期已知值、复验不动点、Jump） | 1,246,174 | 61.1% | 40 | 2／0 | 2,008.7 |

第一轮 `data_equal` 从原生化的 146,610 次降到 2,328 次，整窗增加主要在首次读取、定义投影和联合候选。第二轮修正后 `data_equal` 为 12 次，定义投影 97,829 → 21,756 次，首次读绑定 828,023 → 723,751 次。第三轮 `data_equal` 原生次数为 0，计到 242,042 次直接折叠。第三轮有 9,900 个原生输出复验，其中 80 次再次化简改变结构。表中次数只含执行本体，独立 C API 计数还含探针复验，且读 `/proc` 有约两秒取样间隔。峰值 RSS 从基线到第三轮依次为 9.57、9.92、11.50、11.32、8.62 GiB。第三轮 1 分钟负载一度超过 190，目标根分别约在第 877 和 1,062 秒进入，均未结束。 [调用点合表][sites-table] · [运行记录及 `uptime`][sites-runs]

### 第三轮剩余的调用点

以下按剩余次数排序。全量来源行号、各轮数据、输入重复和再次化简结果在 TSV 中。第二轮的 `Rewrites::narrow` 仍有 119,221 次、未观测到精确输入重复。第三轮窗口中该调用点为零，与未到达同样的长根推进段一致。 [逐点合表][sites-table] · [第二轮明细][sites-known] · [第三轮明细][sites-carbon]

| 调用点 | 剩余次数 | 继续进入 Z3 的原因 |
| --- | ---: | --- |
| `const_binding.rs` 首次读绑定 | 1,064,969 | 1,063,684 个调用超出小式范围，1,285 个合格输入在表中无记录。抽样复验有 58／8,393 次改变。对长定义直接推迟到消费边界会改变 `translate_exp` 用于局部改写和范围判定的操作数结构。 |
| `smt/arithmetic.rs` 扩展位宽重建 | 75,902 | 当前结构识别需要把重建后的扩展与源 AST 比较。进入原生的输入均超出小式范围，涉及复合位向量操作数。 |
| `smt.rs` `z3_assert` | 70,348 | 断言提交前仍使用原规范化。观测到 40,229 次同输入，已有复验命中 2,011 次，余下的重复无法直接当作稳定小式。 |
| `projection.rs` 单锚点投影 | 14,866 | 局部布尔折叠结束后仍是复合残余，无精确输入重复。输出立即再化简有 21／126 次结构变化。 |
| `dedup.rs` 延后分支可行性 | 8,968 | 作用于分支的复合谓词超出原子规则，未观察到同输入重复。 |
| `no_smt.rs` 结构布尔入口 | 7,371 | 6,123 个输入曾经是输出，但当前需要第一次判定该精确输入，且没有经过小式不动点复验。 |
| `rewrite.rs` 符号扩展取符号位 | 1,805 | 构造的 `extract` 要与扩展片段匹配。1,482 次输入重复，现有复验表未收录该次提取。 |
| `rewrites.rs` 联合候选间的 `simplified` | 1,542 | 复合残余要保留原有第二遍契约，无同输入重复。 |
| `smt/arithmetic.rs` 二次幂判定 | 178 | 对构造的掩码式取布尔判定，保留现有宽位向量语义。 |
| `witness_shadow.rs` `prove` | 107 | 见证试验在自己的表达式上执行原规范化。105 次输入重复，未接入该入口的小式专用缓存。 |
| `finite_domain.rs` 含锚点的分支谓词 | 63 | 必须在实际候选代入后分别判定，无同输入重复。 |
| `smt.rs` `check_sat_with_strategy` | 26 | 交给分支求解策略前规范化条件，保留原生 AST 形式。 |
| `finite_domain.rs` 单锚点目标位向量 | 14 | 代入结果还未成为 numeral，继续原生化简后读取结果。 |
| `finite_domain.rs` 无关谓词一次判定 | 7 | 已省略全部候选代入，仍需首次判断原谓词。 |
| `finite_domain.rs` 定义投影取值 | 6 | 已知值与小式映射以外的残余仍需原生求值。 |
| `finite_domain.rs` 派生锚点绑定等号 | 2 | 依赖派生定义的符号等号仍需原生结构判断。 |

第三轮首次读绑定观察到 256,981 次同输入重复，占该站点原生调用的 24.1%。即使其余站点全部降为零，首次读绑定仍至少要省掉 861,031 次，即该站点的 80.9%。可直接复用的浅层值和有限历史内观测到的重复输入离这个幅度仍有差距。现有公共 Z3 API 的化简器每次新建，公开接口未提供复用内部状态的句柄。批量包装会改变引用关系和根的上下文，推迟到消费点则会改变中间操作数结构。两种做法都需要先证明结构敏感的后续判定与现有结果逐项一致。本轮保留已测试的局部折叠、精确小式复用和真实复验，完整 LOAD DAG 仍未产出。

最终第三轮 `isla-lib` release 通过 1,421 项，25 项忽略，过滤已知 `i128_to_i64` 一项。区域臂 29 项通过、1 项忽略。`isla` 库和 `isarch` 分别通过 302 和 26 项。Sail I1–I6 共 18 项通过，两份 I2 守卫文本重排的差异均由独立求解器确认 UNSAT。共享盘上的 Sail 首轮超时，复跑用内存临时目录并将证据复制到 `/data1`。最终 MRET 同样使用内存临时目录，退出 0，输出 2 条用例。格式及空白检查通过。所有受控进程已收尾。候选保留在原独立工作树，未提交。 [Rust][sites-lib] · [Isla][sites-final-isla] · [区域臂][sites-final-arms] · [Sail][sites-final-sail] · [守卫差分][sites-final-sail-compare] · [MRET][sites-final-mret]

[sites-run]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/run-load.py
[sites-probe]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon_sites.rs
[sites-base]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-baseline/simplify-sites.tsv
[sites-native]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-native/simplify-sites.tsv
[sites-first]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-optimized/simplify-sites.tsv
[sites-known]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-known/simplify-sites.tsv
[sites-carbon]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-carbon/simplify-sites.tsv
[sites-carbon-raw]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-carbon/raw.log
[sites-table]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/site-comparison.tsv
[sites-runs]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/site-run-comparison.json
[sites-second-pass]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sites-second-pass-before/simplify-sites.tsv
[sites-ref-src]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/refcounts-probe.c
[sites-ref-log]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/refcounts-probe.log
[sites-red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/site-optimization-red.log
[sites-lit-red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/literal-red.log
[sites-bool-red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/absorber-red.log
[sites-carbon-red]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon-red.log
[sites-step2-lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/final-reference-lib.log
[sites-isla]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/final-isla.log
[sites-arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/final-arms.log
[sites-sail]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/site-optimization-sail.log
[sites-sail-compare]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sail-final-compare.json
[sites-mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/mret-final/output/log/MRET.log
[sites-dag]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/mret-dag-final/raw.log
[sites-lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon-lib.log
[sites-final-isla]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon-isla.log
[sites-final-arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon-arms.log
[sites-final-sail]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/carbon-sail-retry.log
[sites-final-sail-compare]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/sail-carbon-retry-compare.json
[sites-final-mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/native/mret-carbon/output/log/MRET.log

## 合入 isarch

**本地 `isarch` 已合入 `4a98d3ce`，源码树与通过复验的 `e7911c00` 一致。** 父仓库的 Isla gitlink 仍指向合入前记录的提交。

简报指定的合并提交 `82557629` 保留原生增量重写及小式缓存、构造期折叠和 Jump 判定。六个旧字段在 TOML 中设为 `true` 或 `false` 都会报未知字段。普通断言翻译持有稳定引用，切换活动守卫保留普通层，回退越过排除断言时清除该 `ExcludedAt`。标量候选上界沿用共同筛选入口，并在证明前缀撤回时失效。窄位切片排除只登记已发布断言，错误叶保留原始 AST 重放和入队前守卫矛盾判定。SymBits 与 P-G 入口的原有实现一并保留。 [合并简报](brief-incr-merge-isarch.md)

`82557629` 的父提交为 `2f2ceb72` 和 `0a962545`。验证期间 `isarch` 推进到 `d8a18d3c`，加入整场协作停止和顶层入口见证复用。候选再合并为 `e7911c00`，保留 `dedup/tests.rs` 中双方各自添加的回归。两项新增的主线功能一并保留。

| `82557629` 回归 | 结果 |
| --- | --- |
| `cargo test --offline --locked -j 12 -p isla-lib --release --lib -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` | 1,438 通过，26 忽略，过滤已知旧失败 1 项。含 768 组随机对照、六项改写回归、旧字段拒绝、窄位切片排除和原始 AST 重放。 [日志][merge-lib] |
| `cargo test --offline --locked -j 12 -p isla-lib --release --lib region_arm_runtime_tests -- --test-threads=1` | 29 通过，1 忽略。 [日志][merge-arms] |
| 标量两轮夹具及可达错误叶 | 两轮标量域取值逐项一致，首轮联合枚举各 1 次，次轮参照 1 次、原生路径 0 次。可达 PMP 错误叶、回退和兄弟臂回归通过。 [参照][merge-scalar-ref] · [原生][merge-scalar] · [PMP][merge-pmp] |
| `cargo test --offline --locked -j 12 -p isla --release --lib --bin isarch -- --test-threads=8` | `isla` 库 303 通过，`isarch` 26 通过。 [日志][merge-isla] |
| Sail 0.20.1 I1–I6，B64，`-T 2` | 关闭、递归和平铺合并共 18 项通过。 [日志][merge-sail] |
| `make -o build-isarch solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s` | 求解退出 0，生成 2 条用例。 [日志][merge-mret] |

本机 LOAD 只跑一场 `82557629`。沿用冻结 RV64D IR、B-retry 配置、Z3 5.4.0 `d6c9b4fbb`、默认 tactic 和逐路径限时 3600 秒。`-T 64`、不限核、程序／外限 600／635 秒。54 个根进入，49 个结束（47 成功、2 部分提交）。`vmem_read_addr@149` 进入 7 个、结束 2 个。日志记录 6 条已认证正常终态，到限退出，未见 panic、栈溢出或 Z3 化简错误，完整 LOAD DAG 未产出。 [IR 来源](result-load-2h-bincode.md) · [命令][merge-load-argv] · [根摘要][merge-load-roots]

整场 `Z3_simplify` 为 **1,192,539** 次，`Z3_simplify_ex` 为 0，`Z3_substitute` 为 **4,557** 次。此前原生化 T64／600 秒记录分别为 2,416,593、0、16,174 次。本次计数用于合并冒烟验收，两场的根进度、源码和共享主机负载均有差异。 [合并版退出和计数][merge-load-exit] · [此前原生化计数][native-t64-exit]

最终候选 `e7911c00` 通过 `cargo fmt --check`、`git diff --check`、带 `smt-thread-interrupt` 的 release 构建，以及 `cargo test --offline --locked -j 12 -p isla-lib -p isla --release --lib --bin isarch -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。`isla-lib` 1,440 通过、26 忽略、过滤 1 项，`isla` 库 303 通过、`isarch` 26 通过。Jump 和顶层入口见证两项回归均通过。Sail I1–I6 复验 18 项通过，MRET 退出 0 并产出 2 条用例。600 秒 LOAD 的数字归于 `82557629`。 [构建][merge-final-build] · [Rust 复验][merge-final-rust] · [Sail 复验][merge-final-sail] · [MRET 复验][merge-final-mret] · [主线提交][merge-final-commit]

[merge-lib]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/isla-lib.log
[merge-arms]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/region-arms.log
[merge-scalar-ref]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/scalar-reference.log
[merge-scalar]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/scalar-persist.log
[merge-pmp]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/pmp-live.log
[merge-isla]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/isla.log
[merge-sail]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/sail.log
[merge-mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/mret/output/log/MRET.log
[merge-load-argv]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/load-t64-600/argv.json
[merge-load-roots]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/load-t64-600/summary.json
[merge-load-exit]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/load-t64-600/exit.json
[merge-final-build]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/latest/build.log
[merge-final-rust]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/latest/rust.log
[merge-final-sail]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/latest/sail.log
[merge-final-mret]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/latest/mret/output/log/MRET.log
[merge-final-commit]: ../../../../../.worktree/isla-incr-rewrite-20261124/artifacts/merge-isarch/latest/isarch-commit.txt
