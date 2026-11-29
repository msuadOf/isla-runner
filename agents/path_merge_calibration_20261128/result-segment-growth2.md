# 后续段守卫增长的定位与修复

**SD 第二段保留了首段的成功守卫和读值等式。额外耗时分布在写侧 PMP 的汇合定义化简，以及进入 `clint_store` 后的有限域投影。** 候选 `2d082383` 将 `n=2` 第二段从 CLINT 入口到 RAM 写入的耗时由 263.39 秒降至 192.52 秒，第二段总耗时由 664.03 秒降至 557.96 秒。写侧 PMP 仍为首段的 **2.97 倍**，超过 1.5 目标。`n=4` 首段完成写侧 PMP，整组 `@298` 到限未达。LOAD 到限时停在 `n=2` 首段。`L7` 仍 XFAIL，其余能力和矩阵结果逐格一致。

冻结 SD 以 Isla `63df97b2` 为基点，沿用上一轮的 RV64D IR、SD `0x0020b023` 和 LOAD `0x0000b103` 场景。站点诊断按 `n=2` 的译址、写侧 PMP、PMP 返回至 RAM 写入分别采样。SD 定位用 `public-4090server`、`-T 32`、程序限时 1100 秒、调度外限 1140 秒。 [简报](brief-segment-growth2.md) · [冻结来源](result-ptwalk-return.md#实验配置)

## 候选方案

第一段成功仍是第二段的可达条件。路径合并、错误前沿、内存事件和出口认证继续携带原条件。当前查询若已有活动臂前提，可以在联合有限域投影前化简普通断言里的重复守卫。复用有限域事实表从活动前提提取的布尔事实。活动守卫自身照常参加可行性和认证，以保证回退或进入另一臂后仍使用原来的路径语义。先用带守卫的 RAM 读值等式和改换活动臂的红测核对这项简化。

L7 的首轮在检查前从 `true` 开始。后续轮次必须知道哪些配置位让早先各轮成功，路径断言 DAG 的现有指标把这些必需前提也计入。另用与真实查询同构的回归度量查询输入，保留 L7 的原统计与 1.5 门槛，实测决定它是否可转 PASS。

## 基线定位

4090 的 SD 诊断在 `n=2` 第二段实际写入后发 TERM。两段分别在 142.59、398.20 秒进入，写侧 PMP 分别为 14.10、41.02 秒（2.91 倍）。PMP 结束至 RAM 写入分别为 111.11、348.68 秒。期间还会执行 `checked_mem_write` 内的另一轮 PMP。两段都进入了 `clint_store`，从该入口到 RAM 写入分别为 83.49、263.39 秒。绝对时刻从首条探针起算，第二段在 1062.23 秒写入，求解器收到 TERM 后按程序控制退出 124，调度包装器退出 0。 [站点窗口](../../.worktree/isla-seg-growth2-20261129/artifacts/diag-sd/base/window-stations.json) · [调度记录](../../.worktree/isla-seg-growth2-20261129/artifacts/sched-diag/results.jsonl)

`checked_mem_write` 在 PMP 与 PMA 检查后判断是否为 MMIO。物理地址仍为符号值。CLINT 的条件是 `0x38000000 ≤ addr` 且 `addr + width ≤ 0x38010000`，加法比较按无符号扩展整数计算。该臂在延后模式下进入了 `clint_store`，普通 RAM 写入发生在另一个臂。所采区间记录的原生 SMT check 为 0，进入 CLINT 表明这条条件臂在该阶段仍待排除或认证。 [CLINT 范围](../../sail-riscv/model/sys/platform.sail#L23) · [写侧 MMIO 分派](../../sail-riscv/model/sys/mem.sail#L289) · [CLINT 写入分派](../../sail-riscv/model/sys/platform.sail#L142)

第二段继续使用首段成功臂。在 `@231 → @234 → @291 → @292 → @72` 上，逻辑臂和首段写后的 RAM 版本持续一致（4090 基线为逻辑臂 5164、版本 111185）。RAM 版本 111185 在第一段实际 RAM 写版本 111184 之后建立，保留了与 CLINT 成功等其它可能结果的合并。下一段采用它作为当前版本。切去前一段成功前提会扩大该臂的到达域。查询可以把当前明确成立的守卫当作前提并化简其重复引用。跨段数据依赖仍须保留。 [站点事件](../../.worktree/isla-seg-growth2-20261129/artifacts/diag-sd/base/sites.jsonl)

补数探针在本机以同一输入、`-T 32` 及 1100／1140 秒预算跑一项。4090 负责 CPU 分账，本机只提供 DAG 与计数。在 `n=2` 首段成功点和第二段入口，活动守卫均为 **18,022** 个节点，首段入口为 **399**。首段新登记 5 条 RAM 读值等式。读等式图从 13,076 增至 21,517 个节点，RAM 写版本定义可达图从 1,501 增至 1,825 个节点。读等式和 RAM 图都可能引用守卫，节点数有重叠。首段入口已缓冲 `n=1` 的带守卫历史，表中前态交集以本段入口为基准。路径 DAG 是只读探针能翻译的断言节点下界。活动守卫在这些站点均完整翻译。 [计数探针](../../.worktree/isla-seg-growth2-20261129/artifacts/measure-probe.py)

| `n=2` 窗口 | 4090 秒，首段／第二段 | 线程 CPU 样本 | `Z3_simplify` 样本 | 联合有限域投影样本 |
| --- | ---: | ---: | ---: | ---: |
| 段入口 → `pt_walk` 返回 | 118.89／251.18 | 5,791／12,261 | 2,173／5,372 | 1,243／2,871 |
| 写侧 PMP | 14.10／41.02 | 673／1,995 | 207／1,290 | 34／75 |
| PMP 返回 → RAM 写入 | 111.11／348.68 | 5,424／17,038 | 2,543／8,166 | 3,776／12,392 |
| `clint_store` 入口 → RAM 写入 | 83.49／263.39 | 4,079／12,878 | 1,747／4,835 | 3,724／12,237 |

最慢的两块工作走不同入口。PMP 的首次定义读取命中 `ConstBinding::ast` 的样本为 187／926。第二段其中 488 个样本的栈经过汇合定义发布，362 个原生化简样本经过布尔结构判定。CLINT 区间的样本主要落在联合有限域投影。第二段有 4,159 个样本来自数值域推导的标量长度和位宽消费者，另有 3,497 个命中逐条 `Rewrites::narrow`。这个窗口还包括 CLINT 分派返回之后到普通 RAM 写入的时间。CPU 计数按栈归因，同一样本可以计入多列。采样用 `perf record -e cpu-clock:u -F 49 --call-graph dwarf,8192 --clockid mono`，后处理以单调时钟及实际执行线程切窗。 [窗口采样统计](../../.worktree/isla-seg-growth2-20261129/artifacts/diag-sd/base/cpu-windows.json)

| 观测点 | 首段路径／活动 DAG | 第二段路径／活动 DAG | 第二段和入口路径节点交集 | 缓冲断言条数，首段／第二段 |
| --- | ---: | ---: | ---: | ---: |
| 段入口 | 21,578／399 | 36,788／18,022 | 36,788 | 300／604 |
| `pt_walk` 返回 | 32,322／487 | 49,566／18,165 | 36,783 | 523／828 |
| 写侧 PMP 入口 | 32,744／13,225 | 50,213／28,464 | 36,784 | 550／863 |
| 写侧 PMP 返回 | 33,514／13,225 | 51,044／28,464 | 36,784 | 551／864 |
| CLINT 入口 | 36,752／18,014 | 54,733／32,641 | 36,784 | 583／897 |
| RAM 写入 | 36,753／未采 | 54,734／未采 | 36,784 | 601／915 |

第一段成功守卫的约 18,000 个节点在第二段译址返回时仍可见。第二段 PMP 入口活动守卫的 28,464 个节点中，18,029 个在第二段入口就已存在。与此同时，两段写侧 PMP 的原生化简调用为 5,771／5,791 次，调用量相近，单次工作变重。译址分别为 34,593／37,266 次。PMP 返回到 RAM 写入为 14,457／16,282 次。两段这些窗口的原生 SMT check 增量均为 0。 [逐点计数](../../.worktree/isla-seg-growth2-20261129/artifacts/diag-sd/count-snapshots.json)

## 实现与回归

- `isla-lib/src/smt/finite_domain/scalar.rs:188` 复用 `ArmFacts` 的作用域事实。对 `¬g ∨ c`，已知 `g` 为真时保留 `c`，已知为假时略过该普通断言。合取前件只化简已知部分。事实随已有保存点规则回退。
- `isla-lib/src/smt/finite_domain/arithmetic.rs:793` 在联合投影计算依赖掩码前应用上述规则。活动前提仍参加原有的候选判别和认证。条件残余只供本次联合投影，原始事件、内存版本和出口认证继续使用原断言。
- `isla-lib/src/smt/finite_domain/arithmetic_tests.rs:125` 构造上一臂缓冲的读值等式和下一臂的数值投影。排除该读臂时，基线给三个候选都留下未认证标记，修复后都可结构认证。切到原读臂和回退到共同前缀后仍需保留读值等式。 [红测](../../.worktree/isla-seg-growth2-20261129/artifacts/red.log) · [绿测](../../.worktree/isla-seg-growth2-20261129/artifacts/green.log)

候选在 Isla 私有分支 `perf/seg-growth2-20261129`，提交 `2d082383`，父提交 `63df97b2`。Rust 1.93.1、Sail 0.20.1（`446fb477`）、Z3 `d6c9b4fbb`。从上层运行 `make -C isla test-path-merge`，矩阵输出放数据盘。候选和基线的状态、错误、形状及能力检查逐格一致，共 1,240 PASS、8 XFAIL、12 TODO。全库 `cargo test --locked -p isla-lib -- --skip i128_to_i64` 退出 0，库单元测试 1,547 通过、27 忽略、3 过滤，集成测试及 doctest 通过。Python 22 项通过，`cargo fmt` 和 `cargo fmt --check` 通过。 [矩阵比对](../../.worktree/isla-seg-growth2-20261129/artifacts/matrix-comparison.json) · [库测试](../../.worktree/isla-seg-growth2-20261129/artifacts/library.log) · [Python](../../.worktree/isla-seg-growth2-20261129/artifacts/python.log)

L7 的默认档为 `1 → 13 → 27 → 45`，长跑档为 `1 → 13 → 53 → 91`，八格仍 XFAIL。这个指标把以往所有路径断言计入后续入口。首轮入口从 `true` 开始，后续轮次必须约束此前各轮成功需要的独立配置位。保留旧口径和 1.5 门槛。新增的 Rust 场景覆盖真实查询遇到的带守卫读等式，并检查作用域切换。 [L7 结果](../../.worktree/isla-seg-growth2-20261129/artifacts/matrix-output/results.json) · [原始 L7 场景](../../.worktree/isla-seg-growth2-20261129/test/path-merge/scenarios/L7-round-guard-no-growth.sail)

## SD 复验

候选用相同冻结 SD 输入，4090、`-T 32`，程序／调度限时 1200／1260 秒。站点和只读计数探针开启，perf 关闭。首次复验的路径别名解析到基线已缓存的构建路径，远端实际使用基线二进制。该 SD 项取消，原 LOAD 项撤队列。用独立路径冻结候选二进制，重新派发两项并核对候选新增的快照事件。表中只计重派的候选。 [队列和退出码](../../.worktree/isla-seg-growth2-20261129/artifacts/sched-diag/queue-status.json)

| `n=2` 指标 | 基线首段 | 基线第二段 | 候选首段 | 候选第二段 |
| --- | ---: | ---: | ---: | ---: |
| 段入口 → `pt_walk` 返回 | 118.89 | 251.18 | 90.68 | 228.62 |
| 写侧 PMP | 14.10 | 41.02 | 13.40 | 39.76 |
| 写侧 PMP 返回 → RAM 写入 | 111.11 | 348.68 | 85.59 | 267.56 |
| `clint_store` 入口 → RAM 写入 | 83.49 | 263.39 | 55.61 | 192.52 |
| 段入口 → RAM 写入 | 253.63 | 664.03 | 197.03 | 557.96 |
| `clint_store` 入口 → RAM 写入期间的原生化简次数 | 6,732 | 7,544 | 4,150 | 4,098 |

墙钟列单位为秒，基线墙钟含 perf 采样。基线化简次数来自本机同输入的补数探针。候选的第二段写侧 PMP 为首段的 2.97 倍。两段的 PMP 化简调用数仍是 5,771／5,791。第二段 CLINT 入口到 RAM 写入少 3,446 次原生化简（45.7%），该窗口墙钟从 263.39 秒缩短到 192.52 秒（26.9%）。此前无 perf 的 `63df97b2` 长档在这一窗口用 261.89 秒。两档计时受共享节点负载波动影响。 [基线采样](../../.worktree/isla-seg-growth2-20261129/artifacts/diag-sd/base/cpu-windows.json) · [上一轮无 perf 长档](result-ptwalk-return.md#sd-长档)

候选 `n=1` 于 121.25 秒到达单片 `@298`，`n=2` 于 880.35 秒到达单片 `@298`。`n=2` 首段 RAM 实写版本为 111178，第二段入口继续使用写后的版本 111179。第二段于 877.49 秒实际写入。 [SD 逐段站点](../../.worktree/isla-seg-growth2-20261129/artifacts/verify-sd-r2/timings.json) · [候选计数](../../.worktree/isla-seg-growth2-20261129/artifacts/verify-sd-r2/snapshots.json)

`n=4` 首段于 880.42 秒启动，5 笔 PTE 最后一次在 1077.64 秒，`pt_walk` 于 1130.03 秒返回。写侧 PMP 在 1152.69–1172.88 秒执行，用时 20.18 秒。程序在约 1202.86 秒按限时退出 124。首段 RAM 写入、第二至第四段和整组 `@298` 汇合均在限时内未到达。上一轮同限时的基线只观测到 `n=4` 首段 3 笔 PTE。 [SD 程序终止与输出](../../.worktree/isla-seg-growth2-20261129/artifacts/verify-sd-r2/seg-candidate-r2/raw.log) · [历史进度](result-ptwalk-return.md#sd-长档)

## LOAD 复验

候选沿用冻结 LOAD 输入，4090、`-T 32`，程序／调度限时 600／630 秒。首片在 11.10 秒进入，124.22 秒读出 RAM，124.92 秒到达单片 `@277`。`n=2` 首段在 124.94 秒进入，完成 5 笔 PTE，210.61 秒从 `pt_walk` 返回。译址后的读侧 PMP 在 216.99–227.53 秒执行，用时 10.55 秒。随后 `checked_mem_read` 内的 PMP 于 245.18 秒返回。该函数 `@6` 进入的区域在程序限时内记录一次原生 SMT check，耗时 275.64 秒，最终随程序到限停止。约 602.75 秒退出 124 时，`n=2` 首段的实际 RAM 读取、第二段和整组 `@277` 均未到达。第二段耗时和段间比值因此缺测。 [LOAD 计时](../../.worktree/isla-seg-growth2-20261129/artifacts/verify-load-r2/timings.json) · [LOAD 日志](../../.worktree/isla-seg-growth2-20261129/artifacts/verify-load-r2/seg-candidate-r2/raw.log)

基线、补数、SD、LOAD 和回归调度均已收尾。只有最初的本机补数派发缺少原工作目录下的输入链接，补齐后用同一配置重试成功。SD 和 LOAD 的重派记录使用独立冻结的候选二进制。 [补数终态](../../.worktree/isla-seg-growth2-20261129/artifacts/sched-count-r2/ended.json) · [求解调度终态](../../.worktree/isla-seg-growth2-20261129/artifacts/sched-diag/ended.json) · [回归调度终态](../../.worktree/isla-seg-growth2-20261129/artifacts/sched-regression/ended.json)
