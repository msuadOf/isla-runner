# 路径合并回归测试与文档审查（2026-12-01）

发现并修复五类问题：交付路径数影响判定、探针轮次及已知差距约束不足、事件比较漏掉有语义的次序或属性、部分探针放晚及组合场景缺失、文档与实际判据不一致。以最新 isarch `7a2b79ab` 为基点，195 个场景共 2,340 格，**2,292 PASS、48 XFAIL、0 FAIL、0 XPASS**。运行器单测 **64/64**。三个新增场景共 36 格全部通过。私有分支 `perf/join-probes59-20261201` 交付头为 `b4b2358c`，受测代码为 `198a8089`，两者仅差 README 一行。 [逐格结果](../../output/tests-review61/results.json) · [统计和六个差距](../../output/tests-review61/summary.json) · [单测](../../output/tests-review61/unit-official.log)

需要 Claude 接手的是**六个场景的执行器汇合时机**。这些场景的每个输入都得到了正确的数据、终态、事件和调用次数，差异在于多个输入到达同一处 Sail 续接时仍分开执行。四个来自原探针分支的加强检查，两个由本轮把探针放到变宽读取之后查出。按目标保留“一组”，逐项写死现状；第三种分组会报 FAIL。此次只修测试、观测和文档。 [能力要求](merge-everything/capability.md) · [原探针分支报告](result-join-probes59.md)

## 主线与此次验收的关系

用户提供的主线验收是 192 个场景、2,304 格全绿，原 28 FAIL、148 XFAIL 均已转绿。变基时保留主线解除的登记，继承原两提交 `9ab44a10`、`39f2dbab` 的新号分别为 `75c927b0`、`80def40b`。`1b587fa4` 为主线新增的两个引用场景补了读者与调用方的分组。此次又新增三个场景，沿用同样的两种位宽、两套配置及三种模式。 [主线提交记录](../../output/tests-review61/isarch-baseline.txt) · [本次简报](brief-tests-review61.md)

原 28 个硬失败所在的三个场景 `assertion-with-normal-join`、`formatted-string-predicate`、`early-return-guarded-reference-format` 本次各 12 格全过。`prefix-kept-after-midregion-failure` 的 12 格也全过；开启合并的八格都交付一条正常路径，`check_result` 一次覆盖四种输入。48 XFAIL 是在本次探针规格下看到的差距，可以和主线 2,304 格全绿同时成立。 [逐格结果](../../output/tests-review61/results.json)

## 五类修复与验证

下列 Isla 源码行号以私有交付头为准。场景路径相对 `test/path-merge/scenarios/`，运行器文件为 `test/path-merge/run_scenarios.py`。

| 问题 | 原来的漏检或误报 | 本轮修复、位置与提交 |
| --- | --- | --- |
| 交付与终态 | 等价终态交付成几条路径、旧形状诊断文件的格式可以左右成败。 | Z3 对每个输入核对正常返回、退出、失败断言或未捕获异常和载荷。同一输入可由多条同义迹交付，观测必须一致。诊断单列，仍严格处理编译失败、求解失败、漏输入或语义错误。运行器行 524、728、747、829、1224、1322、1379；`3cef9e69`、`902cbc30`。 |
| 探针轮次及 XFAIL | 汇总后的输入分组可掩盖同一输入轮次错位；仅按检查名登记能掩盖另一种错误分组。 | 在每条交付迹按输入核对同一探针各轮参与共享的输入。同迹同 ID 对同一输入重复出现直接失败。登记包含精确分组、原因、模式和适用配置；目标通过后报告过期登记。运行器行 249、643；`d0cbd331`、`7817d8e3`、`736a4aa2`。 |
| 事件等价 | 起始地址不同的宽写可以覆盖同一字节；读可以跨过同址写；只核对写入或只对照 off 会漏掉多出的读、抽象调用或错误访问属性。 | 缺省按多重集合核对事件，并对每个被写字节比较数据和属性的顺序。顺序 RAM 的每个读字节还要匹配此前同址写次数。寄存器或独立地址的无关次序可交换；显式严格配置检查选中事件的完整交错。规格固定访问类型、标签、exclusive、ifetch 和区域。运行器行 803、829；`28f2e496`、`85accc4e`、`198a8089`。同字节写相同数据、不同标签的反序先用单测复现，再修复。 [修复前单测](../../output/tests-review61/red-byte-tag.log) |
| 汇合位置与场景 | 函数尾的探针可能在实际公共写回之后；只看外层 finish 会漏掉内层操作数消费仍分开的情况。原夹具缺少混合终态、部分重叠写后读回、按真实读值位宽格式化三种组合。 | 在首个公共写回、操作数消费或失活后的首个有效位置观测。例见 `symbolic-width/device-access-width.sail:48`、`merge-failures/incomplete-format-domain.sail:41`、`incompatible/top-level-dead-string-split.sail:32`。新增夹具和期望见下表；`1b587fa4`、`70f30ff0`、`28f2e496`、`a650f8c3`、`736a4aa2`。 |
| 文档及场景意图 | 历史形状说明易被读成验收条件，对异址写序、严格配置和共同尾段位置的描述不够准确。 | README 行 58、76、97、120、139 区分规格、XFAIL 和诊断；新入口使用 `join_probes`、`ordered_events`、`report_native_checks`。能力文档行 35–39 按同一口径修订。`state-events/memory-order.sail` 的意图明确为两地址各写一次，`opposite-register-write-order-strict` 的 title、intent、must_not_merge 均以严格配置为前提。原分支 `80def40b`，本轮 `70f30ff0`、`9def4835`、`b4b2358c`；根仓能力文档随本报告保存在工作区。 |

