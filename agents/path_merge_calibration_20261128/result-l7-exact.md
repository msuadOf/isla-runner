# L7 四轮入口守卫精确回归

L7 修复后依次以 `0x8000`、`0x8001`、`0x8002`、`0x8003` 调用 `step`。四轮入口守卫分别为 `true`、`path_cfg[0] == 1`、前两位等于 1 的合取、前三位等于 1 的合取。缺省、长跑、B64、B129、recursive 和 flat 的 8 个合并格均通过。原代码已经选中写后 RAM，但把确定的读回值留在读等式中。修复让顺序 RAM 直接交付可证明的具体字节，下一轮因此只计算实际地址对应的配置位检查。

| 轮次 | 修前入口实际守卫 | 修后入口实际守卫 |
| --- | --- | --- |
| 0 | `true` | `true` |
| 1 | 双重取反的 `path_cfg[0] == 1`，合取首笔读等式 `r₁ = Select(Store(RAM, 0x8000, 0x01), 0x8000)` | `path_cfg[0] == 1` |
| 2 | 缺省为前两位的成功条件、受前轮条件保护的读等式及当前读等式。长跑把 `path_cfg[1] == 1` 展开成依据 `r₁[1:0]` 在四个配置位之间选择的析取，还携带该检查的历史分支条件 | `path_cfg[0] == 1 ∧ path_cfg[1] == 1` |
| 3 | 缺省为前三位的成功条件、两笔历史读等式及当前读等式。长跑保留前轮析取，继续用 `r₁ + r₂` 的低位判断四个配置位，并携带相应历史分支条件和读等式 | `path_cfg[0] == 1 ∧ path_cfg[1] == 1 ∧ path_cfg[2] == 1` |

上表中的 `r₁`、`r₂` 是先后返回的读符号。入口原生断言 DAG 节点数缺省为 **1／13／27／45 → 1／4／7／10**，长跑为 **1／13／53／91 → 1／4／7／10**。修复后顶层原子数为 **0／1／2／3**。缺省配置的实际原生检查次数每格从 43 降到 31，长跑每格为 1。 [逐轮原始 SMT-LIB、地址和计数](../../output/l7-exact-20261129/round-guards.json)

## 定位

在第 1 轮入口，首笔 `Select` 已直接使用 `Store(RAM, 0x8000, 0x01)`，读等式的数组内没有 ITE。旧读路径为该结果分配新符号，地址加法实际接到 `0x8000 + zero_extend(r₁)`。后两次读取也产生新符号及等式。缺省配置通过可行性查询能去掉 `check` 的其他地址候选，仍留下读等式。长跑配置把这组选择保留到守卫中，后轮同时携带前轮的检查残余和更多读等式。逐轮快照读取当前原生断言与活动事务条件，未为统计做定义重放或求解器化简。 [红测产物](../../output/l7-exact-20261129/final-red/results.json)

