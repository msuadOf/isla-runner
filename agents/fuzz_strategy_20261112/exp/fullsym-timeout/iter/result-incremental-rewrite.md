# LOAD 的增量代入与化简

**LOAD 同墙钟窗口的 CPU 时间下降 44.2%，原生代入下降 97.4%，峰值 RSS 增加 8.3%。两个完成的长根各快约 25 秒，其余五个长根中四个在共同进度窗口里执行步数较少。两侧完成根数相同，均未写出完整 LOAD DAG，整项 LOAD 验收未通过。**

候选位于 Isla 工作树 `perf/incr-rewrite-20261124`，基于 `ee7db87e`。六项改动均有独立 TOML 开关，缺省开启。B 保留复杂残余需要的二次处理，实测原生化简输出可能还会改变结构。候选未提交。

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

本轮使用同一套 `#[track_caller]` 探针重跑 `ee7db87e` 基线、原生化候选和两轮收缩候选。每场用 `-T 32`、本机物理 CPU 0–31、冻结 RV64D IR 与 B-retry 配置。程序／外限为 1500／1560 秒，计数严格截在进程启动后 420–1420 秒。探针在真实 Z3 调用前按源码位置计数，另用线程局部 API 计数交叉核对。Context 内保活 2,048 个 AST 用于识别重复输入，因此重复数是有界窗口的下界。`vmem_read_addr@149` 根内另有单独的逐点表。代码只在临时探针分支中插桩。 [执行器][sites-run] · [探针源码][sites-probe] · [基线逐点][sites-base] · [原生化逐点][sites-native]

### 实施和正确性

1. 数据相等展开的叶端，两个零元枚举构造子直接比较身份。`ConstBinding::ast`、数据相等及隐式扩展检查共用 Context 内的精确小式缓存。表键为原 AST 和参数模式，8,192 对输入及结果保活。只接纳可检查完的 16 节点以内的布尔／BV 式和原子数据项，含 ITE、绑定器或其他不受支持结构的输入继续调用原生化简。第一轮红测原生调用数分别为 2、16、64。初版的 Rust 绑定枚举把现用 Z3 的未解释常量判错，缓存没有接纳含这类变量的小式。第二轮从运行库读取实际声明编号，三个回归均通过。 [红测][sites-red] · [第一轮逐点][sites-first]
2. 首次读值时可直接计算由已知布尔值或位向量组成的浅层运算。有限域读取已是位向量常量的值时，宽值一次读取整数再恢复低位在前的位序。布尔字面量、反身等号及显式的布尔吸收项直接产生原生同形字面量。宽位向量、字面量和吸收项红测记录 6、2、1 次化简，新路径为 0。有限预算、未识别表达式和未知真值的复杂残余仍走原生入口。二次化简回归将残余与原生第二遍逐项核对，上一轮记录的非不动点反例依然适用。 [字面量红测][sites-lit-red] · [吸收项红测][sites-bool-red] · [最终整库][sites-lib]

最终版 `isla-lib` release 通过 1,418 项，25 项忽略，过滤已知 `i128_to_i64` 一项。`isla` 与 `isarch` 分别通过 302、26 项，区域臂通过 29 项、忽略 1 项。Sail I1–I6 共 18 项通过。与原生化起点逐文件比对，16 份导出完全相同，I2 的递归和平铺各有一处析取顺序改变，分别用独立 Z3 检查守卫不等价均为 UNSAT。MRET 冒烟退出 0，产出 2 条用例。补充的最终 MRET DAG 检查中，5 个片段、2 条路径内容与原基线逐项相同。共享盘等待使该补充运行在 manifest 发布前达到 240 秒外限，完整的待发布 manifest 保存在产物目录。 [Isla][sites-isla] · [区域臂][sites-arms] · [Sail][sites-sail] · [守卫差分][sites-sail-compare] · [MRET][sites-mret] · [DAG 补充][sites-dag]