### 探针能观测到什么

- `isla-lib/src/executor.rs:3808` 在真正进入登记的 Sail 函数时记录调用，停止、抽象原语与假定返回在此前分流。`isla-lib/src/smt.rs:4053` 分配调用 ID。事务回滚从保存点同时撤销事件和守卫，仅保留需全局可见的枚举定义；提交分支时为事件附加臂守卫。入口分别在 `isla-lib/src/smt/transaction.rs:420` 和行 1057。
- 用 `control/diamond` 的 B64 递归模式验证回滚。设置 `step_budget=2`、`partial_commit_prefix=false`，仅观测 `probe_join_taken_arm`。根在该函数内因 StepBudget 拒绝。分配器从 0 开始，两条最终交付迹中只有输入 0 的有效调用 ID 1，试探时分配的 ID 0 已撤销。预算 1 的对照在首次试探进入探针前就拒绝，交付的调用为 ID 0。 [配置](../../output/tests-review61/rollback/probe.toml) · [拒绝位置](../../output/tests-review61/rollback/property.log) · [交付迹](../../output/tests-review61/rollback/paths.json) · [预算 1 对照](../../output/tests-review61/rollback/budget-one-paths.json)
- `src/property/paths.rs:483` 和行 618 在可满足的交付迹中导出探针及其守卫。运行器行 643 用 Z3 合取具体输入、整条路径守卫及事件守卫，同时检查该输入上事件是否唯一生效。先按调用 ID 跨迹合计输入，再按每条迹重建同一输入的轮次；独立臂的枚举顺序可以变化。`mixed-terminal-guards` 的同一个入口调用随后分布在正常、退出、断言和异常交付上，合计恰好为全部八种输入。
- 在 194 个执行场景的编译 IR 中逐项查到 **267 个登记探针，每个在所属模型中恰有一个静态调用点**。臂内和公共尾段探针可区分跨越该点的前移或后移，调用次数和输入集合还能发现漏执行、重复执行。汇合点在两个探针间移动且所有观测不变时，当前粒度无法区分具体 IR 指令；要核对某一操作，应在该操作处单设探针。另一个场景 `unbounded-symbolic-count` 验收静态 IR 诊断。 [逐探针 IR 调用及规格](../../output/tests-review61/audit.json)

## 六处场景差距

每行对应两种位宽 × 两套配置 × recursive、flat，共八格。花括号内的输入在同一次调用上共享，每列不同花括号为不同调用。六个场景在 off 模式都通过独立规格。表中的输入域只包含能到达该位置的输入。

| 场景和实际调用位置 | 应有分组 | 实测分组及影响 |
| --- | --- | --- |
| `loops/loop-split-shared-exit.sail:58`，循环出口 | {0,1} | {0}、{1}。调用方 `finish_value` 已经一次覆盖全部四个输入。 |
| `loops/split-count-then-remerge.sail:54`，循环出口 | {0,1,2,3} | {0}、{1,3}、{2}。调用方已共享。 |
| `control/transparent-exception-wrapper.sail:54`，正常返回边 | {0,1} | {0}、{1}。处理异常的调用只覆盖 {2}，捕获后的 `check_result` 一次覆盖 {0,1,2}。 |
| `values/symbolic-bitwidth-abstract.sail:40`、行 50，原语后与调用方 | 两处各 {0,1,2,3} | 两处都是 {0}、{1}、{2}、{3}。抽象原语的实参分别为 0、9、18、27 位，各输入恰好调用一次。 |
| `merge-everything/symbolic-read-width-high-byte.sail:50`，读取后扩展前 | {(1,0),(1,1)} | {(1,0)}、{(1,1)}。高字节可区分读取宽度；外层 `finish` 已共享。 |
| `merge-failures/symbolic-read-width.sail:51`，读取后扩展前 | {(1,0),(1,1)} | {(1,0)}、{(1,1)}。两种输入分别读取一、二字节；外层 `finish` 已共享。 |