`734a5699` 的历史缩写在局部控制量拆片到达对应回边时才执行，范围是历史寄存器读条件和已写寄存器的值。L7 的 `foreach` 控制量是确定的，循环中的 `addr` 是局部变量，由顺序 RAM 读驱动。它没有触发该拆片回边，也不会从寄存器缩写取得具体读值。 [拆片入口](../../.worktree/isla-l7-exact-20261129/isla-lib/src/executor/region_merge.rs#L1549) · [回边收束条件](../../.worktree/isla-l7-exact-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L457) · [seg-defs5](result-seg-defs5.md)

## 判据和实现

- `round_guard` 逐轮登记 `bits = []、[0]、[0,1]、[0,1,2]`。每个父调用必须按序观察到全部四轮。运行器展开入口断言的顶层合取，按多重集合核对位等式，并用 Z3 独立证明实际守卫与期望的异或不可满足。重复项、额外原子、缺轮次均报 FAIL。删去旧比值和 L7 两条 XFAIL。off 继续核对 5 条完成路径与 16 种输入结果。 [夹具](../../.worktree/isla-l7-exact-20261129/test/path-merge/scenarios/L7-round-guard-no-growth.sail#L31) · [运行器](../../.worktree/isla-l7-exact-20261129/test/path-merge/run_scenarios.py#L669)
- 观测沿用 property 的循环调用记录。它导出活动断言、输入符号和原生 DAG 节点数，保留原子重复项。等价查询使用记录中的声明，直接对实际与期望的公式求反例。 [调用观测](../../.worktree/isla-l7-exact-20261129/isla-lib/src/executor/stats/loop_observations.rs#L214) · [断言导出](../../.worktree/isla-l7-exact-20261129/isla-lib/src/smt/loop_observations.rs#L64)
- 补足 R6 选边之后的读值传播。顺序 RAM 先选当前臂的版本。对具体地址沿该版本的 `Store` 链查每个字节。地址确定且不同时可越过该写入。命中最近的同址写且数据已知时，按小端拼出具体值。可能覆盖但地址未定、命中数据未定或字节来自初始数组时，保留原有的符号读等式和地址约束。读回调直接返回实际数据，`ReadMem` 沿用同一数据并保留原有事件顺序。 [顺序读](../../.worktree/isla-l7-exact-20261129/isla-lib/src/memory/sequential.rs#L235) · [Store 链](../../.worktree/isla-l7-exact-20261129/isla-lib/src/smt/join_selection.rs#L266) · [读取入口](../../.worktree/isla-l7-exact-20261129/isla-lib/src/memory.rs#L1117)
- SMT 布尔取反构造抵消相邻的两个 `not`。这样成功续接的位等式保留自己的形状，局部改写不增加求解查询。库回归覆盖多字节小端读、重叠写与可能别名的符号写，并核对已定守卫读具体字节、未定守卫保留符号数据。 [取反构造](../../.worktree/isla-l7-exact-20261129/isla-lib/src/smt.rs#L1629) · [重叠写回归](../../.worktree/isla-l7-exact-20261129/isla-lib/src/memory.rs#L1532) · [守卫回归](../../.worktree/isla-l7-exact-20261129/isla-lib/src/executor/tests/merge_cond_specialize_tests.rs#L107)

## 其他场景的宽松判据

下表仅盘点。现有 `.shape` 逐一核对成品路径在有限输入域上的精确划分，表内的缺口属于各场景另行要求的执行形状或诊断。

| 场景 | 现判据 | 可写死的期望 |
| --- | --- | --- |
| C17 跨种类事件顺序 | 每个输入的事件序列精确。合并只要求至少一个汇合记录，未填完成路径数 | off 两条，各覆盖一个 `path_x`。recursive／flat 各一条，覆盖两个输入，带一个汇合记录 |
| I1 内层不兼容 | 有任意内层 `IncompatibleState` 局部拒绝 | `prop@30` 恰好一次目标拒绝 |
| I2 四层中间不兼容 | 有任意内层 `IncompatibleState` 局部拒绝 | `prop@49` 和 `prop@36` 各一次目标拒绝 |
| I5 固化前缀 | 一次 `UnknownDeferredMode` 固化，`fixed_records > 0`。至少一条终态记录数不小于固化数 | `prop@41` 固化恰好一条。`path_a=0` 的终态恰好收到一条，另一条终态为零 |
| I6 出口约束锥 | 任一次切片的 `removed > 0` | 每次出口可行性切片恰删一个独立的 `scratch != 0`，恰留一个 `x != 0xff`。当前配置每格观察到三次出口切片 |
| L6 RAM 选边 | 已定 ITE 引用数恰为零，样本只要求非空，可以少测真实读表达式 | 合并模式恰观察一次 `0x3000` 一字节符号读取。定义中保留唯一一个由 `path_x[1]` 选择 `0x11／0x22` 的数据 ITE。已定引用和不完整样本均为零 |

[判据实现](../../.worktree/isla-l7-exact-20261129/test/path-merge/run_scenarios.py#L770) · [基点矩阵原始运行目录](../../output/l7-exact-20261129/final-baseline)

## 回归

统一用 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 5.4.0（`d6c9b4fbb`）。隔离工作树位于 `.worktree/isla-l7-exact-20261129`。两份补丁先重放到 `465f3313`，再重放到最终基点 `a491b13c`。两次均无文本冲突，补丁对照确认判据和生产修复与前一版一致。新基点包含共享义务前缀、事务进度增量计数、拆片后段宽恢复和变长数据位读取。 [补丁对照](../../output/l7-exact-20261129/final-range-diff.txt)

- 判据提交 `46c5a617` 的精确检查为 8 FAIL、4 PASS。合并格四轮均可观察，失败来自第 1–3 轮的额外断言。额外的独立诊断将原公式的 RAM 和读值符号作存在量化，所得输入可达条件与期望逐轮等价。这与红测中的原生公式精确比较检验的是两个性质。 [红测](../../output/l7-exact-20261129/final-red/scenarios.md) · [夹具 IR 来源](../../output/l7-exact-20261129/final-l7-ir-sha256.txt) · [逐轮输入投影](../../output/l7-exact-20261129/round-guards.json)
- 修复提交 `6f3df128` 的 L7 定向回归 12 格 PASS。8 个合并格的逐轮异或求反例均为 `unsat`，四个 off 格各 5 条完成路径。 [绿测](../../output/l7-exact-20261129/final-green/scenarios.md)
- 分别从两个工作树的上一层执行 `make -C isla test-path-merge`，两次均退出 0，输出在数据盘。1,296 格中只有 L7 的 8 格由 XFAIL 转 PASS，其余 1,288 格的状态、路径数、错误、形状差异和能力判据逐格一致。基点为 1,276 PASS、8 XFAIL、12 TODO，候选为 1,284 PASS、12 TODO。 [基点矩阵](../../output/l7-exact-20261129/final-baseline/results.json) · [候选矩阵](../../output/l7-exact-20261129/final-candidate/results.json) · [逐格对照](../../output/l7-exact-20261129/final-matrix-comparison.json)
- `cargo test --locked -p isla-lib -- --test-threads=12 --skip i128_to_i64`。库单测 1,565 通过，27 忽略，3 个匹配的整数窄化测试按简报跳过。集成和文档测试通过。 [库日志](../../output/l7-exact-20261129/final-lib.log)
- `python3 -m unittest discover -s test/path-merge` 共 22 项通过。执行了 `cargo fmt`、`cargo fmt --check` 与 `git diff --check`。 [Python 日志](../../output/l7-exact-20261129/final-python.log)
- 在上一基点首次复验时，共用 Cargo 目录把基点库链接进了候选 property，这轮矩阵作废。最终基点和候选分别使用独立构建目录。上一基点的库回归也发现一处旧断言只接受符号读事件，已按已定和未定两侧的实际读语义改写并通过库回归。 [作废的矩阵](../../output/l7-exact-20261129/rebased-matrix-stale-build.json)

## 冻结 SD

复用同一份分段 SD 的 IR 和 `scenario.toml`，指令字为 `0x0020b023`。基点和候选都交现有 scheduler 在本机 `public-Super-Server` 执行，`-T 32`，程序限时 600 秒，调度外限 630 秒。优先沿用现有本机队列，避免与其他控制器争用节点。 [冻结输入来源](../../output/l7-exact-20261129/sd-input-sha256.txt) · [最终队列参数](../../output/l7-exact-20261129/final-sd-batch.json)

最终基点 `a491b13c` 与候选 `6f3df128` 都完成 `n=1/2/4` 的 `vmem_write_addr@106`，在 `n=8` 运行时触发程序限时，程序均退出 124，分别用时 608.39／609.58 秒。三片成功区域的步数分别为 46,179／371,061／1,008,511，两版相同。全窗原生检查均为 9 次，退出时各有 1 条未完成路径。包含未完成片在内的全窗区域尝试为 57,781／57,789。窗口内观察到的完成进度与查询数一致。 [最终 SD 明细](../../output/l7-exact-20261129/final-sd/sd-summary.json) · [调度终态](../../output/l7-exact-20261129/final-sd/sd-queue-final.json)

| 阶段 | 基点墙钟秒 | 候选墙钟秒 |
| --- | ---: | ---: |
| 共享首段译址 | 42.92 | 32.79 |
| `n=1` 区域 | 6.68 | 6.89 |
| `n=2` 区域 | 88.58 | 90.08 |
| `n=4` 区域 | 404.50 | 403.43 |

共享机负载可能影响墙钟。两个调度项均确认退出，程序到限收尾在 630 秒外限以内。 [基点日志](../../output/l7-exact-20261129/final-sd/base/raw.log.gz) · [候选日志](../../output/l7-exact-20261129/final-sd/candidate/raw.log.gz)

在前一基点 `465f3313 → 1a3e4fce`，两版都完成 `n=1/2/4` 的 `vmem_write_addr@106`，并在 `n=8` 运行时到限。三个已完成片的执行步数和全窗原生检查次数相同。共享首译址为 37.19 → 32.50 秒，三个片的区域墙钟依次为 7.49 → 6.76、90.87 → 84.95、365.34 → 378.90 秒。共享机负载可能影响这些耗时。 [前一基点的冻结结果](../../output/l7-exact-20261129/sd-summary.json)

## 提交

分支 `perf/l7-exact-20261129` 基于 `a491b13c`。判据提交为 `46c5a617`，生产修复为 `6f3df128`。临时构建目录已清理。回归产物与日志保存在 `output/l7-exact-20261129`。