前四项共 32 格已由原探针分支暴露；其中变宽抽象原语的旧主线夹具允许四条正常路径。后两项共 16 格由本轮新增的近端探针暴露。上述形状都已分别登记；执行器改进后可用同一测试判定该删哪些登记。 [六组实测分组](../../output/tests-review61/summary.json) · [B64 缺省配置、模型 IR 及原始交付迹](../../output/tests-review61/xfail/)

## 场景抽查与覆盖缺口

逐目录按文件名排序，每三个抽一个，两个重点目录全查。共审阅 **117/195** 个场景。全体有限夹具另按输入域核对 **1,981** 行期望，其中正常 1,964、退出 7、断言失败 6、未捕获异常 4。`coi-independent-assertion` 显式排除输入 255，求解仍检查其不可达。对两个重点目录按 Sail 公式独立重算全部 692 行的终态、数据结果和指定寄存器后态，零差异；事件由矩阵对每个输入行另行核对。 [抽查名单](../../output/tests-review61/sample.txt) · [完整规格索引](../../output/tests-review61/audit.json) · [独立计算](../../output/tests-review61/check_semantics.py) · [计算结果](../../output/tests-review61/semantics.log)

| 目录 | 抽查/总数 | 目录 | 抽查/总数 |
| --- | ---: | --- | ---: |
| control | 6/16 | global-state | 1/3 |
| incompatible | 3/9 | join-grouping | 3/9 |
| loops | 7/20 | merge-everything | 35/35 |
| merge-failures | 40/40 | state-events | 6/18 |
| symbolic-width | 3/7 | values | 9/27 |
| width | 4/11 | 总计 | 117/195 |

核对 title、intent、must_merge、must_not_merge 时，以对应配置和调用点为单位。例如 `no-over-merge-distinct-labels` 的 intent 指定 `merge_concrete_values=false`，同标签 q 合为一组，p、s 仍各自可识别。正常完成路径数参考值大于一的五个场景中，四个显式关闭具体值合并，一个显式打开严格事件顺序。其他分组还包括显式策略下的臂入口、各轮循环到达域和真正的终止叶。同一轮只有部分输入到达时，应比较该轮的参与者；捕获异常后有共同后续时仍须合并。

| 能力 | 已验的 Sail 行为和此次补充 |
| --- | --- |
| M1 提前返回 | `early-return-with-state`、`early-return-or-call`、`nested-early-return` 和 `loop-first-set-return` 分别覆盖后态、跨调用、嵌套与有界循环。内层按到达域核对，调用方覆盖全部正常返回输入。 |
| M2 终止叶 | 直接和带守卫的断言、退出、不返回调用、异常及捕获均有分场景。新增 `mixed-terminal-guards.sail:34`，在同一入口上同时验证 2 退出、3 断言失败、4 抛出 E(0xe4)，正常写回的输入恰为 {0,1,5,6,7}。 |
| M3 引用与 union | 核对读写 R 或 S、未选寄存器后态、按标签取载荷及异宽构造子。为 `indexed-reference-caller`、`scoped-register-reference-read` 固定读者和调用方分组，在异宽 union 的消费处观测。 |
| M4 状态与访存 | 周期计数、间接写、空写、循环 RAM 写、寄存器写序各有对照。新增 `overlapping-writes-readback.sail:34`，两字节写 0x2211 与高字节写 0x33 交换先后，公共读回分别得 0x3311 和 0x2211。 |
| M5 按值局部拆分 | 索引、读写宽度、变宽抽象调用分别核对访问和实参。在变宽读的原语之后增设探针，发现上表两例外层已合并、内层仍分开的情况。 |
| M6 字符串 | 格式化、拼接、名称反查和比较有独立场景。格式化前后与比较处分开观测；`incomplete-format-domain` 在构造字符串之后、比较之前，off 的两个活臂输入也同组。 |
| M7 组合状态 | `six-branches-carry-state` 的 64 种分支组合均有两种初值，覆盖溢出、累加及条件写入 R、S；按输入固定返回值和寄存器后态。 |
| M8 组合操作 | 原 `early-return-guarded-reference-format` 覆盖提前返回、引用和符号下标，格式化实参固定八位。新增 `early-return-reference-width-format.sail:35`，取实际引用读值的四位或八位格式化，结果分别为 0x04、0x08，提前返回为 0xee；核对访问、未选寄存器及调用方分组。 |

拒绝原因按当前 `isla-lib/src/executor/speculation.rs:54` 核对，共 53 个标签，行 113 有 10 个状态子原因，行 128 有 8 个操作数种类。catalog 标题沿用了旧数 55。能力文档末表逐项对应。有定义的有限 Sail 行为已用上表场景检验，三份新增夹具各通过 12 格。其余项目有具体入口限制：Custom／Constrained 设备及 ImpureMemoryRead 要有真实回调，MissingRamVersion 要有相应内存客户端，远端臂需要启用传输，pc_limit 要从 litmus 设置；未知外部实现、solver 资源耗尽及 ProgramStopped 要在各自入口验收。普通寄存器模拟的设备、有限 RAM 和测试中记录的拒绝计数均不能证明这些入口已经过测。 [拒绝原因目录](merge-failure-catalog.md) · [对应表](merge-everything/capability.md#与拒绝枚举的核对)

## 实际运行与复现

新基点上通过 scheduler 构建一次 B64、B129 的 property，共 80 秒。八个分片复用同一组二进制，均运行缺省和 long 配置、off／recursive／flat 三种模式。选本机节点以复用 Sail 插件、编译产物和内存盘；这是功能矩阵，property 使用 `-T 2`。每条子命令 30 秒，每片程序限时 1,500 秒，调度外限 1,560 秒。最终每片耗时 39.3–197.3 秒，八片均正常退出。矩阵使用 Sail 0.20.1（`446fb477`）、Rust 1.93.1、Python 3.13.9、官方 Z3 5.4.0（`d6c9b4fbb`）。运行器单测也用该 Z3 执行。 [构建日志](../../output/tests-review61/build.log) · [构建调度记录](../../output/tests-review61/scheduler-build.jsonl)

首轮全量结果为 2,268 PASS、32 XFAIL、40 FAIL。修正后全量得到 2,292 PASS、48 XFAIL。随后同值写标签的负例先红后绿，再对交付代码运行全量和单测。 [首轮错误详情](../../output/tests-review61/first-matrix.json) · [最终分片清单](../../output/tests-review61/final-batch.json) · [最终八片退出与耗时](../../output/tests-review61/scheduler-results.jsonl) · [控制器退出](../../output/tests-review61/ended.json)

| 首轮失败 | 原因与处理 |
| --- | --- |
| `device-access-width` 12 格 | 探针前引入 match 结果的局部绑定时缺少 Sail 类型约束，补 `bits(64)` 后编译与逐输入结果均通过。 |
| `incomplete-format-domain` 的 off 4 格 | 构造 `12+y` 和执行 `bits_str` 都没有 Sail 控制流分支，字符串比较才分叉；改正该位置 off 的规格。 |
| `top-level-dead-string-split` 的开启模式 8 格 | 在立即覆盖失活字符串前插入函数调用会改变原夹具的控制形状，改在覆盖后的第一处观测。 |
| 两个变宽读场景的开启模式 16 格 | 逐输入检查通过，两个宽度在最早扩展处仍分别执行；保留目标分组，精确登记观测到的差距。 |

在私有工作树中可用以下命令复现构建、完整矩阵和单测。此次八片通过同一 make 入口传入互不重叠的 `PATH_MERGE_FILTER` 和独立的 `PATH_MERGE_OUTPUT_DIR`；聚合时逐项验证场景、位宽、配置、模式的组合恰出现一次。`cargo fmt --all --check` 和 `git diff --check isarch...HEAD` 均通过。

```sh
make -j12 -o isla-sail build-path-merge-property
make -o isla-sail -o build-path-merge-property test-path-merge
PATH="$HOME/.local/opt/z3-official-d6c9b4fbb/bin:$PATH" python3 -m unittest discover -s test/path-merge
```

私有提交覆盖 property 观测、运行器、Sail 夹具及 README。根仓的能力说明、此报告和索引按已有协作方式留在工作区，保留同时进行的文档修改。执行器能力差距留给 Claude 在 isarch 后续实现中处理。
